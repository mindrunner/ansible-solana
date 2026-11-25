# sys_swapoff

Turns off swap. If swap is active, the role runs `swapoff -a`. It then masks `swap.target` and deletes the swap entries from `/etc/fstab`.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. Your play has to gather facts, because the role reads the swap size from them. Without facts it skips `swapoff -a`.

## Variables

The role has no variables.

## Example

```yaml
- name: Turn off swap
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_swapoff
```
