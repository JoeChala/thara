#!/usr/bin/env bash
# Tells the agent which branch it is on and what that allows.
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
branch=$(git symbolic-ref --quiet --short HEAD || echo detached)
echo "Branch: $branch"
case $branch in
main | color/*) echo "This branch is handwritten by the owner: do not edit crates/. Hint, explain, review." ;;
dev) echo "Start a feat/ branch from dev before writing code." ;;
esac
git status --short | head -20
