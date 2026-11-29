# sys_packages

Manages packages with apt or pacman: installs the ones you list, purges the ones you do not want, and blocks packages that must never come back. On request it upgrades everything that is installed.

On apt hosts a blocked package is purged and gets an apt pin with priority -1, so apt refuses to install it, also as a dependency of another package. pacman has no such pin: on Arch Linux the role removes a blocked package and adds it to `IgnorePkg` in `/etc/pacman.conf`, so upgrades skip it and pacman asks before it installs it.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13 with apt, and on Arch Linux with pacman. The package names differ between the two, so an inventory that has both needs a list per distro.

On Arch Linux the role refreshes the package databases when they are older than `sys_packages_cache_valid_time` and then installs without upgrading the rest of the system. Run the upgrade regularly, because Arch does not support partial upgrades.

## Variables

Nothing has to be set, and with the defaults the role only updates the package lists.

- `sys_packages_install`: the packages to install. `sys_packages_install_extra` is a second list for a host or group that needs more.
- `sys_packages_purge`: packages to remove with their configuration.
- `sys_packages_blocked`: packages that must never be installed.
- `sys_packages_upgrade_enabled`: upgrade every installed package. Use it in a run of its own.

On Arch Linux there is more:

- `sys_packages_aur_install` and `sys_packages_aur_install_extra`: packages from the AUR. The role installs `base-devel`, `git` and yay, and builds as `sys_packages_aur_user` (by default `ansible_user`). yay calls `sudo pacman` and cannot pass a password, so that account gets a sudoers rule for `/usr/bin/pacman` without a password, in `sys_packages_aur_sudoers_file`. Needs the collection `kewlfft.aur`.
- `sys_packages_drift_report_enabled`: print the explicitly installed packages that no list names, and the listed ones that are missing.
- `sys_packages_enforce_enabled`: remove the explicitly installed packages that no list names. `sys_packages_enforce_keep` and `sys_packages_enforce_keep_regex` (by default the kernels) are never removed, and the role stops when it would remove more than `sys_packages_enforce_max_removals`. List the packages that other roles install in `sys_packages_enforce_keep`, or a full run removes them here and installs them again later.

`ansible-doc -t role mindrunner.solana.sys_packages` lists the variables.

## Example

```yaml
- name: Manage the packages
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_packages
      vars:
        sys_packages_install:
          - curl
          - htop
          - jq
        sys_packages_purge:
          - snapd
        sys_packages_blocked:
          - needrestart
```
