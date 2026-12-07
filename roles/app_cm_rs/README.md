# app_cm_rs

Runs [cm](https://github.com/mindrunner/cm-rs), a snapshot manager for Solana nodes. Each node runs the daemon, which serves the snapshots in its snapshot directory to the other nodes and can upload them to an S3 bucket. A node that needs a snapshot fetches the newest one from its peers.

The role downloads the binary from the project's releases, writes `/etc/cm/config.toml` and runs `cm.service`. It also installs a `get-snapshot` wrapper around `cm fetch`. Call the wrapper before the node starts, and the node never starts from a stale snapshot.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13, on x86_64 with the default download. The account cm runs as and the snapshot directory have to exist.

cm finds its peers through a static list or on a tailnet. For the tailnet the host has to be on one, for example through `mindrunner.linux.sys_tailscale`.

## Variables

- `app_cm_rs_snapshot_dir`: the snapshot directory of the node. It defaults to the shared variable `solana_snapshots_dir`; set one of them.
- `app_cm_rs_static_peers` or `app_cm_rs_tailscale_enabled` with `app_cm_rs_tailscale_tag`: how cm finds its peers. Without either it has none.
- `app_cm_rs_tailscale_wait_timeout`: with the tailnet, the wrapper waits up to this long (`10m` by default) for tailscaled before it fetches. Right after boot tailscaled has not reached the control server yet and cm would find no peers. After a timeout the wrapper fetches anyway. The wait counts towards the start timeout of the unit that calls the wrapper.
- `app_cm_rs_listen_addr`: peers poll and download from this address, `0.0.0.0:13080` by default. Open the port for them in your firewall.
- `app_cm_rs_max_bootstrap_lag_slots`: lets the wrapper fail when the newest local snapshot is too far behind the cluster. It needs `solana_rpc_url`.
- `app_cm_rs_s3_enabled` with bucket and keys: uploads the snapshots. The keys go into `/etc/cm/env`, which only root can read.
- `app_cm_rs_download_url` and `app_cm_rs_checksum`: set both for another release or for aarch64.

`ansible-doc -t role mindrunner.solana.app_cm_rs` lists the variables.

## Example

```yaml
- name: Run the snapshot manager
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.app_cm_rs
      vars:
        app_cm_rs_snapshot_dir: /mnt/snapshots
        app_cm_rs_static_peers:
          - node2.example.com:13080
          - node3.example.com:13080
```
