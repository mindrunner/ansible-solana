# sys_network

Adds a host's address in a private network to its netplan file and applies the file. The address goes on the interface itself or, if the network is on a VLAN, on a VLAN sub-interface named `vlan.<id>`. In VLAN mode the role also adds a route to the network through its gateway.

The role rewrites the netplan file and runs `netplan apply` over the connection Ansible uses. It has no rollback.

The role sets the network up once. In VLAN mode it changes nothing once an interface named `vlan.<id>` exists, and in direct mode once the interface has the address. A later change to the address or the route is not applied.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Arch Linux. The host has to be configured with netplan; on Arch Linux that means the `netplan` package with `systemd-networkd`. The role takes the only `*.yaml` file in `/etc/netplan`, or the file you name in `sys_network_netplan_file`.

Needs the `community.general` collection.

## Variables

- `sys_network_address`: required. The IPv4 address of the host in the private network, without a prefix length.
- `sys_network_interface`: required. The interface that carries the private network.
- `sys_network_cidr`: required. The private network, like `192.0.2.0/24`.
- `sys_network_vlan_id`: set it if the network is on a VLAN.
- `sys_network_gateway`: the gateway of the route. The default is the first three octets of the network followed by `.1`.
- `sys_network_route_enabled`: whether the role adds the route. The default is on in VLAN mode and off in direct mode.

`ansible-doc -t role mindrunner.solana.sys_network` lists the variables.

## Example

```yaml
- name: Add the private network
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_network
      vars:
        sys_network_address: 192.0.2.10
        sys_network_interface: eth1
        sys_network_cidr: 192.0.2.0/24
        sys_network_vlan_id: 100
```
