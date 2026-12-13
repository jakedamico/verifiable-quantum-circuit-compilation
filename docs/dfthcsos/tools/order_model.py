"""The one-group linear model of a freeze order: what deciding the words of one group in a given order costs.

    ./q --long -n 2 -m 3 -- env OMP_NUM_THREADS=2 .venv/bin/python -I docs/dfthcsos/tools/order_model.py <continuous checkpoint.npz> \\
        [--group 0] [--bits 7] [--rho 0.01] [--chunks 24] [--any-range | --signed] [--tree DIR]

Ported from Team ThemBones' r67_chem_path_cond.py (its model mode) and r48_chem_q7c_sdiag.py (Apache-2.0, read
as text; credits/dfthcsos/src-thembones-generators.md) into this lane's conventions: packed pairs with PACKW
(dfthc_ref.py), angles in radians, Flouro's tree by default.

The model. For one group r, with every other group held: the Gauss-Newton matrix of error_2^2 over the group's
angles and weights is J'J with, per angle k of row b (q_k = dp_b/dtheta_k, g_b = sum_c w_bc x_c, x_c = sum_b w_bc p_b)
    H_kl = 2 [(g_b.g_b')(q_k.q_l) + (g_b.q_l)(g_b'.q_k)],
per weight (b, c) and angle k:  H_k,bc = 2 [(g_b(k).x_c)(q_k.p_b) + (g_b(k).p_b)(q_k.x_c)],
per weight pair:               H_bc,b'c' = 2 [(x_c.x_c')(p_b.p_b') + (x_c.p_b')(x_c'.p_b)].
S = Haa - Haw Hww^-1 Hwa is the angles' matrix with the group's weights re-solved. Deciding the angles one at a
time in an order, each rounded to the nearest plane given the decided ones, with the later ones and the weights
re-solved, costs in expectation (step^2/12) x the sum of the pivots of S in that order (uniform offsets). The
pivots come from one Cholesky factorization of S in the reversed order.

Orders priced: sens (this lane's round_gpu.py --order sens: 4 |g_b|^2 x mass entering), stiff (|w_b|^2 x mass,
ThemBones' plain stiffness), impact (|w_b|^2 x mass x offset^2 to the nearest word, ThemBones' default), H_kk
(the raw diagonal), S_kk (ThemBones' sdiag: weights re-solved), conditional (1 / ((S_FF + rho diag)^-1)_kk: the
weights and every other free word re-solved; computed once, and recomputed --chunks times along the order).
"""
import argparse, math, pathlib, sys, time
import numpy as np
import scipy.linalg as sl
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402
import angles as A  # noqa: E402

N = D.N


def load_state(path):
    """(V, W) of a checkpoint of ours or a candidate directory (fit_gpu.load_state without torch: this tool is CPU only
    and runs in the plain venv, never touching the graphics card)."""
    p = pathlib.Path(path)
    if p.is_dir():
        c = D.load_candidate(p)
        w, words = c['w'], c['words']
        R, B, C = w.shape
        U = D.decode(words, c['tree'], int(words.max()).bit_length())[N:]
        return U.reshape(R, B, N).astype(np.float64), w.astype(np.float64)
    z = np.load(p, allow_pickle=False)
    V = z['V'] if 'V' in z.files else z['U']                          # ThemBones' tables keep the vectors as U
    return V.astype(np.float64), z['W'].astype(np.float64)


def mass_entering(theta, tree):
    """(n, N-1): squared amplitude that enters every rotation."""
    n = theta.shape[0]
    vec = np.zeros((n, N))
    vec[:, 0] = 1.0
    out = np.zeros(theta.shape)
    for i, (p, c) in enumerate(tree):
        co, si = np.cos(theta[:, i]), np.sin(theta[:, i])
        vp, vc = vec[:, p].copy(), vec[:, c].copy()
        out[:, i] = vp * vp + vc * vc
        vec[:, p] = co * vp - si * vc
        vec[:, c] = si * vp + co * vc
    return out


