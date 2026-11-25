# app_thevault_payment

Pays the invoices that The Vault issues to a validator each epoch. The role installs a pinned release of [vsol-bond-rs](https://github.com/mindrunner/vsol-bond-rs), its configuration and a daily timer. Each run looks for unpaid invoices for the vote account, pays the oldest ones from a payer wallet within the limits of the configuration, and writes its numbers as Prometheus metrics. The tool pays only the invoicers that The Vault's own reference bot trusts.

The payer is a wallet of its own, never the validator identity. Its keypair stays on the host in a file that only the payment account can read.

The timer is persistent, and a persistent timer that is started with an old time stamp runs its service at once. The role sets the stamp before it starts or restarts the timer, so a play never triggers a payment.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13, on x86_64 with the default download. The textfile directory has to exist. The payer wallet needs the token the invoices are in and some SOL for fees.

## Variables

- `app_thevault_payment_payer_pubkey`: the public key of the payer wallet. You have to set it.
- `app_thevault_payment_payer_keypair`: the content of its keypair file, from your vault. Or put the file at `app_thevault_payment_payer_keypair_path` yourself.
- `app_thevault_payment_textfile_dir` and `app_thevault_payment_textfile_group`: where the metrics go. The directory is required.
- `solana_rpc_url` and `solana_vote_account`: shared variables of this collection, both required. With `solana_identity_pubkey` set, the role refuses a payer that is the identity.
- `app_thevault_payment_max_total`, `app_thevault_payment_max_invoices` and the other limits: the defaults are the values from the tool's configuration example.
- `app_thevault_payment_state`: `absent` removes everything again.

`ansible-doc -t role mindrunner.solana.app_thevault_payment` lists the variables.

## Example

```yaml
- name: Pay the invoices of The Vault
  hosts: all
  become: true
  vars:
    solana_rpc_url: https://rpc.example.com
    solana_vote_account: "{{ validator_vote_account }}"
  roles:
    - role: mindrunner.solana.app_thevault_payment
      vars:
        app_thevault_payment_payer_pubkey: "{{ payment_payer_pubkey }}"
        app_thevault_payment_payer_keypair: "{{ vault_payment_payer_keypair }}"
        app_thevault_payment_textfile_dir: /var/lib/alloy/textcollector
        app_thevault_payment_textfile_group: alloy
```
