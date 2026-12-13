#!/usr/bin/env python3
"""Where a single input makes a product kernel degenerate.

    .venv/bin/python docs/dqi/tools/events.py <bursts.tsv> <events dir>...

Each <events dir> is `gen_dqi_tofsig --events --input <repro.json>`: one input on 2,048
measurement-outcome streams, a flag byte per Toffoli. For every burst of regions.py this counts
the Toffolis whose two controls are both 0 on every stream, those with one control 0, and those
with a control that differs between streams (a value that depends on measurement outcomes: in a
circuit that is right for this input no control ever does). It prints, per input:

  - the first burst with an outcome-dependent control (where a failure has become a value error),
  - the bursts of at least 9 Toffolis in which every Toffoli has both controls 0: both operands of
    a product are zero. One operand of GF(2^12) is zero once in 4,096; both operands of a product,
    or the two halves of an element of GF(2^24), once in 16.7 million.
"""
import csv
import sys

import numpy as np

EV = np.dtype([("k", "<u8"), ("f", "u1")])


def main():
    rows = list(csv.DictReader(open(sys.argv[1]), delimiter="\t"))
    i0 = np.array([int(r["i0"]) for r in rows])
    n = np.array([int(r["n"]) for r in rows])
    for d in sys.argv[2:]:
        ev = np.fromfile(d.rstrip("/") + "/events.bin", dtype=EV)
        f = ev["f"]
        a0, a1, b0, b1, dead = f & 1, (f >> 1) & 1, (f >> 2) & 1, (f >> 3) & 1, (f >> 4) & 1
        both0 = (a0 & b0).astype(np.int64)
        one0 = ((a0 | b0) & ~(a0 & b0) & 1).astype(np.int64)
        mixed = (((a0 | a1) == 0) | ((b0 | b1) == 0)).astype(np.int64)
        cs = lambda x: np.concatenate([[0], np.cumsum(x)])
        cb, co, cm = cs(both0), cs(one0), cs(mixed)
        nb = cb[i0 + n] - cb[i0]
        no = co[i0 + n] - co[i0]
        nm = cm[i0 + n] - cm[i0]
        first_mixed = next((j for j in range(len(rows)) if nm[j] and rows[j]["phase"] != "I"), None)
        allzero = [j for j in range(len(rows)) if n[j] >= 9 and nb[j] == n[j] and rows[j]["phase"] != "I"]
        halfzero = sum(1 for j in range(len(rows)) if n[j] == 42 and nb[j] + no[j] == n[j] and rows[j]["phase"] != "I")
        name = d.rstrip("/").split("/")[-1]
        print(f"{name}: Toffolis with an outcome-dependent control {int(mixed.sum())}; "
              f"42-Toffoli products with a zero operand {halfzero}")
        if first_mixed is not None:
            r = rows[first_mixed]
            print(f"    first outcome-dependent control: phase {r['phase']}, instruction {r['k0']}, burst of {r['n']} ({r['dimU']}x{r['dimV']})")
        before = [j for j in allzero if first_mixed is None or j < first_mixed]
        for j in before[:12]:
            r = rows[j]
            print(f"    both operands zero: phase {r['phase']}, instruction {r['k0']}, burst of {r['n']} ({r['dimU']}x{r['dimV']})")
        if len(before) > 12:
            print(f"    ... {len(before) - 12} more before the first outcome-dependent control")
        print(f"    all-zero bursts in all: {len(allzero)}")


if __name__ == "__main__":
    main()
