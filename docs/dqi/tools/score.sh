#!/bin/bash
# Score one public DQI file with our own tools, through the CPU queue.
#   docs/dqi/tools/score.sh <sha12>      -> runs/dqi/public/<sha12>/{cost,verify}.json
# cost: counts as written. verify: 102,400 shots of our draw (rung 1), default salt.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
cd "$ROOT"
s=$1
f=data/public/dqi/$s.kmb
o=runs/dqi/public/$s
mkdir -p "$o"
[ -s "$o/cost.json" ] || ./q -n 2 -m 3 --name "dqi cost $s" -- build/clang-release/vqk cost "$f" > "$o/cost.json"
[ -s "$o/verify.json" ] || { ./q -m 3 --name "dqi verify $s" -- build/clang-release/vqk verify dqi "$f" > "$o/verify.json" || true; }
.venv/bin/python -I - "$o" <<'PY'
import json, sys
o = sys.argv[1]
c = json.load(open(o + '/cost.json')); v = json.load(open(o + '/verify.json'))
keys = ['status', 'score', 'num_qubits', 'toffoli_count', 'max_toffoli_count', 'verified_shots', 'value_errors', 'phase_errors', 'repetition_factor', 'num_ops', 'num_bits']
d = {k: v.get(k) for k in keys if k in v} or v
if 'score' in d: d['ratio'] = round(24439463583672.93 / d['score'], 4)
print(c['circuit_sha256'][:12], d)
PY
