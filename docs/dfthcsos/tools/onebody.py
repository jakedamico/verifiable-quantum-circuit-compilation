"""From a two-body table (words and weights) to the one-body side: offsets, one-body rows, error_1.

    runs/dfthcsos/venv-gpu/bin/python -I docs/dfthcsos/tools/onebody.py <table> [--out file.npz]

<table> is a public candidate directory (its two-body words and weights are taken, its one-body rows and
offsets are not) or a rounded table of round_gpu.py. Torch on the CPU, float64; nothing here is large.

The verifier's one-body side (dfthc_math, read): h1' = H0 - sum_rc W_rc X_rc with H0 = h1_thc - eta S/2
+ beta_1 I and W the identity weights (H2_I - sum_b w); E_gap = C0 + 2 neg + sum W^2 / 2 with neg the sum
of |negative eigenvalues of h1'|; Lambda = sum |eig h1'| + 1/4 sum_rc (sum_b |w_rbc| + |W_rc + s_rc|)^2;
lambda_eff = sqrt(E_gap (2 Lambda - E_gap)). The 76 one-body rows are matched to h1''s eigenvectors by a
one-to-one assignment on |overlap|, each takes its eigenvector's eigenvalue, and error_1 =
|| sum_j lambda_j q_j q_j^T - h1' ||_F.

Stage A, offsets: W minimizing lambda_eff with E_gap held at its floor (a penalty; it ends on the floor
to 1e-9 Ha), from W = -c s with the c that puts E_gap on the floor.
Stage B, one-body rows: the eigenvectors of h1', encoded in the signed range (angles.encode_signed), and
rounded in stages like the two-body rows (round_gpu.py): the most sensitive angles first, every stage
followed by a refit of the free angles on || sum_j lambda_j q_j q_j^T - h1' ||^2 with the assignment of
the start, then the offsets W refitted with the rows fixed (error_1 + lambda_eff + the gap floor).
The numbers printed at the end come from dfthc_ref.official_metrics, the verifier's own function.

Status (Dec 3): work in progress, not yet a candidate maker. On the public base's two-body table, the first
version (offsets for lambda_eff alone, rows rounded against a fixed h1') gave error_1 27.98 mHa and Lambda
283.11 (public: 20.00 and 282.43). This version smooths the offsets' kinks and rounds the rows with the
offsets free (kappa trades error_1^2 against lambda_eff). The final refit of w and W with all four gates
is not written yet.
"""
import argparse, math, pathlib, sys, time
import numpy as np
import torch
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402
import angles as A  # noqa: E402
import round_gpu as RG  # noqa: E402

N = D.N
torch.set_default_dtype(torch.float64)


def load_two_body(path):
    """words (R*B, 75) in [0, 2^bits), w (R, B, C), tree, bits."""
    p = pathlib.Path(path)
    if p.is_dir():
        c = D.load_candidate(p)
        return c['words'][N:], c['w'], np.asarray(c['tree'], dtype=np.int64), int(c['words'].max()).bit_length()
    z = np.load(p, allow_pickle=False)
    return z['words'], z['W'], np.asarray(z['tree'], dtype=np.int64), int(z['bits'])


