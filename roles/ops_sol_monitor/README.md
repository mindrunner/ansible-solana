# ops_sol_monitor

Exports the numbers of one validator as Prometheus metrics. A timer runs a script that asks an RPC endpoint with the `solana` command line tool and writes `sol.prom` for a textfile collector: the active, activating and deactivating stake of the vote account, the rank by credits, commission, skip rate, delinquency, credits, and the balances of the vote account and the identity.

A run that cannot reach the endpoint, or does not find the vote account in the validator list, fails and leaves the file of the last good run in place.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. The host needs the `solana` command line tool and the account. The textfile directory has to exist, and something has to collect it, for example `mindrunner.linux.ops_alloy`.

Every run lists all validators twice and all stake accounts of the vote account. With the default of one run a minute that is a steady load on the RPC endpoint.

## Variables

- `ops_sol_monitor_textfile_dir` and `ops_sol_monitor_textfile_group`: where the metrics go. The directory is required.
- `solana_rpc_url`, `solana_vote_account` and `solana_identity_pubkey`: shared variables of this collection, all required.
- `ops_sol_monitor_interval`: how often the script runs, `1min` by default.
- `ops_sol_monitor_solana_bin_dir`: the directory of the `solana` tool, if it is not where the Agave installer puts it for the account `sol`.

`ansible-doc -t role mindrunner.solana.ops_sol_monitor` lists the variables.

## Example

```yaml
- name: Export the validator metrics
  hosts: all
  become: true
  vars:
    solana_rpc_url: https://rpc.example.com
    solana_vote_account: "{{ validator_vote_account }}"
    solana_identity_pubkey: "{{ validator_identity_pubkey }}"
  roles:
    - role: mindrunner.solana.ops_sol_monitor
      vars:
        ops_sol_monitor_textfile_dir: /var/lib/alloy/textcollector
        ops_sol_monitor_textfile_group: alloy
```
