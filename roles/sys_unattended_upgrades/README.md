# sys_unattended_upgrades

Turns automatic updates with unattended-upgrades on or off. Turned on, the host updates its package lists and installs upgrades once a day, from the origins the distribution configures. On Ubuntu those are the security updates. The role adds a package blacklist and the reboot setting.

Turned off (`sys_unattended_upgrades_state: absent`), the role stops and masks the apt timers and the service, removes the configuration and purges the package. Nothing updates the host on its own then.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. The role uses apt. On Arch Linux, which has no unattended-upgrades, it does nothing, so a play for mixed hosts can keep it.

## Variables

Nothing has to be set. The default turns the updates on.

- `sys_unattended_upgrades_state`: `present` or `absent`.
- `sys_unattended_upgrades_package_blacklist`: packages that are never upgraded automatically, for example a container runtime whose upgrade restarts your containers.
- `sys_unattended_upgrades_automatic_reboot`: the default is `false`, the host never reboots on its own.

`ansible-doc -t role mindrunner.solana.sys_unattended_upgrades` lists the variables.

## Example

```yaml
- name: Turn on automatic security updates
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_unattended_upgrades
      vars:
        sys_unattended_upgrades_package_blacklist:
          - containerd
          - docker
          - runc
```
