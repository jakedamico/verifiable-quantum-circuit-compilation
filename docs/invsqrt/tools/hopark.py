#!/usr/bin/env python3
"""A higher-order table with one bit of the forward pass's history parked in it.

    .venv/bin/python -I docs/invsqrt/tools/hopark.py <table.npy | ideal> <out.npy> [--low-bits 12]

Takes a table C(z) for the higher-order block (hotable.py's for the record, or `ideal`)
and writes the table in which N_reg's lowest bit is not C's lowest bit but k: 1 if adding
C to the low 12 bits of 2P carries (or borrows) out of them, else 0. That carry is the
bit the block's undo cannot get back without recomputing (lane-invsqrt.md, Dec 3); the
record keeps an exponent flag on the same wire. Score the result with the model lane's
`hoscore.py <scan-prefix> <out.npy>`: on the record's table no angles pass (LP
-27,313,932 units); on the ideal table the margin is 2.04 times the record's.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imodel  # noqa: E402


def pattern_P():
    idx = np.arange(1 << 19, dtype=np.int64)
    P = -((idx & 1) << 18)
    for j in range(2, 20):
        P = P + ((1 - ((idx >> (j - 1)) & 1)) << (19 - j))
    return P


def main():
    src, out = sys.argv[1], sys.argv[2]
    bits = int(sys.argv[sys.argv.index("--low-bits") + 1]) if "--low-bits" in sys.argv else 12
    C = imodel.ho_ideal(0) if src == "ideal" else np.load(src).astype(np.int64)
    P = pattern_P()
    N = 2 * P + C
    low = (2 * P) & ((1 << bits) - 1)
    k = (low + C) >> bits                      # floor: -1, 0 or 1
    flag = (k != 0).astype(np.int64)
    parked = (N & ~np.int64(1)) + flag - 2 * P
    np.save(out, parked)
    print(f"wrote {out}: the carry is set on {int(flag.sum())} of {len(flag)} patterns "
          f"({int((k < 0).sum())} of them a borrow); C' - C in [{int((parked - C).min())}, {int((parked - C).max())}]")


if __name__ == "__main__":
    main()
