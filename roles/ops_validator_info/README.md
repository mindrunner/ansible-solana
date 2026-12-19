# ops_validator_info

Publishes the name, website, description and icon of a Solana validator on-chain. The role installs a script and a oneshot systemd unit that run `solana validator-info publish` with the identity keypair. The unit runs whenever the role changes the script or its configuration, so a new value is published on the next play.

The RPC URL goes into a Solana CLI configuration file and a file `rpc-url` for the RPC helper, both readable only by root and the validator's group. It is not in the script and not on a command line.

## Requirements

Runs on Ubuntu 24.04 and 26.04, Debian 13 and Arch Linux. The host needs the `solana` command line tool, `python3` and the account the validator runs under. The identity pays for the transaction.

## RPC without getProgramAccounts

`solana validator-info publish` looks up the existing info account with `getProgramAccounts`, and Agave 5.0 no longer serves that method. The script probes for it on every run. When it is missing, the CLI talks to a small local proxy (`/usr/local/libexec/validator-info-rpc`) that answers `getProgramAccounts` with an empty list and passes every other call to the RPC. So that the CLI updates the existing account instead of creating a second one, the script passes the account with `--info-pubkey`:

- `ops_validator_info_account`, when set. Record it in the inventory for every identity on such a cluster, so a reinstalled host or the other host of a failover pair updates the same account.
- Otherwise the address from the last publish on this host, in `/var/lib/validator-info/account`.
- Otherwise the CLI creates a new account, and the script logs the line to record.

A recorded account that does not exist on chain (a new genesis) stops the run. Empty the variable and remove the state file to create a new one.

## Variables

- `ops_validator_info_name`: the name of the validator. You have to set it.
- `ops_validator_info_account`: the info account of the identity, used only when the RPC has no `getProgramAccounts` (see above).
- `ops_validator_info_website`, `ops_validator_info_description`, `ops_validator_info_icon`: optional, published when set.
- `ops_validator_info_keypair_path`: the identity keypair on the host. Leave it empty if you set the shared variable `solana_key_fetch_command`. The script then fetches the key for one run and wipes it afterwards.
- `solana_unit` and `solana_rpc_url`: shared variables of this collection, both required.
- `ops_validator_info_solana_bin_dir`: the directory of the `solana` tool. The default is the Agave installer's location for the account `sol`.
- `ops_validator_info_state`: `absent` deletes the script, the RPC helper, the unit and the configuration. What is published on-chain is not touched, and `/var/lib/validator-info/account` stays so that a later `present` updates the same account.

`ansible-doc -t role mindrunner.solana.ops_validator_info` lists the variables.

## Example

```yaml
- name: Publish the validator info
  hosts: all
  become: true
  vars:
    solana_unit: agave.service
    solana_rpc_url: https://rpc.example.com
  roles:
    - role: mindrunner.solana.ops_validator_info
      vars:
        ops_validator_info_name: Example Validator
        ops_validator_info_website: https://example.com
        ops_validator_info_keypair_path: /home/sol/validator-keypair.json
```
