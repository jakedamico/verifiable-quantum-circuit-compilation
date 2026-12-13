#!/usr/bin/env python3
"""Cut a DQI netlist's Toffolis into bursts: runs that multiply the same two operand spaces.

    .venv/bin/python docs/dqi/tools/regions.py <sig dir> [--flat G] [--out bursts.tsv]

<sig dir> is what gen_dqi_tofsig wrote. Each Toffoli has two control values (2,048 shots).
A burst is a maximal run of consecutive Toffolis in which the control values, put in the
orientation that adds least, fill two spaces U and V over GF(2) and then stay inside them.
A new burst starts when a Toffoli brings a new direction after at least G that brought none
(default 3). A 42-Toffoli product of two GF(2^12) words is one burst with dim U = dim V = 12,
wherever the netlist has put the words and in whatever basis.

Prints the census: bursts by (Toffolis, dim U, dim V) per phase. --out writes one row a burst.
The phases are public.md 5.1's cut of 3fb3bafb43fe.
"""
import collections
import sys

import numpy as np

sys.path.insert(0, __import__("os").path.dirname(__file__))
from sigio import KIND, Span, load_tof, vec  # noqa: E402

PHASES = [("B", 82240000, 82440000), ("D", 82720000, 83930000), ("E", 83930000, 91970000),
          ("F", 91970000, 93450000), ("G", 93450000, 98470000), ("I", 99670000, 104700000),
          ("K", 104700000, 113190000), ("L", 113190000, 115700000), ("M", 115700000, 130050000),
          ("N", 130050000, 131310000), ("O", 131310000, 131890000)]


def phase_of(k):
    for name, a, b in PHASES:
        if a <= k < b:
            return name
    return "?"


class Burst:
    __slots__ = ("i0", "i1", "k0", "k1", "U", "V", "targets", "cond", "kinds", "flat")

    def __init__(self, i, k):
        self.i0 = self.i1 = i
        self.k0 = self.k1 = k
        self.U, self.V = Span(), Span()
        self.targets = set()
        self.cond = 0
        self.kinds = set()
        self.flat = 0


def bursts(T, flat_limit=3, lo=0, hi=None):
    """Yields Burst objects for records lo..hi of the Toffoli table."""
    hi = len(T) if hi is None else hi
    cur = None
    for i in range(lo, hi):
        r = T[i]
        a, b = vec(r["a"]), vec(r["b"])
        if r["cond"]:
            c = vec(r["c"])
            a &= c
            b &= c
        k = int(r["k"])
        if cur is not None:
            ra, rb = cur.U.reduce(a), cur.V.reduce(b)
            sa, sb = cur.U.reduce(b), cur.V.reduce(a)
            straight = (ra != 0) + (rb != 0)
            swapped = (sa != 0) + (sb != 0)
            adds = min(straight, swapped)
            if adds and cur.flat >= flat_limit:
                yield cur
                cur = None
        if cur is None:
            cur = Burst(i, k)
            cur.U.add(a)
            cur.V.add(b)
        else:
            if swapped < straight:
                a, b = b, a
            cur.U.add(a)
            cur.V.add(b)
            cur.flat = 0 if adds else cur.flat + 1
        cur.i1 = i + 1
        cur.k1 = k
        cur.targets.add(int(r["q"][2]))
        cur.cond += int(r["cond"])
        cur.kinds.add(KIND[int(r["kind"])])
    if cur is not None:
        yield cur


def main():
    d = sys.argv[1]
    flat = int(sys.argv[sys.argv.index("--flat") + 1]) if "--flat" in sys.argv else 3
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
    T = load_tof(d)
    census = collections.defaultdict(collections.Counter)
    rows = []
    for b in bursts(T, flat):
        n = b.i1 - b.i0
        sig = (n, b.U.rank, b.V.rank)
        ph = phase_of(b.k0)
        census[ph][sig] += 1
        rows.append((b.i0, n, b.k0, b.k1, ph, b.U.rank, b.V.rank, len(b.targets), b.cond, "+".join(sorted(b.kinds))))
    if out:
        with open(out, "w") as f:
            f.write("i0\tn\tk0\tk1\tphase\tdimU\tdimV\ttargets\tconditional\tkinds\n")
            for r in rows:
                f.write("\t".join(str(x) for x in r) + "\n")
    for ph, _, _ in PHASES:
        c = census[ph]
        tot = sum(n * m for (n, _, _), m in c.items())
        print(f"phase {ph}: {sum(c.values())} bursts, {tot} Toffolis as written")
        for (n, du, dv), m in sorted(c.items(), key=lambda kv: -kv[0][0] * kv[1])[:14]:
            print(f"    {m:6d} x ({n:3d} Toffolis, dim {du:2d} x {dv:2d})  = {n * m:6d}  {100.0 * n * m / tot:5.1f}%")


if __name__ == "__main__":
    main()
