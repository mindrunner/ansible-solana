# ops_validator_info

Publishes the name, website, description and icon of a Solana validator on-chain. The role installs a script and a oneshot systemd unit that run `solana validator-info publish` with the identity keypair. The unit runs whenever the role changes the script or its configuration, so a new value is published on the next play.

The RPC URL goes into a Solana CLI configuration file that only root and the validator's group can read. It is not in the script and not on a command line.

## Requirements

Runs on Ubuntu 24.04 and 26.04, Debian 13 and Arch Linux. The host needs the `solana` command line tool and the account the validator runs under. The identity pays for the transaction.

## Variables

- `ops_validator_info_name`: the name of the validator. You have to set it.
- `ops_validator_info_website`, `ops_validator_info_description`, `ops_validator_info_icon`: optional, published when set.
- `ops_validator_info_keypair_path`: the identity keypair on the host. Leave it empty if you set the shared variable `solana_key_fetch_command`. The script then fetches the key for one run and wipes it afterwards.
- `solana_unit` and `solana_rpc_url`: shared variables of this collection, both required.
- `ops_validator_info_solana_bin_dir`: the directory of the `solana` tool. The default is the Agave installer's location for the account `sol`.
- `ops_validator_info_state`: `absent` deletes the script, the unit and the configuration. What is published on-chain is not touched.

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