def group_S(theta_g, w_g, tree):
    """S (B*(N-1), B*(N-1)) of one group (weights re-solved), its raw diagonal H_kk, and |g_b|^2 (B,)."""
    B, C = w_g.shape
    T, u = A.tangents(theta_g, tree)                                   # (B, N-1, N), (B, N)
    I, J, s = D.ROWS, D.COLS, D.PACKW
    p = u[:, I] * u[:, J] * s                                          # (B, P)
    q = ((T[:, :, I] * u[:, None, J] + u[:, None, I] * T[:, :, J]) * s).reshape(B * (N - 1), -1)
    del T
    x = w_g.T @ p                                                      # (C, P)
    g = w_g @ x                                                        # (B, P)
    bk = np.repeat(np.arange(B), N - 1)
    Haa = q @ q.T
    Haa *= (g @ g.T)[np.ix_(bk, bk)]
    X1 = (q @ g.T)[:, bk]                                              # X1[k, l] = q_k . g_b(l)
    Haa += X1 * X1.T
    del X1
    Haa *= 2.0
    Gqp, Gqx = q @ p.T, q @ x.T
    Ggp, Ggx = g @ p.T, g @ x.T
    Gpp, Gxx, Gxp = p @ p.T, x @ x.T, x @ p.T
    del q
    wb, wc = np.repeat(np.arange(B), C), np.tile(np.arange(C), B)
    Haw = Ggx[np.ix_(bk, wc)] * Gqp[:, wb]
    Haw += Ggp[np.ix_(bk, wb)] * Gqx[:, wc]
    Haw *= 2.0
    Hww = Gxx[np.ix_(wc, wc)] * Gpp[np.ix_(wb, wb)]
    X2 = Gxp[np.ix_(wc, wb)]
    Hww += X2 * X2.T
    del X2
    Hww *= 2.0
    nw = B * C
    Hww[np.diag_indices(nw)] += 1e-10 * np.trace(Hww) / nw
    hkk = np.diag(Haa).copy()
    X = sl.cho_solve(sl.cho_factor(Hww, overwrite_a=True), Haw.T)
    Haa -= Haw @ X
    return Haa, hkk, np.einsum('bp,bp->b', g, g)


def cond_of(S, free, rho):
    """d_k = 1 / ((S_FF + rho diag)^-1)_kk on the free indices, 0 elsewhere."""
    F_ = np.flatnonzero(free)
    d = np.zeros(S.shape[0])
    if len(F_) == 0:
        return d
    SF = S[np.ix_(F_, F_)]
    SF = 0.5 * (SF + SF.T)
    dg = np.maximum(np.diag(SF), 0.0)
    for ridge in (1e-9, 1e-5):
        M = SF.copy()
        M[np.diag_indices_from(M)] += rho * dg + ridge * float(dg.max())
        c, info = sl.lapack.dpotrf(M, lower=1, overwrite_a=1)
        if info == 0:
            break
    assert info == 0, 'S_FF is not positive definite'
    inv, info = sl.lapack.dpotri(c, lower=1, overwrite_c=1)
    assert info == 0
    d[F_] = 1.0 / np.diag(inv)
    return d


def pivots(S, order):
    """Pivot of every word when the words are decided in `order` (first decided first), the later ones free."""
    rev = np.asarray(order)[::-1]
    M = S[np.ix_(rev, rev)]
    M = 0.5 * (M + M.T)
    M[np.diag_indices_from(M)] += 1e-9 * float(np.diag(M).max())
    c, info = sl.lapack.dpotrf(M, lower=0, overwrite_a=1)
    assert info == 0
    return (np.diag(c) ** 2)[::-1]


def factor(S, order):
    """U (upper) with S[rev, rev] = U'U, rev = the decision order reversed: row k of U holds the angles decided no
    later than angle rev[k], so deciding rev[k] adds U_kk^2 (delta_k + c_k)^2, c_k = U[k, k+1:] . delta[k+1:] / U_kk."""
    rev = np.asarray(order)[::-1]
    M = S[np.ix_(rev, rev)]
    M = 0.5 * (M + M.T)
    M[np.diag_indices_from(M)] += 1e-9 * float(np.diag(M).max())
    U, info = sl.lapack.dpotrf(M, lower=0, overwrite_a=1)
    assert info == 0
    for i in range(1, U.shape[0]):                          # the lower triangle in place (np.triu would copy 0.7 GB)
        U[i, :i] = 0.0
    return U, rev


