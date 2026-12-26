# 0005: Every change is recorded before it happens

**Status:** accepted

## Problem

A tool can fail, be killed or lose power halfway through a change. `ARCHITECTURE.md` promised that the desktop is never left between two modes, which no program can guarantee against `kill -9`.

## Options

| Option | For | Against |
| --- | --- | --- |
| Undo on failure, from memory | Simple | Being killed loses the old values |
| A background service that watches each change | Can recover at once | Always running, and it can be killed too |
| Save the old and new values first, and recover on the next run | Survives being killed at any point | The desktop can stay half changed until the next run |

## Decision

Save the intent first. The steps, the rules for saved files and the exit codes are in `docs/shared/architecture.md`, and every tool that changes something follows them. Rule 1 now promises what can be kept: a failure is undone at once, and an interruption is undone by the next command that changes something.

## Cost

Every change needs two saves and a read back. Headless training cannot wait for someone to type a command, so it needs its own automatic recovery.
