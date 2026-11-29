# ops_sol_balance

Exports the SOL balance of accounts you list as Prometheus textfile metrics. A timer runs a script every five minutes that asks an RPC endpoint for the balance of each account and writes `sol_balances.prom`. Each account also exports the thresholds you give it, so one alert rule can cover all accounts.

The script runs as its own system account under a hardened systemd unit. The RPC URLs are stored in an environment file that only root can read.

## Requirements

Runs on Ubuntu 24.04 and 26.04, on Debian 13 and on Arch Linux. A Prometheus textfile collector has to read the directory you name, for example Grafana Alloy or node_exporter.

## Variables

- `ops_sol_balance_textfile_dir`: required. The directory of the textfile collector. It has to exist.
- `ops_sol_balance_accounts`: the accounts, each with `name`, `address`, `network` and its thresholds.
- `ops_sol_balance_rpc_urls`: one RPC URL per network name that the accounts use.
- `ops_sol_balance_textfile_group`: the group that may write to the textfile directory, if the check needs one to write there.

`ansible-doc -t role mindrunner.solana.ops_sol_balance` lists the variables.

## Metrics

| Metric | Meaning |
|---|---|
| `sol_balance{address,name,network}` | Balance in SOL. Missing for an account that could not be read in the last run |
| `sol_balance_warning_threshold{address,name,network}` | `warning_threshold_sol` of the account. Not exported when it is 0 |
| `sol_balance_max_threshold{address,name,network}` | `max_threshold_sol` of the account, if set |

An alert for low balances compares `sol_balance` with `sol_balance_warning_threshold` on the same labels. An account with a threshold of 0 is watched but never alerts.

## Example

```yaml
- name: Watch account balances
  hosts: monitoring_host
  become: true
  roles:
    - role: mindrunner.solana.ops_sol_balance
      vars:
        ops_sol_balance_textfile_dir: /var/lib/alloy/textcollector
        ops_sol_balance_textfile_group: alloy
        ops_sol_balance_rpc_urls:
          mainnet-beta: "{{ vault_mainnet_rpc_url }}"
        ops_sol_balance_accounts:
          - name: node1-identity
            address: "{{ node1_identity_pubkey }}"
            network: mainnet-beta
            warning_threshold_sol: 0.5
          - name: node1-vote
            address: "{{ node1_vote_pubkey }}"
            network: mainnet-beta
            warning_threshold_sol: 0
```
