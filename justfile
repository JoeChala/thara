set shell := ["bash", "-euo", "pipefail", "-c"]

# List the recipes
default:
    @just --list

# Install the pinned tools and switch on the git hooks
setup:
    scripts/setup.sh

# Recipes for one repository only
import? 'local.just'

# Compare the shared files with Thara. Needs the network, so CI runs it and `check` does not
shared-check:
    scripts/shared.sh check

# Copy the shared files from Thara's latest commit, or from the one given
shared-sync commit="":
    scripts/shared.sh sync {{ commit }}

# Format every file
fmt:
    cargo fmt --all

fmt-check:
    cargo fmt --all --check

lint:
    cargo clippy --workspace --all-targets --locked -- --deny warnings

guards:
    cargo xtask guards

# Prove that each guard fires on a planted violation
prove-guards:
    cargo xtask prove-guards

# Run every test, or pass a filter: just test undo
test *args:
    cargo nextest run --workspace --locked {{ args }}

# Licences, advisories, sources and unused dependencies
deps:
    cargo deny --locked check
    cargo shear

test-tooling:
    python3 -B -m unittest discover --start-directory scripts --pattern 'test_*.py'

# The quick gate: run it often
check-fast: fmt-check lint guards test

# The full gate: the same recipes CI runs
check: check-fast deps test-tooling prove-guards

# Mutate the code changed since BASE; a survivor means a missing assertion
mutants base="origin/dev":
    mkdir -p .review
    git diff "$(git merge-base {{ base }} HEAD)" -- '*.rs' > .review/mutants.diff
    if [[ -s .review/mutants.diff ]]; then cargo mutants --in-diff .review/mutants.diff; else echo "no Rust changes"; fi

# Write the diff that the reviewers read
review-diff base="dev":
    mkdir -p .review
    git diff "$(git merge-base {{ base }} HEAD)" > .review/diff.patch
    @echo "wrote .review/diff.patch"

# Start your handwritten version of a feature from its coloring book
color-start feature:
    scripts/flow.sh color-start {{ feature }}

# Compare your version with the tagged reference
ref-diff feature:
    git diff "ref/{{ feature }}" -- crates

# After your version is on main: tag the reference and move dev to main
sync-dev feature:
    scripts/flow.sh sync-dev {{ feature }}
