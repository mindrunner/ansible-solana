"""Render the start script of the Harmonic scheduler and read the arguments it passes."""

import json
import os
from pathlib import Path
import subprocess

import pytest
import yaml

ROLE = Path(__file__).resolve().parents[2] / "roles/agave_dist"
PROXY = "agave_dist_harmonic_jito_proxy_enabled"
SHARED = "solana_harmonic_jito_proxy_enabled"


def render(tmp_path, settings):
    play = {
        "hosts": "localhost",
        "connection": "local",
        "gather_facts": False,
        "vars": {
            "agave_dist_version": "4.5.2",
            "agave_dist_artifact": "test-build",
            "agave_dist_validator_mode": True,
            "agave_dist_identity_pubkey": "identity",
            "agave_dist_vote_account": "vote",
            "agave_dist_key_fetch_command": "/usr/local/bin/key-fetch",
            "agave_dist_unstaked_identity_keypair": "unstaked",
            "agave_dist_harmonic_scheduler_enabled": True,
            "solana_block_engine_url": "https://engine.example.org",
            "solana_relayer_url": "https://tpu.example.org",
            "solana_jito_config": {
                "tip_payment_program_pubkey": "payment",
                "tip_distribution_program_pubkey": "distribution",
                "merkle_root_upload_authority": "authority",
            },
            "solana_entrypoints": ["entrypoint.example.org:8001"],
            "solana_genesis_config": {"expected_genesis_hash": "test-hash"},
        },
        "tasks": [
            {"ansible.builtin.import_role": {"name": str(ROLE), "tasks_from": "validate"}},
            {
                "ansible.builtin.template": {
                    "src": str(ROLE / "templates/entrypoint/harmonic-scheduler.sh.j2"),
                    "dest": str(tmp_path / "run.sh"),
                }
            },
        ],
    }
    playfile = tmp_path / "play.yaml"
    playfile.write_text(yaml.safe_dump([play]))
    return subprocess.run(
        ["ansible-playbook", "-i", "localhost,", "-e", json.dumps(settings), str(playfile)],
        capture_output=True, text=True,
    )


def arguments(tmp_path, settings):
    result = render(tmp_path, settings)
    assert result.returncode == 0, result.stdout + result.stderr
    stub = tmp_path / "harmonic-scheduler"
    stub.write_text('#!/bin/bash\nprintf "%s\\n" "$@"\n')
    stub.chmod(0o700)
    return subprocess.check_output(
        ["/bin/bash", tmp_path / "run.sh"], env=dict(os.environ, PATH=str(tmp_path)), text=True,
    ).splitlines()


def test_flag_is_left_out_by_default(tmp_path):
    args = arguments(tmp_path, {})
    assert "--jito-proxy" not in args
    assert args[-2:] == ["--num-workers", "8"]


@pytest.mark.parametrize("name", [PROXY, SHARED])
def test_proxy_off(tmp_path, name):
    args = arguments(tmp_path, {name: False})
    assert args[args.index("--jito-proxy") + 1] == "false"
    assert args[-2:] == ["--num-workers", "8"]


def test_old_scheduler_is_refused(tmp_path):
    result = render(tmp_path, {SHARED: False, "agave_dist_version": "4.5.1"})
    assert result.returncode != 0
    assert PROXY in result.stdout
    assert not (tmp_path / "run.sh").exists()


def test_old_client_without_the_scheduler_passes(tmp_path):
    settings = {SHARED: False, "agave_dist_version": "4.5.1", "agave_dist_harmonic_scheduler_enabled": False}
    assert render(tmp_path, settings).returncode == 0
