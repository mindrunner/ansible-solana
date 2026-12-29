# Changelog

## 0.16.0 (2026-12-29)

- Set `solana_harmonic_jito_proxy_enabled` to `false` to turn off Jito packets and bundles from Harmonic's block engine. `firedancer_dist` then renders `jito_proxy = false` in `[tiles.bundle]` and `agave_dist` passes `--jito-proxy false` to `harmonic-scheduler`. This needs Samba 26.11.5 or Salsa 4.5.2. Older builds refuse to start with it, so the roles stop before installation if the version is lower. By default nothing changes. Restart the client with its scheduler to apply it, or reboot the host if it runs Firedancer, while the validator is passive.

## 0.15.0 (2026-12-28)

- Set `agave_dist_log_messages_bytes_limit` to an unquoted positive integer to pass `--log-messages-bytes-limit` to Agave. The role omits the flag by default. It rejects zero because Agave 4.5.2 would return only the `Log truncated` marker. Restart Agave to apply the new limit. Stored logs and `simulateTransaction` keep their previous behavior.

## 0.14.0 (2026-12-27)

- `solana_common` removes the node account from admin groups and installs sudo rules for specific commands. Install sudo and visudo first. The node account must differ from `root`, `ops` and the Ansible login. Deploy the operator scripts and HA changes together with this role.
- `firedancer_dist` now needs `firedancer_dist_cpu_arch` and `firedancer_dist_download_url`. Root owns the binary and scripts in `/usr/local/libexec/firedancer/` and the configuration in `/etc/firedancer/config.toml`. The node account restores vote history. Use the reboot playbook on a passive validator for starts and restarts.
- If `set-identity` fails while switching to the passive identity, `ha-set-role.sh` tries to stop the validator and reports failure. Earlier errors, such as a failure to read the passive identity, can abort the switch before this safeguard runs.
- Only `cluster-halt.sh execute` writes a pending halt stamp. It marks the halt complete once both HA shutdown and the switch to passive succeed. A normal failover writes no halt stamp.
- While a halt stamp exists or `solana_cluster_restart` is true, the role skips starting and restarting the HA manager. Setting the restart flag alone leaves a running manager up.

Move HA overrides to the [shared variables](docs/shared-variables.md) so the sudo rules match the HA configuration. Setting the restart flag only on the HA role can leave the node account able to enable the manager during a cluster restart.

| Replace this HA override | Use this shared variable |
| --- | --- |
| `app_validator_ha_unit` | `solana_unit` |
| `app_validator_ha_manager_service_enabled` | `solana_ha_manager_service_enabled` |
| `app_validator_ha_cluster_restart` | `solana_cluster_restart` |

## 0.13.2 (2026-12-27)

- `app_validator_ha` leaves `app_validator_ha_manager_rpc_url` in the configuration of the HA manager when it is also a cluster RPC endpoint. 0.13.1 moved it to a file like the others. solana-validator-ha shortens the errors of every URL it reads from a file to `RPC failure`, so the journal no longer said why the node was unhealthy.

## 0.13.1 (2026-12-27)

- `app_validator_ha` keeps the cluster RPC URLs of the HA manager out of the journal. solana-validator-ha logs the URLs of its configuration at every start, including the API keys in them. The role now writes each URL to its own file with mode `0600` in `app_validator_ha_manager_config_dir`, and the configuration lists them as `file://` entries, of which only the path is logged. This needs solana-validator-ha 0.1.28 or later, and the role stops with an older `app_validator_ha_manager_version`. The first run restarts the HA manager.

## 0.13.0 (2026-12-26)

- Set `ops_solana_exporter_rpc_url_file` to `true` with an image that supports `-rpc-url-file`. Compose recreates the container when Ansible replaces the file. The default still uses `-rpc-url`.

## 0.12.0 (2026-12-20)

- `agave_dist` sets mode `0600` on the CLI configuration. `epoch` and `validator-balance` now read that file instead of passing the RPC URL on the command line. Set `agave_dist_websocket_url` to supply a separate WebSocket URL.

## 0.11.0 (2026-12-20)

- `ops_validator_info` uses the Solana CLI directly again. The RPC must support `getProgramAccounts`. Remove `ops_validator_info_account` from inventory. The role removes the proxy and its local files.

## 0.10.0 (2026-12-19)

- `app_doublezero` now installs and upgrades the mainnet-beta client on x86_64 Arch Linux. The mainnet and testnet packages use separate daemon archives. Both fetch the same Solana CLI from the main repository because the testnet URL for CLI 0.6.3 returns HTTP 404.

