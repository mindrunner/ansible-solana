# app_caddy

Runs [Caddy](https://caddyserver.com) as a container, started with Docker Compose on the host network. You give the role a list of sites, and it writes one site block per item into the Caddyfile. Caddy gets a certificate for every hostname through ACME and renews it.

By default the role runs the stock image, and Caddy answers the HTTP or the TLS-ALPN challenge of the certificate authority. If you pick a DNS challenge mode instead, the role compiles Caddy with the plugin of your DNS provider (Hetzner, Cloudflare or Route 53) into an image on the host, once per Caddy and plugin version. A new version gets a new image tag, and the images of earlier versions stay on the host until you delete them.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. The host needs Docker with the compose plugin, for example from `mindrunner.solana.sys_docker`. Needs the `community.docker` collection.

The hostnames of your sites need DNS records that point at the host, for example from `mindrunner.solana.ops_dns`. Open port 443 in your firewall. In the mode `http` the certificate authority also has to reach the host on port 80 or 443.

A DNS challenge mode needs credentials that may change records in the zone:

- `hetzner_dns`: a Hetzner Cloud API token.
- `cloudflare_dns`: an API token with the permissions `Zone.Zone:Read` and `Zone.DNS:Edit` for the zone.
- `route53`: an access key whose policy allows `route53:ListHostedZones` and `route53:ListHostedZonesByName`, `route53:ListResourceRecordSets` and `route53:ChangeResourceRecordSets` on the hosted zone, and `route53:GetChange`.

The credentials end up in `.env` in the project directory, which only the owner can read. Every user on the host can read the Caddyfile, so keep secrets out of the site configuration.

## Variables

- `app_caddy_acme_email`: the e-mail address of your ACME account. You have to set it.
- `app_caddy_sites`: the sites. Each item has `hostnames`, a list, and `config`, the directives of the site block in Caddyfile syntax.
- `app_caddy_tls_mode`: `http` by default, or `hetzner_dns`, `cloudflare_dns` or `route53` with the credentials of that provider.
- `app_caddy_version`: the tag of the Caddy image. Each DNS plugin has a version variable too, such as `app_caddy_cloudflare_plugin_version`.
- `app_caddy_dir`: the directory of the Compose project, `/opt/caddy` by default. The certificates are in `data` below it.
- `app_caddy_metrics_enabled`: Caddy serves its Prometheus metrics on `https://127.0.0.1:9999/metrics`. The certificate comes from Caddy's own local authority, so your scraper has to trust that authority or skip the certificate check. Set the variable to `false` to switch the endpoint off.
- `app_caddy_state`: with `absent` the container and the project directory go away, and the certificates with them.

`ansible-doc -t role mindrunner.solana.app_caddy` lists the variables.

## Example

```yaml
- name: Run the reverse proxy
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_docker
    - role: mindrunner.solana.app_caddy
      vars:
        app_caddy_acme_email: admin@example.com
        app_caddy_sites:
          - hostnames:
              - node1.example.com
            config: |
              reverse_proxy 127.0.0.1:8899
```
