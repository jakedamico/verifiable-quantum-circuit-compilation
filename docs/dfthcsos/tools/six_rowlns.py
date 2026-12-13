"""Rows under fixed parities: large-neighbourhood search over clusters of rows.

    runs/dfthcsos/venv-gpu/bin/python -I docs/dfthcsos/tools/six_rowlns.py <table> --residues <codes npz> \\
        --start <rows npz: words or words1> --out <npz> [--moves 300] [--k 2-6] [--sigma 0.3] [--seed 1]

Why (lane-dfthcsos3.md, "The public's rows"): under the public's 50 bit-0 relations the annealer reaches 24.5 mHa
from the eigenvectors and 17.8 from the public's own rows. Neither set is "eigenvectors plus small errors": swapping
a class of rows between them costs 42 to 200 mHa, so the rows' deviations cancel collectively inside clusters of
similar eigenvalue, and the basin, not the polish, decides. Single-word moves cannot leave a basin.

A move: a cluster S of k rows neighbouring in their paired eigenvalue; their vectors rotated jointly by a random
orthogonal k x k matrix (angle scale --sigma); a continuous refit of S's angles against every other row held at
its words (L-BFGS, the verifier's error with the present pairing); then S's words staged back onto the grid
(tb_onebody's impact order and stages, every fixed parity kept: the nearest word of that parity), and an exact
coordinate descent on S's rows (+-2 on fixed words, +-1 elsewhere). Kept when the official error_1 (rows paired
afresh) is lower. Parts from tb_onebody.py (the port of Team ThemBones' one-body rounding, Apache-2.0).
"""
import argparse, pathlib, sys, time
import numpy as np
from scipy.linalg import expm
from scipy.optimize import minimize
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import tb_onebody as T  # noqa: E402
import dfthc_ref as D  # noqa: E402

N = D.N


