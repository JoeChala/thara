# Testing guidelines

Test at the lowest level that can see the behaviour.

## Kinds of test

- **Unit tests** sit beside the code and cover one rule.
- **Acceptance tests** sit in `crates/<crate>/tests/` and use only the public interface.
- **Property tests** cover anything that changes files: applying any plan and undoing it restores the folder exactly.
- **Kill tests** stop the program partway through a batch and check that no file is lost.

Held by: `review:test-integrity-reviewer`

## A test must be able to fail

Expected values come from the plan, never from running the code and copying its output. A bug fix starts with a test that fails.

Held by: `just:mutants`, `review:test-integrity-reviewer`

## Tests are not lost quietly

The number of active tests never drops against the base branch. An ignored test counts as lost.

Held by: `guard:test-ratchet`

## Same result every time

No real clock, network or unseeded randomness. A failing seed is kept as a regression test.

Held by: `review:test-integrity-reviewer`
