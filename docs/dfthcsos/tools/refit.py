"""The final refit at fixed words: weights w and offsets W minimizing lambda_eff with all four gates.

    ./q --long -n 2 -m 3 -- runs/dfthcsos/venv-gpu/bin/python -I docs/dfthcsos/tools/refit.py <candidate> [--out x.npz]

<candidate> is a public candidate directory (its words, tree and weights) or an npz of onebody.py
(words incl. the 76 one-body rows first, w, Wid, tree, bits). Torch on the CPU, float64.

Problem (dfthc_math, read): over w (every square of one sign, kept: w = sigma_rc q^2 with sigma the sign of
the square at the start) and W (R, C),
    minimize lambda_eff = sqrt(E_gap (2 Lambda - E_gap))
    subject to error_1 <= t1, error_2 <= t2, E_gap >= floor + margin,
with error_2^2 = ||M||^2 - 2 tr(Wb^T G Wb) + ||Wb^T S Wb||^2 in the packed pair basis (G = D^T M D,
S = D^T D over the two-body rows, Wb the weights laid out block by block), error_1 = || sum_j lambda_j
q_j q_j^T - h1'(w, W) || with the one-body rows q fixed and each row given the eigenvalue of the
eigenvector it was matched to at the start (the matching is checked again at the end, officially).

Method: PHR augmented Lagrangian (constraints scaled to O(1)), each inner problem by L-BFGS with every
|x| smoothed as sqrt(x^2 + eps^2) and eps lowered from 1e-4 to 1e-7 over the outer rounds; the smoothing
idea is goodpjw2008's (notebook 'QCC | Past the One-Norm Kink', Apache-2.0, read as text, no code taken).
The point kept is the best one whose official metrics (dfthc_ref.official_metrics) pass every gate.
"""
import argparse, math, pathlib, sys, time
import numpy as np
import torch
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402
import angles as A  # noqa: E402

N = D.N
torch.set_default_dtype(torch.float64)


def load(path):
    p = pathlib.Path(path)
    if p.is_dir():
        c = D.load_candidate(p)
        return c['words'], c['w'], c['W'], np.asarray(c['tree'], dtype=np.int64), int(c['words'].max()).bit_length()
    z = np.load(p, allow_pickle=False)
    return z['words'], z['w'], z['Wid'], np.asarray(z['tree'], dtype=np.int64), int(z['bits'])


