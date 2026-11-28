# ops_exposure_scan

Turns a host into a port scanner that checks other hosts of your inventory from outside. For every target the role works out which ports its firewall variables allow and leaves them out of the scan. Every open port nmap still finds is one that should not be reachable, and the scan writes it as a Prometheus metric.

A timer scans all targets once a day: every TCP port and a list of UDP ports, over IPv4 and IPv6. The entry point `trigger` asks the scanner for one host right away, so a playbook run can end with a scan of the hosts it changed.

Put the scanner in another network than its targets. A scanner inside the same network or VPN sees ports the internet does not.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. The targets have to be hosts of the same inventory, with the firewall variables of `sys_ufw` and `sys_ufw_docker`. The textfile directory has to exist, and something has to collect it, for example Alloy or node_exporter.

## Variables

On the scanner:

- `ops_exposure_scan_textfile_dir`: the textfile directory. You have to set it.
- `ops_exposure_scan_inventory_targets`: the inventory hosts to scan.

On a target, read by the scanner from the target's variables:

- `sys_ufw_ports`, `sys_ufw_docker_allow` entries without a source, and the SSH port unless `sys_ufw_ssh_public_enabled` is off: the allowed ports.
- `ops_exposure_scan_extra_allow`: more allowed ports, as a list of `{proto: tcp, port_from: 8000, port_to: 8020}`.
- `ops_exposure_scan_addresses`: the addresses to scan. The default is `ansible_host`. Add the IPv6 address here.
- `ops_exposure_scan_dns`: names that are resolved at scan time, for hosts with changing addresses.
- `ops_exposure_scan_scanner`: the scanner of this host, for the `trigger` entry point.
- `ops_exposure_scan_trigger_proxy_command`: a command for an SSH ProxyCommand to the scanner, for the `trigger` entry point. The role appends the scanner's inventory name, its address and the port. Set it if the ProxyCommand of your inventory is built from `inventory_hostname`: in a delegated task that is still the current host, so the connection would go to the wrong host.

The metrics are `exposure_scan_open_port`, `exposure_scan_success`, `exposure_scan_last_run_timestamp_seconds` and `exposure_scan_duration_seconds`. Alert on any `exposure_scan_open_port`, on `exposure_scan_success == 0` and on a last run that is too old.

`ansible-doc -t role mindrunner.solana.ops_exposure_scan` lists the variables.

## Example

```yaml
- name: Set up the outside scanner
  hosts: scanner
  become: true
  roles:
    - role: mindrunner.solana.ops_exposure_scan
      vars:
        ops_exposure_scan_textfile_dir: /var/lib/alloy/textcollector
        ops_exposure_scan_inventory_targets: "{{ groups['all'] | difference([inventory_hostname]) }}"

- name: Scan the hosts this run changed
  hosts: all
  become: true
  gather_facts: false
  tasks:
    - name: Ask the scanner for a scan
      ansible.builtin.include_role:
        name: mindrunner.solana.ops_exposure_scan
        tasks_from: trigger
      vars:
        ops_exposure_scan_scanner: scanner
```
