#!/usr/bin/env python3
"""Which of MAIN's early signs are functions of the divisor and one later sign, on every x.

    .venv/bin/python -I docs/invsqrt/tools/earlydigits.py <ho-table.npy> [<out.tsv>]

N = 2^27 + N_reg with |N_reg| < 2^19, so the first quotient digits of N / d are those of
2^27 / d and feel N_reg only through one later sign. For every sign y_j (j = 3..12) and every
later sign y_m this prints whether y_j is a function of (Q0..Q6, y_m) on all 3,133,437 inputs
x >= 16, and how many of the 256 patterns occur. With <out.tsv> the truth tables of the
functions that exist are written: one line per (j, m, pattern): the pattern as Q6..Q0 then
y_m, and y_j ("-" where the pattern never occurs: a free entry for a synthesis).
A sign that is such a function need not be held on a wire: it can be measured away after
its row and rebuilt at END (headroom.md 1.6 found this for y6 and y7 in the record's wires).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imodel  # noqa: E402
from wordlib import MAX_X  # noqa: E402


def main():
    ho = np.load(sys.argv[1]).astype(np.int64)
    out = open(sys.argv[2], "w") if len(sys.argv) > 2 else None
    x = np.arange(16, MAX_X + 1, dtype=np.int64)
    W, v = imodel.record_word(x, ho)
    y, Q = v["y"], v["Q"] - 128
    if out:
        out.write("#j\tm\tQ6..Q0\ty_m\ty_j\n")
    for j in range(3, 13):
        found = []
        for m in range(j + 1, 16):
            key = (Q << 1) | y[m]
            ones = np.bincount(key, weights=y[j], minlength=256)
            tot = np.bincount(key, minlength=256)
            if ((ones == 0) | (ones == tot)).all():
                found.append((m, int((tot > 0).sum())))
                if out:
                    for p in range(256):
                        val = "-" if tot[p] == 0 else str(int(ones[p] > 0))
                        out.write(f"{j}\t{m}\t{p >> 1:07b}\t{p & 1}\t{val}\n")
        alone = np.bincount(Q, weights=y[j], minlength=128)
        tq = np.bincount(Q, minlength=128)
        by_q = bool(((alone == 0) | (alone == tq)).all())
        print(f"y{j}: " + ("a function of the divisor alone; " if by_q else "") +
              ("a function of (divisor, y_m) for m = " + ", ".join(f"{m} ({n} patterns occur)" for m, n in found)
               if found else "not a function of the divisor and one later sign"))


if __name__ == "__main__":
    main()
