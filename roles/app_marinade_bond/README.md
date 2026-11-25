# app_marinade_bond

Tops up the bond of a validator in Marinade Select. The role installs a script, a oneshot unit and a daily timer. Each run reads the bond and the Select stake of your vote account. If the bond is below the trigger, the run opens a stake account from a payer wallet, delegates it to the vote account and hands both authorities to the withdrawer authority of Marinade's validator bonds program. With that handover the bond is funded, and the payer cannot undo it.

The script uses the Solana command line tool, `curl`, `jq` and `bc`, and no code from Marinade. It uses one stake account per UTC day, so it pays at most one top-up a day. A run first finishes accounts that an earlier run left unfinished. It writes its numbers as Prometheus metrics with the prefix `validator_bonds_`. The names on the host (`validator-bonds-maintain`) come from the name of Marinade's program.

The payer is a separate wallet, never the validator identity. A run never funds a bond that holds less than `app_marinade_bond_sanity_min_sol`, so you fund a new bond by hand first.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. The account has to exist, and so does the textfile directory. The Solana command line tool has to be installed in `app_marinade_bond_solana_bin_dir`. The payer wallet needs SOL.

The script refuses an RPC URL that names a local endpoint or one of the public Solana endpoints.

## Variables

- `app_marinade_bond_bond_account`: the address of your bond account. You have to set it.
- `app_marinade_bond_payer_pubkey`: the public key of the payer wallet. You have to set it.
- `app_marinade_bond_payer_keypair`: the content of its keypair file, from your vault. Or put the file at `app_marinade_bond_payer_keypair_path` yourself.
- `app_marinade_bond_textfile_dir` and `app_marinade_bond_textfile_group`: where the metrics go. The directory is required.
- `solana_rpc_url` and `solana_vote_account`: shared variables of this collection, both required. With `solana_identity_pubkey` set, the role refuses a payer that is the identity.
- `app_marinade_bond_trigger_ratio`, `app_marinade_bond_target_ratio`, `app_marinade_bond_max_topup_sol`, `app_marinade_bond_payer_reserve_sol`: how the bond is sized. With the defaults the bond is 1 SOL for every 2,000 SOL of Select stake and at least 5 SOL. A run tops it up to twice that when it falls below 1.5 times that, with at most 10 SOL.
- `app_marinade_bond_state`: `absent` takes everything off the host again, the payer keypair included.

`ansible-doc -t role mindrunner.solana.app_marinade_bond` lists the variables.

To try the script by hand, run it as the account with `DRY_RUN=1`. It then reads everything and logs what it would do. `TOPUP_OVERRIDE=<SOL>` lowers the top-up of one run.

## Example

```yaml
- name: Keep the Marinade bond topped up
  hosts: all
  become: true
  vars:
    solana_rpc_url: https://rpc.example.com
    solana_vote_account: "{{ validator_vote_account }}"
  roles:
    - role: mindrunner.solana.app_marinade_bond
      vars:
        app_marinade_bond_bond_account: "{{ marinade_bond_account }}"
        app_marinade_bond_payer_pubkey: "{{ bond_payer_pubkey }}"
        app_marinade_bond_payer_keypair: "{{ vault_bond_payer_keypair }}"
        app_marinade_bond_textfile_dir: /var/lib/alloy/textcollector
        app_marinade_bond_textfile_group: alloy
```
