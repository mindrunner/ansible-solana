# ops_node_tools

Installs two short scripts for the account a Solana node runs under. `fw-show` prints the firewall rules with `sudo -n /usr/sbin/ufw status verbose`. If sudo needs a password, the script fails without prompting you. `pk` prints the public key of a keypair file, by default `~/.config/solana/id.json`. The role also links `watch` to `monitor`, the status view that `agave_dist` and `firedancer_dist` install, so the same command works on both clients.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. The script directory has to exist; `solana_common` creates it. `pk` needs `solana-keygen` on the PATH and `fw-show` needs ufw.

## Variables

Nothing has to be set.

- `solana_user`: the account, a shared variable of this collection. The default is `sol`.

`ansible-doc -t role mindrunner.solana.ops_node_tools` lists the variables.

## Example

```yaml
- name: Helper scripts for the node account
  hosts: solana
  become: true
  roles:
    - role: mindrunner.solana.solana_common
    - role: mindrunner.solana.ops_node_tools
```
