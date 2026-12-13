#!/usr/bin/env python3
"""point_check_ours.py: a point-stage solution of OUR loader checked from the table and the cover (lane dfthcsos2).

    point_check_ours.py <words.npy> <dead.npy> <cover.json> <instance.json> <result.txt> [--written]

The cover is dqi2's stage A (products (L(y1) + H(a2)) (L(y2) + H(a1)), outputs over the basis, cells set); the
instance JSON is point_ours.py's (which products are normal, which serve as corrections, the tails' masks); the result
is gen_dfthcsos_point_stage's (labels, and the shifts at the basis labels). Independently of the instance's rows:
for every bank h of the special column c, every normal product's factors are its bank parts H(a2)(h), H(a1)(h) plus the
solution's shifts at h's label; the rests' bank parts come from the reference point l0, where the cover holds with
zero low parts: rest_o(h) = T_o(16 h + l0) + sum over products reaching o of H(a2)(h) H(a1)(h) (constants go to r).
What is left on the live written bits must lie in the span of the corrections' and tails' masks (a free bit a bank
along each). Prints the banks that hold.
"""
import json
import sys

import os

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from point_ours import involved_bits  # noqa: E402


def in_span(vecs, t):
    vecs = [v.copy() for v in vecs]
    t = t.copy()
    piv = []
    for v in vecs:
        for (pv, pc) in piv:
            if v[pc]:
                v ^= pv
        nz = np.nonzero(v)[0]
        if len(nz):
            piv.append((v, nz[0]))
    for (pv, pc) in piv:
        if t[pc]:
            t ^= pv
    return not t.any()


def main():
    words, dead = np.load(sys.argv[1]).astype(np.int64), np.load(sys.argv[2]).astype(bool)
    cv, side = json.load(open(sys.argv[3])), json.load(open(sys.argv[4]))
    res = open(sys.argv[5]).read().split('\n')
    k, c, nb, P = map(int, res[0].split())
    labels = res[1].split()
    basis = {}
    for line in res[2:]:
        if line.strip():
            name, s, t, r = line.split()
            basis[name] = (np.array([int(x) for x in s], dtype=np.uint8), np.array([int(x) for x in t], dtype=np.uint8),
                           np.array([(int(r) >> o) & 1 for o in range(30)], dtype=np.uint8))
    assert k == cv['loader'] == side['loader'] and c == side['column']
    J, brot, sel = cv['J'], cv['brot'], cv['sel']
    l0 = cv['reference_low_point']
    prev = words[:, J * (k - 1):J * k]
    cur = words[:, J * k:J * (k + 1)]
    T = np.array([((cur[:, j] ^ prev[:, j]) >> b) & 1 for j in range(J) for b in range(brot - 1)], dtype=np.uint8)
    reach = [[6 * ((q - sel) // brot) + (q - sel) % brot for q in qs] for qs in cv['basis_output_written_bits']]
    if '--written' not in sys.argv:                     # the dead cells the cover's kills set (unless the words carry them)
        for cell in cv['cells_set']:
            if cell['address'] >= T.shape[1]:
                continue
            for q in reach[cell['output']]:
                T[q, cell['address']] ^= 1
    inv = involved_bits(words, k) | involved_bits(words, k + 1)   # free: dead words, bits in no relation of k or k+1
    prods = cv['products']
    Hb = lambda bits: np.array([0] + [int(x) for x in bits], dtype=np.uint8)
    al = np.array([Hb(p['a2']) for p in prods])       # F's bank part
    be = np.array([Hb(p['a1']) for p in prods])       # G's bank part
    M = np.zeros((len(prods), 30), dtype=np.uint8)
    for i, p in enumerate(prods):
        outs = json.loads(p['outputs']) if isinstance(p['outputs'], str) else p['outputs']
        for o in outs:
            for q in reach[o]:
                M[i, q] ^= 1
    normal = side['normal']
    assert len(normal) == P
    free = [M[i] for i in side['active']] + [np.array(m, dtype=np.uint8) for m in side['tails']]
    X = basis['X']
    names = [n for n in ('e1', 'e2', 'e3', 'Z')]

    def at(L):
        s, t, r = (v.copy() for v in X)
        for j, nm in enumerate(names[:len(L)]):
            if L[j] == '1':
                s ^= basis[nm][0] ^ X[0]
                t ^= basis[nm][1] ^ X[1]
                r ^= basis[nm][2] ^ X[2]
        return s, t, r
    good, bad = 0, []
    for h in range(nb):
        s, t, r = at(labels[h])
        rest = T[:, 16 * h + l0].copy()
        for i in range(len(prods)):
            if al[i, h] & be[i, h]:
                rest ^= M[i]
        out = rest ^ r
        for j, i in enumerate(normal):
            if (al[i, h] ^ s[j]) & (be[i, h] ^ t[j]):
                out ^= M[i]
        live = np.array([inv[q] or not dead[16 * h + c, J * k + q // 6] for q in range(30)])
        resid = (out ^ T[:, 16 * h + c])[live]
        if in_span([m[live] for m in free], resid):
            good += 1
        else:
            bad.append(h)
    print(f'loader {k} column {c}: {good} of {nb} banks hold on every live written bit (from the table and the cover; '
          f'{len(labels[0])} mixed features, {len(side["tails"])} tails){"" if not bad else "; failing " + str(bad)}')
    return 0 if good == nb else 1


if __name__ == '__main__':
    sys.exit(main())