def one_body_target(words, w, W, edges, bits):
    scale = float(1 << (bits - 1))
    allv = T.decode_pi(np.mod(words, 1 << bits) / scale, edges)
    allv /= np.linalg.norm(allv, axis=1, keepdims=True)
    R, B, C = w.shape
    ref = D.reference()
    u = allv[N:].reshape(R, B, N)
    k = np.einsum('rc,rbc->rb', W, w)
    return (np.asarray(ref['h1_thc']) - 0.5 * ref['electrons'] * ref['S'] + ref['beta_1'] * np.eye(N)
            - np.einsum('rb,rbp,rbq->pq', k, u, u, optimize=True))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('--residues', required=True, help='codes npz: onebody_res (76, 75) marks the related words (-1 free); '
                    'pairs, J, low, g, h to check the relations')
    ap.add_argument('--start', required=True, help='rows npz (words (all addresses) or words1 (76 rows))')
    ap.add_argument('--out', required=True)
    ap.add_argument('--moves', type=int, default=300)
    ap.add_argument('--k', default='2-6', help='cluster sizes, a range')
    ap.add_argument('--sigma', type=float, default=0.3, help='scale of the joint rotation (radians)')
    ap.add_argument('--iters', type=int, default=150, help='L-BFGS iterations a refit')
    ap.add_argument('--inner', type=int, default=25)
    ap.add_argument('--seed', type=int, default=1)
    a = ap.parse_args()
    t0 = time.time()
    rng = np.random.default_rng(a.seed)
    words, w, W, edges, bits = T.load_table(a.table)
    words = np.mod(np.asarray(words, np.int64), 1 << bits)
    scale, mod = float(1 << (bits - 1)), 1 << bits
    H = one_body_target(words, w, W, edges, bits)
    lam_e, _ = np.linalg.eigh(H)
    zc = np.load(a.residues)
    zs = np.load(a.start)
    wq = np.mod(np.asarray(zs['words1'] if 'words1' in zs.files else zs['words'][:N], np.int64), mod)
    # the start rows' own parities on the related columns: chain moves (six_rows --segments) change residues while
    # every relation holds, so the residues of the codes file are not the start's
    fixed = np.where(np.asarray(zc['onebody_res']) >= 0, wq % 2, -1).astype(np.int64)

    def relations_broken(rw):
        if 'pairs' not in zc.files:
            return 0
        J, low = int(zc['J']), int(zc['low'])
        ad = np.arange(N)
        lo, hi = ad & ((1 << low) - 1), ad >> low
        return sum(int((((rw[:, k * J + sl] ^ rw[:, (k - 1) * J + sl]) >> b) & 1 != (zc['g'][i][lo] ^ zc['h'][i][hi])).sum())
                   for i, (k, sl, b) in enumerate(zc['pairs']))
    assert relations_broken(wq) == 0, 'the start rows break the relations'
    kmin, _, kmax = a.k.partition('-')
    kmin, kmax = int(kmin), int(kmax or kmin)
    ncol = wq.shape[1]
    step = np.where(fixed >= 0, 2, 1)
    stages = T.STAGES

    V = T.decode_pi(wq / scale, edges)
    e1, perm, _, _ = T.error1(V, H)
    print(f'{a.table}: start rows {a.start}: error_1 {1e3 * e1:.4f} mHa; {int((fixed >= 0).sum())} fixed parities; '
          f'moves {a.moves}, k {kmin}-{kmax}, sigma {a.sigma}  {time.time() - t0:.0f} s', flush=True)
    kept = 0
    for mv in range(1, a.moves + 1):
        lam_at = lam_e[perm]
        order = np.argsort(lam_at)
        k = int(rng.integers(kmin, kmax + 1))
        i0 = int(rng.integers(0, N - k + 1))
        S = np.sort(order[i0:i0 + k])
        lS = lam_at[S]
        # 1. the joint rotation of S's vectors, re-encoded
        G = rng.normal(scale=a.sigma, size=(k, k))
        Q = expm(G - G.T) / 1.0
        VS = Q @ V[S]
        thS = T.angles_and_mass(VS, edges)[0]
        Vrest = V.copy()

        def fun(x, mask=None, base=None):
            t = base.copy()
            t[mask] = x
            VS_, J = T.decode_jac(t, edges)
            Vf = Vrest.copy()
            Vf[S] = VS_
            Dm = (Vf.T * lam_at) @ Vf - H
            gV = 4.0 * lS[:, None] * (VS_ @ Dm)
            return float(np.sum(Dm * Dm)), np.einsum('jn,jkn->jk', gV, J)[mask]

        # 2. continuous refit of S against the rest
        allm = np.ones(thS.shape, bool)
        r = minimize(fun, thS.ravel(), args=(allm, thS), jac=True, method='L-BFGS-B',
                     options={'maxiter': a.iters, 'maxcor': 20, 'ftol': 1e-14, 'gtol': 1e-10})
        theta = r.x.reshape(thS.shape)
        # 3. S staged back onto the grid, fixed parities kept
        frozen = np.zeros(theta.shape, bool)
        qv = np.zeros(theta.shape)
        fS = fixed[S]
        for frac in stages:
            need = int(round(frac * theta.size)) - int(frozen.sum())
            if need > 0:
                now = np.where(frozen, qv, theta)
                mass = T.angles_and_mass(T.decode_pi(now, edges), edges)[1]
                xs = now * scale
                z = np.round(xs)
                zp = np.where(fS >= 0, np.vectorize(T.near_par)(xs, np.maximum(fS, 0)), z)
                impact = (lS ** 2)[:, None] * mass * (zp / scale - now) ** 2
                impact[frozen] = -np.inf
                pick = np.argsort(-impact, axis=None)[:need]
                jj, tt = np.unravel_index(pick, theta.shape)
                frozen[jj, tt] = True
                qv[jj, tt] = zp[jj, tt] / scale
            free = ~frozen
            if free.any():
                base = np.where(frozen, qv, theta)
                r = minimize(fun, theta[free], args=(free, base), jac=True, method='L-BFGS-B',
                             options={'maxiter': a.iters, 'maxcor': 20, 'ftol': 1e-14, 'gtol': 1e-10})
                theta = base.copy()
                theta[free] = r.x
            else:
                theta = qv.copy()
        wS = np.mod(np.round(qv * scale).astype(np.int64), mod)
        # 4. exact coordinate descent on S's rows
        wn = wq.copy()
        wn[S] = wS
        Vn = T.decode_pi(wn / scale, edges)
        Dm = (Vn.T * lam_at) @ Vn - H
        ar = np.arange(ncol)
        for j in S:
            lj = lam_at[j]
            base_ = Dm - lj * np.outer(Vn[j], Vn[j])
            for _ in range(a.inner):
                cand = np.repeat(wn[j][None, :], 2 * ncol, axis=0)
                cand[ar, ar] += step[j]
                cand[ncol + ar, ar] -= step[j]
                cand = np.mod(cand, mod)
                Vc = T.decode_pi(cand / scale, edges)
                val = 2 * lj * np.einsum('ip,pq,iq->i', Vc, base_, Vc) + lj * lj * np.sum(Vc * Vc, axis=1) ** 2
                v0 = Vn[j]
                cur = 2 * lj * float(v0 @ base_ @ v0) + lj * lj * float(v0 @ v0) ** 2
                i = int(np.argmin(val))
                if val[i] >= cur - 1e-13:
                    break
                wn[j] = cand[i]
                Vn[j] = Vc[i]
            Dm = base_ + lj * np.outer(Vn[j], Vn[j])
        e1n, permn, _, _ = T.error1(Vn, H)
        if e1n < e1:
            wq, V, e1, perm = wn, Vn, e1n, permn
            kept += 1
        if mv % 10 == 0 or e1n < e1 + 1e-15 and wq is wn:
            print(f'  move {mv:4d} (k {k}, lambda {lS.min():+.3f}..{lS.max():+.3f}): {1e3 * e1n:.4f} -> best {1e3 * e1:.4f} mHa, '
                  f'kept {kept}  {time.time() - t0:.0f} s', flush=True)
        if mv % 25 == 0:
            np.savez(a.out, words1=wq, error_1=e1)
    assert int(((wq % 2 != fixed) & (fixed >= 0)).sum()) == 0 and relations_broken(wq) == 0
    full = words.copy()
    full[:N] = wq
    m = D.official_metrics(full, edges, w, W, bits)
    print('RESULT official_metrics:', {k_: (round(v, 9) if isinstance(v, float) else v) for k_, v in m.items()},
          f'kept {kept} of {a.moves}; {time.time() - t0:.0f} s', flush=True)
    np.savez(a.out, words1=wq, words=full, w=w, Wid=W, tree=edges, bits=bits,
             **{k_: v for k_, v in m.items() if isinstance(v, float)})


if __name__ == '__main__':
    main()
