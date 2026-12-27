#!/usr/bin/env bash
# Runs the checks CI runs. Needs ansible-core and tests/requirements.txt.
set -euo pipefail
cd "$(dirname "$0")/.."

build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT

# Ansible sees only the dependencies and, further down, the built archive.
export ANSIBLE_COLLECTIONS_PATH="$build/collections"
ansible-galaxy collection install --no-deps -r tests/requirements.yaml -p "$build/collections"

ansible-lint --offline
python3 tests/check_roles.py
if compgen -G "tests/unit/test_*.py" > /dev/null; then
  python3 -m pytest -q tests/unit
fi

ansible-galaxy collection build --output-path "$build"
# Fails when tests/requirements.yaml does not satisfy the dependencies in galaxy.yml.
ansible-galaxy collection install --offline "$build"/*.tar.gz

python3 tests/all_roles_play.py > "$build/all-roles.yaml"
ansible-playbook --syntax-check --inventory localhost, "$build/all-roles.yaml"
