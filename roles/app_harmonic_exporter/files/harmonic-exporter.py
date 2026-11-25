#!/usr/bin/env python3
"""Write Harmonic dashboard API data as Prometheus textfile metrics.

One run reads the read-only Harmonic API (dashboard.harmonic.gg/api/v1) for
every validator approved for your organization and atomically replaces the
textfile that a Prometheus textfile collector reads. Standard library only. The API key comes from
HARMONIC_API_KEY and is never logged.

On any API error the previous metrics are kept and only the run status lines
change, so a Harmonic outage shows up as harmonic_exporter_last_run_success 0
instead of as missing data.
"""
import datetime as dt
import json
import os
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

API = os.environ.get("HARMONIC_API_URL", "https://dashboard.harmonic.gg/api/v1")
KEY = os.environ.get("HARMONIC_API_KEY", "")
OUT = os.environ["HARMONIC_METRICS_FILE"]
PAYOUT_LOOKBACK_DAYS = int(os.environ.get("HARMONIC_PAYOUT_LOOKBACK_DAYS", "180"))
TIMEOUT = 30
SLOTS_PER_EPOCH = 432000

REVENUE_KINDS = {
    "total": "totalLamports",
    "base_fees": "baseFeesLamports",
    "priority_fees": "priorityFeesLamports",
    "jito_tips": "jitoTipsLamports",
    "harmonic_priority_fees": "harmonicPriorityFeesLamports",
    "harmonic_tips": "harmonicTipsLamports",
}
SLOT_KINDS = {
    "leader": "leaderSlots",
    "produced": "producedBlocks",
    "skipped": "skippedSlots",
}
OUTCOMES = ("landed", "not_landed", "failed")


def get(path, **params):
    url = f"{API}/{path}"
    if params:
        url += "?" + urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {KEY}", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.load(resp)


def slots(identity, start, end):
    """Every leader slot row of one validator between two UTC dates."""
    rows, page = [], 1
    while True:
        res = get(f"validators/{identity}/slots", page=page, page_size=500, sort="slot", dir="asc",
                  **{"from": start, "to": end})
        rows.extend(res.get("rows") or [])
        if page * res["pageSize"] >= res["total"]:
            return rows
        page += 1


def epoch_totals(rows):
    """Sum slot rows per on-chain epoch (slot // SLOTS_PER_EPOCH)."""
    epochs = {}
    for r in rows:
        e = epochs.setdefault(r["slot"] // SLOTS_PER_EPOCH, {
            **{field: 0 for field in REVENUE_KINDS.values()},
            **{field: 0 for field in SLOT_KINDS.values()},
            "totalUsd": 0.0, "harmonicUsd": 0.0})
        e["leaderSlots"] += 1
        e["producedBlocks" if r["status"] == "produced" else "skippedSlots"] += 1
        for field in REVENUE_KINDS.values():
            # Slot rows call Jito tips tipsLamports.
            e[field] += r.get("tipsLamports" if field == "jitoTipsLamports" else field) or 0
        price = r.get("solUsd") or 0
        e["totalUsd"] += r.get("totalUsd") or 0
        e["harmonicUsd"] += ((r.get("harmonicPriorityFeesLamports") or 0) + (r.get("harmonicTipsLamports") or 0)) / 1e9 * price
    return epochs


def esc(value):
    return str(value).replace("\\", "\\\\").replace("\n", "\\n").replace('"', '\\"')


class Metrics:
    def __init__(self):
        self.families = {}

    def add(self, _metric, _help, _value, **labels):
        family = self.families.setdefault(_metric, (_help, []))
        label_str = ",".join(f'{k}="{esc(v)}"' for k, v in sorted(labels.items()))
        family[1].append(f"{_metric}{{{label_str}}} {_value}" if label_str else f"{_metric} {_value}")

    def render(self):
        lines = []
        for name, (help_text, samples) in self.families.items():
            lines.append(f"# HELP {name} {help_text}")
            lines.append(f"# TYPE {name} gauge")
            lines.extend(samples)
        return "\n".join(lines) + "\n"


