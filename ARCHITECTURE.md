# Architecture

This document is binding. Changing it needs the owner's approval and a decision record.

## Shape

| Crate | Job | May depend on |
| --- | --- | --- |
| `season-core` | Decides what a mode switch does: profiles, apply, verify, roll back | Other `-core` crates and pure libraries |
| `season` | Command line. Connects `season-core` to the desktop through adapters | Anything |
| `xtask` | Guards for this repository. Never shipped | Anything |

A crate ending in `-core` holds rules and no input or output to the desktop. Code that talks to systemd, audio, power or GNOME lives in a module named `adapters`, behind a trait that the core crate defines.

## Rules that always hold

1. **A failed switch rolls back.** The desktop is never left between two modes.
2. **A user's file can always be recovered.** Every move, rename or delete goes through the undo journal.
3. **Tests never touch the live desktop.** They use fakes.
4. **Headless training always has a way back** to the desktop, without the user typing anything.

## Not here yet

Cellar, Rosily, Kiln and Crumb join this repository when their first slice is planned. Empty crates are not added in advance.
