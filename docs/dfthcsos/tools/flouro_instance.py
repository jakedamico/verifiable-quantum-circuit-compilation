#!/usr/bin/env python3
"""flouro_instance.py: a public 4|7 loader written as a piggyback point system (lane dfthcsos2).

    flouro_instance.py <plan> <words.npy> <k> <P, e.g. 6,7,15> <point> <out.json>

The transplant of item 0 (lane-dfthcsos2.md): the loader's output products become the system's
products and its cache qubits that deviate at the point (merged and zero-off-P ones) become the
merged directions, in dqi2's sat_piggy_lin format plus 'beta'. At the point p, over the full banks:
  form F of product i:   F(p) = hf_i + sum over q in alpha_F of u_q   (hf: the qubits that do not
                         deviate, wires included; u_q: the full value at p of deviating qubit q)
  written bit o:         T_o(p) = sum over products into o of F(p) G(p) + lin_o(p)
                         lin_o = (non-deviating linear sources) + sum over q in beta_o of u_q
so with rhs_o = T_o(p) + lin_nd_o(p) + sum_i hf_i hg_i, the system's equation
  sum_i [hf_i D_G + hg_i D_F + D_F D_G] + D_o = rhs_o,  D_f = sum alpha u,  D_o = sum beta u (+ s_o)
holds with the loader's own u. The pure basis is the unit bank functions, so u_coef is u's truth
table. The check at the end evaluates it with that u: every output's residual must be a constant.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim38 import parse  # noqa: E402


def main():
    plan, words_file, k = sys.argv[1], sys.argv[2], int(sys.argv[3])
    P = [int(x) for x in sys.argv[4].split(',')]
    point = int(sys.argv[5])
    out = sys.argv[6]
    meta, wires, steps = parse(plan)
    sel, J, brot = meta['sel'], meta['J'], meta['brot']
    words = np.load(words_file)
    A = words.shape[0]
    full = (1 << A) - 1
    col = lambda v: int.from_bytes(np.packbits(np.asarray(v, dtype=np.uint8), bitorder='little').tobytes(), 'little') & full
    addr = np.arange(A)
    val = [0] * 128
    for i in range(sel):
        val[i] = col((addr >> i) & 1)
    prev = words[:, J * (k - 1):J * k]
    for j in range(J):
        for b in range(brot):
            val[sel + j * brot + b] = col((prev[:, j] >> b) & 1)
    for s_, d in wires:
        val[d] ^= val[s_]
    first = sel + J * brot
    NB = A // 16
    Q = [l for l in range(16) if l not in P]
    l0 = Q[0]
    cur = words[:, J * k:J * (k + 1)]
    written = [sel + j * brot + b for j in range(J) for b in range(brot - 1)]
    windex = {q: i for i, q in enumerate(written)}
    target = {q: col(((cur[:, (q - sel) // brot] ^ prev[:, (q - sel) // brot]) >> ((q - sel) % brot)) & 1) for q in written}
    at = lambda f, l: sum((((f >> (16 * h + l)) & 1) << h) for h in range(NB))
    ONES = (1 << NB) - 1

    def deviates(f):
        """f at point p differs from its off-P extension (low part + bank part)"""
        d = at(f, point) ^ at(f, l0)
        return d not in (0, ONES)

    snap = None
    prods = []          # (F qubits, negF, G qubits, negG, outputs fed)
    lin = {q: [] for q in written}   # linear sources into each written bit (with neg flags)
    lin_neg = {q: False for q in written}
    for st in steps:
        if st[0] == 's':
            _, tgt, a, na, b, nb_, fan = st
            if tgt < first and snap is None:
                snap = list(val)
            F = full if na else 0
            for q in a:
                F ^= val[q]
            G = full if nb_ else 0
            for q in b:
                G ^= val[q]
            if tgt < first:
                prods.append((list(a), na, list(b), nb_, [q for q in [tgt] + list(fan) if q in windex]))
            Pv = F & G
            val[tgt] ^= Pv
            for q in fan:
                val[q] ^= Pv
        elif st[0] == 'c':
            for q in st[2]:
                if q in windex and snap is not None:
                    lin[q].append(st[1])          # a copy into a written bit: one more linear source
                val[q] ^= val[st[1]]
        elif st[0] == 'l':
            _, tgt, neg, srcs = st
            if tgt in windex and snap is not None:
                lin[tgt] += list(srcs)
                lin_neg[tgt] ^= bool(neg)
            if neg:
                val[tgt] ^= full
            for q in srcs:
                val[tgt] ^= val[q]
        else:
            val[st[1]] = 0
    # the deviating qubits (at the start of the output layer)
    dev_q = [q for q in range(first, 128) if snap[q] and deviates(snap[q])]
    didx = {q: i for i, q in enumerate(dev_q)}
    U = [at(snap[q], point) for q in dev_q]

    def split(qs, neg):
        hf = ONES if neg else 0
        alpha = []
        for q in qs:
            if q in didx:
                alpha.append(didx[q])
            else:
                hf ^= at(snap[q], point)
        return hf, sorted(set(alpha))

    bits = lambda v: ''.join('1' if (v >> h) & 1 else '0' for h in range(NB))
    out_prods = []
    rhs = {q: at(target[q], point) for q in written}
    for a, na, b, nb_, fed in prods:
        hf, af = split(a, na)
        hg, ag = split(b, nb_)
        out_prods.append({'outs': [windex[q] for q in fed], 'hf': bits(hf), 'hg': bits(hg), 'alpha_f': af, 'alpha_g': ag})
        for q in fed:
            rhs[q] ^= hf & hg
    beta = []
    for q in written:
        lnd = ONES if lin_neg[q] else 0
        bq = []
        for s_ in lin[q]:
            if s_ in didx:
                bq.append(didx[s_])
            else:
                lnd ^= at(snap[s_], point)
        rhs[q] ^= lnd
        beta.append(sorted(set(bq)))
    # check with the loader's own u: per output, the residual must be constant over the banks
    bad = 0
    for oi, q in enumerate(written):
        e = 0
        for p in out_prods:
            if oi not in p['outs']:
                continue
            hf, hg = int(p['hf'][::-1], 2), int(p['hg'][::-1], 2)
            dF = 0
            for t in p['alpha_f']:
                dF ^= U[t]
            dG = 0
            for t in p['alpha_g']:
                dG ^= U[t]
            e ^= (hf & dG) ^ (hg & dF) ^ (dF & dG)
        for t in beta[oi]:
            e ^= U[t]
        r = e ^ rhs[q]
        if r not in (0, ONES):
            bad += 1
    inst = {
        'about': 'flouro_instance.py transplant (lane dfthcsos2): a public 4|7 loader as a point system; dqi2 format plus beta '
                 '(each output also adds the u of the merged directions its linear layer reads). With u_coef as given (the loader\'s '
                 'own values; the pure basis is the unit bank functions) every output holds.',
        'loader': k, 'point': point, 'reference_point': l0, 'banks': NB, 'outputs': len(written),
        'pure_basis': [bits(1 << h) for h in range(NB)], 'helpers': [], 'merged': len(dev_q),
        'products': out_prods, 'rhs': [bits(rhs[q]) for q in written], 'beta': beta,
        'u_coef': [bits(u) for u in U], 'deviating_qubits': dev_q,
    }
    json.dump(inst, open(out, 'w'))
    print(f'loader {k}, point {point}: {len(out_prods)} products, {len(dev_q)} deviating qubits, {len(written)} outputs; '
          f'check with its own u: {len(written) - bad} of {len(written)} outputs hold')


if __name__ == '__main__':
    main()
