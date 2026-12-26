# Plan: switch between casual and theater

**Status:** approved on 2026-12-27

Follows `docs/shared/architecture.md`. The reasons are in `docs/plans/architecture.md`.

## Why

Someone about to watch a film runs one command. Notifications stop and Bluetooth earphones use their high-quality stereo profile. A second command puts everything back as it was.

```text
$ season switch theater --dry-run
Would switch from casual to theater:
  notifications       on -> off
  Bluetooth profile   headset-head-unit -> a2dp-sink

$ season switch theater
Switched to theater.

$ season status
theater
  notifications       off
  Bluetooth profile   a2dp-sink
```

## Done when

1. `season switch theater` turns notification banners off and moves each connected Bluetooth card to a stereo profile.
2. `season switch casual` puts back the values from before, not a fixed set of defaults.
3. A setting the user changed while in theater is left alone on the way back, and named in the output. Earphones that are disconnected at that moment get their old profile on a later switch.
4. If any step fails, every earlier step is undone and the exit code is 1. If an undo fails too, the code is 3 and the output lists what is stuck.
5. If the program is killed at any point, the next `season switch` undoes the unfinished one first. If it cannot, it stops with code 3 and keeps the record.
6. `season switch <mode> --dry-run` and `season status` change nothing.
7. With no earphones connected, theater still works and says that part was skipped.
8. Running the same switch twice is safe, and does not lose the original values.
9. Two switches at once cannot mix. The second one stops with exit code 1.

## Decisions

| Choice | Rejected option | Why |
| --- | --- | --- |
| Casual means "what you had before" | A fixed casual profile | Fixed values would overwrite the user's own preferences |
| Save absolute old and new values | Save "toggle" steps | Setting a value twice is harmless, so undo can be repeated after a crash |
| Undo a value only if it is still ours | Always write the old value back | A change made by the user in between is theirs to keep |
| Built-in modes for now | TOML mode files | The file format should follow a second real mode, not come before it |
| `pactl` | `wpctl` | It gives JSON and stable card names. `wpctl` uses numbers that change |
| Run `gsettings` and `pactl` | Talk to D-Bus and PipeWire directly | Two short commands against two large dependencies |
| Error enums written by hand | `thiserror` | Two small enums. Look again when a second crate needs them |

### Needs approval

| Item | Used for |
| --- | --- |
| `serde` with `derive`, in `season-core` | Turning the state into data |
| `serde_json` and `tempfile`, in `season` | Already used by `xtask`. The state file, and saving it safely |
| `clap` with `derive`, in `season` | Arguments, help and usage errors |
| `Unicode-3.0` added to `deny.toml` | `derive` brings in `unicode-ident`, which carries this licence. `just deps` would fail without it |
| A new file format, `state.json` version 1 | See below |

## Where the code goes

| Piece | Crate and module |
| --- | --- |
| Values, changes, saved state | `season-core::model` |
| What each mode wants, and the list of changes | `season-core::plan` |
| Apply, verify, undo, recover | `season-core::switch` |
| The `Desktop` and `StateStore` traits | `season-core::ports` |
| Running a program with a time limit | `season::adapters::process` |
| Notifications and Bluetooth | `season::adapters::{gsettings, pactl}` |
| Lock and atomic save | `season::state_file` |
| Arguments, output and exit codes | `season::main` |

### The main types

```rust
pub enum Mode { Casual, Theater }

/// One thing on the desktop that a mode can change.
pub enum SettingId { Notifications, BluetoothProfile { card: String } }

/// A value exactly as the desktop reports it.
pub struct Value(String);

pub struct Change { pub setting: SettingId, pub before: Value, pub after: Value }

/// Everything Season remembers.
pub struct State {
    pub mode: Mode,
    /// Original values still to be put back, with the value Season set.
    /// In casual this is empty, unless a card was disconnected on the way back.
    pub kept: Vec<Change>,
    /// A switch that started and has not finished.
    pub pending: Option<Pending>,
}

pub trait Desktop {
    /// The settings that exist right now. A disconnected card is not listed.
    fn settings(&self) -> Result<Vec<Setting>, DesktopError>;
    /// One setting, or `None` if it is not there. Undo uses this, so that a
    /// broken audio service cannot stop notifications from being put back.
    fn read(&self, setting: &SettingId) -> Result<Option<Value>, DesktopError>;
    /// Returns once the desktop reports the value, or a time limit passes.
    fn write(&mut self, setting: &SettingId, value: &Value) -> Result<(), DesktopError>;
}

pub trait StateStore {
    fn load(&self) -> Result<State, StoreError>;
    fn save(&mut self, state: &State) -> Result<(), StoreError>;
}

pub enum SwitchError {
    /// Nothing was changed.
    NotStarted(Cause),
    /// A step failed and every change was undone.
    RolledBack { cause: Cause },
    /// Some changes could not be undone, or the undo could not be saved.
    /// `pending` is still on disk.
    Stuck { cause: Cause, left: Vec<Change> },
}
```

`Setting` is a `SettingId`, its current `Value`, and the values it can take. The planner needs those to pick a stereo profile.

### Choosing the stereo profile

1. If the current profile name starts with `a2dp-sink`, keep it. The user may have picked a codec.
2. Otherwise take the available profile starting with `a2dp-sink` that has the highest priority.
3. If there is none, skip the card and say so.

### The state file

`$XDG_STATE_HOME/thara/season/state.json`, readable only by the user because it contains the earphones' address.

```json
{
  "version": 1,
  "mode": "theater",
  "kept": [{ "setting": "notifications", "before": "true", "after": "false" }],
  "pending": null
}
```

## How a switch runs

