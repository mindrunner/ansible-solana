"""Evaluate the actual restart handler conditions without calling systemd."""

from pathlib import Path

from ansible.template import Templar, trust_as_template
import pytest
import yaml


ROLE = Path(__file__).resolve().parents[2] / "roles" / "app_validator_ha"


@pytest.mark.parametrize(
    "stamp, cluster_restart, should_restart",
    [
        (True, False, False),
        (False, True, False),
        (False, False, True),
    ],
)
def test_manager_upgrade(stamp, cluster_restart, should_restart):
    handlers = yaml.safe_load((ROLE / "handlers/main.yaml").read_text())
    restart, = [h for h in handlers if h["ansible.builtin.systemd_service"].get("state") == "restarted"]
    tasks = yaml.safe_load((ROLE / "tasks/manager.yaml").read_text())
    upgrades = {
        task["name"] for task in tasks if task.get("notify") == restart["name"]
    }
    assert {"Install the HA manager binary", "Write the configuration of the HA manager"} <= upgrades

    templar = Templar(variables={
        "app_validator_ha_manager_service_enabled": True,
        "_app_validator_ha_manager_peers": ["peer"],
        "_app_validator_ha_manager_unit_file": {"stat": {"exists": True}},
        "_app_validator_ha_cluster_halt_stamp": {"stat": {"exists": stamp}},
        "app_validator_ha_cluster_restart": cluster_restart,
        "ansible_check_mode": False,
    })
    allowed = all(templar.evaluate_conditional(trust_as_template(expr)) for expr in restart["when"])
    assert allowed is should_restart
