"""Render the operator scripts and run them with only recorder stubs on PATH."""

import subprocess
from pathlib import Path

import jinja2
import pytest


ROLES = Path(__file__).resolve().parents[2] / "roles"
AGAVE = "sudo -n /usr/bin/systemctl {} agave.service"
STUB = """#!/bin/bash
call="${0##*/}${*:+ $*}"
echo "$call" >> "$RECORD"
if [[ "$call" == "$FAIL" ]]; then exit 23; fi
"""


@pytest.fixture
def run(tmp_path):
    for cmd in ("sudo", "systemctl", "get-snapshot", "monitor", "agave-validator"):
        stub = tmp_path / cmd
        stub.write_text(STUB)
        stub.chmod(0o755)
    record = tmp_path / "calls"

    def invoke(client, command, *args, answer="", fail=""):
        if command == "fw-show":
            path = ROLES / "ops_node_tools/files/fw-show"
        else:
            path = ROLES / f"{client}_dist/templates/bin/{command}.j2"
        script = jinja2.Template(path.read_text(), undefined=jinja2.StrictUndefined).render(
            agave_dist_ledger_dir="/mnt/ledger",
        )
        record.write_text("")
        proc = subprocess.run(
            ["/bin/bash", "-c", script, command, *args],
            env={"PATH": str(tmp_path), "RECORD": str(record), "FAIL": fail},
            input=answer, text=True, capture_output=True, timeout=5,
        )
        return proc, record.read_text().splitlines()

    return invoke


@pytest.mark.parametrize("client", ["agave", "firedancer"])
def test_status_needs_no_privileges_and_keeps_exit_code(run, client):
    status = f"systemctl --no-pager status {client}.service"
    proc, calls = run(client, "node", "status", fail=status)
    assert proc.returncode == 23
    assert calls == [status]


@pytest.mark.parametrize("client", ["agave", "firedancer"])
@pytest.mark.parametrize("args", [(), ("edit",), ("--user",), ("start", "other.service"), ("status", "--all")])
def test_node_rejects_unknown_actions_and_extra_arguments(run, client, args):
    proc, calls = run(client, "node", *args, answer="yes\n")
    assert proc.returncode != 0
    assert not calls


@pytest.mark.parametrize("action", ["start", "stop", "restart"])
def test_agave_runs_only_the_requested_action(run, action):
    expected = AGAVE.format(action)
    answer = "" if action == "start" else "yes\n"
    proc, calls = run("agave", "node", action, answer=answer, fail=expected)
    assert proc.returncode == 23
    assert not proc.stdout
    assert calls == [expected]


@pytest.mark.parametrize("cmd", [("node", "stop"), ("node", "restart"), ("cold-start",)])
@pytest.mark.parametrize("answer", ["no\n", ""])
def test_agave_requires_confirmation(run, cmd, answer):
    proc, calls = run("agave", *cmd, answer=answer)
    assert proc.returncode != 0
    assert not calls


@pytest.mark.parametrize("failure", [None, 0, 1, 2, 3])
def test_cold_start_stops_at_first_error(run, failure):
    steps = [AGAVE.format("stop"), "get-snapshot", AGAVE.format("start"), "monitor"]
    fail = "" if failure is None else steps[failure]
    proc, calls = run("agave", "cold-start", answer="yes\n", fail=fail)
    assert proc.returncode == (0 if failure is None else 23)
    assert calls == (steps if failure is None else steps[:failure + 1])


@pytest.mark.parametrize("cmd", [
    ("node", "start"), ("node", "stop"), ("node", "restart"), ("cold-start",), ("stop-node.sh",),
])
def test_firedancer_requires_passive_host_reboot(run, cmd):
    proc, calls = run("firedancer", *cmd, answer="yes\n")
    assert proc.returncode != 0
    assert "passive host" in proc.stderr
    assert not calls


@pytest.mark.parametrize("client,command,expected", [
    ("agave", "stop-node.sh", "agave-validator --ledger /mnt/ledger exit --force"),
    ("agave", "monitor", "agave-validator --ledger /mnt/ledger monitor"),
    ("firedancer", "monitor", "sudo -n /usr/local/libexec/firedancer/firedancer watch --config /etc/firedancer/config.toml"),
    ("ops", "fw-show", "sudo -n /usr/sbin/ufw status verbose"),
])
def test_fixed_commands_propagate_failure(run, client, command, expected):
    proc, calls = run(client, command, fail=expected)
    assert proc.returncode == 23
    assert calls == [expected]
