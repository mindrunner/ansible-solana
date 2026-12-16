# build_sol

Installs scripts that build Agave and Firedancer from source and a script that installs a build on a node. `build-agave` and `build-firedancer` clone a release, build it for the CPU of the host and put the result into an artifact store: a directory on the host or a WebDAV server. `mod-install` downloads a build from the store into `~/.local/share/solana/install/releases/` of the node account and makes it the active release. The client roles `agave_dist` and `firedancer_dist` call it.

The role installs rustup for both accounts. The artifact store credentials go into netrc files with mode `0600` in `~/.config/build_sol/`, so they are neither in the scripts nor on a command line.

## Requirements

On Arch Linux, install prebuilt releases only. `mod-install` asks rustc for the CPU model, downloads the archive with `aria2` and unpacks it with `tar` and `gzip`. Ansible uses `acl` to run tasks as the node account. Set `build_sol_packages_enabled: false` if you provide these packages yourself.

To build from source, use Ubuntu 24.04 or 26.04, or Debian 13. The role installs the build dependencies there. Builds take a large host: an Agave build needs about 64 GB of memory and a lot of time. The build account needs `sudo`, because Firedancer's `deps.sh` installs packages.

## Variables

- `build_sol_download_url`: base URL of the artifact store. mod-install downloads from it, and a Firedancer build fetches its Agave base from it. `build_sol_download_user` and `build_sol_download_password` if it needs authentication.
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
    build_sol_download_url: https://artifacts.example.com/sol
    build_sol_upload_url: https://artifacts.example.com/sol
    build_sol_upload_user: upload
    build_sol_upload_password: "{{ vault_artifact_upload_password }}"
  roles:
    - role: mindrunner.solana.build_sol
```
