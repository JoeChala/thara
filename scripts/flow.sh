#!/usr/bin/env bash
# The two branch moves of the coloring-book workflow. See .claude/rules/workflow.md.
set -euo pipefail

die() { echo "flow: $*" >&2; exit 1; }

command=${1:-}
feature=${2:-}
[[ $feature =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]] || die "give a feature name such as undo-journal"
book="docs/coloring-books/$feature.md"
cd "$(git rev-parse --show-toplevel)"
[[ -z $(git status --porcelain) ]] || die "commit or stash your changes first"

case $command in
color-start)
  git cat-file -e "dev:$book" 2>/dev/null || die "dev has no $book"
  mapfile -t tests < <(git show "dev:$book" | sed -n 's/^- test: `\(.*\)`$/\1/p')
  ((${#tests[@]})) || die "$book lists no '- test:' files"
  for file in "${tests[@]}"; do
    [[ $file =~ ^crates/[a-z0-9-]+/tests/.+$ ]] || die "$file is not under crates/<name>/tests"
    git cat-file -e "dev:$file" 2>/dev/null || die "dev has no $file"
  done
  git switch --quiet --create "color/$feature" main
  git restore --source=dev --staged --worktree -- "$book" "${tests[@]}"
  git commit --quiet --message "test: add the coloring book for $feature"
  echo "on color/$feature: open $book, then make 'just test' pass"
  ;;
sync-dev)
  git cat-file -e "main:$book" 2>/dev/null || die "main has no $book; merge color/$feature first"
  git rev-parse --quiet --verify "refs/tags/ref/$feature" >/dev/null && die "ref/$feature already exists"
  other=$(git log --format=%s --no-merges main..dev -- . ':!crates' ':!docs/coloring-books' ':!docs/plans' ':!Cargo.lock')
  [[ -z $other ]] || die "dev has setup changes that main lacks; merge them to main first:
$other"
  git switch --quiet dev
  git tag --annotate "ref/$feature" --message "Reference version of $feature"
  # Record the merge, then take main's files exactly: the handwritten version wins.
  git merge --quiet --no-ff --no-commit --strategy=ours main
  git read-tree --reset -u main
  git commit --quiet --message "merge: replace the $feature reference with the handwritten version"
  echo "dev now matches main; the reference is kept at ref/$feature"
  ;;
*) die "expected color-start or sync-dev" ;;
esac
