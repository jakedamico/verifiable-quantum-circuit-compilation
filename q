#!/bin/bash
# The shared CPU queue (tools/cpuq.py): ./q [-n THREADS] [-m GB] -- <command>, ./q status,
# ./q lab on|off. `./q --help` has the details. Every worktree runs the main checkout's
# copy, so all sessions queue by the same rule whatever their branch holds.
ROOT=$(cd "$(dirname "$0")" && pwd)
MAIN=$(git -C "$ROOT" rev-parse --path-format=absolute --git-common-dir 2>/dev/null | xargs -r dirname)
[ -n "$MAIN" ] && [ -f "$MAIN/tools/cpuq.py" ] && [ -x "$MAIN/.venv/bin/python" ] || MAIN=$ROOT
exec "$MAIN/.venv/bin/python" "$MAIN/tools/cpuq.py" "$@"
