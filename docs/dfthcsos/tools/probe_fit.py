"""Feasibility probes for headroom.md: what error_2 can a shape reach, starting from the public best's
vectors?  Short runs only (seconds to a few minutes each); a real fit is Phase 2.

    .venv/bin/python -I docs/dfthcsos/tools/probe_fit.py <probe> [options]

The loss is error_2^2 = || M - D Z D^T ||_F^2 in the packed pair basis (dfthc_ref.py), with D the pair
densities of the unit vectors (one column per vector) and Z = Wb Wb^T, where Wb (vectors x squares) is
the weight table laid out block-diagonally: vector b of group g feeds only the squares of group g.

Every probe keeps the public tables' sign structure: all weights of a square have one sign (W >= 0
here, the sign of a square does not enter error_2), which is what holds Lambda at its floor
(headroom.md section 2).  Probes look at error_2 only: error_1, E_gap and pos are not fitted.

With fixed vectors the loss needs only G = D^T M D and S = D^T D (both vectors x vectors), so a
weight refit costs milliseconds per step.  `--joint N` then moves the vectors too (continuous,
not on the angle grid) for N L-BFGS steps; each step costs one product M D.

Probes (all start from the public best 7961b0d6d9ae unless --cand is given):
    base            the public structure: public weights, then weights refit
    merge           one group holding every vector (a lower bound for any grouping of these vectors)
    split K         every group cut into K groups of near-equal size (vectors by spectral ordering of
                    the group's core Z, squares shared out in proportion)
    dropB B         keep the B most important vectors of every group
    dropC C         keep C squares per group
    bits b          round the words to b bits (from the 7-bit words) and refit the weights
    lsb             the same for some word columns only (--depth ge3: the edges whose child is at depth >= 3)
"""
import argparse, pathlib, sys, time
import numpy as np
from scipy.optimize import minimize
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402


def weights_fit(G, S, mask, W0, normM2, iters=3000, signed=False):
    """min over W >= 0 on the mask of normM2 - 2 tr(W^T G W) + ||W^T S W||^2.
    The mask is block-diagonal (a group's vectors x its squares); the products use the blocks."""
    shape = W0.shape
    idx = np.flatnonzero(mask.ravel())
    blocks, seen = [], np.zeros(shape[1], dtype=bool)
    for c0 in range(shape[1]):
        if not seen[c0]:
            rows = np.flatnonzero(mask[:, c0])
            cols = np.flatnonzero(mask[rows[0]])
            seen[cols] = True
            blocks.append((rows, cols, np.ascontiguousarray(G[:, rows]), np.ascontiguousarray(S[:, rows])))

    def f(x):
        W = np.zeros(shape)
        W.ravel()[idx] = x
        GW, SW = np.zeros(shape), np.zeros(shape)
        for rows, cols, Gb, Sb in blocks:
            Wb = W[np.ix_(rows, cols)]
            GW[:, cols] = Gb @ Wb
            SW[:, cols] = Sb @ Wb
        K = np.zeros((shape[1], shape[1]))
        for rows, cols, _, _ in blocks:
            K[cols, :] = W[np.ix_(rows, cols)].T @ SW[rows, :]
        val = normM2 - 2.0 * np.sum(W * GW) + np.sum(K * K)
        g = np.zeros(shape)
        for rows, cols, _, _ in blocks:
            g[np.ix_(rows, cols)] = -4.0 * GW[np.ix_(rows, cols)] + 4.0 * (SW[rows, :] @ K[:, cols])
        return val, g.ravel()[idx]

    x0 = (W0 if signed else np.abs(W0)).ravel()[idx]
    r = minimize(f, x0, jac=True, method='L-BFGS-B', bounds=None if signed else [(0.0, None)] * idx.size,
                 options=dict(maxiter=iters, maxfun=iters * 2, maxcor=30, ftol=1e-15, gtol=1e-10))
    W = np.zeros(shape)
    W.ravel()[idx] = r.x
    return W, float(np.sqrt(max(r.fun, 0.0))), r.nit


