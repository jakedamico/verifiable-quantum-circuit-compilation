#!/bin/bash
# Scan every public candidate with gen_invsqrt_pubscan (8 steps of 2,048 inputs) and write
# one summary line each to docs/invsqrt/public_structure.jsonl. Single thread, about a minute.
# The scans go to runs/invsqrt/pubscan/s8/ and are kept only for the hashes named on the
# command line; the 32-step scans behind the phase tables (runs/invsqrt/pubscan/<sha12>.*)
# are made by hand and are not touched.
cd "$(dirname "$0")/../../.."
D=runs/invsqrt/pubscan/s8
mkdir -p $D
: > docs/invsqrt/public_structure.jsonl
for f in data/public/invsqrt/*.kmb data/public/invsqrt/*.kmx; do
  [ -e "$f" ] || continue
  s=$(basename "$f"); s=${s%.*}
  build/clang-release/gen_invsqrt_pubscan "$f" $D/$s --steps 8 >/dev/null || { echo "scan failed: $s" >&2; continue; }
  .venv/bin/python -I docs/invsqrt/tools/phases.py summary $D/$s >> docs/invsqrt/public_structure.jsonl
  case " $* " in *" $s "*) ;; *) rm -f $D/$s.state.bin $D/$s.ops.tsv $D/$s.x.tsv ;; esac
done
wc -l docs/invsqrt/public_structure.jsonl
