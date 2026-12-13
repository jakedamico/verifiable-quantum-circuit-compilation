#!/bin/bash
# The feasibility probes of headroom.md section 3 (each one a short job in the shared queue).
cd /home/jake/code/vqcc-dfthcsos
P=".venv/bin/python -I docs/dfthcsos/tools/probe_fit.py"
run() { name=$1; shift; ./q -n 8 -m 5 --name "dfthcsos probe $name" -- $P "$@" > runs/dfthcsos/probes/$name.log 2>&1; }
run base_joint   base      --iters 400 --joint 150 --seconds 240 &
run split2_joint split 2   --iters 400 --joint 150 --seconds 240 &
wait
run dropB111     dropB 111 --iters 400 --joint 150 --seconds 240 &
run bits6        bits 6    --iters 400 --joint 150 --seconds 240 &
wait
run dropB95      dropB 95  --iters 400 --joint 150 --seconds 240 &
run split3_joint split 3   --iters 400 --joint 150 --seconds 240 &
wait
run dropC40      dropC 40  --iters 400 --joint 150 --seconds 240 &
run split4_joint split 4   --iters 400 --joint 150 --seconds 240 &
wait
echo done > runs/dfthcsos/probes/ALL_DONE
