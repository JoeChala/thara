# Rust guidelines

Each section ends with what enforces it. If nothing can, it is a wish and does not belong here.

## Errors

Library crates return typed errors and never panic on user input. `unwrap`, `expect` and `panic!` belong in tests only.

Held by: `lint:unwrap_used`, `lint:expect_used`, `lint:panic`

## Files

Do not call `std::fs::rename` or the `remove` functions directly. The undo journal is the one place that may, with an `#[expect]` that gives the reason.

Held by: `lint:disallowed-methods`, `review:safety-reviewer`

## Layers

`-core` crates do not depend on the desktop, a terminal, a window toolkit or any crate of ours that is not `-core`. Pure libraries are fine.

Held by: `guard:layers`, `review:architecture-reviewer`

## The live desktop

Only `adapters` modules start desktop programs or open D-Bus connections.

Held by: `guard:live-desktop`, `hook:pre_bash.py`

## Size

A Rust file stays under 400 lines. Split by responsibility, not by line count.

Held by: `guard:module-size`

## Documentation

Every public item says what it is for. Comments explain why, not what.

Held by: `lint:missing_docs`

## Unsafe code

There is none.

Held by: `lint:unsafe_code`

## Dependencies

Each one is agreed first, comes from crates.io, has an allowed licence and is used.

Held by: `just:deps`
