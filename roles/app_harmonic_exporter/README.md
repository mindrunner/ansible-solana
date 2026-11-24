# app_harmonic_exporter

Polls the read-only API of the Harmonic dashboard (`dashboard.harmonic.gg/api/v1`) and writes the result as `harmonic.prom` into the directory of a Prometheus textfile collector. That puts Harmonic's view of your validators next to your host metrics: status and client version, block revenue per epoch, the rev share and its payouts, and compliance records.

The data covers your whole organization, so run the exporter on one host only. Two hosts would export the same series twice.

A timer starts the exporter every 15 minutes. It is a Python script that needs the standard library only and runs as its own system account under a hardened systemd unit. When an API call fails, the run keeps the previous metrics, sets `harmonic_exporter_last_run_success 0` and exits with an error.

The epoch metrics assume 432000 slots per epoch, as on mainnet.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13, with Python 3. A Prometheus textfile collector has to read the directory you name, for example Grafana Alloy or node_exporter.

## Variables

- `app_harmonic_exporter_api_key`: required. A read-only API key, created at <https://dashboard.harmonic.gg/settings/api-keys>. It is stored in `/etc/harmonic-exporter/env`, readable by root and the exporter's group.
- `app_harmonic_exporter_textfile_dir`: required. The directory of the textfile collector. It has to exist.
- `app_harmonic_exporter_textfile_group`: the group that may write to that directory, if the exporter needs one to write there.
- `app_harmonic_exporter_state`: `absent` removes the exporter and its metrics file.

`ansible-doc -t role mindrunner.solana.app_harmonic_exporter` lists the variables.

## Metrics

Every validator series has the labels `identity` and `name`.

| Metric | Meaning |
|---|---|
| `harmonic_validator_active` | 1 when Harmonic reports the validator as active (label `status`) |
| `harmonic_validator_client_current` | 1 when the client runs Harmonic's latest version |
| `harmonic_validator_info` | Client, version, latest version, region, strategy, vote |
| `harmonic_validator_skip_rate_7d_pct`, `_activated_stake_lamports`, `_last_vote_timestamp_seconds`, `_connected_since_timestamp_seconds` | Profile values |
| `harmonic_epoch_revenue_lamports{period,epoch,kind}` | Block revenue for the current and the previous epoch, summed from the slot ledger by `slot // 432000`. `kind` is total, base_fees, priority_fees, jito_tips, harmonic_priority_fees or harmonic_tips |
| `harmonic_epoch_revenue_usd{kind=total\|harmonic}` | The same in USD |
| `harmonic_epoch_slots{kind=leader\|produced\|skipped}` | Leader slots per epoch |
| `harmonic_month_revenue_lamports{kind}` | Month to date |
| `harmonic_epoch_rev_share_lamports`, `_rev_share_rate_bps`, `_searcher_wins` | Searcher rev share per epoch |
| `harmonic_payout_lamports{state=owed\|paid\|outstanding}` | Rev share payouts over the lookback window |
| `harmonic_payout_due_epochs`, `harmonic_payout_oldest_due_epochs_behind` | How far Harmonic is behind on paying |
| `harmonic_payout_last_paid_timestamp_seconds` | 0 while nothing was ever paid |
| `harmonic_compliance_records{day=today\|yesterday,outcome}` | Compliance records per UTC day. `outcome` is all, landed, not_landed or failed |
| `harmonic_exporter_last_run_success`, `_last_run_timestamp_seconds`, `_last_run_duration_seconds` | Status of the run |

## Example

```yaml
- name: Export Harmonic data
  hosts: metrics_host
  become: true
  roles:
    - role: mindrunner.solana.app_harmonic_exporter
      vars:
        app_harmonic_exporter_api_key: "{{ vault_harmonic_api_key }}"
        app_harmonic_exporter_textfile_dir: /var/lib/alloy/textcollector
        app_harmonic_exporter_textfile_group: alloy
```
