#!/bin/bash
# Starts one agent session: an interactive Claude Code session in its own window of the
# `vqcc` tmux session, in the role's worktree, with the window logged. Never headless:
# Jake watches the windows and can step in (PLAN.md section 5).
#
#   scripts/session/launch.sh <role> <brief.md>                     a new session on its brief
#   scripts/session/launch.sh <role> --continue [brief.md|"note"]   restart a session, keeping its conversation
#   scripts/session/launch.sh <role> --say "message"                type a message into the session's prompt
#   scripts/session/launch.sh <role> --stop                         close the role's window
#
# The worktree ~/code/vqcc-<role> is made first if it is missing, and rebased onto main if
# it has nothing uncommitted (worktree.sh --sync), so the session reads main's skills and
# briefs. The window is named <role>. Everything it prints goes to
# runs/<role>/session-<time>.log in the main checkout, next to the brief it was given
# (.brief.md) and the exact command (.sh).
#
# Model and effort (Jake, Dec 3): a session started here runs on the model and effort of
# the session that runs this script. They are VQ_MODEL and VQ_EFFORT when set. Otherwise
# they are what Claude Code records about the caller: the model of its last reply (its
# transcript) and its effort (CLAUDE_EFFORT in its environment, else the transcript). A
# restart (--continue) takes them afresh, so a lane follows the integrator's chat when
# Jake changes its model. From a plain shell with neither set, the session takes Jake's
# defaults. The line this script prints says which were used. VQ_CLAUDE_ARGS adds more
# `claude` arguments after these.
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH"
SESSION=${VQ_TMUX_SESSION:-vqcc}
USAGE="usage: launch.sh <role> <brief.md> | <role> --continue [brief.md|\"note\"] | <role> --say \"message\" | <role> --stop"
ROLE=${1:?$USAGE}
WHAT=${2:?$USAGE}
NOTE=${3:-}

HERE=$(cd "$(dirname "$0")" && pwd)
MAIN=$(dirname "$(git -C "$HERE" rev-parse --path-format=absolute --git-common-dir)")
WT=$MAIN-$ROLE
LOGDIR=$MAIN/runs/$ROLE
TS=$(date +%Y%m%d-%H%M%S)

tmux has-session -t "=$SESSION" 2>/dev/null || { echo "launch: no tmux session '$SESSION' (tmux new -s $SESSION)" >&2; exit 1; }
window_of() { tmux list-windows -t "=$SESSION" -F '#{window_id} #{window_name}' | awk -v r="$1" '$2 == r {print $1; exit}'; }

# A session is alive while `claude` runs under its window's shell.
alive() { pgrep -P "$(tmux display-message -p -t "$1" '#{pane_pid}')" -x claude >/dev/null; }

