#!/usr/bin/env python3
"""bank_anneal.py: the point stage with free helpers, solved bank by bank (lane dfthcsos2; item 0, half (b)).

    bank_anneal.py <instance.json> [--K 6] [--steps 5000] [--seed 1] [--t0 2] [--t1 0.05]

The structure read in goodpjw2008's loaders (lane-dfthcsos2.md): K helpers at the point, each delta_p times a FREE
bank function B_g (one AND each), so B_g(h) is a free bit at every bank h. With global unknowns fixed (each form's
reads r of the helpers and its spill s, each output's fans t and spill), bank h's equations
    sum over products i into o of [hf_i a_G + hg_i a_F + a_F a_G](h) + s_o + t_o . B(h) = rhs_o(h),
    a_F = s_F + r_F . B(h),   for every output o,
are quadratic in the K local bits B(h) only: brute force over 2^K decides whether bank h is solvable. The objective
is the number of solvable banks (of the instance's banks); every bank solvable = every cell of the point holds.
The globals are annealed. The instance is gen_dfthcsos_piggy_price --dump's or flouro_e2.py's (hf, hg, outs, rhs;
its merged directions and helpers are ignored: the K free helpers replace them).
"""
import argparse
import json
import math

import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('instance')
    ap.add_argument('--K', type=int, default=6)
    ap.add_argument('--steps', type=int, default=5000)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--t0', type=float, default=8.0)
    ap.add_argument('--t1', type=float, default=0.3)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    inst = json.load(open(a.instance))
    H, O, K = inst['banks'], inst['outputs'], a.K
    bv = lambda s: np.array([c == '1' for c in s], dtype=np.uint8)
    prods = inst['products']
    P = len(prods)
    HF = np.array([bv(p['hf']) for p in prods])
    HG = np.array([bv(p['hg']) for p in prods])
    M = np.zeros((O, P), dtype=np.uint8)
    for i, p in enumerate(prods):
        M[p['outs'], i] = 1
    R = np.array([bv(s) for s in inst['rhs']])
    B = np.array([[(b >> g) & 1 for g in range(K)] for b in range(1 << K)], dtype=np.uint8)   # 2^K x K
    # globals
    rF = np.zeros((P, K), dtype=np.uint8)
    rG = np.zeros((P, K), dtype=np.uint8)
    sF = np.zeros(P, dtype=np.uint8)
    sG = np.zeros(P, dtype=np.uint8)
    t = np.zeros((O, K), dtype=np.uint8)
    so = np.zeros(O, dtype=np.uint8)
    MT = M.astype(np.int32)

    def solvable():
        """(banks solvable, total violations: per bank the fewest violated equations over its 2^K assignments)"""
        aF = (sF[None, :] ^ ((B @ rF.T) & 1)).astype(np.uint8)    # 2^K x P
        aG = (sG[None, :] ^ ((B @ rG.T) & 1)).astype(np.uint8)
        least = np.full(H, O + 1, dtype=np.int32)
        tb = ((B @ t.T) & 1).astype(np.uint8)                       # 2^K x O
        for b in range(1 << K):
            T = (HF * aG[b][:, None]) ^ (HG * aF[b][:, None]) ^ (aF[b] & aG[b])[:, None]   # P x H
            E = ((MT @ T) & 1).astype(np.uint8) ^ so[:, None] ^ tb[b][:, None] ^ R          # O x H
            least = np.minimum(least, E.sum(axis=0))
        return int((least == 0).sum()), int(least.sum())

    score = lambda r: r[0] * 1000 - r[1]        # banks solvable first, then fewer violations
    cur = solvable()
    best = cur
    print(f'{a.instance.split("/")[-1]}: products {P}, outputs {O}, banks {H}, K {K}; start: {cur[0]} banks solvable, {cur[1]} violations', flush=True)
    arrays = [(rF, P * K), (rG, P * K), (sF, P), (sG, P), (t, O * K), (so, O)]
    total = sum(n for _, n in arrays)
    for step in range(a.steps):
        T_ = a.t0 * (a.t1 / a.t0) ** (step / max(1, a.steps - 1))
        x = rng.integers(total)
        for arr, n in arrays:
            if x < n:
                break
            x -= n
        idx = np.unravel_index(x, arr.shape)
        arr[idx] ^= 1
        new = solvable()
        d = score(new) - score(cur)
        if d >= 0 or rng.random() < math.exp(d / T_):
            cur = new
            if score(cur) > score(best):
                best = cur
        else:
            arr[idx] ^= 1
        if step % 500 == 0:
            print(f'step {step}: T {T_:.3f}, current {cur}, best {best} (banks solvable, violations) of {H} banks', flush=True)
    print(f'best: {best[0]} of {H} banks solvable, {best[1]} violations left (of {O * H} equations)', flush=True)


if __name__ == '__main__':
    main()
