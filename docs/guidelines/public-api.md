# Public API guidelines

A tool has two public interfaces: its library crates, and its command line. Other code depends on both, so both are designed on purpose.

## Small

Everything is private until code outside the crate needs it. Try private first, then `pub(crate)`, then `pub`. Making something public later is easy. Taking it back breaks callers.

Held by: `review:architecture-reviewer`

## Names

A word means the same thing in every tool:

| Word | Meaning |
| --- | --- |
| `plan` | Works out what would change, and changes nothing |
| `apply` | Makes the change |
| `undo` | Puts back a change that was recorded |
| `recover` | Deals with a change that was interrupted |

Conversions follow Rust's own habit: `as_` is free, `to_` costs something, `into_` uses up the value.

Held by: `review:architecture-reviewer`

## Types

- Use an enum or a named type where a `bool` or a `String` could be mixed up. `switch(Mode::Theater)` explains itself, and `switch(true)` does not.
- Check input once, where it enters. After that the type shows it is valid.
- Keep fields private when some values would be wrong.
- Borrow what you only read (`&Path`, `&str`). Return owned values unless there is a reason not to.

Held by: `review:architecture-reviewer`

## Errors

- A function that can fail has an `# Errors` section saying when.
- It returns its own crate's error enum, never `anyhow::Error` or a `String`.
- "Not there" is an `Option` or an empty list, not an error.

Held by: `lint:pedantic`, `review:architecture-reviewer`

## No surprises

- A library takes paths, time limits and settings as arguments. Only the binary reads environment variables, arguments and the clock.
- A library never prints.
- A function that changes something outside the program says so in its first line of documentation.

Held by: `review:architecture-reviewer`

## Other people's types

A public function does not take or return a type from a dependency. Otherwise updating that dependency breaks every caller. Implementing a trait such as `Serialize` is fine.

Held by: `review:architecture-reviewer`

## The command line

- Commands read `<tool> <verb> <thing>`, such as `scene switch theater`.
- A command that changes the desktop or a user's files accepts `--dry-run`.
- Results go to standard output, and everything else to standard error.
- Text for people may change at any time. Another program may rely only on the exit code and on `--json`, which is added when a second program needs it and carries a `version`.

Held by: `review:architecture-reviewer`

## Used from another repository

- The caller pins a full commit or an exact version, never a branch.
- Before 1.0, a breaking change raises the middle number, as in 0.1 to 0.2. The pull request says what callers must change.
- Public enums that may grow are `#[non_exhaustive]`, so a new variant does not break callers. Inside one repository leave it off, because there the compiler should point at every `match` that needs updating.

Held by: `review:architecture-reviewer`
