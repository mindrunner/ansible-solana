# ops_kernel_build

Prepares a build host to build kernel.org kernels as Debian packages and to publish them to an artifact store, where the `sys_kernel` role installs them from. The role installs the build dependencies and deploys the `build-kernel` script, a base config and the kernel.org signing keys. It does not build anything itself.

`build-kernel <release> [--force] [--jobs N]` downloads the tarball for the release, checks its signature against the shipped keys only, configures it from the base config, builds it at low CPU and IO priority and publishes `linux-<release>-amd64.tar`. The archive holds the `linux-image` and `linux-headers` packages, the final config, `BUILDINFO` and `SHA256SUMS`. A release is `<upstream version>-<tag><n>`, such as `6.18.65-custom1`; bump `<n>` to rebuild the same upstream version with a changed config. The script skips a release the store already has, unless you pass `--force`.

## Requirements

Runs on x86_64 hosts with Ubuntu 24.04 or 26.04 or Debian 13. The build user has to exist. One build needs tens of GB in `ops_kernel_build_root`. The build is generic x86-64, so one artifact runs on any x86_64 host.

The base config `files/config-base-x86_64` is the `.config` of Ubuntu 26.04's generic kernel 7.0.0-44. The script blanks its trusted and revocation key files, which point at Ubuntu's keys, and turns off Rust, `LOCALVERSION_AUTO` and forced module signatures. `make olddefconfig` gives every symbol the base config does not know its upstream default.

The signing keys are those of Greg Kroah-Hartman, Linus Torvalds and Sasha Levin from `git.kernel.org/pub/scm/docs/kernel/pgpkeys.git`.

## Variables

- `ops_kernel_build_user`: the account that runs the builds.
- `ops_kernel_build_storage_mode`: `local` keeps artifacts in `ops_kernel_build_local_storage_dir`, `remote` uploads them with HTTP PUT to `ops_kernel_build_upload_url`.
- `ops_kernel_build_source_name`: the Debian source name of the packages. `sys_kernel_source_name` has to be the same.

The store logins go into netrc files that only the build user can read, never into the script or onto the curl command line. `ansible-doc -t role mindrunner.solana.ops_kernel_build` lists all variables.

## Example

```yaml
- name: Prepare a kernel build host
  hosts: buildhost
  become: true
  roles:
    - role: mindrunner.solana.ops_kernel_build
      vars:
        ops_kernel_build_user: builder
        ops_kernel_build_storage_mode: remote
        ops_kernel_build_upload_url: https://artifacts.example.com/kernel
        ops_kernel_build_download_url: https://artifacts.example.com/kernel
```

Then, as the build user: `~/.local/bin/build-kernel 6.18.65-custom1`.
