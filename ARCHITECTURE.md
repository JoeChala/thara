# Architecture

This document is binding, together with [the rules for every tool](docs/shared/architecture.md). Changing either needs the owner's approval and a decision record.

## What this repository holds

1. **The shared rules,** in `docs/shared/` and `docs/guidelines/`.
2. **The master copy of the shared files,** including the guards. Each tool commits an exact copy. See [decision 0007](docs/decisions/0007-each-tool-has-its-own-repository.md).
3. **Shared crates,** once a second tool needs the code. There are none yet.

Each tool lives in its own repository. Empty crates are not added in advance.

## Crates

| Crate | Job | May depend on |
| --- | --- | --- |
| `xtask` | The guards, and the proof that each one fires. Copied into every tool, never shipped | Anything |
| `season-core` | Decides what a mode switch does: profiles, apply, verify, roll back | Other `-core` crates and pure libraries |
| `season` | Command line. Connects `season-core` to the desktop through adapters | Anything |

The two `season` crates are here only until [they move to their own repository](docs/plans/split-repositories.md).
