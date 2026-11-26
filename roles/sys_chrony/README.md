# sys_chrony

Replaces systemd-timesyncd with chrony. The role stops and disables systemd-timesyncd if the host has it, installs chrony and writes `/etc/chrony/chrony.conf` (on Arch Linux `/etc/chrony.conf`) with the NTP servers you prefer and the pools you list. A change to that file restarts chrony.

## Requirements

Runs on Ubuntu 24.04 and 26.04, on Debian 13 and on Arch Linux, where the unit is called `chronyd`.

## Variables

You have to set at least one time source. Both lists are empty by default, and the role fails if they stay empty.

- `sys_chrony_preferred_servers`: NTP servers that chrony prefers over the pools.
- `sys_chrony_pools`: NTP pools. If you want the public NTP pool, https://www.ntppool.org/en/use.html says which name to use.

`ansible-doc -t role mindrunner.solana.sys_chrony` lists the variables.

## Example

```yaml
- name: Set up chrony
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_chrony
      vars:
        sys_chrony_preferred_servers:
          - ntp1.example.com
        sys_chrony_pools:
          - pool.example.com
```
