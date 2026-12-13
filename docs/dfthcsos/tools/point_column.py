#!/usr/bin/env python3
"""point_column.py: one special column of a goodpjw2008 loader as a point-stage instance (lane dfthcsos2; item 0).

    point_column.py <loaders.npz> <dead.npy> <k> <column index 0|1> <out.txt> [--tails N] [--seed S]
                                                                          (writes out.txt and out.json)

The loaders are gpj_decode.py's; dead.npy is dead_words.py's map of the loaders' word table. At the special column c,
every product's factors are bank functions plus a shift: u_i = alpha_i(h) + s_i(b(h)), v_i = beta_i(h) + t_i(b(h)), where
b(h) in F_2^4 is the bank's label (the 4 mixed features [LOW == c] B_g, B_g(h) = b_g(h)) and s_i, t_i are affine functions
of the label (the factor's low value at c and its reads of the mixed features); each output's rest likewise gets r_o(b).
With y(h) = T(h) + rest_bank(h) + M^T (alpha o beta)(h), bank h needs
    M^T (alpha o t + s o beta + s o t)(b(h)) + r(b(h)) = y(h)        on its live written bits.
Fixed (stage A): the masks, alpha and beta, the rests' bank parts. Hidden (the point stage's unknowns): labels, s, t, r.
The corrections active at c (a rank-one product's or a tail's free bank part, as goodpjw2008 allocate them) give a free
bit per bank along their masks; they are projected out: each bank keeps the combinations nu of its live outputs that
annihilate the active masks. Text format for point_stage.cc:
    k c nb P                       (P: the products other than the active corrections)
    P masks (30-bit)
    per bank: y alpha beta nrows nu_1 .. nu_nrows   (alpha, beta: P-bit hex, product i at bit i)
The JSON keeps what the final check needs: the product numbering, the corrections, the dead cells, their labels.
--tails N adds N tails of our own at this column (a product whose factors are both pure bank functions off the special
columns: one Toffoli, a free bit a bank along its mask): masks chosen greedily, each the product mask that removes the
most equations over all banks, so N prices what N more Toffolis buy at the column.
"""
import json
import sys

import numpy as np

BANKF = list(range(5, 12)) + list(range(17, 85))
LOWF = [0] + list(range(1, 5)) + list(range(12, 17)) + list(range(85, 91))


def kernel_rows(Mm):
    """basis of {nu : nu @ Mm = 0} over GF(2); Mm: m x q uint8"""
    m = Mm.shape[0]
    A = Mm.T.copy() % 2
    q = A.shape[0]
    piv, r = [], 0
    for c in range(m):
        if r == q:
            break
        rows = np.nonzero(A[r:, c])[0]
        if len(rows) == 0:
            continue
        p = r + rows[0]
        A[[r, p]] = A[[p, r]]
        hit = np.nonzero(A[:, c])[0]
        hit = hit[hit != r]
        A[hit] ^= A[r]
        piv.append(c)
        r += 1
    out = []
    for f in [c for c in range(m) if c not in piv]:
        v = np.zeros(m, dtype=np.uint8)
        v[f] = 1
        for i, c in enumerate(piv):
            v[c] = A[i, f]
        out.append(v)
    return out


