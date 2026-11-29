# ops_abracadabra

Installs [abracadabra](https://github.com/a3mc/abracadabra), a terminal viewer for the logs of a Solana validator. The role downloads a pinned release, checks its checksum and installs a wrapper script. The wrapper starts abracadabra on the journal of your validator's systemd unit, so you only type `abracadabra`.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13, on x86_64. The project publishes no other builds. The host has to reach `github.com`.

## Variables

- `solana_unit`: the systemd unit of your validator, such as `agave.service`. It is a shared variable of this collection. You can set `ops_abracadabra_unit` for this role alone.
- `ops_abracadabra_version` and `ops_abracadabra_checksum`: set both to install another release.
- `ops_abracadabra_install_dir`: the role owns this directory. Each release gets a directory of its own in it, and the role removes the directories of other releases.

`ansible-doc -t role mindrunner.solana.ops_abracadabra` lists the variables.

## Example

```yaml
- name: Install the log viewer
  hosts: all
  become: true
  vars:
    solana_unit: agave.service
  roles:
    - role: mindrunner.solana.ops_abracadabra
```
