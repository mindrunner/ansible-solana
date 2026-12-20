"""Copy just the requested regular executable out of a Firedancer release."""

from pathlib import Path
import shutil
import sys
import tarfile


def extract(archive, binary, target):
    if binary not in ("firedancer", "firedancer-dev"):
        raise ValueError("unexpected Firedancer binary name")
    expected = Path("solana-release/bin") / binary
    with tarfile.open(archive, "r:gz") as bundle:
        matches = [m for m in bundle if Path(m.name) == expected]
        if len(matches) != 1 or not matches[0].isfile() or not matches[0].mode & 0o111:
            raise ValueError("expected one regular Firedancer executable")
        with bundle.extractfile(matches[0]) as source, open(target, "xb") as dest:
            shutil.copyfileobj(source, dest)
        Path(target).chmod(0o755)


if __name__ == "__main__":
    extract(*sys.argv[1:])