## 0.9.3 (2026-12-19)

- `ops_validator_info` publishes on clusters whose RPC has no `getProgramAccounts`, such as the Agave 5.0 builds of the Alpenglow cluster. `solana validator-info publish` asks for that method to find the existing info account and stopped with "Method not found". The script now probes the method first. Where it is there, nothing changes. Where it is missing, the CLI talks to a local proxy (`/usr/local/libexec/validator-info-rpc`) that answers `getProgramAccounts` with an empty list and passes every other call on, and the script hands the CLI the info account with `--info-pubkey`, so a run updates the account instead of creating another one. The address comes from the new variable `ops_validator_info_account`, or else from `/var/lib/validator-info/account`, which the script writes after each publish. Without either it creates a new account and logs the address to record. A recorded account that is not on chain stops the run. The role's metadata lists Arch Linux.

## 0.9.2 (2026-12-19)

- `app_marinade_bond` locks in `/run/validator-bonds-maintain/` instead of `/run/lock`. On Arch Linux `/run/lock` is root-owned with mode 0755, so the script, which runs as `app_marinade_bond_user`, would fail at once with "Permission denied". The role makes the directory for that user and installs `/etc/tmpfiles.d/validator-bonds-maintain.conf` so it comes back after a reboot. A timer run and a run started by hand lock the same file. `state: absent` removes both.

## 0.9.1 (2026-12-19)

- `ops_sol_treasury` locks in `/run/treasury-pipeline/` instead of `/run/lock`. On Arch Linux `/run/lock` is root-owned with mode 0755, so the pipeline, which runs as the Solana user, failed at once with "Permission denied". The role makes the directory for `ops_sol_treasury_user` and installs `/etc/tmpfiles.d/treasury-pipeline.conf` so it comes back after a reboot. A timer run and a run started by hand lock the same file. `state: absent` removes both. The role's metadata lists Arch Linux.

## 0.9.0 (2026-12-16)

- On Arch Linux, `agave_dist` and `firedancer_dist` can now install prebuilt releases from your artifact store. Run `build_sol` first to install the tools `mod-install` needs. Use Debian or Ubuntu to build from source. Firedancer uses the `systemd-coredump` that Arch ships with systemd.
- `app_doublezero` can now install DoubleZero on x86_64 Arch Linux for testnet only. Set `app_doublezero_env: testnet`. Leave `app_doublezero_version` and `app_doublezero_solana_version` empty. The role checks the SHA-256 hashes of the vendor's Debian packages before it repacks them for pacman with `makepkg`.

## 0.8.2 (2026-12-16)

- `app_marinade_bond` requires a bond of at least 6 SOL (was 5), the Marinade Select minimum from epoch 1122. With the default ratios a run now tops up below 9 SOL to 12 SOL (at most 10 SOL per run) when the Select stake is under 12,000 SOL. Above that the 1 SOL per 2,000 SOL rule still sets the requirement, as before.

## 0.8.1 (2026-12-16)

- `app_validator_ha` installs solana-validator-ha 0.1.32 (was 0.1.30) with the published SHA-256 checksum. The role run restarts the HA manager. Since 0.1.31 the manager supports Alpenglow clusters only: it no longer detects the consensus phase, drops the TowerBFT delinquency path and the Alpenglow warm-up and genesis checks, and no longer exports `solana_validator_ha_consensus_phase`, `solana_validator_ha_alpenglow_genesis_slot` and `solana_validator_ha_local_alpenglow_genesis_match`. The config the role writes contains no key that 0.1.31 deprecated. A failed activation is now recorded as `activation_failed` with the end of the command's stderr. 0.1.32 updates klauspost/compress to 1.20.2 and Go to 1.27.5.

## 0.8.0 (2026-12-16)

- The role `app_votor_viewer` is gone. A playbook that still calls `mindrunner.solana.app_votor_viewer` fails on this version, so drop it from the playbook and its `app_votor_viewer_*` variables from the inventory before you update. The role never removed what it set up. On a host that ran it, stop the Compose project in `app_votor_viewer_dir` (default `/opt/votor-viewer`) and remove the `nginx` image it pulled, then delete the directory and the reverse proxy site in front of it. The role created `app_votor_viewer_user` and its group only when they did not exist yet, so delete them only if the role created them.

## 0.7.0 (2026-12-16)

