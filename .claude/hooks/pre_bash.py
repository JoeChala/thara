#!/usr/bin/env python3
"""Refuses shell commands that lose work, skip checks or change the live desktop.

This catches habits, not attacks: a script can still do anything the user can.
"""

import json
import re
import shlex
import sys

READ_ONLY = {
    "gsettings": {"get", "list-keys", "list-recursively", "list-schemas", "range"},
    "loginctl": {"list-sessions", "session-status", "show-session", "show-user"},
    "pactl": {
        "get-default-sink", "get-default-source", "get-sink-mute", "get-sink-volume",
        "get-source-mute", "get-source-volume", "info", "list", "stat", "subscribe",
    },
    "powerprofilesctl": {"get", "list"},
    "systemctl": {"cat", "is-active", "is-enabled", "list-timers", "list-units", "show", "status"},
    "wpctl": {"get-volume", "inspect", "status"},
}
WRAPPERS = {"command", "env", "exec", "nice", "nohup", "time"}
GIT_OPTIONS_WITH_VALUE = {"-C", "-c", "--git-dir", "--work-tree"}


def segments(command: str) -> list[list[str]]:
    found = []
    for part in re.split(r"&&|\|\||[;|&\n()]", command):
        try:
            words = shlex.split(part)
        except ValueError:
            words = part.split()
        while words and (words[0] in WRAPPERS or re.match(r"^\w+=", words[0])):
            words = words[1:]
        if words:
            found.append([words[0].rsplit("/", 1)[-1], *words[1:]])
    return found


def short_flags(words: list[str]) -> set[str]:
    return {letter for word in words if re.match(r"^-[A-Za-z]+$", word) for letter in word[1:]}


def git_problem(words: list[str]) -> str | None:
    if any("core.hookspath" in word.lower() for word in words):
        return "Git hooks stay on. Fix what they report."
    while words and words[0].startswith("-"):
        words = words[2:] if words[0] in GIT_OPTIONS_WITH_VALUE else words[1:]
    if not words:
        return None
    action, rest = words[0], words[1:]
    flags = short_flags(rest)
    if "--no-verify" in rest or (action == "commit" and "n" in flags):
        return "Git hooks stay on. Fix what they report."
    if action == "push" and (
        "f" in flags or any(word.startswith(("--force", "--mirror", "+")) for word in rest)
    ):
        return "Force pushing can erase commits. Ask the owner to do it."
    if action == "reset" and "--hard" in rest:
        return "A hard reset discards work. Use git stash or git restore on named files."
    if action == "clean" and ("f" in flags or "--force" in rest):
        return "git clean deletes files for good. Ask the owner to do it."
    return None


def problem(command: str) -> str | None:
    for program, *rest in segments(command):
        if program == "git" and (message := git_problem(rest)):
            return message
        if program == "rm" and ({"r", "R"} & short_flags(rest) or "--recursive" in rest):
            return "Recursive deletes are refused. Name the files, or ask the owner."
        if program in {"sudo", "pkexec", "su"}:
            return "Commands do not run as root here. Tell the owner what is needed and why."
        if program == "cargo" and "publish" in rest:
            return "Publishing is the owner's decision."
        if program == "systemd-run":
            return "This changes the live desktop. Give the owner the command to run."
        if program in READ_ONLY:
            action = next((word for word in rest if not word.startswith("-")), None)
            if action is not None and action not in READ_ONLY[program]:
                return f"`{program} {action}` changes the live desktop. Give the owner the command to run."
    return None


def main() -> int:
    message = problem(json.load(sys.stdin)["tool_input"]["command"])
    if message:
        print(message, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    # Exit code 1 would let the command through, so a broken hook must block.
    try:
        sys.exit(main())
    except Exception as error:
        print(f"pre_bash hook failed: {error!r}", file=sys.stderr)
        sys.exit(2)
