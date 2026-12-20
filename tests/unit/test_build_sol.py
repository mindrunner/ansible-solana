"""Exercise build_sol scripts without cloning or compiling a client."""

import os
from pathlib import Path
import subprocess
import tarfile

from ansible.plugins.filter.core import to_bool
import jinja2
import pytest


TEMPLATES = Path(__file__).resolve().parents[2] / "roles/build_sol/templates"


def script(path, body):
    path.write_text("#!/bin/bash\nset -eu\n" + body)
    path.chmod(0o755)


def render(path, **variables):
    template = (TEMPLATES / f"{path.name}.j2").read_text()
    env = jinja2.Environment(undefined=jinja2.StrictUndefined)
    env.filters["bool"] = to_bool
    path.write_text(env.from_string(template).render(
        build_sol_build_user="build",
        **variables,
    ))
    path.chmod(0o755)
    script(path.parent / "rustc", 'echo "native (currently znver5)"')
    script(path.parent / "ensure-rust-toolchain", "exit 0")
    return path


@pytest.mark.parametrize(
    "mode,family,headers,apt_error",
    [
        ("local", "Archlinux", False, False),
        ("remote", "Debian", True, False),
        ("local", "Archlinux", True, False),
        ("local", "Archlinux", True, True),
    ],
)
def test_firedancer_build(tmp_path, mode, family, headers, apt_error):
    store = tmp_path / "local artifacts"
    store.mkdir()
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    archive = (store if mode == "local" else tmp_path) / "v4.3.0-agave-znver5.tgz"
    base = tmp_path / "solana"
    base.write_text("agave")
    with tarfile.open(archive, "w:gz") as tgz:
        tgz.add(base, "solana-release/bin/solana")

    build = render(
        scripts / "build-firedancer",
        build_sol_firedancer_flavors=[{"name": "firedancer", "repo": "stub"}],
        build_sol_firedancer_cc="clang",
        build_sol_arch_firedancer_debian13=headers,
        ansible_facts={"os_family": family},
        build_sol_download_url="https://artifacts.example.invalid",
        build_sol_local_storage_dir=str(store),
        build_sol_storage_mode=mode,
    )
    script(
        scripts / "git",
        """if [[ "$1" == clone ]]; then
  mkdir -p "$4/opt/lib"
  touch "$4/deps.sh"
  chmod +x "$4/deps.sh"
fi
""",
    )
    script(
        scripts / "apt-get",
        """grep -qF 'signed-by=/usr/share/keyrings/debian-archive-keyring.gpg' etc/apt/sources.list
echo "$*" >> "$HOME/apt"
if [[ "$APT_ERROR" == "True" ]]; then exit 100; fi
if [[ "$*" == *"download libc6-dev linux-libc-dev" ]]; then touch libc6-dev.deb linux-libc-dev.deb; fi
""",
    )
    script(scripts / "dpkg-deb", 'test -f "$2"; mkdir -p usr/include; touch "usr/include/$2"')
    script(
        scripts / "make",
        """if [[ "$USE_DEBIAN" == "True" ]]; then
  test -f "${C_INCLUDE_PATH##*:}/libc6-dev.deb"
  test -f "${C_INCLUDE_PATH##*:}/linux-libc-dev.deb"
  test "${C_INCLUDE_PATH%%:*}" = "${C_INCLUDE_PATH##*:}/x86_64-linux-gnu"
fi
mkdir -p build/native/clang/bin
echo fd > build/native/clang/bin/firedancer
""",
    )
    script(scripts / "sol-release", 'cp -r "$2/$1/solana-release/bin" "$HOME/result"')
    script(
        scripts / "curl",
        """echo "$*" >> "$HOME/requests"
if [[ "$*" == *--head* ]]; then
  [[ "${!#}" == "https://artifacts.example.invalid/v4.3.0-agave-znver5.tgz" ]]
else
  [[ "$4" == -o && "$6" == "https://artifacts.example.invalid/v4.3.0-agave-znver5.tgz" ]]
  cp "$HOME/v4.3.0-agave-znver5.tgz" "$5"
fi
""",
    )
    use_debian = headers and family == "Archlinux"
    result = subprocess.run(
        [build, "26.12.0", "firedancer", "--agave-version", "4.3.0"],
        cwd=tmp_path,
        env={
            **os.environ,
            "PATH": f"{scripts}:{os.environ['PATH']}",
            "HOME": str(tmp_path),
            "USE_DEBIAN": str(use_debian),
            "APT_ERROR": str(apt_error),
        },
    )
    assert (tmp_path / "apt").exists() == use_debian
    if apt_error:
        assert result.returncode == 100
        assert not (tmp_path / "result").exists()
        return
    assert result.returncode == 0
    assert (tmp_path / "result/solana").read_text() == "agave"
    assert (tmp_path / "result/firedancer").read_text().strip() == "fd"
    assert (tmp_path / "requests").exists() == (mode == "remote")


