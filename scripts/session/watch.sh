#!/bin/bash
# Blocks until a session needs attention, then says why and prints the status.
#
#   scripts/session/watch.sh [--idle MIN] [--timeout MIN] [--main "PATH..."] <role>...
#
# Returns when a watched session has ended, has sat idle at its prompt for MIN minutes
# (default 3), when the inbox (runs/inbox.md in the main checkout) has a new line, when
# main has moved, or after the timeout (default 30 minutes). With --main, main counts as
# moved only when a commit touches one of the paths (--main "kit tools CMakeLists.txt"
# for the kit owner, whom six lanes landing would otherwise wake every few minutes). With
# --inbox-match REGEX only new inbox lines matching it wake (lanes write to each other there).
# Meant to run in the background of the integrator's session, which is woken when it
# returns.
set -euo pipefail
IDLE=3; TIMEOUT=30; MAIN_PATHS=""; INBOX_MATCH=""
while [[ "${1:-}" == --* ]]; do
  case "$1" in
    --idle) IDLE=$2; shift 2 ;;
    --timeout) TIMEOUT=$2; shift 2 ;;
    --main) MAIN_PATHS=$2; shift 2 ;;
    --inbox-match) INBOX_MATCH=$2; shift 2 ;;
    *) echo "watch: unknown option $1" >&2; exit 2 ;;
  esac
done
[ $# -gt 0 ] || { echo "usage: watch.sh [--idle MIN] [--timeout MIN] [--main \"PATH...\"] [--inbox-match REGEX] <role>..." >&2; exit 2; }
HERE=$(cd "$(dirname "$0")" && pwd)
MAIN=$(dirname "$(git -C "$HERE" rev-parse --path-format=absolute --git-common-dir)")
HEAD0=$(git -C "$MAIN" rev-parse main)
INBOX=$MAIN/runs/inbox.md
lines() { [ -f "$INBOX" ] && wc -l <"$INBOX" || echo 0; }
INBOX0=$(lines)
START=$(date +%s)
declare -A IDLE_SINCE
WHY=""
while [ -z "$WHY" ]; do
  sleep 20
  NOW=$(date +%s)
  while read -r ROLE STATE _; do
    case "$STATE" in
      ended|no) WHY="$ROLE: the session has ended" ;;
      idle)
        : "${IDLE_SINCE[$ROLE]:=$NOW}"
        [ $(( NOW - IDLE_SINCE[$ROLE] )) -ge $(( IDLE * 60 )) ] && WHY="$ROLE: idle at its prompt for $IDLE minutes" ;;
      *) unset "IDLE_SINCE[$ROLE]" ;;
    esac
  done < <("$HERE/status.sh" "$@")
  if [ "$(git -C "$MAIN" rev-parse main)" != "$HEAD0" ]; then
    # shellcheck disable=SC2086
    MOVED=$(git -C "$MAIN" log --format='%h %s' "$HEAD0..main" -- $MAIN_PATHS | head -5 | tr '\n' ';')
    [ -n "$MOVED" ] && WHY="${WHY:+$WHY; }main moved: $MOVED"
  fi
  if [ "$(lines)" -gt "$INBOX0" ]; then
    NEW=$(tail -n "$(( $(lines) - INBOX0 ))" "$INBOX" | grep -vE '^[0-9-]+ [0-9:]+ kit ' || true)   # not our own lines
    if [ -z "$INBOX_MATCH" ] || grep -qE "$INBOX_MATCH" <<<"$NEW"; then
      WHY="${WHY:+$WHY; }inbox: $(( $(lines) - INBOX0 )) new line(s)"
    fi
    # A lane idle at its prompt reads nothing until it is woken: a new line for it wakes us.
    for ROLE in "${!IDLE_SINCE[@]}"; do
      if grep -qE "\(for [^)]*\b$ROLE\b" <<<"$NEW"; then
        WHY="${WHY:+$WHY; }inbox has a line for $ROLE, idle at its prompt"
      fi
    done
  fi
  [ $(( NOW - START )) -ge $(( TIMEOUT * 60 )) ] && WHY="${WHY:-timeout after $TIMEOUT minutes}"
done
echo "watch: $WHY"
[ "$(lines)" -gt "$INBOX0" ] && tail -n "$(( $(lines) - INBOX0 ))" "$INBOX"
"$HERE/status.sh" -v "$@"
