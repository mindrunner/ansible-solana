"""Runs get-snapshot of app_cm_rs with stubs for tailscale and cm.

The template is rendered with plain Jinja2, with shlex.quote standing in for
Ansible's quote filter. Both stubs append their arguments to a call log, so
the tests can check what ran and in which order.
"""

import os
import pathlib
import shlex
import subprocess

import jinja2
import pytest

ROLE = pathlib.Path(__file__).resolve().parents[2] / "roles" / "app_cm_rs"
TEMPLATE = ROLE / "templates" / "get-snapshot.j2"

STUB = """#!/bin/bash
echo "{name} $*" >> "$CALL_LOG"
exit "${{{env}:-0}}"
"""


@pytest.fixture
def host(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, env in (("tailscale", "TAILSCALE_RC"), ("cm", "CM_RC")):
        stub = bin_dir / name
        stub.write_text(STUB.format(name=name, env=env))
        stub.chmod(0o755)
    return {"tmp": tmp_path, "bin": bin_dir, "log": tmp_path / "calls"}


def render(host, tailscale_enabled, timeout="10m"):
    source = TEMPLATE.read_text().replace("/usr/local/bin/cm", str(host["bin"] / "cm"))
    env = jinja2.Environment(keep_trailing_newline=True)
    env.filters["quote"] = lambda value: shlex.quote(str(value))
    script = env.from_string(source).render(
        app_cm_rs_tailscale_enabled=tailscale_enabled,
        app_cm_rs_tailscale_wait_timeout=timeout,
        app_cm_rs_max_bootstrap_lag_slots=0,
    )
    path = host["tmp"] / "get-snapshot"
    path.write_text(script)
    path.chmod(0o755)
    return path


def run(host, path, *args, tailscale_rc=0, cm_rc=0):
    env = dict(os.environ)
    env.update(
        PATH=f"{host['bin']}:{env['PATH']}",
        CALL_LOG=str(host["log"]),
        TAILSCALE_RC=str(tailscale_rc),
        CM_RC=str(cm_rc),
    )
    result = subprocess.run([str(path), *args], capture_output=True, text=True, env=env)
    calls = host["log"].read_text().splitlines() if host["log"].exists() else []
    return result, calls


def test_waits_for_tailscale_before_the_fetch(host):
    result, calls = run(host, render(host, True))
    assert result.returncode == 0
    assert calls == [
        "tailscale wait --timeout 10m",
        "cm fetch --config /etc/cm/config.toml",
    ]
    assert result.stderr == ""


def test_passes_force_after_the_wait(host):
    result, calls = run(host, render(host, True, timeout="90s"), "--force")
    assert result.returncode == 0
    assert calls == [
        "tailscale wait --timeout 90s",
        "cm fetch --config /etc/cm/config.toml --force",
    ]


def test_fetches_after_a_failed_wait(host):
    result, calls = run(host, render(host, True), tailscale_rc=1)
    assert result.returncode == 0
    assert calls == [
        "tailscale wait --timeout 10m",
        "cm fetch --config /etc/cm/config.toml",
    ]
    assert result.stderr.splitlines() == [
        "get-snapshot: tailscale wait --timeout 10m failed or timed out, fetching anyway"
    ]


def test_fetch_failure_still_fails_the_script(host):
    result, calls = run(host, render(host, True), cm_rc=1)
    assert result.returncode == 1
    assert calls[0] == "tailscale wait --timeout 10m"


def test_no_wait_without_tailscale(host):
    path = render(host, False)
    assert "tailscale wait" not in path.read_text()
    result, calls = run(host, path)
    assert result.returncode == 0
    assert calls == ["cm fetch --config /etc/cm/config.toml"]


@pytest.mark.parametrize("tailscale_enabled", [True, False])
def test_renders_valid_bash(host, tailscale_enabled):
    subprocess.run(["bash", "-n", str(render(host, tailscale_enabled))], check=True)
