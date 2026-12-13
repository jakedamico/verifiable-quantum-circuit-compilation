#!/usr/bin/env python3
"""point_linear.py: one point of a loader solved with K free helpers by one linear solve (lane dfthcsos2; item 0 (b)).

    point_linear.py <instance.json> --K 12 [--seed 1] [--outputs basis|all] [--words words.npy --k K]

The instance is flouro_instance.py's (a public loader's cover at one point: products with hf, hg = the value at the
point of the qubits that do not deviate, outs over the written bits, rhs). Its deviating qubits are replaced by K free
helpers: delta_p AND u_q, u_q any bank function (one AND each), so u_q(h) is a free bit at every bank. Fix u (random),
each F side's reads alpha_F and spill s_F (zero); then every equation
    sum over products i into o of [hf_i a_G + hg_i a_F + a_F a_G](h) + s_o + sum_q beta_{o,q} u_q(h) = rhs_o(h),
    a_F = s_F + alpha_F . u(h),  a_G = s_G + alpha_G . u(h),
is linear in the G sides' reads alpha_G and spills s_G and each output's beta and s_o. One GF(2) solve over every bank
decides the point. With --outputs basis only the batch's basis outputs are imposed (the relation outputs follow when each
takes the XOR of its basis outputs' beta and its fan-outs are consistent, which a cover's are off the points); with all,
all 30. Prints whether it solved, and checks a solution by direct evaluation.
"""
import argparse
import json

import numpy as np


def gf2_solve(A, b):
    """one solution x of A x = b over GF(2), or None. A: m x n uint8, b: m uint8."""
    A = A.copy()
    b = b.copy()
    m, n = A.shape
    piv = []
    r = 0
    for c in range(n):
        if r == m:
            break
        rows = np.nonzero(A[r:, c])[0]
        if len(rows) == 0:
            continue
        p = r + rows[0]
        if p != r:
            A[[r, p]] = A[[p, r]]
            b[[r, p]] = b[[p, r]]
        hit = np.nonzero(A[:, c])[0]
        hit = hit[hit != r]
        A[hit] ^= A[r]
        b[hit] ^= b[r]
        piv.append(c)
        r += 1
    if b[r:].any():
        return None, r
    x = np.zeros(n, dtype=np.uint8)
    for i, c in enumerate(piv):
        x[c] = b[i]
    return x, r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('instance')
    ap.add_argument('--K', type=int, default=12)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--outputs', default='all', choices=['all', 'basis'])
    ap.add_argument('--basis', default=None, help='comma list of the output indices to impose (with --outputs basis)')
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    inst = json.load(open(a.instance))
    H, O, K = inst['banks'], inst['outputs'], a.K
    bv = lambda s: np.array([c == '1' for c in s], dtype=np.uint8)
    prods = inst['products']
    P = len(prods)
    HF = np.array([bv(p['hf']) for p in prods])          # P x H
    HG = np.array([bv(p['hg']) for p in prods])
    R = np.array([bv(s) for s in inst['rhs']])           # O x H
    outs = [set(p['outs']) for p in prods]
    rows_o = list(range(O)) if a.outputs == 'all' else [int(x) for x in a.basis.split(',')]
    U = rng.integers(0, 2, size=(K, H), dtype=np.uint8)   # the helpers' values at the point
    aF = np.zeros((P, H), dtype=np.uint8)                  # F sides read nothing, spill 0
    # unknowns: alpha_G (P x K), s_G (P), beta (O x K), s_o (O)
    nA, nS, nB = P * K, P, O * K
    n = nA + nS + nB + O
    m = len(rows_o) * H
    A = np.zeros((m, n), dtype=np.uint8)
    b = np.zeros(m, dtype=np.uint8)
    for ri, o in enumerate(rows_o):
        for h in range(H):
            row = ri * H + h
            rhs = R[o, h]
            for i in range(P):
                if o not in outs[i]:
                    continue
                cg = HF[i, h] ^ aF[i, h]                    # coefficient of a_G
                if cg:
                    A[row, nA + i] ^= 1                     # s_G
                    for q in range(K):
                        if U[q, h]:
                            A[row, i * K + q] ^= 1          # alpha_G[i, q]
                rhs ^= HG[i, h] & aF[i, h]
            for q in range(K):
                if U[q, h]:
                    A[row, nA + nS + o * K + q] ^= 1        # beta[o, q]
            A[row, nA + nS + nB + o] ^= 1                   # s_o
            b[row] = rhs
    x, rank = gf2_solve(A, b)
    print(f'{a.instance.split("/")[-1]}: K {K}, outputs imposed {len(rows_o)}, equations {m}, unknowns {n}, rank {rank}: '
          f'{"SOLVED" if x is not None else "no solution"}', flush=True)
    if x is None:
        return
    # direct check
    alphaG = x[:nA].reshape(P, K)
    sG = x[nA:nA + nS]
    beta = x[nA + nS:nA + nS + nB].reshape(O, K)
    so = x[nA + nS + nB:]
    aG = (sG[:, None] ^ ((alphaG @ U) & 1)).astype(np.uint8)
    held = 0
    for o in rows_o:
        e = np.zeros(H, dtype=np.uint8)
        for i in range(P):
            if o in outs[i]:
                e ^= (HF[i] & aG[i]) ^ (HG[i] & aF[i]) ^ (aF[i] & aG[i])
        e ^= so[o] ^ ((beta[o] @ U) & 1).astype(np.uint8)
        held += not (e ^ R[o]).any()
    print(f'  checked: {held} of {len(rows_o)} outputs hold at every bank; reads used: {int(alphaG.sum())} G-side, {int(beta.sum())} output', flush=True)


if __name__ == '__main__':
    main()
