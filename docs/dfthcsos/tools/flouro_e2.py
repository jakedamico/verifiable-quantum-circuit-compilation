#!/usr/bin/env python3
"""flouro_e2.py: a public 4|7 loader's cover with OUR cache model, as a point system (lane dfthcsos2).

    flouro_e2.py <plan> <words.npy> <k> <P> <point index> <out.json> [--s0 40] [--merged 12] [--helpers 3]

Experiment E2 of item 0 (lane-dfthcsos2.md): the same format as gen_dfthcsos_piggy_price --dump, with
the cover taken from the plan instead of our group step. Products: the plan's output products, fan-outs
over the batch's basis outputs (written bits modulo separable functions and the wires), bank parts hf,
hg = each form's bank part (its value at the reference point, normalized to 0 at bank 0). Cache: our
monomial basis of the bank functions, its first s0 elements pure, `merged` of the next ones deviating at
this point (the point index picks which, as the pricer does), `helpers` class indicators. rhs_o =
T_o(p) + T_o(l0) as in the pricer's instances.
"""
import argparse
import json
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim38 import parse  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('plan')
    ap.add_argument('words')
    ap.add_argument('k', type=int)
    ap.add_argument('P')
    ap.add_argument('point_index', type=int)
    ap.add_argument('out')
    ap.add_argument('--s0', type=int, default=40)
    ap.add_argument('--merged', type=int, default=12)
    ap.add_argument('--helpers', type=int, default=3)
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    P = [int(x) for x in a.P.split(',')]
    point = P[a.point_index]
    meta, wires, steps = parse(a.plan)
    sel, J, brot = meta['sel'], meta['J'], meta['brot']
    words = np.load(a.words)
    A = words.shape[0]
    full = (1 << A) - 1
    col = lambda v: int.from_bytes(np.packbits(np.asarray(v, dtype=np.uint8), bitorder='little').tobytes(), 'little') & full
    addr = np.arange(A)
    val = [0] * 128
    for i in range(sel):
        val[i] = col((addr >> i) & 1)
    k = a.k
    prev = words[:, J * (k - 1):J * k]
    cur = words[:, J * k:J * (k + 1)]
    for j in range(J):
        for b in range(brot):
            val[sel + j * brot + b] = col((prev[:, j] >> b) & 1)
    for s_, d in wires:
        val[d] ^= val[s_]
    first = sel + J * brot
    NB = A // 16
    Q = [l for l in range(16) if l not in P]
    l0 = Q[0]
    at = lambda f, l: sum((((f >> (16 * h + l)) & 1) << h) for h in range(NB))
    ONES = (1 << NB) - 1
    # basis outputs: written bits modulo separable functions and the wires (4|7 view, full banks)
    written = [sel + j * brot + b for j in range(J) for b in range(brot - 1)]
    tbits = {q: col(((cur[:, (q - sel) // brot] ^ prev[:, (q - sel) // brot]) >> ((q - sel) % brot)) & 1) for q in written}

    def mixed16(f):
        v, n = 0, 0
        for l in range(1, 16):
            for h in range(1, NB):
                if ((f >> (16 * h + l)) ^ (f >> (16 * h)) ^ (f >> l) ^ f) & 1:
                    v |= 1 << n
                n += 1
        return v
    piv = {}

    def add(v):
        while v:
            hb = v.bit_length() - 1
            if hb in piv:
                v ^= piv[hb]
            else:
                piv[hb] = v
                return True
        return False
    for j in range(J):
        add(mixed16(col(((prev[:, j] >> (brot - 2)) ^ (prev[:, j] >> (brot - 1))) & 1)))
    basis = [q for q in written if add(mixed16(tbits[q]))]
    bidx = {q: i for i, q in enumerate(basis)}
    # our monomial basis of the bank functions (7 bits of the bank index), degree order
    mons = sorted(range(128), key=lambda m: (bin(m).count('1'), m))
    B, Bpiv = [], {}
    for m in mons:
        v = sum(1 << h for h in range(NB) if (h & m) == m)
        w, c = v, 1 << len(B)
        ok = True
        while w:
            hb = w.bit_length() - 1
            if hb in Bpiv:
                w ^= Bpiv[hb][0]
                c ^= Bpiv[hb][1]
            else:
                break
        if w:
            Bpiv[w.bit_length() - 1] = (w, c)
            B.append(v)
        if len(B) == NB:
            break
    # re-solve with a clean echelon over B (combination masks over B's indices)
    E = {}
    for i, v in enumerate(B):
        w, c = v, 1 << i
        while w:
            hb = w.bit_length() - 1
            if hb in E:
                w ^= E[hb][0]
                c ^= E[hb][1]
            else:
                E[hb] = (w, c)
                break

    def coords(H):
        w, c = H, 0
        while w:
            hb = w.bit_length() - 1
            w ^= E[hb][0]
            c ^= E[hb][1]
        return c
    m0 = a.s0 + a.merged * a.point_index
    midx = list(range(m0, m0 + a.merged))
    prods = []
    for st in steps:
        if st[0] == 's':
            _, tgt, qa, na, qb, nb_, fan = st
            F = full if na else 0
            for q in qa:
                F ^= val[q]
            G = full if nb_ else 0
            for q in qb:
                G ^= val[q]
            if tgt < first:
                outs = [bidx[q] for q in [tgt] + list(fan) if q in bidx]
                hf, hg = at(F, l0), at(G, l0)
                hf ^= ONES if hf & 1 else 0
                hg ^= ONES if hg & 1 else 0
                cf, cg = coords(hf), coords(hg)
                if outs:
                    prods.append({'outs': outs, 'hf': hf, 'hg': hg,
                                  'alpha_f': [t for t, i in enumerate(midx) if (cf >> i) & 1],
                                  'alpha_g': [t for t, i in enumerate(midx) if (cg >> i) & 1]})
            Pv = F & G
            val[tgt] ^= Pv
            for q in fan:
                val[q] ^= Pv
        elif st[0] == 'c':
            for q in st[2]:
                val[q] ^= val[st[1]]
        elif st[0] == 'l':
            _, tgt, neg, srcs = st
            if neg:
                val[tgt] ^= full
            for q in srcs:
                val[tgt] ^= val[q]
        else:
            val[st[1]] = 0
    bits = lambda v: ''.join('1' if (v >> h) & 1 else '0' for h in range(NB))
    rnd = random.Random(a.seed)
    cls = [h % (a.helpers + 1) for h in range(NB)]
    rnd.shuffle(cls)
    helpers = [bits(sum(1 << h for h in range(NB) if cls[h] == j + 1)) for j in range(a.helpers)]
    rhs = [bits(at(tbits[q], point) ^ at(tbits[q], l0)) for q in basis]
    inst = {'about': 'flouro_e2.py (lane dfthcsos2): a public loader\'s cover with our cache model, the piggy_price --dump format.',
            'loader': k, 'point': point, 'reference_point': l0, 'banks': NB, 'outputs': len(basis),
            'pure_basis': [bits(B[i]) for i in range(a.s0)], 'helpers': helpers, 'merged': a.merged,
            'products': [dict(p, hf=bits(p['hf']), hg=bits(p['hg'])) for p in prods], 'rhs': rhs}
    json.dump(inst, open(a.out, 'w'))
    print(f'loader {k}, point {point}: {len(prods)} products over {len(basis)} basis outputs, {a.merged} merged, {a.helpers} helpers')


if __name__ == '__main__':
    main()
