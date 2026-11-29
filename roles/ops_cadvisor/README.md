# ops_cadvisor

Runs [cAdvisor](https://github.com/google/cadvisor) as a container, started with Docker Compose. cAdvisor exports CPU, memory, network and disk metrics of every container on the host for Prometheus. It listens on 127.0.0.1 only.

The container mounts the host's root file system read-only, because cAdvisor reads the cgroups and the Docker state from it. The container is not privileged. To count OOM kills cAdvisor reads the kernel log, so the role gives it `/dev/kmsg` and the `SYSLOG` capability.

## Requirements

Runs on Ubuntu 24.04 and 26.04, on Debian 13 and on Arch Linux. The host needs Docker 25 or newer with the compose plugin, for example from `mindrunner.solana.sys_docker`. Needs the `community.docker` collection.

The volumes assume Docker's default data directory, `/var/lib/docker`.

## Variables

Nothing has to be set.

- `ops_cadvisor_version`: the image tag.
- `ops_cadvisor_port`: the port on 127.0.0.1, 18080 by default.
- `ops_cadvisor_args`: arguments for cAdvisor. `--disable_metrics=...` cuts metric families you do not use.
- `ops_cadvisor_dir`: the directory of the Compose project.

`ansible-doc -t role mindrunner.solana.ops_cadvisor` lists the variables.

## Example

```yaml
- name: Export container metrics
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.sys_docker
    - role: mindrunner.solana.ops_cadvisor
      vars:
        ops_cadvisor_args:
          - --disable_metrics=percpu,sched,hugetlb,referenced_memory,cpu_topology,resctrl
```
