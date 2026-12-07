"""Runs `ha-set-role.sh active` of app_validator_ha against a temporary directory.

The template is rendered with plain Jinja2 and the two Ansible filters it
uses. A stub stands in for the firedancer binary: `keys pubkey <path>` prints
the first line of the key file, so each test key file holds the public key it
stands for, and `set-identity` writes what it was given to a record file.
"""

import pathlib
import re
import shlex
import stat
import subprocess

import jinja2
import pytest

ROLE = pathlib.Path(__file__).resolve().parents[2] / "roles" / "app_validator_ha"
TEMPLATES = ROLE / "templates"

STAKED = "StakedPubkey11111111111111111111111111111"
UNSTAKED = "UnstakedPubkey1111111111111111111111111111"

STUB = """#!/bin/bash
# Stand-in for the firedancer binary.
case "$1" in
  keys)
    [[ "$2" == "pubkey" ]] || exit 2
    head -n 1 "$3"
    ;;
  add-authorized-voter|remove-all-authorized-voters)
    ;;
  set-identity)
    shift
    vote_history=""
    args=()
    while [[ $# -gt 0 ]]; do
      case "$1" in
        --config) shift 2 ;;
        --vote-history-file) vote_history="$2"; shift 2 ;;
        *) args+=("$1"); shift ;;
      esac
    done
    {
      echo "identity=$(head -n 1 "${args[0]}")"
      echo "vote_history=$vote_history"
      if [[ -n "$vote_history" ]]; then
        echo "content=$(cat "$vote_history")"
        echo "mode=$(stat -c %a "$vote_history")"
        echo "dir_mode=$(stat -c %a "$(dirname "$vote_history")")"
      fi
    } > "$STUB_RECORD"
    exit "${STUB_SET_IDENTITY_EXIT:-0}"
    ;;
  *)
    exit 2
    ;;
esac
"""


def regex_search(value, pattern, *groups):
    match = re.search(pattern, value)
    if not match:
        return None
    if groups:
        return [match.group(int(g.lstrip("\\"))) for g in groups]
    return match.group(0)


def render(**overrides):
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(str(TEMPLATES)), keep_trailing_newline=True)
    env.filters["regex_search"] = regex_search
    env.filters["quote"] = lambda v: shlex.quote(str(v))
    env.filters["bool"] = lambda v: v if isinstance(v, bool) else str(v).lower() in ("1", "true", "yes", "on")
    variables = {
        "app_validator_ha_home": "/home/sol",
        "app_validator_ha_solana_bin_dir": "/home/sol/.local/share/solana/install/active_release/bin",
        "app_validator_ha_bin_dir": "/home/sol/.local/bin",
        "app_validator_ha_passive_identity_keypair_path": "/home/sol/.config/agave/unstaked-identity.json",
        "app_validator_ha_active_identity_keypair_path": "/home/sol/.config/agave/staked-identity.json",
        "app_validator_ha_authorized_voter_keypair_path": "",
        "app_validator_ha_active_identity_key_name": "staked-identity",
        "app_validator_ha_authorized_voter_key_name": "",
        "app_validator_ha_key_fetch_command": "",
        "app_validator_ha_ledger_dir": "/mnt/ledger",
        "app_validator_ha_tower_dir": "/mnt/ledger",
        "app_validator_ha_rpc_bind_address": "127.0.0.1",
        "app_validator_ha_rpc_port": 8899,
        "app_validator_ha_firedancer_version": "v26.11.1-firedancer",
        "app_validator_ha_unit": "firedancer.service",
        "app_validator_ha_firedancer_config_path": "/home/sol/.config/firedancer/config.toml",
        "app_validator_ha_tower_file_name": "vote_history-%s.bin",
        "app_validator_ha_authorized_voter_add_identity": False,
        "app_validator_ha_manage_authorized_voters": True,
        "app_validator_ha_manage_vote_history": True,
        "app_validator_ha_cluster_restart": False,
        "_app_validator_ha_firedancer": True,
        "_app_validator_ha_separate_voter": False,
        "_app_validator_ha_fetch_keys": False,
    }
    variables.update(overrides)
    return env.get_template("bin/ha-set-role.sh.j2").render(**variables)


FD_V26_10 = "v26.11.1-firedancer"


@pytest.fixture
def host(tmp_path):
    home = tmp_path / "home"
    keys = home / ".config" / "agave"
    keys.mkdir(parents=True)
    (keys / "staked-identity.json").write_text(STAKED + "\n")
    (keys / "unstaked-identity.json").write_text(UNSTAKED + "\n")
    solana_bin = home / "solana-bin"
    solana_bin.mkdir()
    stub = solana_bin / "firedancer"
    stub.write_text(STUB)
    stub.chmod(0o755)
    votes = tmp_path / "votes"
    votes.mkdir()
    tmp = tmp_path / "tmp"
    tmp.mkdir()
    return {"root": tmp_path, "home": home, "keys": keys, "solana_bin": solana_bin,
            "votes": votes, "tmp": tmp, "record": tmp_path / "record"}


