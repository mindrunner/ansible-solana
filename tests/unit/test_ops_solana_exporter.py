from pathlib import Path

import yaml
from jinja2 import Template

ROLE = Path(__file__).resolve().parents[2] / "roles/ops_solana_exporter"


def service(private, inode=1):
    values = yaml.safe_load((ROLE / "defaults/main.yaml").read_text())
    values.update(
        ops_solana_exporter_rpc_url="https://example.org/?key=sentinel",
        ops_solana_exporter_rpc_url_file=private,
        ops_solana_exporter_image="test:latest",
        _ops_solana_exporter_ids={},
        _ops_solana_exporter_rpc_file={"stat": {"inode": inode, "mtime": 1}},
    )
    template = Template((ROLE / "templates/docker-compose.yaml.j2").read_text())
    return yaml.safe_load(template.render(values))["services"]["solana-exporter"]


def test_private_endpoint():
    config = service(True)
    assert "sentinel" not in str(config)
    assert config["command"][:2] == ["-rpc-url-file", "/run/rpc-url"]
    assert config["volumes"] == ["./rpc-url:/run/rpc-url:ro"]
    assert config["labels"] != service(True, 2)["labels"]
    tasks = yaml.safe_load((ROLE / "tasks/main.yaml").read_text())
    task = next(t for t in tasks if "ansible.builtin.copy" in t)
    assert task["no_log"] and not task["diff"]
    assert task["ansible.builtin.copy"]["mode"] == "0600"


def test_legacy_endpoint():
    config = service(False)
    assert config["command"][:2] == ["-rpc-url", "https://example.org/?key=sentinel"]
    assert "volumes" not in config
    tasks = yaml.safe_load((ROLE / "tasks/main.yaml").read_text())
    cleanup = tasks[-1]
    assert cleanup["when"] == "not ops_solana_exporter_rpc_url_file"
    assert cleanup["ansible.builtin.file"] == {
        "path": "{{ ops_solana_exporter_dir }}/rpc-url",
        "state": "absent",
    }
    assert cleanup["no_log"] and not cleanup["diff"]
