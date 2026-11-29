# sys_sysctl

Sets kernel parameters with sysctl. The role writes the entries of `sys_sysctl_settings` to one sysctl file. It loads that file with `sysctl -p` when an entry in the file or its value in the running kernel differs from what you set. If you set no variable, the role does nothing.

## Requirements

Runs on Ubuntu 24.04 and 26.04, on Debian 13 and on Arch Linux. Needs the `ansible.posix` collection.

## Variables

- `sys_sysctl_settings`: the kernel parameters. Each item has a `name`, a `value` and an optional `state` (`present` or `absent`, default `present`).
- `sys_sysctl_file`: the file the entries go to. The default is `/etc/sysctl.d/99-sysctl.conf`.

If you delete an item from the list, its line is still in the file. To take the line out, leave the item in the list and set `state: absent`. The kernel still has the old value afterwards.

Nothing has to be set. `ansible-doc -t role mindrunner.solana.sys_sysctl` lists the variables.

## Example

```yaml
- name: Set kernel parameters
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_sysctl
      vars:
        sys_sysctl_settings:
          - name: vm.swappiness
            value: "10"
          - name: net.core.somaxconn
            value: "4096"
          - name: kernel.panic
            state: absent
```
