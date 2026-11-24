# sys_tailscale_tags

Sets the tags of a Tailscale node through the Tailscale API. The role reads the node's ID and tags from `tailscale status` on the host. If the tags differ from your list, it replaces them with one API call. Nothing happens on a host where Tailscale is not installed or the node is not logged in.

## Requirements

Runs on Ubuntu 24.04 and 26.04. The host has to reach `api.tailscale.com`.

You need a credential that may write device tags. That is an API access token, or an OAuth client secret with the scope `devices:core`. For an OAuth client the role requests the access token for one tag, and that tag has to own the tags you set in your tailnet policy.

In check mode the role makes no API call and reports nothing.

## Variables

- `sys_tailscale_tags_wanted`: required. The tags the node should have, with or without `tag:`.
- `sys_tailscale_tags_api_key`: required. The API access token or the OAuth client secret. A value that starts with `tskey-client-` is treated as OAuth client secret.
- `sys_tailscale_tags_oauth_owner_tag`: the tag the OAuth access token is requested for. You need it with an OAuth client secret.

`ansible-doc -t role mindrunner.solana.sys_tailscale_tags` lists the variables.

## Example

```yaml
- name: Set the Tailscale tags
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_tailscale_tags
      vars:
        sys_tailscale_tags_wanted:
          - server
          - validator
        sys_tailscale_tags_api_key: "{{ vault_tailscale_oauth_secret }}"
        sys_tailscale_tags_oauth_owner_tag: tag-owner
```
