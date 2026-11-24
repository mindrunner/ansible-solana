# ops_dns

Manages DNS records at Cloudflare that point at the host. Each record in your list is created with the host's address, or deleted if you mark it `absent`. The API calls run on the controller, so the token never reaches the managed host.

## Requirements

The controller has to reach the Cloudflare API. Needs the `community.general` collection.

## Variables

- `ops_dns_api_token`: required. A Cloudflare API token that may edit DNS records.
- `ops_dns_zone`: required. The Cloudflare zone, such as `example.com`.
- `ops_dns_records`: required. The records, each with a full `name`.
- `ops_dns_address`: the value of the records. The default is `ansible_host`. Set it if you connect to your hosts over a private address.

A record with `state: absent` is deleted whatever its value is.

`ansible-doc -t role mindrunner.solana.ops_dns` lists the variables.

## Example

```yaml
- name: Publish the hosts in DNS
  hosts: all
  roles:
    - role: mindrunner.solana.ops_dns
      vars:
        ops_dns_api_token: "{{ vault_cloudflare_api_token }}"
        ops_dns_zone: example.com
        ops_dns_records:
          - name: "{{ inventory_hostname }}.example.com"
          - name: old-name.example.com
            state: absent
```
