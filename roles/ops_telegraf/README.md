# ops_telegraf

Installs Telegraf from the InfluxData apt repository as a bridge between two metric formats. A Solana validator pushes its metrics in InfluxDB line protocol. Telegraf takes them on an InfluxDB listener and serves them on an endpoint that Prometheus can scrape. It can also forward a copy to InfluxDB servers.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. The host has to reach `repos.influxdata.com`.

## Variables

Nothing has to be set. Both ports listen on 127.0.0.1 by default.

- `ops_telegraf_influxdb_port`: where the validator sends its metrics, 8086 by default. Point the validator's metrics configuration at `http://127.0.0.1:8086`.
- `ops_telegraf_prometheus_port`: where Prometheus scrapes, 9273 by default.
- `ops_telegraf_influxdb_outputs`: InfluxDB servers that get a copy, each with `url`, `database`, `username` and `password`.

The passwords go into `/etc/default/telegraf`, which only root can read. The configuration file refers to them as environment variables.

`ansible-doc -t role mindrunner.solana.ops_telegraf` lists the variables.

## Example

```yaml
- name: Bridge validator metrics to Prometheus
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.ops_telegraf
      vars:
        ops_telegraf_influxdb_outputs:
          - url: https://influxdb.example.com:8086
            database: metrics
            username: writer
            password: "{{ vault_influxdb_password }}"
```