def decode_sequential(U, th, h, K=1):
    """Nearest plane (K = 1) or K-best along the decision order: th the continuous angles in rev order, words
    unbounded. Returns the damage (Ha^2) of the best path: sum over angles of U_kk^2 (delta_k + c_k)^2."""
    n = U.shape[0]
    D_ = np.zeros((1, n))                                   # delta = h z - theta of each path (rev order)
    cost = np.zeros(1)
    dg = np.diag(U).copy()
    for k in range(n - 1, -1, -1):
        c = (D_[:, k + 1:] @ U[k, k + 1:]) / dg[k]          # (paths,)
        t = (th[k] - c) / h                                 # the word the conditional optimum sits at
        f = np.floor(t)
        cand_z = np.concatenate([f, f + 1.0])
        par = np.concatenate([np.arange(len(c)), np.arange(len(c))])
        dl = h * cand_z - th[k]
        cc = cost[par] + dg[k] ** 2 * (dl + c[par]) ** 2
        keep = np.argsort(cc, kind='stable')[:K]
        D_ = D_[par[keep]].copy()
        D_[:, k] = dl[keep]
        cost = cc[keep]
    return float(cost[0])


def decode_blocks(U, th, h, cuts):
    """The staged rounding in the model: the angles of a stage (a run of the decision order) are all rounded to the
    nearest word of their present optimum (the earlier stages decided, this one and the later ones free), as the
    tool does after a refit. cuts: decided counts after each stage. Returns the damage (Ha^2)."""
    n = U.shape[0]
    delta = np.zeros(n)
    done = 0
    for cut in cuts:
        cut = min(n, int(cut))
        if cut <= done:
            continue
        m = n - done                                        # rev indices [0, m) are still free
        rhs = -(U[:m, m:] @ delta[m:])
        opt = sl.solve_triangular(U[:m, :m], rhs, lower=False) if m else np.zeros(0)
        lo_ = n - cut                                       # this stage decides rev indices [lo_, m)
        z = np.round((th[lo_:m] + opt[lo_:m]) / h)
        delta[lo_:m] = h * z - th[lo_:m]
        done = cut
    r = U @ delta
    return float(r @ r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('--group', type=int, default=0)
    ap.add_argument('--bits', type=int, default=7)
    ap.add_argument('--rho', type=float, default=0.01)
    ap.add_argument('--chunks', type=int, default=24)
    ap.add_argument('--signed', action='store_true', help='angles in the signed range (default: any range, as the r7a runs)')
    ap.add_argument('--tree', help='a candidate directory whose tree to use (default: Flouro\'s)')
    ap.add_argument('--tree-npz', help='an npz with tree_edges (parents first, in rotation order), e.g. ThemBones\' all_c.npz')
    ap.add_argument('--quick', action='store_true', help='the cheap orders only (no conditional order)')
    ap.add_argument('--decode', action='store_true', help='decode the actual angles of the group instead of pricing the expectation: '
                    'nearest plane, the staged tool\'s block rounding on Team ThemBones\' schedules, and K-best')
    ap.add_argument('--K', default='4,16,64', help='with --decode: the K of K-best')
    a = ap.parse_args()
    t0 = time.time()
    V, W = load_state(a.table)
    W = np.abs(W)
    if a.tree_npz:
        tree = np.asarray(np.load(a.tree_npz, allow_pickle=False)['tree_edges'], dtype=np.int64)
    else:
        tree = np.asarray(D.load_candidate(a.tree)['tree'], dtype=np.int64) if a.tree else A.default_tree()
    R, B, C = W.shape
    V = V / np.linalg.norm(V, axis=2, keepdims=True)
    gi = a.group
    theta = (A.encode_signed if a.signed else A.encode)(V[gi].reshape(-1, N), tree)    # (B, N-1)
    S, hkk, z2 = group_S(theta, W[gi], tree)
    n = S.shape[0]
    sd = np.maximum(np.diag(S), 0.0)
    h = math.pi / (1 << (a.bits - 1))
    unit = 1e6 * h * h / 12.0
    mass = mass_entering(theta, tree)
    wn2 = np.sum(W[gi] ** 2, axis=1)[:, None]
    off = theta - h * np.round(theta / h)
    print(f'tree {a.tree_npz or a.tree or "Flouro"}: mass entering, mean {mass.mean():.4f}; angles with mass < 1e-6: {(mass < 1e-6).mean():.4f}')
    print(f'group {gi} of {a.table}: S {S.shape} in {time.time() - t0:.0f} s; every word rounded alone (weights re-solved) '
          f'{unit * sd.sum():.1f} mHa^2, held weights {unit * hkk.sum():.1f}; S_kk / H_kk median {np.median(sd / np.maximum(hkk, 1e-300)):.3f}', flush=True)
    shares = (1, 4, 10, 25, 64, 100)
    if a.decode:
        import schedules as SC
        full, fine4 = SC.schedule('full'), SC.schedule('fine4')
        th_flat = theta.ravel()
        sensv = (4.0 * z2[:, None] * mass).ravel()
        orders = {'sens': np.argsort(-sensv, kind='stable'), 'S_kk': np.argsort(-sd, kind='stable')}
        if not a.quick:
            orders['cond'] = np.argsort(-cond_of(S, np.ones(n, bool), a.rho), kind='stable')
        for name, order in orders.items():
            U, rev = factor(S.copy(), order)
            th = th_flat[rev]
            exp_ = unit * float((np.diag(U) ** 2).sum())
            line = f'DECODE {name:5s}: expected {exp_:8.2f}; nearest plane {1e6 * decode_sequential(U, th, h):8.2f}'
            for sch, cuts in (('full', full), ('fine4', fine4)):
                line += f'; blocks {sch} {1e6 * decode_blocks(U, th, h, [round(c * n) for c in cuts]):8.2f}'
            for K in [int(x) for x in a.K.split(',') if x]:
                line += f'; {K}-best {1e6 * decode_sequential(U, th, h, K):8.2f}'
            print(line + f' mHa^2  ({time.time() - t0:.0f} s)', flush=True)
            del U
        return

    def report(name, order):
        pv = pivots(S, order)
        tot = unit * pv.sum()
        print(f'ORDER {name:12s}: nearest plane expects {tot:8.2f} mHa^2 (x{tot / report.base:.3f} of sens); by share of the order '
              + ' '.join(f'{f}%: {unit * pv[:int(round(f / 100 * n))].sum():.2f}' for f in shares) + f'  ({time.time() - t0:.0f} s)', flush=True)
        return tot

    sens = (4.0 * z2[:, None] * mass).ravel()
    report.base = unit * pivots(S, np.argsort(-sens, kind='stable')).sum()
    report('sens', np.argsort(-sens, kind='stable'))
    report('stiff', np.argsort(-(wn2 * mass).ravel(), kind='stable'))
    report('impact', np.argsort(-(wn2 * mass * off * off).ravel(), kind='stable'))
    report('H_kk', np.argsort(-hkk, kind='stable'))
    report('S_kk', np.argsort(-sd, kind='stable'))
    if a.quick:
        return
    d0 = cond_of(S, np.ones(n, bool), a.rho)
    report(f'cond once', np.argsort(-d0, kind='stable'))
    free = np.ones(n, bool)
    order = []
    cuts = np.unique(np.round(np.linspace(0, n, a.chunks + 1)).astype(int))
    head = [int(round(f * n)) for f in (0.0025, 0.005, 0.01, 0.02, 0.04)]
    cuts = np.unique(np.concatenate([cuts, head]))
    for lo_, hi_ in zip(cuts[:-1], cuts[1:]):
        d = cond_of(S, free, a.rho)
        d[~free] = -1.0
        pick = np.argsort(-d, kind='stable')[:hi_ - lo_]
        order += pick.tolist()
        free[pick] = False
    report(f'cond x{len(cuts) - 1}', np.array(order))


if __name__ == '__main__':
    main()
