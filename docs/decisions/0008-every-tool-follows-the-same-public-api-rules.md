# 0008: Every tool follows the same public API rules

**Status:** accepted

## Problem

Each tool has its own repository, and they will use each other's libraries and commands. Without shared rules, each one would invent its own names, errors and output.

## Options

| Option | For | Against |
| --- | --- | --- |
| Each repository writes its own rules | Fits each tool exactly | They drift apart, and a caller has to learn each one |
| Point to the public Rust API Guidelines only | Written by experts | Long, meant for published libraries, and says nothing about command lines or undo |
| One short guideline in Thara, copied like the others | The same everywhere, and already checked by `shared.sh` | Mostly held by review, not by a tool |

## Decision

Add `docs/guidelines/public-api.md`. It needs no new machinery, because every tool already receives that folder.

## Cost

Most of it depends on a reviewer noticing. When the first library is used from another repository, look at `cargo-semver-checks`, which finds breaking changes by itself.

Rice, Rosily and Cairn do not carry the shared files, so there it is advice until they choose to.
