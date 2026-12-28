# Role standard

These rules apply to every role in the `mindrunner.solana` collection. We merge a role when it meets all of them, and the checklist at the end is there for the reviewer.

## Scope

A role can go into this collection if it works on one host with public sources only: distro packages, vendor package repositories and release downloads. It can't depend on a service that only one operator runs.

Private infrastructure plugs in through variables that are off by default:

- **Keys.** By default a keypair is read from a file on the host. If you run a key service, you set a fetch command instead.
- **Binaries.** To install a binary you give a download URL with a checksum, or a file on the controller.

## Collection layout

```
galaxy.yml
meta/runtime.yml
roles/<role>/
tests/
docs/
CHANGELOG.md
LICENSE
```

The license is Apache-2.0. Everything is written in English. YAML files end in `.yaml` and indent with two spaces; `galaxy.yml` and `meta/runtime.yml` keep the names Ansible looks for.

## Role layout

```
roles/<role>/
  README.md
  defaults/main.yaml
  meta/main.yaml
  meta/argument_specs.yaml
  tasks/main.yaml
  handlers/main.yaml
  templates/
  files/
```

`handlers/`, `templates/` and `files/` exist only when the role uses them. Nothing under `files/` is a compiled binary.

## Names

### Roles

A role name starts with a prefix that says what the role manages.

| Prefix | Manages | Example |
|---|---|---|
| `sys_` | The operating system and the host: kernel settings, disks, network, users, firewall, packages | `sys_shred_fwd` |
| `ops_` | Tooling around a running node: exporters, watchdogs, timers, housekeeping | `ops_sol_balance` |
| `app_` | A service or tool that is installed and configured | `app_validator_ha` |

The roles about the Solana client itself are the exceptions: `solana_common` prepares a host for any client, `solana_client` checks which client a host runs, `build_sol` builds the clients and installs a build, and `agave_dist` and `firedancer_dist` run the two clients.

### Variables

Every variable a role defines starts with the full role name: `ops_sol_balance_accounts`, `ops_abracadabra_version`. That covers `register` and `set_fact` names too. Internal ones take a leading underscore, as in `_ops_sol_balance_unit`. ansible-lint enforces the prefix with `var-naming[no-role-prefix]`.

A switch for one feature is named `<role>_<feature>_enabled`. If a role can also uninstall, it has `<role>_state` with the values `present` and `absent`. There is no variable to switch off an entire role, because the playbook decides which roles run.

### Shared variables

Some values are the same for every role on a host, such as the account the validator runs under or the RPC endpoint used for transactions. These have collection-wide names with the prefix `solana_`. No role defines them. Each role maps them onto its own variable in `defaults/main.yaml`:

```yaml
ops_validator_info_user: "{{ solana_user | default('sol') }}"
ops_validator_info_rpc_url: "{{ solana_rpc_url }}"
```

You set `solana_user` once and can still override it for one role. `docs/shared-variables.md` lists every shared variable, and a value only gets on that list when several roles have to agree on it.

## Defaults and argument specs

`defaults/main.yaml` holds a value for every optional variable. The values are neutral: no hostname, domain, address, account or key of a real deployment. Put a comment next to a value only when the value needs a reason.

`meta/argument_specs.yaml` describes every variable with its type, a description and its choices, and marks the ones without a default as `required: true`. Ansible checks a role's arguments against this file before the first task runs, and `ansible-doc -t role mindrunner.solana.<role>` prints it. It is the variable reference, so the README does not repeat it.

## Tasks

- Modules are called by their full name, for example `ansible.builtin.template`.
- Every task has a name that says what it does and starts with a capital letter.
- In a larger role, `tasks/main.yaml` only includes one file per concern: `install.yaml`, `config.yaml`, `service.yaml`.
- A module is used where one exists. `command` and `shell` need `changed_when`, and `shell` is only for a pipe or a redirect.
- Errors are handled with `failed_when` or `block`/`rescue`. `ignore_errors` is not used.
- Restarts and reloads go through handlers.
- Run the role twice: the second run reports no change.
- A task reports a change only when it changes the host, in check mode too. A signing key or another small text file that is fetched on every run is read with `uri` (`return_content: true`, `check_mode: false`) and written with `copy`, because `get_url` with `force: true` reports a change on every check run. An `apt` task that only refreshes the package lists gets `changed_when: false`. `tests/check_roles.py` checks both.
- Check mode has to work, also on a host where the role has never run. `systemd_service` fails on a unit it cannot find, so a task that starts, restarts or enables a unit gets `when: not ansible_check_mode or <the unit is on the host>`. A `command` that only reads gets `check_mode: false`. Skip in check mode what cannot be simulated on a new host, such as a download into a directory that is made in the same run, or a package from a repository that is added in the same run.
- A role that includes another role first resolves its settings into private names with `set_fact` and passes only those. Inside the include, a passed name such as `tailscale_authkey` stands for the passed value. An inventory that sets `sys_tailscale_authkey: "{{ tailscale_authkey }}"` would otherwise read its own value and loop.
- Roles carry no tags. The playbook tags the role.
- Roles expect the play to run with `become: true`. A task that runs as another user sets `become: true` and `become_user` together.
- There is no commented-out code, and no task that cleans up a state only one fleet ever had. A workaround names the bug it works around.
- Comments say why. A comment that repeats the task name is deleted.