def run(host, fetch=False, set_identity_exit=0):
    """Render the Firedancer script for the test host and run `active`."""
    overrides = {
        "app_validator_ha_home": str(host["home"]),
        "app_validator_ha_solana_bin_dir": str(host["solana_bin"]),
        "app_validator_ha_bin_dir": str(host["home"] / "bin"),
        "app_validator_ha_firedancer_version": FD_V26_10,
        "app_validator_ha_tower_dir": str(host["votes"]),
        "app_validator_ha_ledger_dir": str(host["votes"]),
        "app_validator_ha_passive_identity_keypair_path": str(host["keys"] / "unstaked-identity.json"),
        "app_validator_ha_active_identity_keypair_path": str(host["keys"] / "staked-identity.json"),
        # Skips the RPC health gate; nothing listens on port 1.
        "app_validator_ha_cluster_restart": True,
        "app_validator_ha_rpc_port": 1,
    }
    if fetch:
        overrides["_app_validator_ha_fetch_keys"] = True
        overrides["app_validator_ha_key_fetch_command"] = (
            f'cp {shlex.quote(str(host["keys"] / "staked-identity.json"))} "$KEY_FILE"'
        )
    script = host["root"] / "ha-set-role.sh"
    script.write_text(render(**overrides))
    script.chmod(0o755)
    env = {
        "TMPDIR": str(host["tmp"]),
        "STUB_RECORD": str(host["record"]),
        "STUB_SET_IDENTITY_EXIT": str(set_identity_exit),
        "PATH": "/usr/bin:/bin",
    }
    return subprocess.run([str(script), "active"], capture_output=True, text=True, env=env)


def record(host):
    lines = host["record"].read_text().splitlines()
    return dict(line.split("=", 1) for line in lines)


def vote_file(host, suffix, content):
    path = host["votes"] / f"vote_history-{STAKED}.bin{suffix}"
    path.write_text(content)
    return path


def votes(host):
    return {p.name: p.read_text() for p in host["votes"].iterdir()}


def assert_copy_passed(host, rec, content):
    copy = pathlib.Path(rec["vote_history"])
    assert rec["identity"] == STAKED
    assert rec["content"] == content
    assert copy.name == f"vote_history-{STAKED}.bin"
    assert host["votes"] not in copy.parents
    assert host["tmp"] in copy.parents
    assert rec["mode"] == "600"
    assert rec["dir_mode"] == "700"
    assert not copy.exists()
    assert list(host["tmp"].iterdir()) == []


def test_passes_a_copy_of_the_bin(host):
    vote_file(host, "", "current votes")

    result = run(host)

    assert result.returncode == 0, result.stdout + result.stderr
    assert_copy_passed(host, record(host), "current votes")
    assert votes(host) == {f"vote_history-{STAKED}.bin": "current votes"}
    assert f"vote_history-{STAKED}.bin found" in result.stdout


def test_falls_back_to_the_bak(host):
    vote_file(host, ".bak", "saved votes")

    result = run(host)

    assert result.returncode == 0, result.stdout + result.stderr
    assert_copy_passed(host, record(host), "saved votes")
    assert votes(host) == {f"vote_history-{STAKED}.bin.bak": "saved votes"}
    assert f"vote_history-{STAKED}.bin.bak found" in result.stdout


def test_prefers_the_bin_over_the_bak(host):
    vote_file(host, "", "synced votes")
    vote_file(host, ".bak", "older votes")

    result = run(host)

    assert result.returncode == 0, result.stdout + result.stderr
    assert_copy_passed(host, record(host), "synced votes")


def test_switches_without_a_file_when_there_is_none(host):
    result = run(host)

    assert result.returncode == 0, result.stdout + result.stderr
    rec = record(host)
    assert rec["identity"] == STAKED
    assert rec["vote_history"] == ""
    assert "WARN: no vote history file" in result.stdout
    assert list(host["tmp"].iterdir()) == []


def test_removes_the_copy_when_set_identity_fails(host):
    vote_file(host, ".bak", "saved votes")

    result = run(host, set_identity_exit=1)

    assert result.returncode == 1
    rec = record(host)
    assert rec["content"] == "saved votes"
    assert not pathlib.Path(rec["vote_history"]).exists()
    assert list(host["tmp"].iterdir()) == []
    assert "Successfully switched" not in result.stdout


@pytest.mark.parametrize("set_identity_exit", [0, 1])
def test_fetched_keys_keep_their_cleanup(host, set_identity_exit):
    vote_file(host, ".bak", "saved votes")
    before = set(pathlib.Path("/dev/shm").glob("solana-keys.*"))

    result = run(host, fetch=True, set_identity_exit=set_identity_exit)

    assert result.returncode == set_identity_exit, result.stdout + result.stderr
    rec = record(host)
    assert rec["identity"] == STAKED
    assert rec["content"] == "saved votes"
    assert not pathlib.Path(rec["vote_history"]).exists()
    assert list(host["tmp"].iterdir()) == []
    assert set(pathlib.Path("/dev/shm").glob("solana-keys.*")) == before


def test_agave_has_no_vote_history_copy():
    script = render(_app_validator_ha_firedancer=False, app_validator_ha_tower_file_name="tower-1_9-%s.bin")
    assert "--vote-history-file" not in script
    assert "vote_history_cleanup" not in script
    assert ".bak" not in script
    assert "--do-not-require-vote-history" in script


def test_older_firedancer_passes_no_vote_history():
    script = render(app_validator_ha_firedancer_version="v26.09.4-samba")
    assert "--vote-history-file" not in script
    assert "vote_history_cleanup" not in script


@pytest.mark.parametrize("fetch", [False, True])
@pytest.mark.parametrize("firedancer", [False, True])
def test_renders_valid_bash(tmp_path, firedancer, fetch):
    overrides = {"_app_validator_ha_firedancer": firedancer, "app_validator_ha_firedancer_version": FD_V26_10}
    if fetch:
        overrides.update(_app_validator_ha_fetch_keys=True, app_validator_ha_key_fetch_command="true")
    path = tmp_path / "ha-set-role.sh"
    path.write_text(render(**overrides))
    subprocess.run(["bash", "-n", str(path)], check=True)
