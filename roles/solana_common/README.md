# solana_common

Prepares a host for a Solana client. The role creates the account the client runs under, gives it read access to the journal and puts the Solana tools on its PATH. It creates the ledger, accounts and snapshot directories and raises the limits for open files and locked memory.

The role does not install a client. Run it before the role or the steps that do.

## Requirements

Runs on Ubuntu 24.04 and 26.04, Debian 13 or Arch Linux. Mount your data disks first, for example with `mindrunner.linux.sys_disk_init`, so that the directories land on them.

The kernel caps the number of open files of a process at `fs.nr_open`. On Ubuntu 24.04 that is 1048576, below the limit this role sets, and a limit above the cap is not applied at all. Raise `fs.nr_open` to at least the limit, for example with `mindrunner.linux.sys_sysctl`. Ubuntu 26.04 needs nothing.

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
