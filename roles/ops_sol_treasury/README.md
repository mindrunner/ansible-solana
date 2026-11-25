# ops_sol_treasury

Moves the SOL that collects in the vote account and on the identity of a Solana validator. The role installs a script with a daily systemd timer, and you choose which actions a run goes through: withdraw from the vote account, send the identity's balance above a floor to a wallet, top up other wallets, delegate stake, deposit into a stake pool. Every action reads the balances first. If its threshold is not met, it does nothing.

The script sends transactions that move funds, so start with one action and small limits. `journalctl -t treasury-pipeline` shows what each run decided. If the host is down at the scheduled time, that run is skipped: the timer is not persistent.

You will not find the RPC URL in the script or on a command line. It goes into a Solana CLI configuration file that only root and the group of the account can read.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. The host needs the `solana` and `solana-keygen` command line tools and the account the validator runs under. The role installs `bc`.

For `stake_pool_deposit` you also need the `spl-stake-pool` tool. The [stake pool project](https://github.com/solana-program/stake-pool) publishes no binary, so you build it from a release tag such as `cli@v3.0.0` and hand it to the role.

Fetched keys live in a scratch directory on `/dev/shm` for one run, and the script wipes it on exit. `ops_key_scratch_sweep` is the backstop for a run that gets killed.

## Variables

- `ops_sol_treasury_steps`: the actions in the order they run. You have to set it. The names are `vote_to_identity`, `vote_withdraw`, `identity_withdraw`, `topup_wallets`, `vote_stake`, `stake_pool_deposit`.
- `solana_rpc_url`, `solana_identity_pubkey`, `solana_vote_account`: shared variables of this collection, all required.
- `ops_sol_treasury_identity_keypair_path`, `ops_sol_treasury_withdrawer_keypair_path`: the identity keypair and the keypair of the vote account's authorized withdrawer, as files on the host. Leave them empty if you set the shared variable `solana_key_fetch_command`. The script then fetches each key for one run.
- `ops_sol_treasury_withdrawer_keypair`: the content of the withdrawer's keypair file, from your vault, if the role should write the file.
- `ops_sol_treasury_identity_withdraw_destination`: the wallet that `identity_withdraw` sends to.
- `ops_sol_treasury_stake_pool_address`: the pool for `stake_pool_deposit`. The tool comes from `ops_sol_treasury_spl_stake_pool_binary_src`, or from `ops_sol_treasury_spl_stake_pool_download_url` with `ops_sol_treasury_spl_stake_pool_checksum`.
- `ops_sol_treasury_cli_keypair_path`: the keypair the tools fall back to if a call names none, by default the identity keypair. `spl-stake-pool` loads it on every call, and `vote_stake` makes it the fee payer and the stake and withdraw authority of the new stake account.
- `ops_sol_treasury_on_calendar`: when the pipeline runs, 03:00 local time by default.
- `ops_sol_treasury_state`: `absent` uninstalls the pipeline.

Every action has thresholds and limits. `ansible-doc -t role mindrunner.solana.ops_sol_treasury` lists the variables.

## Example

```yaml
- name: Run the treasury pipeline
  hosts: all
  become: true
  vars:
    solana_rpc_url: https://rpc.example.com
    solana_identity_pubkey: "{{ validator_identity_pubkey }}"
    solana_vote_account: "{{ validator_vote_account }}"
  roles:
    - role: mindrunner.solana.ops_sol_treasury
      vars:
        ops_sol_treasury_steps:
          - vote_to_identity
          - identity_withdraw
        ops_sol_treasury_identity_keypair_path: /home/sol/validator-keypair.json
        ops_sol_treasury_withdrawer_keypair_path: /home/sol/authorized-withdrawer.json
        ops_sol_treasury_identity_withdraw_destination: "{{ treasury_wallet }}"
```
