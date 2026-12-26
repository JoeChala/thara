# Rules for every tool

These rules are binding for Thara and for each tool that carries a copy. Change them only in [Thara](https://github.com/JoeChala/thara), with the owner's approval and a decision record. The reasons and the low-level detail are in [the architecture plan](https://github.com/JoeChala/thara/blob/main/docs/plans/architecture.md).

A tool's own `ARCHITECTURE.md` lists its crates and may add rules. It may not weaken these. How to write the code is in the guidelines for [Rust](../guidelines/rust.md), [public APIs](../guidelines/public-api.md) and [testing](../guidelines/testing.md).

## Shape

A crate ending in `-core` holds rules and no input or output to the desktop. It may depend on other `-core` crates and pure libraries. Code that talks to systemd, audio, power or GNOME lives in a module named `adapters`, behind a trait that the core crate defines.

## The system

- There is no central service. A tool stays running only if its job outlives the command.
- Each saved file has one owner. Tools share code through crates and call each other through the command line.
- Nothing runs as root.
- Dependencies point one way. A tool may use Thara's crates and Rice's library. Thara never uses a tool, and Rice uses neither. Nothing uses Rosily, Cairn or Burrow.

## Rules that always hold

1. **A failed change is undone.** An interrupted one is recorded, and the next command that changes something undoes it before doing anything else.
2. **A user's file can always be recovered.** Every move, rename or delete goes through the undo journal.
3. **Tests never touch the live desktop.** They use fakes.
4. **Headless training always has a way back** to the desktop, without the user typing anything. This includes an interrupted switch.
5. **Nothing is overwritten** unless the user asked for it.
6. **No tool resizes, formats or creates partitions.** That code must not exist.
7. **Finding a drive is not permission to use it.**
8. **Everything works offline and stays on the machine.** No page text or clipboard contents are recorded.
9. **Every suggestion says why it was made.**
10. **No core feature needs an LLM.**
11. **No tool reads, records or logs anything from Burrow.**

## How a change happens

Lock, recover, read, plan, record intent, apply, verify, commit.

- Old and new values are saved before anything is touched.
- Success is confirmed by reading the value back, not by an exit code.
- Undo carries on past a failure, and the record is cleared only when everything is back.
- If recovery fails, stop. Never overwrite the record.
- A dry run changes nothing and does not recover.

## Saved files

- Save to a temporary file in the same folder, sync it, rename it into place, then sync the folder.
- Lock a separate file with `File::try_lock`, never the file being replaced. Do not wait for it.
- Every saved file has a `version`. An unknown version is refused and left alone.
- User-written files go in `$XDG_CONFIG_HOME/thara/<tool>`, remembered state in `$XDG_STATE_HOME/thara/<tool>` and rebuildable files in `$XDG_CACHE_HOME/thara/<tool>`.

## Other programs

Pass arguments as a list, set `LC_ALL=C` and a time limit, and read output while waiting.

## Errors

- Each library crate has its own error enum and keeps the original cause. There is no shared error crate.
- An error says what failed, what state things are in now and what to do next.
- "Failed and undone" and "failed and stuck" are different variants.
- Only the binary prints and chooses the exit code.

| Exit code | Meaning |
| --- | --- |
| 0 | Done |
| 1 | Failed. Nothing changed, or it was all put back |
| 2 | Wrong usage. Nothing was attempted |
| 3 | Something could not be put back, or the undo could not be recorded |
