#!/usr/bin/env python3
"""point_check.py: a point-stage solution checked against the loader itself (lane dfthcsos2; item 0).

    point_check.py <loaders.npz> <dead.npy> <instance.json> <result.txt>

The result is gen_dfthcsos_point_stage's: a label b(h) in F_2^4 for every bank of the special column and the shifts
(s, t over the products other than the active corrections, r over the 30 written bits) at the five basis labels X = 0000,
e1 = 1000, e2 = 0100, e3 = 0010, Z = 0001; every other label's shifts are their affine combination. This check does not
use the instance's rows: it takes the loader's own arrays (gpj_decode.py), forms every product's factors at every bank
of the column (the bank part from the loader's bank features, the shift from the solution), adds the rests' bank parts
and the solution's r, and compares with the loader's written bits on every live cell. What is left must lie in the
span of the active corrections' masks (their free bank parts give one free bit a bank along each), bank by bank.
Prints the banks that hold and the mixed-feature reads the solution implies (4 bits a side a product: the point
stage's realization: B_g(h) = b_g(h), factor reads a_i, low value at the column c_i).
"""
import json
import sys

import numpy as np

BANKF = list(range(5, 12)) + list(range(17, 85))


def in_span(vecs, target):
    """is target (uint8 vector) in the GF(2) span of vecs"""
    rows = [v.copy() for v in vecs] + [target.copy()]
    A = np.array(rows, dtype=np.uint8) if rows else np.zeros((1, len(target)), dtype=np.uint8)
    m = len(vecs)
    piv_rows = []
    B = A[:m].copy()
    t = A[m].copy()
    r = 0
    for c in range(B.shape[1] if m else 0):
        rows_c = [i for i in range(r, m) if B[i, c]]
        if not rows_c:
            continue
        p = rows_c[0]
        B[[r, p]] = B[[p, r]]
        for i in range(m):
            if i != r and B[i, c]:
                B[i] ^= B[r]
        piv_rows.append((r, c))
        r += 1
    for (i, c) in piv_rows:
        if t[c]:
            t ^= B[i]
    return not t.any()


def main():
    D = np.load(sys.argv[1])
    DEAD = np.load(sys.argv[2])
    side = json.load(open(sys.argv[3]))
    res = open(sys.argv[4]).read().split('\n')
    k, c, nb, P = map(int, res[0].split())
    labels = res[1].split()
    basis = {}
    for line in res[2:]:
        if not line.strip():
            continue
        name, s, t, r = line.split()
        basis[name] = (np.array([int(x) for x in s], dtype=np.uint8), np.array([int(x) for x in t], dtype=np.uint8),
                       np.array([(int(r) >> o) & 1 for o in range(30)], dtype=np.uint8))
    assert k == side['loader'] and c == side['column'] and nb == side['banks']
    normal, active = side['normal'], side['active']
    assert len(normal) == P
    U, V, M, R, F, T = (D[f'{x}_{k}'] for x in 'U V M R F T'.split())
    X = basis['X']

    def at(L):
        s, t, r = (v.copy() for v in X)
        for j, name in enumerate(['e1', 'e2', 'e3', 'Z'][:len(L)]):
            if L[j] == '1':
                s ^= basis[name][0] ^ X[0]
                t ^= basis[name][1] ^ X[1]
                r ^= basis[name][2] ^ X[2]
        return s, t, r
    good, bad = 0, []
    for h in range(nb):
        a = 16 * h + c
        f = F[BANKF, a].astype(np.int64)
        al = (U[:, BANKF].astype(np.int64) @ f) & 1
        be = (V[:, BANKF].astype(np.int64) @ f) & 1
        rest_bank = (R[:, BANKF].astype(np.int64) @ f) & 1
        s, t, r = at(labels[h])
        out = rest_bank.astype(np.uint8) ^ r
        for i, p in enumerate(normal):
            if (al[p] ^ s[i]) & (be[p] ^ t[i]):
                out ^= M[p]
        live = np.array([not DEAD[a, 5 * k + o // 6] for o in range(30)])
        resid = (out ^ T[:, a])[live]
        if in_span([M[p][live] for p in active] + [np.array(m, dtype=np.uint8)[live] for m in side.get('tails', [])], resid):
            good += 1
        else:
            bad.append(h)
    print(f'loader {k} column {c}: {good} of {nb} banks hold on every live written bit (rebuilt from the loader){"" if not bad else "; failing banks " + str(bad)}')
    # the realization: per product side, the low value at c and the four mixed reads
    names = [n for n in ('e1', 'e2', 'e3', 'Z') if n in basis]
    reads_u = np.array([[X[0][i]] + [basis[n][0][i] ^ X[0][i] for n in names] for i in range(P)])
    reads_v = np.array([[X[1][i]] + [basis[n][1][i] ^ X[1][i] for n in names] for i in range(P)])
    lab = np.array([[int(x) for x in L] for L in labels])
    print(f'realization ({len(labels[0])} mixed features, {len(side.get("tails", []))} tails of ours): mixed features B_g = the label bits ({lab.sum(axis=0).tolist()} banks set); '
          f'products reading a mixed feature: u side {int(reads_u[:, 1:].any(axis=1).sum())}, v side {int(reads_v[:, 1:].any(axis=1).sum())} of {P}')
    return 0 if good == nb else 1


if __name__ == '__main__':
    sys.exit(main())
