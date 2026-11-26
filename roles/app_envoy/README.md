# app_envoy

Runs [Envoy](https://www.envoyproxy.io) as a front proxy for services on the host. You give the role a list of listeners and a list of services, and it writes a static configuration that terminates TLS and routes each path prefix to its service. Envoy runs as `envoy.service` under the account `envoy`.

The role downloads the binary from the project's releases and checks its checksum. Envoy validates every new configuration before the role installs it, so a configuration Envoy rejects never replaces the one in use.

Everything else is off until you turn it on: HTTP/3, an authorization check over gRPC (`ext_authz`), a gRPC access log, and a certificate from Let's Encrypt.

## Requirements

Runs on Ubuntu 24.04 and 26.04, on Debian 13 and on Arch Linux, on x86_64 with the default download. On Arch Linux the role enables the renewal timer `certbot-renew.timer`, which the package leaves off.

Every service has to accept HTTP/2 without TLS, because that is how Envoy talks to it. You name a service by its IP address, not by a hostname.

A TLS listener needs a certificate and its key on the host. The account `envoy` has to be able to read both files, and they cannot be under `/home` or `/root`, which are hidden from the unit. If you let the role obtain the certificate, it runs certbot with the DNS challenge of Cloudflare, which takes a Cloudflare API token that may edit the DNS zone. That path also needs the collections `ansible.posix` and `community.crypto`.

Open the listener ports in your firewall, for example with `mindrunner.solana.sys_ufw`. HTTP/3 needs the same port numbers on UDP.

The admin interface listens on `127.0.0.1` only. If a second Envoy runs on the host, the two need different values for `app_envoy_admin_port` and `app_envoy_base_id`.

## Variables

- `app_envoy_services`: the services, each with a `path`, a `cluster` name and a `backend_port`. You have to set it. Envoy checks every service with an HTTP request to its `health_check_path`, `/health` by default. Set `cluster_health_check` to `grpc` or `none` for a service without that path.
- `app_envoy_cert_path` and `app_envoy_key_path`: certificate and key of the TLS listeners. You have to set both, unless certbot obtains the certificate.
- `app_envoy_listeners`: one TLS listener on port 443 by default. An item needs `name` and `port`, and `tls_enabled` for TLS. A stream without activity ends after 5 minutes, which is Envoy's default. Set `stream_idle_timeout: 0s` on a listener for streams that stay open.
- `app_envoy_listen_address`: `0.0.0.0` by default.
- `app_envoy_certbot_enabled` with `app_envoy_cert_domain`, `app_envoy_letsencrypt_email` and `app_envoy_cloudflare_api_token`: the role obtains the certificate and renews it. The token goes into a file that only root can read.
- `app_envoy_http3_enabled`: adds a QUIC listener to every TLS listener.
- `app_envoy_ext_authz_enabled` with `app_envoy_ext_authz_host` and `app_envoy_ext_authz_port`: Envoy asks your authorization service before it forwards a request. Health routes and services with `auth_required: false` skip the check.
- `app_envoy_als_enabled` with `app_envoy_als_host` and `app_envoy_als_port`: Envoy also sends its access log to a gRPC access log service.
- `app_envoy_version`, `app_envoy_download_url` and `app_envoy_checksum`: set all three for another release, or the last two for aarch64.

`ansible-doc -t role mindrunner.solana.app_envoy` lists the variables.

## Example

```yaml
- name: Run the front proxy
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.app_envoy
      vars:
        app_envoy_cert_path: /etc/ssl/example/fullchain.pem
        app_envoy_key_path: /etc/ssl/example/privkey.pem
        app_envoy_services:
          - path: /
            cluster: backend
            backend_port: 8080
```