class Model:
    def __init__(self, words, w, tree, bits):
        ref = D.reference()
        self.R, self.B, self.C = w.shape
        U = A.decode_theta(A.from_words(words, bits), tree)
        self.Q = torch.tensor(U[:N])                                             # one-body rows (76, N)
        V = U[N:]                                                                # two-body rows (n, N)
        self.n = V.shape[0]
        P = V[:, D.ROWS] * V[:, D.COLS] * D.PACKW
        M = ref['M']
        self.G = torch.tensor(P @ M @ P.T)
        self.S = torch.tensor(P @ P.T)
        self.normM2 = float((M * M).sum())
        self.VV = torch.tensor(np.einsum('np,nq->npq', V, V)).view(self.R, self.B, N, N)
        h1 = np.asarray(ref['h1_thc'])
        self.H0 = torch.tensor(h1 - 0.5 * ref['electrons'] * ref['S'] + ref['beta_1'] * np.eye(N))
        self.C0 = ref['E_upper'] - ref['ecore'] + ref['electrons'] * ref['beta_1']
        self.floor = D.E_GAP_FLOOR
        self.eye = torch.eye(self.R).view(self.R, 1, self.R, 1)

    def h1p(self, w, W):
        X = torch.einsum('rbc,rbpq->rcpq', w, self.VV)
        return self.H0 - torch.einsum('rc,rcpq->pq', W, X)

    def match(self, w, W):
        """The assignment of rows to eigenvectors (on |overlap|, as the verifier), as an index array."""
        from scipy.optimize import linear_sum_assignment
        with torch.no_grad():
            ev, E = torch.linalg.eigh(self.h1p(w, W))
            ov = (self.Q @ E).abs().numpy()
        qi, ii = linear_sum_assignment(-ov)
        perm = np.empty(N, dtype=np.int64)
        perm[qi] = ii
        return torch.tensor(perm)

    def terms(self, w, W, perm, eps):
        ab = (lambda x: x.abs()) if eps <= 0 else (lambda x: torch.sqrt(x * x + eps * eps))
        H = self.h1p(w, W)
        ev = torch.linalg.eigvalsh(H)
        R1 = torch.einsum('j,jp,jq->pq', ev[perm], self.Q, self.Q) - H
        e1sq = (R1 * R1).sum()
        Wb = (w.reshape(self.R, self.B, 1, self.C) * self.eye).reshape(self.n, self.R * self.C)
        K = Wb.T @ (self.S @ Wb)
        e2sq = self.normM2 - 2.0 * (Wb * (self.G @ Wb)).sum() + (K * K).sum()
        s = w.sum(dim=1)
        L = ab(ev).sum() + 0.25 * ((ab(w).sum(dim=1) + ab(W + s)) ** 2).sum()
        Eg = self.C0 + (ab(ev) - ev).sum() + 0.5 * (W * W).sum()
        le = torch.sqrt(torch.clamp(Eg * (2.0 * L - Eg), min=1e-30))
        return le, e1sq, e2sq, Eg, L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('candidate')
    ap.add_argument('--weights-from', help='a candidate directory with the same words whose w and W to start from')
    ap.add_argument('--margin', type=float, default=1e-7, help='Ha kept from every gate')
    ap.add_argument('--outer', type=int, default=12)
    ap.add_argument('--iters', type=int, default=400)
    ap.add_argument('--out')
    a = ap.parse_args()
    t0 = time.time()
    words, w, W, tree, bits = load(a.candidate)
    if a.weights_from:
        _, w, W, _, _ = load(a.weights_from)
    m = Model(words, w, tree, bits)
    off = D.official_metrics(words, tree, w, W, bits)
    print(f'{a.candidate}: ({m.R},{m.B},{m.C}) {bits} bits; start (official): ' +
          ', '.join(f'{k} {v:.10g}' for k, v in off.items() if isinstance(v, float)), flush=True)
    t1 = t2 = 0.020 - a.margin
    fl = m.floor + a.margin
    sig = np.sign(w.sum(axis=1))
    sig[sig == 0] = 1.0
    mixed = int(((w * sig[:, None, :]) < 0).sum())
    sigma = torch.tensor(sig).unsqueeze(1)                                      # (R, 1, C)
    q = torch.tensor(np.sqrt(np.abs(w)), requires_grad=True)
    Wt = torch.tensor(W, requires_grad=True)
    perm = m.match(torch.tensor(w), torch.tensor(W))
    with torch.no_grad():
        le, e1sq, e2sq, Eg, L = m.terms(sigma * q * q, Wt, perm, 0.0)
    print(f'  the model at the start: lambda_eff {float(le):.10f}, error_1 {1e3 * math.sqrt(float(e1sq)):.9f}, error_2 '
          f'{1e3 * math.sqrt(max(float(e2sq), 0)):.9f} mHa, E_gap {float(Eg):.10f}, Lambda {float(L):.7f}; '
          f'{int((sig < 0).sum())} of {sig.size} squares negative, {mixed} weights against their square\'s sign (made to agree)', flush=True)
    mu = np.zeros(3)
    rho = 1e2
    best = None

    def cons(e1sq, e2sq, Eg):
        return [(e1sq - t1 * t1) / (t1 * t1), (e2sq - t2 * t2) / (t2 * t2), (fl - Eg)]

    for outer in range(a.outer):
        eps = 10 ** (-4 - 3 * outer / max(1, a.outer - 1))
        opt = torch.optim.LBFGS([q, Wt], lr=1, max_iter=a.iters, tolerance_grad=1e-14, tolerance_change=1e-20,
                                history_size=40, line_search_fn='strong_wolfe')

        def closure():
            opt.zero_grad()
            le, e1sq, e2sq, Eg, _ = m.terms(sigma * q * q, Wt, perm, eps)
            f = le
            for k, c in enumerate(cons(e1sq, e2sq, Eg)):
                f = f + (torch.clamp(mu[k] + rho * c, min=0.0) ** 2 - mu[k] ** 2) / (2.0 * rho)
            f.backward()
            return f
        opt.step(closure)
        with torch.no_grad():
            le, e1sq, e2sq, Eg, L = m.terms(sigma * q * q, Wt, perm, 0.0)
            c = [float(x) for x in cons(e1sq, e2sq, Eg)]
            mu = np.maximum(0.0, mu + rho * np.array(c))
        wn, Wn = (sigma * q * q).detach().numpy(), Wt.detach().numpy()
        off = D.official_metrics(words, tree, wn, Wn, bits)
        ok = off['error_1'] <= 0.020 and off['error_2'] <= 0.020 and off['E_gap'] >= m.floor and off['gap_in_domain']
        if ok and (best is None or off['lambda_eff'] < best[0]):
            best = (off['lambda_eff'], wn.copy(), Wn.copy(), off)
        print(f'  outer {outer + 1:2d} (eps {eps:.1e}, rho {rho:.0e}): lambda_eff {off["lambda_eff"]:.9f}, error_1 {1e3 * off["error_1"]:.7f}, '
              f'error_2 {1e3 * off["error_2"]:.7f} mHa, E_gap - floor {off["E_gap"] - m.floor:+.2e}, Lambda {off["Lambda"]:.6f}; '
              f'{"passes" if ok else "FAILS"} the gates  {time.time() - t0:.0f} s', flush=True)
        if max(c) > 1e-6:
            rho = min(rho * 4.0, 1e9)
    if best is None:
        print('RESULT no point passed every gate', flush=True)
        return
    le, wn, Wn, off = best
    perm2 = m.match(torch.tensor(wn), torch.tensor(Wn))
    print(f'RESULT best passing point: lambda_eff {le:.12f} (start {D.official_metrics(words, tree, w, W, bits)["lambda_eff"]:.12f}); '
          f'{", ".join(f"{k} {v:.12g}" for k, v in off.items() if isinstance(v, float))}; matching unchanged: {bool((perm2 == perm).all())}; '
          f'{time.time() - t0:.0f} s', flush=True)
    if a.out:
        np.savez(a.out, words=words, w=wn, Wid=Wn, tree=tree, bits=bits, **{k: v for k, v in off.items() if isinstance(v, float)})
        print('saved', a.out, flush=True)


if __name__ == '__main__':
    main()
