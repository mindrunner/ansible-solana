# build_sol

Installs scripts that build Agave and Firedancer from source and a script that installs a build on a node. `build-agave` and `build-firedancer` clone a release, build it for the CPU of the host and put the result into an artifact store: a directory on the host or a WebDAV server. `mod-install` downloads a build from the store into `~/.local/share/solana/install/releases/` of the node account and makes it the active release. The client roles `agave_dist` and `firedancer_dist` call it.

The role installs rustup for both accounts. The artifact store credentials go into netrc files with mode `0600` in `~/.config/build_sol/`, so they are neither in the scripts nor on a command line.

## Requirements

On Arch Linux the role installs the tools for prebuilt releases by default. Set `build_sol_arch_build_enabled: true` on builders to install the compiler toolchain and development libraries with pacman. On Ubuntu 24.04 or 26.04 and Debian 13 it installs the build dependencies by default. Set `build_sol_packages_enabled: false` to manage packages yourself.

An Agave build needs about 64 GB of memory. If `/tmp` is a small tmpfs, set `TMPDIR` to a directory on disk when running the build scripts.

The build account needs `sudo` if Firedancer's `deps.sh` has to install missing packages. Firedancer 26.12.0 checks for `build-essential` on Debian and Ubuntu and `base-devel` on Arch Linux. The role installs `base-devel` on Arch builders.

Check runtime libraries before using an Arch build on Debian 13. `spl-token` 5.7.1 from the Agave 4.5.1 archive and `spl-stake-pool` 3.0.0 both need `libusb-1.0.so.0`. On minimal Debian 13 hosts, install `libusb-1.0-0` if that library is missing.

For Firedancer and Samba on Debian 13, set `build_sol_arch_firedancer_debian13: true` on your Arch builder. Arch headers can require `__inet_pton_chk@GLIBC_2.42`, which Debian 13's glibc 2.41 lacks. The build account fetches `libc6-dev` and `linux-libc-dev` from the signed Debian 13 archive and extracts them under `TMPDIR`. The compiler uses those headers via `C_INCLUDE_PATH` with its usual hardening flags. If you supply your own dependencies, include `apt` and `debian-archive-keyring`.

This option defaults to false. It leaves the artifact name unchanged. Pass `--tag-suffix debian13` if you already have a native build under the same tag.

## Variables

- `build_sol_download_url`: base URL of the artifact store. `mod-install` downloads from this URL. A remote Firedancer build fetches its Agave base here too. In local mode it reads that archive from `build_sol_local_storage_dir`. `build_sol_download_user` and `build_sol_download_password` if it needs authentication.
- `build_sol_storage_mode`: `remote` uploads a build to `build_sol_upload_url` with HTTP PUT, `local` keeps it in `build_sol_local_storage_dir`.
- `build_sol_build_user`: the account that builds, `build` by default. The role creates it as a system account with no login shell if it does not exist; run the build scripts with `become_user`. `solana_user` is the account the node runs under, a shared variable of this collection.
- `build_sol_agave_flavors` and `build_sol_firedancer_flavors`: the forks the scripts know. The defaults are the upstream repositories. A flavor is a clone URL, a tag scheme and an artifact name, so a fork such as Jito's needs no change to the scripts:

  ```yaml
  build_sol_agave_flavors:
    - name: vanilla
      repo: https://github.com/anza-xyz/agave.git
      tag_suffix: ""
      artifact: agave
    - name: jito
      repo: https://github.com/jito-foundation/jito-solana.git
      tag_suffix: -jito
      artifact: jito
  ```

- `build_sol_patch_files`: patch files on the controller for `--patch`.

`ansible-doc -t role mindrunner.solana.build_sol` lists the variables.

Usage on the host, as the build account:

```sh
build-agave 4.4.0 vanilla                         # -> v4.4.0-agave-<cpu>
build-agave 4.4.0 vanilla --patch fix.patch       # -> v4.4.0-agave-p<hash>-<cpu>
build-agave 4.4.0 custom --repo URL --ref REF     # -> v4.4.0-custom-REF-<cpu>
build-firedancer 1.0.0 firedancer --agave-version 4.1.0
build-spl-stake-pool
```

A build that is already in the store is skipped unless `--force` is given. `<cpu>` is what rustc reports as the native CPU. As the node account, `mod-install v4.4.0-agave-<cpu> --force` installs a build.

## Example

```yaml
- name: Build hosts
  hosts: builders
  become: true
  vars:
    build_sol_arch_build_enabled: true
    build_sol_download_url: https://artifacts.example.com/sol
    build_sol_upload_url: https://artifacts.example.com/sol
    build_sol_upload_user: upload
    build_sol_upload_password: "{{ vault_artifact_upload_password }}"
  roles:
    - role: mindrunner.solana.build_sol
```
