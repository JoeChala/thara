#!/usr/bin/env python3
"""Refuses edits to lockfiles, and to code on branches the owner writes by hand."""

import json
import subprocess
import sys
from pathlib import Path


def branch_of(directory: Path) -> str:
    while not directory.exists():
        directory = directory.parent
    result = subprocess.run(
        ["git", "-C", str(directory), "symbolic-ref", "--quiet", "--short", "HEAD"],
        capture_output=True, text=True, check=False,
    )
    return result.stdout.strip()


def is_handwritten(branch: str) -> bool:
    return branch == "main" or branch.startswith("color/")


def problem(path: Path, root: Path, branch: str) -> str | None:
    try:
        relative = path.resolve().relative_to(root.resolve())
    except ValueError:
        return None
    if relative.name == "Cargo.lock":
        return "Cargo.lock is generated. Run cargo instead of editing it."
    if relative.parts[:1] == ("crates",) and is_handwritten(branch):
        return (
            f"{branch} holds the owner's handwritten code. Do not edit crates/ here. "
            "Explain, give a hint or review instead; write code on a feat/ branch from dev."
        )
    return None


def main() -> int:
    event = json.load(sys.stdin)
    path = Path(event["tool_input"].get("file_path") or event["tool_input"]["notebook_path"])
    top = subprocess.run(
        ["git", "-C", event["cwd"], "rev-parse", "--show-toplevel"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    message = problem(path, Path(top), branch_of(path.parent))
    if message:
        print(message, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    # Exit code 1 would let the edit through, so a broken hook must block.
    try:
        sys.exit(main())
    except Exception as error:
        print(f"pre_edit hook failed: {error!r}", file=sys.stderr)
        sys.exit(2)
