"""Run rendered HA scripts with simulated services, permissions and identities."""

import fcntl
import subprocess

import jinja2
import pytest
import yaml

from test_app_validator_ha_set_role_vote_history import TEMPLATES, render

MANAGER = "solana-validator-ha.service"
VALIDATOR = "agave.service"


def write_program(path, body):
    path.write_text("#!/bin/bash\nset -eu\n" + body)
    path.chmod(0o755)
    return path


@pytest.fixture
def run(tmp_path):
    """Replace even absolute command paths before running either script."""
    for name in ("solana-keygen", "agave-ledger-tool", "at", "atq", "atrm"):
        write_program(tmp_path / name, "echo passive")
    write_program(tmp_path / "curl", "echo ok")
    write_program(tmp_path / "jq", "echo active")
    for name in ("firedancer", "agave-validator"):
        write_program(tmp_path / name, """
case "$*" in
    keys*) echo passive ;;
    *set-identity*) exit "${SWITCH_RC:-0}" ;;
esac
""")
    record = tmp_path / "calls"
    write_program(tmp_path / "sudo", """
echo "$*" >> "$CALLS"
[[ "$1" == -n ]]
if [[ "$2" == -l ]]; then
    [[ "$3" == /usr/bin/systemctl ]]
else
    [[ "$2" == /usr/bin/systemctl ]]
fi
if [[ -n "${DENY:-}" && "$*" == *"$DENY"* ]]; then exit 1; fi
if [[ -n "${CHECK_LOCK:-}" ]] && flock -n "$HOME/stamp.lock" true; then
    echo "stamp lock missing" >&2
    exit 1
fi
if [[ "$2" != -l && "$*" == *"${STOP_AT:-stop agave.service}"* ]]; then
    touch "$HOME/stopped"
fi
""")
    write_program(tmp_path / "systemctl", """
case "$1" in
    show) echo "${MANAGER_STATE:-loaded}" ;;
    is-active)
        if [[ -f "$HOME/stopped" ]]; then echo inactive; exit 3; fi
        echo active ;;
    *) exit 99 ;;
esac
""")
    write_program(tmp_path / "sleep", "/bin/sleep 0.02")
    shared = {
        "app_validator_ha_home": str(tmp_path),
        "app_validator_ha_solana_bin_dir": str(tmp_path),
        "app_validator_ha_bin_dir": str(tmp_path),
    }

    def invoke(*args, passive=False, firedancer=False, manager=True,
               enabled=True, peers=True, restart=False, **env):
        record.write_text("")
        unit = "firedancer.service" if firedancer else VALIDATOR
        switch = render(**shared, app_validator_ha_unit=unit, _app_validator_ha_firedancer=firedancer,
                        app_validator_ha_manage_authorized_voters=False)
        template = (TEMPLATES / "bin/cluster-halt.sh.j2").read_text()
        engine = jinja2.Environment(undefined=jinja2.StrictUndefined)
        engine.filters["bool"] = bool
        halt = engine.from_string(template).render(
            **shared, app_validator_ha_unit=unit, _app_validator_ha_manager_unit=MANAGER,
            app_validator_ha_cluster_halt_stamp_path=str(tmp_path / "stamp"),
            app_validator_ha_cluster_halt_log_path=str(tmp_path / "events"),
            app_validator_ha_ledger_dir=str(tmp_path), _app_validator_ha_validator_bin="agave-validator",
            app_validator_ha_manager_enabled=manager, app_validator_ha_manager_service_enabled=enabled,
            _app_validator_ha_manager_peers=["peer"] if peers else [], app_validator_ha_cluster_restart=restart,
        )
        for name, script in [("ha-set-role.sh", switch), ("cluster-halt.sh", halt)]:
            # Keep systemctl arguments to the sudo stub intact.
            script = script.replace("/usr/bin/sudo ", str(tmp_path / "sudo") + " ")
            script = script.replace("$(/usr/bin/systemctl ", "$(" + str(tmp_path / "systemctl") + " ")
            assert "/usr/bin/sudo" not in script
            write_program(tmp_path / name, script)
        path = tmp_path / ("ha-set-role.sh" if passive else "cluster-halt.sh")
        result = subprocess.run(
            [path, *args], env=dict(PATH="/usr/bin:/bin", CALLS=str(record), **env),
            capture_output=True, text=True, timeout=5,
        )
        return result, record.read_text().splitlines()

    return invoke


