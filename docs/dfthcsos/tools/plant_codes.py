"""Choose the codes of planted relations for a table, before rounding: the residue of each word's low bits.

    runs/dfthcsos/venv-gpu/bin/python -I docs/dfthcsos/tools/plant_codes.py <continuous checkpoint.npz> <out.npz> \\
        --batches 2,3,4,6,8,9,10,12,13,14 [--batches1 ...] [--slots 0,1,2,3,4] [--J 5] [--low 4] [--bits 7]

A relation here (relations.py, plant_probe.py; the form of five of the six relations of every 4|7 batch of the
public table): bit j of w_{kJ+s} xor w_{(k-1)J+s} equals g(low(a)) xor h(high(a)) on every address a. --batches
lists the batches k whose bit-0 relations are planted (all slots in --slots), --batches1 and --batches2 those
whose bit-1 and bit-2 relations are; the words' residues are taken mod 2, 4 or 8 accordingly.

Costs: for every two-body angle the first-order damage of the nearest word with residue x (mod 2 or 4),
c_x = s * (theta - h * word_x)^2 with s = 4 |z_b|^2 m (angles.py; m the mass entering the angle), in the signed
range. One-body addresses (the first 76 rows) carry no cost here: their rows are rounded later, under the
same codes (their residues are written as onebody_res).

The loop: (1) given the separable functions, every address and slot takes its best sequence of residues along
the slot's columns s, s+J, ..., exactly (a dynamic program: in a relation batch the related bit is the previous
column's xor the separable function, every other bit is free); (2) given the residues, each relation's g and h
are refitted to the bits by weighted majority votes, an address weighted by the cheaper single flip at either
end. Kept: the best total of (1). Written: res (rows, 75) the residue per two-body angle (-1 where the angle is
in no relation), mod, onebody_res, the relations and their g, h, and the price: the nearest-word damage with
the codes against without (first order, before the staged rounding repairs most of both).
"""
import argparse, math, pathlib, sys, time
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402
import angles as A  # noqa: E402
import fit_gpu as F  # noqa: E402

N = D.N


def sensitivities(V, W, theta, tree):
    R, B, C = W.shape
    P = V[:, :, D.ROWS] * V[:, :, D.COLS] * D.PACKW
    X = np.einsum('rbc,rbp->rcp', W, P, optimize=True)
    K = np.einsum('rcp,rdp->rcd', X, X, optimize=True)
    z2 = np.einsum('rbc,rcd,rbd->rb', W, K, W, optimize=True).reshape(-1, 1)
    T, _ = A.tangents(theta, tree)
    return 4.0 * z2 * np.einsum('nip,nip->ni', T, T)


def residue_costs(theta, s, h, lo, hi, mod):
    """c[..., x]: first-order damage of the nearest word with residue x (mod `mod`) inside [lo, hi]."""
    x = theta / h
    out = np.empty(theta.shape + (mod,))
    for r in range(mod):
        w = mod * np.round((x - r) / mod) + r
        lo_r, hi_r = lo + (r - lo) % mod, hi - (hi - r) % mod
        w = np.clip(w, lo_r, hi_r)
        out[..., r] = s * (theta - h * w) ** 2
    return out


