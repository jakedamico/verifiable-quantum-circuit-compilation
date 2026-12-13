#!/bin/bash
# Fetch chemistry families from the catalogue (manwithacat/vqcc-apache-public-circuits) through
# tools/kfetch, one file per call (the dataset as a whole also holds every DQI file). The number of
# loaders of a family is read from parts/families.csv. Retries with a pause when Kaggle rate-limits.
#   docs/dfthcsos/tools/fetch_family.sh <sha12> [<sha12> ...]
set -u
ROOT=$(cd "$(dirname "$0")/../../.." && pwd)
DS=manwithacat/vqcc-apache-public-circuits
CAT=$ROOT/data/public/_src/dataset/$DS
get() {
  local f=$1 n
  [ -s "$CAT/$f" ] && return 0
  for n in 1 2 3 4 5 6; do
    "$ROOT/tools/kfetch" dataset $DS "$f" >/dev/null 2>"$CAT/../.dfthcsos-fetch.err" && [ -s "$CAT/$f" ] && return 0
    # a 429 or a transient failure: kfetch records nothing on failure, so the next call tries again
    sleep $((n * 20))
  done
  echo "FAILED $f: $(tail -1 "$CAT/../.dfthcsos-fetch.err")"; return 1
}
for fam in "$@"; do
  n=$(awk -F, -v f="$fam" '$1==f {print $0}' "$CAT/parts/families.csv" | grep -o 'k[0-9][0-9]-' | sort -u | wc -l)
  [ "$n" -gt 0 ] || { echo "$fam: not in families.csv"; continue; }
  ok=1
  get "circuits/chemistry/$fam/submission.npz" || ok=0
  for ((k = 0; k < n; k++)); do get "circuits/chemistry/$fam/angle_k_$k.kmb" || ok=0; done
  echo "$fam loaders=$n ok=$ok $(date +%T)"
done
