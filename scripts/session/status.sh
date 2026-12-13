#!/bin/bash
# What every session is doing: one line per window of the `vqcc` tmux session.
#
#   scripts/session/status.sh [-v] [role...]
#
# State: `working` (mid-turn), `idle` (at its prompt: finished, or waiting for an answer),
# `ended` (claude exited; its window holds a shell), `no window`. Then the model and effort
# launch.sh started it with (`defaults` for a session started before Dec 3), how long ago
# the window last printed, the branch against main and the last commit. -v adds the last
# lines of each window.
set -euo pipefail
SESSION=${VQ_TMUX_SESSION:-vqcc}
VERBOSE=0
[ "${1:-}" = "-v" ] && { VERBOSE=1; shift; }
HERE=$(cd "$(dirname "$0")" && pwd)
MAIN=$(dirname "$(git -C "$HERE" rev-parse --path-format=absolute --git-common-dir)")
if [ $# -gt 0 ]; then ROLES=("$@"); else
  mapfile -t ROLES < <(git -C "$MAIN" worktree list --porcelain | sed -n 's|^worktree '"$MAIN"'-||p')
fi
NOW=$(date +%s)
for ROLE in "${ROLES[@]}"; do
  WT=$MAIN-$ROLE
  WID=$(tmux list-windows -t "=$SESSION" -F '#{window_id} #{window_name}' 2>/dev/null | awk -v r="$ROLE" '$2 == r {print $1; exit}')
  STATE="no window"; AGE="-"; ON="-"
  if [ -n "$WID" ]; then
    if pgrep -P "$(tmux display-message -p -t "$WID" '#{pane_pid}')" -x claude >/dev/null; then
      if tmux capture-pane -p -t "$WID" | grep -q 'esc to interrupt'; then STATE=working; else STATE=idle; fi
    else
      STATE=ended
    fi
    LOG=$(ls -t "$MAIN/runs/$ROLE"/session-*.log 2>/dev/null | head -1 || true)
    if [ -n "$LOG" ]; then
      AGE="$(( NOW - $(stat -c %Y "$LOG") ))s"
      ON=$(sed -n 's/^# model: \(.*\); effort: \(.*\); from: .*/\1 \2/p' "${LOG%.log}.sh" | sed 's/^claude-//')
      ON=${ON:-defaults}
    fi
  fi
  if [ -e "$WT/.git" ]; then
    AHEAD=$(git -C "$MAIN" rev-list --count "main..refs/heads/$ROLE" -- 2>/dev/null || echo '?')
    BEHIND=$(git -C "$MAIN" rev-list --count "refs/heads/$ROLE..main" -- 2>/dev/null || echo '?')
    DIRTY=$(git -C "$WT" status --porcelain | wc -l)
    LAST=$(git -C "$MAIN" log -1 --format='%h %s' "refs/heads/$ROLE" -- 2>/dev/null | cut -c1-60)
    GIT="+$AHEAD/-$BEHIND main, $DIRTY uncommitted; $LAST"
  else
    GIT="no worktree"
  fi
  printf '%-10s %-9s %-18s last output %-7s %s\n' "$ROLE" "$STATE" "$ON" "$AGE" "$GIT"
  if [ "$VERBOSE" = 1 ] && [ -n "$WID" ]; then
    tmux capture-pane -p -t "$WID" | grep -v '^[[:space:]]*$' | tail -n 14 | sed 's/^/    | /'
  fi
done
