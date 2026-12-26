# How work happens here

The same gates apply to people and to AI. Whoever wrote a change, the owner answers for it.

## Branches

| Branch | What it is |
| --- | --- |
| `main` | The project people see |
| `dev` | Where features are built and tested first |
| `feat/<feature>` | One feature, from `dev` |
| `setup/<change>` | Tooling, CI and docs, from `main` |

## One feature, start to finish

Work on one feature at a time.

1. **Plan.** Copy `docs/plans/TEMPLATE.md` to `docs/plans/<feature>.md`. The owner approves it before any code.
2. **Build.** Work test first on `feat/<feature>`. Acceptance tests go in `crates/<crate>/tests/` and use only the public interface.
3. **Review.** Run `just check` and `just mutants`, then open a pull request into `dev`.
4. **Land.** The owner brings the feature to `main` through a pull request.

## Setup changes

Make tooling changes on a `setup/` branch from `main`, then merge `main` into `dev`.

## Shared files

The files listed in `shared-paths.txt` are the same in every tool. Change them only in [Thara](https://github.com/JoeChala/thara). In a tool, run `just shared-sync` on a `setup/` branch to get the latest ones. `thara.txt` records which Thara commit they came from, and CI fails if a copy differs.

## When a mistake gets through

Ask whether a machine could have caught it. If so, add a guard in `xtask` and a planted violation in `xtask/src/prove.rs`. If not, add one line to the reviewer that should have seen it.
