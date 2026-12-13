#!/usr/bin/env python3
"""Score a higher-order table C(z) in the record's chain, on every x.

    .venv/bin/python -I docs/invsqrt/tools/hoscore.py <scan-prefix> <table>... [--offsets a,b,...] [--quick]
    .venv/bin/python -I docs/invsqrt/tools/hoscore.py <scan-prefix> --patterns <out.npy> <record-table.npy>

A table is a .npy of 2^19 integers indexed by the pattern of DIV2's signs (z_j at bit j - 1):
N_reg = 2P + C(z). `hotable.py` makes the record's from its instructions; a design for a new
block is a table written the same way. Built-in names: `ideal` (the correctly rounded
integer) and `pairs:S:c` (imodel.ho_pairs: the exact pair sum to i + j <= S and the cube of
the top c digits). For each table and each offset added to N_reg (default -2,-1,0,1), with
every other stage the record's and the angles re-solved on every x:

  - C against P^2/2^25 + P^3/2^51 on the patterns the record's inputs reach;
  - the LP margin with 33 rotations, as a multiple of the record's 58,803,292 units, and the
    rotation charge in Toffoli-equivalents (the record: 235.84);
  - unless --quick: the same with the 2^-36 rotation dropped (32 rotations), and with DIV2
    one row shorter (its 19th sign taken as 0; 10 Toffolis saved in the record's prices).

N_reg is clipped at the ends of its 20 bits (the record reaches 524,286 of 524,287 at
x = 4^j, so a table that adds 2 there would wrap: those entries are the designer's to set).
Each table is first checked for injectivity on the patterns that occur: an in-place block
overwrites P with N_reg = 2P + C, so two patterns with one N_reg mean no undo exists (the
invsqrt lane found this for pairs to 13, Dec 3 13:52). A table that fails is scored anyway,
marked NOT INJECTIVE: its numbers are a bound, not a design.
A table need only be right on the patterns that occur: --patterns writes them (a bool
array of 2^19) for the record's DIV2. The 15 inputs x <= 15 keep the scan's bits.
Each LP takes 5 to 9 s: a table with four offsets and all three questions is about 2
minutes on 2 threads; send a batch through ./q -n 2.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imodel  # noqa: E402
from wordlib import MAX_X, UNIT, Word, solve_angles  # noqa: E402

RECORD_MARGIN = 58803292.0


def charge(m, nrot):
    return nrot * (0.56 * np.log2(nrot / (np.pi * m * UNIT)) + 5.3) / 4


def load(name):
    if name == "ideal":
        return imodel.ho_ideal(0)
    if name.startswith("pairs:"):
        _, s, c = name.split(":")
        return imodel.ho_pairs(int(s), int(c))
    return np.load(name).astype(np.int64)


def main():
    args = sys.argv[1:]
    prefix = args[0]
    x = np.arange(1, MAX_X + 1, dtype=np.int64)
    k, n, Q, delta = imodel.norm_root(x)
    s, _ = imodel.div1(Q, delta)
    D = imodel.div2_dividend(s, k)
    z, _ = imodel.div2(Q, D)
    pat, P = imodel.quotient(z)
    if "--patterns" in args:
        out = args[args.index("--patterns") + 1]
        reach = np.zeros(1 << 19, dtype=bool)
        reach[pat[15:]] = True
        np.save(out, reach)
        print(f"wrote {out}: {int(reach.sum())} of {len(reach)} patterns occur for x >= 16")
        return
    offsets = (-2, -1, 0, 1)
    if "--offsets" in args:
        offsets = tuple(int(v) for v in args[args.index("--offsets") + 1].split(","))
    quick = "--quick" in args
    tables = [a for i, a in enumerate(args[1:], start=1) if not a.startswith("--") and args[i - 1] != "--offsets"]
    wd = Word(prefix)
    j36 = [r.j for r in wd.rots if r.weight == 36][0]
    allj = {r.j for r in wd.rots}
    z17, _ = imodel.div2(Q, D, rows=17)
    z17 = dict(z17)
    z17[19] = np.zeros(MAX_X, dtype=np.int64)
    pat17, P17 = imodel.quotient(z17)
    ideal = P.astype(np.float64) ** 2 / 2.0 ** 25 + P.astype(np.float64) ** 3 / 2.0 ** 51

    def lp(pt, Pq, ho, off, keep):
        y, _ = imodel.main_div(Q, imodel.n_reg(Pq, ho[pt], k, off))
        m, _, _, _ = solve_angles(Word.from_model(wd, imodel.end_word(k, y)), keep=keep, verbose=False)
        return m

    def best(label, pt, Pq, ho, keep, saved=0.0):
        res = [(lp(pt, Pq, ho, off, keep), off) for off in offsets]
        m, off = max(res)
        nrot = len(keep)
        if m <= 0:
            print(f"  {label}: fails at every offset (best LP {m:.0f} units at {off:+d})", flush=True)
        else:
            c = charge(m, nrot)
            print(f"  {label}: margin x{m / RECORD_MARGIN:.3f} at offset {off:+d}, {nrot} rotations, charge {c:.2f} "
                  f"({c - 235.84:+.2f}" + (f"; {c - 235.84 - saved:+.2f} with the {saved:.0f} Toffolis saved" if saved else "") + ")",
                  flush=True)

    reach = np.unique(pat[15:])

    def collisions(ho, off):
        """reachable patterns that share an N_reg with another: the block, which overwrites P with
        N_reg, cannot be undone if there is one (the invsqrt lane's 13:52 note)"""
        v = imodel.n_reg(P_of(reach), ho[reach], np.zeros(len(reach), dtype=np.int64), off)
        u, cnt = np.unique(v, return_counts=True)
        return int((cnt > 1).sum())

    def P_of(pt):
        out = -((pt & 1) << 18)
        for j in range(2, 20):
            out = out + ((1 - ((pt >> (j - 1)) & 1)) << (19 - j))
        return out

    for name in tables:
        ho = load(name)
        e = (ho[pat] - ideal)[15:]
        col = {off: collisions(ho, off) for off in offsets}
        bad = [f"{off:+d}: {c}" for off, c in col.items() if c]
        print(f"{name}: C - ideal on the reached patterns in [{e.min():+.2f}, {e.max():+.2f}], mean {e.mean():+.3f}, "
              f"rms {np.sqrt((e * e).mean()):.3f}; " +
              (f"NOT INJECTIVE on the {len(reach)} reached patterns (N_reg values shared, by offset: {', '.join(bad)}): "
               "no in-place block computes it" if bad else f"injective on the {len(reach)} reached patterns"), flush=True)
        best("as it is", pat, P, ho, allj)
        if not quick:
            best("the 2^-36 rotation dropped", pat, P, ho, allj - {j36})
            best("DIV2 with 17 rows", pat17, P17, ho, allj, saved=10.0)


if __name__ == "__main__":
    main()
