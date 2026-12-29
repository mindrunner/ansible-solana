"""Render the Firedancer config with the role's defaults and read [tiles.bundle]."""

import json
from pathlib import Path
import subprocess
import tomllib

import pytest
import yaml

ROLE = Path(__file__).resolve().parents[2] / "roles/firedancer_dist"
PROXY = "firedancer_dist_harmonic_jito_proxy_enabled"
HARMONIC = "firedancer_dist_harmonic_bundle_enabled"


def play(tmp_path, settings):
    content = {
        "hosts": "localhost",
        "connection": "local",
        "gather_facts": False,
        "vars": yaml.safe_load((ROLE / "defaults/main.yaml").read_text()) | {
            "solana_firedancer_version": "v26.11.5-samba",
            "solana_block_engine_url": "https://engine.example.org",
            "solana_relayer_url": "https://tpu.example.org",
            "solana_jito_config": {
                "tip_payment_program_pubkey": "payment",
                "tip_distribution_program_pubkey": "distribution",
                "merkle_root_upload_authority": "authority",
            },
            "solana_genesis_config": {"expected_genesis_hash": "test-hash", "expected_shred_version": 1},
            "firedancer_dist_validator_mode": True,
            "firedancer_dist_net_interface": "eth0",
            "firedancer_dist_cpu_arch": "znver4",
            "firedancer_dist_download_url": "https://dl.example.org",
            "firedancer_dist_key_fetch_command": "/usr/local/bin/key-fetch",
            "solana_entrypoints": ["entrypoint.example.org:8001"],
            "firedancer_dist_max_accounts": 1000,
            "firedancer_dist_vote_account": "vote",
        },
        "tasks": [
            {"ansible.builtin.import_role": {"name": str(ROLE), "tasks_from": "validate"}},
            {
                "ansible.builtin.template": {
                    "src": str(ROLE / "templates/config/firedancer.config.toml.j2"),
                    "dest": str(tmp_path / "config.toml"),
                }
            },
        ],
    }
    playfile = tmp_path / "play.yaml"
    playfile.write_text(yaml.safe_dump([content]))
    return subprocess.run(
        ["ansible-playbook", "-i", "localhost,", "-e", json.dumps(settings), str(playfile)],
        capture_output=True, text=True,
    )


def bundle(tmp_path, settings):
    result = play(tmp_path, settings)
    assert result.returncode == 0, result.stdout + result.stderr
    return tomllib.loads((tmp_path / "config.toml").read_text())["tiles"]["bundle"]


@pytest.mark.parametrize("settings", [{}, {PROXY: True}])
def test_key_is_left_out_by_default(tmp_path, settings):
    section = bundle(tmp_path, {HARMONIC: True, **settings})
    assert section["harmonic_block_mode"] is True
    assert "jito_proxy" not in section


@pytest.mark.parametrize("name", [PROXY, "solana_harmonic_jito_proxy_enabled"])
def test_proxy_off(tmp_path, name):
    assert bundle(tmp_path, {HARMONIC: True, name: False})["jito_proxy"] is False


def test_key_needs_the_harmonic_block_mode(tmp_path):
    assert "jito_proxy" not in bundle(tmp_path, {HARMONIC: False, PROXY: False})


@pytest.mark.parametrize("version", ["v26.11.4-samba", "v0.1005.40100-harmonic"])
def test_old_build_is_refused(tmp_path, version):
    old = {HARMONIC: True, "firedancer_dist_version": version}
    result = play(tmp_path, {**old, PROXY: False})
    assert result.returncode != 0
    assert PROXY in result.stdout
    assert not (tmp_path / "config.toml").exists()
    assert "jito_proxy" not in bundle(tmp_path, old)


@pytest.mark.parametrize("version", ["v26.12.0-samba", "custom-build"])
def test_newer_and_unversioned_builds_pass(tmp_path, version):
    assert bundle(tmp_path, {HARMONIC: True, PROXY: False, "firedancer_dist_version": version})["jito_proxy"] is False