def weighted_separable(t, wt, lo, hi, nlo, nhi, g0=None, rounds=30):
    """g, h minimizing sum wt * [t != g[lo] ^ h[hi]] by alternating weighted majority votes."""
    g = np.zeros(nlo, dtype=bool) if g0 is None else g0[0].copy()
    h = np.zeros(nhi, dtype=bool) if g0 is None else g0[1].copy()
    for _ in range(rounds):
        r = t ^ g[lo]
        h_new = np.bincount(hi, wt * r, nhi) > np.bincount(hi, wt * ~r, nhi)
        r = t ^ h_new[hi]
        g_new = np.bincount(lo, wt * r, nlo) > np.bincount(lo, wt * ~r, nlo)
        if (g_new == g).all() and (h_new == h).all():
            break
        g, h = g_new, h_new
    return g, h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('out')
    ap.add_argument('--batches', required=True, help='batches k (>= 1) whose bit-0 relations are planted')
    ap.add_argument('--batches1', default='', help='batches k (>= 1) whose bit-1 relations are planted (residues mod 4)')
    ap.add_argument('--batches2', default='', help='batches k (>= 1) whose bit-2 relations are planted (residues mod 8; needs --batches1)')
    ap.add_argument('--slots', default='0,1,2,3,4')
    ap.add_argument('--J', type=int, default=5)
    ap.add_argument('--low', type=int, default=4)
    ap.add_argument('--bits', type=int, default=7)
    ap.add_argument('--tree')
    ap.add_argument('--iters', type=int, default=30)
    a = ap.parse_args()
    t0 = time.time()
    V, W = F.load_state(a.table)
    W = np.abs(W)
    tree = np.asarray(D.load_candidate(a.tree)['tree'], dtype=np.int64) if a.tree else A.default_tree()
    theta = A.encode_signed(V.reshape(-1, N), tree)                      # (n, 75)
    n, m = theta.shape
    h = math.pi / (1 << (a.bits - 1))
    lo_w, hi_w = -(1 << (a.bits - 2)), (1 << (a.bits - 2)) - 1
    s = sensitivities(V, W, theta, tree)
    rel = {0: sorted({int(k) for k in a.batches.split(',') if k}), 1: sorted({int(k) for k in a.batches1.split(',') if k}),
           2: sorted({int(k) for k in a.batches2.split(',') if k})}
    nb = 3 if rel[2] else (2 if rel[1] else 1)
    mod = 1 << nb
    cost2 = residue_costs(theta, s, h, lo_w, hi_w, mod)                  # (n, 75, mod)
    base = (s * (theta - h * np.clip(np.round(theta / h), lo_w, hi_w)) ** 2).sum()
    A_ = N + n                                                           # addresses: one-body rows first
    cost = np.zeros((A_, m, mod))
    cost[N:] = cost2
    addr = np.arange(A_)
    lo, hi = addr & ((1 << a.low) - 1), addr >> a.low
    nlo, nhi = 1 << a.low, int(hi.max()) + 1
    J = a.J
    K = (m + J - 1) // J
    slots = [int(x) for x in a.slots.split(',')]
    pairs = [(k, sl, j) for j in range(nb) for k in rel[j] for sl in slots if k >= 1 and k * J + sl < m]
    pairset = set(pairs)
    sep = {pr: (np.zeros(nlo, dtype=bool), np.zeros(nhi, dtype=bool)) for pr in pairs}
    resid = np.zeros((A_, m), dtype=np.int64)
    states = np.arange(mod)

    def assign():
        """Per address and slot, the exact best residue sequence along the slot's columns (dynamic program)."""
        total = 0.0
        for sl in slots:
            cols = [k * J + sl for k in range(K) if k * J + sl < m]
            dp = cost[:, cols[0], :].copy()                               # (A, mod)
            back = []
            for k in range(1, len(cols)):
                fixed = 0
                val = np.zeros(A_, dtype=np.int64)
                for j in range(nb):
                    if (k, sl, j) in pairset:
                        g, hh = sep[(k, sl, j)]
                        fixed |= 1 << j
                        val |= ((g[lo] ^ hh[hi]).astype(np.int64) << j)
                # predecessor x' of state x: (x ^ x') & fixed == val
                cand = []
                for d in range(mod):                                       # d = x ^ x' on the free bits
                    if d & fixed:
                        continue
                    pred = (states[None, :] ^ d) ^ val[:, None]            # (A, mod): x' = x ^ d ^ val
                    cand.append((np.take_along_axis(dp, pred, axis=1), pred))
                vals = np.stack([c[0] for c in cand])                      # (nd, A, mod)
                arg = np.argmin(vals, axis=0)
                prev = np.take_along_axis(np.stack([c[1] for c in cand]), arg[None], axis=0)[0]
                dp = np.take_along_axis(vals, arg[None], axis=0)[0] + cost[:, cols[k], :]
                back.append(prev)
            x = np.argmin(dp, axis=1)
            total += dp[np.arange(A_), x].sum()
            resid[:, cols[-1]] = x
            for k in range(len(cols) - 1, 0, -1):
                x = back[k - 1][np.arange(A_), x]
                resid[:, cols[k - 1]] = x
        return total

    def refit_codes():
        for (k, sl, j) in pairs:
            i, ip = k * J + sl, (k - 1) * J + sl
            t = (((resid[:, i] ^ resid[:, ip]) >> j) & 1).astype(bool)
            ar = np.arange(A_)
            fi = np.abs(cost[ar, i, resid[:, i] ^ (1 << j)] - cost[ar, i, resid[:, i]])
            fp = np.abs(cost[ar, ip, resid[:, ip] ^ (1 << j)] - cost[ar, ip, resid[:, ip]])
            sep[(k, sl, j)] = weighted_separable(t, np.minimum(fi, fp) + 1e-18, lo, hi, nlo, nhi, sep[(k, sl, j)])

    resid[:] = np.argmin(cost, axis=2)                                   # start: every angle at its own best residue
    refit_codes()
    best = None
    for it in range(a.iters):
        tot = assign()
        print(f'  iteration {it + 1}: first-order damage with the codes {1e6 * tot:,.0f} mHa^2 (two-body angles)', flush=True)
        if best is not None and tot >= best[0] * (1 - 1e-6):
            break
        if best is None or tot < best[0]:
            best = (tot, resid.copy(), {k: (v[0].copy(), v[1].copy()) for k, v in sep.items()})
        refit_codes()
    tot, resid, sep = best
    related = sorted({(k - 1) * J + sl for (k, sl, j) in pairs} | {k * J + sl for (k, sl, j) in pairs})
    res = -np.ones((n, m), dtype=np.int64)
    res[:, related] = resid[N:, related]
    print(f'RESULT {len(pairs)} relations ({", ".join(f"{sum(1 for p_ in pairs if p_[2] == j)} on bit {j}" for j in range(nb))}; '
          f'slots {slots}); {len(related)} of {m} columns constrained, mod {mod}; first-order nearest-word damage {1e6 * tot:,.0f} mHa^2 '
          f'with the codes against {1e6 * base:,.0f} without (x{tot / base:.2f}); {time.time() - t0:.0f} s', flush=True)
    onebody = -np.ones((N, m), dtype=np.int64)
    onebody[:, related] = resid[:N, related]
    np.savez(a.out, res=res, mod=mod, bits=a.bits, J=J, low=a.low, pairs=np.array(pairs), onebody_res=onebody,
             g=np.array([sep[p_][0] for p_ in pairs]), h=np.array([sep[p_][1] for p_ in pairs]), damage=tot, damage_free=base)


if __name__ == '__main__':
    main()
