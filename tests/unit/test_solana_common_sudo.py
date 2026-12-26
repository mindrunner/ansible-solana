"""Render the node policy without running sudo or changing local accounts."""

import subprocess
from pathlib import Path

import pytest
import yaml
from ansible.template import Templar, trust_as_template

ROLE = Path(__file__).resolve().parents[2] / "roles/solana_common"
TASKS = yaml.safe_load((ROLE / "tasks/sudo.yaml").read_text())
POLICY = trust_as_template((ROLE / "templates/sudoers.j2").read_text())
SYSTEMCTL = "/usr/bin/systemctl"
GUARDS = yaml.safe_load((ROLE / "tasks/main.yaml").read_text())[0]["ansible.builtin.assert"]["that"]


def defaults(role):
    values = yaml.safe_load((ROLE.parent / role / "defaults/main.yaml").read_text())
    return {k: trust_as_template(v) if isinstance(v, str) else v for k, v in values.items()}


def valid(templar):
    return all(templar.evaluate_conditional(trust_as_template(expr)) for expr in GUARDS)


@pytest.mark.parametrize("client", ["agave", "firedancer"])
@pytest.mark.parametrize("validator,restart", [(False, False), (True, False), (True, True)])
def test_complete_policy(client, validator, restart):
    templar = Templar(variables={
        **defaults("solana_common"),
        "solana_common_user": "node_user",
        "solana_common_client": client,
        "solana_common_validator_mode": validator,
        "solana_common_cluster_restart": restart,
    })
    policy = templar.template(POLICY)
    subprocess.run(["visudo", "-cf", "-"], input=policy, text=True, check=True)
    rules = [line for line in policy.splitlines() if line and not line.startswith("#")]
    assert rules.pop(0) == "node_user ALL=(ALL:ALL) !ALL"

    commands = {"/usr/sbin/ufw status verbose"}
    if client == "agave":
        commands.update(f"{SYSTEMCTL} {verb} agave.service" for verb in ("start", "stop", "restart"))
    else:
        commands.add("/usr/local/libexec/firedancer/firedancer watch --config /etc/firedancer/config.toml")
    if validator:
        commands.update(f"{SYSTEMCTL} {verb} {client}.service" for verb in ("stop", "kill", "kill -s SIGKILL"))
        commands.update(f"{SYSTEMCTL} {verb} solana-validator-ha.service" for verb in ("stop", "disable"))
        if not restart:
            commands.add(f"{SYSTEMCTL} enable solana-validator-ha.service")
    assert set(rules) == {f"node_user ALL=(root) NOPASSWD: {command}" for command in commands}


@pytest.mark.parametrize("client", ["agave", "firedancer"])
@pytest.mark.parametrize("enabled", [True, False])
def test_ha_policy_uses_shared_settings(client, enabled):
    unit = "validator-test@1.service"
    templar = Templar(variables={
        **defaults("solana_common"), **defaults("app_validator_ha"),
        "solana_client": client, "solana_validator_mode": True, "solana_unit": unit,
        "solana_ha_manager_service_enabled": enabled,
    })
    assert valid(templar)
    policy = templar.template(POLICY)
    subprocess.run(["visudo", "-cf", "-"], input=policy, text=True, check=True)
    assert templar.template(trust_as_template("{{ app_validator_ha_unit }}")) == unit
    assert templar.template(trust_as_template("{{ app_validator_ha_manager_service_enabled }}")) is enabled
    for action in ("stop", "kill", "kill -s SIGKILL"):
        assert f"{SYSTEMCTL} {action} {unit}" in policy
    assert f"{SYSTEMCTL} kill {client}.service" not in policy
    assert (f"{SYSTEMCTL} enable solana-validator-ha.service" in policy) == enabled


@pytest.mark.parametrize("unit", [
    "validator", "a.service\n", "*.service", "validator?.service", "node[1].service",
    "a.service b.service", "a.service,/usr/bin/id", "/tmp/b.service", "--now.service",
])
def test_invalid_unit_rejected_before_account_changes(unit):
    assert not valid(Templar(variables={**defaults("solana_common"), "solana_unit": unit}))


@pytest.mark.parametrize("user,client", [
    ("root", "agave"), ("ops", "agave"), ("operator", "agave"), ("sol\n", "agave"),
    ("%sudo", "agave"), ("user,other", "agave"), ("sol", "unknown"),
])
def test_bad_input_rejected_before_account_changes(user, client):
    templar = Templar(variables={
        **defaults("solana_common"),
        "ansible_user": "operator", "solana_common_user": user, "solana_common_client": client,
    })
    assert not valid(templar)


@pytest.mark.parametrize("groups,removed", [
    ("sol users systemd-journal sudo", ["sudo"]),
    ("sol wheel systemd-journal admin", ["wheel", "admin"]),
    ("sol users systemd-journal", []),
    (None, []),  # New account in check mode
])
def test_revoke_only_existing_admin_groups(groups, removed):
    read, primary, install, revoke = TASKS
    assert read["ansible.builtin.command"]["argv"] == ["/usr/bin/id", "-Gn", "{{ solana_common_user }}"]
    assert install["ansible.builtin.template"] == {
        "src": "sudoers.j2", "dest": "/etc/sudoers.d/99-solana-node",
        "owner": "root", "group": "root", "mode": "0440", "validate": "visudo -cf %s",
    }
    assert revoke["ansible.builtin.command"]["argv"] == [
        "/usr/bin/gpasswd", "-d", "{{ solana_common_user }}", "{{ item }}",
    ]
    result = {"stdout": groups} if groups else {"skipped": True}
    templar = Templar(variables={"_solana_common_groups": result})
    assert templar.template(trust_as_template(revoke["loop"])) == removed
    for group in [*removed, "sol"]:
        templar = Templar(variables={"_solana_common_primary": {"rc": 0, "stdout": group}})
        assert templar.evaluate_conditional(trust_as_template(primary["failed_when"])) == (group != "sol")
