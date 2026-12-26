# Who writes what

How Claude and the owner split the work. Keep it out of `README.md`, `CONTRIBUTING.md` and `docs/`, which are for people reading about the project. Coloring books are the exception.

## Branches

| Branch | Who writes the code | What it is |
| --- | --- | --- |
| `main` | The owner, by hand | The project people see |
| `color/<feature>` | The owner, by hand | One handwritten feature, from `main` |
| `dev` | Claude and the owner | Where the reference version lives |
| `feat/<feature>` | Claude and the owner | One reference feature, from `dev` |
| `setup/<change>` | Either | Tooling, CI and docs, from `main` |

## One feature, start to finish

Work on one feature at a time, because step 6 replaces everything on `dev`.

1. **Plan.** Copy `docs/plans/TEMPLATE.md` to `docs/plans/<feature>.md`. The owner approves it before any code.
2. **Reference.** Build it test first on `feat/<feature>`. Acceptance tests go in `crates/<crate>/tests/` and use only the public interface. Open a pull request into `dev`.
3. **Coloring book.** Claude writes `docs/coloring-books/<feature>.md` on `dev`.
4. **Handwrite.** Run `just color-start <feature>`. It copies the book and the tests, never the answer. Write code until `just test` passes.
5. **Review.** Claude reviews but does not edit. Open a pull request into `main`.
6. **Sync.** Once merged, update both branches and run `just sync-dev <feature>`. The reference is kept as the tag `ref/<feature>`. Run `just ref-diff <feature>` and note what differs. Push `dev` and the tag.

## Why

### Problem

The owner wants to learn Rust by building this project, and also wants Claude to write code. If Claude writes `main`, the owner cannot defend it in an interview.

### Options

| Option | For | Against |
| --- | --- | --- |
| Claude writes, the owner reviews | Fast | Reading code teaches far less than writing it |
| `dev` and `main` keep separate versions forever | Both survive | Every bug is fixed twice and merges stop working |
| The handwritten version replaces the reference | One codebase, and a finished answer to compare with | Each feature is written twice |

### Decision

The handwritten version wins. Both versions pass the same acceptance tests. After the merge into `main`, `just sync-dev` makes `dev` match `main` and keeps the reference as a tag.

A hook stops Claude from editing `crates/` on `main` and `color/*`.

### Cost

Features take longer, and only one can be in progress. If a feature teaches nothing, such as packaging, record that in its plan and merge the reference straight into `main`.
