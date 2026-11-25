#!/usr/bin/env python3
import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

VOTE_PROGRAM = "Vote111111111111111111111111111111111111111"
STAKE_PROGRAM = "Stake11111111111111111111111111111111111111"
VOTE_TYPES = {
    "vote",
    "voteswitch",
    "updatevotestate",
    "updatevotestateswitch",
    "compactupdatevotestate",
    "compactupdatevotestateswitch",
    "towersync",
    "towersyncswitch",
}
STAKE_AUTHORIZE_TYPES = {"authorize", "authorizeChecked", "authorizeWithSeed", "authorizeCheckedWithSeed"}
TOKEN_PROGRAMS = ("TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA", "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb")
TOKEN_SYMBOLS = {
    "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v": "USDC",
    "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB": "USDT",
}
PAGE = 1000
MAX_EVENTS = 50
MAX_DESTINATIONS = 5


def rpc_env(network):
    return "KEY_ACTIVITY_WATCH_RPC_" + network.upper().replace("-", "_")


def accounts(net):
    return {
        address: {"validator": validator, "role": role, "address": address}
        for validator, roles in (net.get("validators") or {}).items()
        for role, address in roles.items()
    }


def tracked(net, key):
    return {
        address: {"validator": case, "role": name, "address": address}
        for case, wallets in (net.get(key) or {}).items()
        for name, address in wallets.items()
    }


def named_set(net, key):
    values = net.get(key) or {}
    return set(values.values() if isinstance(values, dict) else values)


def log(msg):
    print(msg, file=sys.stderr, flush=True)