def loss_only(G, S, W, normM2):
    K = W.T @ (S @ W)
    return float(np.sqrt(max(normM2 - 2.0 * np.sum(W * (G @ W)) + np.sum(K * K), 0.0)))


def joint_fit(M, U0, mask, W0, normM2, iters, t_budget):
    """Vectors (unnormalized, continuous) and weights together.  One M @ D per step."""
    nv, L = W0.shape
    idx = np.flatnonzero(mask.ravel())
    nw = idx.size
    off = D.ROWS != D.COLS
    t0 = time.time()
    hist = []

    def f(x):
        W = np.zeros((nv, L))
        W.ravel()[idx] = x[:nw]
        V = x[nw:].reshape(nv, D.N)
        nrm = np.linalg.norm(V, axis=1, keepdims=True)
        Un = V / nrm
        Dm = (Un[:, D.ROWS] * Un[:, D.COLS] * D.PACKW).T          # NP x nv
        MD = M @ Dm
        G = Dm.T @ MD
        S = Dm.T @ Dm
        SW = S @ W
        K = W.T @ SW
        val = normM2 - 2.0 * np.sum(W * (G @ W)) + np.sum(K * K)
        gW = -4.0 * (G @ W) + 4.0 * (SW @ K)
        Z = W @ W.T
        gD = -4.0 * (MD @ Z) + 4.0 * (Dm @ (Z @ S @ Z))           # NP x nv
        gp = gD.T * np.where(off, 1.0 / np.sqrt(2.0), 1.0)        # per symmetric entry
        Gm = np.zeros((nv, D.N, D.N))
        Gm[:, D.ROWS, D.COLS] = gp
        Gm[:, D.COLS, D.ROWS] = gp
        gU = 2.0 * np.einsum('bpq,bq->bp', Gm, Un)
        gV = (gU - Un * np.sum(gU * Un, axis=1, keepdims=True)) / nrm
        hist.append(float(np.sqrt(max(val, 0.0))))
        if time.time() - t0 > t_budget:
            raise TimeoutError
        return val, np.concatenate([gW.ravel()[idx], gV.ravel()])

    x0 = np.concatenate([np.abs(W0).ravel()[idx], U0.ravel()])
    bounds = [(0.0, None)] * nw + [(None, None)] * (nv * D.N)
    if iters < 0:                      # gradient check: directional finite differences
        rng = np.random.default_rng(0)
        v0, g0 = f(x0)
        for _ in range(3):
            d = rng.standard_normal(x0.size)
            d[:nw] *= 1e-2
            h = 1e-6
            fd = (f(x0 + h * d)[0] - f(x0 - h * d)[0]) / (2 * h)
            print(f'  gradient check: analytic {g0 @ d:.8e}  finite difference {fd:.8e}')
        return hist, time.time() - t0
    try:
        minimize(f, x0, jac=True, method='L-BFGS-B', bounds=bounds,
                 options=dict(maxiter=iters, maxfun=int(iters * 1.3), maxcor=20, ftol=1e-16, gtol=1e-12))
    except TimeoutError:
        pass
    return hist, time.time() - t0


