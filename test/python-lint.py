#!/usr/bin/env python3
"""Formats every tracked Python file with black. With CI_CHECK set, it only checks."""

import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def is_python(path: Path) -> bool:
    if path.suffix == ".py":
        return True
    if path.suffix or not path.is_file():
        return False
    with path.open("rb") as file:
        return file.readline().strip() == b"#!/usr/bin/env python3"


def main() -> int:
    tracked = subprocess.run(
        ["git", "ls-files", "-z"], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.split("\0")
    files = [name for name in tracked if name and is_python(REPO / name)]
    if not files:
        print("No Python files found.", file=sys.stderr)
        return 1
    options = ["--check", "--diff"] if os.environ.get("CI_CHECK") else []
    return subprocess.run(["black", *options, *files], cwd=REPO).returncode


if __name__ == "__main__":
    sys.exit(main())
