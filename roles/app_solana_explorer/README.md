# app_solana_explorer

Runs a Solana explorer web interface as a container, started with Docker Compose. The explorer is served on 127.0.0.1 and talks to the RPC endpoint you give it. Put a reverse proxy in front of it if you want to reach it from another machine.

The role ships no image and has no default for one. You bring a build of the explorer that listens on port 3000 and reads the RPC URL from `RPC_URL` and `NEXT_PUBLIC_RPC_URL`.

The explorer passes the RPC URL on to every browser that opens it. Use an endpoint whose URL holds no secret.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. The host needs Docker with the compose plugin, for example from `mindrunner.solana.sys_docker`. Needs the `community.docker` collection.

## Variables

- `app_solana_explorer_image`: required. The image with its tag.
- `solana_rpc_url`: the RPC endpoint, a shared variable of this collection. `app_solana_explorer_rpc_url` overrides it for this role.
- `app_solana_explorer_port`: the port on 127.0.0.1, 3000 by default.

`ansible-doc -t role mindrunner.solana.app_solana_explorer` lists the variables.

## Example

```yaml
- name: Run the explorer
  hosts: all
  become: true
  vars:
    solana_rpc_url: https://rpc.example.com
  roles:
    - role: mindrunner.solana.sys_docker
    - role: mindrunner.solana.app_solana_explorer
      vars:
        app_solana_explorer_image: registry.example.com/solana-explorer:1.0.0
```
