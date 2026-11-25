# app_iris

Runs [iris](https://github.com/Astralane/iris-rs), a transaction sender for Solana, as a systemd service. iris takes transactions over JSON-RPC and QUIC and sends them to the upcoming leaders over connections that are signed with a validator identity.

The iris project publishes no binaries. You build one from its source and give it to the role, as a download with a checksum or as a file on the controller.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. The account has to exist and has to be able to read the identity keypair. Open the two transaction ports in your firewall for the clients that may send.

## Variables

- `app_iris_download_url` with `app_iris_checksum`, or `app_iris_binary_src`: where the binary comes from. You have to set one of the two.
- `app_iris_identity_keypair_path`: the identity keypair on the host. You have to set it.
- `solana_rpc_url` and `app_iris_ws_url`: the endpoints iris reads the cluster from. Both are required.
- `app_iris_address` and `app_iris_quic_bind_address`: where iris takes transactions, on all interfaces by default.
- `app_iris_prometheus_addr`: the metrics, on `127.0.0.1:10025` by default.

`ansible-doc -t role mindrunner.solana.app_iris` lists the variables.

## Example

```yaml
- name: Run the transaction sender
  hosts: all
  become: true
  vars:
    solana_rpc_url: http://rpc.example.com:8899
  roles:
    - role: mindrunner.solana.app_iris
      vars:
        app_iris_binary_src: files/iris
        app_iris_ws_url: ws://rpc.example.com:8900
        app_iris_identity_keypair_path: /home/sol/validator-keypair.json
```
