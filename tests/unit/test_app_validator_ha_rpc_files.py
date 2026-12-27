import json
import subprocess
from pathlib import Path

import pytest
import yaml

ROLE = Path(__file__).resolve().parents[2] / "roles/app_validator_ha"
URLS = ["https://one.example/sentinel-a", "https://two.example/?api-key=sentinel-b"]


def named(name):
    return next(t for t in yaml.safe_load((ROLE / "tasks/manager.yaml").read_text()) if t["name"] == name)


def run(tmp_path, urls, single="", peers=True):
    """Run the file and configuration tasks of the role against a temporary directory."""
    tasks = [
        named("Write the RPC endpoints of the HA manager"),
        named("Write the configuration of the HA manager"),
        named("Look for the files of all RPC endpoints"),
        named("Remove the files of dropped RPC endpoints"),
    ]
    for task in tasks:
        task.pop("notify", None)
        for module in ("ansible.builtin.copy", "ansible.builtin.template"):
            for key in ("owner", "group"):
                task.get(module, {}).pop(key, None)
    tasks[1]["ansible.builtin.template"]["src"] = str(ROLE / "templates/solana-validator-ha-config.yaml.j2")
    play = [
        {
            "hosts": "localhost",
            "connection": "local",
            "gather_facts": False,
            "vars_files": [str(ROLE / "defaults/main.yaml"), str(ROLE / "vars/main.yaml")],
            "tasks": tasks,
        }
    ]
    (tmp_path / "play.yaml").write_text(yaml.safe_dump(play, sort_keys=False))
    config_dir = tmp_path / "config"
    config_dir.mkdir(exist_ok=True)
    extra = {
        "app_validator_ha_manager_config_dir": str(config_dir),
        "app_validator_ha_manager_cluster_rpc_urls": urls,
        "app_validator_ha_rpc_url": single,
        "app_validator_ha_manager_unreachable_peer_enabled": peers,
    }
    result = subprocess.run(
        ["ansible-playbook", "-i", "localhost,", "--diff", "-vv", "-e", json.dumps(extra), str(tmp_path / "play.yaml")],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    return config_dir, result.stdout + result.stderr


@pytest.mark.parametrize("urls, single, expected", [(URLS, "", URLS), ([], URLS[0], URLS[:1])])
def test_configuration_names_only_files(tmp_path, urls, single, expected):
    config_dir, output = run(tmp_path, urls, single)
    text = (config_dir / "solana-validator-ha-config.yaml").read_text()
    entries = yaml.safe_load(text)["cluster"]["rpc_urls"]
    assert "sentinel" not in text
    assert all(e.startswith("file:///") for e in entries)
    files = [Path(e.removeprefix("file://")) for e in entries]
    assert [f.read_text().strip() for f in files] == expected
    assert {f.stat().st_mode & 0o777 for f in files} == {0o600}
    assert "sentinel" not in output


def test_dropped_endpoint_leaves_no_file(tmp_path):
    run(tmp_path, URLS)
    config_dir, _ = run(tmp_path, URLS[:1])
    assert [p.name for p in config_dir.glob("cluster-rpc-url-*")] == ["cluster-rpc-url-0"]


def test_cleanup_leaves_other_files(tmp_path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config/cluster-rpc-url-backup").write_text("mine")
    config_dir, _ = run(tmp_path, URLS)
    assert (config_dir / "cluster-rpc-url-backup").exists()


def test_node_without_peers_keeps_the_files_of_its_configuration(tmp_path):
    run(tmp_path, URLS)
    config_dir, _ = run(tmp_path, URLS[:1], peers=False)
    entries = yaml.safe_load((config_dir / "solana-validator-ha-config.yaml").read_text())["cluster"]["rpc_urls"]
    assert len(entries) == 2
    assert all(Path(e.removeprefix("file://")).exists() for e in entries)


def test_file_entry_is_kept(tmp_path):
    config_dir, _ = run(tmp_path, ["file:///run/secrets/rpc_url", URLS[0]])
    entries = yaml.safe_load((config_dir / "solana-validator-ha-config.yaml").read_text())["cluster"]["rpc_urls"]
    assert entries == ["file:///run/secrets/rpc_url", f"file://{config_dir}/cluster-rpc-url-1"]
    assert not (config_dir / "cluster-rpc-url-0").exists()


def test_rpc_of_the_node_stays_in_the_configuration(tmp_path):
    config_dir, _ = run(tmp_path, [URLS[0], "http://localhost:8899"])
    entries = yaml.safe_load((config_dir / "solana-validator-ha-config.yaml").read_text())["cluster"]["rpc_urls"]
    assert entries == [f"file://{config_dir}/cluster-rpc-url-0", "http://localhost:8899"]
    assert not (config_dir / "cluster-rpc-url-1").exists()


@pytest.mark.parametrize("entry", ["http://localhost:8899", "file:///run/secrets/rpc_url"])
def test_replaced_url_leaves_no_file(tmp_path, entry):
    run(tmp_path, URLS)
    config_dir, _ = run(tmp_path, [URLS[0], entry])
    assert [p.name for p in config_dir.glob("cluster-rpc-url-*")] == ["cluster-rpc-url-0"]


def test_changed_url_restarts_the_manager():
    task = named("Write the RPC endpoints of the HA manager")
    assert task["notify"] == "Restart the validator HA manager"
