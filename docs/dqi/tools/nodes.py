#!/usr/bin/env python3
"""Which node each syndrome-linear operand of a DQI netlist belongs to, in order of appearance.

    .venv/bin/python docs/dqi/tools/nodes.py <sig dir> <bursts.tsv> [--phases BDE]

A Toffoli control that is a GF(2) combination of syndrome bits is Tr(sum_j gamma_j S_j). If the
controls of one side of a burst span, over the field, one or two words W = sum_j c_j S_j, each W
is sum_e w_e C(X_e)/P(X_e) with C(x) = sum_j c_j x^j, so the node quadratics x^2 + x + kappa that
divide C fewer than twice are the nodes W has a pole at. A value u_g = r(gamma_g) has a pole at
its own node only. Prints, for each such side, the burst and the poles; the order in which nodes
first appear is the order in which the decoder takes them.

The node quadratics are found from the data: every irreducible x^2 + x + kappa that divides the
first such polynomial twice (the base's first operand is 0x04b * q(c61) * prod of 16 others squared).
"""
import collections
import csv
import sys

import numpy as np

sys.path.insert(0, __import__("os").path.dirname(__file__))
from gf import kinv, kmul  # noqa: E402
from reader import Basis, GAMMA_OF, bits_of, kspan, planes_to_val  # noqa: E402
from sigio import Span, load_meta, load_snap, load_tof, vec  # noqa: E402


def trim(p):
    p = list(p)
    while len(p) > 1 and p[-1] == 0:
        p.pop()
    return p


def divq(T, k):
    R = T[:]
    Q = [0] * max(1, len(T) - 2)
    for j in range(len(T) - 1, 1, -1):
        c = R[j]
        if c:
            Q[j - 2] = c
            R[j] ^= c
            R[j - 1] ^= c
            R[j - 2] ^= kmul(k, c)
    return Q, (R[0], R[1])


def ktrace(a):
    t, s = 0, a
    for _ in range(12):
        t ^= s
        s = kmul(s, s)
    return t


def quad_factors(p):
    """{kappa: multiplicity} of the irreducible x^2 + x + kappa dividing p."""
    out = {}
    cur = trim(p)
    for k in range(4096):
        if ktrace(k) != 1:
            continue
        while len(cur) >= 3:
            Q, rem = divq(cur, k)
            if rem != (0, 0):
                break
            cur = trim(Q)
            out[k] = out.get(k, 0) + 1
    return out


def main():
    d, bursts_path = sys.argv[1], sys.argv[2]
    phases = sys.argv[sys.argv.index("--phases") + 1] if "--phases" in sys.argv else "BDE"
    T = load_tof(d)
    meta = load_meta(d)
    start = load_snap(d, meta["snaps"][0])
    regs = meta["qubit_registers"]
    basis = Basis()
    for j in range(70):
        val = planes_to_val([(start[q], 1 << b) for b, q in enumerate(regs[f"S{j}"])])
        for b, plane in enumerate(bits_of(val)):
            basis.add(plane, ("r", j, b))
    rows = [r for r in csv.DictReader(open(bursts_path), delimiter="\t") if r["phase"] in phases]
    nodes = None
    seen = set()
    order = []
    for r in rows:
        i0, n = int(r["i0"]), int(r["n"])
        U, V = Span(), Span()
        sides = ([], [])
        ok = [True, True]
        for i in range(i0, i0 + n):
            t = T[i]
            a, b = vec(t["a"]), vec(t["b"])
            if i > i0:
                straight = (U.reduce(a) != 0) + (V.reduce(b) != 0)
                swapped = (U.reduce(b) != 0) + (V.reduce(a) != 0)
                if swapped < straight:
                    a, b = b, a
            U.add(a)
            V.add(b)
            for s, v in ((0, a), (1, b)):
                if ok[s]:
                    res, g, _, _ = basis.solve(v)
                    if res:
                        ok[s] = False
                    elif g:
                        sides[s].append(g)
        for s in (0, 1):
            if not ok[s] or not sides[s]:
                continue
            words = kspan(sides[s])
            if len(words) > 2:
                continue
            for w in words:
                coef = [0] * 70
                for j, c in w.items():
                    coef[j] = c
                key = tuple(coef)
                if key in seen:
                    continue
                seen.add(key)
                fac = quad_factors(coef)
                if nodes is None:
                    nodes = sorted(k for k, m in fac.items() if m >= 1)
                    print("node quadratics kappa:", " ".join(f"{k:03x}" for k in nodes))
                poles = {k: 2 - fac.get(k, 0) for k in nodes if fac.get(k, 0) < 2}
                deg = len(trim(coef)) - 1
                txt = " ".join(f"{k:03x}^{m}" for k, m in poles.items())
                print(f"{r['phase']} {r['k0']} n={r['n']} side {'UV'[s]}: degree {deg}, poles at {txt or 'none'}")
                for k in poles:
                    if k not in order:
                        order.append(k)
    print("order of first appearance:", " ".join(f"{k:03x}" for k in order))


if __name__ == "__main__":
    main()
