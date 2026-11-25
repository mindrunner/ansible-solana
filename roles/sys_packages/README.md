# sys_packages

Manages apt packages: installs the ones you list, purges the ones you do not want, and blocks packages that must never come back. On request it upgrades everything that is installed.

A blocked package is purged and gets an apt pin with priority -1, so apt refuses to install it, also as a dependency of another package.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. The role uses apt.

## Variables

Nothing has to be set, and with the defaults the role only updates the package lists.

- `sys_packages_install`: the packages to install. `sys_packages_install_extra` is a second list for a host or group that needs more.
- `sys_packages_purge`: packages to remove with their configuration.
- `sys_packages_blocked`: packages that must never be installed.
- `sys_packages_upgrade_enabled`: upgrade every installed package. Use it in a run of its own.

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
