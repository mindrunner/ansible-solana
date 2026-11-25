# sys_reboot

Reboots the host and waits until it answers again. You can give the role a list of systemd units to stop first. Every run reboots the host, so call the role from a separate playbook and not from the one that provisions your hosts.

## Requirements

Runs on Ubuntu 24.04 and 26.04. The units to stop are systemd units. The play has to reach the host over a remote connection, because the reboot module refuses to run over a local one.

## Variables

Nothing has to be set. You will usually want to look at these two:

- `sys_reboot_stop_units`: systemd units to stop before the reboot, empty by default. A unit that is missing on the host is skipped. If a unit is there but fails to stop, the role fails and the host is not rebooted.
- `sys_reboot_timeout`: seconds to wait for the host to come back, 600 by default.

`ansible-doc -t role mindrunner.solana.sys_reboot` lists the variables.

## Example

```yaml
- name: Reboot the hosts
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_reboot
      vars:
        sys_reboot_stop_units:
          - example.service
```