class Rpc:
    def __init__(self, url, timeout=20):
        self.url = url
        self.timeout = timeout

    def call(self, method, params, attempts=4):
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
        for attempt in range(attempts):
            req = urllib.request.Request(self.url, body, {"content-type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    data = json.load(resp)
                break
            except urllib.error.HTTPError as exc:
                if exc.code != 429 or attempt == attempts - 1:
                    raise
                time.sleep(2 ** attempt)
        if "error" in data:
            raise RuntimeError(f"{method}: {data['error'].get('message', data['error'])}")
        return data["result"]

    def signatures(self, address, until=None, before=None, limit=PAGE):
        opts = {"limit": limit, "commitment": "confirmed"}
        if until:
            opts["until"] = until
        if before:
            opts["before"] = before
        return self.call("getSignaturesForAddress", [address, opts])

    def transaction(self, signature):
        return self.call(
            "getTransaction",
            [signature, {"encoding": "jsonParsed", "maxSupportedTransactionVersion": 1, "commitment": "confirmed"}],
        )

    def balance(self, address):
        return self.call("getBalance", [address, {"commitment": "confirmed"}])["value"]

    def token_accounts(self, owner):
        """(token account, mint, raw amount, decimals) for every token account of owner."""
        out = []
        for program in TOKEN_PROGRAMS:
            result = self.call(
                "getTokenAccountsByOwner",
                [owner, {"programId": program}, {"encoding": "jsonParsed", "commitment": "confirmed"}],
            )
            for account in result["value"]:
                info = account["account"]["data"]["parsed"]["info"]
                amount = info["tokenAmount"]
                out.append((account["pubkey"], info["mint"], int(amount["amount"]), amount["decimals"]))
        return out


def instructions(tx):
    out = list(tx["transaction"]["message"]["instructions"])
    for inner in tx["meta"].get("innerInstructions") or []:
        out.extend(inner["instructions"])
    return out


def program_payees(tx, programs):
    """Accounts that an allowed program created or paid through a system CPI."""
    top = tx["transaction"]["message"]["instructions"]
    payees = set()
    for inner in tx["meta"].get("innerInstructions") or []:
        if top[inner["index"]].get("programId") not in programs:
            continue
        for ix in inner["instructions"]:
            parsed = ix.get("parsed") if ix.get("program") == "system" else None
            if isinstance(parsed, dict):
                info = parsed.get("info", {})
                payees.update(a for a in (info.get("newAccount"), info.get("destination")) if a)
    return payees


def analyze(tx, watched, allowed, min_lamports, programs=frozenset()):
    """Return the suspicious actions in one transaction as (kind, address, detail, destinations)."""
    meta = tx["meta"]
    keys = [k["pubkey"] if isinstance(k, dict) else k for k in tx["transaction"]["message"]["accountKeys"]]
    known = allowed | set(watched)
    events = []

    for ix in instructions(tx):
        program = ix.get("programId")
        parsed = ix["parsed"] if isinstance(ix.get("parsed"), dict) else None
        info = parsed.get("info", {}) if parsed else {}
        ix_type = parsed.get("type") if parsed else None

        if program == VOTE_PROGRAM:
            if parsed:
                vote_account = info.get("voteAccount")
            else:
                accounts = ix.get("accounts") or []
                vote_account = accounts[0] if accounts else None
            if vote_account in watched and ix_type not in VOTE_TYPES and ix_type != "withdraw":
                new = info.get("newAuthority") or info.get("newValidatorIdentity")
                events.append(("authority_change", vote_account, ix_type or "unparsed", [new] if new else []))

        elif program == STAKE_PROGRAM and parsed:
            if ix_type in STAKE_AUTHORIZE_TYPES and info.get("authority") in watched:
                new = info.get("newAuthority")
                if new not in known:
                    events.append(("authority_change", info["authority"], f"stake.{ix_type}", [new]))
            elif ix_type == "withdraw" and info.get("withdrawAuthority") in watched:
                dest = info.get("destination")
                if dest not in known:
                    events.append(("unknown_destination", info["withdrawAuthority"], "stake.withdraw", [dest]))

    if meta.get("err") is None:
        pre, post, fee = meta["preBalances"], meta["postBalances"], meta["fee"]
        losers = set()
        for i, key in enumerate(keys):
            if key in watched and post[i] - pre[i] + (fee if i == 0 else 0) < -min_lamports:
                losers.add(key)

        tokens = {}
        for side, balances in ((0, meta.get("preTokenBalances")), (1, meta.get("postTokenBalances"))):
            for b in balances or []:
                entry = tokens.setdefault(b["accountIndex"], {"owner": b.get("owner"), "amounts": [0, 0]})
                entry["owner"] = entry["owner"] or b.get("owner")
                entry["amounts"][side] = int(b["uiTokenAmount"]["amount"])
        for entry in tokens.values():
            if entry["owner"] in watched and entry["amounts"][1] < entry["amounts"][0]:
                losers.add(entry["owner"])

        if losers:
            gainers = {keys[i] for i in range(len(keys)) if post[i] - pre[i] > min_lamports}
            gainers |= {e["owner"] for e in tokens.values() if e["owner"] and e["amounts"][1] > e["amounts"][0]}
            unknown = sorted(gainers - known - program_payees(tx, programs))
            if unknown:
                for loser in sorted(losers):
                    events.append(("unknown_destination", loser, "transfer", unknown))

    unique = []
    for event in events:
        if event not in unique:
            unique.append(event)
    return unique


def token_name(mint):
    return TOKEN_SYMBOLS.get(mint, mint)


def flows(tx):
    """Balance change per owner and token in whole units, with the fee added back for the fee payer."""
    meta = tx["meta"]
    keys = [k["pubkey"] if isinstance(k, dict) else k for k in tx["transaction"]["message"]["accountKeys"]]
    out = {}
    for i, key in enumerate(keys):
        delta = meta["postBalances"][i] - meta["preBalances"][i] + (meta["fee"] if i == 0 else 0)
        if delta:
            out.setdefault(key, {})["SOL"] = delta / 1_000_000_000
    tokens = {}
    for side, balances in ((0, meta.get("preTokenBalances")), (1, meta.get("postTokenBalances"))):
        for b in balances or []:
            entry = tokens.setdefault(b["accountIndex"], {"owner": b.get("owner"), "mint": b["mint"], "amounts": [0, 0]})
            entry["owner"] = entry["owner"] or b.get("owner")
            entry["decimals"] = b["uiTokenAmount"]["decimals"]
            entry["amounts"][side] = int(b["uiTokenAmount"]["amount"])
    for e in tokens.values():
        delta = e["amounts"][1] - e["amounts"][0]
        if delta and e["owner"]:
            owner = out.setdefault(e["owner"], {})
            owner[e["mint"]] = owner.get(e["mint"], 0) + delta / 10 ** e["decimals"]
    return out


def analyze_tracked(tx, wallets, deposits, outflow_min, inflow_min):
    """Return outflows of tracked wallets and inflows to deposit addresses as (kind, address, detail, counterparties).

    outflow_min and inflow_min are (SOL, token) amounts in whole units below which a change is ignored.
    """
    if tx["meta"].get("err") is not None or not (wallets or deposits):
        return []
    changes = flows(tx)

    def moved(sign, minimum):
        return {
            owner: {m: d for m, d in deltas.items() if d * sign >= minimum[0 if m == "SOL" else 1]}
            for owner, deltas in changes.items()
        }

    def describe(changes):
        return " ".join(f"{abs(d):.2f} {token_name(m)}" for m, d in sorted(changes.items()))

    events = []
    out_of, into = moved(-1, outflow_min), moved(1, outflow_min)
    for address in wallets:
        if out_of.get(address):
            dests = sorted(o for o, c in into.items() if c and o != address)
            events.append(("tracked_outflow", address, describe(out_of[address]), dests))
    out_of, into = moved(-1, inflow_min), moved(1, inflow_min)
    for address in deposits:
        if into.get(address):
            sources = sorted(o for o, c in out_of.items() if c and o != address)
            events.append(("deposit_inflow", address, describe(into[address]), sources))
    return events


class Network:
    def __init__(self, name, net, config):
        self.name = name
        self.rpc = Rpc(os.environ[rpc_env(name)])
        self.watched = accounts(net)
        self.allowed = named_set(net, "allowed_destinations")
        self.programs = named_set(net, "allowed_programs")
        self.wallets = tracked(net, "tracked_wallets")
        self.deposits = tracked(net, "deposit_addresses")
        self.owners = {**self.watched, **self.wallets, **self.deposits}
        min_sol = float(config.get("min_outflow_sol", 0.01))
        self.min_lamports = int(min_sol * 1_000_000_000)
        self.inflow_min = (min_sol, float(config.get("min_token_amount", 1)))
        self.outflow_min = (float(config.get("tracked_min_sol", 1)), float(config.get("tracked_min_token", 100)))

    def events(self, tx):
        found = analyze(tx, self.watched, self.allowed, self.min_lamports, self.programs)
        found += analyze_tracked(tx, self.wallets, self.deposits, self.outflow_min, self.inflow_min)
        return [(kind, self.owners[addr], detail, dests) for kind, addr, detail, dests in found]


class Watcher:
    def __init__(self, config):
        self.config = config
        self.state = self.load_state()
        self.success = {}

    def load_state(self):
        try:
            with open(self.config["state_file"]) as f:
                state = json.load(f)
        except FileNotFoundError:
            state = {}
        for key in ("cursor", "counts", "last_success", "balances"):
            state.setdefault(key, {})
        state.setdefault("events", [])
        return state

    def save_state(self):
        path = self.config["state_file"]
        with open(path + ".tmp", "w") as f:
            json.dump(self.state, f)
        os.replace(path + ".tmp", path)

    def record(self, network, account, signature, block_time, kind, detail, destinations):
        same = (network, account["address"], kind, signature)
        if any((e["network"], e["address"], e["kind"], e["signature"]) == same for e in self.state["events"]):
            return
        event = {
            "network": network,
            "validator": account["validator"],
            "role": account["role"],
            "address": account["address"],
            "kind": kind,
            "detail": detail,
            "destination": ",".join(d for d in destinations[:MAX_DESTINATIONS] if d),
            "signature": signature,
            "block_time": block_time,
            "time": int(time.time()),
        }
        log("event " + json.dumps(event))
        self.state["events"] = (self.state["events"] + [event])[-MAX_EVENTS:]
        key = "|".join((network, account["validator"], account["role"], account["address"], kind))
        self.state["counts"][key] = self.state["counts"].get(key, 0) + 1

    def poll(self, network, address, seen, baseline=True):
        """Analyze new transactions of address. Without baseline, an address seen for the first time is read from its first transaction."""
        rpc = network.rpc
        cursor = self.state["cursor"].get(address)
        if cursor is None and baseline:
            newest = rpc.signatures(address, limit=1)
            self.state["cursor"][address] = newest[0]["signature"] if newest else ""
            log(f"baseline {network.name} {address}")
            return

        pending, before = [], None
        while True:
            page = rpc.signatures(address, until=cursor or None, before=before)
            pending.extend(page)
            if len(page) < PAGE:
                break
            before = page[-1]["signature"]

        for entry in reversed(pending):
            signature = entry["signature"]
            if signature not in seen:
                tx = rpc.transaction(signature)
                if tx is None:
                    return
                for kind, account, detail, dests in network.events(tx):
                    self.record(network.name, account, signature, tx.get("blockTime"), kind, detail, dests)
                seen.add(signature)
            self.state["cursor"][address] = signature

    def poll_tracked(self, network, address, seen):
        """Poll a tracked wallet or deposit address and refresh its balances.

        Token transfers into an account do not list its owner, so deposit
        addresses are polled through their token accounts as well. A token
        account that appears later is read from its first transaction.
        """
        first = address not in self.state["cursor"]
        sol = network.rpc.balance(address)
        tokens = network.rpc.token_accounts(address)
        self.poll(network, address, seen)
        if address in network.deposits:
            for token_account, *_ in tokens:
                self.poll(network, token_account, seen, baseline=first)
        balances = {mint: 0 for mint in self.state["balances"].get(address, {})}
        balances["SOL"] = sol / 1_000_000_000
        for _, mint, amount, decimals in tokens:
            balances[mint] = balances.get(mint, 0) + amount / 10**decimals
        self.state["balances"][address] = balances

    def run(self):
        for name, net in self.config["networks"].items():
            network = Network(name, net, self.config)
            seen = set()
            for address in network.owners:
                try:
                    if address in network.watched:
                        self.poll(network, address, seen)
                    else:
                        self.poll_tracked(network, address, seen)
                    self.success[address] = 1
                    self.state["last_success"][address] = int(time.time())
                except Exception as exc:
                    self.success[address] = 0
                    log(f"poll {name} {address} failed: {exc}")
                self.save_state()
        self.write_textfile()

    def write_textfile(self):
        def labels(pairs):
            return ",".join('{}="{}"'.format(k, str(v).replace("\\", "\\\\").replace('"', '\\"')) for k, v in pairs)

        out = [
            "# HELP key_activity_watch_event_timestamp_seconds Detection time of a recent suspicious transaction on a watched validator account.",
            "# TYPE key_activity_watch_event_timestamp_seconds gauge",
        ]
        for e in self.state["events"]:
            keys = ("network", "validator", "role", "address", "kind", "detail", "destination", "signature")
            out.append(f"key_activity_watch_event_timestamp_seconds{{{labels((k, e[k]) for k in keys)}}} {e['time']}")
        out += [
            "# HELP key_activity_watch_events_total Suspicious transactions seen per watched account.",
            "# TYPE key_activity_watch_events_total counter",
        ]
        for key, n in sorted(self.state["counts"].items()):
            parts = zip(("network", "validator", "role", "address", "kind"), key.split("|"))
            out.append(f"key_activity_watch_events_total{{{labels(parts)}}} {n}")
        out += [
            "# HELP key_activity_watch_poll_success Whether the last poll of a watched account succeeded.",
            "# TYPE key_activity_watch_poll_success gauge",
            "# HELP key_activity_watch_last_success_timestamp_seconds Last successful poll of a watched account.",
            "# TYPE key_activity_watch_last_success_timestamp_seconds gauge",
        ]
        tracked_balances = []
        for network, net in self.config["networks"].items():
            owners = {**accounts(net), **tracked(net, "tracked_wallets"), **tracked(net, "deposit_addresses")}
            for a in owners.values():
                base = labels((("network", network), ("validator", a["validator"]), ("role", a["role"]), ("address", a["address"])))
                out.append(f"key_activity_watch_poll_success{{{base}}} {self.success.get(a['address'], 0)}")
                out.append(f"key_activity_watch_last_success_timestamp_seconds{{{base}}} {self.state['last_success'].get(a['address'], 0)}")
                for mint, amount in sorted(self.state["balances"].get(a["address"], {}).items()):
                    tracked_balances.append(f"key_activity_watch_tracked_balance{{{base},{labels([('token', token_name(mint))])}}} {amount}")
        out += [
            "# HELP key_activity_watch_tracked_balance Balance of a tracked wallet or deposit address per token, in whole units.",
            "# TYPE key_activity_watch_tracked_balance gauge",
        ] + tracked_balances
        out += [
            "# HELP key_activity_watch_last_run_timestamp_seconds Unix time of the last watcher run.",
            "# TYPE key_activity_watch_last_run_timestamp_seconds gauge",
            f"key_activity_watch_last_run_timestamp_seconds {int(time.time())}",
        ]
        path = self.config["textfile"]
        with open(path + ".tmp", "w") as f:
            f.write("\n".join(out) + "\n")
        os.replace(path + ".tmp", path)


def backtest(config, network, address, limit):
    net = Network(network, config["networks"][network], config)
    rpc = net.rpc
    before, checked, oldest = None, 0, None
    while checked < limit:
        page = rpc.signatures(address, before=before, limit=min(PAGE, limit - checked))
        if not page:
            break
        for entry in page:
            checked += 1
            tx = rpc.transaction(entry["signature"])
            if tx is None:
                continue
            oldest = tx.get("blockTime") or oldest
            for kind, who, detail, dests in net.events(tx):
                when = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(tx.get("blockTime") or 0))
                print(f"{when} {kind} {who['validator']}/{who['role']} {detail} -> {','.join(dests)} {entry['signature']}")
        before = page[-1]["signature"]
    span = time.strftime("%Y-%m-%d %H:%M", time.gmtime(oldest)) if oldest else "-"
    log(f"checked {checked} transactions for {address} back to {span}")


def main():
    parser = argparse.ArgumentParser(
        description="Alert on unexpected activity of validator accounts, outflows of tracked wallets and inflows to deposit addresses"
    )
    parser.add_argument("--config", required=True)
    parser.add_argument("--backtest", metavar="ADDRESS", help="print findings for the history of ADDRESS and exit")
    parser.add_argument("--network", default="mainnet")
    parser.add_argument("--limit", type=int, default=1000)
    args = parser.parse_args()

    with open(args.config) as f:
        config = json.load(f)
    if args.backtest:
        backtest(config, args.network, args.backtest, args.limit)
    else:
        Watcher(config).run()


if __name__ == "__main__":
    main()
