#!/bin/bash
cd /home/jake/code/vqcc-dfthcsos
P=".venv/bin/python -I docs/dfthcsos/tools/probe_fit.py"
./q -n 6 -m 5 --name "dfthcsos probe signed base" -- $P base --signed --iters 300 > runs/dfthcsos/probes/signed_base.log 2>&1
./q -n 6 -m 5 --name "dfthcsos probe signed C40" -- $P dropC 40 --signed --iters 300 > runs/dfthcsos/probes/signed_dropC40.log 2>&1
