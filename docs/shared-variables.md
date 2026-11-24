# Shared variables

Some values are the same for every role on a host. They have collection-wide names with the prefix `solana_`. No role defines them. A role that needs one maps it onto a variable of its own in `defaults/main.yaml`, so you can set the shared variable once and still override it for one role.

| Variable | Meaning |
|---|---|
| `solana_rpc_url` | RPC endpoint that tools use to read from the chain and to send transactions, such as `https://rpc.example.com`. |
| `solana_unit` | Systemd unit of the validator, such as `agave.service`. |