## Templates and files

- A template starts with the comment `Managed by Ansible, do not edit.` where the file format has comments.
- File modes are explicit and quoted (`"0644"`), with owner and group.
- A template that two roles need lives in one of them. The other reaches it through a relative symlink in its `templates/` directory. The symlink survives `ansible-galaxy collection build` and install.

## Secrets

- A task that renders or handles a secret has `no_log: true`.
- A file that holds a secret has mode `0600`, or `0640` with a dedicated group.
- A systemd unit gets its secrets through `EnvironmentFile`, never through `Environment=`.
- A secret never appears on a command line.
- Key material is read inside a tmpfs scratch directory, and a trap deletes the directory on exit. Scripts get both from the shared include of `ops_key_scratch_sweep` and do not write their own.
- A role that needs a keypair reads it from `<role>_keypair_path`, a file on the host. If `<role>_key_fetch_command` is set, the role's script fetches the key into the scratch directory instead, with `key_scratch_fetch` from the same include. The variable defaults to the shared `solana_key_fetch_command`, so you set the command once for all roles.

## External software

- The order of preference is the distro package, then the vendor's package repository, then a release download.
- A download is pinned with `<role>_version`, `<role>_download_url` and `<role>_checksum` (sha256).
- A self-built binary comes from `<role>_binary_src`, a path on the controller.
- Not allowed: `curl | sh`, `cargo install` without a pinned version, a build on every run.

## Platforms

`meta/main.yaml` lists the platforms the role has been run on. A task that only works on one distro family has a `when` on `ansible_facts['os_family']`. If the whole role supports one family only, the README says so.

## README

Each README has four parts. It opens with what the role does in two or three sentences. Then come the sections `## Requirements` (platform, other roles, collections), `## Variables` (the ones you have to set) and `## Example` (a play).

## CI

Every pull request runs `tests/check.sh` on the oldest and the newest supported ansible-core:

- `ansible-lint` with the `production` profile and no skip list,
- `tests/check_roles.py`, which checks each role's files, README sections, variable names and that `defaults/main.yaml` and `meta/argument_specs.yaml` agree,
- `ansible-galaxy collection build` and an install of the built archive,
- `ansible-playbook --syntax-check` on a play that applies every role from that install,
- the unit tests in `tests/unit`, for plugins and for templates that are worth a test, when there are any.

The tool versions are pinned in `tests/requirements.txt`. The collections from `dependencies` in `galaxy.yml` come from GitHub, pinned to commits in `tests/requirements.yaml`. `meta/runtime.yml` names the oldest ansible-core.

## Releases

The collection follows semantic versioning. A tag `vX.Y.Z` matches `version` in `galaxy.yml` and has an entry in `CHANGELOG.md`. Renaming or deleting a variable is a breaking change, and so is a default that behaves differently than before.

To use the collection, pin a tag in your `requirements.yaml` and call roles by their full name, such as `mindrunner.solana.ops_validator_info`:

```yaml
collections:
  - name: git+https://github.com/mindrunner/ansible-solana.git
    type: git
    version: v1.2.0
```

## Checklist for a role

1. The role works on one host with public sources. Anything private is behind a variable that is off by default.
2. No value of a real deployment is left in defaults, tasks, templates or files.
3. Every variable has the role prefix, a neutral default or `required: true`, and an entry in `meta/argument_specs.yaml`.
4. The README has its four parts and the example play runs.
5. ansible-lint passes with the `production` profile, the second run of the role reports no change, and `--check` on a new host runs through.
6. There is no binary in the role, and no secret in a readable file or on a command line.
7. Workarounds, dead code and one-off cleanup tasks are gone, or the pull request says why one stays.
