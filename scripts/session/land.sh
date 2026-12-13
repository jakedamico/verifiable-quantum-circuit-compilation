#!/bin/bash
# Lands a worktree's branch on main and updates the mirror, one lane at a time.
#
#   scripts/session/land.sh            from inside your worktree (the branch is the role)
#
# Under one lock for every worktree: `git rebase main` in your worktree, `git merge --ff-only
# <role>` in the main checkout, `git push mirror main`. Run it after committing your files.
# Why the lock: the mirror is a checked-out repository (receive.denyCurrentBranch
# updateInstead); two pushes at once can leave its files at one commit and its branch at
# another, and it then refuses every push ("Working directory has staged changes", Dec 3).
# If the mirror is found in that state with its files exactly at a commit of main, its
# branch is moved to that commit and the push is retried; anything else is reported.
set -euo pipefail
WT=$(git rev-parse --show-toplevel)
ROLE=$(git -C "$WT" branch --show-current)
MAIN=$(dirname "$(git -C "$WT" rev-parse --path-format=absolute --git-common-dir)")
[ "$WT" != "$MAIN" ] || { echo "land: run it from your worktree, not the main checkout" >&2; exit 2; }
[ -n "$ROLE" ] && [ "$ROLE" != main ] || { echo "land: not on a role branch" >&2; exit 2; }
if [ -n "$(git -C "$WT" status --porcelain --untracked-files=no)" ]; then
  echo "land: commit (or stash) your changes to tracked files first" >&2; exit 1
fi

exec 9>"$MAIN/.git/vqcc-land.lock"
flock -w 600 9 || { echo "land: another landing has held the lock for 10 minutes" >&2; exit 1; }

if ! git -C "$WT" rebase -q main; then
  git -C "$WT" rebase --abort 2>/dev/null || true
  echo "land: $ROLE does not rebase onto main cleanly; resolve it and land again" >&2; exit 1
fi
git -C "$MAIN" merge -q --ff-only "$ROLE"

push() { git -C "$MAIN" push -q mirror main 2>&1; }
if ! out=$(push); then
  M=$(git -C "$MAIN" remote get-url mirror)
  tree=$(git -C "$M" write-tree 2>/dev/null || true)
  head=$(git -C "$M" rev-parse -q --verify refs/heads/main || true)
  fix=""
  if [ -n "$tree" ] && [ -z "$(git -C "$M" status --porcelain --untracked-files=no | grep -v '^[MADRC] ' || true)" ]; then
    for c in $(git -C "$MAIN" rev-list -n 50 main); do
      if [ "$(git -C "$MAIN" rev-parse "$c^{tree}")" = "$tree" ] && git -C "$M" cat-file -e "$c^{commit}" 2>/dev/null; then
        fix=$c; break
      fi
    done
  fi
  if [ -n "$fix" ] && [ -n "$head" ]; then
    git -C "$M" update-ref refs/heads/main "$fix" "$head"
    echo "land: the mirror's files were at $(git -C "$MAIN" rev-parse --short "$fix") and its branch at $(git -C "$MAIN" rev-parse --short "$head"); branch moved" >&2
    out=$(push) || { echo "land: the push to the mirror still fails: $out" >&2; exit 1; }
  else
    echo "land: landed on main, but the push to the mirror failed and was not repaired: $out" >&2
    echo "land: tell the integrator (runs/inbox.md); do not edit the mirror" >&2
    exit 1
  fi
fi
echo "landed $ROLE at $(git -C "$MAIN" rev-parse --short main); mirror up to date"