1. Take the lock. If it is taken, stop with exit code 1.
2. Load the state. No file means casual with nothing kept.
3. If `pending` is set, undo it. If that fails, stop with code 3 and leave `pending` as it is.
4. Read the settings and build the list of changes. `before` is always the value right now.
5. Save the state with `pending` set to that list.
6. Write each change, then read it once. The adapter's `write` does the waiting, up to 2 seconds, so the core needs no clock.
7. Save once more: the new mode, the merged `kept` list, and no `pending`.

If step 6 or 7 fails, undo.

**Undo** goes through the list backwards and does not stop at a failure:

| Current value | Action |
| --- | --- |
| The new value, or the old one | Write the old one and read it back. A slow request may still land, so write it even if it looks right |
| Anything else | Someone else changed it. Leave it and say so |
| The setting is gone | Merge it into `kept`, to be put back when it returns |
| It cannot be read or written | It is stuck |

If nothing is stuck, save the previous mode with no `pending`. If something is stuck, or that save fails, return code 3 and leave `pending` on disk.

**Merging into `kept`** works on one setting at a time. An entry already there keeps its `before`, which is the true original, and takes the new `after`. Entries that this switch did not touch stay as they are. That is what makes running theater twice safe.

**Going back to casual** uses the `kept` list with `before` and `after` swapped:

| Current value | Action |
| --- | --- |
| The value Season set | Put the original back, and drop the entry once saved |
| Anything else | The user changed it. Leave it, say so and drop the entry |
| The setting is gone | Keep the entry. The next switch that finds it puts it back |

A failure on the way back returns to theater.

**`season abandon`** is for a switch that can never be undone. It lists what will stay as it is, asks first, and then clears `pending`.

## Tasks

| Task | Meets | Checked by |
| --- | --- | --- |
| 1. Setup: add `pactl` to the `live-desktop` guard and the shell hook, and `Unicode-3.0` to `deny.toml` | - | A planted `pactl` call in `prove-guards`, a hook test, `just deps` |
| 2. Types and planner | 1, 2, 3, 7, 8 | Unit tests on plain values |
| 3. Switch and undo | 1, 2, 3, 4, 8 | `season-core/tests/switch.rs` |
| 4. Recovery | 3, 5 | `season-core/tests/crash.rs` |
| 5. State file and lock | 5, 9 | `season/tests/state_file.rs`: round trip, unknown version refused, damaged file refused and left byte for byte the same |
| 6. Adapters | 1, 7 | Unit tests on sample output with made-up addresses. A child that never ends, with a limit of a few milliseconds passed in, and one that prints 1 MiB |
| 7. Command line | 3, 4, 5, 6, 7, 9 | `season/tests/cli.rs` |
| 8. Try it on a real desktop | 1, 2, 3, 7 | The owner runs a short list of commands. No result depends on this alone |

### What the tests must include

**`switch.rs`**, with a fake desktop and a fake store:

- Round trips from several starting points, including notifications already off and an unusual Bluetooth profile. A hard-coded casual would fail these.
- A desktop write that fails, at every position. Everything is put back.
- A desktop write that says it worked and changes nothing. Everything is put back.
- An undo write that fails, and one that lies. The result is `Stuck` with exactly those changes, the others are put back, `pending` remains and the next switch tries again.
- A save that fails, at every position. After the first, the desktop was never written to. After the last, everything is put back.
- A card that disconnects during a switch, and one that is missing on the way back and returns later.
- Theater twice, with a user change in between, and with a failure in the second run.

**`crash.rs`** stops after every write to the desktop or the store, then calls the public switch function, never recovery directly:

- It compares the desktop, the mode and `kept`.
- A stop before the final save must lead back to the start. A stop after it must keep the finished switch.
- It covers both directions, and a second stop during recovery itself.
- A value changed by someone else between the stop and the recovery survives and is reported.

**`cli.rs`** runs the real program with fake `gsettings` and `pactl` scripts as the only programs on `PATH`. The scripts record every write:

- `--dry-run` and `status` record no writes and leave the state file byte for byte the same, including when `pending` is set.
- Exit codes 0, 1, 2 and 3, each with its message.
- The test holds the lock itself, then expects code 1 and no writes.
- No earphones, a missing program, a setting the user changed, and `status` after an interrupted switch or a profile change.
- `season abandon` changes nothing unless confirmed.

## What can go wrong

| Failure | What the user sees | How it rolls back |
| --- | --- | --- |
| `gsettings` or `pactl` is missing | Which one, exit code 1 | Read fails first, so nothing had changed |
| A program hangs | "Did not answer within 2 seconds" | It is killed, then undo |
| `gsettings` reports success but changes nothing, as it can outside a desktop session | "Notifications did not change" | Reading back catches it, then undo |
| Earphones disconnect during the switch | That part is named | Other changes are undone. The card's old profile stays in `kept` for later |
| An app opens the microphone in theater, and the audio service moves the earphones to the headset profile | `season status` shows the difference | Nothing to undo. Season does not fight it |
| Undo fails, or reports success without working | A list of what is stuck, exit code 3 | `pending` stays, so the next switch tries again. `season abandon` gives up on it |
| `kill -9` or power cut | `season status` says a switch was interrupted | The next `season switch` undoes it |
| The disk is full | "Could not save", exit code 1, or 3 if the undo cannot be saved either | If it was the first save, nothing had changed. If it was the last, undo |
| The state file is damaged or from a newer version | Where it is, exit code 1 | Nothing is changed or overwritten |

## Out of scope

- **Preventing sleep.** It needs a process that outlives the command, so it gets its own slice.
- **Forcing stereo to stay.** On this version of WirePlumber that means editing its configuration and restarting audio.
- Developer and training modes, mode files, closing or opening apps, and undoing an interrupted switch at login.
