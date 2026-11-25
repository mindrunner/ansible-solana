# sys_rsyslog

Keeps the messages of chosen programs out of the log files that rsyslog writes. A service that logs a lot to stdout has its output in the journal already. On a distribution that also runs rsyslog, a second copy lands in `/var/log/syslog` and can fill the disk. The role writes one rsyslog rule per program name that discards its messages. The journal keeps them.

On a host without rsyslog the role does nothing.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13.

## Variables

- `sys_rsyslog_drop_programs`: the program names. With the default, an empty list, the role does nothing.

`ansible-doc -t role mindrunner.solana.sys_rsyslog` lists the variables.

## Example

```yaml
- name: Keep a noisy service out of syslog
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_rsyslog
      vars:
        sys_rsyslog_drop_programs:
          - my-service
```
