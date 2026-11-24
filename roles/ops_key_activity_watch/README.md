# ops_key_activity_watch

Watches the accounts of your validators on chain and reports transactions that you did not expect. A timer runs a Python script every 30 seconds. The script reads the new transactions of every watched account from an RPC endpoint and writes what it finds as Prometheus textfile metrics, so you can alert on them.

For the identity, vote and withdrawer accounts of a validator it reports two kinds of events:

- `authority_change`: a vote account instruction that is neither a vote nor a withdrawal, such as a new authority or a new identity, and a stake authority handed to an address you did not list.
- `unknown_destination`: SOL or tokens leave a watched account, or stake is withdrawn, and the receiver is not in your list of allowed destinations.

You can also name tracked wallets, where every outflow above a limit is an event, and deposit addresses, where every inflow is one.

The script uses the Python standard library only and runs as its own system account under a hardened systemd unit. With `--backtest ADDRESS` it replays the history of one address and prints what it would have reported, which helps to fill the list of allowed destinations before you alert on the metrics.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13, with Python 3. A Prometheus textfile collector has to read the directory you name, for example Grafana Alloy or node_exporter.

You need an RPC endpoint per network that serves transaction history (`getSignaturesForAddress`, `getTransaction`). The watcher is only useful if it runs somewhere else than on the validator it watches.

## Variables

- `ops_key_activity_watch_networks`: required. What to watch per network: `validators`, `allowed_destinations`, `allowed_programs`, `tracked_wallets`, `deposit_addresses`.
- `ops_key_activity_watch_rpc_urls`: required. One RPC URL per network. The URLs are stored in an environment file that only root and the watcher's group can read.
- `ops_key_activity_watch_textfile_dir`: required. The directory of the textfile collector.
- `ops_key_activity_watch_textfile_group`: the group that may write to that directory, if the watcher needs one to write there.
- `ops_key_activity_watch_state`: `absent` removes the watcher.

`ansible-doc -t role mindrunner.solana.ops_key_activity_watch` lists the variables.

## Metrics

| Metric | Meaning |
|---|---|
| `key_activity_watch_event_timestamp_seconds` | Detection time of a recent event, with the account, the kind and the destinations as labels |
| `key_activity_watch_events_total` | Events per watched account |
| `key_activity_watch_poll_success` | 1 when the last poll of an account worked |
| `key_activity_watch_last_success_timestamp_seconds` | Last successful poll of an account |
| `key_activity_watch_tracked_balance` | Balance of a tracked wallet or deposit address per token |
| `key_activity_watch_last_run_timestamp_seconds` | Time of the last run |

Alert on `key_activity_watch_events_total` going up, and on `key_activity_watch_last_run_timestamp_seconds` getting old, because a watcher that stopped reports nothing.

## Example

```yaml
- name: Watch the validator accounts
  hosts: monitoring_host
  become: true
  roles:
    - role: mindrunner.solana.ops_key_activity_watch
      vars:
        ops_key_activity_watch_textfile_dir: /var/lib/alloy/textcollector
        ops_key_activity_watch_textfile_group: alloy
        ops_key_activity_watch_rpc_urls:
          mainnet: "{{ vault_mainnet_rpc_url }}"
        ops_key_activity_watch_networks:
          mainnet:
            validators:
              node1:
                identity: "{{ node1_identity_pubkey }}"
                vote: "{{ node1_vote_pubkey }}"
                withdrawer: "{{ node1_withdrawer_pubkey }}"
            allowed_destinations:
              treasury: "{{ treasury_pubkey }}"
```
