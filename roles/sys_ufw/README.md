# sys_ufw

Sets up the ufw firewall. Incoming traffic is denied by default, and the role opens what you list: ports for everyone, ports for single sources, whole interfaces and trusted networks. The SSH port is open to everyone unless you switch that off.

The role only adds rules. A port you take off a list stays open until you run the role once with `sys_ufw_reset_enabled`.

## Requirements

Runs on Ubuntu 24.04 and 26.04, on Debian 13 and on Arch Linux. Needs the `community.general` collection.

If you set `sys_ufw_ssh_public_enabled` to `false`, make sure SSH still reaches the host another way, through a trusted interface, a trusted source or a source rule. Otherwise the run that enables the firewall locks you out.

## Variables

Nothing has to be set.

- `sys_ufw_ports`: ports open to everyone, like `443/tcp` or `8000:8020/udp`.
- `sys_ufw_source_rules`: ports open to one source, as items with `source` and `port`.
- `sys_ufw_trusted_interfaces`: interfaces on which everything is allowed. ufw filters nothing that arrives there.
- `sys_ufw_ssh_public_enabled`: set it to `false` to close the SSH port to the internet.

`ansible-doc -t role mindrunner.solana.sys_ufw` lists the variables.

## Example

```yaml
- name: Set up the firewall
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_ufw
      vars:
        sys_ufw_ports:
          - 443/tcp
          - 8000:8020/udp
        sys_ufw_source_rules:
          - source: 192.0.2.0/24
            port: 9100/tcp
```
