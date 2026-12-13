"""Continuous DFTHC fits of error_2 on the GPU, for any shape (R, B, C): the table lane's fitter.

    ./q -n 2 -m 4 --name fit -- runs/dfthcsos/venv-gpu/bin/python -I docs/dfthcsos/tools/fit_gpu.py \\
        --init <candidate dir | checkpoint.npz | random:R,B,C[,seed]> [--ops dropc:1,dropb:16,split:2,...] --steps 3000 \\
        --out runs/dfthcsos/fits/<name>.npz            (./q --gpu -n 2 -m 4 -- ... in practice)

(torch is in a venv of this lane, runs/dfthcsos/venv-gpu: `uv venv` + `uv pip install torch numpy scipy`.)

The model.  Group r has B vectors v_rb (76 numbers each, any length) and C squares; square (r, c) is the
symmetric matrix X_rc = sum_b w_rbc v_rb v_rb^T, x_rc = pack(X_rc), and
    error_2 = || M - sum_rc x_rc x_rc^T ||_F
with M the packed two-body target of dfthc_ref.py (the verifier's own reference, unchanged). Weights are
kept >= 0 (every square of one sign, which is what holds Lambda on its floor: headroom.md section 2.1)
unless --signed. Vectors are continuous here; the integer words come later.

Precision.  The card runs float32 fast and float64 slowly, and error_2^2 is 1e-6 of ||M||^2, so the
loss is written as a difference from a reference point, an idea read in Team ThemBones' fit tool
(chem_factor_fit.py, `dlbfgs`; Apache-2.0; credits/dfthcsos/src-thembones-generators.md) and
written here from scratch: the residual E0 = M - X0^T X0 of the reference (V0, W0) is computed in
float64, the optimizer moves float32 offsets (dV, dW), and
    E = E0 - (dX^T X0 + X0^T dX + dX^T dX)
needs only products of small things with float32 accuracy. Every `--recenter` steps the offsets are
folded into the reference in float64; the error printed there is exact.

One evaluation costs two products of (R*C) x 2926 x 2926 (7 GFlop at the public shape).

The optimizer is L-BFGS (class LBFGS below, ours) on the variables (V, q) with W = q^2, started from a
diagonal Gauss-Newton Hessian: 8 |z_b|^2 for the components of vector b (z_b = sum_c w_bc x_c) and
16 q_bc^2 |x_c|^2 for q_bc, both damped. `--adam` keeps the first version's Adam (it disturbs a converged
table at every restart and is kept only for comparison).

Operations on a table before the fit (--ops, comma separated, applied in order):
    dropc:k     remove the k squares of every group whose removal alone raises error_2^2 least
    dropb:k     remove the k vectors of every group with the least weight
    dropr:k     remove the k groups whose removal alone raises error_2^2 least
    split:K     cut every group into K groups (vectors by spectral order of the group's core)
    addc:k      add k squares per group with small random weights
    noise:x     add Gaussian noise of size x to every vector component
    solo        the relaxation of rank_floor.py: every square becomes its own group with its own copy
                of the group's vectors, keeping the B of largest |weight| (use with --signed)
"""
import argparse, math, pathlib, sys, time
import numpy as np
import torch
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402

N, NP = D.N, D.NP


def load_state(path):
    """(V (R,B,N) unit vectors, W (R,B,C)) from a public candidate directory or a checkpoint of ours."""
    if str(path).startswith('random:'):
        # random:R,B,C[,seed]: unit vectors drawn at random and small positive weights, a start from nothing
        R, B, C, *seed = (int(x) for x in str(path)[7:].split(','))
        rng = np.random.default_rng(seed[0] if seed else 0)
        V = rng.standard_normal((R, B, N))
        return V / np.linalg.norm(V, axis=2, keepdims=True), 0.05 * np.abs(rng.standard_normal((R, B, C)))
    p = pathlib.Path(path)
    if p.is_dir():
        c = D.load_candidate(p)
        w, words = c['w'], c['words']
        R, B, C = w.shape
        U = D.decode(words, c['tree'], int(words.max()).bit_length())[N:]
        return U.reshape(R, B, N).astype(np.float64), w.astype(np.float64)
    z = np.load(p, allow_pickle=False)
    return z['V'].astype(np.float64), z['W'].astype(np.float64)


def normalize(V, W):
    n = np.linalg.norm(V, axis=2, keepdims=True)
    return V / n, W * n ** 2


