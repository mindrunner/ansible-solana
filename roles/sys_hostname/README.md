# sys_hostname

Sets the system hostname. If you set no variable, the host gets the name it has in the inventory.

## Requirements

Runs on Ubuntu 24.04 and 26.04, on Debian 13 and on Arch Linux.

## Variables

Nothing has to be set. `ansible-doc -t role mindrunner.solana.sys_hostname` lists the variables.

## Example

```yaml
- name: Set the hostname
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_hostname
      vars:
        sys_hostname_name: node1.example.com
```
