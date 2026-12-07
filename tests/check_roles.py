#!/usr/bin/env python3
"""Check every role against the parts of docs/role-standard.md a script can test."""

import pathlib
import re
import sys

import yaml

ROLES = pathlib.Path(__file__).resolve().parent.parent / "roles"
FILES = ("README.md", "meta/main.yaml", "meta/argument_specs.yaml", "tasks/main.yaml")
HEADINGS = ("## Requirements", "## Variables", "## Example")
PREFIXES = ("sys_", "ops_", "app_")
UNPREFIXED = ("solana_common", "solana_client", "build_sol", "agave_dist", "firedancer_dist")
UNIT_MODULES = ("ansible.builtin.systemd_service", "ansible.builtin.systemd", "ansible.builtin.service")


def load(path):
    if not path.is_file():
        return {}
    return yaml.safe_load(path.read_text()) or {}


def tasks_in(items, inherited=""):
    """Every task of a task list with the conditions of the blocks around it."""
    for task in items or []:
        if not isinstance(task, dict):
            continue
        when = f"{inherited} {task.get('when', '')}"
        for key in ("block", "rescue", "always"):
            yield from tasks_in(task.get(key), when)
        yield task, when


def unguarded_units(role):
    """Tasks that start or enable a unit and would fail in check mode on a new host."""
    errors = []
    for path in sorted(role.glob("tasks/*.yaml")) + sorted(role.glob("handlers/*.yaml")):
        for task, when in tasks_in(yaml.safe_load(path.read_text())):
            args = next((task[module] for module in UNIT_MODULES if isinstance(task.get(module), dict)), None)
            if args is None or "delegate_to" in task:
                continue
            starts = args.get("state") in ("started", "restarted", "reloaded") or args.get("enabled") is True
            if starts and "ansible_check_mode" not in when:
                errors.append(f"{path.relative_to(role)}: '{task.get('name')}' has no check mode condition")
    return errors


def noisy_changes(role):
    """Tasks that report a change on every run, in check mode too.

    get_url with force sends only a HEAD in check mode and compares the empty
    response with the file on the host. apt with only update_cache reports a
    change whenever the lists are older than cache_valid_time. Handlers are
    left out, because they only run after a real change.
    """
    errors = []
    for path in sorted(role.glob("tasks/*.yaml")):
        for task, _ in tasks_in(yaml.safe_load(path.read_text())):
            download = task.get("ansible.builtin.get_url")
            if isinstance(download, dict) and download.get("force") is True:
                errors.append(f"{path.relative_to(role)}: '{task.get('name')}' uses get_url with force; "
                              "read the file with uri (check_mode: false) and write it with copy")
            apt = task.get("ansible.builtin.apt")
            refresh_only = isinstance(apt, dict) and (apt.get("update_cache") or "cache_valid_time" in apt) \
                and not any(key in apt for key in ("name", "pkg", "package", "upgrade", "deb", "autoremove"))
            if refresh_only and "changed_when" not in task:
                errors.append(f"{path.relative_to(role)}: '{task.get('name')}' refreshes the apt lists without "
                              "changed_when: false")
    return errors


def unresolved_passes(role):
    """Variables passed to an included role that read a public variable of this role.

    Inside the include the passed names stand for the passed values. A setting
    that an inventory builds from a variable of the same name would then read
    itself and loop. So the role resolves its settings into private names first.
    """
    errors = []
    public = re.compile(rf"(?<![A-Za-z0-9_]){role.name}_")
    for path in sorted(role.glob("tasks/*.yaml")):
        for task, _ in tasks_in(yaml.safe_load(path.read_text())):
            if not any(isinstance(task.get(f"ansible.builtin.{kind}_role"), dict) for kind in ("include", "import")):
                continue
            for name, value in (task.get("vars") or {}).items():
                if public.search(str(value)):
                    errors.append(f"{path.relative_to(role)}: '{task.get('name')}' passes {name} from a public variable; "
                                  "resolve it with set_fact into a private name first")
    return errors


def check(role):
    errors = []
    if not role.name.startswith(PREFIXES) and role.name not in UNPREFIXED:
        errors.append(f"role name does not start with one of {', '.join(PREFIXES)}")

    for name in FILES:
        if not (role / name).is_file():
            errors.append(f"{name} is missing")

    readme = role / "README.md"
    lines = readme.read_text().splitlines() if readme.is_file() else []
    for heading in HEADINGS:
        if heading not in lines:
            errors.append(f"README.md has no '{heading}' section")

    defaults = load(role / "defaults/main.yaml")
    entry_points = load(role / "meta/argument_specs.yaml").get("argument_specs", {})
    options = {}
    for entry_point in entry_points.values():
        options.update(entry_point.get("options", {}))

    for name in sorted(defaults.keys() | options.keys()):
        if not name.startswith(f"{role.name}_"):
            errors.append(f"{name} does not start with {role.name}_")
    for name in sorted(defaults.keys() - options.keys()):
        errors.append(f"{name} is in defaults/main.yaml but not in argument_specs")

    for name, option in sorted(options.items()):
        for key in ("type", "description"):
            if key not in option:
                errors.append(f"{name} has no {key} in argument_specs")
        if name not in defaults:
            if not option.get("required"):
                errors.append(f"{name} has no default and is not required")
        elif option.get("required"):
            errors.append(f"{name} is required but has a default")
        elif option.get("default") != defaults[name]:
            errors.append(f"{name} has different defaults in argument_specs and defaults/main.yaml")
    errors.extend(unguarded_units(role))
    errors.extend(unresolved_passes(role))
    errors.extend(noisy_changes(role))
    return errors


def main():
    failed = False
    for role in sorted(path for path in ROLES.glob("*") if path.is_dir()):
        for error in check(role):
            print(f"{role.name}: {error}")
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
