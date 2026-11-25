# sys_bond

Joins network interfaces into one bond with netplan. The role adds the bond to the host's netplan file and runs `netplan apply`. It gives the bond the addresses, MTU, name servers, gateways and routes of the first member that has static addresses. A member keeps only `match`, `set-name`, `mtu` and `optional` under `ethernets`, because its addresses, routes and name servers are on the bond afterwards. Interfaces that are not members stay as they are.

You run this role over the same connection whose network configuration it replaces, and it has no rollback. After `netplan apply` the role waits for the host to answer again and fails if the host does not come back. A backup copy of the old netplan file is left next to the new one in `/etc/netplan`, but the role does not restore it for you.

If the host already has an interface with the bond's name, the role does nothing. You cannot use it to change a bond later: another member list or other parameters are not applied.

## Requirements

Runs on Ubuntu 24.04 and 26.04. The host has to be configured with netplan. Of the files in `sys_bond_netplan_files`, one and only one has to be there, and one of the members needs static addresses in it.

## Variables

- `sys_bond_interfaces`: required. The interfaces that form the bond.
- `sys_bond_name`: the name of the bond interface. The default is `bond0`.
- `sys_bond_mode`: the bonding mode. The default is `802.3ad`.
- `sys_bond_netplan_files`: set it if your netplan file is not one of `99-static-conf.yaml`, `50-cloud-init.yaml` or `01-netcfg.yaml` in `/etc/netplan`.

`ansible-doc -t role mindrunner.solana.sys_bond` lists the variables.

## Example

```yaml
- name: Bond the network interfaces
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_bond
      vars:
        sys_bond_interfaces:
          - eth0
          - eth1
```
