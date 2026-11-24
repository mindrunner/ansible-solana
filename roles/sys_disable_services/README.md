# sys_disable_services

Stops, disables and masks the systemd units you list. A masked unit cannot be started. The list is empty by default, so the role does nothing until you set it.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13.

## Variables

- `sys_disable_services_units`: the list of units. Write each name with its suffix, as in `example.socket`.

A unit that is missing on the host does not fail the role, but systemd still masks its name. Every other error fails the role.

`ansible-doc -t role mindrunner.solana.sys_disable_services` lists the variables.

## Example

```yaml
- name: Switch off the cloud-init hotplug units
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_disable_services
      vars:
        sys_disable_services_units:
          - cloud-init-hotplugd.socket
          - cloud-init-hotplugd.service
```
