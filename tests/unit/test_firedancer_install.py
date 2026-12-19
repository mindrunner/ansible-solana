"""Exercise the release extractor and the root/user boundary without a running validator."""

import io
from pathlib import Path
import runpy
import shlex
import subprocess
import tarfile

import jinja2
import pytest
import yaml


ROLE = Path(__file__).resolve().parents[2] / "roles/firedancer_dist"
BIN = "/usr/local/libexec/firedancer"
EXTRACT = runpy.run_path(str(ROLE / "files/extract-binary.py"))["extract"]
INSTALL = yaml.safe_load((ROLE / "tasks/install.yaml").read_text())


def archive(root, entries):
    path = root / "release.tgz"
    with tarfile.open(path, "w:gz") as bundle:
        for name, kind in entries:
            member = tarfile.TarInfo(name)
            member.type = kind
            member.mode = 0o755
            if kind == tarfile.REGTYPE:
                member.size = 4
                bundle.addfile(member, io.BytesIO(b"node"))
            else:
                member.linkname = "other"
                bundle.addfile(member)
    return path


@pytest.mark.parametrize("binary", ["firedancer", "firedancer-dev"])
def test_extract_exactly_the_service_binary(tmp_path, binary):
    source = archive(tmp_path, [("./solana-release/bin/" + binary, tarfile.REGTYPE),
                                ("./solana-release/bin/other", tarfile.REGTYPE)])
    target = tmp_path / "binary"
    EXTRACT(source, binary, target)
    assert target.read_bytes() == b"node"
    assert target.stat().st_mode & 0o777 == 0o755
    assert not (tmp_path / "solana-release").exists()
    with pytest.raises(FileExistsError):
        EXTRACT(source, binary, target)


@pytest.mark.parametrize("kinds", [[], [tarfile.SYMTYPE], [tarfile.LNKTYPE],
                                   [tarfile.REGTYPE, tarfile.REGTYPE]])
def test_reject_ambiguous_missing_or_linked_binary(tmp_path, kinds):
    source = archive(tmp_path, [("solana-release/bin/firedancer", k) for k in kinds])
    with pytest.raises(ValueError):
        EXTRACT(source, "firedancer", tmp_path / "binary")
    assert not (tmp_path / "binary").exists()


@pytest.mark.parametrize("suffix", ["", "-znver5"])
def test_cpu_suffix_once(suffix):
    artifact = INSTALL[0]["ansible.builtin.set_fact"]["_firedancer_dist_artifact"]
    assert jinja2.Template(artifact).render(
        firedancer_dist_version="v26.12.0-firedancer" + suffix,
        firedancer_dist_cpu_arch="znver5",
    ) == "v26.12.0-firedancer-znver5"


def test_only_node_user_unpacks_the_full_release():
    release = next(task for task in INSTALL if "block" in task)
    unpack = next(task for task in release["block"] if "block" in task)
    assert unpack["become"] and unpack["become_user"] == "{{ firedancer_dist_user }}"
    assert any("ansible.builtin.unarchive" in task for task in unpack["block"])
    copy = next(task["ansible.builtin.copy"] for task in release["block"] if "ansible.builtin.copy" in task)
    assert copy["dest"] == BIN + "/firedancer" and copy["owner"] == "root"
    assert copy["src"] == "{{ _firedancer_dist_stage.path }}/binary"
    assert release["always"][0]["ansible.builtin.file"]["state"] == "absent"


def test_retry_reloads_units_before_removing_old_scripts():
    tasks = yaml.safe_load((ROLE / "tasks/present.yaml").read_text())
    unit, = [task for task in tasks if task.get("ansible.builtin.template", {}).get("dest")
             == "/etc/systemd/system/firedancer.service"]
    cleanup, = [task for task in tasks if "fd-init.sh" in task.get("loop", [])]
    assert cleanup["ansible.builtin.file"]["state"] == "absent"
    # A previous attempt may have written the unit without running its handler.
    assert any(task.get("ansible.builtin.systemd_service", {}).get("daemon_reload") is True
               and "when" not in task for task in tasks[tasks.index(unit) + 1:tasks.index(cleanup)])


@pytest.mark.parametrize("snapshot", [True, False])
def test_root_stages_have_no_dependency_on_node_home(snapshot):
    env = jinja2.Environment(loader=jinja2.FileSystemLoader(ROLE / "templates"), undefined=jinja2.StrictUndefined)
    env.filters["bool"] = bool
    unit = env.get_template("service/firedancer.service.j2").render(
        firedancer_dist_restart_policy="always", firedancer_dist_user="sol",
        firedancer_dist_get_snapshot_path="/home/sol/.local/bin/get-snapshot",
        firedancer_dist_metrics_config="", firedancer_dist_get_snapshot_enabled=snapshot,
    )
    actions = [shlex.split(line.partition("=")[2]) for line in unit.splitlines() if line.startswith("Exec")]
    assert "WorkingDirectory=" + BIN in unit
    assert 'Environment="PATH=/usr/sbin:/usr/bin:/sbin:/bin"' in unit
    assert actions[-4] == ["/usr/sbin/runuser", "-u", "sol", "--", BIN + "/fd-vote-history-restore.sh"]
    if snapshot:
        assert actions[0][:4] == ["/usr/sbin/runuser", "-u", "sol", "--"]
    assert actions[-3:] == [[BIN + "/" + s] for s in ("fd-init.sh", "run-node.sh", "fd-fini.sh")]
    for name in ("bin/fd-init.sh", "bin/fd-fini.sh", "entrypoint/firedancer-validator.sh"):
        script = env.get_template(name + ".j2").render(firedancer_dist_disabled_cpus=[5], firedancer_dist_run_args="")
        assert "/home/" not in script and "sudo" not in script
        assert BIN + "/firedancer " in script and "--config /etc/firedancer/config.toml" in script
        subprocess.run(["bash", "-n"], input=script, text=True, check=True)
