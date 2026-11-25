# sys_resolved

Configures systemd-resolved. The role writes a drop-in with the DNS servers and links `/etc/resolv.conf` to the stub file of systemd-resolved, then enables the service and starts it. If you set an empty DNS server list, it writes no drop-in but still sets the link and the service.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. systemd-resolved has to be installed, because the role doesn't install it. If the unit is missing, the role fails before it changes anything.

## Variables

Nothing has to be set. You will usually want to look at these:

- `sys_resolved_dns`: the DNS servers. The default is Cloudflare's public resolver (`1.1.1.1`, `1.0.0.1`).
- `sys_resolved_fallback_dns`: the fallback DNS servers, by default Google's public resolver (`8.8.8.8`, `8.8.4.4`).

`ansible-doc -t role mindrunner.solana.sys_resolved` lists the variables.

## Example

```yaml
- name: Configure systemd-resolved
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_resolved
      vars:
        sys_resolved_dns:
          - 192.0.2.53
          - 192.0.2.54
```
