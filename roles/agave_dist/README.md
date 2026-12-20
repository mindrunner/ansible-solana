# agave_dist

Installs the Agave validator for the account a node runs under and configures it as an RPC node or as a voting validator. The role installs a build from the artifact store of `build_sol` with its `mod-install`, or the release archive of a version. It writes the start script `run-node.sh`, the unit `agave.service`, the operator scripts (`node`, `monitor`, `stop-node.sh`, `version`, `catchup`, `cold-start`, and for a validator `wait-for-restart-window`, `epoch` and `validator-balance`), the keypairs and the Solana CLI configuration. It enables the unit and leaves the first start to you.

`agave.service` stops the validator with `stop-node.sh`, which runs `agave-validator exit --force`: the exit request goes out right away and the script waits until the process is gone. It does not wait for a restart window. To restart in a leader-free window, run `wait-for-restart-window` first.

Optional parts, off unless you set them: the Yellowstone gRPC geyser plugin, the flags of the Jito client (tip programs, block engine, relayer, BAM, shred receivers), Harmonic's scheduler and the searcher and TPU forwarding flags some forks have.

On a host where `solana_client` is `firedancer` the role removes the Agave units and keeps only the CLI configuration, which `firedancer_dist` relies on.

## Requirements

Runs on Ubuntu 24.04 and 26.04, Debian 13 or Arch Linux. Run `solana_common` first for the account, the directories and the limits, and `build_sol` when you install from the artifact store. The unit calls a snapshot fetch command before the start (`agave_dist_get_snapshot_enabled`), for example the one `app_cm_rs` installs. The firewall part needs ufw and `community.general`.

## Variables

- `agave_dist_version` and either `agave_dist_artifact` (a build in the artifact store) or `agave_dist_checksum` (for the release archive).
- `solana_entrypoints` and `solana_genesis_config`, shared variables of this collection, for the cluster. `agave_dist_known_validators` for the known validators.
- `solana_rpc_url`: the RPC endpoint the scripts and the CLI use. Never the node's own RPC.
- Set `agave_dist_websocket_url` if the WebSocket endpoint needs an explicit URL. The CLI configuration belongs to the node user (mode `0600`). Run `epoch` and `validator-balance` as that user. Both read the same file.
- For a validator: `solana_validator_mode: true`, `solana_identity_pubkey`, `solana_vote_account` and the keypairs `solana_identity_keypair` and `solana_unstaked_identity_keypair`, or `solana_key_fetch_command` when a key service holds the staked identity.

The shared variables (`solana_*`) are listed in `docs/shared-variables.md`. Each has an `agave_dist_` variable that overrides it for this role. `ansible-doc -t role mindrunner.solana.agave_dist` lists all variables.

## Example

```yaml
- name: Agave RPC node
  hosts: rpc
  become: true
  vars:
    solana_rpc_url: https://rpc.example.com
    solana_entrypoints:
      - entrypoint.mainnet-beta.solana.com:8001
    solana_genesis_config:
      expected_genesis_hash: 5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d
      expected_shred_version: 50093
    agave_dist_version: 4.4.0
    agave_dist_artifact: v4.4.0-agave-znver5
  roles:
    - role: mindrunner.solana.solana_common
    - role: mindrunner.solana.build_sol
      vars:
        build_sol_download_url: https://artifacts.example.com/sol
    - role: mindrunner.solana.agave_dist
```
