#!/bin/bash
# xag_decide.sh <target> <K> <seconds per instance> [extra xag_sat options]
# Decides "a circuit with K ANDs exists" over every first-gate orbit: SAT at the first rep that
# is SAT, UNSAT only if every rep ran and is UNSAT, else UNDECIDED (an error is UNDECIDED).
# One JSON line per rep, then a summary. Run it through the queue:
#   ./q [--long] -n 1 -m 1 -- docs/dqi/tools/xag_decide.sh ...
t=$1; K=$2; secs=$3; shift 3
X="python3 $(dirname "$0")/xag_sat.py"
nrep=$($X "$t" 0 --orbits | python3 -c 'import json,sys; print(json.load(sys.stdin)["first_gate_orbits"])')
if ! [[ "$nrep" =~ ^[0-9]+$ ]] || [ "$nrep" -lt 1 ]; then
  echo "{\"target\": \"$t\", \"K\": $K, \"verdict\": \"ERROR\", \"why\": \"no orbit list\"}"
  exit 1
fi
sat=0; unknown=0; ran=0
for ((r = 0; r < nrep; r++)); do
  line=$(timeout $((secs + 30)) $X "$t" "$K" --rep $r --timeout "$secs" "$@")
  echo "$line"
  ran=$((ran + 1))
  case "$line" in
    *'"result": "SAT"'*) sat=1; break ;;
    *'"result": "UNSAT"'*) ;;
    *) unknown=$((unknown + 1)) ;;
  esac
done
if [ $sat = 1 ]; then v=SAT; elif [ $unknown = 0 ] && [ $ran = $nrep ]; then v=UNSAT; else v=UNDECIDED; fi
echo "{\"target\": \"$t\", \"K\": $K, \"reps\": $nrep, \"ran\": $ran, \"verdict\": \"$v\", \"undecided_reps\": $unknown}"
