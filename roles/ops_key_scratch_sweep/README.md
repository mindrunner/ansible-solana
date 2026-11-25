# ops_key_scratch_sweep

Makes sure no keypair stays on a host. The role has two parts.

The first is a timer that runs a sweep as root every five minutes. The sweep shreds every `*.json` file on `/dev/shm`, directly there or one directory down, that is older than 15 minutes. It logs each one at `auth.err` and counts it in a Prometheus metric, `key_scratch_leaked_files_removed_total`, that you can alert on. It also removes the empty scratch directories that scripts leave behind.

The sweep does not look at the owner or the name of a file. Do not keep JSON files on `/dev/shm` that you want to keep longer than the maximum age.

The second part is a shell include for scripts that work with a keypair, `templates/includes/key-scratch.sh.j2`. A script that includes it gets a scratch directory on `/dev/shm`, a trap that wipes the directory on exit and on signals, and a cleanup of directories that an earlier killed run left behind. The roles of this collection that handle keys use it, and the sweep is the backstop for the case that a script fails anyway.

## Requirements

Runs on Ubuntu 24.04 and 26.04 and on Debian 13. Needs `shred` from coreutils and a tmpfs at `/dev/shm`.

## Variables

Nothing has to be set.

- `ops_key_scratch_sweep_textfile_dir`: the directory of a Prometheus textfile collector, if you want the metrics. The directory has to exist.
- `ops_key_scratch_sweep_dir_prefixes`: add the scratch prefix of your own scripts that use the include.
- `ops_key_scratch_sweep_max_age_minutes`: the maximum age, 15 minutes by default.

`ansible-doc -t role mindrunner.solana.ops_key_scratch_sweep` lists the variables.

## Example

```yaml
- name: Sweep leaked key files
  hosts: all
  become: true
  roles:
    - role: mindrunner.solana.ops_key_scratch_sweep
      vars:
        ops_key_scratch_sweep_textfile_dir: /var/lib/alloy/textcollector
```

To use the include in a script template of your own role, link it into the role and include it after you define `log()`:

```sh
ln -s ../../../ops_key_scratch_sweep/templates/includes/key-scratch.sh.j2 \
  roles/my_role/templates/includes/key-scratch.sh.j2
```

```jinja
{% include 'includes/key-scratch.sh.j2' %}
key_scratch_init "my-script"
```

A script that gets its key from a key service calls `key_scratch_fetch` next:

```jinja
KEY_FETCH_COMMAND={{ my_role_key_fetch_command | quote }}
key_scratch_fetch staked-identity
solana balance "$tmpdir/staked-identity.json"
```

The fetch command is yours. It runs in the scratch directory with `KEY_NAME` and `KEY_FILE` in its environment and has to write the keypair to `KEY_FILE`. If the command fails or leaves no file, the script exits with an error. For a key service that answers over HTTPS, a script this short is enough:

```sh
#!/bin/sh
exec curl --fail --silent --max-time 5 --output "$KEY_FILE" "https://keys.example.com/keys/$KEY_NAME"
```