class OneBody:
    def __init__(self, words2, w, tree, bits):
        ref = D.reference()
        self.ref = ref
        self.R, self.B, self.C = w.shape
        self.tree, self.bits = tree, bits
        self.h = math.pi / (1 << (bits - 1))
        V = A.decode_theta(A.from_words(words2, bits), tree).reshape(self.R, self.B, N)
        X = np.einsum('rbc,rbp,rbq->rcpq', w, V, V, optimize=True)                        # (R, C, N, N)
        self.X = torch.tensor(X)
        self.s = torch.tensor(w.sum(axis=1))
        self.a = torch.tensor(np.abs(w).sum(axis=1))
        h1 = np.asarray(ref['h1_thc'])
        self.H0 = torch.tensor(h1 - 0.5 * ref['electrons'] * ref['S'] + ref['beta_1'] * np.eye(N))
        self.C0 = ref['E_upper'] - ref['ecore'] + ref['electrons'] * ref['beta_1']
        self.floor = D.E_GAP_FLOOR

    def h1p(self, W):
        return self.H0 - torch.einsum('rc,rcpq->pq', W, self.X)

    def lam(self, W, ev, eps=0.0):
        """Lambda, E_gap, lambda_eff; with eps > 0 every |x| is sqrt(x^2 + eps^2) (the smoothing of the
        one-norm's kinks that goodpjw2008's notebook describes; written here from its description)."""
        ab = (lambda x: x.abs()) if eps <= 0.0 else (lambda x: torch.sqrt(x * x + eps * eps))
        L = ab(ev).sum() + 0.25 * ((self.a + ab(W + self.s)) ** 2).sum()
        E = self.C0 + (ab(ev) - ev).sum() + 0.5 * (W * W).sum()
        return L, E, torch.sqrt(torch.clamp(E * (2.0 * L - E), min=1e-30))

    def offsets(self, W0=None, iters=200, rho=1e6, margin=2e-9, eps_list=(1e-2, 3e-3, 1e-3, 3e-4, 1e-4, 3e-5, 1e-5, 3e-6, 1e-6, 0.0)):
        """Stage A: W minimizing lambda_eff with E_gap held on its floor, by a continuation in eps.
        Returns the best W whose exact E_gap is on the floor (to the margin)."""
        if W0 is None:
            s = self.s
            lo, hi = 1.0, 3.0
            for _ in range(60):                       # c with E_gap(-c s) on the floor
                c = 0.5 * (lo + hi)
                _, E, _ = self.lam(-c * s, torch.linalg.eigvalsh(self.h1p(-c * s)))
                lo, hi = (c, hi) if E < self.floor else (lo, c)
            W0 = -hi * s
        W = W0.clone().requires_grad_(True)
        best = (float('inf'), W0.clone())
        for eps in eps_list:
            opt = torch.optim.LBFGS([W], lr=1, max_iter=iters, tolerance_grad=1e-15, tolerance_change=1e-18, history_size=30,
                                    line_search_fn='strong_wolfe')

            def closure():
                opt.zero_grad()
                ev = torch.linalg.eigvalsh(self.h1p(W))
                _, E, le = self.lam(W, ev, eps)
                _, Ex, _ = self.lam(W, ev)
                f = le + rho * torch.relu(self.floor + margin - Ex) ** 2
                f.backward()
                return f
            opt.step(closure)
            with torch.no_grad():
                ev = torch.linalg.eigvalsh(self.h1p(W))
                _, Ex, lx = self.lam(W, ev)
                if Ex >= self.floor and float(lx) < best[0]:
                    best = (float(lx), W.detach().clone())
        return best[1]

    def penalty_terms(self, W, eps):
        ev = torch.linalg.eigvalsh(self.h1p(W))
        _, E, le = self.lam(W, ev, eps)
        _, Ex, _ = self.lam(W, ev)
        return ev, le, Ex

    def report(self, W, Q=None):
        with torch.no_grad():
            H = self.h1p(W)
            ev, E = torch.linalg.eigh(H)
            L, Eg, le = self.lam(W, ev)
            out = dict(Lambda=float(L), E_gap=float(Eg), lambda_eff=float(le), pos=float(torch.relu(ev).sum()),
                       neg=float(torch.relu(-ev).sum()))
            if Q is not None:
                out['error_1'] = error1_matched(Q, H)
        return out


def error1_matched(Q, H):
    """error_1 as the verifier computes it: rows Q (76, N) matched to the eigenvectors of H on |overlap|."""
    from scipy.optimize import linear_sum_assignment
    Qn = Q.detach().numpy() if torch.is_tensor(Q) else Q
    Hn = H.detach().numpy() if torch.is_tensor(H) else H
    ev, E = np.linalg.eigh(Hn)
    ov = np.abs(Qn @ E)
    qi, ii = linear_sum_assignment(-ov)
    lam = np.empty(len(ev))
    lam[qi] = ev[ii]
    return float(np.linalg.norm(np.einsum('j,jp,jq->pq', lam, Qn, Qn) - Hn))


