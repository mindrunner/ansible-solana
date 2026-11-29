# Shared variables

Some values are the same for every role on a host. They have collection-wide names with the prefix `solana_`. No role defines them. A role that needs one maps it onto a variable of its own in `defaults/main.yaml`, so you can set the shared variable once and still override it for one role.

| Variable | Type | When unset | Read by | Meaning |
|---|---|---|---|---|
| `solana_client` | str | `agave` | `solana_client` | Client the host runs: `agave` or `firedancer`. The role `solana_client` checks the value. |
| `solana_cluster` | str | `mainnet-beta` | `app_cm_rs`, `app_doublezero`, `app_svmgov`, `app_validator_ha`, `ops_jito_bam` | Cluster the node is on, such as `mainnet-beta` or `testnet`. |
| `solana_identity_pubkey` | str | empty | `app_doublezero`, `app_jpool_bond`, `app_marinade_bond`, `app_thevault_payment`, `app_validator_ha`, `ops_sol_monitor`, `ops_sol_treasury` | Public key of the validator identity. |
| `solana_key_fetch_command` | str | empty | `app_doublezero`, `app_svmgov`, `app_validator_ha`, `ops_jito_bam`, `ops_sol_treasury`, `ops_validator_info` | Command that fetches a keypair from your key service, such as `/usr/local/bin/key-fetch`. If it is not set, roles read keypairs from files on the host. The README of `ops_key_scratch_sweep` says what the command has to do. |
| `solana_rpc_url` | str | empty | `app_cm_rs`, `app_iris`, `app_jpool_bond`, `app_marinade_bond`, `app_solana_explorer`, `app_svmgov`, `app_thevault_payment`, `app_validator_ha`, `ops_jito_bam`, `ops_sol_monitor`, `ops_sol_treasury`, `ops_validator_info` | RPC endpoint that tools use to read from the chain and to send transactions, such as `https://rpc.example.com`. |
| `solana_unit` | str | none | `app_validator_ha`, `ops_abracadabra`, `ops_agave_watchdog`, `ops_validator_info` | Systemd unit of the validator, such as `agave.service`. |
| `solana_user` | str | `sol` | `app_cm_rs`, `app_doublezero`, `app_iris`, `app_jpool_bond`, `app_marinade_bond`, `app_svmgov`, `app_validator_ha`, `build_sol`, `ops_jito_bam`, `ops_node_tools`, `ops_sol_monitor`, `ops_sol_treasury`, `ops_validator_info`, `solana_common` | Account the validator runs under. |
| `solana_vote_account` | str | empty | `app_jpool_bond`, `app_marinade_bond`, `app_thevault_payment`, `ops_sol_monitor`, `ops_sol_treasury` | Public key of the validator's vote account. |

When a shared variable is unset, each role falls back to the value in the column "When unset", unless the role's argument spec says otherwise. `none` means a role that reads the variable fails without it.
