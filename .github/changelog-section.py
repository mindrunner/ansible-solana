#!/usr/bin/env python3
"""Print the CHANGELOG.md section of one version, without its heading.

Fails if CHANGELOG.md has no section for the version or the section is empty.
"""

import pathlib
import re
import sys

version = sys.argv[1]
text = pathlib.Path(__file__).resolve().parent.parent.joinpath("CHANGELOG.md").read_text()
heading = re.compile(rf"^## {re.escape(version)}(?: |$)")

lines = None
for line in text.splitlines():
    if lines is None:
        if heading.match(line):
            lines = []
    elif line.startswith("## "):
        break
    else:
        lines.append(line)

body = "\n".join(lines or []).strip()
if not body:
    sys.exit(f"CHANGELOG.md has no section for {version}")
print(body)
