# 0002: One repository, with rules kept apart from the desktop

**Status:** accepted. The single workspace is replaced by 0007. The split into `-core` crates and `adapters` still holds

## Problem

Switching modes changes audio, power and running programs. Tests that did this for real would disturb the machine they run on and could not run in CI.

## Options

| Option | For | Against |
| --- | --- | --- |
| One crate | Simple | Rules and desktop calls mix, so little can be tested |
| A repository per tool | Independent releases | One change needs several pull requests |
| One workspace with `-core` crates | Rules run in plain tests, and one change can cross crates | Traits and adapters to maintain |

## Decision

One workspace. `-core` crates hold the rules, and `adapters` modules hold the desktop calls. The `layers` and `live-desktop` guards enforce it.

## Cost

Small features need a trait and a fake. Split the repository only if a tool gains its own maintainers.
