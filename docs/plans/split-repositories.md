# Plan: give each tool its own repository

**Status:** approved on 2026-12-27

Carries out decision 0007.

Season has since been renamed Scene, in decision 0009. This plan keeps the old name.

## Why

Season gets a repository of its own, with the same checks it has here. Later tools start the same way.

## Done when

1. A fresh clone of `season` passes `just check` without Thara beside it.
2. If a shared file in `season` is edited, missing, left over or loses its executable bit, CI fails and names it.
3. Moving to newer rules is one command and one pull request.
4. Every guard still fires on a planted violation, in Thara and in Season.
5. The hook that protects code on `main` and `color/*` follows the repository the *file* is in, not the one the session started in.
6. Thara contains no tool, and still passes its own checks.

## Decisions

| Choice | Rejected option | Why |
| --- | --- | --- |
| Commit a copy of the shared files, and let git compare them | An installed program that contains them | About 40 lines of shell instead of a new program. Git already compares contents and permissions |
| Copy `xtask` like any other shared file | Publish it | `cargo xtask`, the hooks and CI keep working unchanged |
| Record one Thara commit | Follow the latest | A change here cannot break a tool by surprise |
| Compare in CI and in `just shared-check`, not in `just check` | Compare every time | It needs the network, and `just check` should work offline |
| Season starts with a new history | Carry the old one over | There are 12 lines of placeholder code |

### Needs approval

| Item | Why |
| --- | --- |
| A file `thara.txt` in each repository | Holds the Thara commit, or the word `master` in Thara itself |
| A file `shared-paths.txt` | Lists what is shared, one path on each line |
| A licence for Thara and Season | Tools contain files copied from Thara. MIT would match Rice |
| Removing the `season` crates from Thara | Only after Season passes its checks alone |

## Where things go

| Thara | Each tool |
| --- | --- |
| The master copy of every shared file | An exact copy |
| `docs/shared/architecture.md`: rules for every tool | The same file, as a copy |
| `ARCHITECTURE.md`: what this repository holds | `ARCHITECTURE.md`: this tool's crates and its own rules |
| Decisions that affect every tool | Decisions about this tool |
| Shared crates, later | The tool's own crates |

**Shared:** `xtask/`, `.cargo/`, `.config/`, `.githooks/`, `.github/`, `.claude/` (hooks, skills, agents, rules and settings), `scripts/`, `docs/guidelines/`, `docs/shared/`, the templates, `clippy.toml`, `deny.toml`, `rust-toolchain.toml`, `.editorconfig`, `tools.txt`, `shared-paths.txt`, the `justfile` and `CONTRIBUTING.md`.

**Not shared:** `Cargo.toml`, `README.md`, `CLAUDE.md`, `ARCHITECTURE.md`, `.gitignore`, plans, decisions and coloring books. Recipes for one repository, such as `clone-external`, go in `local.just`, which the shared `justfile` imports if it exists.

### `scripts/shared.sh`

| Command | What it does |
| --- | --- |
| `sync <commit>` | Stops if anything is uncommitted. Fetches that commit, removes the *tracked* files on the old list, copies the files on the new one, refreshes `Cargo.lock` and records the commit. Stops if a copy would replace an ignored file |
| `check` | Fetches the recorded commit, reads the list of paths **from that commit**, and runs `git diff --exit-code` against it. Fails if the list is empty. Also compares the `[workspace.lints]` tables in `Cargo.toml`. In Thara it says "master copy" and passes |

Because `sync` only touches files that are committed, git can always bring back what it replaced. Ignored files inside a shared folder, such as `.claude/settings.local.json`, are never touched.

`xtask/Cargo.toml` stops inheriting from the root `Cargo.toml`, which is not shared. Otherwise a new dependency there would break every tool on its next sync.

## Tasks

| Task | Meets | Checked by |
| --- | --- | --- |
| 1. The edit hook uses the repository of the file being edited | 5 | `test_hooks.py`: a repository inside another and one beside it, each with one on `main` and the other on `dev`. A file outside any repository stays allowed |
| 2. `prove-guards` plants its own `-core` crate in the copy, and adds it to the workspace there. `xtask/Cargo.toml` states its own versions and lints | 4, 6 | All five guards still fire, with and without `crates/season-core`, and with `crates/*` gone from `Cargo.toml` |
| 3. Season's setup task, done here because these files are shared: `pactl` in the guard and the shell hook, and `Unicode-3.0` in `deny.toml` | - | As in Season's plan |
| 4. Move the shared rules to `docs/shared/architecture.md`. Point `CLAUDE.md`, the agents, the skills and the guidelines at them. Accept 0007 and update 0002 and 0004. `.claude/settings.json` asks before edits to `docs/shared/` | 6 | The owner reads it. The reviewer agents find the rules |
| 5. Add `shared.sh`, `shared-paths.txt`, `thara.txt` and the CI step. `.claude/settings.json` asks before edits to the two lists | 2, 3 | New tests with two local repositories: a clean copy passes. An edited, a missing, a leftover and a non-executable file each fail and are named. A changed lint fails. `sync` refuses uncommitted work and leaves it alone. Moving to a commit that drops a file removes it. An ignored file in a shared folder survives. Shortening the tool's own path list does not hide an edit |
| 6. Create `season` on this machine with `sync`, and move its crates and plan there | 1, 4 | `just check` in a fresh clone in another folder |
| 7. The owner creates the GitHub repository and pushes | 1, 2 | A pull request adding a small tested function to `crates/` passes, with `mutants` really changing it. Then two throwaway ones must fail: one deletes that test and must fail on `test-ratchet`, one edits a shared file |
| 8. Remove Season's crates from Thara, and `crates/*` from its workspace | 6 | `just check` here |

Tasks 1 to 5 are pull requests into Thara. Task 8 comes last, so Season always exists in one working place. `crates/*` has to go with it because Cargo stops when that pattern matches nothing.

## What can go wrong

| Failure | What happens | Way back |
| --- | --- | --- |
| `sync` meets uncommitted work | It stops and changes nothing | Commit or stash first |
| `sync` stops halfway | Some shared files are replaced | `git restore` brings them back, because everything was committed |
| New rules break a tool | Its pull request fails | Close it. The tool stays on the old commit |
| Someone edits `ci.yml` or `shared.sh` so that it passes itself, or writes `master` in a tool's `thara.txt` | The comparison no longer runs | Only review catches this. All of them show in the diff |
| GitHub is unavailable, or Thara becomes private | `shared-check` and `sync` cannot run | `just check` still works. Thara has to stay public for a tool's CI to read it |
| Season does not pass alone | Task 8 does not start | Season stays here |

## Out of scope

- Moving Rice, Rosily or Cairn onto the shared files. Each can choose to later.
- Shared crates. Season is their only user so far, so the code starts there.
- Publishing. The name `season` is taken on crates.io, so a release there needs another package name. The command can still be called `season`.
