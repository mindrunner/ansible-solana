# Shared variables

Some values are the same for every role on a host. They have collection-wide names with the prefix `solana_`. No role defines them. A role that needs one maps it onto a variable of its own in `defaults/main.yaml`, so you can set the shared variable once and still override it for one role.

| Variable | Type | When unset | Read by | Meaning |
|---|---|---|---|---|
| `solana_accounts_dirs` | list of paths | `[]` | `agave_dist`, `firedancer_dist`, `solana_common` | Accounts directories of the node. |
| `solana_authorized_voter_keypair` | str | empty | `agave_dist`, `firedancer_dist` | Separate authorized voter keypair (JSON) on a host without key service. Empty votes with the identity. |
| `solana_bam_url` | str | empty | `agave_dist`, `firedancer_dist` | BAM endpoint of a validator, for clients that support BAM. |
| `solana_block_engine_url` | str | empty | `agave_dist`, `firedancer_dist` | Block engine of a Jito client. |
| `solana_client` | str | `agave` | `agave_dist`, `app_validator_ha`, `firedancer_dist`, `solana_client`, `solana_common` | Client the host runs: `agave` or `firedancer`. The role `solana_client` checks the value. |
| `solana_cluster` | str | `mainnet-beta` | `agave_dist`, `app_cm_rs`, `app_doublezero`, `app_svmgov`, `app_validator_ha`, `ops_jito_bam` | Cluster the node is on, such as `mainnet-beta` or `testnet`. |
| `solana_cluster_restart` | bool | `false` | `agave_dist`, `app_validator_ha`, `firedancer_dist`, `solana_common` | The cluster restarts from a snapshot: the client waits for a supermajority. |
| `solana_cluster_restart_slot` | int | `0` | `agave_dist`, `firedancer_dist` | Slot of the cluster restart. |
| `solana_entrypoints` | list of str | none | `agave_dist`, `firedancer_dist` | Gossip entrypoints of the cluster, `host:port`. |
| `solana_failover_priority` | int | `99` | `agave_dist`, `firedancer_dist` | Failover priority of the host, 1 is the primary. In a cluster restart without key service the host with priority 1 starts with the identity. |
| `solana_firedancer_version` | str | empty | `app_validator_ha`, `firedancer_dist` | Firedancer build on the host, such as `v1.0.0-firedancer-znver5`. |
| `solana_genesis_config` | dict | none | `agave_dist`, `firedancer_dist` | `expected_genesis_hash`, `expected_shred_version` and, for a cluster restart, `expected_bank_hash`. |
| `solana_get_snapshot_enabled` | bool | Agave `true`, Firedancer `false` | `agave_dist`, `firedancer_dist` | The node unit fetches a snapshot before the client starts. |
| `solana_get_snapshot_path` | path | `/usr/local/bin/get-snapshot` | `agave_dist`, `app_cm_rs`, `firedancer_dist` | Snapshot fetch command that `app_cm_rs` installs and the node units call. |
| `solana_grpc_port` | int | `10000` | `agave_dist`, `firedancer_dist` | Port of the gRPC geyser endpoint on the host. |
| `solana_ha_manager_service_enabled` | bool | `true` | `app_validator_ha`, `solana_common` | Enable the HA manager and let the validator account re-enable it after a halt outside a cluster restart. |
| `solana_harmonic_jito_proxy_enabled` | bool | `true` | `agave_dist`, `firedancer_dist` | Jito packets and bundles from Harmonic's block engine. `false` needs Salsa 4.5.2 or Samba 26.11.5. |
| `solana_harmonic_scheduler_strategy` | str | `fba` | `agave_dist`, `firedancer_dist` | Strategy of Harmonic's scheduler or block mode: `fifo`, `fba` or `mrev`. |
| `solana_identity_keypair` | str | empty | `agave_dist`, `firedancer_dist` | Validator identity keypair (JSON), the one with stake, on a host without key service. |
| `solana_identity_pubkey` | str | empty | `agave_dist`, `app_doublezero`, `app_jpool_bond`, `app_marinade_bond`, `app_thevault_payment`, `app_validator_ha`, `ops_sol_monitor`, `ops_sol_treasury` | Public key of the validator identity. |
| `solana_jito_commission_bps` | int | `0` | `agave_dist`, `firedancer_dist` | MEV commission of a Jito client in basis points. |
| `solana_jito_config` | dict | `{}` | `agave_dist`, `firedancer_dist` | Tip programs of a Jito client: `tip_payment_program_pubkey`, `tip_distribution_program_pubkey`, `merkle_root_upload_authority`. |
| `solana_key_fetch_command` | str | empty | `agave_dist`, `app_doublezero`, `app_svmgov`, `app_validator_ha`, `firedancer_dist`, `ops_jito_bam`, `ops_sol_treasury`, `ops_validator_info` | Command that fetches a keypair from your key service, such as `/usr/local/bin/key-fetch`. If it is not set, roles read keypairs from files on the host. The README of `ops_key_scratch_sweep` says what the command has to do. |
| `solana_ledger_dir` | path | `/mnt/ledger` | `agave_dist`, `app_validator_ha`, `firedancer_dist`, `solana_common` | Ledger directory of the node. |
| `solana_metrics_config` | str | Agave: a local InfluxDB, Firedancer: empty | `agave_dist`, `firedancer_dist` | `SOLANA_METRICS_CONFIG` of the node unit. |
| `solana_relayer_url` | str | empty | `agave_dist`, `firedancer_dist` | Relayer (TPU) endpoint of a validator. |
| `solana_rpc_bind_address` | str | `127.0.0.1` | `agave_dist`, `app_validator_ha`, `firedancer_dist`, `ops_agave_watchdog` | Address the RPC port of the node on this host listens on. |
| `solana_rpc_port` | int | `8899` | `agave_dist`, `app_validator_ha`, `firedancer_dist`, `ops_agave_watchdog` | RPC port of the node on this host. Tools that send transactions use `solana_rpc_url`, never this port. |
| `solana_rpc_url` | str | empty | `agave_dist`, `app_cm_rs`, `app_iris`, `app_jpool_bond`, `app_marinade_bond`, `app_solana_explorer`, `app_svmgov`, `app_thevault_payment`, `app_validator_ha`, `ops_jito_bam`, `ops_sol_monitor`, `ops_sol_treasury`, `ops_validator_info` | RPC endpoint that tools use to read from the chain and to send transactions, such as `https://rpc.example.com`. |
| `solana_shred_receiver_addresses` | list of str | `[]` | `agave_dist`, `firedancer_dist` | Extra destinations for the leader's shreds, `host:port`. |
| `solana_snapshots_dir` | path | `/mnt/snapshots` in the client roles | `agave_dist`, `app_cm_rs`, `firedancer_dist`, `solana_common` | Snapshot directory of the node. |
| `solana_tower_dir` | path | the ledger directory | `app_validator_ha`, `firedancer_dist` | Directory of the tower file or the vote history file. |
| `solana_unit` | str | client service in HA and `solana_common` | `app_validator_ha`, `ops_abracadabra`, `ops_agave_watchdog`, `ops_validator_info`, `solana_common` | Systemd unit of the validator, such as `agave.service`. |
| `solana_unstaked_identity_keypair` | str | empty | `agave_dist`, `firedancer_dist` | Identity keypair (JSON) without stake: the passive identity of a validator, the only identity of an RPC node. |
| `solana_user` | str | `sol` | `agave_dist`, `app_cm_rs`, `app_doublezero`, `app_iris`, `app_jpool_bond`, `app_marinade_bond`, `app_svmgov`, `app_validator_ha`, `build_sol`, `firedancer_dist`, `ops_jito_bam`, `ops_node_tools`, `ops_sol_monitor`, `ops_sol_treasury`, `ops_validator_info`, `solana_common` | Account the validator runs under. |
| `solana_validator_mode` | bool | `false` | `agave_dist`, `firedancer_dist`, `solana_common` | The node votes. Off runs an RPC node. |
| `solana_vote_account` | str | empty | `agave_dist`, `app_jpool_bond`, `app_marinade_bond`, `app_thevault_payment`, `firedancer_dist`, `ops_sol_monitor`, `ops_sol_treasury` | Public key of the validator's vote account. |
| `solana_xdp_interface` | str | empty | `agave_dist`, `firedancer_dist` | Network interface the client uses for XDP. |

When a shared variable is unset, each role falls back to the value in the column "When unset", unless the role's argument spec says otherwise. `none` means a role that reads the variable fails without it.
