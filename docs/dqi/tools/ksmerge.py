#!/usr/bin/env python3
"""Merge site files for gen_dqi_replay --ksub: pair sites (kpairs.py, ids `bA+bB`) replace the two
single sites (ksites.py) they cover; the result is sorted by first instruction.

    .venv/bin/python docs/dqi/tools/ksmerge.py <singles.txt> <pairs.txt> > <merged.txt>
"""
import sys


def blocks(path):
    out, cur = [], None
    for line in open(path):
        if line.startswith("site "):
            cur = [line]
            out.append(cur)
        elif cur is not None and line.strip():
            cur.append(line)
    return out


singles, pairs = blocks(sys.argv[1]), blocks(sys.argv[2])
covered = set()
for b in pairs:
    covered.update(b[0].split()[1].split("+"))
kept = [b for b in singles if b[0].split()[1] not in covered]
allb = sorted(kept + pairs, key=lambda b: int(b[0].split()[2]))
for b in allb:
    sys.stdout.write("".join(b))
print(f"{len(kept)} single sites, {len(pairs)} pair sites", file=sys.stderr)
