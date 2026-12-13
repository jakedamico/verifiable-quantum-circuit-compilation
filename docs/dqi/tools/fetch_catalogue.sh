#!/bin/bash
# Fetch DQI circuits from the catalogue (manwithacat/vqcc-apache-public-circuits) by sha12,
# through tools/kfetch, check each against the manifest's SHA-256, and link it into
# data/public/dqi/<sha12>.kmb (a hard link to the shared-cache copy, made read-only).
#   docs/dqi/tools/fetch_catalogue.sh <sha12>...
# Downloaded files are data: nothing here executes them.
set -uo pipefail
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
cd "$ROOT"
DS=manwithacat/vqcc-apache-public-circuits
SRC=data/public/_src/dataset/$DS
mkdir -p data/public/dqi
for s in "$@"; do
  dst=data/public/dqi/$s.kmb
  if [ -f "$dst" ]; then echo "$s present"; continue; fi
  want=$(grep -m1 "^dqi,[0-9a-f]*,$s," "$SRC/manifest.csv" | cut -d, -f2)
  [ -n "$want" ] || { echo "$s NOT IN MANIFEST"; continue; }
  ok=0
  for try in 1 2 3 4 5; do
    if tools/kfetch dataset $DS circuits/dqi/$s.kmb >/dev/null 2>"/tmp/kfetch_$s.err"; then ok=1; break; fi
    echo "$s: fetch failed (try $try): $(tail -1 /tmp/kfetch_$s.err)"; sleep $((30 * try))
  done
  [ $ok = 1 ] || { echo "$s FETCH FAILED"; continue; }
  f=$SRC/circuits/dqi/$s.kmb
  [ -f "$f" ] || { z=$(ls "$SRC"/circuits/dqi/$s.kmb.zip.d/* 2>/dev/null | head -1); [ -n "$z" ] && f=$z; }
  [ -f "$f" ] || { echo "$s: no file after fetch"; continue; }
  got=$(sha256sum "$f" | cut -d' ' -f1)
  if [ "$got" != "$want" ]; then echo "$s SHA MISMATCH got $got want $want"; continue; fi
  ln "$f" "$dst" 2>/dev/null || cp "$f" "$dst"
  chmod a-w "$dst"
  echo "$s ok $(stat -c %s "$dst") bytes"
  sleep 2
done