def squares(V, W):
    """x (R*C, NP) float64 on the CPU."""
    R, B, _ = V.shape
    P = (V[:, :, D.ROWS] * V[:, :, D.COLS] * D.PACKW)
    return np.einsum('rbc,rbp->rcp', W, P, optimize=True).reshape(-1, NP)


def error2(V, W, M):
    X = squares(V, W)
    return float(np.linalg.norm(M - X.T @ X))


# ------------------------------------------------------------------------------------------ operations
def op_dropc(V, W, k, M):
    X = squares(V, W)
    E = M - X.T @ X
    imp = 2.0 * np.einsum('lp,lp->l', X @ E, X) + np.einsum('lp,lp->l', X, X) ** 2     # ||E + x x^T||^2 - ||E||^2
    R, B, C = W.shape
    imp = imp.reshape(R, C)
    keep = np.sort(np.argsort(imp, axis=1)[:, k:], axis=1)
    return V, np.take_along_axis(W, keep[:, None, :], axis=2)


def op_dropr(V, W, k, M):
    """Remove the k groups whose removal alone raises error_2^2 least (all their squares at once)."""
    X = squares(V, W)
    R, B, C = W.shape
    Xg = X.reshape(R, C, NP)
    E = M - X.T @ X
    imp = []
    for r in range(R):
        Y = Xg[r]
        G = Y @ Y.T
        imp.append(2.0 * float(np.einsum('cp,cp->', Y @ E, Y)) + float((G * G).sum()))   # ||E + Y^T Y||^2 - ||E||^2
    keep = np.sort(np.argsort(imp)[k:])
    return V[keep], W[keep]


def op_dropb(V, W, k):
    R, B, C = W.shape
    imp = (W ** 2).sum(axis=2) * np.linalg.norm(V, axis=2) ** 4
    keep = np.sort(np.argsort(imp, axis=1)[:, k:], axis=1)
    return np.take_along_axis(V, keep[:, :, None], axis=1), np.take_along_axis(W, keep[:, :, None], axis=1)


def op_split(V, W, K, signed):
    R, B, C = W.shape
    Bn, Cn = B // K, C // K
    Vn, Wn = [], []
    for r in range(R):
        Z = W[r] @ W[r].T
        S = (V[r] @ V[r].T) ** 2
        A = np.abs(Z) * S
        np.fill_diagonal(A, 0.0)
        d = A.sum(axis=1) + 1e-12
        _, vec = np.linalg.eigh(np.eye(B) - A / np.sqrt(d[:, None] * d[None, :]))
        order = np.argsort(vec[:, 1] / np.sqrt(d))
        for j in range(K):
            p = np.sort(order[j * Bn:(j + 1) * Bn])
            ev, evec = np.linalg.eigh(Z[np.ix_(p, p)])
            top = np.argsort(ev)[::-1][:Cn]
            w = evec[:, top] * np.sqrt(np.maximum(ev[top], 0.0))
            Vn.append(V[r][p])
            Wn.append(w if signed else np.abs(w))
    return np.array(Vn), np.array(Wn)


def op_solo(V, W, B2):
    R, B, C = W.shape
    Vn, Wn = [], []
    for r in range(R):
        for c in range(C):
            keep = np.sort(np.argsort(-np.abs(W[r, :, c]))[:B2])
            Vn.append(V[r][keep])
            Wn.append(W[r, keep, c:c + 1])
    return np.array(Vn), np.array(Wn)