def spectral_order(Zg, Sg):
    """Order a group's vectors along the Fiedler vector of the affinity |Z| * S."""
    A = np.abs(Zg) * Sg
    np.fill_diagonal(A, 0.0)
    d = A.sum(axis=1) + 1e-12
    Lap = np.eye(len(d)) - A / np.sqrt(d[:, None] * d[None, :])
    _, v = np.linalg.eigh(Lap)
    return np.argsort(v[:, 1] / np.sqrt(d))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('probe', choices=['base', 'merge', 'split', 'dropB', 'dropC', 'bits', 'lsb'])
    ap.add_argument('arg', nargs='?', type=int)
    ap.add_argument('--cand', default=str(D.ROOT / 'data/public/dfthcsos/7961b0d6d9ae'))
    ap.add_argument('--depth', default='ge3', help="lsb: which word columns lose their lowest bit, by the depth of the edge's child\n"
                    "in the tree: geN (depth >= N) or leN")
    ap.add_argument('--C', type=int, help='squares per new group (split), default: shared out in proportion')
    ap.add_argument('--joint', type=int, default=0, help='then this many joint steps on vectors and weights')
    ap.add_argument('--seconds', type=float, default=240.0, help='time budget of the joint steps')
    ap.add_argument('--iters', type=int, default=3000)
    ap.add_argument('--signed', action='store_true',
                    help='weights of either sign (the sign structure dropped); prints the Lambda this would cost')
    ap.add_argument('--perturb', type=float, default=0.0,
                    help='add Gaussian noise of this size to every vector component first (a calibration: how far\n'
                         'does the same budget bring a damaged copy of the public table back?)')
    a = ap.parse_args()

    ref = D.reference()
    M = ref['M']
    normM2 = float(np.sum(M * M))
    c = D.load_candidate(a.cand)
    w, words, tree = c['w'], c['words'], c['tree']
    R, B, C = w.shape
    brot = int(words.max()).bit_length()
    if a.probe == 'bits':
        step = 1 << (brot - a.arg)
        words = (np.rint(words / step).astype(np.int64) * step) % (1 << brot)
    if a.probe == 'lsb':                                        # one bit less on some word columns only
        depth = {0: 0}
        for p_, c_ in tree:
            depth[int(c_)] = depth[int(p_)] + 1
        d = np.array([depth[int(c_)] for _, c_ in tree])
        n_ = int(a.depth[2:])
        cols = d >= n_ if a.depth.startswith('ge') else d <= n_
        words = words.copy()
        words[:, cols] = (np.rint(words[:, cols] / 2).astype(np.int64) * 2) % (1 << brot)
        print(f'lsb dropped on the {int(cols.sum())} word columns with child depth {a.depth} (depths: {np.bincount(d).tolist()})')
    U = D.decode(words, tree, brot)[D.N:]                       # two-body rows, (R*B, N)
    if a.perturb:
        U = U + a.perturb * np.random.default_rng(1).standard_normal(U.shape)
    groups = [np.arange(g * B, (g + 1) * B) for g in range(R)]  # vector indices per group
    Wg = [w[g] for g in range(R)]                               # (B, C) per group

    Dm = D.pair_density(U).T
    G = Dm.T @ (M @ Dm)
    S = Dm.T @ Dm

    def layout(groups, Wg):
        nv, L = sum(len(g) for g in groups), sum(x.shape[1] for x in Wg)
        keep = np.concatenate(groups)
        Wb, mask = np.zeros((nv, L)), np.zeros((nv, L), dtype=bool)
        r0 = c0 = 0
        for g, x in zip(groups, Wg):
            Wb[r0:r0 + len(g), c0:c0 + x.shape[1]] = x
            mask[r0:r0 + len(g), c0:c0 + x.shape[1]] = True
            r0 += len(g)
            c0 += x.shape[1]
        return keep, Wb, mask

    keep, Wb, mask = layout(groups, Wg)
    print(f'public structure ({R},{B},{C}) brot {brot}{" -> words rounded to %d bits" % a.arg if a.probe == "bits" else ""}:'
          f' error_2 with the public weights {1e3 * loss_only(G, S, Wb, normM2):.4f} mHa')

    if a.probe == 'merge':
        mask[:] = True
    elif a.probe == 'dropB':
        new = []
        for g, x in zip(groups, Wg):
            imp = np.sum(x * x, axis=1)                         # a vector's share of the core's trace
            sel = np.sort(np.argsort(imp)[::-1][:a.arg])
            new.append((g[sel], x[sel]))
        groups, Wg = [n[0] for n in new], [n[1] for n in new]
        keep, Wb, mask = layout(groups, Wg)
    elif a.probe == 'dropC':
        Wg2 = []
        for x in Wg:
            u_, s_, vt = np.linalg.svd(x, full_matrices=False)  # the core's top-C part, made non-negative below
            Wg2.append(u_[:, :a.arg] * s_[:a.arg] if a.signed else np.abs(u_[:, :a.arg] * s_[:a.arg]))
        Wg = Wg2
        keep, Wb, mask = layout(groups, Wg)
    elif a.probe == 'split':
        K = a.arg
        ng, nW = [], []
        for g, x in zip(groups, Wg):
            Zg = x @ x.T
            order = spectral_order(Zg, S[np.ix_(g, g)])
            parts = np.array_split(order, K)
            for p in parts:
                p = np.sort(p)
                Cn = a.C if a.C else int(round(C * len(p) / len(g)))
                ev, evec = np.linalg.eigh(Zg[np.ix_(p, p)])
                top = np.argsort(ev)[::-1][:Cn]
                ng.append(g[p])
                nW.append(np.abs(evec[:, top] * np.sqrt(np.maximum(ev[top], 0.0))))
        groups, Wg = ng, nW
        keep, Wb, mask = layout(groups, Wg)

    Gk, Sk = G[np.ix_(keep, keep)], S[np.ix_(keep, keep)]
    sizes = sorted({(len(g), x.shape[1]) for g, x in zip(groups, Wg)})
    print(f'probe {a.probe} {a.arg if a.arg is not None else ""}: {len(groups)} groups, (vectors, squares) per group {sizes},'
          f' {len(keep)} vectors, {Wb.shape[1]} squares, {int(mask.sum())} weights')
    print(f'  start (before any refit): {1e3 * loss_only(Gk, Sk, np.abs(Wb) * mask, normM2):.3f} mHa')
    t = time.time()
    W_start = np.where(mask, Wb, 0.0) if a.signed else np.where(mask, np.maximum(np.abs(Wb), 1e-6), 0.0)
    W1, e, nit = weights_fit(Gk, Sk, mask, W_start, normM2, a.iters, signed=a.signed)
    print(f'  weights refit, vectors fixed: error_2 {1e3 * e:.3f} mHa  ({nit} steps, {time.time() - t:.1f} s)')
    if a.signed:
        # Lambda above its floor if every square kept the offset W = -c s with the public's c = 1.44:
        # 1/4 [(a + (c - 1)|s|)^2 - c^2 s^2] per square, a = sum |w|, s = sum w  (headroom.md section 2.1)
        c_ = 1.44
        for name, Wx in (('start', W_start), ('refit', W1)):
            aa, ss = np.abs(Wx).sum(axis=0), np.abs(Wx.sum(axis=0))
            exc = 0.25 * ((aa + (c_ - 1) * ss) ** 2 - (c_ * ss) ** 2)
            print(f'  signed weights, {name}: sum over squares of a - |s| = {np.sum(aa - ss):.3f}; Lambda excess at c = 1.44: {np.sum(exc):.2f} Ha'
                  f' = {0.178 * np.sum(exc):.2f}% of cost; squares with mixed signs: {int(np.sum(aa - ss > 1e-9))} of {Wx.shape[1]}')
    if a.joint:
        hist, secs = joint_fit(M, U[keep], mask, np.where(mask, W1, 0.0), normM2, a.joint, a.seconds)
        marks = [hist[i] for i in range(0, len(hist), max(1, len(hist) // 12))]
        print(f'  joint, vectors continuous: {len(hist)} evaluations in {secs:.0f} s; error_2 mHa along the way: '
              + ' '.join(f'{1e3 * h:.2f}' for h in marks) + f' -> best {1e3 * min(hist):.3f}')


if __name__ == '__main__':
    main()
