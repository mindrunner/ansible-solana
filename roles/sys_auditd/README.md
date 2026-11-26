# sys_auditd

Installs auditd and writes one rules file. The rules watch the identity files, the sudo, sshd, systemd and cron configuration and root's SSH directory, and they log kernel module loading and every program start with a real UID of 1000 or higher and an effective UID of 0. On Ubuntu and Debian the role also enables the syslog plugin, so you get the audit events in syslog too.

## Requirements

Runs on Ubuntu 24.04 and 26.04, on Debian 13 and on Arch Linux. Arch Linux has no `audisp-syslog` plugin, so there the events stay in `/var/log/audit/audit.log`. The role enables the package's `audit-rules.service` there, which loads the rules at boot.

If a host was booted with `audit=0` or `audit=off` on the kernel command line, the role skips all its tasks there. The packaged `auditd.service` has a start condition against both values.

## Variables

Nothing has to be set. You will usually want these:

- `sys_auditd_extra_watched_dirs`: directories you want watched on top of the default list, for example the one with the keys of a service account.
- `sys_auditd_rules_file`: name of the rules file in `/etc/audit/rules.d`.
- `sys_auditd_syscall_rules_enabled`: set it to `false` to leave out the two syscall rules.

Only a directory that is there when the role runs gets a watch. If another role adds the directory later, you get the watch with the next run of this role.

`ansible-doc -t role mindrunner.solana.sys_auditd` lists the variables.

## Example

```yaml
- name: Set up auditd
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_auditd
      vars:
        sys_auditd_extra_watched_dirs:
          - path: /srv/app/keys
            perm: rwa
            key: app_keys
```
