#!/usr/bin/env bash
# Runs the checks CI runs. Needs ansible-core and tests/requirements.txt.
set -euo pipefail
cd "$(dirname "$0")/.."

build=$(mktemp -d)
trap 'rm -rf "$build"' EXIT

ansible-lint
python3 tests/check_roles.py
if compgen -G "tests/unit/test_*.py" > /dev/null; then
  python3 -m pytest -q tests/unit
fi

# From here on Ansible sees only what the built archive installs.
export ANSIBLE_COLLECTIONS_PATH="$build/collections"
ansible-galaxy collection build --output-path "$build"
ansible-galaxy collection install "$build"/*.tar.gz

python3 tests/all_roles_play.py > "$build/all-roles.yaml"
ansible-playbook --syntax-check --inventory localhost, "$build/all-roles.yaml"
