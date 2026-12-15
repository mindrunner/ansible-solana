# sys_shred_fwd

Runs [shred-fwd](https://github.com/mindrunner/shred-fwd), a small forwarder for UDP shreds. An instance captures the packets for one port with an `AF_PACKET` socket and sends their payload to a list of receivers, while the validator that owns the port still gets every packet. Use it to feed a second machine with the shreds a validator receives, or to turn a multicast group into unicast.

The role installs a pinned release and one unit per instance, `shred-fwd-<name>.service`. Each unit runs as a throwaway user that holds `CAP_NET_RAW` and nothing else. If you change an instance, only that instance restarts. An instance you take off the list is stopped and its unit deleted on the next run. That goes for every unit named `shred-fwd-*.service` in `/etc/systemd/system`, so keep other units out of that name.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13, on x86_64 with the default download.

## Variables

- `sys_shred_fwd_instances`: the forwarders. Each entry needs `name`, `listen_port` (the UDP port to capture), `dests` (a list of `address:port`) and `metrics_port`. Optional are `iface` (default: every interface), `dst_ip` (capture only packets for this destination address) and `metrics_bind` (default `127.0.0.1`).
- `sys_shred_fwd_version`, `sys_shred_fwd_download_url`, `sys_shred_fwd_checksum`: the release to install. The units need 0.2.0 or newer.
- `sys_shred_fwd_state`: `absent` takes every instance and the binary off the host.

`ansible-doc -t role mindrunner.solana.sys_shred_fwd` lists the variables.

The receivers in `dests` see the forwarding host as the sender. A destination must not be the captured port on the same host, or the instance captures what it sent and loops.

From 0.3.0, each instance uses the kernel receive buffer by default. Check `shred_fwd_rcvbuf_bytes` after an upgrade. If your system default is small, set `rcvbuf: 16777216` on the instance to request the same size as 0.2.0. Linux caps the request at `net.core.rmem_max`.

Scrape `http://127.0.0.1:<metrics_port>/metrics`. The forwarder reports kernel drops in `shred_fwd_packets_dropped_total`. Look for queue overflows in `shred_fwd_queue_dropped_total` and failed sends in `shred_fwd_send_errors_total`. See the [full metrics list](https://github.com/mindrunner/shred-fwd/blob/v0.3.0/README.md#metrics) for queue depth and latency.

## Example

```yaml
- name: Forward the shreds of a validator
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_shred_fwd
      vars:
        sys_shred_fwd_instances:
          - name: tvu
            listen_port: 8001
            dests:
              - 192.0.2.10:8001
              - 192.0.2.11:8001
            metrics_port: 9400
```
