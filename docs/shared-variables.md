# Shared variables

Some values are the same for every role on a host. They have collection-wide names with the prefix `solana_`. No role defines them. A role that needs one maps it onto a variable of its own in `defaults/main.yaml`, so you can set the shared variable once and still override it for one role.

| Variable | Meaning |
|---|---|
| `solana_cluster` | Cluster the node is on, such as `mainnet-beta` or `testnet`. |
| `solana_identity_pubkey` | Public key of the validator identity. |
| `solana_key_fetch_command` | Command that fetches a keypair from your key service, such as `/usr/local/bin/key-fetch`. If it is not set, roles read keypairs from files on the host. The README of `ops_key_scratch_sweep` says what the command has to do. |
| `solana_rpc_url` | RPC endpoint that tools use to read from the chain and to send transactions, such as `https://rpc.example.com`. |
| `solana_unit` | Systemd unit of the validator, such as `agave.service`. |
| `solana_user` | Account the validator runs under. Roles use `sol` if it is not set. |
| `solana_vote_account` | Public key of the validator's vote account. |