class RowRounder:
    """Stage B: the one-body rows' angles, rounded in stages with refits (same scheme as round_gpu.py)."""

    def __init__(self, H, tree, bits, ob=None, W=None, kappa=1e-4, eps=1e-6):
        self.H = H
        ev, E = torch.linalg.eigh(H)
        self.ev = ev
        self.ob, self.kappa, self.eps = ob, kappa, eps
        self.W = None if W is None else W.clone().requires_grad_(True)
        self.h = math.pi / (1 << (bits - 1))
        self.wlo, self.whi = -(1 << (bits - 2)), (1 << (bits - 2)) - 1
        th = A.encode_signed(E.T.numpy(), tree)                 # rows = eigenvectors
        self.theta = torch.tensor(th, requires_grad=True)
        self.frozen = torch.zeros(th.shape, dtype=torch.bool)
        self.fixed = torch.zeros(th.shape)
        iv, im = RG.paths_of(tree)
        self.iv, self.im = torch.tensor(iv), torch.tensor(im)

    def rows(self):
        th = torch.where(self.frozen, self.fixed, self.theta)
        trig = torch.cat([torch.cos(th), torch.sin(th), torch.ones((th.shape[0], 1))], dim=1)
        q = trig[:, self.iv].prod(dim=2)
        amp = trig[:, self.im].prod(dim=2)
        return q, amp * amp

    def loss(self, H=None, ev=None):
        q, _ = self.rows()
        H = self.H if H is None else H
        ev = self.ev if ev is None else ev
        R = torch.einsum('j,jp,jq->pq', ev, q, q) - H
        return (R * R).sum()

    def loss_w(self):
        """With the offsets free: error_1^2 (eigenvalues of h1'(W), the assignment of the start)
        + kappa * lambda_eff (smoothed) + rho * (gap below the floor)^2."""
        H = self.ob.h1p(self.W)
        ev, le, Ex = self.ob.penalty_terms(self.W, self.eps)
        f1 = self.loss(H, ev)
        return f1 + self.kappa * le + 1e6 * torch.relu(self.ob.floor + 2e-9 - Ex) ** 2, f1

    @torch.no_grad()
    def sensitivity(self):
        """s_ji: error_1^2 per rad^2 on angle i of row j, to first order: 4 lambda_j^2 m_ji (m = mass entering)."""
        _, m = self.rows()
        return 4.0 * (self.ev ** 2).unsqueeze(1) * m

    def set_residues(self, res, mod):
        """res, mod (76, 75): the residue mod `mod` each one-body word must have (plant_codes.py / plant_levels.py
        onebody_res, onebody_mod), -1 where free."""
        self.res = torch.tensor(res, dtype=torch.int64)
        self.mod = torch.tensor(np.maximum(np.broadcast_to(np.asarray(mod), res.shape), 1), dtype=torch.float64)

    @torch.no_grad()
    def offsets(self):
        x = self.theta / self.h
        w = torch.clamp(torch.round(x), self.wlo, self.whi)
        if getattr(self, 'res', None) is not None:
            M, r = self.mod, self.res.double().clamp_min(0.0)
            wr = M * torch.round((x - r) / M) + r
            wr = torch.minimum(torch.maximum(wr, self.wlo + torch.remainder(r - self.wlo, M)), self.whi - torch.remainder(self.whi - r, M))
            w = torch.where(self.res >= 0, wr, w)
        return self.theta - self.h * w

    def refit(self, iters):
        free = ~self.frozen
        if self.W is None and not bool(free.any()):
            return float(self.loss())
        params = [self.theta] + ([self.W] if self.W is not None else [])
        opt = torch.optim.LBFGS(params, lr=1, max_iter=iters, tolerance_grad=1e-14, tolerance_change=1e-18,
                                history_size=30, line_search_fn='strong_wolfe')

        def closure():
            opt.zero_grad()
            f = self.loss() if self.W is None else self.loss_w()[0]
            f.backward()
            self.theta.grad[self.frozen] = 0.0
            return f
        opt.step(closure)
        if self.W is None:
            return float(self.loss())
        with torch.no_grad():
            H = self.ob.h1p(self.W)
            self.H, self.ev = H, torch.linalg.eigvalsh(H)
            return float(self.loss(H, self.ev))

    @torch.no_grad()
    def freeze(self, budget):
        o = self.offsets()
        sens = self.sensitivity()
        imp = sens * o * o
        free = ~self.frozen
        key = torch.where(free, -sens, torch.full_like(sens, float('inf'))).flatten()
        idx = torch.argsort(key)[:int(free.sum())]
        cum = torch.cumsum(imp.flatten()[idx], 0)
        b = min(budget, 0.25 * float(cum[-1]))
        k = min(len(idx), max(int((cum <= b).sum()), int(math.ceil(0.01 * len(idx))), 1))
        sel = torch.zeros(imp.numel(), dtype=torch.bool)
        sel[idx[:k]] = True
        sel = sel.view_as(imp)
        self.fixed[sel] = (self.theta - o)[sel]
        self.frozen |= sel
        return k, float(imp[sel].sum())

    def words(self):
        th = torch.where(self.frozen, self.fixed, self.theta).detach().numpy()
        return A.to_signed_words(th, int(round(math.log2(math.pi / self.h))) + 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('--budget', type=float, default=10.0, help='mHa^2 of predicted error_1^2 frozen per stage')
    ap.add_argument('--iters', type=int, default=200)
    ap.add_argument('--fixed-w', action='store_true', help='stage B against the stage-A h1prime (the first version)')
    ap.add_argument('--kappa', type=float, default=1e-4, help='stage B: Ha^2 of error_1^2 per Ha of lambda_eff')
    ap.add_argument('--residues', help='npz of plant_codes.py / plant_levels.py: the one-body rows follow its onebody_res, onebody_mod')
    ap.add_argument('--out')
    a = ap.parse_args()
    t0 = time.time()
    words2, w, tree, bits = load_two_body(a.table)
    ob = OneBody(words2, w, tree, bits)
    W = ob.offsets()
    print(f'{a.table}: ({ob.R},{ob.B},{ob.C}) {bits} bits. Stage A, offsets: {ob.report(W)}  {time.time() - t0:.0f} s', flush=True)
    H = ob.h1p(W).detach()
    rr = RowRounder(H, tree, bits, ob=None if a.fixed_w else ob, W=None if a.fixed_w else W, kappa=a.kappa)
    if a.residues:
        zr = np.load(a.residues, allow_pickle=False)
        rr.set_residues(zr['onebody_res'], zr['onebody_mod'] if 'onebody_mod' in zr.files else zr['mod'])
        print(f'  planted residues on the one-body rows: {int((zr["onebody_res"] >= 0).sum()):,} words restricted', flush=True)
    q0, _ = rr.rows()
    print(f'  rows = eigenvectors, encoded: error_1 {1e3 * error1_matched(q0, H):.6f} mHa; nearest words would give', end=' ')
    with torch.no_grad():
        th0 = rr.theta.detach().clone()
        rr.theta.copy_(th0 - rr.offsets())
        qn, _ = rr.rows()
        print(f'{1e3 * error1_matched(qn, H):.3f} mHa', flush=True)
        rr.theta.copy_(th0)
    stage = 0
    while bool((~rr.frozen).any()):
        k, imp = rr.freeze(a.budget * 1e-6)
        f = rr.refit(a.iters)
        stage += 1
        if stage % 5 == 0 or not bool((~rr.frozen).any()):
            print(f'  stage {stage:3d}: froze {k:5d} (predicted +{1e6 * imp:8.3f} mHa^2), free {int((~rr.frozen).sum()):5d}; '
                  f'error_1 (fixed assignment) {1e3 * math.sqrt(f):.4f} mHa  {time.time() - t0:.0f} s', flush=True)
    q, _ = rr.rows()
    q = q.detach()
    words1 = rr.words()
    if getattr(rr, 'res', None) is not None:
        sw_ = np.where(words1 >= (1 << (bits - 1)), words1 - (1 << bits), words1)
        rrn, mm = rr.res.numpy(), rr.mod.numpy().astype(np.int64)
        print(f'  planted residues kept on the one-body words: {int(((rrn >= 0) & (np.mod(sw_, mm) != rrn)).sum())} violated', flush=True)
    if rr.W is not None:
        W = rr.W.detach()
        H = ob.h1p(W)
    e1 = error1_matched(q, H)
    print(f'  rows rounded: error_1 {1e3 * e1:.4f} mHa (official matching); offsets now {ob.report(W)}', flush=True)
    words = np.concatenate([words1, words2], axis=0)
    m = D.official_metrics(words, tree, w, W.numpy(), bits)
    print('RESULT official_metrics:', {k: (round(v, 9) if isinstance(v, float) else v) for k, v in m.items()}, f'{time.time() - t0:.0f} s', flush=True)
    if a.out:
        np.savez(a.out, words=words, w=w, Wid=W.numpy(), tree=tree, bits=bits, **{k: v for k, v in m.items() if isinstance(v, float)})
        print('saved', a.out)


if __name__ == '__main__':
    main()
