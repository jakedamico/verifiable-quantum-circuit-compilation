#!/usr/bin/env python3
"""What the wires of a public invsqrt circuit hold at chosen instructions, from a
gen_invsqrt_pubscan scan (2,048 inputs, every wire after every instruction).

    .venv/bin/python -I docs/invsqrt/tools/peak.py roles <scan-prefix> <op> [<op> ...]
    .venv/bin/python -I docs/invsqrt/tools/peak.py rank  <scan-prefix> <first-op> <last-op> [step]
    .venv/bin/python -I docs/invsqrt/tools/peak.py word  <scan-prefix>

roles: for each wire at instruction <op>: zero, a named model value (bits of x, n, k, Q,
delta, exact root bits), a bit of the phase word (the column the wire of a rotation holds
when the rotation fires, by weight), or "carried": the first and last instruction between
which the wire's column stays what it is at <op> (how long the value lives unchanged).
rank: the GF(2) rank of the live wire columns (with the constant) against the live count:
a deficit means some wire is an XOR of others on all 2,048 inputs (a candidate for a free
CX erase; 2,048 inputs suggest, only an all-x run proves). Also the rank of all pairwise
ANDs added (degree-2 span), to see how many wires are quadratic in the others.
word: the rotation list: instruction, wire, weight, and the fraction of inputs with the
bit set.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scanlib import Scan, chain_series, column  # noqa: E402


def gf2_rank(cols):
    basis = {}
    r = 0
    for c in cols:
        while c:
            h = c.bit_length() - 1
            if h in basis:
                c ^= basis[h]
            else:
                basis[h] = c
                r += 1
                break
    return r


def in_span(basis, c):
    while c:
        h = c.bit_length() - 1
        if h not in basis:
            return False
        c ^= basis[h]
    return True


def make_basis(cols):
    basis = {}
    for c in cols:
        while c:
            h = c.bit_length() - 1
            if h in basis:
                c ^= basis[h]
            else:
                basis[h] = c
                break
    return basis


def rotations(sc):
    out = []
    for o in sc.ops:
        if o["level"] is not None and o["level"] >= 4:
            out.append(o)
    return out


def signed_weight(turns):
    """A rotation angle in turns as (sign, log2 of its size), the angle taken in (-1/2, 1/2]."""
    t = turns if turns <= 0.5 else turns - 1.0
    return ("-" if t < 0 else "+"), math.log2(abs(t))


def exact_root_bits(ns, lo=-8):
    """name -> column for bits of floor(sqrt(n) * 2^f), weights 2^10 .. 2^lo."""
    out = {}
    f = -lo
    vals = [math.isqrt(n << (2 * f)) for n in ns]
    for b in range(0, 11 + f):
        out[f"root.2^{b - f}"] = column(vals, b)
    return out


def main():
    mode, prefix = sys.argv[1], sys.argv[2]
    sc = Scan(prefix)
    full = (1 << sc.shots) - 1
    if mode == "word":
        want = {o["i"]: o for o in rotations(sc)}
        for i, cols in sc.states():
            if i - 1 in want:
                pass
        # the column a rotation acts on is the wire's column just before (= after) the rotation
        cols_at = {}
        for i, cols in sc.states():
            if i in want:
                cols_at[i] = cols[want[i]["q"][0]]
        for i, o in want.items():
            c = cols_at[i]
            sg, w = signed_weight(o["turns"])
            print(f"{i}\tq{o['q'][0]}\t{sg}2^{w:.3f}\t"
                  f"{bin(c).count('1') / sc.shots:.3f}\texec {o['exec']:.3f}")
        return
    if mode == "rank":
        a, b = int(sys.argv[3]), int(sys.argv[4])
        step = int(sys.argv[5]) if len(sys.argv) > 5 else 50
        print("op\tlive\trank_with_const\tdeficit\tquadratic_wires")
        for i, cols in sc.states():
            if i < a or i > b or (i - a) % step:
                continue
            live = [q for q in range(sc.nq) if cols[q]]
            lc = [cols[q] for q in live]
            r = gf2_rank(lc + [full])
            # wires that are in the span of {1, the other wires, pairwise ANDs of the other wires}
            quad = []
            for q in live:
                others = [cols[p] for p in live if p != q]
                gens = [full] + others + [others[u] & others[v] for u in range(len(others)) for v in range(u)]
                if in_span(make_basis(gens), cols[q]):
                    quad.append(q)
            print(f"{i}\t{len(live)}\t{r}\t{len(live) + 1 - r}\t{quad}")
        return
    if mode == "roles":
        ms = chain_series(sc.xs)
        ks = [0] * len(sc.xs)
        ns = []
        for x in sc.xs:
            k = 0
            while (x << (2 * k)) < (1 << 20):
                k += 1
            ns.append(x << (2 * k))
        ms.update(exact_root_bits(ns))
        named = {}
        for name, c in ms.items():
            if c in (0, full) or name.startswith("isqrt"):
                continue
            named.setdefault(c, name)
            named.setdefault(c ^ full, "~" + name)
        # phase-word bits by weight
        rots = {o["i"]: o for o in rotations(sc)}
        word = {}
        # first/last op at which each distinct column is on some wire
        first, last = {}, {}
        targets = [int(v) for v in sys.argv[3:]]
        snap = {}
        for i, cols in sc.states():
            if i in rots:
                c = cols[rots[i]["q"][0]]
                sg, w = signed_weight(rots[i]["turns"])
                word[c] = f"word.{sg}2^{w:.0f}"
                word[c ^ full] = "~" + word[c]
            for c in set(cols):
                if c:
                    first.setdefault(c, i)
                    last[c] = i
            if i in targets:
                snap[i] = list(cols)
        for t in targets:
            cols = snap[t]
            print(f"== instruction {t}: {sc.ops[t]['name']} {sc.ops[t]['q']}; live {sum(1 for c in cols if c)}")
            for q in range(sc.nq):
                c = cols[q]
                if c == 0:
                    print(f"q{q}\tzero")
                    continue
                tag = named.get(c) or word.get(c) or ""
                ones = bin(c).count("1") / sc.shots
                print(f"q{q}\t{tag or '-'}\ton a wire from {first[c]} to {last[c]}\tones {ones:.2f}")
        return


if __name__ == "__main__":
    main()
