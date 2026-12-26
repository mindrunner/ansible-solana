# ops_solana_exporter

Runs [solana-exporter](https://github.com/asymmetric-research/solana-exporter) as a container, started with Docker Compose. The exporter queries a Solana RPC endpoint, by default the node on the same host, and serves metrics for Prometheus. The container uses the host network.

By default the exporter runs in light mode and reports only the metrics that are unique to the node it queries. Without light mode it also tracks the validators you name by identity or vote account.

## Requirements

Runs on Ubuntu 24.04 and 26.04, on Debian 13 and on Arch Linux. The host needs Docker with the compose plugin, for example from `mindrunner.linux.sys_docker`. Needs the `community.docker` collection.

## Variables

Nothing has to be set to monitor the local node.

- `ops_solana_exporter_rpc_url`: the RPC endpoint. By default anyone on the host can read it on the command line.
- `ops_solana_exporter_rpc_url_file`: set this to `true` for URLs with credentials. Choose an image that supports `-rpc-url-file` first. The default v3.2.0 image lacks this flag. The role mounts a private file read-only and recreates the container when the file changes. Use a single `$` for a literal dollar sign in file mode. Compose needs `$$` in argument mode.
- `ops_solana_exporter_active_identities`: the identity keys with which this node counts as active.
- `ops_solana_exporter_light_mode`, `ops_solana_exporter_nodekeys`, `ops_solana_exporter_votekeys`: switch light mode off and name validators to track them.
- `ops_solana_exporter_instance`: a second instance on the same host needs its own name and port.
- `ops_solana_exporter_user` and `ops_solana_exporter_group`: the owner of the project, root by default. A name that does not exist yet becomes a system account with no login shell, and the container runs as that account.
- `ops_solana_exporter_previous_dirs`: earlier project directories. The role stops the project there and removes them.

`ansible-doc -t role mindrunner.solana.ops_solana_exporter` lists the variables.

## Example

```yaml
- name: Export validator metrics
  hosts: all
  become: true
  roles:
    - role: mindrunner.linux.sys_docker
    - role: mindrunner.solana.ops_solana_exporter
      vars:
        ops_solana_exporter_active_identities:
          - "{{ validator_identity_pubkey }}"
```
