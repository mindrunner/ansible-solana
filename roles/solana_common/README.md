# solana_common

Prepares a host for a Solana client. The role creates the account the client runs under, gives it read access to the journal and puts the Solana tools on its PATH. It creates the ledger, accounts and snapshot directories and raises the limits for open files and locked memory.

The role does not install a client. Run it before the role or the steps that do.

## Requirements

Runs on Ubuntu 24.04 and 26.04, Debian 13 or Arch Linux. Mount your data disks first, for example with `mindrunner.linux.sys_disk_init`, so that the directories land on them.

The kernel caps the number of open files of a process at `fs.nr_open`. On Ubuntu 24.04 that is 1048576, below the limit this role sets, and a limit above the cap is not applied at all. Raise `fs.nr_open` to at least the limit, for example with `mindrunner.linux.sys_sysctl`. Ubuntu 26.04 needs nothing.

## Sudo permissions

Install sudo with visudo and the standard sudoers.d include before running the role. Use a dedicated local account. The role removes it from the sudo, wheel and admin groups. An admin primary group stops the run.

The rule in `/etc/sudoers.d/99-solana-node` denies earlier broad grants, including those from groups an older process still holds. Check for later overrides during rollout. Both clients can show UFW status. Each rule fixes the path and arguments. Agave can start, stop and restart its unit. Firedancer can run the monitor with the system configuration. Validators can also stop or kill the client and manage the HA unit during a halt. A cluster restart excludes enabling HA.

If you use a custom validator unit, set `solana_unit` so HA can stop or kill that service. The Agave operator scripts still use `agave.service`. To keep the manager disabled, set `solana_ha_manager_service_enabled: false`. Replace any `app_validator_ha_manager_service_enabled` override with this setting so the sudo policy follows it.

Run `solana_common` before the HA preflight whenever you change those settings, `solana_client`, `solana_validator_mode` or `solana_cluster_restart`. Apply the matching operator scripts and HA changes in the same deployment.

## Variables

Nothing has to be set.

- `solana_user`: the account, a shared variable of this collection. The default is `sol`.
- `solana_common_ledger_dir`: the ledger directory, `/mnt/ledger` by default.
- `solana_common_accounts_dirs`: the accounts directories.
- `solana_common_snapshots_dir`: the snapshot directory, if the role should create one.
- `solana_common_limits_domain`: who gets the raised limits. The default is the account. `*` raises them for everyone on the host.

`ansible-doc -t role mindrunner.solana.solana_common` lists the variables.

## Example

```yaml
- name: Prepare the host for a Solana client
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.solana_common
      vars:
        solana_common_accounts_dirs:
          - /mnt/accounts
        solana_common_snapshots_dir: /mnt/snapshots
```
