#!/usr/bin/env python3
"""stagea_dump.py: a public 4|7 loader's off-point cover, as stage A's instance (lane dqi2; item 0).

    stagea_dump.py <plan> <words.npy> <k> <P, e.g. 6,7,15> <out.txt> [--tensor-only] [--kills out2.txt]

Off the special low points P every form of the output layer is a low part plus a bank part (rank 0;
lane-dfthcsos2.md, "The three points, taken apart"), so an output product F G adds the mixed part
L_F (x) H_G + L_G (x) H_F to every output it feeds: two features (low vector, fan-out). Coordinates:
low functions on the off-P points Q modulo constants (the values at Q minus the first, |Q| - 1 bits),
bank functions on the full banks modulo constants (the values minus bank 0's). Outputs: the written
bits whose off-P mixed targets are independent, in order (the basis); a product's fan-out over them
is read from the written bits it feeds and checked against the relations. Writes, as text:
  n b nbank nprod
  the tensor: nbank rows over the n*b cells (cell t + n*o), 0/1 strings
  per product: y1 y2 s (low vectors and fan-out as integers) and its two high parts as 0/1 strings
and prints the dimensions (rank of the tensor, span of the features) as one JSON line.
--tensor-only: the tensor of the plan's targets off P without its products (any P, e.g. two special
columns, where the plan's own forms are not rank 0 off P); the products section is then empty.
--kills: also write the tensor in gen_dfthcsos_sat_kills' extended format ("n r H banks L A J k brot
sel", each bank's and each low address's indicator in these coordinates, constant bit first, the
qubits each basis output reaches, the rows), so the kills and free cells can be priced off P.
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
    out = sys.argv[5]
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
    n = len(Q) - 1
    cur = words[:, J * k:J * (k + 1)]
    written = [sel + j * brot + b for j in range(J) for b in range(brot - 1)]
    windex = {q: i for i, q in enumerate(written)}
    target = {q: col(((cur[:, (q - sel) // brot] ^ prev[:, (q - sel) // brot]) >> ((q - sel) % brot)) & 1)
              for q in written}

    def bit(f, h, l):
        return (f >> (16 * h + l)) & 1

    def split(f):
        """Off P: f(h, l) = H(h) + L(l); returns (L as n bits over Q[1:], H as NB-1 bits over banks 1..),
        both modulo constants, or raises if f is not rank 0 off P."""
        H = [bit(f, h, l0) for h in range(NB)]
        L = [bit(f, 0, l) ^ bit(f, 0, l0) for l in Q]
        for h in range(NB):
            for i, l in enumerate(Q):
                if bit(f, h, l) != H[h] ^ L[i]:
                    raise ValueError("a form of rank > 0 off P")
        y = sum(L[i + 1] << i for i in range(n))
        hb = sum((H[h] ^ H[0]) << (h - 1) for h in range(1, NB))
        return y, hb

    def mixed(f):
        """The mixed part of f off P: an n x (NB-1) matrix, as NB-1 ints over n bits (row per bank coord)."""
        rows = [0] * (NB - 1)
        for h in range(1, NB):
            for i in range(1, len(Q)):
                l = Q[i]
                m = bit(f, h, l) ^ bit(f, 0, l) ^ bit(f, h, l0) ^ bit(f, 0, l0)
                if m:
                    rows[h - 1] |= 1 << (i - 1)
        return rows

    prods = []   # (y1, H_G, y2, H_F, written fed)
    for st in steps:
        if st[0] == 's':
            _, tgt, a, na, b, nb_, fan = st
            F = full if na else 0
            for q in a:
                F ^= val[q]
            G = full if nb_ else 0
            for q in b:
                G ^= val[q]
            fed = [q for q in [tgt] + list(fan) if q in windex]
            if tgt < first and fed and "--tensor-only" not in sys.argv:
                yF, hF = split(F)
                yG, hG = split(G)
                prods.append((yF, hG, yG, hF, fed))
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
    # the written bits' off-P mixed targets, and a basis of them
    T = {q: mixed(target[q]) for q in written}
    flat = {q: sum(r << (n * hb) for hb, r in enumerate(T[q])) for q in written}
    piv, basis, comb = {}, [], {}
    for q in written:
        v, tag = flat[q], 0
        while v:
            p = v.bit_length() - 1
            if p in piv:
                v ^= piv[p][0]
                tag ^= piv[p][1]
            else:
                piv[p] = (v, tag ^ (1 << len(basis)))
                basis.append(q)
                break
        else:
            comb[q] = tag   # q = sum of the basis outputs in tag
    b = len(basis)
    bidx = {q: i for i, q in enumerate(basis)}
    # fan-outs over the basis; check each product's fed set respects the relations
    bad = 0
    pf = []
    for yF, hG, yG, hF, fed in prods:
        s = 0
        for q in fed:
            if q in bidx:
                s |= 1 << bidx[q]
        # the written bits a fan-out s reaches through the relations
        reach = set(q for q in basis if (s >> bidx[q]) & 1)
        for q, tag in comb.items():
            if bin(tag & s).count('1') & 1:
                reach.add(q)
        if reach != set(fed):
            bad += 1
        pf.append((yF, hG, yG, hF, s))
    nb1 = NB - 1
    # the tensor: row r (bank coord) over cells t + n*o
    rows = []
    for r in range(nb1):
        v = 0
        for o, q in enumerate(basis):
            v |= T[q][r] << (n * o)
        rows.append(v)
    # check: the products' mixed parts sum to the tensor
    acc = [0] * nb1
    for yF, hG, yG, hF, s in pf:
        for o in range(b):
            if (s >> o) & 1:
                for r in range(nb1):
                    m = (yF if (hG >> r) & 1 else 0) ^ (yG if (hF >> r) & 1 else 0)
                    acc[r] ^= m << (n * o)
    covered = acc == rows

    def rank(vs):
        pv = {}
        for v in vs:
            while v:
                p = v.bit_length() - 1
                if p in pv:
                    v ^= pv[p]
                else:
                    pv[p] = v
                    break
        return len(pv)
    feats = []
    for yF, hG, yG, hF, s in pf:
        for y in (yF, yG):
            if y:
                feats.append(sum(y << (n * o) for o in range(b) if (s >> o) & 1))
    with open(out, 'w') as f:
        f.write(f"{n} {b} {nb1} {len(pf)}\n")
        for v in rows:
            f.write(''.join('1' if (v >> c) & 1 else '0' for c in range(n * b)) + "\n")
        for yF, hG, yG, hF, s in pf:
            f.write(f"{yF} {yG} {s} " + ''.join('1' if (hG >> r) & 1 else '0' for r in range(nb1)) + " "
                    + ''.join('1' if (hF >> r) & 1 else '0' for r in range(nb1)) + "\n")
    if "--kills" in sys.argv:
        out2 = sys.argv[sys.argv.index("--kills") + 1]
        with open(out2, 'w') as g:
            g.write(f"{n} {b} {nb1} {NB} 16 {A} {J} {k} {brot} {sel}\n")
            for h in range(NB):    # the bank indicator: bank coords are H(h) ^ H(0), h = 1..
                v = [0] * (nb1 + 1)
                for h2 in range(1, NB):
                    v[h2] = int((h2 == h) ^ (0 == h))
                g.write(''.join(map(str, v)) + "\n")
            for l in range(16):    # the low indicator on Q: coords are L(l') ^ L(l0), l' in Q[1:]
                v = [0] * (n + 1)
                if l in Q:
                    for i, l2 in enumerate(Q[1:]):
                        v[i + 1] = int((l2 == l) ^ (l0 == l))
                g.write(''.join(map(str, v)) + "\n")
            for q in basis:        # the written bits a basis output's products reach
                reach = [q] + [q2 for q2, tag in comb.items() if (tag >> bidx[q]) & 1]
                g.write(f"{len(reach)} " + ' '.join(map(str, reach)) + "\n")
            for v in rows:
                g.write(''.join('1' if (v >> c) & 1 else '0' for c in range(n * b)) + "\n")
    print(json.dumps(dict(plan=plan, k=k, P=P, n=n, outputs=b, relations=len(comb), products=len(pf),
                          fanouts_against_relations=bad, products_cover_tensor=covered, rank_W=rank(rows),
                          features=len(feats), span_features=rank(feats), cells=n * b,
                          distinct_fanouts=len({p[4] for p in pf}))))


if __name__ == "__main__":
    main()