- The collection needs ansible-core 2.22 or newer, the current stable line. `meta/runtime.yml` and the `min_ansible_version` of every role say 2.22, and CI tests ansible-core 2.22 only.
- The dependencies in `galaxy.yml` start at the oldest major that its maintainers test with ansible-core 2.22: `community.general` 12.0.0 and `community.docker` 5.0.0.

## 0.6.1 (2026-12-16)

- `app_cm_rs` installs cm-rs 0.4.0 (was 0.3.0) with the published SHA-256 checksum, and the role run restarts cm. 0.3.0 was built from a Cargo.lock with 32 RustSec vulnerabilities; 0.4.0 has none. Two things change for people who run it. Durations of a day or longer ("1d", "1w") and a bare "0" are rejected; the role's defaults (15s, 30s, 5m) are fine. The counters `cm_peer_errors_total_total` and `cm_download_bytes_total_total` are now `cm_peer_errors_total` and `cm_download_bytes_total`. Inventories that set `app_cm_rs_version` keep their own version and must set `app_cm_rs_checksum` to match it, or the download fails.

## 0.6.0 (2026-12-16)

- The collection needs ansible-core 2.20 or newer. ansible-core 2.19 went end of life on 2026-11-30. `meta/runtime.yml` and the `min_ansible_version` of every role say 2.20, and CI tests ansible-core 2.20 and 2.22.
- The dependencies in `galaxy.yml` start at the oldest major that its maintainers test with ansible-core 2.20: `community.general` 10.0.0 and `community.docker` 4.0.0.
- `ops_jito_bam`, `ops_sol_monitor`: Debian trixie is listed once in the role metadata instead of twice.

## 0.5.3 (2026-12-16)

- `app_validator_ha` installs solana-validator-ha 0.1.30 (was 0.1.27) with the published SHA-256 checksum. The role run restarts the HA manager. No failover decision changes. 0.1.30 exports two new metrics: `solana_validator_ha_cluster_rpc_consecutive_failures`, the number of polls in a row on which every cluster RPC URL failed, and `solana_validator_ha_cluster_rpc_outage`, which is 1 once that count reaches the leaderless threshold. As long as it is 1, the node cannot see that its active peer is gone and will not take over. It also logs one ERROR line when such an outage starts and one INFO line when it ends. Since 0.1.28 each entry of `app_validator_ha_manager_cluster_rpc_urls` must be an `http` or `https` URL with a hostname, or the manager does not start. Entries can also be `file://` paths to a file that holds the URL on its first line that is not blank or a `#` comment. The recording retention settings of 0.1.28 do not apply, because the role leaves recording off. solana-validator-failover is left at 0.1.28, because 0.2.0 dropped Tower support.

## 0.5.2 (2026-12-15)

- `app_votor_viewer`: the default image is `nginx:1.30.9-alpine` instead of 1.30.8. 1.30.9 fixes CVE-2026-137663, CVE-2026-141128, CVE-2026-141132, CVE-2026-141133, CVE-2026-141135 and CVE-2026-141138 (nginx security advisories). Inventories that set `app_votor_viewer_version` keep their own version. The role pulls the new image and recreates the container on the next run.

## 0.5.1 (2026-12-15)

- `sys_shred_fwd` installs shred-fwd 0.3.0 with the published SHA-256 checksum. The forwarder uses the system default for its receive buffer unless you set `rcvbuf` on the instance. Set `rcvbuf: 16777216` to keep the previous request. It sends UDP packets in batches and polls the kernel once a second for dropped packets.

## 0.5.0 (2026-12-09)

- `agave_dist`: the start script of a validator no longer passes `--vote-use-quic`, and the variable `agave_dist_vote_use_quic` is gone. Agave 4.5.0 deprecates the flag as a no-op that only applied to the TowerBFT QUIC vote path, and logs a warning when it is set. On 4.3 and 4.4 the flag defaults to `false`, the role's own default, so nodes on those versions vote as before. Inventories that still set `agave_dist_vote_use_quic` can drop it, since nothing reads it any more. The new script applies at the next start of Agave.

## 0.4.6 (2026-12-08)

- `agave_dist`: `stop-node.sh`, the `ExecStop` of `agave.service`, runs `agave-validator exit --force` on every node. Without `--force`, `exit` first waits for a restart window and has no timeout of its own: no leader slot in the next ~10 minutes, not close to the end of the epoch, a new snapshot, a healthy node, and on a validator or producer less than 5 % delinquent stake. On testnet the delinquent stake stays between 5.5 and 10.6 %, so each stop ran the full `TimeoutStopSec=600` and systemd then killed the validator with SIGTERM, which Agave has no handler for. With `--force` the exit request goes out at once, the validator still shuts down through the admin RPC, and the script waits until the process has exited. `TimeoutStopSec` stays at 600 s. To restart inside a leader-free window, run `wait-for-restart-window` before the stop. Updating the role does not restart Agave; the new script applies to the next stop.

