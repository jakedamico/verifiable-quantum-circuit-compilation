#!/bin/bash
# Makes (or repairs) one agent's worktree: ~/code/vqcc-<role> on branch <role>, with data/,
# vendor/ and .venv linked from the main checkout, and its own build/.
#
#   scripts/session/worktree.sh <role> [--sync] [--no-build]
#
# Safe to run again: an existing worktree keeps its branch and files; missing links are
# restored and the build is brought up to date. --sync first rebases the branch onto main
# when the worktree has nothing uncommitted, so a session starts on main's kit, skills and
# briefs (launch.sh passes it); a worktree with uncommitted files, or a branch that does
# not rebase cleanly, is left where it is and said so. The first build goes through the
# CPU queue (./q). PLAN.md section 5, "Who does what".
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"
USAGE="usage: worktree.sh <role> [--sync] [--no-build]"
ROLE=${1:?$USAGE}
shift
BUILD=1; SYNC=0
for opt in "$@"; do
  case "$opt" in
    --no-build) BUILD=0 ;;
    --sync) SYNC=1 ;;
    *) echo "$USAGE" >&2; exit 2 ;;
  esac
done
[[ $ROLE =~ ^[a-z][a-z0-9-]*$ ]] || { echo "worktree: a role is lowercase letters, digits and dashes" >&2; exit 2; }
[ "$ROLE" != main ] || { echo "worktree: main is the integration checkout, not a role" >&2; exit 2; }

HERE=$(cd "$(dirname "$0")" && pwd)
MAIN=$(dirname "$(git -C "$HERE" rev-parse --path-format=absolute --git-common-dir)")
WT=$MAIN-$ROLE

if [ ! -e "$WT/.git" ]; then
  [ ! -e "$WT" ] || { echo "worktree: $WT exists and is not a git worktree" >&2; exit 1; }
  if git -C "$MAIN" show-ref --verify --quiet "refs/heads/$ROLE"; then
    git -C "$MAIN" worktree add -q "$WT" "$ROLE"
  else
    git -C "$MAIN" worktree add -q -b "$ROLE" "$WT" main
  fi
fi
BRANCH=$(git -C "$WT" branch --show-current)
[ "$BRANCH" = "$ROLE" ] || { echo "worktree: $WT is on '$BRANCH', expected '$ROLE'" >&2; exit 1; }

if [ "$SYNC" = 1 ] && [ "$(git -C "$WT" rev-parse HEAD)" != "$(git -C "$MAIN" rev-parse main)" ]; then
  if [ -n "$(git -C "$WT" status --porcelain)" ]; then
    echo "worktree: $ROLE has uncommitted files; not rebased onto main" >&2
  elif ! git -C "$WT" rebase -q main >/dev/null 2>&1; then
    git -C "$WT" rebase --abort >/dev/null 2>&1 || true
    echo "worktree: $ROLE does not rebase onto main cleanly; left at $(git -C "$WT" rev-parse --short HEAD)" >&2
  fi
fi

# Linked, never copied: the competition download, kickmix's source and the Python
# environment are the main checkout's.
for d in data vendor .venv; do
  [ -e "$MAIN/$d" ] || { echo "worktree: $MAIN/$d is missing (scripts/build.sh clang in the main checkout makes it)" >&2; exit 1; }
  if [ -L "$WT/$d" ]; then
    ln -sfn "$MAIN/$d" "$WT/$d"
  elif [ -e "$WT/$d" ]; then
    echo "worktree: $WT/$d is a real directory, expected a link to $MAIN/$d" >&2; exit 1
  else
    ln -s "$MAIN/$d" "$WT/$d"
  fi
done
mkdir -p "$WT/runs" "$MAIN/runs/$ROLE"

if [ "$BUILD" = 1 ]; then
  (cd "$WT" && "$HERE/../../q" --name "build $ROLE" -- scripts/build.sh clang) >"$MAIN/runs/$ROLE/build.log" 2>&1 \
    || { echo "worktree: the build failed, see $MAIN/runs/$ROLE/build.log" >&2; tail -n 20 "$MAIN/runs/$ROLE/build.log" >&2; exit 1; }
fi
echo "$WT"
