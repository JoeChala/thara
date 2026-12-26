#!/usr/bin/env python3
"""Refuses edits to lockfiles, and to code on branches the owner writes by hand."""

import json
import subprocess
import sys
from pathlib import Path


def repository_of(path: Path) -> Path | None:
    return next((folder for folder in path.parents if (folder / ".git").exists()), None)


def branch_of(root: Path) -> str:
    # Naming the git folder stops git from falling back to a repository further up.
    result = subprocess.run(
        ["git", f"--git-dir={root / '.git'}", "symbolic-ref", "--quiet", "--short", "HEAD"],
        capture_output=True, text=True, check=False,
    )
    # 1 means no branch is checked out. Anything higher means git could not tell.
    if result.returncode > 1:
        raise RuntimeError(result.stderr.strip())
    return result.stdout.strip()


def is_handwritten(branch: str) -> bool:
    return branch == "main" or branch.startswith("color/")


def problem(path: Path, root: Path, branch: str) -> str | None:
    relative = path.relative_to(root)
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
    named = event["tool_input"].get("file_path") or event["tool_input"]["notebook_path"]
    path = (Path(event["cwd"]) / named).resolve()
    # The repository that holds the file decides, wherever the session started.
    root = repository_of(path)
    message = problem(path, root, branch_of(root)) if root else None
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
