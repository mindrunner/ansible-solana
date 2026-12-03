# mindrunner.solana

Ansible roles for hosts that run a Solana validator or RPC node. The roles prepare the host for a Solana client, install the tooling around a running node (metrics, watchdogs, housekeeping) and deploy services next to it.

The general server roles (disks, network, firewall, users, kernel settings, monitoring agents) are in a collection of their own, [mindrunner.linux](https://github.com/mindrunner/ansible-linux).

Every role works on one host and installs from public sources only. You find the rules all roles follow in [docs/role-standard.md](docs/role-standard.md).

## Roles

| Role | What it does |
|---|---|
| `agave_dist` | Installs and configures the Agave validator for an RPC node or a voting validator |
| `app_cm_rs` | Runs cm, a snapshot manager for Solana nodes that fetches snapshots from peers |
| `app_doublezero` | Installs the DoubleZero client and connects the host to the DoubleZero network |
| `app_harmonic_exporter` | Exports data of the Harmonic dashboard API as Prometheus textfile metrics |
| `app_iris` | Runs iris, a Solana transaction sender, as a systemd service |
| `app_jpool_bond` | Keeps the JPool bond of a Solana validator topped up |
| `app_marinade_bond` | Keeps the Marinade bond of a Solana validator topped up |
| `app_solana_explorer` | Runs a Solana explorer web interface in a container |
| `app_svmgov` | Installs svmgov, the CLI for Solana validator governance, with a wrapper that signs with the identity |
| `app_thevault_payment` | Pays the invoices of The Vault for a Solana validator |
| `app_validator_ha` | Installs an HA manager and a failover tool that switch a Solana validator between its active and its passive identity |
| `app_votor_viewer` | Serves a static page that shows a votor vote history file |
| `build_sol` | Scripts that build Agave and Firedancer from source and install the builds from an artifact store |
| `firedancer_dist` | Installs and configures the Firedancer validator for an RPC node or a voting validator |
| `ops_abracadabra` | Installs abracadabra, a terminal viewer for validator logs |
| `ops_agave_watchdog` | Restarts a validator unit that runs but stays unhealthy |
| `ops_jito_bam` | Claims the Jito BAM Boost rewards of a Solana validator every day |
| `ops_key_activity_watch` | Watches validator accounts for transactions that move funds or authority to unknown addresses |
| `ops_key_scratch_sweep` | Shreds key files that were left on tmpfs and provides the key scratch include |
| `ops_node_tools` | Small helper scripts for operators of a Solana node |
| `ops_sol_balance` | Exports the SOL balance of chosen accounts as Prometheus textfile metrics |
| `ops_sol_monitor` | Exports stake, rank, credits and balances of a Solana validator as Prometheus metrics |
| `ops_sol_treasury` | Runs a daily pipeline that moves the SOL a Solana validator earns |
| `ops_solana_exporter` | Runs solana-exporter in a container to export validator metrics |
| `ops_validator_info` | Publishes the validator info of a Solana validator on-chain |
| `solana_client` | Checks which Solana client a host runs before other roles act on it |
| `solana_common` | Prepares a host for a Solana client with the account, the data directories and the limits |
| `sys_shred_fwd` | Runs shred-fwd instances that copy UDP shreds to other hosts |

## Install

Install the collection from Ansible Galaxy:

```sh
ansible-galaxy collection install mindrunner.solana
```

Or add it to your `requirements.yaml` with a pinned version:

```yaml
collections:
  - name: mindrunner.solana
    version: 0.4.3
```

```sh
ansible-galaxy collection install -r requirements.yaml
```

To install a tag straight from GitHub instead:

```yaml
collections:
  - name: git+https://github.com/mindrunner/ansible-solana.git
    type: git
    version: v0.4.3
```

The collection needs ansible-core 2.19 or newer.

## Use

Call a role by its full name, `mindrunner.solana.<role>`, in a play that runs with `become: true`.

```sh
ansible-doc -t role --list mindrunner.solana
ansible-doc -t role mindrunner.solana.<role>
```

The first command lists the roles, the second prints the variables of one role. Each role's README has an example play.

## Development

```sh
python3 -m venv .venv
.venv/bin/pip install -r tests/requirements.txt ansible-core
PATH="$PWD/.venv/bin:$PATH" tests/check.sh
```

`tests/check.sh` runs the same checks as CI.

## License

Apache-2.0, see [LICENSE](LICENSE).
