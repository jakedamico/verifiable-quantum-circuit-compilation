"""A floor on error_2 for a group size B below the 76 orbitals: squares of rank at most B.

    ./q -n 8 -m 6 --name rankfloor -- .venv/bin/python -I docs/dfthcsos/tools/rank_floor.py B L [--iters 400] [--seconds 600]

In a DFTHC table every square of a group is X = sum_b w_b u_b u_b^T over the group's B vectors, so its
rank is at most B. This fit drops everything else a table must obey (shared vectors inside a group, one
sign per square, integer words, error_1) and keeps only that: L symmetric matrices Y_l = U_l diag(s_l)
U_l^T, each with its own B free vectors, minimizing error_2 = || M - sum_l y_l y_l^T ||_F (y = pack(Y)).
That is the shape (R, B, C) = (L, B, 1) with continuous vectors: every table with groups of B vectors and
R*C = L squares is a point of this problem, so its error_2 cannot be below this problem's minimum. What
the fit returns is a local minimum found by L-BFGS from the eigenvector start, so it is an estimate of
that floor from above, not a proof; B >= 76 is the control (the rank-L floor of floors.py, exactly).
"""
import argparse, math, pathlib, sys, time
import numpy as np
from scipy.optimize import minimize
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('B', type=int)
ap.add_argument('L', type=int)
ap.add_argument('--iters', type=int, default=400)
ap.add_argument('--seconds', type=float, default=600)
ap.add_argument('--check', action='store_true', help='compare the gradient with finite differences and stop')
args = ap.parse_args()
B, L, N, NP = min(args.B, D.N), args.L, D.N, D.NP

M = D.reference()['M']
normM2 = float((M * M).sum())
e, V = np.linalg.eigh(M)
e, V = e[::-1], V[:, ::-1]
tail = math.sqrt(float((e[L:] ** 2).sum()))
print(f'B {B} L {L}: the rank-{L} floor without a rank cap on the squares is {1e3 * tail:.3f} mHa', flush=True)

# start: the top L eigenvectors scaled by sqrt(eigenvalue), each cut to its B largest eigenvalues
U0 = np.zeros((L, N, B))
s0 = np.zeros((L, B))
for l in range(L):
    Y = np.zeros((N, N))
    Y[D.ROWS, D.COLS] = math.sqrt(max(e[l], 0.0)) * V[:, l] / D.PACKW
    Y = Y + np.tril(Y, -1).T
    d, Q = np.linalg.eigh(Y)
    keep = np.argsort(-np.abs(d))[:B]
    # the vectors carry sqrt|eigenvalue| so that both factors have gradients of similar size
    U0[l], s0[l] = Q[:, keep] * np.sqrt(np.abs(d[keep])), np.sign(d[keep])
HALF = 0.5 * D.PACKW          # d f = sum_pq G[p,q] dY[p,q] over all entries of a symmetric dY


def split(z):
    return z[:L * N * B].reshape(L, N, B), z[L * N * B:].reshape(L, B)


def fg(z):
    U, s = split(z)
    Y = np.einsum('lpb,lb,lqb->lpq', U, s, U, optimize=True)
    X = Y[:, D.ROWS, D.COLS] * D.PACKW                       # (L, NP)
    XM = X @ M
    K = X @ X.T                                              # (L, L)
    f = normM2 - 2.0 * float((XM * X).sum()) + float((K * K).sum())
    GX = 4.0 * (K @ X - XM)                                  # df/dX
    G = np.zeros((L, N, N))
    G[:, D.ROWS, D.COLS] = GX * HALF
    G = G + np.swapaxes(G, 1, 2)                             # diagonal GX, off-diagonals GX*sqrt2/2 on each side
    GU = G @ U                                               # (L, N, B)
    gU = 2.0 * GU * s[:, None, :]
    gs = np.einsum('lpb,lpb->lb', U, GU)
    return max(f, 0.0), np.concatenate([gU.ravel(), gs.ravel()])


z0 = np.concatenate([U0.ravel(), s0.ravel()])
if args.check:
    rng = np.random.default_rng(1)
    f0, g0 = fg(z0)
    for _ in range(4):
        d = rng.standard_normal(z0.size)
        d /= np.linalg.norm(d)
        h = 1e-5
        num = (fg(z0 + h * d)[0] - fg(z0 - h * d)[0]) / (2 * h)
        print(f'gradient check: analytic {g0 @ d:.8e} numeric {num:.8e}')
    sys.exit()

t0 = time.time()
f0, _ = fg(z0)
print(f'start (eigenvectors cut to rank {B}): {1e3 * math.sqrt(f0):.3f} mHa; {z0.size:,} variables', flush=True)
state = dict(it=0, last=t0)


class Stop(Exception):
    pass


def cb(z):
    state['it'] += 1
    state['z'] = z
    now = time.time()
    if now - state['last'] > 30:
        state['last'] = now
        print(f'  iter {state["it"]:4d}  {1e3 * math.sqrt(fg(z)[0]):9.3f} mHa  {now - t0:6.0f} s', flush=True)
    if now - t0 > args.seconds:
        raise Stop


try:
    res = minimize(fg, z0, jac=True, method='L-BFGS-B', callback=cb, options=dict(maxiter=args.iters, maxcor=20, ftol=1e-15, gtol=1e-12))
    z = res.x
except Stop:
    z = state['z']
f1, g1 = fg(z)
print(f'RESULT B {B} L {L}: error_2 {1e3 * math.sqrt(f1):.3f} mHa after {state["it"]} iterations, {time.time() - t0:.0f} s '
      f'(start {1e3 * math.sqrt(f0):.3f}, uncapped rank-{L} floor {1e3 * tail:.3f}); |grad| {np.linalg.norm(g1):.2e}', flush=True)
