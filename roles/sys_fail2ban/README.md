# sys_fail2ban

Installs fail2ban, then enables and starts its service. The role writes no fail2ban configuration, so you get the jails the distribution package ships. On Ubuntu 24.04 and 26.04 the package enables one jail, `sshd`, in `/etc/fail2ban/jail.d/defaults-debian.conf`.

## Requirements

Runs on Ubuntu 24.04 and 26.04, on Debian 13 and on Arch Linux. Ubuntu has the `fail2ban` package in its `universe` component, so your apt sources have to include `universe`.

## Variables

The role has no variables.

## Example

```yaml
- name: Set up fail2ban
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_fail2ban
```
