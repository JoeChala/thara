#!/usr/bin/env bash
# Installs the tools pinned in tools.txt and switches on the git hooks.
set -euo pipefail
cd "$(dirname "$0")/.."

command -v rustup >/dev/null || { echo "install rustup first: https://rustup.rs" >&2; exit 1; }
rustup toolchain install

installer=(cargo install --locked)
if command -v cargo-binstall >/dev/null; then
  installer=(cargo binstall --no-confirm --locked)
else
  echo "cargo-binstall not found: tools will be compiled, which takes several minutes"
fi

installed=$(cargo install --list)
while read -r tool version; do
  if grep -q "^$tool v$version:" <<<"$installed"; then
    echo "$tool $version is installed"
  else
    "${installer[@]}" "$tool@$version" </dev/null
  fi
done <tools.txt

git config core.hooksPath .githooks
echo "ready: run 'just check'"