@pytest.mark.parametrize("fail", [False, True])
def test_release_respects_tmpdir_and_cleans_up(tmp_path, fail):
    scratch = tmp_path / "build scratch"
    scratch.mkdir()
    source = tmp_path / "version/solana-release"
    source.mkdir(parents=True)
    (source / "file").write_text("client")
    script(tmp_path / "rustc", 'echo "native (currently znver5)"')
    release = render(
        tmp_path / "sol-release",
        build_sol_local_storage_dir=str(tmp_path / "store"),
        build_sol_storage_mode="remote" if fail else "local",
        build_sol_upload_url="https://artifacts.example.invalid",
    )
    script(tmp_path / "curl", "exit 22")
    result = subprocess.run(
        [release, "version", str(tmp_path), "commit"],
        env={**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "TMPDIR": str(scratch)},
        capture_output=True,
        text=True,
    )
    assert result.returncode == (22 if fail else 0), result.stderr
    archive = Path(result.stdout.splitlines()[0].removeprefix("Creating tarball: "))
    assert archive.parent.parent == scratch
    assert not list(scratch.iterdir())
    if not fail:
        with tarfile.open(tmp_path / "store/version.tgz") as tgz:
            assert tgz.extractfile("./solana-release/file").read() == b"client"


@pytest.mark.parametrize(
    "version,pin,expected",
    [("4.3.0", "", "5.6.1"), ("4.3.0", "5.6.2", "5.6.2"), ("4.5.1", "", "")],
)
def test_agave_base_fills_only_missing_430_cli_pin(tmp_path, version, pin, expected):
    build = render(
        tmp_path / "build-agave",
        build_sol_agave_flavors=[{"name": "vanilla", "repo": "stub", "artifact": "agave", "tag_suffix": ""}],
        build_sol_download_url="",
        build_sol_local_storage_dir=str(tmp_path / "store"),
        build_sol_storage_mode="local",
        build_sol_rustflags="",
    )
    script(tmp_path / "sol-release", "exit 0")
    script(tmp_path / "cargo-install-all.sh", 'cp scripts/spl-token-cli-version.sh "$HOME/result"')
    script(
        tmp_path / "git",
        """if [[ "$1" == clone ]]; then
  mkdir -p "$4/scripts"
  touch "$4/Cargo.toml"
  echo "splTokenCliVersion=$PIN" > "$4/scripts/spl-token-cli-version.sh"
  cp "$HOME/cargo-install-all.sh" "$4/scripts/"
fi
""",
    )
    subprocess.run(
        [build, version, "vanilla"],
        cwd=tmp_path,
        env={**os.environ, "PATH": f"{tmp_path}:{os.environ['PATH']}", "HOME": str(tmp_path), "PIN": pin},
        check=True,
    )
    assert (tmp_path / "result").read_text().strip() == f"splTokenCliVersion={expected}"
