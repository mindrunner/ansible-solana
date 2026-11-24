# sys_ring_buffers

Sets the RX and TX ring buffer sizes of network interfaces with `ethtool -G`, and a systemd unit sets them again at every boot. If you give no list, every physical interface gets the largest size its hardware reports, rounded down to a power of two. The role fails when an interface rejects a size.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. The role installs the `ethtool` package.

## Variables

Nothing has to be set.

- `sys_ring_buffers_interfaces`: set it if you want other sizes or only some interfaces. Each item names one interface with its sizes, like `{ interface: eth0, rx: 4096, tx: 4096 }`.

`ansible-doc -t role mindrunner.solana.sys_ring_buffers` lists the variables.

## Example

```yaml
- name: Set the NIC ring buffers
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_ring_buffers
```
