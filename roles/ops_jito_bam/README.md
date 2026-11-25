# ops_jito_bam

Claims the Jito BAM Boost rewards of a validator. The role installs [jito-bam-boost-cli](https://github.com/jito-foundation/jito-bam-boost-cli), a script named `bam-claim` and a daily timer. Each run asks the RPC endpoint for the current epoch and tries to claim every epoch from the first one you name up to the last finished one. A claim that fails is logged as skipped, because an epoch can only be claimed once.

You can also run `bam-claim START_EPOCH [END_EPOCH]` by hand as the validator account.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. The account has to exist. The jito-bam-boost-cli project publishes no binary, so you build one from its release tag and give it to the role.

The tool takes the RPC URL only as a command line argument. While a claim runs, other accounts on the host can see the URL in the process list. Keep that in mind if your URL carries an API key.

## Variables

- `ops_jito_bam_download_url` with `ops_jito_bam_checksum`, or `ops_jito_bam_binary_src`: where the tool comes from. You have to set one of the two.
- `ops_jito_bam_first_epoch`: the first epoch with rewards for your validator. You have to set it.
- `ops_jito_bam_keypair_path`: the identity keypair on the host. Leave it empty if you set the shared variable `solana_key_fetch_command`. The script then fetches the key for one run and wipes it afterwards.
- `solana_rpc_url`: a shared variable of this collection, required.
- `solana_cluster`: decides between `mainnet` and `testnet`.
- `ops_jito_bam_on_calendar`: when the claim runs, 06:30 every day by default.
- `ops_jito_bam_state`: `absent` removes everything again.

`ansible-doc -t role mindrunner.solana.ops_jito_bam` lists the variables.

## Example

```yaml
- name: Claim the BAM Boost rewards
  hosts: all
  become: true
  vars:
    solana_rpc_url: https://rpc.example.com
  roles:
    - role: mindrunner.solana.ops_jito_bam
      vars:
        ops_jito_bam_binary_src: files/jito-bam-boost-cli
        ops_jito_bam_first_epoch: 900
        ops_jito_bam_keypair_path: /home/sol/validator-keypair.json
```
