# app_svmgov

Installs [svmgov](https://github.com/solana-foundation/solana-governance), the command line tool for Solana validator governance, together with a wrapper named `validator-gov`. You vote by hand: log in as the validator account and run `validator-gov cast-vote ...`. The wrapper passes everything to svmgov and adds the identity keypair for the subcommands that sign.

The RPC URL goes into the svmgov configuration in the account's home directory, with mode 0600. Without one, svmgov falls back to a public endpoint, so the role insists on it.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. The account has to exist. Not every svmgov release comes with a binary, so you may have to build it from the release tag and give it to the role.

## Variables

- `app_svmgov_download_url` with `app_svmgov_checksum`, or `app_svmgov_binary_src`: where the binary comes from. You have to set one of the two.
- `app_svmgov_keypair_path`: the identity keypair on the host. Leave it empty if you set the shared variable `solana_key_fetch_command`. The wrapper then fetches the key for one call and wipes it afterwards.
- `solana_rpc_url`: a shared variable of this collection, required.
- `solana_cluster`: decides between `mainnet` and `testnet`.
- `app_svmgov_state`: `absent` removes the tool again.

`ansible-doc -t role mindrunner.solana.app_svmgov` lists the variables.

## Example

```yaml
- name: Install the governance tool
  hosts: all
  become: true
  vars:
    solana_rpc_url: https://rpc.example.com
  roles:
    - role: mindrunner.solana.app_svmgov
      vars:
        app_svmgov_binary_src: files/svmgov
        app_svmgov_keypair_path: /home/sol/validator-keypair.json
```
