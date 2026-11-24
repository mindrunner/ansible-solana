# sys_modprobe_blacklist

Blacklists kernel modules. Every module in the list gets the file `/etc/modprobe.d/blacklist-<module>.conf`, and the role then tries to unload it with `rmmod`. You cannot unload a module that is in use (it stays loaded until the next reboot), so the role does not fail when `rmmod` does.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. Unloading needs `rmmod` from the `kmod` package.

## Variables

- `sys_modprobe_blacklist_modules`: the modules you want to blacklist. With the default, an empty list, the role changes nothing.
- `sys_modprobe_blacklist_state`: set it to `absent` to delete the files of the listed modules. No module is loaded or unloaded in that case. The default is `present`.

`ansible-doc -t role mindrunner.solana.sys_modprobe_blacklist` lists the variables.

## Example

```yaml
- name: Blacklist kernel modules
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_modprobe_blacklist
      vars:
        sys_modprobe_blacklist_modules:
          - pcspkr
```
