#!/bin/bash
# Run loader_anatomy.py on every loader of one candidate and print one line per loader.
#   docs/dfthcsos/tools/family_anatomy.sh <candidate dir> <R> <B> <C> <work dir>
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
DIR=$1; R=$2; B=$3; C=$4; WORK=$5
mkdir -p "$WORK"
"$ROOT/build/clang-release/vqk" verify dfthcsos "$DIR" --N 76 --R "$R" --B "$B" --C "$C" --shots-per-address 1 --words-out "$WORK/words.npy" > "$WORK/verify.json"
n=$(ls "$DIR"/angle_k_*.kmb | wc -l)
for ((k = 0; k < n; k++)); do
  "$ROOT/build/clang-release/kickmix" kmb2kmx --in "$DIR/angle_k_$k.kmb" --out "$WORK/angle_k_$k.kmx"
  "$ROOT/.venv/bin/python" -I "$ROOT/docs/dfthcsos/tools/loader_anatomy.py" "$WORK/angle_k_$k.kmx" "$WORK/words.npy" "$k" --json > "$WORK/anatomy_$k.json"
done
"$ROOT/.venv/bin/python" -I "$ROOT/docs/dfthcsos/tools/anatomy_table.py" "$WORK"
