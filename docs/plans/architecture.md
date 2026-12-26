# Plan: how Thara works, from the system down

**Status:** approved on 2026-12-27

The binding rules are in `docs/shared/architecture.md`, which wins if the two disagree. This explains them. The decisions are 0005 and 0006. Decision 0007 came later: each tool now has its own repository, which changes the table in section 1.

## 1. The system

Thara is not one program. It is several small programs that follow the same rules.

```text
 you ──> season ──┐
 you ──> cellar ──┼──> library crates (-core) ──> traits ──> adapters ──> the machine
 you ──> kiln ────┘                                              systemd, GNOME, PipeWire, files, GPU
             │
             └──> each tool owns its own folder in ~/.local/state
```

| Rule | Why |
| --- | --- |
| No central Thara service | Nothing to crash, update or keep in memory. A tool starts, does one job and exits |
| A tool stays running only if its job outlives the command | Watching a training run needs it. Changing a setting does not |
| Each file has exactly one owner | Two programs writing one file need a protocol. One writer needs only a lock |
| Tools share code through crates, and call each other through the command line | A command is a boundary that can be tested and versioned. Reading another tool's files is neither |
| Nothing runs as root | A bug can then damage one account, not the machine |

### What lives where

| Piece | Repository | May be used by this one |
| --- | --- | --- |
| Season, Cellar, Kiln, Crumb | This one | - |
| Rice | Its own | Yes, as a library pinned to a commit |
| Rosily | Its own | No. It may use crates from here |
| Cairn | Its own | No |
| Burrow | Its own | No. Season may one day run its lock command, and nothing else |

Dependencies point one way, so this repository always builds from a public clone.

This changes the earlier idea of building Rosily here. If Crumb needs the naming-pattern or index code, that code must live in this repository and Rosily must depend on it.

## 2. Inside one tool

```text
 season (binary)                           season-core (library)
 ┌───────────────────────────────┐         ┌──────────────────────────────┐
 │ main.rs    arguments, output, │  calls  │ plan      what would change  │
 │            exit code          │ ──────> │ switch    apply, verify,     │
 │ adapters/  gsettings, pactl   │         │           roll back          │
 │ state_file lock, atomic write │ <────── │ traits    Desktop, StateStore│
 └───────────────────────────────┘ through └──────────────────────────────┘
                                   traits
```

The core decides and the binary acts. The core never starts a process, opens a file or reads a clock. Its tests can therefore fail any operation, at any point, without a desktop.

A trait is defined by the crate that **needs** it, not the one that implements it. That is what turns the dependency around: the binary knows the core, and the core does not know the binary.

## 3. How a change happens

Every tool that changes something uses these steps:

```text
 lock ─> recover ─> read ─> plan ─> record intent ─> apply ─> verify ─> commit
                                                       │         │
                                                       └─ fail ──┴─> undo in reverse
 --dry-run:  read ─> plan ─> print
```

1. **Lock.** One writer at a time.
2. **Recover.** If the last run died partway, finish its undo first. If that fails, stop: going on would overwrite the only record of the old values.
3. **Read** the real current values.
4. **Plan.** A pure function: current values and the goal go in, a list of changes comes out.
5. **Record intent.** Save the full list, with old and new values, *before* touching anything. This is write-ahead logging, the same idea databases use.
6. **Apply** in order.
7. **Verify** by reading back. A command that exits with 0 has not proved anything.
8. **Commit** by saving the new state and clearing the intent, in one write.

**Undo** follows the same care. It carries on past a step that fails, so one broken part does not trap the others. It reads each value back. It clears the intent only when everything is back.

**A dry run** takes no lock and never recovers. If it finds an unfinished change, it says so.

### What happens if it dies

| Killed during | Found next time | Result |
| --- | --- | --- |
| Lock, read or plan | No intent | Nothing had changed |
| Record intent | The old state file, or the new one with the intent | Nothing had changed; undo has nothing to do |
| Apply or verify | Intent | Undo |
| Commit | The intent, or the finished state | Undo, or done |

At every point, the tool can tell what to do next. That is the property to test.

## 4. The low-level parts

### Saving a file so that a crash cannot tear it

`fs::write` empties the file and then fills it. A crash in between leaves it empty. Instead:

1. Write a temporary file **in the same folder**. A rename is only atomic within one filesystem.
2. `sync_all` on that file. Otherwise the new name can reach the disk before the contents.
3. Rename it over the old file. Readers see the old file or the new one, never a mixture.
4. `sync_all` on the **folder**. The name is stored in the folder, not in the file.

### Locking

Use `File::try_lock`, which is `flock` on Linux.

