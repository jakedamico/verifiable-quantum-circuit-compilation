#!/usr/bin/env python3
"""Which wires of an invsqrt circuit are functions of other wires, on the WHOLE domain,
from a gen_invsqrt_statescan dump (one u64 per x, bit q = wire q after one instruction).

    .venv/bin/python -I docs/invsqrt/tools/depend.py redundant <state.bin>
    .venv/bin/python -I docs/invsqrt/tools/depend.py support   <state.bin> <target> <w1,w2,...> [--plus 1|2]
    .venv/bin/python -I docs/invsqrt/tools/depend.py anf       <state.bin> <target> <w1,w2,...>

redundant: for each live wire, whether the other live wires still tell every x apart
(then the wire is a function of the others on every x, of whatever degree), and a greedy
set of wires that can all be dropped together. support: the number of x on which <target>
is NOT determined by the given wires (minority count per pattern; 0 means a function on
every x); --plus N also tries every N further wires and lists the best. anf: when the
target is a function of the wires, its algebraic normal form (monomials, degree) and the
number of AND gates of the plain monomial-sharing bound.
"""
import itertools
import sys

import numpy as np

MAX_X = 3133452


def load(path):
    st = np.fromfile(path, dtype=np.uint64)
    assert len(st) == MAX_X, len(st)
    return st


def live_wires(st):
    orr = int(np.bitwise_or.reduce(st))
    return [q for q in range(64) if (orr >> q) & 1]


def extract(st, wires):
    key = np.zeros(len(st), dtype=np.uint64)
    for j, q in enumerate(wires):
        key |= ((st >> np.uint64(q)) & np.uint64(1)) << np.uint64(j)
    return key


def conflicts(st, target, wires):
    """x on which target is not determined by wires: sum over patterns of the minority count; and the pattern count."""
    key = extract(st, wires).astype(np.int64)
    bit = ((st >> np.uint64(target)) & np.uint64(1)).astype(np.int64)
    if len(wires) <= 24:
        n = 1 << len(wires)
        tot = np.bincount(key, minlength=n)
        one = np.bincount(key, weights=bit, minlength=n).astype(np.int64)
    else:
        _, inv = np.unique(key, return_inverse=True)
        tot = np.bincount(inv)
        one = np.bincount(inv, weights=bit).astype(np.int64)
    return int(np.minimum(one, tot - one).sum()), int((tot > 0).sum())


def main():
    mode, path = sys.argv[1], sys.argv[2]
    st = load(path)
    live = live_wires(st)
    if mode == "redundant":
        mask_all = sum(1 << q for q in live)
        print(f"live wires: {len(live)}; distinct states: {len(np.unique(st))} of {MAX_X}")
        red = []
        for q in live:
            n = len(np.unique(st & np.uint64(mask_all & ~(1 << q))))
            if n == MAX_X:
                red.append(q)
        print("wires that are functions of the other live wires on every x:", red)
        dropped, mask = [], mask_all
        for q in red:
            m2 = mask & ~(1 << q)
            if len(np.unique(st & np.uint64(m2))) == MAX_X:
                dropped.append(q)
                mask = m2
        print(f"a set that can be dropped together (greedy, in wire order): {dropped} ({len(dropped)} wires; "
              f"{len(live) - len(dropped)} left for {np.log2(MAX_X):.2f} bits)")
    elif mode == "support":
        target = int(sys.argv[3])
        wires = [int(v) for v in sys.argv[4].split(",")]
        plus = int(sys.argv[sys.argv.index("--plus") + 1]) if "--plus" in sys.argv else 0
        c, p = conflicts(st, target, wires)
        print(f"q{target} given {wires}: undetermined on {c} x ({p} patterns)")
        if plus:
            others = [q for q in live if q != target and q not in wires]
            res = []
            for extra in itertools.combinations(others, plus):
                c2, p2 = conflicts(st, target, wires + list(extra))
                res.append((c2, p2, extra))
            res.sort()
            for c2, p2, extra in res[:8]:
                print(f"  + {list(extra)}: undetermined on {c2} x ({p2} patterns)")
    elif mode == "anf":
        target = int(sys.argv[3])
        wires = [int(v) for v in sys.argv[4].split(",")]
        c, p = conflicts(st, target, wires)
        if c:
            print(f"not a function: undetermined on {c} x")
            return
        n = len(wires)
        key = extract(st, wires).astype(np.int64)
        bit = ((st >> np.uint64(target)) & np.uint64(1)).astype(np.int64)
        seen = np.bincount(key, minlength=1 << n) > 0
        val = (np.bincount(key, weights=bit, minlength=1 << n) > 0).astype(np.uint8)
        print(f"q{target} is a function of {wires} on every x; {int(seen.sum())} of {1 << n} patterns occur")
        # Moebius transform with the unseen patterns set to 0 (one completion among many)
        f = val.copy()
        for i in range(n):
            step = 1 << i
            f = f.reshape(-1, 2, step)
            f[:, 1, :] ^= f[:, 0, :]
            f = f.reshape(-1)
        mons = np.flatnonzero(f)
        deg = max((bin(int(m)).count("1") for m in mons), default=0)
        by = {}
        for m in mons:
            by[bin(int(m)).count("1")] = by.get(bin(int(m)).count("1"), 0) + 1
        print(f"ANF with don't-cares at 0: {len(mons)} monomials, degree {deg}, by degree {dict(sorted(by.items()))}")


if __name__ == "__main__":
    main()
