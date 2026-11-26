# sys_bootloader

Sets the kernel command line. On a host with GRUB the role writes your parameters to `/etc/default/grub` and runs `update-grub`, on Arch Linux `grub-mkconfig -o /boot/grub/grub.cfg`. On a host with systemd-boot it adds them to the `options` line of the selected boot entry and runs `bootctl update`. The parameters take effect at the next boot.

The two paths differ:

- GRUB: your list replaces the whole command line. `GRUB_CMDLINE_LINUX` gets the list and `GRUB_CMDLINE_LINUX_DEFAULT` is emptied.
- systemd-boot: your parameters are added. A parameter that is already in the entry stays, also after you take it off the list. Only the selected entry is changed.

A host that has `/boot/grub` counts as a GRUB host, also when systemd-boot is installed too.

## Requirements

Runs on Ubuntu 24.04 and 26.04, on Debian 13 and on Arch Linux. The host boots with GRUB or systemd-boot; with any other bootloader the role fails.

## Variables

- `sys_bootloader_parameters`: required. The kernel parameters, one per item.

`ansible-doc -t role mindrunner.solana.sys_bootloader` lists the variables.

## Example

```yaml
- name: Set the kernel command line
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_bootloader
      vars:
        sys_bootloader_parameters:
          - loglevel=7
          - transparent_hugepage=never
```
