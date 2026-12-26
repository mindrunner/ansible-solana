# app_validator_ha

Runs a staked Solana validator on several nodes, of which one is active. All nodes share the active identity, plus one passive identity per node. The role installs pinned releases of two tools: [solana-validator-ha](https://github.com/SOL-Strategies/solana-validator-ha), which promotes a passive node when no node is active, and [solana-validator-failover](https://github.com/SOL-Strategies/solana-validator-failover), which hands the identity over on your command.

Both tools switch the identity through `ha-set-role.sh`, a script of this role that works with Agave and with Firedancer. On the way to active it adds the authorized voter and sets the active identity. On the way to passive it sets the passive identity and removes the authorized voters. If `set-identity` fails on the way to passive, the script requests an emergency stop and returns an error even if the validator stops. It never restarts the validator during that switch. If a cluster halt leaves a pending stamp, check that the validator holds the passive identity and the HA manager is stopped and disabled before you run `cluster-halt.sh reset`. Automatic reset refuses to clear a pending stamp.

With Firedancer from 26.10 on, the switch to active passes the vote history of the active identity to `set-identity`. A `set-identity` away from an identity renames its `vote_history-<identity>.bin` to `vote_history-<identity>.bin.bak`, so after a switch to passive and a restart only the `.bak` is left. The script takes the `.bin` and falls back to the `.bak`. Firedancer wants that file outside `[paths.vote_history]`, so the script copies it to a private temporary directory and passes the copy, which is deleted when the script ends, also after a failed `set-identity`. If neither file is there, it switches without one and logs a warning.

`cluster-halt.sh` is optional. When a cluster is halted at an agreed time, it schedules the switch to the passive identity with `at`, and it has helpers for the restart that follows.

## Requirements

Runs on Ubuntu 24.04 and 26.04, on Debian 13 and on Arch Linux, on x86_64 with the default downloads.

- The account in `app_validator_ha_user` has to exist.
- You install the validator yourself: its unit, its binary with `solana-keygen` in `app_validator_ha_solana_bin_dir`, the passive identity keypair, and for Firedancer its configuration file.
- `curl` and `jq` have to be on the host.
- Every node of `app_validator_ha_members` is a host of your inventory with `ansible_host` set to its IPv4 address. The inventory names have to resolve between the nodes, because the failover tool connects to them, and the nodes have to reach each other on UDP port 9898.
- With a key fetch command the active identity is never stored on a host. It is in a scratch directory on `/dev/shm` for the length of one switch. Run `ops_key_scratch_sweep` on the host too, which knows the scratch prefix of this role, `solana-keys`.
- The account needs passwordless access to `/usr/bin/systemctl stop <validator-unit>` for emergency stops. Cluster halt also needs `agave-ledger-tool`, plus `kill` and `kill -s SIGKILL` on the validator unit. For an installed HA manager it needs `stop` and `disable`. It only needs `enable` when the role will re-enable that manager. The preflight uses `sudo -n -l` to check the exact commands. A listed command may still require authentication, so the script runs each with `sudo -n`.

## Variables

- `app_validator_ha_members`: the inventory names of all nodes that share the active identity, the same list on every node. You have to set it.
- `app_validator_ha_client`: `agave` or `firedancer`. With Firedancer also set `app_validator_ha_firedancer_version`.
- `solana_rpc_url`, `solana_cluster` and `solana_key_fetch_command` come from the shared variables of this collection. The RPC URL is required, and `app_validator_ha_manager_cluster_rpc_urls` takes a list if you want more than one endpoint. Without `solana_cluster` the role assumes `mainnet-beta`.
- `app_validator_ha_active_identity_keypair_path` and `app_validator_ha_passive_identity_keypair_path`: the two keypairs on the host. The defaults are `staked-identity.json` and `unstaked-identity.json` in `~/.config/agave`.
- If you set `solana_key_fetch_command`, the script fetches the active identity by the name in `app_validator_ha_active_identity_key_name`, and you have to set `solana_identity_pubkey`.
- `app_validator_ha_tower_file_name` and `app_validator_ha_failover_consensus_mode`: on a cluster that runs Alpenglow set them to `vote_history-%s.bin` and `alpenglow`.
- `app_validator_ha_ledger_dir` and `app_validator_ha_tower_dir`: both `/mnt/ledger` by default.
- `app_validator_ha_manager_version` and `app_validator_ha_failover_version`, each with a download URL and a checksum: the releases to install.
- `app_validator_ha_manager_unreachable_peer_enabled`: for a node without a peer, which can then run the HA manager and promote on its own. Read its description first.
- `app_validator_ha_cluster_halt_enabled`, `app_validator_ha_cluster_halt_schedule_enabled`, `app_validator_ha_cluster_halt_at`: the cluster halt helper and the time of a halt.

`ansible-doc -t role mindrunner.solana.app_validator_ha` lists the variables.

## Example

```yaml
- name: Set up validator high availability
  hosts: validators
  become: true
  vars:
    solana_rpc_url: https://rpc.example.com
  roles:
    - role: mindrunner.solana.app_validator_ha
      vars:
        app_validator_ha_members:
          - node1
          - node2
```

A play that only schedules or cancels a cluster halt can include the role with `tasks_from: cluster-halt`.
