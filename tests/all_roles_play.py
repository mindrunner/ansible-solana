#!/usr/bin/env python3
"""Print a play that applies every role of the collection."""

import json
import pathlib
import sys

roles_dir = pathlib.Path(__file__).resolve().parent.parent / "roles"
roles = sorted(path.name for path in roles_dir.glob("*/"))
play = {
    "name": "Apply every role",
    "hosts": "localhost",
    "gather_facts": False,
    "roles": [f"mindrunner.solana.{role}" for role in roles],
}
json.dump([play], sys.stdout, indent=2)
