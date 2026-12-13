#!/bin/bash
# point_emit.sh <words.npy> <dead.npy (bool or int64)> <k> <P1,P2> <out_dir> [tails] [seeds "a,b;c,d;e,f" for the 4-feature point]
#                [seeds for the 3-feature point]
#
# One loader of a table emitted with stage A and the point stage (lane dfthcsos2): compile #1 (--stage-a on loader k
# only, the placeholder, --stage-a-dump) gives the compiler's own cover and the words it writes; point_ours.py turns
# each special point into an instance (the compiler's free-cell rule, tails shared by both points), the first point
# with 4 mixed features and the second with 3 (7 in all, the 82-ancilla budget), solved by gen_dfthcsos_point_stage
# and checked by point_check_ours.py; point_save.py writes the points file; compile #2 (--points) rebuilds the same
# cover and emits the loader with the point stage; gen_dfthcsos_prove proves the whole family against the words it
# writes. Heavy steps go through ./q (run this from the worktree). Prints loader k's Toffolis and qubits at the end.
set -euo pipefail
words=$1; dead=$2; k=$3; P=$4; out=$5; tails=${6:-9}
seeds4=${7:-}; seeds3=${8:-}
bin=build/clang-release
py=".venv/bin/python -I"
T=docs/dfthcsos/tools
mkdir -p "$out/run1/dump" "$out/run2" "$out/inst"
$py -c "import numpy as np; np.save('$out/dead_i64.npy', np.load('$dead').astype(np.int64))"
common="--engine 47 --dead $out/dead_i64.npy --stage-a $P --stage-a-k $k --stage-a-seeds 1"
echo "== compile #1: stage A on loader $k, the placeholder at the points"
if [ -s "$out/run1/compile.json" ] && [ -f "$out/run1/words_written.npy" ]; then
    echo "(compile #1 already done: kept)"
else
    ./q --long -n 1 -m 3 -- $bin/gen_dfthcsos_compile "$words" "$out/run1" $common --stage-a-dump "$out/run1/dump" > "$out/run1/compile.json" 2> "$out/run1/compile.err"
fi
cover="$out/run1/dump/stagea_k$k.json"
ww="$out/run1/words_written.npy"
$py -c "
import json; j = json.load(open('$out/run1/compile.json'))
r = [x for x in j['by_loader'] if x['k'] == $k][0]; e = r['engine47']
print('loader $k with the placeholder:', r['toffoli'], 'Toffolis; cache', e['cache_products'], '; wires in the low basis', e['wires_in_low_basis'], '; stage A', e.get('stage_a_blocks'), '; placeholder', e.get('stage_a_point_products'))"
for ci in 0 1; do
    $py $T/point_ours.py "$ww" "$dead" $k $P $ci "$cover" - "$out/inst/c$ci.txt" --tails $tails --written
done
echo "== the point stage: point 0 with 4 mixed features, point 1 with 3"
s4=(); [ -n "$seeds4" ] && s4=(--seeds "$seeds4")
s3=(); [ -n "$seeds3" ] && s3=(--seeds "$seeds3")
./q -n 4 -m 1 -- $bin/gen_dfthcsos_point_stage "$out/inst/c0.txt" --threads 4 --list-size 3 --triples 20000 --attempts 400000 \
    --x-groups 4 --x-attempts 1000000 "${s4[@]}" --out "$out/inst/s0.txt" | grep -E "SOLVED|not solved"
./q -n 4 -m 1 -- $bin/gen_dfthcsos_point_stage "$out/inst/c1.txt" --labels 3 --threads 4 --group 19,19,19 --deep 20000 \
    --list-size 4 --triples 40 --attempts 400000 "${s3[@]}" --out "$out/inst/s1.txt" | grep -E "SOLVED|not solved"
for ci in 0 1; do
    $py $T/point_check_ours.py "$ww" "$dead" "$cover" "$out/inst/c$ci.json" "$out/inst/s$ci.txt" --written
done
$py $T/point_save.py "$ww" "$dead" "$cover" "$out/inst/c0.json" "$out/inst/s0.txt" "$out/inst/c1.json" "$out/inst/s1.txt" "$out/loader$k.points" --written
echo "== compile #2: the same cover, the point stage from the points file"
./q --long -n 1 -m 3 -- $bin/gen_dfthcsos_compile "$words" "$out/run2" $common --points "$out/loader$k.points" > "$out/run2/compile.json" 2> "$out/run2/compile.err"
A=$($py -c "import numpy as np; print(np.load('$words').shape[0])")
echo "== proof"
./q -n 2 -m 4 -- $bin/gen_dfthcsos_prove "$out/run2" --addresses $A --words "$out/run2/words_written.npy" > "$out/run2/prove.json"
$py -c "
import json; j = json.load(open('$out/run2/compile.json')); p = json.load(open('$out/run2/prove.json'))
r = [x for x in j['by_loader'] if x['k'] == $k][0]; e = r['engine47']
print('loader $k emitted:', r['toffoli'], 'Toffolis (cache', e['cache_products'], '+ output', e['output_products'], '); stage A', e.get('stage_a_blocks'),
      '; point-stage products (tails)', e.get('stage_a_point_products'), '; qubits', 11 + 35 + e['cache_products'], '; sha', r['sha256'][:12])
print('prove:', p.get('status'), '; words equal to words_written:', p.get('words_equal'), '; measurements proven', p.get('measurements_proven'))"
