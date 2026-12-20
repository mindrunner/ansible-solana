"""Check the config and both callers with a synthetic authenticated URL."""

import json
import os
from pathlib import Path
import subprocess

import jinja2
import pytest
import yaml

ROLE = Path(__file__).resolve().parents[2] / "roles" / "agave_dist"
RPC = "https://rpc.example.org/?apiKey=test-only"


def render(name, **kwargs):
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    env.filters.update(bool=bool, mandatory=lambda value: value, to_json=json.dumps)
    return env.from_string((ROLE / "templates" / name).read_text()).render(
        agave_dist_user="sol", agave_dist_rpc_url=RPC, **kwargs
    )


@pytest.mark.parametrize("ws", ["", "wss://rpc.example.org/?apiKey=test-only"])
def test_private_cli_config(ws):
    task = yaml.safe_load((ROLE / "tasks/main.yaml").read_text())[-1]
    template = task["ansible.builtin.template"]
    assert template["mode"] == "0600"
    assert task["no_log"] and not task["diff"]
    config = yaml.safe_load(render(template["src"], agave_dist_websocket_url=ws, agave_dist_validator_mode=True))
    assert config["json_rpc_url"] == RPC
    assert config["websocket_url"] == ws


@pytest.mark.parametrize("script", ["epoch", "validator-balance"])
def test_cli_callers(tmp_path, script):
    config = tmp_path / "config.yml"
    source = render(f"bin/{script}.j2", agave_dist_vote_account="vote", agave_dist_identity_pubkey="id")
    assert "test-only" not in source
    source = source.replace("/home/sol/.config/solana/cli/config.yml", str(config))
    cli = tmp_path / "solana"
    cli.write_text("""#!/bin/bash
[[ $1 == --config && $2 == "$CONFIG" && $* != *test-only* ]] || exit 1
case "$3" in
  epoch-info) printf 'Epoch: 123\\nEpoch Completed Time (1h)\\n' ;;
  balance) echo '123 SOL' ;;
esac
""")
    cli.chmod(0o700)
    env = dict(os.environ, PATH=f"{tmp_path}:{os.environ['PATH']}", CONFIG=str(config))
    missing = subprocess.run(["bash"], input=source, text=True, env=env, capture_output=True)
    assert missing.returncode != 0
    assert str(config) in missing.stderr
    assert "test-only" not in missing.stderr
    config.write_text(yaml.safe_dump({"json_rpc_url": RPC}))
    result = subprocess.check_output(["bash"], input=source, text=True, env=env)
    if script == "epoch":
        assert json.loads(result) == {"mainnet-beta": {"epoch": 123, "time_remaining": "1h"}}
    else:
        assert result.count("123 SOL") == 2


def test_remove_old_scripts_on_rpc_nodes():
    tasks = yaml.safe_load((ROLE / "tasks/config.yaml").read_text())
    cleanup = next(t for t in tasks if "ansible.builtin.file" in t and "epoch" in t.get("loop", []))
    assert set(cleanup["loop"]) == {"epoch", "validator-balance"}
    assert cleanup["ansible.builtin.file"] == {
        "path": "/home/{{ agave_dist_user }}/.local/bin/{{ item }}",
        "state": "absent",
    }
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    env.filters["bool"] = bool
    should_remove = env.compile_expression(cleanup["when"])
    assert should_remove(agave_dist_validator_mode=False)
    assert not should_remove(agave_dist_validator_mode=True)
