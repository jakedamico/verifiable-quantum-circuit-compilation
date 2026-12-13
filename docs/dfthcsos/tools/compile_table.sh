#!/bin/bash
# compile_table.sh <words.npy> <out_dir> [J] [brot] [jobs]
#
# Every loader of a word table through gen_dfthcsos_compile, one process per loader, `jobs` at a
# time (default: every core), then the pass total. The dfthcsos2 lane's; made for the Dell
# (tools/dell run), where a table's loaders compile in parallel. Settings go through the
# environment (VQ_E38_SEEDS, VQ_E38_EARLY, ...: gen/dfthcsos/compile.cc). Writes <out_dir>/angle_k_*
# and <out_dir>/json/k<k>.json; prove the directory with gen_dfthcsos_prove afterwards.
# COMPILE_ARGS (environment) is passed to every compile, e.g. COMPILE_ARGS="--no-wires".
set -euo pipefail
words=$1
out=$2
J=${3:-5}
brot=${4:-7}
jobs=${5:-$(nproc)}
bin=build/clang-release/gen_dfthcsos_compile
K=$(.venv/bin/python -I -c "import numpy as np; print(-(-np.load('$words').shape[1] // $J))")
mkdir -p "$out/json"
start=$(date +%s)
seq 0 $((K - 1)) | xargs -P "$jobs" -I{} sh -c "$bin '$words' '$out' --J $J --brot $brot --k {} ${COMPILE_ARGS:-} > '$out/json/k{}.json' 2> '$out/json/k{}.err' || echo 'loader {} failed' >&2"
.venv/bin/python -I -c "
import json
tot = 0
for k in range($K):
    r = json.load(open('$out/json/k%d.json' % k))['by_loader'][0]
    tot += r['toffoli']
    print(k, r['engine'], r['toffoli'], r.get('engine47', {}).get('toffoli'), r.get('engine38', {}).get('toffoli'))
print('pass', tot)"
echo "compile_table: $K loaders in $(( $(date +%s) - start )) s"
