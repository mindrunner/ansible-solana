# app_doublezero

Installs the DoubleZero client, sets `doublezerod` to one environment and puts the DoubleZero keypair in place. Every way to connect is off by default. You switch on IBRL, multicast publishing or the Edge subscriber setup.

On the primary validator the role can also request the validator access pass and register the wallet for the publisher rewards. Both are on-chain transactions signed with the identity keypair of the validator.

## Requirements

On Ubuntu 24.04 and 26.04 and Debian 13 the role uses the vendor's apt repository. The host has to reach `dl.cloudsmith.io`.

On x86_64 Arch Linux, set `app_doublezero_env` to `mainnet-beta` or `testnet`. Leave both apt version pins empty. The role runs `makepkg` under a temporary systemd account. It checks each vendor archive against its SHA-256 and repacks the binaries and service unit for pacman. Both networks use the same Solana CLI. Each has its own daemon package, which creates the service account through systemd-sysusers.

The role stops if the other network's daemon package is installed. Disconnect from that network and remove its daemon package before switching.

- If the account in `app_doublezero_user` does not exist, the role creates it as a system account. The account of the daemon, `doublezero`, works too. Its home is `/nonexistent`, so set `app_doublezero_config_dir` as well, for example to `/var/lib/doublezero`.
- The access pass step signs with the `solana` command line tool, which has to be in `app_doublezero_solana_bin_dir`.
- The two on-chain steps copy the identity keypair to `/dev/shm` for the signing and wipe it in the same play, so `/dev/shm` has to be a tmpfs. Run `ops_key_scratch_sweep` on the host too. It shreds a key that a killed play left behind, and it knows the scratch prefix of this role, `dz-keys`.
- With `app_doublezero_firewall_enabled` the role needs ufw on the host, for example from `mindrunner.linux.sys_ufw`, and the `community.general` collection.

The firewall rules are off by default. If you leave them off, open this yourself:

- For every mode: UDP port 44880, incoming on the interface `doublezero0`.
- For an Edge subscriber: the GRE protocol, TCP port 179 from `169.254.0.0/16` to `169.254.0.0/16` incoming on `doublezero1`, and UDP port 7733 incoming on `doublezero1`.

## Variables

Supply a DoubleZero keypair if you have none on the host.

- `app_doublezero_keypair`: the content of the DoubleZero keypair file. Leave it empty if `id.json` is already in `app_doublezero_config_dir`.
- `app_doublezero_env`: the DoubleZero environment. The default is the shared variable `solana_cluster`, or `mainnet-beta`. Set it if the name of your cluster and the DoubleZero environment differ.
- `app_doublezero_ibrl_enabled`: connect in IBRL mode. `app_doublezero_ibrl_auth_mode` is `permissioned` or `validator_passport`.
- `app_doublezero_role_type`: `rpc` or `validator`. Only a validator gets the two on-chain steps.
- `app_doublezero_is_primary`: set it on the one host of a failover group that does the on-chain steps.
- `app_doublezero_primary_validator_id` and `app_doublezero_backup_validator_ids`: the validator identities the access pass is for. The first one defaults to the shared variable `solana_identity_pubkey`.
- `app_doublezero_identity_keypair_path`: the identity keypair on the host, for the on-chain steps. Leave it empty if you set the shared variable `solana_key_fetch_command`. The role then runs that command once for each signing step, and the README of `ops_key_scratch_sweep` describes the command.
- `app_doublezero_multicast_publish_enabled`: publish to `app_doublezero_multicast_group`.
- `app_doublezero_publisher_rewards_enabled` and `app_doublezero_rewards_token_owner`: register the wallet that gets the publisher rewards.
- `app_doublezero_edge_subscriber_enabled`: enable the reconciler for Edge feeds. Buying and funding a seat is not part of the role.
- `app_doublezero_firewall_enabled`: add the ufw rules listed above.
- `app_doublezero_version` and `app_doublezero_solana_version`: pin the two apt packages. By default the first run installs missing packages and keeps installed versions.
- `app_doublezero_upgrade_enabled`: upgrade unpinned packages. On Arch, the role upgrades to the versions in [vars/main.yaml](vars/main.yaml) when they are newer. When changing a version, update the archive path and SHA-256 too. If `doublezerod` is running, the role restarts it immediately after upgrading the daemon package. Upgrading the CLI alone leaves it running.

The role requests the access pass once. It then leaves the file `.passport_created` in the configuration directory and requests no new pass when you change the validator IDs.

The role changes the drop-in of `doublezerod` when you change the environment, and restarts the daemon in the same play.

`ansible-doc -t role mindrunner.solana.app_doublezero` lists the variables.

## Example

```yaml
- name: Connect to DoubleZero
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.app_doublezero
      vars:
        app_doublezero_keypair: "{{ vault_doublezero_keypair }}"
        app_doublezero_ibrl_enabled: true
```
