#!/usr/bin/env python3
"""The 68-AND cache's full condition on one compiled 4|7 loader plan (lane dfthcsos2, pricing).

V (a set of the 77 banks, bank 76 in it, |V| even, XOR of indices 0) must make every written bit's
V-sum the same at low points 0, 1, 2 (the past-table cells fix the rest), AND for every written bit o:
sum over h in V of [target_o + sum of the products feeding o] at (low point 0, bank h) = 0 (ThemBones'
tau = kappa: the output layer's correction then lies in U). All linear in V for a fixed plan. Prints
the dimension of the solution space with the first conditions alone and with all of them (-1: none).
    c4price.py <plan> <words.npy> <k>
"""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sim38 import parse

plan, words_file, k = sys.argv[1], sys.argv[2], int(sys.argv[3])
meta, wires, steps = parse(plan)
sel, J, brot = meta['sel'], meta['J'], meta['brot']
words = np.load(words_file); A = words.shape[0]; full = (1 << A) - 1
NB = (A + 15) // 16
col = lambda v: int.from_bytes(np.packbits(np.asarray(v, dtype=np.uint8), bitorder='little').tobytes(), 'little') & full
addr = np.arange(A)
val = [0] * 128
for i in range(sel): val[i] = col((addr >> i) & 1)
prev = words[:, J * (k - 1):J * k]
for j in range(J):
    for b in range(brot): val[sel + j * brot + b] = col((prev[:, j] >> b) & 1)
for s_, d in wires: val[d] ^= val[s_]
first = sel + J * brot
cur = words[:, J * k:J * (k + 1)]
x = cur ^ prev
target = {}
for j in range(J):
    for b in range(brot - 1):
        target[sel + j * brot + b] = col((x[:, j] >> b) & 1)
fed = {q: 0 for q in target}     # XOR of the values of the products fanned into each written qubit
for st in steps:
    if st[0] == 's':
        _, tgt, a, na, b, nb_, fan = st
        F = full if na else 0
        for q in a: F ^= val[q]
        G = full if nb_ else 0
        for q in b: G ^= val[q]
        Pv = F & G
        for q in [tgt] + list(fan):
            if q in fed: fed[q] ^= Pv
        val[tgt] ^= Pv
        for q in fan: val[q] ^= Pv
    elif st[0] == 'c':
        for q in st[2]: val[q] ^= val[st[1]]
    elif st[0] == 'l':
        _, tgt, neg, srcs = st
        if neg: val[tgt] ^= full
        for q in srcs: val[tgt] ^= val[q]
    else:
        val[st[1]] = 0
def at(f, l, h):
    a = 16 * h + l
    return (f >> a) & 1 if a < A else 0
def rank_solve(rows, nvar, one):
    piv = {}
    for m, b in rows + [(1 << one, 1)]:
        while m:
            p = m.bit_length() - 1
            if p in piv:
                pm, pb = piv[p]; m ^= pm; b ^= pb
            else:
                piv[p] = (m, b); break
        else:
            if b: return -1
    return nvar - len(piv)
base = [((1 << NB) - 1, 0)] + [(sum(1 << h for h in range(NB) if (h >> i) & 1), 0) for i in range(7)]
for q, f in target.items():
    for l in (1, 2):
        base.append((sum(1 << h for h in range(NB) if at(f, l, h) ^ at(f, 0, h)), 0))
extra = []
for q, f in target.items():
    D = f ^ fed[q]
    extra.append((sum(1 << h for h in range(NB) if at(D, 0, h)), 0))
print(f'loader {k}: V space {rank_solve(base, NB, NB - 1)}; with tau = kappa on all {len(extra)} written bits: {rank_solve(base + extra, NB, NB - 1)}')
