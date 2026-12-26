---
name: build-slice
description: Build the reference version of an approved plan on a feat/ branch. Use after the owner approves a plan.
---

1. Check that the plan says approved, and that you are on `feat/<feature>` from `dev`.
2. Write the acceptance tests first, in `crates/<crate>/tests/`, using only the public interface. They must not depend on how the reference works, because a different implementation has to pass them too.
3. For each task: write a failing test, see it fail for the right reason, write the smallest code that passes, then run `just check-fast`.
4. When every task is done, run `just check` and `just mutants`. Add an assertion for each surviving mutant, or explain why none is possible.
5. Run `just review-diff`, then ask all three reviewer agents to read `.review/diff.patch`.
6. Report what works, what does not, and what you were unsure about. Commit only when asked.
