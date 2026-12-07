#!/usr/bin/env bash
# Snapshot helpers for Waterfall. They read the user's working tree (tracked,
# staged and untracked files, but not ignored ones) without touching its
# index, branches or stashes. Run them from anywhere inside the user's repo.
#
#   tree.sh fingerprint     print a hash of the working tree
#   tree.sh snapshot        print a commit of the working tree on top of HEAD
#   tree.sh worktree [<commit>]  create a detached worktree of a fresh snapshot, or of <commit>, and print its path
#   tree.sh remove <path>   remove a worktree made by `tree.sh worktree`
#   tree.sh shared          print the repo's shared Waterfall directory (lessons), creating it
#
# Worktrees go under ${WATERFALL_CACHE:-~/.cache/waterfall}/tmp, not /tmp, which
# is often RAM-backed.
set -euo pipefail

repo=$(git rev-parse --show-toplevel)
common=$(git -C "$repo" rev-parse --path-format=absolute --git-common-dir)
if [ "$(basename "$common")" = .git ]; then main=$(dirname "$common"); else main=$common; fi
cache=${WATERFALL_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}/waterfall}

# Prints the tree hash of the working tree, built in a throwaway copy of the index.
write_tree() {
  local idx tree
  idx=$(mktemp)
  cp "$(git -C "$repo" rev-parse --path-format=absolute --git-path index)" "$idx"
  GIT_INDEX_FILE=$idx git -C "$repo" add -A
  tree=$(GIT_INDEX_FILE=$idx git -C "$repo" write-tree)
  rm -f "$idx"
  echo "$tree"
}

# Prints a commit of the working tree whose parent is HEAD.
snapshot() {
  git -C "$repo" commit-tree "$(write_tree)" -p HEAD -m "Waterfall snapshot"
}

case "${1:-}" in
  fingerprint) write_tree ;;
  snapshot) snapshot ;;
  worktree)
    mkdir -p "$cache/tmp"
    base=$(mktemp -d "$cache/tmp/waterfall-review.XXXXXX")
    git -C "$repo" worktree add --quiet --detach "$base/review" "${2:-$(snapshot)}"
    echo "$base/review"
    ;;
  remove)
    wt=${2:?usage: tree.sh remove <path>}
    case "$wt" in
      */waterfall-review.*/review) ;;
      *) echo "tree.sh: refusing to remove $wt: not a Waterfall review worktree" >&2; exit 1 ;;
    esac
    git -C "$repo" worktree remove --force "$wt"
    rmdir "$(dirname "$wt")"
    ;;
  shared)
    mkdir -p "$main/.claude/waterfall"
    exclude=$common/info/exclude
    mkdir -p "$(dirname "$exclude")"
    grep -qxF '.claude/waterfall/' "$exclude" 2>/dev/null || echo '.claude/waterfall/' >>"$exclude"
    echo "$main/.claude/waterfall"
    ;;
  *) echo "usage: tree.sh fingerprint | snapshot | worktree [<commit>] | remove <path> | shared" >&2; exit 2 ;;
esac