## 0.4.5 (2026-12-07)

- `app_doublezero`: the signing key of the repository is read with `uri` and written with `copy`. Before, `get_url` with `force: true` downloaded it, which sends only a HEAD request in check mode and so reported the key as changed on every `--check`. A real run still replaces the key when the repository changes it, and the first run after the update leaves the key file of an earlier run as it is.
- `agave_dist`: the Yellowstone plugin download no longer sets `force: true`. With the checksum set, `get_url` compares it with the file on the host and downloads only on a mismatch. Before, every `--check` reported the plugin as changed.
- `tests/check_roles.py` fails on `get_url` with `force: true` and on an `apt` task that only refreshes the lists without `changed_when: false`.

## 0.4.4 (2026-12-07)

- `app_validator_ha`: with Firedancer from 26.10 on, `ha-set-role.sh active` falls back to `vote_history-<identity>.bin.bak` when `vote_history-<identity>.bin` is missing. A `set-identity` away from an identity leaves only the `.bak`, so a node that was switched to passive and then restarted was promoted without its vote history. The `.bin` still wins when both are there. The script now copies the file to a temporary directory outside `[paths.vote_history]`, as Firedancer's manual failover guide asks, passes the copy with `--vote-history-file` and deletes it when the script ends, also after a failed `set-identity`. The log names the file that was used. Agave is unchanged.

## 0.4.3 (2026-12-07)

- `firedancer_dist`: `firedancer.service` runs `fd-vote-history-restore.sh` before `fd-init.sh`. When Firedancer boots under the unstaked identity and `vote_history-<unstaked>.bin` is missing while `vote_history-<unstaked>.bin.bak` is there, the script renames the `.bak` back with owner and mode unchanged. A `set-identity` away from the unstaked key leaves that `.bak`, and Firedancer refused to boot as the unstaked key after a crash or reboot until someone renamed it by hand. The script reads the public key with `firedancer keys pubkey`, leaves files of other identities alone and does nothing when the node boots under the staked identity. A role run only reloads systemd and does not restart a running Firedancer.

## 0.4.2 (2026-12-01)

- `app_doublezero`: the command line tool runs with `DOUBLEZERO_CONFIG_FILE` set to `cli/config.yml` in `app_doublezero_config_dir`, and the role sets the keypair path in that configuration. The account needs no home directory, so the account of the daemon, `doublezero`, can own the keypair and run the tool. With the default directory nothing changes. The README said the role does not create the account; it does since 0.3.0.

## 0.4.1 (2026-12-01)

- `firedancer_dist`: `firedancer_dist_snapshot_server_enabled` renders `[snapshots.server]` with `firedancer_dist_snapshot_server_listen_address` and `firedancer_dist_snapshot_server_port` (8902), so the node serves its snapshots to other nodes. Firedancer starts the server only together with snapshot production. `firedancer_dist_snapzp_tile_count` and `firedancer_dist_snapsv_tile_count` set the compressor and server tile counts; Firedancer's default of six compressor tiles does not fit a small host with a fixed affinity.

## 0.4.0 (2026-12-01)

- `app_solana_explorer`, `app_votor_viewer`: a user or group other than root that does not exist yet is created as a system account with no login shell. `*_previous_dirs` lists project directories of earlier installs; the role stops their Compose project, moves the first one to the new project directory if that does not exist yet and removes the others. Existing accounts are left as they are.

## 0.3.0 (2026-12-01)

- `build_sol`: the build account is `build` by default instead of `ubuntu`. If `build_sol_build_user` does not exist yet, the role creates it as a system account with a group of the same name, a home directory and no login shell. Existing accounts are left as they are.
- `ops_solana_exporter`: a user other than root that does not exist yet is created as a system account with no login shell, and the container runs as the owner of the project unless that is root. `ops_solana_exporter_previous_dirs` lists project directories of earlier installs; the role stops their Compose project, moves the first one to the new project directory if that does not exist yet and removes the others.
- `app_doublezero`: if `app_doublezero_user` does not exist yet, the role creates it as a system account with a home directory and no login shell. A dry run on a host without the account ends after the install, like one without the tools.

## 0.2.3 (2026-11-30)