def ts(iso):
    if not iso:
        return 0
    return int(dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).timestamp())


def day(d):
    return d.strftime("%Y-%m-%d")


def collect(m, today):
    validators = get("validators")
    m.add("harmonic_validators", "Validators approved for the organization", len(validators))

    for v in validators:
        ident = v["identity"]
        base = {"identity": ident, "name": v.get("name") or ""}
        client = v.get("client") or {}
        m.add("harmonic_validator_info", "Validator profile, value is always 1", 1,
              vote=v.get("vote") or "", region=v.get("region") or "", strategy=v.get("strategy") or "",
              client=client.get("id") or "", version=client.get("version") or "",
              latest_version=client.get("latestVersion") or "", **base)
        m.add("harmonic_validator_active", "1 when Harmonic reports the validator as active",
              int(v.get("status") == "active"), status=v.get("status") or "", **base)
        m.add("harmonic_validator_client_current", "1 when the client runs Harmonic's latest version",
              int(client.get("status") == "current"), client_status=client.get("status") or "", **base)
        m.add("harmonic_validator_skip_rate_7d_pct", "Skip rate over 7 days in percent",
              v.get("skipRate7dPct") or 0, **base)
        m.add("harmonic_validator_activated_stake_lamports", "Activated stake",
              v.get("activatedStakeLamports") or 0, **base)
        m.add("harmonic_validator_last_vote_timestamp_seconds", "Last vote seen by Harmonic",
              ts(v.get("lastVoteAt")), **base)
        m.add("harmonic_validator_connected_since_timestamp_seconds", "Start of the current Harmonic connection",
              ts(v.get("connectedSince")), **base)

        # Current and previous epoch from our slot ledger. Harmonic's epoch
        # field is assigned per hour: slots in the hour an epoch starts carry
        # the previous epoch's number (once, 2026-10-19, epoch 0). The slot
        # number is exact, so epochs come from slot // SLOTS_PER_EPOCH.
        # Four days always cover both epochs on mainnet.
        epochs = epoch_totals(slots(ident, day(today - dt.timedelta(days=4)), day(today)))
        current_epoch = max(epochs) if epochs else 0
        m.add("harmonic_epoch_current", "Epoch of our latest leader slot (slot // 432000)", current_epoch, **base)
        for which, epoch in (("current", current_epoch), ("previous", current_epoch - 1)):
            if epoch not in epochs:
                continue
            e = epochs[epoch]
            labels = {"period": which, "epoch": epoch, **base}
            for kind, field in REVENUE_KINDS.items():
                m.add("harmonic_epoch_revenue_lamports", "Block revenue in the epoch by kind",
                      e[field], kind=kind, **labels)
            for kind, field in SLOT_KINDS.items():
                m.add("harmonic_epoch_slots", "Leader slots in the epoch by kind",
                      e[field], kind=kind, **labels)
            m.add("harmonic_epoch_revenue_usd", "Block revenue in the epoch in USD",
                  round(e["totalUsd"], 2), kind="total", **labels)
            m.add("harmonic_epoch_revenue_usd", "Block revenue in the epoch in USD",
                  round(e["harmonicUsd"], 2), kind="harmonic", **labels)

        month = get("revenue", identity=ident, granularity="month",
                    **{"from": day(today.replace(day=1)), "to": day(today)})
        mb = (month.get("buckets") or [{}])[-1]
        for kind, field in REVENUE_KINDS.items():
            m.add("harmonic_month_revenue_lamports", "Block revenue month to date by kind",
                  mb.get(field) or 0, kind=kind, **base)

        share = get("rev-share", identity=ident, granularity="epoch",
                    **{"from": day(today - dt.timedelta(days=4)), "to": day(today)})
        periods = {p["epoch"]: p for p in share.get("periods") or [] if p.get("identity") == ident and p.get("epoch")}
        for which, epoch in (("current", current_epoch), ("previous", current_epoch - 1)):
            period = periods.get(epoch)
            if not period:
                continue
            labels = {"period": which, "epoch": epoch, **base}
            m.add("harmonic_epoch_rev_share_lamports", "Searcher rev share owed to us for the epoch",
                  period.get("shareLamports") or 0, **labels)
            m.add("harmonic_epoch_rev_share_rate_bps", "Our rev share rate", period.get("validatorRateBps") or 0, **labels)
            m.add("harmonic_epoch_searcher_wins", "Searcher wins in the epoch", period.get("wins") or 0, **labels)

        payouts = get("payouts", identity=ident,
                      **{"from": day(today - dt.timedelta(days=PAYOUT_LOOKBACK_DAYS)), "to": day(today)})
        rows = [p for p in payouts.get("payouts") or [] if p.get("identity") == ident]
        for field, key in (("owed", "owedLamports"), ("paid", "paidLamports"), ("outstanding", "outstandingLamports")):
            m.add("harmonic_payout_lamports", "Rev share payouts over the lookback window",
                  sum(p.get(key) or 0 for p in rows), state=field, **base)
        due = [p["epoch"] for p in rows if (p.get("outstandingLamports") or 0) > 0]
        m.add("harmonic_payout_due_epochs", "Epochs with outstanding rev share", len(due), **base)
        m.add("harmonic_payout_oldest_due_epochs_behind",
              "Current epoch minus the oldest epoch with outstanding rev share, 0 when nothing is due",
              (current_epoch - min(due)) if due and current_epoch else 0, **base)
        paid_at = [ts(p.get("paidAt")) for p in rows if p.get("paidAt")]
        m.add("harmonic_payout_last_paid_timestamp_seconds", "Last rev share payment, 0 when never paid",
              max(paid_at) if paid_at else 0, **base)

    # Compliance records are organization wide. Totals per outcome come from
    # the outcome filter with page_size=1, so no paging through rows.
    for which, d in (("today", today), ("yesterday", today - dt.timedelta(days=1))):
        for outcome in (None,) + OUTCOMES:
            res = get("compliance/records", outcome=outcome, page=1, page_size=1,
                      **{"from": day(d), "to": day(d)})
            m.add("harmonic_compliance_records", "Compliance records on our flow for the UTC day",
                  res.get("total") or 0, day=which, outcome=outcome or "all")


