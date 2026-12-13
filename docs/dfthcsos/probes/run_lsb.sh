#!/bin/bash
cd /home/jake/code/vqcc-dfthcsos
P=".venv/bin/python -I docs/dfthcsos/tools/probe_fit.py"
for d in ge4 ge3 le2 le1; do
  ./q -n 8 -m 5 --name "dfthcsos probe lsb $d" -- $P lsb --depth $d --iters 300 > runs/dfthcsos/probes/lsb_$d.log 2>&1
done
