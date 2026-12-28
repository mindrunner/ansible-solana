"""Render the Agave start script locally with the role's defaults and checks."""

import json
import os
from pathlib import Path
import subprocess

import pytest
import yaml

ROLE = Path(__file__).resolve().parents[2] / "roles/agave_dist"
LIMIT = "agave_dist_log_messages_bytes_limit"


def render(tmp_path, settings):
    play = {
        "hosts": "localhost",
        "connection": "local",
        "gather_facts": False,
        "vars": {
            "agave_dist_version": "4.5.2",
            "agave_dist_artifact": "test-build",
            "solana_entrypoints": ["entrypoint.example.org:8001"],
            "solana_genesis_config": {"expected_genesis_hash": "test-hash"},
        },
        "tasks": [
            {"ansible.builtin.import_role": {"name": str(ROLE), "tasks_from": "validate"}},
            {
                "ansible.builtin.template": {
                    "src": str(ROLE / "templates/entrypoint/validator.sh.j2"),
                    "dest": str(tmp_path / "run-node.sh"),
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


@pytest.mark.parametrize("settings", [{}, {LIMIT: 65536}])
def test_log_limit(tmp_path, settings):
    result = render(tmp_path, settings)
    assert result.returncode == 0, result.stdout + result.stderr
    validator = tmp_path / "agave-validator"
    validator.write_text('#!/bin/bash\nprintf "%s\\n" "$@"\n')
    validator.chmod(0o700)
    args = subprocess.check_output(
        ["/bin/bash", tmp_path / "run-node.sh"],
        env=dict(os.environ, PATH=str(tmp_path)), text=True,
    ).splitlines()
    flag = "--log-messages-bytes-limit"
    if LIMIT in settings:
        assert args.count(flag) == 1
        assert args[args.index(flag) + 1] == str(settings[LIMIT])
    else:
        assert flag not in args
    assert "--no-voting" in args


@pytest.mark.parametrize("limit", [0, -1, True, 1.5, "65536", "12 extra", 2**64])
def test_bad_limit(tmp_path, limit):
    result = render(tmp_path, {LIMIT: limit})
    assert result.returncode != 0
    assert LIMIT in result.stdout
    assert not (tmp_path / "run-node.sh").exists()
