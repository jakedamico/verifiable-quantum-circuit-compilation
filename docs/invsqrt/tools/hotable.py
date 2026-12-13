#!/usr/bin/env python3
"""The record's higher-order stage as a table: C for every pattern of DIV2's 19 signs.

    .venv/bin/python -I docs/invsqrt/tools/hotable.py <pubscan-prefix> <out.npy> [first last]

The stage (instructions 5,619 to 6,453 of 19ac00a3612d, the default range) reads only the 18
quotient wires and the sign wire, so it is a function of z1..z19. This tool runs those
instructions bit by bit (CX, X, CCX, HMR; phase gates do not move values) on all 2^19 sign
patterns and writes C = N_reg - 2 P as int32, indexed by the pattern (z_j at bit j - 1).
The public file is the input, through gen_invsqrt_pubscan's <prefix>.ops.tsv; nothing of it
is copied into the repository. imodel.py has what the stage is for.
"""
import sys

import numpy as np

QUOT = [14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0, 31, 25, 29]     # wires of 1 - z2 .. 1 - z19 before the stage
SIGN = 26                                                                 # z1
NREG = [24, 29, 25, 31] + list(range(15)) + [26]                          # N_reg, position 0..19, after the stage
PHASE = {"CZ", "CZ_IF", "Z", "Z_IF", "NEG", "NEG_IF", "Z_POW", "Z_POW_IF", "CCZ", "CCZ_IF", "BIT_INVERT",
         "BIT_INVERT_IF", "PUSH_CONDITION", "POP_CONDITION"}


def read_ops(prefix, first, last):
    ops = []
    for line in open(prefix + ".ops.tsv"):
        if line.startswith("#"):
            continue
        f = line.rstrip("\n").split("\t")
        i = int(f[0])
        if first <= i <= last:
            ops.append((f[1], [int(v) for v in f[2:5] if v != "-"]))
    return ops


def emulate(state, ops):
    """state: {wire: uint8 array}; the values after the instructions (measured wires go to 0)."""
    n = len(next(iter(state.values())))
    zero = np.zeros(n, dtype=np.uint8)
    get = lambda q: state.get(q, zero)  # noqa: E731
    for name, q in ops:
        if name == "CX":
            state[q[1]] = get(q[1]) ^ get(q[0])
        elif name == "X":
            state[q[0]] = get(q[0]) ^ 1
        elif name == "CCX":
            state[q[2]] = get(q[2]) ^ (get(q[0]) & get(q[1]))
        elif name in ("HMR", "R"):
            state[q[0]] = zero
        elif name == "SWAP":
            state[q[0]], state[q[1]] = get(q[1]), get(q[0])
        elif name not in PHASE:
            raise SystemExit(f"{name} is not emulated")
    return state


def main():
    prefix, out = sys.argv[1], sys.argv[2]
    first, last = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (5619, 6453)
    n = 1 << 19
    idx = np.arange(n, dtype=np.int64)
    z = {j: (idx >> (j - 1)) & 1 for j in range(1, 20)}
    state = {q: (1 - z[i + 2]).astype(np.uint8) for i, q in enumerate(QUOT)}
    state[SIGN] = z[1].astype(np.uint8)
    state = emulate(state, read_ops(prefix, first, last))
    used = set(QUOT) | {SIGN} | set(NREG)
    dirty = [q for q, v in state.items() if q not in used and v.any()]
    if dirty:
        raise SystemExit(f"wires outside the register are not clean after the stage: {dirty}")
    nreg = np.zeros(n, dtype=np.int64)
    for p, q in enumerate(NREG):
        nreg += state[q].astype(np.int64) << p
    nreg = np.where(nreg >= (1 << 19), nreg - (1 << 20), nreg)
    P = -(z[1] << 18)
    for j in range(2, 20):
        P = P + ((1 - z[j]) << (19 - j))
    C = nreg - 2 * P
    np.save(out, C.astype(np.int32))
    inner = np.abs(P) <= 261123                      # the quotients the record's inputs reach
    ideal = P.astype(np.float64) ** 2 / 2.0 ** 25 + P.astype(np.float64) ** 3 / 2.0 ** 51
    e = (C - ideal)[inner]
    print(f"wrote {out}: C in [{int(C[inner].min())}, {int(C[inner].max())}] for |P| <= 261,123; "
          f"C - (P^2/2^25 + P^3/2^51) in [{e.min():.3f}, {e.max():.3f}], mean {e.mean():.3f}, rms {np.sqrt((e * e).mean()):.3f}")


if __name__ == "__main__":
    main()