def test_standalone_halt_refreshes_the_identity_switch_before_preflight():
    tasks = TEMPLATES.parent / "tasks"
    standalone = yaml.safe_load((tasks / "cluster-halt.yaml").read_text())
    includes = [t.get("ansible.builtin.include_tasks") for t in standalone]
    assert includes.index("set-role.yaml") < includes.index("cluster-halt-setup.yaml")
    switch = yaml.safe_load((tasks / "set-role.yaml").read_text())
    assert any(t.get("ansible.builtin.template", {}).get("src") == "bin/ha-set-role.sh.j2" for t in switch)


def test_install_acl_before_running_checks_as_validator():
    tasks = yaml.safe_load((TEMPLATES.parent / "tasks/set-role.yaml").read_text())
    acl, = [i for i, t in enumerate(tasks) if t.get("ansible.builtin.package", {}).get("name") == "acl"]
    check, = [i for i, t in enumerate(tasks) if t.get("become_user") == "{{ app_validator_ha_user }}"]
    assert acl < check


@pytest.mark.parametrize("firedancer", [True, False])
def test_normal_demotion_needs_no_privileges(run, firedancer):
    result, calls = run("passive", passive=True, firedancer=firedancer)
    assert result.returncode == 0 and not calls
    assert "Successfully switched to passive" in result.stdout


@pytest.mark.parametrize("firedancer", [True, False])
@pytest.mark.parametrize("deny", ["", "stop"])
def test_failed_demotion_stops_and_reports_failure(run, firedancer, deny):
    unit = "firedancer.service" if firedancer else VALIDATOR
    result, calls = run("passive", passive=True, firedancer=firedancer, SWITCH_RC="1",
                        STOP_AT="stop " + unit, DENY=deny)
    assert result.returncode != 0
    assert calls == ["-n /usr/bin/systemctl stop " + unit]
    assert ("FATAL" if deny else "Emergency stop confirmed") in result.stdout


def test_unconfirmed_stop_is_fatal(run):
    result, _ = run("passive", passive=True, SWITCH_RC="1", STOP_AT="no stop")
    assert result.returncode != 0
    assert "FATAL: could not confirm" in result.stdout


def test_preflight_only_lists_the_actions_it_needs(run):
    result, calls = run("preflight")
    assert result.returncode == 0, result.stderr
    assert calls == ["-n -l /usr/bin/systemctl " + args for args in (
        "stop agave.service", "kill agave.service", "kill -s SIGKILL agave.service",
        "stop " + MANAGER, "disable " + MANAGER, "enable " + MANAGER,
    )]
    denied, _ = run("preflight", DENY="SIGKILL")
    assert denied.returncode != 0
    assert "SIGKILL" in denied.stderr


@pytest.mark.parametrize("settings", [{"manager": False}, {"peers": False}, {"enabled": False}, {"restart": True}])
def test_reset_does_not_enable_an_unmanaged_or_disabled_manager(run, tmp_path, settings):
    stamp = tmp_path / "stamp"
    stamp.touch()
    result, calls = run("reset", **settings)
    assert result.returncode == 0 and not calls and not stamp.exists()
    result, calls = run("preflight", MANAGER_STATE="not-found", **settings)
    assert result.returncode == 0
    assert not any("enable " in c for c in calls)
    if settings.get("peers") is False or settings.get("manager") is False:
        assert not any(MANAGER in c for c in calls)


def test_reset_before_first_install_and_after_failed_enable(run, tmp_path):
    first, calls = run("reset", "--automatic", MANAGER_STATE="not-found")
    assert first.returncode == 0 and not calls
    assert "re-enabled" not in first.stdout
    stamp = tmp_path / "stamp"
    stamp.touch()
    for failure in ({"DENY": "enable"}, {"MANAGER_STATE": "not-found"}, {"MANAGER_STATE": "error"}):
        result, _ = run("reset", "--automatic", **failure)
        assert result.returncode != 0 and stamp.exists()
        assert "re-enabled" not in result.stdout
    ok, calls = run("reset")
    assert ok.returncode == 0 and not stamp.exists()
    assert calls == ["-n /usr/bin/systemctl enable " + MANAGER]


def test_successful_halt_is_idempotent(run, tmp_path):
    result, calls = run("execute")
    assert result.returncode == 0, result.stderr
    assert calls == ["-n /usr/bin/systemctl " + op + MANAGER for op in ("stop ", "disable ")]
    assert (tmp_path / "stamp").read_text() == ""
    repeated, calls = run("execute")
    assert repeated.returncode == 0 and not calls


@pytest.mark.parametrize("state", ["masked", "error", "bad-setting"])
def test_unexpected_manager_state_still_attempts_demotion(run, tmp_path, state):
    preflight, _ = run("preflight", MANAGER_STATE=state)
    assert preflight.returncode != 0
    result, _ = run("execute", MANAGER_STATE=state)
    assert result.returncode != 0
    assert "Successfully switched to passive" in result.stdout
    assert (tmp_path / "stamp").read_text() == "pending\n"


