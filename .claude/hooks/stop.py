#!/usr/bin/env python3
"""Sends the agent back once if `just check-fast` fails. CI has the final say."""

import json
import subprocess
import sys


def git(cwd: str, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", cwd, *args], capture_output=True, text=True, check=False
    ).stdout.strip()


def main() -> int:
    event = json.load(sys.stdin)
    cwd = event["cwd"]
    branch = git(cwd, "symbolic-ref", "--quiet", "--short", "HEAD")
    # On a color/ branch, failing tests are the owner's work in progress.
    if event.get("stop_hook_active") or branch.startswith("color/"):
        return 0
    if not git(cwd, "status", "--porcelain"):
        return 0
    result = subprocess.run(
        ["just", "check-fast"], cwd=cwd, capture_output=True, text=True, check=False
    )
    if result.returncode == 0:
        return 0
    tail = "\n".join((result.stdout + result.stderr).splitlines()[-40:])
    print(f"`just check-fast` fails. Fix it, or say plainly why you cannot:\n{tail}", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
