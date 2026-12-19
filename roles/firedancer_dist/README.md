# firedancer_dist

Ansible downloads one release archive for the target CPU. Only root can change the service scripts, the configuration or the Firedancer binary that the service runs. The node account unpacks the CLI tools and restores its vote history.

The role enables the service. Use the reboot playbook for the first start and for restarts. On a validator, check that the host is passive before you reboot it. The `node` command only accepts `node status`. Both `cold-start` and `stop-node.sh` refuse to stop Firedancer.

Optional parts, off unless you set them: `[layout]` with fixed tile counts, the `[net.xdp]` settings, core dumps through systemd-coredump, `[tiles.bundle]` and `[tiles.bam]` of Jito builds and their forks, Alpenglow, fd_grpc_geyser and the geyser tile of builds that ship them.

Before each start, `fd-vote-history-restore.sh` renames `vote_history-<unstaked>.bin.bak` back to `vote_history-<unstaked>.bin` in `firedancer_dist_tower_dir` when the node boots under its unstaked identity and only the `.bak` is there. A `set-identity` to the staked key leaves the node in that state, and without the rename Firedancer refuses to boot after a crash or reboot (Firedancer's failover guide, "Restarts"). Files of other identities stay as they are, and the script does nothing when the node boots under the staked identity. A role run that changes the unit or the scripts only reloads systemd; the new start step runs at the next start of `firedancer.service`.

On a host where `solana_client` is not `firedancer` the role removes the Firedancer units, scripts and configuration.

## Requirements

Runs on Ubuntu 24.04 and 26.04, Debian 13 or Arch Linux. Run `solana_common` and `build_sol` first. Firedancer needs hugepages and its kernel settings; `fd-init.sh` runs `firedancer configure init all` before every start. `agave_dist` writes the Solana CLI configuration on Firedancer hosts too, so run it on them as well.

## Variables

- Set `firedancer_dist_cpu_arch` to the artifact suffix for this host. The installer appends it once.
- Set `firedancer_dist_download_url` to the trusted artifact store. Use `firedancer_dist_download_user` and `firedancer_dist_download_password` if it requires authentication. The archive supplies code that runs as root. Use HTTPS or an authenticated private network.

- `solana_firedancer_version`, a shared variable of this collection: the build in the artifact store, such as `v1.0.0-firedancer-znver5`.
- `solana_entrypoints`, `solana_genesis_config` and `firedancer_dist_max_accounts` (from the upstream network profile) for the cluster.
- For a validator: `solana_validator_mode: true`, `solana_vote_account`, `firedancer_dist_net_interface` for XDP and the keypairs `solana_identity_keypair` and `solana_unstaked_identity_keypair`, or `solana_key_fetch_command` when a key service holds the staked identity.

The shared variables (`solana_*`) are listed in `docs/shared-variables.md`. Each has a `firedancer_dist_` variable that overrides it for this role. `ansible-doc -t role mindrunner.solana.firedancer_dist` lists all variables.

## Example

```yaml
- name: Firedancer RPC node
  hosts: rpc_fd
  become: true
  vars:
    solana_client: firedancer
    solana_firedancer_version: v1.0.0-firedancer-znver5
    solana_rpc_url: https://rpc.example.com
    solana_entrypoints:
      - entrypoint.mainnet-beta.solana.com:8001
    solana_genesis_config:
      expected_genesis_hash: 5eykt4UsFv8P8NJdTREpY1vzqKqZKvdpKuc147dw2N9d
      expected_shred_version: 50093
    firedancer_dist_max_accounts: 1000000000
  roles:
    - role: mindrunner.solana.solana_common
    - role: mindrunner.solana.build_sol
      vars:
        build_sol_download_url: https://artifacts.example.com/sol
    - role: mindrunner.solana.agave_dist
    - role: mindrunner.solana.firedancer_dist
      vars:
        firedancer_dist_cpu_arch: znver5
        firedancer_dist_download_url: https://artifacts.example.com/sol
```
