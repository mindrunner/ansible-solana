# sys_ufw_docker

Makes ufw filter the published ports of Docker containers. Docker rewrites the destination of a packet for a published port and forwards it, so the input rules of ufw never see it and the port is open to everyone, whatever ufw says.

The role adds a block to `/etc/ufw/after.rules` and `/etc/ufw/after6.rules`, after the idea of [ufw-docker](https://github.com/chaifeng/ufw-docker). New connections from outside into a Docker bridge are dropped unless a `ufw route allow` rule lets them through. ufw loads the block at boot and on every reload.

Two things differ from ufw-docker. The private networks 10.0.0.0/8, 172.16.0.0/12 and 192.168.0.0/16 are not trusted; only the Docker bridges and the interfaces you list are. And the drop rule matches traffic that leaves through a Docker bridge, so one block works for IPv4 and IPv6, whatever the container subnets are.

## Requirements

Runs on Ubuntu 24.04 and 26.04, on Debian 13 and on Arch Linux. ufw has to be installed and enabled, for example by `mindrunner.solana.sys_ufw`. Needs the `community.general` collection.

## Variables

Nothing has to be set. Without a rule no published port is reachable from outside.

- `sys_ufw_docker_allow`: the published ports the outside may reach. `port` is the container port, not the host port.
- `sys_ufw_docker_trusted_interfaces`: interfaces whose traffic may reach every container port.

`ansible-doc -t role mindrunner.solana.sys_ufw_docker` lists the variables.

## Example

```yaml
- name: Filter published Docker ports
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_ufw
    - role: mindrunner.solana.sys_ufw_docker
      vars:
        sys_ufw_docker_allow:
          - port: "443"
            proto: tcp
            comment: web
          - port: "9100"
            proto: tcp
            source: 192.0.2.0/24
```