# The model and effort of the Claude Code session that runs this script, from its
# transcript: "<model> <effort>", with "-" for what it does not say.
caller() {
  local t
  t=$(ls "$HOME"/.claude/projects/*/"${CLAUDE_CODE_SESSION_ID:-none}".jsonl 2>/dev/null | head -n 1 || true)
  [ -n "$t" ] || { echo "- -"; return; }
  "$MAIN/.venv/bin/python" -I - "$t" <<'PY'
import json, sys
model = effort = '-'
with open(sys.argv[1], 'rb') as f:
    for line in f:
        if b'"assistant"' not in line:
            continue
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if not isinstance(d, dict) or d.get('type') != 'assistant' or d.get('isSidechain'):
            continue
        m = (d.get('message') or {}).get('model') or ''
        if m.startswith('claude-'):
            model, effort = m, d.get('effort') or '-'
print(model, effort)
PY
}

WID=$(window_of "$ROLE")
if [ "$WHAT" = "--stop" ]; then
  [ -n "$WID" ] && tmux kill-window -t "$WID"
  exit 0
fi
if [ "$WHAT" = "--say" ]; then
  [ -n "$WID" ] && alive "$WID" || { echo "launch: no live session '$ROLE'" >&2; exit 1; }
  [ -n "$NOTE" ] || { echo "$USAGE" >&2; exit 2; }
  tmux send-keys -t "$WID" -l "$NOTE"
  sleep 0.5
  tmux send-keys -t "$WID" Enter
  exit 0
fi
if [ "$WHAT" != "--continue" ] && [ ! -f "$WHAT" ]; then
  echo "launch: no such brief: $WHAT" >&2; exit 1
fi
if [ -n "$WID" ]; then
  if alive "$WID"; then
    echo "launch: session '$ROLE' is running; stop it first (launch.sh $ROLE --stop)" >&2; exit 1
  fi
  tmux kill-window -t "$WID"   # an ended session's shell: replace it
fi

MODEL=${VQ_MODEL:-}
EFFORT=${VQ_EFFORT:-}
FROM="VQ_MODEL and VQ_EFFORT"
if [ -z "$MODEL" ] || [ -z "$EFFORT" ]; then
  read -r CALLER_MODEL CALLER_EFFORT < <(caller)
  [ -n "${CLAUDE_EFFORT:-}" ] && CALLER_EFFORT=$CLAUDE_EFFORT
  if [ "$CALLER_MODEL$CALLER_EFFORT" = "--" ]; then
    FROM="Jake's defaults: no calling session found"
  else
    FROM="the calling session"
  fi
  [ -z "$MODEL" ] && [ "$CALLER_MODEL" != "-" ] && MODEL=$CALLER_MODEL
  [ -z "$EFFORT" ] && [ "$CALLER_EFFORT" != "-" ] && EFFORT=$CALLER_EFFORT
fi
[[ -z $MODEL || $MODEL =~ ^[][A-Za-z0-9._:-]+$ ]] || { echo "launch: not a model name: $MODEL" >&2; exit 2; }
case "$EFFORT" in
  ""|low|medium|high|xhigh|max) ;;
  *) echo "launch: not an effort level: $EFFORT (low, medium, high, xhigh, max)" >&2; exit 2 ;;
esac
MODEL_ARGS=""
[ -n "$MODEL" ] && MODEL_ARGS="--model '$MODEL'"
[ -n "$EFFORT" ] && MODEL_ARGS="$MODEL_ARGS --effort $EFFORT"

"$HERE/worktree.sh" "$ROLE" --sync >/dev/null
mkdir -p "$LOGDIR"
RUN=$LOGDIR/session-$TS
if [ "$WHAT" = "--continue" ]; then
  if [ -n "$NOTE" ] && [ -f "$NOTE" ]; then
    cp "$NOTE" "$RUN.brief.md"
  else
    printf '%s\n' "${NOTE:-Your session was restarted by the session runner. Check git status and your last steps, then carry on with your brief.}" >"$RUN.brief.md"
  fi
  RESUME="--continue"
else
  cp "$WHAT" "$RUN.brief.md"
  RESUME=""
fi

# The session runs in a systemd scope of its own, so that the kernel killing one of its
# processes for memory does not stop the whole window (the default for a tmux window's
# scope, which on Dec 3 took a lane down with its 18 GB search), and so that what a
# session runs outside the queue cannot take the machine: past VQ_SESSION_MEM (10 GB) the
# largest of its own processes is killed. Queue jobs get scopes of their own (./q).
CAGE=""
if systemd-run --user --scope --quiet --collect -- true 2>/dev/null; then
  CAGE="systemd-run --user --scope --quiet --collect -p OOMPolicy=continue -p MemoryMax=${VQ_SESSION_MEM:-10G} -p MemorySwapMax=2G --"
fi

cat >"$RUN.sh" <<EOF
#!/bin/bash
# Session '$ROLE', started $TS by scripts/session/launch.sh.
# model: ${MODEL:-default}; effort: ${EFFORT:-default}; from: $FROM
cd '$WT'
export PATH="\$HOME/.local/bin:\$PATH" VQ_ROLE='$ROLE'
$CAGE claude --dangerously-skip-permissions $RESUME -n '$ROLE' $MODEL_ARGS ${VQ_CLAUDE_ARGS:-} "\$(cat '$RUN.brief.md')"
status=\$?
echo
echo "[session $ROLE ended with status \$status, \$(date '+%F %T')]"
exec bash
EOF
chmod +x "$RUN.sh"

WID=$(tmux new-window -d -P -F '#{window_id}' -t "=$SESSION:" -n "$ROLE" -c "$WT" "$RUN.sh")
tmux set-option -w -t "$WID" automatic-rename off
tmux set-option -w -t "$WID" allow-rename off 2>/dev/null || true
tmux set-option -w -t "$WID" history-limit 50000 2>/dev/null || true
tmux pipe-pane -t "$WID" "cat >> '$RUN.log'"

# A new folder asks whether it is trusted before the session starts; answer it. The
# worktree is our own repository.
STARTED=0
for _ in $(seq 1 60); do
  sleep 1
  SCREEN=$(tmux capture-pane -p -t "$WID" 2>/dev/null || true)
  if grep -q "^\[session $ROLE ended" <<<"$SCREEN"; then
    echo "launch: session '$ROLE' ended while starting; its window and $RUN.log say why" >&2
    exit 1
  fi
  if grep -qiE 'trust (this|the files in this) folder|do you trust' <<<"$SCREEN"; then
    tmux send-keys -t "$WID" Enter
    sleep 2
    continue
  fi
  if grep -qE 'esc to interrupt' <<<"$SCREEN"; then STARTED=1; break; fi
done
[ "$STARTED" = 1 ] || echo "launch: session '$ROLE' has not started its first turn after 60 s; look at its window" >&2
echo "window $SESSION:$ROLE ($WID), model ${MODEL:-default}, effort ${EFFORT:-default} (from $FROM), log $RUN.log"