- `app_doublezero`: after a successful publisher rewards registration the staged identity keypair is wiped again. The registration block was conditioned on "not registered yet", Ansible evaluates that condition for the always section too, and after the registration it was false, so the wipe was skipped and the keypair stayed in `/dev/shm`.

## 0.2.2 (2026-11-30)

- `app_doublezero`: the publisher rewards use the commands of doublezero-solana 0.6 (`feeds publisher-rewards status --json` and `configure`; 0.6 dropped `shreds ... show`), parse the status as JSON and go through `app_doublezero_solana_rpc_url` (default `solana_rpc_url`) instead of the public mainnet endpoint.

## 0.2.1 (2026-11-30)

- `agave_dist`: `agave_dist_rpc_blocking_threads` sets `--rpc-blocking-threads`. 0, the default, leaves the flag out.

## 0.2.0 (2026-11-29)

- The 36 general server roles and the `disk_layout` filter plugin moved to the new collection `mindrunner.linux` (https://github.com/mindrunner/ansible-linux): `app_caddy`, `app_envoy`, `app_redis_local`, `ops_alloy`, `ops_cadvisor`, `ops_dns`, `ops_exposure_scan`, `ops_kernel_build`, `ops_telegraf` and every `sys_` role except `sys_shred_fwd`. Call them as `mindrunner.linux.<role>`. This collection keeps the 23 Solana roles and no longer depends on `ansible.posix`, `artis3n.tailscale`, `community.crypto` and `kewlfft.aur`.
- The Solana build chain moved here from the consumers: `solana_client` (checks which client a host runs), `build_sol` (builds Agave and Firedancer, keeps the builds in an artifact store and installs a build), `ops_node_tools`, `agave_dist` and `firedancer_dist`. Every variable has the role's name as prefix.
- Values that several Solana roles need have shared `solana_*` names, listed in docs/shared-variables.md: among them `solana_client`, `solana_rpc_port`, `solana_rpc_bind_address`, `solana_firedancer_version`, `solana_entrypoints`, `solana_genesis_config`, `solana_ledger_dir`, `solana_tower_dir`, `solana_identity_keypair` and `solana_cluster_restart`. `app_validator_ha`, `ops_agave_watchdog`, `app_cm_rs` and `solana_common` read these instead of their own copies.
- `ops_abracadabra`: removes the directories of other releases from `ops_abracadabra_install_dir`. An update left the old release on the host.

## 0.1.4 (2026-11-29)

- Arch Linux is a tested platform of `sys_ufw`, `sys_ufw_docker`, `ops_cadvisor`, `sys_hostname`, `sys_sysctl`, `sys_fail2ban`, `ops_solana_exporter` and `ops_sol_balance`. They ran unchanged on four Arch hosts of mindrunner/infra.

## 0.1.3 (2026-11-29)

- `sys_packages`: on Arch Linux the role installs AUR packages with yay (`sys_packages_aur_install`), reports packages that are installed but not listed (`sys_packages_drift_report_enabled`) and on request removes them (`sys_packages_enforce_enabled`). The collection now depends on `kewlfft.aur`.

## 0.1.2 (2026-11-29)

- `ops_exposure_scan`: the `trigger` entry point works with `ops_exposure_scan_trigger_proxy_command` left at its default. It failed with "has no attribute 'ops_exposure_scan_trigger_proxy_command'", and after that with "Recursive loop detected in template".

## 0.1.1 (2026-11-28)

- `ops_cadvisor`: v0.61.1, pulled from `ghcr.io/google/cadvisor` (gcr.io has no newer tags). Needs Docker 25 or newer. `container_start_time_seconds` now carries the time the container last started; the creation time moved to `container_creation_time_seconds`.
- `ops_abracadabra`: v0.5.0. It reads the Alpenglow log format; logs in the older tuple format no longer yield block, notarize and finalize events.
- `ops_exposure_scan`: the `trigger` entry point takes `ops_exposure_scan_trigger_proxy_command`, for inventories whose ProxyCommand is built from `inventory_hostname`.

## 0.1.0 (2026-11-28)

- First release: 59 roles, the role standard and CI.
- `sys_tailscale`: a setting built from an inventory variable with the wrapped role's name, such as `sys_tailscale_authkey: "{{ tailscale_authkey }}"`, no longer ends in "Recursive loop detected in template".
- `sys_unattended_upgrades`: with `state: absent` the role stops the apt timers before it masks them, so they no longer end up "failed" with "Unit to trigger vanished". Timers that are already failed get their state reset.