- The kernel releases it when the process dies, even from `kill -9`. A "lock file exists" check would stay stuck.
- Lock a separate `lock` file, never the state file. A lock belongs to the file's inode, and step 3 above replaces the inode, so two programs could each hold a lock on a different "state file".
- Do not wait. If it is taken, say so and exit.

### Running other programs

- **Name the program and pass arguments as a list.** Never build a shell string.
- **Set `LC_ALL=C`,** so that output is not translated.
- **Set a time limit.** The standard library has none, so poll `try_wait` and kill at the deadline.
- **Read output while waiting.** A pipe holds about 64 KiB. If the child fills it and nobody reads, the child waits for us while we wait for the child.
- **Collect the child** with `wait` after a kill, or it stays as a zombie.

### How long a change lasts

A mode must know this, because it decides what is left after a restart.

| Kind | Example | Ends when |
| --- | --- | --- |
| Saved | A GNOME setting | Something changes it back |
| Device | A Bluetooth profile | The device goes, or the audio service picks another |
| Unit | CPU share set with `--runtime` | Restart |
| Held | Preventing sleep | The process holding it exits |

"Held" is the awkward one. `season` exits at once, so it cannot hold anything itself. A later slice hands that to a small systemd user unit.

### Where files go

| Folder | Holds | Example |
| --- | --- | --- |
| `$XDG_CONFIG_HOME/thara/<tool>` | What the user writes. A tool never edits it | Mode files |
| `$XDG_STATE_HOME/thara/<tool>` | What the tool remembers. Mode 0700 | State, journal, lock |
| `$XDG_CACHE_HOME/thara/<tool>` | What can be rebuilt | Indexes |

Every saved file starts with a `version` number. A tool refuses a version it does not know and leaves the file alone.

## 5. Errors

An error answers three questions, in this order: **what failed, what state things are in now, and what to do next.**

```text
season: could not switch to theater
  Bluetooth profile did not change within 2 seconds
  Everything was put back. You are still in casual.
```

### Rules

1. **Each library crate has its own error enum.** A variant exists when a caller would act differently on it.
2. **Keep the cause.** Wrap the original error and return it from `source()`. Do not turn it into a `String`, because then nobody can match on it.
3. **The result of a change says what state it left.** "Failed and undone" and "failed and stuck" are different variants, not different messages.
4. **Only the binary prints and chooses exit codes.**
5. **"Not there" is not an error.** No earphones connected means that part is skipped, and says so.
6. **A panic is a bug,** never a way to report a problem.

There is no shared error crate. A single enum for every tool would force each one to handle failures it cannot have. What the tools share is the behaviour below.

### Exit codes, the same for every tool

| Code | Meaning | What a script can assume |
| --- | --- | --- |
| 0 | Done | The change is in place |
| 1 | Failed | Nothing changed, or it was all put back |
| 2 | Wrong usage | Nothing was attempted |
| 3 | Needs attention | Something could not be put back, or the undo could not be recorded. The message lists it |

Results go to standard output. Everything else goes to standard error.

## 6. Shared crates

Share code when a second tool needs it, and name the crate after its job.

| Candidate | First user | Move it out when |
| --- | --- | --- |
| Atomic save and lock | Season | Cellar needs it |
| Running programs with a time limit | Season | Kiln needs it |
| `safe-change`, for moving and deleting files | Cellar | It starts as its own crate |

Season's undo and `safe-change` look alike but stay separate. Setting a value twice is harmless, so Season can simply repeat an undo. Moving a file twice is not, so `safe-change` needs a record of each step.

**Cairn** can use these crates later if they are published. Two things to settle first: this repository needs a licence, and Cairn's error types, such as `StoreError(String)`, should become enums inside Cairn. That second change needs nothing from here.

## 7. How each tool uses this

| Tool | Stays running | Hardest part |
| --- | --- | --- |
| Season | No | Settings that other programs also change |
| Cellar | No, a timer starts it | Moving files between two disks, where rename is not possible |
| Kiln | Yes, a systemd user service owns the job | A job must survive the dashboard closing |
| Crumb | Only while the browser has it open | Speaking the browser's message format over standard input and output |

## 8. Changes made to `ARCHITECTURE.md`

1. **Rule 1** says the desktop is never left between two modes. No program can promise that against `kill -9` or a power cut. Now: *"A failed switch rolls back. An interrupted one is recorded, and the next `season switch` undoes it before doing anything else. Headless training also recovers without a command."* The last sentence keeps this in line with rule 4.
2. Sections 1, 3, 4 and 5 were added as rules.
3. Rosily left "Not here yet". Decision 0006 replaces that part of 0004.
