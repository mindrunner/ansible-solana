# mindrunner.solana

Ansible roles for hosts that run a Solana validator or RPC node. The roles prepare the host for a Solana client, install the tooling around a running node (metrics, watchdogs, housekeeping) and deploy services next to it.

The general server roles (disks, network, firewall, users, kernel settings, monitoring agents) are in a collection of their own, [mindrunner.linux](https://github.com/mindrunner/ansible-linux).

Every role works on one host and installs from public sources only. You find the rules all roles follow in [docs/role-standard.md](docs/role-standard.md).

## Install

Add the collection to your `requirements.yaml` and pin a tag:

```yaml
collections:
  - name: git+https://github.com/mindrunner/ansible-solana.git
    type: git
    version: v0.16.0
```

```sh
ansible-galaxy collection install -r requirements.yaml
```

The collection needs ansible-core 2.22 or newer.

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