# ------------------------------------------------------------------------------------------ the fit
class Core:
    """What the vector fit and the rounding share: the reference point, the float32 difference loss, the
    Gauss-Newton scales. A subclass supplies params(), table() -> (V (R,B,N), W (R,B,C)) float64 with
    autograd, and precond()."""

    def setup(self, M, shape, dev):
        self.dev = dev
        self.R, self.B, self.C = shape
        f64 = dict(dtype=torch.float64, device=dev)
        self.M = torch.tensor(M, **f64)
        self.rows, self.cols = torch.tensor(D.ROWS, device=dev), torch.tensor(D.COLS, device=dev)
        self.packw64 = torch.tensor(D.PACKW, **f64)
        self.packw = self.packw64.float()

    @torch.no_grad()
    def recenter(self):
        """Take the current table as the reference: E0 = M - X0^T X0 in float64. Returns the exact error_2."""
        V0, W0 = self.table()
        self.V0, self.W0 = V0.detach().clone(), W0.detach().clone()
        P0 = self.V0[:, :, self.rows] * self.V0[:, :, self.cols] * self.packw64
        X0 = torch.einsum('rbc,rbp->rcp', self.W0, P0)
        Xf = X0.reshape(-1, NP)
        E0 = self.M - Xf.T @ Xf
        self.f0 = float((E0 * E0).sum())
        self.P0f, self.X0f, self.E0f, self.V0f, self.W0f = P0.float(), Xf.float(), E0.float(), self.V0.float(), self.W0.float()
        K = torch.einsum('rcp,rdp->rcd', X0, X0)
        self.z2 = torch.einsum('rbc,rcd,rbd->rb', self.W0, K, self.W0)          # |z_b|^2, (R, B)
        self.x2 = torch.diagonal(K, dim1=1, dim2=2)                             # |x_c|^2, (R, C)
        return math.sqrt(self.f0)

    def evaluate(self, extra=None):
        """error_2^2 at the current variables (a float32 residual summed in float64); gradients in .grad."""
        V, W = self.table()
        dv = (V - self.V0).float()
        v0 = self.V0f
        dP = (dv[:, :, self.rows] * v0[:, :, self.cols] + v0[:, :, self.rows] * dv[:, :, self.cols]
              + dv[:, :, self.rows] * dv[:, :, self.cols]) * self.packw
        dW = (W - self.W0).float()
        dX = (torch.einsum('rbc,rbp->rcp', dW, self.P0f) + torch.einsum('rbc,rbp->rcp', self.W0f + dW, dP)).reshape(-1, NP)
        with torch.no_grad():
            Bm = dX.T @ (self.X0f + 0.5 * dX)
            E = self.E0f - Bm - Bm.T
            f = float(E.pow(2).sum(dtype=torch.float64))
            gX = -4.0 * ((self.X0f + dX) @ E)
        for p in self.params():
            p.grad = None
        sur = (dX * gX).sum().double()
        if extra is not None:
            # a penalty on top of error_2^2, given the table as float32 tensors that carry gradients
            pen = extra(W.float(), self.P0f + dP, (self.X0f + dX).view(self.R, self.C, NP))
            sur = sur + pen.double()
            f += float(pen.detach())
        sur.backward()
        return f


class Fit(Core):
    """Free vectors: variables V (R,B,N), any length, and q with W = q^2 (or W itself with --signed)."""

    def __init__(self, V, W, M, dev, signed):
        self.setup(M, W.shape, dev)
        self.signed = signed
        f64 = dict(dtype=torch.float64, device=dev)
        self.V = torch.tensor(V, **f64, requires_grad=True)
        self.q = torch.tensor(W if signed else np.sqrt(np.maximum(W, 0.0)), **f64, requires_grad=True)
        self.recenter()

    def params(self):
        return [self.V, self.q]

    def table(self):
        return self.V, (self.q if self.signed else self.q * self.q)

    @torch.no_grad()
    def precond(self):
        """Inverse of a damped diagonal Gauss-Newton Hessian, one tensor per variable."""
        hv = 8.0 * self.z2 * (self.V0 * self.V0).sum(dim=2)
        hv = (hv + 1e-2 * hv.mean()).unsqueeze(2).expand_as(self.V)
        hw = 4.0 * self.x2.unsqueeze(1) * (self.V0 * self.V0).sum(dim=2).unsqueeze(2) ** 2
        hq = hw if self.signed else 4.0 * self.q * self.q * hw
        hq = (hq + 1e-2 * hq.mean()).expand_as(self.q)
        return [1.0 / hv, 1.0 / hq]

    def sign_penalty(self, kappa, c):
        """kappa * (what mixed signs add to Lambda), for --signed fits. With a = sum_b |w_bc|, s = sum_b w_bc
        and the offset the public tables use, W = -c s, a square contributes (a + (c-1)|s|)^2 / 4 to Lambda
        against (c s)^2 / 4 when it is of one sign (headroom.md section 2.1). |.| is smoothed at 1e-6."""
        def pen(W, P, X):
            w = self.q * (self.V * self.V).sum(dim=2, keepdim=True)          # the table's weights (unit vectors)
            a = torch.sqrt(w * w + 1e-12).sum(dim=1)
            s = torch.sqrt(w.sum(dim=1) ** 2 + 1e-12)
            return kappa * 0.25 * ((a + (c - 1.0) * s) ** 2 - (c * s) ** 2).sum()
        return pen

    @torch.no_grad()
    def normalize(self):
        n = self.V.norm(dim=2, keepdim=True)
        self.V.div_(n)
        self.q.mul_(n ** 2 if self.signed else n)

    def state(self):
        V, W = self.table()
        return normalize(V.detach().cpu().numpy(), W.detach().cpu().numpy())