def main():
    D = np.load(sys.argv[1])
    DEAD = np.load(sys.argv[2])
    k, ci, out = int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    ntails = int(sys.argv[sys.argv.index('--tails') + 1]) if '--tails' in sys.argv else 0
    U, V, M, R, B, cols, F, T = (D[f'{x}_{k}'] for x in 'U V M R B cols F T'.split())
    c = int(cols[ci])
    P = len(U)
    nb = 77 if c < 3 else 76
    reg = [x for x in range(16) if x not in cols]
    mix = list(range(91 + 4 * ci, 95 + 4 * ci))
    addrs = 16 * np.arange(nb) + c
    Fb = F[BANKF][:, addrs]
    al = ((U[:, BANKF].astype(np.int64) @ Fb) & 1).astype(np.uint8)
    be = ((V[:, BANKF].astype(np.int64) @ Fb) & 1).astype(np.uint8)
    rb = ((R[:, BANKF].astype(np.int64) @ Fb) & 1).astype(np.uint8)
    Fl = F[LOWF][:, :16]
    q1 = (U[:, LOWF].astype(np.int64) @ Fl) & 1
    q2 = (V[:, LOWF].astype(np.int64) @ Fl) & 1
    cu = (q1[:, reg] == q1[:, reg[:1]]).all(axis=1)
    cv = (q2[:, reg] == q2[:, reg[:1]]).all(axis=1)
    lab = B[4 * ci:4 * ci + 4, :nb].T
    sig = (q1[:, c][None, :] ^ ((lab.astype(np.int64) @ U[:, mix].T) & 1)).astype(np.uint8)
    tau = (q2[:, c][None, :] ^ ((lab.astype(np.int64) @ V[:, mix].T) & 1)).astype(np.uint8)
    # their corrections active here: a side constant on the regular columns, shifted to its complement at every bank
    active = [i for i in range(P) if (cu[i] and (sig[:, i] ^ q1[i, reg[0]]).all()) or (cv[i] and (tau[:, i] ^ q2[i, reg[0]]).all())]
    normal = [i for i in range(P) if i not in active]
    y = (T[:, addrs] ^ rb ^ ((M.T.astype(np.int64) @ (al & be)) & 1)).astype(np.uint8)
    live = np.ones((30, nb), dtype=bool)
    for j in range(5):
        live[6 * j:6 * j + 6, DEAD[addrs, 5 * k + j]] = False
    bit = lambda v: sum(int(x) << i for i, x in enumerate(v))
    lines = [f'{k} {c} {nb} {len(normal)}', ' '.join(str(bit(M[i])) for i in normal)]
    # our own tails: greedy masks among the products' masks, each removing the most equations summed over the banks
    def total_eq(masks):
        tot = 0
        for h in range(nb):
            lv = np.nonzero(live[:, h])[0]
            Mm = np.array([m[lv] for m in masks], dtype=np.uint8).T if masks else np.zeros((len(lv), 0), dtype=np.uint8)
            tot += len(kernel_rows(Mm)) if masks else len(lv)
        return tot
    corr = [M[i].astype(np.uint8) for i in active]
    tails = []
    for _ in range(ntails):
        best = None
        for m in {tuple(M[i]) for i in normal}:
            t = total_eq(corr + tails + [np.array(m, dtype=np.uint8)])
            if best is None or t < best[0]:
                best = (t, np.array(m, dtype=np.uint8))
        tails.append(best[1])
    neq = []
    for h in range(nb):
        lv = np.nonzero(live[:, h])[0]
        allc = corr + tails
        Mm = np.array([m[lv] for m in allc], dtype=np.uint8).T if allc else np.zeros((len(lv), 0), dtype=np.uint8)
        nus = kernel_rows(Mm) if allc else [np.eye(len(lv), dtype=np.uint8)[i] for i in range(len(lv))]
        full = []
        for v in nus:
            w = np.zeros(30, dtype=np.uint8)
            w[lv] = v
            full.append(bit(w))
        neq.append(len(full))
        lines.append(f'{bit(y[:, h])} {bit(al[normal, h]):x} {bit(be[normal, h]):x} {len(full)} ' + ' '.join(map(str, full)))
    open(out, 'w').write('\n'.join(lines) + '\n')
    side = {'loader': k, 'column': c, 'column_index': ci, 'banks': nb, 'products': P, 'normal': normal, 'active': active,
            'dead_cells': int((~live).sum()), 'equations_per_bank': neq,
            'tails': [[int(x) for x in m] for m in tails],
            'their_labels': [''.join(map(str, l)) for l in lab]}
    json.dump(side, open(out.rsplit('.', 1)[0] + '.json', 'w'))
    print(f'loader {k} column {c}: {nb} banks, {len(normal)} products with hidden shifts, corrections {active} + {len(tails)} tails, '
          f'{int((~live).sum())} dead cells; equations per bank (with the 6 relation rows): '
          f'{sorted(set(neq))} -> {out}')


if __name__ == '__main__':
    main()
