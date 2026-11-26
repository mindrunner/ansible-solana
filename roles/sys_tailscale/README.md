# sys_tailscale

Installs Tailscale and logs the node in to your tailnet. The role wraps the `machine` role of the `artis3n.tailscale` collection and adds three things around it.

- A node that is logged in does not run `tailscale up` again. The wrapped role runs it whenever tags, arguments or the key change, and a tag change there can log the node out. Set `sys_tailscale_up_on_change_enabled` if you want that behaviour back.
- The package upgrade survives a connection that runs over the tailnet. With `sys_tailscale_upgrade_enabled` the role upgrades the package in the background, reconnects and then waits for the result.
- A tailscaled drop-in can switch off port and socket forwarding for Tailscale SSH.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Arch Linux. Needs the `artis3n.tailscale` collection.

On Ubuntu the package comes from the Tailscale apt repository that the wrapped role adds. On Arch Linux the role installs the `tailscale` package from the distribution with pacman, and the wrapped role only logs the node in.

## Variables

- `sys_tailscale_authkey`: an auth key or an OAuth client secret. You need it for the first login of a node.
- `sys_tailscale_tags`: the tags of the node, without `tag:`. You need them with an OAuth client secret.
- `sys_tailscale_args`: extra arguments for `tailscale up`, such as `--ssh`.
- `sys_tailscale_upgrade_enabled`: upgrade the package on every run. The default is off.
- `sys_tailscale_ssh_forwarding_enabled`: set it to `false` to switch off SSH forwarding.

The role passes these values to the wrapped role. You can still set that role's other variables, such as `tailscale_up_timeout`, under their own names.

An inventory that already has `tailscale_authkey`, `tailscale_args` or `tailscale_tags` can keep them and set `sys_tailscale_authkey: "{{ tailscale_authkey }}"`.

`ansible-doc -t role mindrunner.solana.sys_tailscale` lists the variables.

## Example

```yaml
- name: Join the tailnet
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_tailscale
      vars:
        sys_tailscale_authkey: "{{ vault_tailscale_authkey }}"
        sys_tailscale_tags:
          - server
        sys_tailscale_args: --ssh
```
