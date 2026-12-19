"""Checks the lock of validator-bonds-maintain.sh in app_marinade_bond.

The script runs as the Solana user. On Arch Linux /run/lock is root-only
(0755), so the lock lives in a directory the role makes for that user. The
tests render the script with plain Jinja2, cut it after the flock line and run
that part against a temporary lock directory.
"""

import os
import pathlib
import shlex
import signal
import subprocess

import jinja2
import pytest
import yaml

ROLE = pathlib.Path(__file__).resolve().parents[2] / "roles" / "app_marinade_bond"
TEMPLATE = ROLE / "templates" / "validator-bonds-maintain.sh.j2"
VARS = yaml.safe_load((ROLE / "vars" / "main.yaml").read_text())
LOCK_DIR = VARS["_app_marinade_bond_lock_dir"]


def render(lock_dir):
    env = jinja2.Environment(keep_trailing_newline=True, undefined=jinja2.Undefined)
    env.filters["quote"] = lambda value: shlex.quote(str(value))
    return env.from_string(TEMPLATE.read_text()).render(_app_marinade_bond_lock_dir=str(lock_dir))


def lock_part(lock_dir):
    """The script up to and including its flock line, then a marker."""
    lines = render(lock_dir).splitlines()
    end = next(i for i, line in enumerate(lines) if line.startswith("flock "))
    head = [line for line in lines[: end + 1] if not line.startswith("export PATH=")]
    return "\n".join(head + ['echo "got the lock"']) + "\n"


@pytest.fixture
def script(tmp_path):
    lock_dir = tmp_path / "lockdir"
    lock_dir.mkdir()
    path = tmp_path / "lock-part.sh"
    path.write_text(lock_part(lock_dir))
    path.chmod(0o755)
    return {"path": path, "lock": lock_dir / "validator-bonds-maintain.lock"}


def test_lock_is_not_in_run_lock():
    assert not LOCK_DIR.startswith("/run/lock")
    assert "/run/lock" not in TEMPLATE.read_text()
    assert f"LOCKFILE={LOCK_DIR}/validator-bonds-maintain.lock" in render(LOCK_DIR)


def test_tasks_make_and_remove_the_lock_directory():
    present = yaml.safe_load((ROLE / "tasks" / "present.yaml").read_text())
    absent = yaml.safe_load((ROLE / "tasks" / "absent.yaml").read_text())

    tmpfiles = next(t for t in present if t["name"] == "Install the tmpfiles.d entry of the lock directory")
    assert tmpfiles["ansible.builtin.copy"]["dest"] == "/etc/tmpfiles.d/validator-bonds-maintain.conf"
    entry = tmpfiles["ansible.builtin.copy"]["content"].splitlines()[-1].split()
    assert entry == [
        "d",
        "{{",
        "_app_marinade_bond_lock_dir",
        "}}",
        "0750",
        "{{",
        "app_marinade_bond_user",
        "}}",
        "{{",
        "app_marinade_bond_group",
        "}}",
        "-",
    ]

    directory = next(t for t in present if t["name"] == "Create the lock directory")
    assert directory["ansible.builtin.file"]["path"] == "{{ _app_marinade_bond_lock_dir }}"
    assert directory["ansible.builtin.file"]["owner"] == "{{ app_marinade_bond_user }}"

    removed = next(t for t in absent if t["name"] == "Remove the files of the bond maintenance")["loop"]
    assert "/etc/tmpfiles.d/validator-bonds-maintain.conf" in removed
    assert "{{ _app_marinade_bond_lock_dir }}" in removed


def test_takes_the_lock_when_free(script):
    result = subprocess.run([str(script["path"])], capture_output=True, text=True, check=True)
    assert "got the lock" in result.stdout
    assert script["lock"].exists()


def test_exits_cleanly_while_another_run_holds_the_lock(script):
    holder = subprocess.Popen(
        ["flock", str(script["lock"]), "sh", "-c", "echo held; sleep 30"],
        stdout=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )
    try:
        assert holder.stdout.readline().strip() == "held"
        result = subprocess.run([str(script["path"])], capture_output=True, text=True, check=True)
        assert "Another run in progress" in result.stdout
        assert "got the lock" not in result.stdout
    finally:
        # flock forks sh, which holds the lock too: end the whole group.
        os.killpg(holder.pid, signal.SIGKILL)
        holder.wait()