def write(text):
    directory = os.path.dirname(OUT)
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".harmonic.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
        os.chmod(tmp, 0o640)
        os.replace(tmp, OUT)
    except BaseException:
        os.unlink(tmp)
        raise


def previous_data():
    try:
        with open(OUT) as f:
            return "".join(l for l in f if not l.startswith(("harmonic_exporter_", "# HELP harmonic_exporter_", "# TYPE harmonic_exporter_")))
    except FileNotFoundError:
        return ""


def main():
    if not KEY:
        print("HARMONIC_API_KEY is not set", file=sys.stderr)
        return 1
    started = time.time()
    m = Metrics()
    ok = 1
    try:
        collect(m, dt.datetime.now(dt.timezone.utc).date())
        data = m.render()
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError, TypeError) as e:
        # urllib errors carry the URL without the Authorization header.
        print(f"Harmonic API run failed: {e}", file=sys.stderr)
        ok = 0
        data = previous_data()

    status = Metrics()
    status.add("harmonic_exporter_last_run_success", "1 when the last run read every endpoint", ok)
    status.add("harmonic_exporter_last_run_timestamp_seconds", "End of the last run", int(time.time()))
    status.add("harmonic_exporter_last_run_duration_seconds", "Duration of the last run", round(time.time() - started, 3))
    write(data + status.render())
    if ok:
        print(f"wrote {OUT}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
