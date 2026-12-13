#!/bin/bash
# The simulator benchmark behind bench/README.md, on both compilers:
# every width on one core, then N processes at once at one width.
# Usage: scripts/bench_compilers.sh [shots] [procs] [parallel-width]
set -euo pipefail
cd "$(dirname "$0")/.."
SHOTS=${1:-4194304}
PROCS=${2:-16}
PWIDTH=${3:-x4}
C=vendor/qualtran/kickmix/testdata/big_circuit.kmb
for c in gcc clang; do
  [ -x build/$c-release/spinwide ] || continue
  echo "== $c, one core, $SHOTS shots"
  build/$c-release/spinwide $C "$SHOTS"
  echo "== $c, $PROCS processes at once, wide $PWIDTH"
  for i in $(seq "$PROCS"); do build/$c-release/spinwide $C "$SHOTS" "wide $PWIDTH" & done | awk '{ for (i = 1; i <= NF; i++) if ($i == "Gops/s") { s += $(i-1); n++ } } END { if (n) printf "   %d processes, %.0f Gops/s in total (%.0f each)\n", n, s, s / n; else print "   no results" }'
  wait
done
