"""Runs fd-vote-history-restore.sh of firedancer_dist against a temporary directory.

The template is rendered with plain Jinja2. A stub stands in for the
firedancer binary: `keys pubkey <path>` prints the first line of the key file,
so each test key file holds the public key it stands for.
"""

import os
import pathlib
import stat
import subprocess

import jinja2
import pytest

ROLE = pathlib.Path(__file__).resolve().parents[2] / "roles" / "firedancer_dist"
TEMPLATE = ROLE / "templates" / "bin" / "fd-vote-history-restore.sh.j2"

UNSTAKED = "UnstakedPubkey1111111111111111111111111111"
STAKED = "StakedPubkey11111111111111111111111111111"
OTHER = "AnotherPubkey11111111111111111111111111111"

STUB = """#!/bin/bash
# Stand-in for `firedancer keys pubkey <path> --config <path>`.
[[ "$1 $2" == "keys pubkey" ]] || exit 2
echo "NOTICE  a log line before the key"
head -n 1 "$3"
"""


@pytest.fixture
def host(tmp_path):
    home = tmp_path / "home"
    user = "sol"
    agave = home / user / ".config" / "agave"
    agave.mkdir(parents=True)
    (agave / "unstaked-identity.json").write_text(UNSTAKED + "\n")
    (agave / "identity.json").write_text(STAKED + "\n")
    votes = tmp_path / "ledger"
    votes.mkdir()
    stub = tmp_path / "firedancer"
    stub.write_text(STUB)
    stub.chmod(0o755)
    return {"tmp": tmp_path, "home": home, "user": user, "agave": agave, "votes": votes, "stub": stub}


def run(host, boot_key=None, binary=None):
    """Render the script for the test host and run it. Returns its output."""
    unstaked = host["agave"] / "unstaked-identity.json"
    source = TEMPLATE.read_text()
    # The script derives the home directory from the user; point it at the test home.
    source = source.replace("/home/{{ firedancer_dist_user }}", str(host["home"] / host["user"]))
    source = source.replace("/usr/local/libexec/firedancer/firedancer", str(binary or host["stub"]))
    script = jinja2.Template(source, keep_trailing_newline=True).render(
        firedancer_dist_user=host["user"],
        firedancer_dist_identity_key_path=str(boot_key or unstaked),
        firedancer_dist_tower_dir=str(host["votes"]),
    )
    path = host["tmp"] / "fd-vote-history-restore.sh"
    path.write_text(script)
    path.chmod(0o755)
    result = subprocess.run([str(path)], capture_output=True, text=True, check=True)
    return result.stdout


def names(host):
    return sorted(p.name for p in host["votes"].iterdir())


def vote_file(host, pubkey, suffix, content, mode=0o644):
    path = host["votes"] / f"vote_history-{pubkey}.bin{suffix}"
    path.write_text(content)
    path.chmod(mode)
    return path


def test_restores_the_unstaked_backup(host):
    vote_file(host, UNSTAKED, ".bak", "unstaked votes", mode=0o600)
    vote_file(host, STAKED, ".bak", "staked votes")
    vote_file(host, OTHER, "", "other votes")

    out = run(host)

    restored = host["votes"] / f"vote_history-{UNSTAKED}.bin"
    assert names(host) == sorted([
        restored.name,
        f"vote_history-{STAKED}.bin.bak",
        f"vote_history-{OTHER}.bin",
    ])
    assert restored.read_text() == "unstaked votes"
    assert stat.S_IMODE(restored.stat().st_mode) == 0o600
    assert restored.stat().st_uid == os.getuid()
    assert "renamed" in out


def test_leaves_an_existing_file_alone(host):
    vote_file(host, UNSTAKED, "", "current votes")
    vote_file(host, UNSTAKED, ".bak", "old votes")

    out = run(host)

    assert names(host) == [f"vote_history-{UNSTAKED}.bin", f"vote_history-{UNSTAKED}.bin.bak"]
    assert (host["votes"] / f"vote_history-{UNSTAKED}.bin").read_text() == "current votes"
    assert (host["votes"] / f"vote_history-{UNSTAKED}.bin.bak").read_text() == "old votes"
    assert "nothing to do" in out


def test_does_nothing_without_a_backup(host):
    vote_file(host, STAKED, ".bak", "staked votes")

    out = run(host)

    assert names(host) == [f"vote_history-{STAKED}.bin.bak"]
    assert "nothing to do" in out


def test_does_nothing_when_the_staked_key_boots(host):
    vote_file(host, UNSTAKED, ".bak", "unstaked votes")
    vote_file(host, STAKED, ".bak", "staked votes")

    out = run(host, boot_key=host["agave"] / "identity.json")

    assert names(host) == [f"vote_history-{STAKED}.bin.bak", f"vote_history-{UNSTAKED}.bin.bak"]
    assert "not the unstaked identity" in out


def test_does_nothing_without_an_unstaked_key(host):
    (host["agave"] / "unstaked-identity.json").unlink()
    vote_file(host, UNSTAKED, ".bak", "unstaked votes")

    out = run(host)

    assert names(host) == [f"vote_history-{UNSTAKED}.bin.bak"]
    assert "no unstaked identity" in out


def test_skips_when_the_public_key_cannot_be_read(host):
    vote_file(host, UNSTAKED, ".bak", "unstaked votes")

    out = run(host, binary="/bin/false")

    assert names(host) == [f"vote_history-{UNSTAKED}.bin.bak"]
    assert "could not read the public key" in out
