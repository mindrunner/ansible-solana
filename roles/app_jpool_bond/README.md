# app_jpool_bond

Keeps the performance bond of a validator at JPool topped up. The role installs a pinned release of [jpool-bond-rs](https://github.com/mindrunner/jpool-bond-rs), its configuration and a daily timer. Each run asks JPool how much bond the validator needs. If the bond is worth less than the trigger, the run tops it up from a payer wallet in one transaction and writes its numbers as Prometheus metrics.

The payer is a wallet of its own, never the validator identity. The tool has hard limits that the configuration cannot raise, among them 10 SOL per run and one top-up in 20 hours.

The timer is persistent, and a persistent timer that is started with an old time stamp runs its service at once. The role sets the stamp before it starts or restarts the timer, so a play never triggers a top-up.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13, on x86_64 with the default download. The account has to exist, and so does the textfile directory. The payer wallet needs SOL.

## Variables

- `app_jpool_bond_payer_pubkey`: the public key of the payer wallet. You have to set it.
- `app_jpool_bond_payer_keypair`: the content of its keypair file, from your vault. Or put the file at `app_jpool_bond_payer_keypair_path` yourself.
- `app_jpool_bond_textfile_dir` and `app_jpool_bond_textfile_group`: where the metrics go. The directory is required.
- `solana_rpc_url` and `solana_vote_account`: shared variables of this collection, both required. With `solana_identity_pubkey` set, the role refuses a payer that is the identity.
- `app_jpool_bond_trigger_ratio`, `app_jpool_bond_target_ratio`, `app_jpool_bond_max_topup_sol`, `app_jpool_bond_payer_reserve_sol`: how the bond is sized. The defaults are the tool's own.
- `app_jpool_bond_state`: `absent` removes everything again.

`ansible-doc -t role mindrunner.solana.app_jpool_bond` lists the variables.

## Example

```yaml
- name: Keep the JPool bond topped up
  hosts: all
  become: true
  vars:
    solana_rpc_url: https://rpc.example.com
    solana_vote_account: "{{ validator_vote_account }}"
  roles:
    - role: mindrunner.solana.app_jpool_bond
      vars:
        app_jpool_bond_payer_pubkey: "{{ bond_payer_pubkey }}"
        app_jpool_bond_payer_keypair: "{{ vault_bond_payer_keypair }}"
        app_jpool_bond_textfile_dir: /var/lib/alloy/textcollector
        app_jpool_bond_textfile_group: alloy
```
