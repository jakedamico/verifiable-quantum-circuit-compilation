#!/bin/bash
# Runs an official verifier script, unchanged, against one kickmix build.
# Usage: scripts/verify_official.sh <kaggle|gcc|clang> <invsqrt|dqi|dfthcsos> <submission path> [verifier args...]
#   kaggle  the competition's own kickmix.so (data/kickmix): the reference
#   gcc     our build, build/gcc-release/py
#   clang   our build, build/clang-release/py
# Prints the verifier's JSON, then the wall time on stderr.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
BUILD=${1:?build}; TASK=${2:?task}; SUB=$(realpath "${3:?submission path}"); shift 3
case "$BUILD" in
  kaggle) KM=$ROOT/data/kickmix ;;
  gcc|clang) KM=$ROOT/build/$BUILD-release/py ;;
  *) echo "build must be kaggle, gcc or clang" >&2; exit 2 ;;
esac
case "$TASK" in
  invsqrt) SCRIPT=invsqrt/verify_submission_invsqrt.py ;;
  dqi) SCRIPT=dqi/verify_submission_dqi.py ;;
  dfthcsos) SCRIPT=dfthcsos/verify.py ;;
  *) echo "task must be invsqrt, dqi or dfthcsos" >&2; exit 2 ;;
esac
cd "$ROOT/data/verifiers"
PYTHONPATH="$KM:$ROOT/data/verifiers" /usr/bin/time -f "[$BUILD $TASK] %es wall, %MKB peak" \
  "$ROOT/.venv/bin/python" "$SCRIPT" "$SUB" "$@"
