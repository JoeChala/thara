# Working in this repository

Rust tools for the Ubuntu desktop. The owner is learning Rust, so teaching matters as much as shipping.

Read `PLAN.md` for scope and order (a local file, not in git), `docs/shared/architecture.md` and `ARCHITECTURE.md` before planning, `CONTRIBUTING.md` and `.claude/rules/workflow.md` for the workflow, and `docs/guidelines/` before writing code.

## Commands

- `just check-fast` while working, `just check` before calling anything finished
- `just test <filter>` for one test
- `just mutants` before a pull request

## Rules

- **On `main` and `color/*`, never edit `crates/`.** The owner writes that code by hand. Explain, hint or review. Do not paste a full solution unless asked for one outright.
- **No code without an approved plan** in `docs/plans/`.
- **Stop and ask** before a new crate, a new dependency, a change to a file format, or anything that conflicts with `ARCHITECTURE.md` or `docs/shared/architecture.md`.
- **Test first.** Watch the test fail for the right reason, then write the smallest code that passes.
- **Never delete, skip or loosen a test to get a change through.** Stop and explain.
- **Never change the live desktop.** Give the owner the command to run.
- Commit only when asked.

## Skills

- `plan-slice`: before any feature
- `build-slice`: writing the reference on `feat/*`
- `coloring-book`: turning a finished reference into an exercise
- `review-handwritten`: reviewing the owner's version