class LBFGS:
    """L-BFGS with a diagonal starting Hessian and a backtracking (Armijo) line search, on a Core model.
    The loss is the model's float32 difference objective, so the model is recentered every `recenter`
    iterations (an exact float64 error comes with it) and the current loss and gradient are taken again."""

    def __init__(self, model, memory=20, recenter=100, extra=None):
        self.m, self.mem, self.rc, self.extra = model, memory, recenter, extra
        self.S, self.Y, self.rho = [], [], []
        self.it = self.evals = self.resets = 0
        self.tsum = 0.0
        self.fresh()

    def flat(self, ts):
        return torch.cat([t.reshape(-1) for t in ts])

    def fresh(self):
        self.err = self.m.recenter()
        self.f = self.m.evaluate(self.extra)
        self.g = self.flat([p.grad for p in self.m.params()]).clone()
        self.h0 = self.flat(self.m.precond())

    @torch.no_grad()
    def move(self, d, t):
        o = 0
        for p in self.m.params():
            n = p.numel()
            p.add_(t * d[o:o + n].view_as(p))
            o += n

    def direction(self):
        """The two-loop recursion, kept on the card (no value is read back inside it)."""
        q = self.g.clone()
        al = []
        for s, y, r in zip(reversed(self.S), reversed(self.Y), reversed(self.rho)):
            a = r * (s @ q)
            al.append(a)
            q -= a * y
        q *= self.h0
        if self.S:
            # the diagonal is right in its proportions, not in its size (coupled directions are stiffer than
            # the sum of their diagonals says): scale it by the last pair, gamma = s.y / y.H0.y
            y = self.Y[-1]
            q *= (self.S[-1] @ y) / (y @ (self.h0 * y))
        for s, y, r, a in zip(self.S, self.Y, self.rho, reversed(al)):
            q += (a - r * (y @ q)) * s
        return -q

    def step(self):
        """One iteration. Returns False when no step could be taken (the fit has stalled)."""
        d = self.direction()
        gd = float(self.g @ d)
        if not gd < 0.0:
            self.S, self.Y, self.rho = [], [], []
            d = -self.h0 * self.g
            gd = float(self.g @ d)
        t, done = 1.0, False
        for _ in range(12):
            self.move(d, t)
            f_new = self.m.evaluate(self.extra)
            self.evals += 1
            if math.isfinite(f_new) and f_new <= self.f + 1e-4 * t * gd:
                done = True
                break
            self.move(d, -t)
            t *= 0.5 if _ else 0.25
        if not done:
            self.resets += 1
            if self.S:
                self.S, self.Y, self.rho = [], [], []   # try again from the diagonal Hessian
                self.fresh()
                return True
            return False
        g_new = self.flat([p.grad for p in self.m.params()]).clone()
        s, y = t * d, g_new - self.g
        sy = s @ y
        if float(sy) > 1e-12 * float(s.norm()) * float(y.norm()):
            self.S.append(s)
            self.Y.append(y)
            self.rho.append(1.0 / sy)
            if len(self.S) > self.mem:
                self.S.pop(0)
                self.Y.pop(0)
                self.rho.pop(0)
        self.f, self.g = f_new, g_new
        self.it += 1
        self.tsum += t
        if self.it % self.rc == 0:
            self.fresh()
        return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--init', required=True)
    ap.add_argument('--ops', default='')
    ap.add_argument('--steps', type=int, default=3000, help='L-BFGS iterations (Adam steps with --adam)')
    ap.add_argument('--adam', action='store_true')
    ap.add_argument('--lr', default='3e-4,1e-6', help='--adam: learning rate, first and last (geometric decay)')
    ap.add_argument('--memory', type=int, default=20)
    ap.add_argument('--recenter', type=int, default=100)
    ap.add_argument('--report', type=int, default=500)
    ap.add_argument('--seconds', type=float, default=3600.0)
    ap.add_argument('--signed', action='store_true')
    ap.add_argument('--aware', type=float, default=0.0, help='add aware * (h^2/12) * S, the first-order damage of rounding to --bits '
                    '(S = sum_b 4|z_b|^2 sum_k d_k v_bk^2, angles.entering_counts on --tree); staged rounding keeps about 0.003 of it')
    ap.add_argument('--bits', type=int, default=7)
    ap.add_argument('--tree', help='candidate directory whose tree --aware uses (default: Flouro\'s)')
    ap.add_argument('--kappa', type=float, default=0.0, help='--signed: Ha^2 of error_2^2 charged per Ha that mixed signs add to Lambda')
    ap.add_argument('--coff', type=float, default=1.465, help='--signed: the offset ratio c in W = -c s used to price Lambda')
    ap.add_argument('--out')
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--cpu', action='store_true')
    ap.add_argument('--check', action='store_true', help='float64: compare the gradient with finite differences, and the loss with the CPU formula')
    a = ap.parse_args()

    M = D.reference()['M']
    V, W = load_state(a.init)
    if not a.signed:
        W = np.abs(W)
    rng = np.random.default_rng(a.seed)
    print(f'init {a.init}: shape {W.shape}, error_2 {1e3 * error2(V, W, M):.4f} mHa', flush=True)
    for op in [o for o in a.ops.split(',') if o]:
        name, _, arg = op.partition(':')
        if name == 'dropc':
            V, W = op_dropc(V, W, int(arg), M)
        elif name == 'dropb':
            V, W = op_dropb(V, W, int(arg))
        elif name == 'dropr':
            V, W = op_dropr(V, W, int(arg), M)
        elif name == 'split':
            V, W = op_split(V, W, int(arg), a.signed)
        elif name == 'addc':
            W = np.concatenate([W, 1e-4 * np.abs(rng.standard_normal(W.shape[:2] + (int(arg),)))], axis=2)
        elif name == 'noise':
            V = V + float(arg) * rng.standard_normal(V.shape)
        elif name == 'solo':
            V, W = op_solo(V, W, int(arg) if arg else W.shape[1])
        else:
            raise SystemExit(f'unknown op {op}')
        V, W = normalize(V, W)
        print(f'after {op}: shape {W.shape}, error_2 {1e3 * error2(V, W, M):.4f} mHa', flush=True)

    dev = 'cpu' if a.cpu or not torch.cuda.is_available() else 'cuda'
    torch.manual_seed(a.seed)
    if a.check:
        fit = Fit(V, W, M, dev, a.signed)
        with torch.no_grad():
            fit.V.add_(1e-3 * torch.randn_like(fit.V))
            fit.q.add_(1e-3 * torch.randn_like(fit.q))
        f = fit.evaluate()
        Vc, Wc = (x.detach().cpu().numpy() for x in fit.table())
        print(f'loss {f:.10e}; CPU formula {error2(Vc, Wc, M) ** 2:.10e}')
        gV, gq = fit.V.grad.clone(), fit.q.grad.clone()
        for _ in range(3):
            eV, eq = torch.randn_like(gV), torch.randn_like(gq)
            h = 1e-5       # float32 loss: smaller steps drown in its noise, larger ones in the third derivative
            vals = []
            for sgn in (1, -1):
                with torch.no_grad():
                    fit.V.add_(sgn * h * eV)
                    fit.q.add_(sgn * h * eq)
                vals.append(fit.evaluate())
                with torch.no_grad():
                    fit.V.sub_(sgn * h * eV)
                    fit.q.sub_(sgn * h * eq)
            print(f'gradient check: analytic {float((gV * eV).sum() + (gq * eq).sum()):.6e} numeric {(vals[0] - vals[1]) / (2 * h):.6e}')
        return

    fit = Fit(V, W, M, dev, a.signed)
    t0 = time.time()
    e_start = math.sqrt(fit.f0)
    best = (e_start, fit.state())
    print(f'fit on {dev}: shape ({fit.R},{fit.B},{fit.C}), {fit.R * fit.B} vectors, {fit.R * fit.C} squares, start {1e3 * e_start:.4f} mHa; '
          f'{a.steps} {"Adam steps" if a.adam else "L-BFGS iterations"}, recenter every {a.recenter}', flush=True)
    step = 0
    if a.adam:
        lr0, lr1 = (float(x) for x in a.lr.split(','))
        opt = torch.optim.Adam(fit.params(), lr=lr0, betas=(0.9, 0.999), eps=1e-30)
        while step < a.steps and time.time() - t0 < a.seconds:
            for g in opt.param_groups:
                g['lr'] = lr0 * (lr1 / lr0) ** (step / max(1, a.steps - 1))
            fit.evaluate()
            opt.step()
            step += 1
            if step % a.recenter == 0 or step == a.steps:
                e = fit.recenter()
                if e < best[0]:
                    best = (e, fit.state())
                if step % a.report < a.recenter or step == a.steps:
                    print(f'  step {step:7d}  error_2 {1e3 * e:9.4f} mHa  best {1e3 * best[0]:9.4f}  {time.time() - t0:6.0f} s', flush=True)
    else:
        extra = fit.sign_penalty(a.kappa, a.coff) if a.signed and a.kappa > 0 else None
        if a.aware > 0:
            import angles as A
            tr = np.asarray(D.load_candidate(a.tree)['tree'], dtype=np.int64) if a.tree else A.default_tree()
            dk = torch.tensor(A.entering_counts(tr), dtype=torch.float32, device=dev)
            diag = torch.tensor(np.flatnonzero(D.ROWS == D.COLS), device=dev)
            hh = (math.pi / (1 << (a.bits - 1))) ** 2 / 12.0
            prev = extra

            def extra(W, P, X, prev=prev):
                z = torch.einsum('rbc,rcp->rbp', W, X)
                S = (4.0 * (z * z).sum(dim=2) * (P[:, :, diag] @ dk)).sum()
                return a.aware * hh * S + (prev(W, P, X) if prev is not None else 0.0)
            fit.aware_S = lambda: float(extra(fit.W0f, fit.P0f, fit.X0f.view(fit.R, fit.C, NP)) / (a.aware * hh))
        opt = LBFGS(fit, memory=a.memory, recenter=a.recenter, extra=extra)
        while step < a.steps and time.time() - t0 < a.seconds:
            if not opt.step():
                print(f'  stalled at iteration {step}', flush=True)
                break
            step += 1
            if step % a.recenter == 0 and (opt.err < best[0] or a.aware > 0 or (a.signed and a.kappa > 0)):
                best = (opt.err, fit.state())          # with a penalty the last point is kept, not the least error_2
            if step % a.report == 0:
                if a.aware > 0:
                    print(f'  iter {step:6d}  S {fit.aware_S():8.3f}', end='')
                print(f'  iter {step:6d}  error_2 {1e3 * opt.err:9.4f} mHa  best {1e3 * best[0]:9.4f}  {time.time() - t0:6.0f} s  '
                      f'({opt.evals / max(1, opt.it):.2f} evaluations and mean step {opt.tsum / max(1, opt.it):.3f} an iteration, {opt.resets} resets)', flush=True)
    e = fit.recenter()
    if e < best[0] or a.aware > 0 or (a.signed and a.kappa > 0):
        best = (e, fit.state())
    Vb, Wb = best[1]
    check = error2(Vb, Wb, M)
    print(f'RESULT shape ({fit.R},{fit.B},{fit.C}) {"signed" if a.signed else "one-signed"}: error_2 {1e3 * check:.4f} mHa (start {1e3 * e_start:.4f}) '
          f'after {step} {"Adam steps" if a.adam else "L-BFGS iterations"}, {time.time() - t0:.0f} s; ops "{a.ops}" from {a.init}', flush=True)
    if a.signed:
        aa, ss = np.abs(Wb).sum(axis=1), np.abs(Wb.sum(axis=1))
        exc = 0.25 * ((aa + (a.coff - 1.0) * ss) ** 2 - (a.coff * ss) ** 2).sum()
        print(f'  signs: {int((aa - ss > 1e-9).sum())} of {aa.size} squares carry both; sum of a - |s| = {(aa - ss).sum():.4f}; '
              f'Lambda above its floor at c = {a.coff}: {exc:.4f} Ha = {0.178 * exc:.3f}% of the cost', flush=True)
    if a.out:
        pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        np.savez(a.out, V=Vb, W=Wb, error_2=check, init=str(a.init), ops=a.ops)
        print(f'saved {a.out}', flush=True)


if __name__ == '__main__':
    main()
