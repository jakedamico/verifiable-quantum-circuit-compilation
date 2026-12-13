#!/usr/bin/env python3
"""Workspace qubits whose value only feeds phases: where a repay could run under its measured bit.

    build/clang-release/gen_dqi_dump <kmb> <k0> <count> --quantum | \
        .venv/bin/python docs/dqi/tools/ret_phaseanc.py <life.tsv> <k0> <k1> [--tof <sig dir>]

For every stretch of life.tsv (gen_dqi_tofsig: a workspace qubit nonzero from 'born' to 'died')
inside [k0, k1), the instructions that touch the qubit are sorted into: writes to it (CX, CCX, X
with it as target), phase uses (CZ, CCZ, Z with it as an operand), value uses (it controls a
CX or CCX onto another qubit, or is swapped), and its end. A stretch with no value use is a phase
ancilla: everything computed into it serves a phase. If its phase uses are all under one classical
condition and its writes are not, the writes (Toffolis) could run under that condition too: the
saving is the Toffolis times the fraction of shots in which the condition is false.

Prints a summary and the candidate stretches. Reads text; writes nothing.
"""
import collections
import re
import sys

LINE = re.compile(r"^(\d+)\s+(\S+)\s+(.*?)(?:\s+if\s+(!?b\d+))?$")


def main():
    life, k0, k1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    stretches = collections.defaultdict(list)       # qubit -> [(born, died, born_by, died_by)]
    with open(life) as f:
        next(f)
        for line in f:
            q, b, bb, d, db = line.rstrip("\n").split("\t")
            b = int(b)
            d = int(d) if d.isdigit() else 1 << 62
            if k0 <= b < k1:
                stretches[int(q)].append((b, d, bb, db))
    for q in stretches:
        stretches[q].sort()
    ev = collections.defaultdict(list)               # (q, born) -> events
    starts = {q: [s[0] for s in v] for q, v in stretches.items()}
    import bisect

    def stretch_of(q, k):
        v = stretches.get(q)
        if not v:
            return None
        i = bisect.bisect_right(starts[q], k) - 1
        if i >= 0 and v[i][0] <= k <= v[i][1]:
            return v[i]
        return None

    for line in sys.stdin:
        m = LINE.match(line.strip())
        if not m:
            continue
        k = int(m.group(1))
        if k < k0 or k >= k1:
            continue
        op, rest, cond = m.group(2), m.group(3), m.group(4)
        qs = [int(x[1:]) for x in rest.split() if x.startswith("q")]
        if not qs:
            continue
        base = op.replace("_IF", "")
        for pos, q in enumerate(qs):
            s = stretch_of(q, k)
            if s is None:
                continue
            if base in ("CZ", "CCZ", "Z"):
                kind = "phase"
            elif base in ("CX", "CCX", "X") and pos == len(qs) - 1:
                kind = "write"
            elif base in ("HMR", "MR", "R", "M"):
                kind = "end"
            elif base in ("CX", "CCX"):
                kind = "value"
            elif base in ("SWAP", "CSWAP"):
                kind = "swap"
            else:
                kind = "other:" + base
            ev[(q, s[0])].append((k, base, kind, cond, len(qs) == 3 and base == "CCX"))
    tally = collections.Counter()
    cand = []
    for (q, born), es in ev.items():
        kinds = collections.Counter(e[2] for e in es)
        tof_w = sum(1 for e in es if e[2] == "write" and e[4])
        if kinds["value"] or kinds["swap"] or any(k.startswith("other") for k in kinds):
            tally["value-carrying stretches"] += 1
            continue
        if not kinds["phase"]:
            tally["no phase use"] += 1
            continue
        conds = {e[3] for e in es if e[2] == "phase"}
        wconds = {e[3] for e in es if e[2] == "write" and e[4]}
        tally["phase ancillas"] += 1
        tally["phase ancilla Toffolis (writes)"] += tof_w
        if len(conds) == 1 and None not in conds and tof_w and None in wconds:
            tally["candidates"] += 1
            tally["candidate Toffolis"] += tof_w
            cand.append((born, q, tof_w, conds.pop(), kinds))
    for k, v in tally.items():
        print(f"{k:40s} {v}")
    for c in sorted(cand)[:200]:
        print("cand", c[0], f"q{c[1]}", c[2], c[3], dict(c[4]))


if __name__ == "__main__":
    main()
