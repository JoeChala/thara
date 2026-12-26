#!/usr/bin/env bash
# Keeps a tool's copy of the shared files equal to Thara's.
#   shared.sh check           compare with the commit recorded in thara.txt
#   shared.sh sync [commit]   copy the shared files from that commit, or from the latest
set -euo pipefail

url=${THARA_URL:-https://github.com/JoeChala/thara.git}
list=shared-paths.txt
pin=thara.txt

die() { echo "shared: $*" >&2; exit 1; }

# Thara goes into a folder of its own. In the tool's repository, a commit made
# there could pass for one of Thara's.
fetch_thara() {
  thara=$(mktemp -d)
  trap 'rm -rf "$thara"' EXIT
  git clone --quiet --bare --single-branch --branch main "$url" "$thara" || die "could not fetch $url"
}

require_commit() {
  [[ $1 =~ ^[0-9a-f]{40}$ ]] || die "'$1' is not a full commit hash"
  git --git-dir="$thara" merge-base --is-ancestor "$1" main 2>/dev/null || die "$1 is not on Thara's main"
}

# The list comes from Thara, so shortening the tool's own copy hides nothing.
paths_at() {
  local text
  text=$(git --git-dir="$thara" show "$1:$list" 2>/dev/null) || die "$1 has no $list"
  mapfile -t paths < <(sed -e 's/[[:space:]]*$//' -e '/^#/d' -e '/^$/d' <<<"$text")
  ((${#paths[@]})) || die "$list is empty at $1"
}

lints() { awk '/^\[/ { on = /^\[workspace\.lints/ } on && NF'; }

check_master() {
  mapfile -t paths < <(sed -e 's/[[:space:]]*$//' -e '/^#/d' -e '/^$/d' "$list")
  ((${#paths[@]})) || die "$list is empty"
  local path
  for path in "${paths[@]}"; do
    [[ -n $(git ls-files -- "$path") ]] || die "$list names $path, which is not in git"
  done
  echo "shared: this is the master copy, ${#paths[@]} paths listed"
}

check() {
  [[ -f $pin ]] || die "$pin is missing, so there is nothing to compare with"
  local commit failed=0
  commit=$(<"$pin")
  if [[ $commit == master ]]; then
    check_master
    return
  fi
  fetch_thara
  require_commit "$commit"
  paths_at "$commit"
  GIT_ALTERNATE_OBJECT_DIRECTORIES="$thara/objects" \
    git --literal-pathspecs diff --exit-code --no-renames --name-status "$commit" -- "${paths[@]}" || failed=1
  if ! diff <(git --git-dir="$thara" show "$commit:Cargo.toml" | lints) <(lints <Cargo.toml); then
    echo "the [workspace.lints] tables in Cargo.toml differ"
    failed=1
  fi
  ((!failed)) || die "the files above differ from Thara at $commit. Change them in Thara, then run: just shared-sync"
  echo "shared: ${#paths[@]} paths match Thara at $commit"
}

sync() {
  [[ ! -f $pin || $(<"$pin") != master ]] || die "this is the master copy; run sync in a tool"
  [[ -z $(git status --porcelain) ]] || die "commit or stash your changes first"
  fetch_thara
  local commit file files old=()
  commit=${1:-$(git --git-dir="$thara" rev-parse main)}
  require_commit "$commit"
  if [[ -f $pin ]]; then
    require_commit "$(<"$pin")"
    paths_at "$(<"$pin")"
    old=("${paths[@]}")
  fi
  paths_at "$commit"

  mapfile -d '' -t files < <(git --git-dir="$thara" --literal-pathspecs ls-tree -rz --name-only "$commit" -- "${paths[@]}")
  for file in "${files[@]}"; do
    [[ ! -e $file && ! -L $file ]] || git ls-files --error-unmatch -- "$file" >/dev/null 2>&1 ||
      die "$file is ignored by git here, so replacing it could not be undone. Move it first"
  done

  # From here on, everything touched is committed, so git can bring it back.
  trap 'echo "shared: stopped halfway. To go back: git restore --staged --worktree ." >&2' ERR
  ((!${#old[@]})) || git --literal-pathspecs rm -r --quiet --ignore-unmatch -- "${old[@]}"
  git --git-dir="$thara" archive "$commit" -- "${files[@]}" | tar -x
  echo "$commit" >"$pin"
  git add -- "${files[@]}" "$pin"
  if [[ -f Cargo.toml ]] && ! cargo metadata --format-version 1 >/dev/null; then
    echo "shared: could not refresh Cargo.lock; run cargo check, then git add Cargo.lock" >&2
  fi
  # Without its Cargo.lock, a fresh clone could not build the new xtask.
  [[ ! -f Cargo.lock ]] || git add -- Cargo.lock
  trap - ERR
  echo "shared: copied ${#files[@]} files from Thara at $commit. Review with git diff --staged, then commit"
}

# Everything runs from here, so that sync can replace this file while it runs.
main() {
  cd "$(git rev-parse --show-toplevel)"
  case ${1:-} in
  check) check ;;
  sync) sync "${2:-}" ;;
  *) die "expected check or sync" ;;
  esac
  exit
}
main "$@"