@pytest.mark.parametrize("denied", ["stop", "disable"])
def test_failed_manager_control_does_not_skip_demotion(run, tmp_path, denied):
    result, _ = run("execute", DENY=denied)
    assert result.returncode != 0
    assert "Successfully switched to passive" in result.stdout
    assert (tmp_path / "stamp").read_text() == "pending\n"


def test_halt_and_automatic_reset_hold_the_same_lock_during_systemctl(run, tmp_path):
    for args in [("execute",), ("reset", "--automatic")]:
        result, calls = run(*args, CHECK_LOCK="1")
        assert calls and result.returncode == 0, result.stderr
    assert not (tmp_path / "stamp").exists()


def test_reset_refuses_to_wait_for_a_running_halt(run, tmp_path):
    stamp = tmp_path / "stamp"
    stamp.touch()
    with (tmp_path / "stamp.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        result, calls = run("reset", "--automatic")
        assert result.returncode != 0 and not calls and stamp.exists()
        assert "in progress" in result.stderr


@pytest.mark.parametrize("args", [("status",), ("schedule", "2099-01-01 11:30:00")])
def test_halt_reports_only_queue_metadata(run, tmp_path, args):
    write_program(tmp_path / "atq", """
if [[ $# == 0 ]]; then
    echo "42 Thu Jan 1 11:30:00 2099 a sol"
    exit 0
fi
[[ "$*" == "-o %Y-%m-%dT%H:%M:%S%z" ]] || exit 1
echo "42 2099-01-01T11:30:00+0000 a sol"
echo "43 2099-01-02T11:30:00+0000 a sol"
""")
    write_program(tmp_path / "at", """
if [[ "$1" != -c ]]; then cat >/dev/null; exit 0; fi
echo '#!/bin/sh'
echo 'export TEST_SENTINEL=job_environment'
if [[ "$2" == 42 ]]; then echo '/home/sol/.local/bin/cluster-halt.sh execute'; fi
""")
    write_program(tmp_path / "atrm", 'echo "$1" >> "$HOME/removed"')
    result, _ = run(*args)
    assert result.returncode == 0
    assert "job_environment" not in result.stdout + result.stderr
    assert "cluster-halt.sh execute" not in result.stdout + result.stderr
    assert "scheduled job: 42 2099-01-01T11:30:00+0000\n" in result.stdout
    assert "scheduled job: 43" not in result.stdout
    if args[0] == "schedule":
        assert (tmp_path / "removed").read_text() == "42\n"
        assert "job_environment" not in (tmp_path / "events").read_text()


def test_halt_job_match_consumes_the_entire_script(run, tmp_path):
    write_program(tmp_path / "atq", 'echo "42 2099-01-01T11:30:00+0000 a sol"')
    write_program(tmp_path / "at", """
echo '/home/sol/.local/bin/cluster-halt.sh execute'
printf '%01048576d' 0
""")
    result, _ = run("status")
    assert result.returncode == 0 and "scheduled job: 42 " in result.stdout


@pytest.mark.parametrize("args", [("status",), ("execute",), ("reset", "--automatic")])
def test_pending_notice_requires_ha_shutdown_and_passive_identity(run, tmp_path, args):
    (tmp_path / "stamp").write_text("pending\n")
    result, _ = run(*args)
    notice = result.stdout + result.stderr
    assert "passive identity" in notice and "stopped and disabled" in notice


def test_failed_demotion_blocks_automatic_reset(run, tmp_path):
    result, calls = run("execute", SWITCH_RC="1")
    assert result.returncode != 0
    assert calls[-1] == "-n /usr/bin/systemctl stop agave.service"
    stamp = tmp_path / "stamp"
    for command in [("execute",), ("reset", "--automatic")]:
        result, calls = run(*command)
        assert result.returncode != 0 and not calls
        assert stamp.read_text() == "pending\n"
    result, calls = run("reset")
    assert result.returncode == 0 and not stamp.exists()


@pytest.mark.parametrize("force", [True, False])
def test_stop_validator_rejects_denied_actions(run, force):
    result, calls = run("stop-validator", *(["--force"] if force else []), DENY="agave.service")
    assert result.returncode != 0
    assert calls == ["-n /usr/bin/systemctl " + ("kill" if force else "stop") + " agave.service"]


def test_force_stop_escalates_only_while_active(run):
    result, calls = run("stop-validator", "--force", STOP_AT="SIGKILL")
    assert result.returncode == 0
    assert calls == ["-n /usr/bin/systemctl kill agave.service", "-n /usr/bin/systemctl kill -s SIGKILL agave.service"]
