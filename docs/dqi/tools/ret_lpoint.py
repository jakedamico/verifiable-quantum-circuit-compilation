#!/usr/bin/env python3
"""Is the element an inversion unit inverts a polynomial of the model evaluated at a point of L?

    .venv/bin/python docs/dqi/tools/ret_lpoint.py <tofsig dir on w35> <w35 model dir> <k0> <k1> [...]

<tofsig dir>: gen_dqi_tofsig --syndromes on weight-35 inputs (tof.bin with every Toffoli's operand
values). For each inversion or division unit opening at an instruction in the given ranges (the norm
product's first burst, from bursts_g3.tsv), the span of its operand values is tested against: the
monic locator's coefficients, the numerator's (both divided by lead(P_-1), base_model), and both
together (is it linear in them at all?); when it is linear in one polynomial, every point t + y of
L = K[y]/(y^2 + y + 2048) is tried: the operand space equals the span of the bits of that
polynomial evaluated at t + y. Lane dqi3 (family C); dqi4 did the same for the finish's divisors.
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from base_model import Model  # noqa: E402
from gf import K0, lmul, vinv, vmul  # noqa: E402
from sigio import Span, load_tof, vec  # noqa: E402

BURSTS = "/home/jake/code/vqcc-dqi/runs/dqi/map/bursts_g3.tsv"
OPENERS = ("J", "INV168", "D126", "D140", "N172", "D98", "RJ", "N184")


def main():
    sig, model = sys.argv[1], sys.argv[2]
    ranges = [(int(a), int(b)) for a, b in zip(sys.argv[3::2], sys.argv[4::2])]
    syn = np.fromfile(os.path.join(model, "syndromes.bin"), dtype="<u2").reshape(70, 2048)
    m = Model(syn)
    good = np.nonzero(~m.bad)[0]
    gmask = 0
    for s in good:
        gmask |= 1 << int(s)
    il = vinv(m.dict["lead"])
    lam = [vmul(c, il) for c in m.polys[-1]]
    num = [vmul(c, il) for c in m.polys[0]]
    ONE = (1 << 2048) - 1

    def bitvecs(arr):
        out = []
        for b in range(12):
            v = 0
            bits = ((arr >> b) & 1).astype(np.uint8)
            for s in np.nonzero(bits)[0]:
                v |= 1 << int(s)
            out.append(v & gmask)
        return out

    def span_words(words):
        sp = Span([ONE & gmask])
        for w in words:
            for v in bitvecs(w):
                sp.add(v)
        return sp

    S_lam, S_num = span_words(lam[:35]), span_words(num[:35])
    S_both = span_words(lam[:35] + num[:35])

    def evalL(poly, t):
        acc = (np.zeros(2048, dtype=np.uint16), np.zeros(2048, dtype=np.uint16))
        pt = (np.full(2048, t, dtype=np.uint16), np.ones(2048, dtype=np.uint16))
        for c in reversed(poly):
            acc = lmul(acc, pt)
            acc = (acc[0] ^ c, acc[1])
        return acc

    T = load_tof(sig)
    K = np.array(T["k"], dtype=np.int64)
    rows = list(csv.DictReader(open(BURSTS), delimiter="\t"))
    sys.path.insert(0, os.path.dirname(__file__))
    from ret_align import units
    from ret_cost import Tof
    tc = Tof("/home/jake/code/vqcc-dqi/runs/dqi/map/sig0")
    for a, b in ranges:
        for u in units(rows, tc, a, b):
            if u[0] not in OPENERS:
                continue
            r = next(r for r in rows if int(r["k0"]) == u[2])
            i0, i1 = np.searchsorted(K, u[2]), np.searchsorted(K, int(r["k1"]) + 1)
            ops = Span([ONE & gmask])
            for i in range(i0, i1):
                for f in ("a", "b"):
                    v = vec(T[f][i]) & gmask
                    if v not in (0, gmask):
                        ops.add(v)
            vs = list(ops.rows.values())
            lin = {n: all(S.has(v) for v in vs) for n, S in (("Lambda", S_lam), ("num", S_num), ("both", S_both))}
            hit = ""
            for name, poly in (("Lambda", lam), ("num", num)):
                if not lin[name]:
                    continue
                for t in range(4096):
                    e = evalL(poly, t)
                    sp = span_words([e[0], e[1]])
                    if sp.rank == ops.rank and all(sp.has(v) for v in vs):
                        hit += f" {name}({t}+y)"
                        break
            print(f"{u[0]:7s} {u[2]:>11d} rank {ops.rank - 1:3d} linear in Lambda {lin['Lambda']}, num {lin['num']},"
                  f" both {lin['both']}{' ->' + hit if hit else ''}", flush=True)


if __name__ == "__main__":
    main()
