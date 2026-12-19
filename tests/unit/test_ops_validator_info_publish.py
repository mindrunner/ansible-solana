"""Runs validator-info.sh of ops_validator_info against a fake RPC.

The template is rendered with plain Jinja2. The fake RPC runs in a thread of
the test and can be told whether it serves getProgramAccounts. A stub stands
in for the solana CLI: it records its arguments, asks the RPC it was given
for getProgramAccounts and getVersion, and prints the line the real CLI prints
after a publish.
"""

import http.server
import json
import os
import pathlib
import subprocess
import sys
import threading

import jinja2
import pytest

ROLE = pathlib.Path(__file__).resolve().parents[2] / "roles" / "ops_validator_info"
HELPER = ROLE / "files" / "validator-info-rpc.py"

CONFIG_PROGRAM = "Config1111111111111111111111111111111111111"
EXISTING = "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin"
CREATED = "4Nd1mBQtrMJVYVfKf2PJy9NZUZdTAsp7D4xWLs4gDB4T"
MISSING = "So11111111111111111111111111111111111111112"

STUB = """#!/usr/bin/env python3
import json, os, sys, urllib.request
args = sys.argv[1:]
with open(os.environ["STUB_LOG"], "a") as f:
    f.write(json.dumps(args) + "\\n")
url = args[args.index("--url") + 1] if "--url" in args else os.environ["FAKE_RPC"]
def call(method, params=None):
    body = json.dumps({"jsonrpc": "2.0", "id": 7, "method": method, "params": params or []}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))
gpa = call("getProgramAccounts", [%r])
if "error" in gpa:
    print("Error: RPC response error -32601: Method not found;", file=sys.stderr)
    sys.exit(1)
assert call("getVersion")["result"] == {"solana-core": "fake"}
account = args[args.index("--info-pubkey") + 1] if "--info-pubkey" in args else os.environ["NEW_ACCOUNT"]
print("Publishing info for Validator Identity")
print("Success! Validator info published at: " + account)
print("5sig")
""" % CONFIG_PROGRAM


