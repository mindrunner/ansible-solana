# app_redis_local

Runs Redis from the distribution's package as a cache for a service on the same host. The role replaces `redis.conf` with a small configuration: Redis listens on 127.0.0.1 only, has a memory limit with LRU eviction and writes nothing to disk. The data is gone after a restart.

The role sets no password. Keep Redis on the loopback interface.

## Requirements

Runs on Ubuntu 24.04 and 26.04, on Debian 13 and on Arch Linux. Arch Linux has no Redis package any more; there the role installs Valkey, the fork of Redis that the distribution carries, which speaks the same protocol. The pid file, the log file and the owner of the configuration follow the package. On Arch Linux Valkey logs to the journal.

## Variables

Nothing has to be set.

- `app_redis_local_maxmemory`: the memory limit, 512mb by default.
- `app_redis_local_port`: the port, 6379 by default.
- `app_redis_local_save` and `app_redis_local_appendonly`: set them if you want Redis to persist its data after all.

`ansible-doc -t role mindrunner.solana.app_redis_local` lists the variables.

## Example

```yaml
- name: Run a local cache
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.app_redis_local
      vars:
        app_redis_local_maxmemory: 1gb
```
