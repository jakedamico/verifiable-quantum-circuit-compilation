#!/usr/bin/env python3
"""A second fold of k, priced on every x with the model lane's integer model: one more bit
of k carried in an arithmetic register instead of on a wire of its own.

    ./q -n 2 -m 5 -- .venv/bin/python -I docs/invsqrt/tools/kfold.py <wordscan-prefix> <ho-table.npy> [variant ...]
    ./q -n 1 -m 4 -- .venv/bin/python -I docs/invsqrt/tools/kfold.py dump <wordscan-prefix> <ho-table.npy> <variant> <out.bin>

The base already folds [k >= 8] into DIV2's dividend (its lowest bit) and [k = 9] into
N's lowest wire, and keeps q28 = [k >= 4], q32, q33 (k's low bits for k < 8, both 1 for
k >= 8) on three wires. A variant folds one more flag F (here [k >= 4], the bit on q28) into
a register and drops its wire over the divisions; END would have to separate F again from
the state it finds. Variants:

    base        the record (no second fold): checks the model reproduces the margin
    n0          N_reg's lowest wire ^= F (MAIN's dividend, where [k = 9] already rides)
    n1          N_reg's position 1 ^= F
    d2          DIV2's dividend lowest bit ^= F (where [k >= 8] rides); the record's HO block
                is only defined on its own DIV2 patterns, so this one uses the ideal table
                and is compared with the ideal table's own base (base-ideal)

For each: (1) precision: the LP over every x with the angles re-solved (wordlib.solve_angles),
the margin against the record's 58,803,292 units and its rotation charge; (2) separability:
on every x, is F a function of what END finds (Q, MAIN's signs y3..y27, its remainder, the two
k wires left, [k >= 8] as the base codes it), counted as the x whose state also occurs with
the other value of F. If (2) is not 0, no END can separate the fold, at any price.
Peak memory is printed at the end.
"""
import os
import resource
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imodel  # noqa: E402
from wordlib import MAX_X, UNIT, Word, solve_angles  # noqa: E402

RECORD = 58803292.0


def charge(m, nrot=33):
    return nrot * (0.56 * np.log2(nrot / (np.pi * m * UNIT)) + 5.3) / 4


def run(x, ho, variant, F):
    k, n, Q, delta = imodel.norm_root(x)
    s, _ = imodel.div1(Q, delta)
    D = imodel.div2_dividend(s, k)
    if variant == "d2":
        D = imodel._wrap(D ^ F, 18)
    z, _ = imodel.div2(Q, D)
    pat, P = imodel.quotient(z)
    Nreg = imodel.n_reg(P, ho[pat], k)
    if variant == "n0":
        Nreg = imodel._wrap(Nreg ^ F, 20)
    if variant == "n1":
        Nreg = imodel._wrap(Nreg ^ (F << 1), 20)
    y, V = imodel.main_div(Q, Nreg)
    return k, Q, y, V, imodel.end_word(k, y)


def separable(F, Q, y, V, k):
    """The number of x whose END-visible state also occurs with the other value of F."""
    code = np.where(k >= 8, 3, k & 3)                       # q32, q33 as the base codes them
    key = np.zeros(len(F), dtype=np.uint64)
    h = np.zeros(len(F), dtype=np.uint64)
    parts = [Q, V, code, (k >= 8).astype(np.int64)] + [y[j] for j in sorted(y) if j >= 3]
    for p in parts:                                         # a 64-bit hash of the state, two ways
        key = key * np.uint64(1000003) + (p.astype(np.int64) & 0xFFFFFFFF).astype(np.uint64)
        h = (h ^ (p.astype(np.int64) & 0xFFFFFFFF).astype(np.uint64)) * np.uint64(0x100000001B3)
    order = np.lexsort((F, h, key))
    ks, hs, fs = key[order], h[order], F[order]
    same = (ks[1:] == ks[:-1]) & (hs[1:] == hs[:-1])
    clash = same & (fs[1:] != fs[:-1])
    bad = np.zeros(len(F), dtype=bool)
    bad[1:] |= clash
    bad[:-1] |= clash
    return int(bad.sum())


def main():
    if sys.argv[1] == "dump":
        _, _, prefix, table, variant, out = sys.argv
        x = np.arange(1, MAX_X + 1, dtype=np.int64)
        k0, *_ = imodel.norm_root(x)
        ho = imodel.ho_ideal(0) if variant == "d2" else np.load(table).astype(np.int64)
        dump(out, x, ho, variant, (k0 >= 4).astype(np.int64))
        return
    prefix, table = sys.argv[1], sys.argv[2]
    variants = sys.argv[3:] or ["base", "n0", "n1"]
    rec = np.load(table).astype(np.int64)
    ideal = imodel.ho_ideal(0)
    wd = Word(prefix)
    x = np.arange(1, MAX_X + 1, dtype=np.int64)
    k0, *_ = imodel.norm_root(x)
    F = (k0 >= 4).astype(np.int64)
    print(f"F = [k >= 4]: 1 on {int(F.sum())} x")
    print("variant\tLP margin, units\tx the record\tcharge\tx where END cannot tell F")
    for v in variants:
        ho = ideal if v in ("d2", "base-ideal") else rec
        k, Q, y, V, W = run(x, ho, "base" if v == "base-ideal" else v, F)
        m, _, _, _ = solve_angles(Word.from_model(wd, W), verbose=False)
        sep = separable(F, Q, y, V, k)
        ch = f"{charge(m):.2f}" if m > 0 else "fails"
        print(f"{v}\t{m:,.0f}\t{m / RECORD:.3f}\t{ch}\t{sep}", flush=True)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6
    print(f"peak memory {peak:.2f} GB")


def dump(prefix_out, x, ho, variant, F):
    """What END holds on wires after MAIN, one u64 per x (statescan's format, for support.py):
    bits 0..6 Q's low seven bits (q15..q21), 7..28 MAIN's signs y6..y27, 29..30 the remainder's
    two low bits, 31..32 the k code left on wires (q32, q33 as the base codes them), 33 [k >= 8]
    as END separates it, 40 the folded flag F (the target)."""
    k, Q, y, V, W = run(x, ho, variant, F)
    out = np.zeros(len(x), dtype=np.uint64)
    def put(b, v):
        nonlocal out
        out |= (v.astype(np.uint64) & np.uint64(1)) << np.uint64(b)
    for i in range(7):
        put(i, (Q >> i) & 1)
    for j in range(6, 28):
        put(7 + j - 6, y[j])
    put(29, V & 1)
    put(30, (V >> 1) & 1)
    code = np.where(k >= 8, 3, k & 3)
    put(31, code & 1)
    put(32, (code >> 1) & 1)
    put(33, (k >= 8).astype(np.int64))
    put(40, F)
    out.tofile(prefix_out)
    print(f"wrote {prefix_out}")


if __name__ == "__main__":
    main()