class FakeRpc:
    def __init__(self, gpa):
        self.gpa = gpa
        # CREATED stands for the account the stub CLI "creates".
        self.accounts = {EXISTING: CONFIG_PROGRAM, CREATED: CONFIG_PROGRAM}
        self.methods = []
        rpc = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                method = request["method"]
                rpc.methods.append(method)
                reply = {"jsonrpc": "2.0", "id": request["id"]}
                if method == "getProgramAccounts":
                    if rpc.gpa:
                        reply["result"] = []
                    else:
                        reply["error"] = {"code": -32601, "message": "Method not found"}
                elif method == "getAccountInfo":
                    owner = rpc.accounts.get(request["params"][0])
                    value = None if owner is None else {"owner": owner, "data": ["", "base64"], "lamports": 1}
                    reply["result"] = {"context": {"slot": 1}, "value": value}
                elif method == "getVersion":
                    reply["result"] = {"solana-core": "fake"}
                raw = json.dumps(reply).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                self.wfile.write(raw)

            def log_message(self, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/secret-key"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()


@pytest.fixture
def env(tmp_path):
    rpcs = []

    def make(gpa, account="", state=None):
        rpc = FakeRpc(gpa)
        rpcs.append(rpc)
        bindir = tmp_path / "bin"
        bindir.mkdir(exist_ok=True)
        stub = bindir / "solana"
        stub.write_text(STUB)
        stub.chmod(0o755)
        config = tmp_path / "etc"
        config.mkdir(exist_ok=True)
        (config / "rpc-url").write_text(rpc.url + "\n")
        statedir = tmp_path / "state"
        statedir.mkdir(exist_ok=True)
        if state:
            (statedir / "account").write_text(state + "\n")
        rundir = tmp_path / "run"
        rundir.mkdir(exist_ok=True)
        helper = tmp_path / "validator-info-rpc"
        helper.write_text(f"#!{sys.executable}\n" + HELPER.read_text().split("\n", 1)[1])
        helper.chmod(0o755)
        jinja = jinja2.Environment(
            loader=jinja2.FileSystemLoader(ROLE / "templates"), undefined=jinja2.StrictUndefined, keep_trailing_newline=True
        )
        jinja.filters["quote"] = lambda v: "'" + str(v).replace("'", "'\\''") + "'"
        rendered = jinja.get_template("validator-info.sh.j2").render(
            ops_validator_info_solana_bin_dir=str(bindir),
            ops_validator_info_config_dir=str(config),
            ops_validator_info_name="Test Validator",
            ops_validator_info_account=account,
            ops_validator_info_key_fetch_command="",
            ops_validator_info_keypair_path="/nonexistent/identity.json",
            ops_validator_info_website="https://example.com",
            ops_validator_info_description="",
            ops_validator_info_icon="",
        )
        rendered = rendered.replace("HELPER=/usr/local/libexec/validator-info-rpc", f"HELPER={helper}")
        path = tmp_path / "validator-info.sh"
        path.write_text(rendered)
        path.chmod(0o755)
        log = tmp_path / "stub.log"
        log.write_text("")
        run_env = dict(
            os.environ,
            STATE_DIRECTORY=str(statedir),
            RUNTIME_DIRECTORY=str(rundir),
            STUB_LOG=str(log),
            FAKE_RPC=rpc.url,
            NEW_ACCOUNT=CREATED,
        )

        def run():
            result = subprocess.run([str(path)], env=run_env, capture_output=True, text=True, timeout=60)
            calls = [json.loads(line) for line in log.read_text().splitlines()]
            state_file = statedir / "account"
            saved = state_file.read_text().strip() if state_file.exists() else None
            return result, calls, saved

        return rpc, run

    yield make
    for rpc in rpcs:
        rpc.close()


def test_rpc_with_gpa_runs_the_cli_unchanged(env):
    rpc, run = env(gpa=True, account=EXISTING)
    result, calls, saved = run()
    assert result.returncode == 0, result.stdout + result.stderr
    assert len(calls) == 1
    assert "--url" not in calls[0] and "--info-pubkey" not in calls[0]
    assert saved is None


def test_no_gpa_and_no_account_creates_one_and_remembers_it(env):
    rpc, run = env(gpa=False)
    result, calls, saved = run()
    assert result.returncode == 0, result.stdout + result.stderr
    assert "--url" in calls[0] and "--info-pubkey" not in calls[0]
    assert saved == CREATED
    assert f"ops_validator_info_account: {CREATED}" in result.stdout
    # The getProgramAccounts of the CLI was answered by the shim.
    assert rpc.methods.count("getProgramAccounts") == 1


def test_no_gpa_reuses_the_state_file(env):
    rpc, run = env(gpa=False, state=EXISTING)
    result, calls, saved = run()
    assert result.returncode == 0, result.stdout + result.stderr
    assert calls[0][calls[0].index("--info-pubkey") + 1] == EXISTING
    assert saved == EXISTING


def test_no_gpa_with_configured_account_updates_it(env):
    rpc, run = env(gpa=False, account=EXISTING, state=CREATED)
    result, calls, saved = run()
    assert result.returncode == 0, result.stdout + result.stderr
    assert calls[0][calls[0].index("--info-pubkey") + 1] == EXISTING
    assert saved == EXISTING
    assert "Record the info account" not in result.stdout


def test_no_gpa_with_account_missing_on_chain_stops(env):
    rpc, run = env(gpa=False, account=MISSING)
    result, calls, saved = run()
    assert result.returncode == 1
    assert calls == []
    assert "does not exist on this cluster" in result.stdout
    assert saved is None


def test_the_rpc_url_stays_off_the_command_line(env):
    rpc, run = env(gpa=False)
    result, calls, saved = run()
    assert "secret-key" not in json.dumps(calls)
    assert "secret-key" not in result.stdout + result.stderr
