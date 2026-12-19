"""Render the actual pacman recipes without downloading vendor packages."""

import pathlib
import shlex
import subprocess

import jinja2
import pytest
import yaml

ROLE = pathlib.Path(__file__).resolve().parents[2] / "roles" / "app_doublezero"
VARS = yaml.safe_load((ROLE / "vars/main.yaml").read_text())


def recipe(item):
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    env.filters.update(quote=shlex.quote, basename=lambda s: pathlib.Path(s).name)
    script = env.from_string((ROLE / "templates/PKGBUILD.j2").read_text()).render(item=item)
    script += '\nprintf "%s\\n" "$pkgname" "$source" "$noextract" "$sha256sums" "${depends[@]}"\n'
    return subprocess.check_output(["bash", "-eu"], input=script, text=True).splitlines()


@pytest.mark.parametrize("network,repo,filename", [
    ("mainnet-beta", "doublezero", "doublezero-mainnet-beta_{version}_amd64.deb"),
    ("testnet", "doublezero-testnet", "doublezero_{version}_linux_amd64.deb"),
])
def test_daemon(network, repo, filename):
    item = VARS["_app_doublezero_arch_daemons"][network]
    name, url, archive, checksum, *deps = recipe(item)
    assert name == f"doublezero-{network}-bin"
    assert archive == filename.format(version=item["version"])
    assert url.startswith(f"https://dl.cloudsmith.io/public/malbeclabs/{repo}/deb/ubuntu/")
    assert url.endswith(f"/doublezero_{item['version']}-1/{archive}")
    assert checksum == item["sha256"]
    assert deps == ["systemd", VARS["_app_doublezero_arch_cli"]["name"]]


def test_shared_cli_uses_main_repository():
    item = VARS["_app_doublezero_arch_cli"]
    name, url, archive, checksum, *_ = recipe(item)
    assert name == "doublezero-solana-bin"
    assert url.startswith("https://dl.cloudsmith.io/public/malbeclabs/doublezero/deb/ubuntu/")
    assert archive == f"doublezero-solana_{item['version']}_linux_amd64.deb"
    assert url.endswith(f"/doublezero-solana_{item['version']}-1/{archive}")
    assert checksum == item["sha256"]
