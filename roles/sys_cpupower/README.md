# sys_cpupower

Sets the CPU frequency governor, `performance` by default, and sets it again at every boot. On Ubuntu the role uses the `cpufrequtils` package, on Debian the `linux-cpupower` package and on Arch Linux the `cpupower` package, each with a systemd unit. If a tuned daemon is running, the role pins it to a profile with the same governor, so tuned doesn't overwrite the governor at boot.

## Requirements

Runs on Ubuntu 24.04 and 26.04, on Debian 13 and on Arch Linux. On any other distribution it sets no governor and only pins a running tuned daemon. Your play has to gather facts, because the role reads the distribution from them.

If a host has no frequency scaling or doesn't offer the governor you ask for, the role installs the package but sets no governor.

## Variables

Nothing has to be set.

- `sys_cpupower_governor`: the governor you want. The default is `performance`.
- `sys_cpupower_tuned_profile`: the profile for a running tuned daemon. The default is `latency-performance`. If you change the governor, pick a profile that sets the same one.

`ansible-doc -t role mindrunner.solana.sys_cpupower` lists the variables.

## Example

```yaml
- name: Set the CPU frequency governor
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_cpupower
```
