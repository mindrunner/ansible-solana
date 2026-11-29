# ops_agave_watchdog

Restarts a validator unit that is running but stays unhealthy. systemd cannot recover from that state: `Restart=always` only acts when the process exits, and a node that is stuck, for example after a network outage, keeps running. A timer runs a script every minute that asks the local node for `getHealth` and restarts the unit after it has been unhealthy for 15 minutes without a break.

After any start of the unit the watchdog waits two hours before it acts, because a node is unhealthy while it loads a snapshot and catches up. The same wait keeps it from restarting in a loop.

Use it on RPC nodes that do not vote. Do not put it on a voting validator.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. The node has to answer JSON-RPC on the host itself.

## Variables

- `solana_unit`: the systemd unit of the node, a shared variable of this collection. `ops_agave_watchdog_unit` overrides it for this role.
- `ops_agave_watchdog_rpc_url`: the node's own JSON-RPC URL. The default is built from the shared variables `solana_rpc_bind_address` and `solana_rpc_port`, `http://127.0.0.1:8899` when they are unset.
- `ops_agave_watchdog_startup_grace_minutes`: set it longer than a snapshot download and catch-up take on your hosts.
- `ops_agave_watchdog_state`: `absent` removes the watchdog again.

`ansible-doc -t role mindrunner.solana.ops_agave_watchdog` lists the variables.

## Example

```yaml
- name: Watch the RPC nodes
  hosts: rpc
  become: true
  vars:
    solana_unit: agave.service
  roles:
    - role: mindrunner.solana.ops_agave_watchdog
```
