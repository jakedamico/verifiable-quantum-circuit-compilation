"""Progressive rounding of a continuous DFTHC table to b-bit angle words, on the GPU.

    ./q --gpu -n 2 -m 4 --name round -- runs/dfthcsos/venv-gpu/bin/python -I docs/dfthcsos/tools/round_gpu.py \\
        <checkpoint.npz of fit_gpu.py> --bits 7 --out runs/dfthcsos/fits/<name>.rounded.npz

Rounding every angle of a continuous table to its nearest word wrecks it (the control: 14 mHa -> 175 mHa
at 7 bits, angles.py). The public tables are rounded in stages instead: some angles are put on the grid
and frozen, everything still free is refitted, and so on until nothing is free (ahmedberatozer's
progressive rounding, as described in the header of Team ThemBones' chem_cd7_round.py; read, not copied:
credits/dfthcsos/src-thembones-generators.md). This is our own version of that:

  * the variables are the angles themselves (theta, on the verifier's Givens tree) and q with W = q^2;
  * the sensitivity of error_2^2 to angle i of vector b is s_bi = 4 |z_b|^2 m_bi (angles.py: z_b = sum_c
    w_bc x_c, m_bi the mass that enters the rotation), so freezing an angle at offset o from the grid costs
    about s_bi o^2 before any refit: its impact;
  * a stage freezes the share --share of the free angles at their nearest words, then refits everything
    still free for --iters L-BFGS iterations (fit_gpu.LBFGS, started from the diagonal 2 s_bi for the
    angles). Which angles go first is --order: `low`, the least impact; `high`, the most impact; `sens`,
    the most sensitive (largest s_bi) whatever their offset, so that what is frozen last, with nothing left
    to repair it, is what matters least;
  * with --mu > 0 the refits carry the penalty mu * sum_free s_bi (h/pi)^2 sin^2(pi theta/h), which is
    mu * (impact) near the grid: free angles are drawn to words before they are frozen;
  * in the signed range (the default), free angles must stay inside [lowest word, highest word] (to half a
    step): the decode is periodic, so a refit moves them past +-pi/2 freely, and there their nearest legal
    word is far (the first signed-range run, without this, climbed to 49.7 mHa by half way). --edge
    e0,e1,n first draws the free angles outside the range back inside, by n refits with a penalty
    e * s_bi * (distance outside)^2 rising from e0 to e1 (default 1 to 1000 in 6 refits), and e1 then stays
    on through every later refit;
  * --anneal mu0,mu1,n runs n refits first with nothing frozen and mu rising geometrically from mu0 to
    mu1: every angle is drawn to a word at once, gently at first, while the others and the weights make
    up for it. What it reaches is frozen afterwards by the stages above (--share 1 freezes all at once);
  * --aware a adds a * (h^2/12) * sum_free s_bi, the damage expected from offsets not yet known, and --live
    lets the s_bi inside both penalties follow the table, so that the fit lowers the sensitivities
    themselves (the purpose of the "rounding-aware descent" in the public tool, done here in closed form);
  * --ahead K restricts the mu penalty to the K most sensitive free angles, those next in line under
    --order sens: they are drawn to their words while the rest of the table makes up for it;
  * --budget x sizes a stage by damage instead of by count: angles are frozen in the order given until
    their predicted impact adds up to x mHa^2, so the stages are small where the angles are heavy;
  * when fewer than --tail angles are free they are all frozen, and the weights are refitted alone.

The loss is the float32 difference objective of fit_gpu.py; the decode runs in float64. The result is
checked on the CPU with the verifier's own decode from the integer words.
"""
import argparse, math, pathlib, sys, time
import numpy as np
import torch
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402
import angles as A  # noqa: E402
import fit_gpu as F  # noqa: E402
from schedules import schedule  # noqa: E402,F401

N, NP = D.N, D.NP


def paths_of(tree):
    """The decode as products. On these trees a child is zero before its own edge, so edge i = (p, c)
    makes v_c = sin(theta_i) v_p and v_p = cos(theta_i) v_p: every component is a product of sines and
    cosines along its path, and the mass entering edge i is the square of the parent's product so far.
    Returns index arrays into [cos(theta_0..), sin(theta_0..), 1]: (N, L) for the components and
    (N-1, L) for the parents before each edge, padded with the 1."""
    m = len(tree)
    lists = {0: []}
    before = []
    for i, (p, c) in enumerate(tree):
        p, c = int(p), int(c)
        assert p in lists and c not in lists, 'tree must be parent-before-child with every child new'
        before.append(list(lists[p]))
        lists[c] = lists[p] + [m + i]
        lists[p] = lists[p] + [i]
    L = max(len(v) for v in lists.values())
    pad = 2 * m
    iv = np.full((m + 1, L), pad, dtype=np.int64)
    for k, v in lists.items():
        iv[k, :len(v)] = v
    im = np.full((m, L), pad, dtype=np.int64)
    for i, v in enumerate(before):
        im[i, :len(v)] = v
    return iv, im


@torch.no_grad()
def group_stiffness(T, u, w, I, J, s, free=None, rho=0.01, chunk=1024):
    """The Gauss-Newton stiffness of every angle of one group with the group's own weights re-solved (Team ThemBones'
    S_kk, r48_chem_q7c_sdiag.py; written here from its formulas, order_model.py has the derivation):
        S_kk = H_kk - H_kw H_ww^-1 H_wk,
    and with `free` (bool (B*(N-1),)) also their CONDITIONAL stiffness (r67_chem_path_cond.py)
        d_k = 1 / ((S_FF + rho diag(S_FF))^-1)_kk     (the weights and every other free angle of the group re-solved).
    T (B, N-1, N) tangents dV/dtheta, u (B, N) unit vectors, w (B, C) weights; float64 on the card. ~2.3 GB at B 127."""
    B, C = w.shape
    m = N - 1
    dev = w.device
    p = u[:, I] * u[:, J] * s                                           # (B, P)
    q = ((T[:, :, I] * u[:, None, J] + u[:, None, I] * T[:, :, J]) * s).reshape(B * m, -1)
    x = w.T @ p                                                         # (C, P)
    g = w @ x                                                           # (B, P)
    bk = torch.arange(B, device=dev).repeat_interleave(m)
    Qg = q @ g.T                                                        # Qg[k, b] = q_k . g_b
    qg = Qg[torch.arange(B * m, device=dev), bk]
    hkk = 2.0 * ((g * g).sum(1)[bk] * (q * q).sum(1) + qg * qg)
    Gqp, Gqx = q @ p.T, q @ x.T
    S = None
    if free is not None:
        Ggg = g @ g.T
        S = q @ q.T
        for i in range(0, B * m, chunk):
            j = min(B * m, i + chunk)
            S[i:j] *= Ggg[bk[i:j]][:, bk]
            S[i:j] += Qg[i:j][:, bk] * Qg[:, bk[i:j]].T
        S *= 2.0
    del q
    Ggp, Ggx = g @ p.T, g @ x.T
    Gpp, Gxx, Gxp = p @ p.T, x @ x.T, x @ p.T
    wb = torch.arange(B, device=dev).repeat_interleave(C)
    wc = torch.arange(C, device=dev).repeat(B)
    Hww = 2.0 * (Gxx[wc][:, wc] * Gpp[wb][:, wb] + Gxp[wc][:, wb] * Gxp[wc][:, wb].T)
    Hww.diagonal().add_(1e-10 * Hww.trace() / (B * C))
    L = torch.linalg.cholesky(Hww)
    del Hww
    Haw = 2.0 * (Ggx[bk][:, wc] * Gqp[:, wb] + Ggp[bk][:, wb] * Gqx[:, wc])     # (B*m, B*C)
    Y = torch.linalg.solve_triangular(L, Haw.T, upper=False)                   # Haw Hww^-1 Hwa = Y'Y
    del Haw, L
    sd = (hkk - (Y * Y).sum(0)).clamp_min(0.0)
    if free is None:
        return sd, None
    S.addmm_(Y.T, Y, alpha=-1.0)
    del Y
    F_ = free.nonzero().squeeze(1)
    d = torch.zeros(B * m, dtype=w.dtype, device=dev)
    if len(F_):
        M = S[F_][:, F_]
        del S
        M = 0.5 * (M + M.T)
        dg = M.diagonal().clamp_min(0.0).clone()
        for ridge in (1e-9, 1e-5):
            Mr = M.clone()
            Mr.diagonal().add_(rho * dg + ridge * float(dg.max()))
            Lc, info = torch.linalg.cholesky_ex(Mr)
            del Mr
            if int(info) == 0:
                break
        assert int(info) == 0, 'S_FF is not positive definite'
        del M
        Li = torch.linalg.solve_triangular(Lc, torch.eye(len(F_), dtype=w.dtype, device=dev), upper=False)
        d[F_] = 1.0 / (Li * Li).sum(0)                                 # diag((L L')^-1) = column norms of L^-1
    return sd, d


class StageLM:
    """Team ThemBones' in-stage second-order refit (chem_own2_lmstage.py, read as text; written again here): a
    Levenberg-Marquardt step on every free angle and every weight (W >= 0), the frozen words held, Gauss-Newton plus
    lam x the exact Gauss-Newton diagonal, solved by conjugate gradients preconditioned by that diagonal; lam carried
    from stage to stage. Model f = 1/2 ||X'X - M||^2 (error_2^2 = 2 f), X (R*C, P) = sum_b W_bc p_b.
    Where their JAX code differentiates through the decode, the products here are closed forms in the tangents
    T = dV/dtheta (n, N-1, N), which are small: J d = dX from dV = T dtheta; J'Y by a scatter over the pairs; the
    diagonal from |q_k|^2 = 2 x mass entering and g_b . q_k = T_k . (the pair scatter of g_b)."""

    def __init__(self, rd, cg=1500, cgtol=1e-2, lam=1e-2, lam_min=1e-7, dead_rel=1e-10):
        self.rd, self.CG, self.TOL = rd, cg, cgtol
        self.lam, self.lam_min, self.dead_rel = lam, lam_min, dead_rel

    def _state(self, th, W):
        rd = self.rd
        T_np, V_np = A.tangents(th.detach().cpu().numpy(), rd.tree_np)
        self.T = torch.as_tensor(T_np, dtype=torch.float64, device=rd.dev)               # (n, N-1, N)
        self.V = torch.as_tensor(V_np, dtype=torch.float64, device=rd.dev)               # (n, N)
        self.p = self.V[:, rd.rows] * self.V[:, rd.cols] * rd.packw64                    # (n, P)
        self.W = W
        self.X = torch.einsum('rbc,rbp->rcp', W, self.p.view(rd.R, rd.B, -1)).reshape(rd.R * rd.C, -1)
        self.G = self.X @ self.X.T

    def fval(self, th, W):
        rd = self.rd
        V, _ = rd.decode(th)
        p = V[:, rd.rows] * V[:, rd.cols] * rd.packw64
        X = torch.einsum('rbc,rbp->rcp', W, p.view(rd.R, rd.B, -1)).reshape(rd.R * rd.C, -1)
        r = X.T @ X - rd.M
        return 0.5 * float((r * r).sum())

    def _scatter(self, gp):
        """dL/dV from dL/dp (n, P): p = V_I V_J s."""
        rd = self.rd
        gs = gp * rd.packw64
        gV = torch.zeros_like(self.V)
        gV.index_add_(1, rd.rows, gs * self.V[:, rd.cols])
        gV.index_add_(1, rd.cols, gs * self.V[:, rd.rows])
        return gV

    def jvp(self, dth, dW):
        rd = self.rd
        dV = torch.einsum('nkj,nk->nj', self.T, dth)
        dp = (dV[:, rd.rows] * self.V[:, rd.cols] + self.V[:, rd.rows] * dV[:, rd.cols]) * rd.packw64
        dX = torch.einsum('rbc,rbp->rcp', dW, self.p.view(rd.R, rd.B, -1)) + torch.einsum('rbc,rbp->rcp', self.W, dp.view(rd.R, rd.B, -1))
        return dX.reshape(rd.R * rd.C, -1)

    def vjp(self, Ct):
        rd = self.rd
        Cv = Ct.view(rd.R, rd.C, -1)
        gW = torch.einsum('rcp,rbp->rbc', Cv, self.p.view(rd.R, rd.B, -1))
        gp = torch.einsum('rbc,rcp->rbp', self.W, Cv).reshape(rd.R * rd.B, -1)
        gth = torch.einsum('nkj,nj->nk', self.T, self._scatter(gp))
        return gth, gW

    def gn(self, dth, dW):
        dX = self.jvp(dth, dW)
        return self.vjp(2.0 * (self.G @ dX + (self.X @ dX.T) @ self.X))

    def diag(self):
        rd = self.rd
        Xv = self.X.view(rd.R, rd.C, -1)
        g = torch.einsum('rbc,rcp->rbp', self.W, Xv).reshape(rd.R * rd.B, -1)           # g_b
        mass = (self.T * self.T).sum(-1)                                                 # |dV/dtheta_k|^2
        gq = torch.einsum('nkj,nj->nk', self.T, self._scatter(g))
        dth = 2.0 * ((g * g).sum(1, keepdim=True) * 2.0 * mass + gq * gq)
        xp = torch.einsum('rcp,rbp->rbc', Xv, self.p.view(rd.R, rd.B, -1))
        x2 = (Xv * Xv).sum(-1)                                                          # (R, C)
        p2 = (self.p * self.p).sum(1).view(rd.R, rd.B, 1)
        dW = 2.0 * (x2[:, None, :] * p2 + xp * xp)
        return dth, dW

    @torch.no_grad()
    def refit(self, steps=25, seconds=25.0, stop=0.01, lam0=0.0, lam_start=0.0, stop_lam=0.0):
        """One stage's refit, on the Rounder's present state. Returns info (error_2^2 in mHa^2 before and after, ...)."""
        rd = self.rd
        t0 = time.time()
        th = rd.angles_now().detach().clone()
        W = (rd.q.detach() ** 2).clone()
        free = (~rd.frozen).double()
        f_in = self.fval(th, W)
        f_cur, gains, it, cgs, rejected = f_in, [], 0, [], 0
        lam = lam_start if lam_start > 0 else max(self.lam, lam0)
        while it < steps and time.time() - t0 < seconds:
            self._state(th, W)
            r = self.X.T @ self.X - rd.M
            f = 0.5 * float((r * r).sum())
            gth, gW = self.vjp(2.0 * (self.X @ r))
            dgt, dgw = self.diag()
            tfloor = self.dead_rel * float((dgt * free).max()) + 1e-300
            mth = free * (dgt > tfloor).double()
            dgt, dgw = dgt.clamp_min(tfloor), dgw.clamp_min(1e-30)
            mv = ((W > 0) | (gW < 0)).double()
            bt, bv = -gth * mth, -gW * mv
            accepted, tries = False, 0
            while not accepted and tries < 8:
                tries += 1
                i1, i2 = mth / ((1.0 + lam) * dgt), mv / ((1.0 + lam) * dgw)
                x1, x2 = torch.zeros_like(th), torch.zeros_like(W)
                r1, r2 = bt.clone(), bv.clone()
                z1, z2 = i1 * r1, i2 * r2
                p1, p2 = z1.clone(), z2.clone()
                rz = float((r1 * z1).sum() + (r2 * z2).sum())
                b2, k = rz, 0
                while k < self.CG and rz > self.TOL * self.TOL * b2:
                    o1, o2 = self.gn(p1 * mth, p2 * mv)
                    a1, a2 = mth * (o1 + lam * dgt * p1), mv * (o2 + lam * dgw * p2)
                    pAp = float((p1 * a1).sum() + (p2 * a2).sum())
                    al = rz / max(pAp, 1e-300)
                    x1.add_(al * p1)
                    x2.add_(al * p2)
                    r1.sub_(al * a1)
                    r2.sub_(al * a2)
                    y1, y2 = i1 * r1, i2 * r2
                    rz2 = float((r1 * y1).sum() + (r2 * y2).sum())
                    be = rz2 / max(rz, 1e-300)
                    p1, p2 = y1 + be * p1, y2 + be * p2
                    rz, k = rz2, k + 1
                cgs.append(k)
                d1, d2 = x1 * mth, x2 * mv
                o1, o2 = self.gn(d1, d2)
                pred = -(float((gth * d1).sum() + (gW * d2).sum()) + 0.5 * float((o1 * d1).sum() + (o2 * d2).sum()))
                th2, W2 = th + d1, (W + d2).clamp_min(0.0)
                f2 = self.fval(th2, W2)
                rho = (f - f2) / max(pred, 1e-300)
                if f2 < f:
                    accepted = True
                    th, W = th2, W2
                    if rho > 0.6:
                        lam = max(lam / 3.0, self.lam_min)
                    elif rho < 0.25:
                        lam *= 2.0
                else:
                    rejected += 1
                    lam *= 4.0
            it += 1
            if not accepted:
                break
            gains.append(2e6 * (f_cur - f2))
            f_cur = f2
            if len(gains) >= 3 and sum(gains[-3:]) < stop and (stop_lam <= 0 or lam < stop_lam):
                break
        self.lam = max(lam, self.lam_min)
        rd.theta.copy_(torch.where(rd.frozen, rd.theta, th))
        rd.q.copy_(W.sqrt())
        return {'e2_in': 2e6 * f_in, 'e2_out': 2e6 * f_cur, 'steps': it, 'rejected': rejected,
                'seconds': time.time() - t0, 'cg_mean': float(np.mean(cgs)) if cgs else 0.0, 'lam': self.lam}


class Rounder(F.Core):
    def __init__(self, theta, W, M, tree, bits, dev, signed_range=True):
        self.setup(M, W.shape, dev)
        self.h = math.pi / (1 << (bits - 1))
        # the signed range: words in [-2^(bits-2), 2^(bits-2) - 1] (bit 5 = bit 6 at 7 bits), or any word
        self.wlo, self.whi = (-(1 << (bits - 2)), (1 << (bits - 2)) - 1) if signed_range else (-1e9, 1e9)
        self.res, self.mod = None, 1        # set_residues: words of some angles restricted to one residue mod M
        f64 = dict(dtype=torch.float64, device=dev)
        self.theta = torch.tensor(theta, **f64, requires_grad=True)          # (n, N-1)
        self.q = torch.tensor(np.sqrt(np.maximum(W, 0.0)), **f64, requires_grad=True)
        self.frozen = torch.zeros(theta.shape, dtype=torch.bool, device=dev)
        self.fixed = torch.zeros(theta.shape, **f64)
        self.tree_np = np.asarray(tree, dtype=np.int64)
        self.rank_tab = None                    # rank values of the sdiag / cond orders (rank_table())
        iv, im = paths_of(tree)
        self.iv, self.im = torch.tensor(iv, device=dev), torch.tensor(im, device=dev)
        self.mu, self.aware, self.live = 0.0, 0.0, False
        self.legal = False
        self.edge = 0.0
        self.ahead, self.pull = 0, None
        self.recenter()

    def params(self):
        return [self.theta, self.q]

    def angles_now(self):
        return torch.where(self.frozen, self.fixed, self.theta)

    def decode(self, th):
        """V (n, N) and the mass entering every edge (n, N-1), as products along the tree's paths."""
        trig = torch.cat([torch.cos(th), torch.sin(th), torch.ones((th.shape[0], 1), dtype=th.dtype, device=th.device)], dim=1)
        v = trig[:, self.iv].prod(dim=2)
        amp = trig[:, self.im].prod(dim=2)
        return v, amp * amp

    def table(self):
        V, mass = self.decode(self.angles_now())
        self.mass, self.mass_live = mass.detach(), mass
        return V.view(self.R, self.B, N), self.q * self.q

    @torch.no_grad()
    def recenter(self):
        e = super().recenter()
        self.sens = 4.0 * self.z2.reshape(-1, 1) * self.mass          # s_bi
        if getattr(self, 'eps', 0.0) > 0.0:
            # a fresh rounding direction for the aware objective: every free angle a uniform offset in half a step
            self.dir = (torch.rand_like(self.theta) - 0.5) * self.h * (~self.frozen)
        return e

    def evaluate(self, extra=None):
        """With eps > 0, the rounding-aware objective: the mean of the error at theta + eps d and theta - eps d,
        d a random offset of every free angle within half a step (fresh at every recentering); to third order the
        error plus eps^2/2 d'Hd, a penalty on the error's curvature along the rounding still to come
        (ThemBones' --aware, chem_cd7_round.py's header, read as text; written here from that description)."""
        if getattr(self, 'eps', 0.0) <= 0.0 or not hasattr(self, 'dir'):
            return super().evaluate(extra)
        g = None
        fs = 0.0
        for sgn in (1.0, -1.0):
            with torch.no_grad():
                self.theta.add_(sgn * self.eps * self.dir)
            f = super().evaluate(extra)
            with torch.no_grad():
                self.theta.sub_(sgn * self.eps * self.dir)
            gr = [p_.grad.clone() for p_ in self.params()]
            g = gr if g is None else [a_ + b_ for a_, b_ in zip(g, gr)]
            fs += f
        for p_, gg in zip(self.params(), g):
            p_.grad = 0.5 * gg
        return 0.5 * fs

    @torch.no_grad()
    def precond(self):
        ht = 2.0 * self.sens * torch.where(self.pulled(), torch.full_like(self.sens, 1.0 + self.mu), torch.ones_like(self.sens))
        ht = ht + 1e-2 * ht.mean()
        pt = torch.where(self.frozen, torch.zeros_like(ht), 1.0 / ht)
        hq = 16.0 * self.q * self.q * self.x2.unsqueeze(1)
        hq = (hq + 1e-2 * hq.mean()).expand_as(self.q)
        return [pt, 1.0 / hq]

    def penalty(self):
        """sum over the free angles of s_bi * (aware * h^2/12 + mu * (h/pi)^2 sin^2(pi theta/h)): what rounding
        them would add to error_2^2, `aware` times the mean over offsets not yet known plus `mu` times the
        value at the present offsets. With --live the sensitivities s_bi are functions of the table inside
        the penalty, so the fit can also lower them; without, they are the constants of the last recentering."""
        if self.mu <= 0.0 and self.aware <= 0.0 and self.edge <= 0.0:
            return None
        top = self.whi * self.h + 0.5 * self.h          # above this a free angle can only take the highest word
        bot = self.wlo * self.h - 0.5 * self.h          # below this, only the lowest

        def pen(W, P, X):
            if self.legal:
                # the pull toward each angle's own legal word (its residue grid, inside the range): the impact
                # s * (theta - h w)^2 that freezing it now would cost, w held fixed for the gradient
                w = self.words_now().detach()
                per = self.aware * self.h ** 2 / 12.0 + self.mu * (self.theta - self.h * w) ** 2
            else:
                per = self.aware * self.h ** 2 / 12.0 + self.mu * (self.h / math.pi) ** 2 * torch.sin(math.pi * self.theta / self.h) ** 2
            if self.live:
                K = torch.einsum('rcp,rdp->rcd', X, X)
                z2 = torch.einsum('rbc,rcd,rbd->rb', W, K, W).reshape(-1, 1)
                sens = 4.0 * z2.double() * self.mass_live
            else:
                sens = self.sens
            out = (sens * per)[self.pulled()].sum()
            if self.edge > 0.0:
                # both ends of the signed range: a free angle outside it would take a word far from itself
                over = (torch.relu(self.theta - (top - 0.05 * self.h)) + torch.relu((bot + 0.05 * self.h) - self.theta))[~self.frozen]
                out = out + self.edge * ((self.sens[~self.frozen] + 1e-6 * self.sens.mean()) * over * over).sum()
            return out
        return pen

    @torch.no_grad()
    def pulled(self):
        """The angles the penalty acts on: every free one, or with --ahead K the K most sensitive free ones
        (those next in line under --order sens), chosen again after every freeze."""
        if self.ahead <= 0:
            return ~self.frozen
        if self.pull is None:
            key = torch.where(self.frozen, torch.full_like(self.sens, -1.0), self.sens).flatten()
            k = min(self.ahead, int((~self.frozen).sum()))
            self.pull = torch.zeros(key.numel(), dtype=torch.bool, device=self.dev)
            if k > 0:
                self.pull[torch.topk(key, k).indices] = True
            self.pull = self.pull.view_as(self.sens) & ~self.frozen
        return self.pull

    def set_residues(self, res, mod):
        """res (n, N-1) ints: the residue mod `mod` an angle's word must have (planted relations: plant_codes.py,
        plant_levels.py), -1 where the word is free; `mod` one number or an array of res's shape (per angle).
        Words are signed (two's complement), so a residue is the same in both readings."""
        self.res = torch.tensor(res, dtype=torch.int64, device=self.dev)
        mod = np.asarray(mod)
        self.mod = int(mod) if mod.ndim == 0 else torch.tensor(np.maximum(mod, 1), dtype=torch.float64, device=self.dev)

    @torch.no_grad()
    def words_now(self):
        """The nearest allowed word of every angle (float, in units of h)."""
        x = self.theta / self.h
        w = torch.clamp(torch.round(x), self.wlo, self.whi)
        if self.res is not None:
            M, r = self.mod, self.res.double().clamp_min(0.0)
            wr = M * torch.round((x - r) / M) + r
            lo = self.wlo + torch.remainder(r - self.wlo, M)          # the lowest word with that residue
            hi = self.whi - torch.remainder(self.whi - r, M)          # the highest
            wr = torch.minimum(torch.maximum(wr, lo), hi)
            w = torch.where(self.res >= 0, wr, w)
        return w

    @torch.no_grad()
    def offsets(self):
        """theta minus its word: the nearest allowed word (inside the range, and of its planted residue)."""
        return self.theta - self.h * self.words_now()

    @torch.no_grad()
    def rank_table(self, order, rho=0.01):
        """Rank values from the present state (larger = frozen first): sdiag = S_kk, cond = the conditional
        stiffness (group_stiffness()). Groups one at a time; the tangents come from angles.tangents on the CPU."""
        th = self.angles_now().detach().cpu().numpy()
        Wt = (self.q.detach() ** 2)
        T_all, u_all = A.tangents(th, self.tree_np)
        out = torch.zeros(th.shape, dtype=torch.float64, device=self.dev)
        free_all = (~self.frozen).reshape(self.R, self.B * (N - 1))
        for r in range(self.R):
            sl_ = slice(r * self.B, (r + 1) * self.B)
            T_ = torch.as_tensor(T_all[sl_], dtype=torch.float64, device=self.dev)
            u_ = torch.as_tensor(u_all[sl_], dtype=torch.float64, device=self.dev)
            sd, d = group_stiffness(T_, u_, Wt[r], self.rows, self.cols, self.packw64,
                                    free=free_all[r] if order == 'cond' else None, rho=rho)
            out[sl_] = (d if order == 'cond' else sd).view(self.B, N - 1)
            del T_, u_
        if self.dev != 'cpu':
            torch.cuda.empty_cache()
        self.rank_tab = out
        return out

    @torch.no_grad()
    def freeze_count(self, target, order, dead=1e-18):
        """Freeze free angles at their nearest allowed words, in the order given, until `target` angles are frozen
        in all (Team ThemBones' cumulative schedules). Orders: sens (4 |z_b|^2 mass), stiff (|w_b|^2 mass), impact
        (|w_b|^2 mass offset^2, their default), sdiag / cond (rank_table()). Dead angles first when nothing is planted
        (they cost nothing), last under codes. Returns (number frozen now, their first-order impact sens offset^2)."""
        o = self.offsets()
        imp = self.sens * o * o
        free = ~self.frozen
        k = min(int(free.sum()), max(0, int(target) - int(self.frozen.sum())))
        if k == 0:
            return 0, 0.0
        wn2 = (self.q.detach() ** 4).sum(-1).reshape(-1, 1)
        val = {'sens': self.sens, 'stiff': wn2 * self.mass, 'impact': wn2 * self.mass * o * o,
               'sdiag': self.rank_tab, 'cond': self.rank_tab}[order]
        key = torch.where(free, -val, torch.full_like(imp, float('inf')))
        deadm = free & (self.sens <= dead)
        key = torch.where(deadm, torch.full_like(imp, -float('inf') if self.res is None else 1e300), key)
        pick = torch.topk(key.flatten(), k, largest=False).indices
        sel = torch.zeros(imp.numel(), dtype=torch.bool, device=self.dev)
        sel[pick] = True
        sel = sel.view_as(imp)
        self.fixed[sel] = (self.theta - o)[sel]
        self.frozen |= sel
        self.pull = None
        return k, float(imp[sel].sum())

    @torch.no_grad()
    def freeze(self, share, order, dead=1e-18, budget=None):
        """Freeze free angles at their nearest words: `share` of them, or with a budget (Ha^2) as many, in
        the order given, as have a predicted impact of that much together (at least 0.2% of the free ones).
        Returns (number frozen now, their predicted impact)."""
        o = self.offsets()
        imp = self.sens * o * o
        free = ~self.frozen
        nfree = int(free.sum())
        k = nfree if share >= 1.0 else max(1, int(round(share * nfree)))
        if budget is not None and share < 1.0:
            rank = {'low': imp, 'high': -imp, 'sens': -self.sens}[order]
            key = torch.where(free, rank, torch.full_like(imp, float('inf')))
            if self.res is None:                        # under codes dead angles go last (see below)
                key = torch.where(free & (self.sens <= dead), torch.full_like(imp, -float('inf')), key)
            idx = torch.argsort(key.flatten())[:nfree]
            cum = torch.cumsum(imp.flatten()[idx], 0)
            budget = min(budget, 0.25 * float(cum[-1]))         # the tail gets its stages too
            k = int((cum <= budget).sum())
            k = min(nfree, max(k, int(math.ceil(0.002 * nfree)), 1))
        rank = {'low': imp, 'high': -imp, 'sens': -self.sens}[order]
        key = torch.where(free, rank, torch.full_like(imp, float('inf')))
        # dead angles (no mass enters) cost nothing wherever they sit: they go first in either order, except
        # under planted codes, where they go last so that the codes can spend their parities for free (they cost
        # nothing at either parity in plant_levels.choose(); dead words, dfthcsos2's dead_words.py)
        if self.res is None:
            key = torch.where(free & (self.sens <= dead), torch.full_like(imp, -float('inf')), key)
        else:
            key = torch.where(free & (self.sens <= dead), torch.full_like(imp, 1e300), key)
        pick = torch.topk(key.flatten(), k, largest=False).indices
        sel = torch.zeros(imp.numel(), dtype=torch.bool, device=self.dev)
        sel[pick] = True
        sel = sel.view_as(imp)
        self.fixed[sel] = (self.theta - o)[sel]
        self.frozen |= sel
        self.pull = None
        return k, float(imp[sel].sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('--bits', type=int, default=7)
    ap.add_argument('--share', type=float, default=0.25, help='share of the free angles frozen per stage')
    ap.add_argument('--order', choices=['low', 'high', 'sens', 'stiff', 'impact', 'sdiag', 'cond'], default='low',
                    help='stiff, impact, sdiag, cond: Team ThemBones\' orders (with --schedule): |w|^2 mass, |w|^2 mass offset^2, '
                         'the stiffness with the group\'s weights re-solved, and with every other free angle of the group too')
    ap.add_argument('--schedule', help='full | long | fineK: Team ThemBones\' cumulative frozen shares, in place of --share / --budget')
    ap.add_argument('--late-iters', type=int, default=0, help='with --schedule: iterations of the stages after --late-from (0 = --iters)')
    ap.add_argument('--late-from', type=float, default=0.25)
    ap.add_argument('--block', type=int, default=1000, help='with --schedule: a stage refit runs in blocks of this many iterations')
    ap.add_argument('--stop', type=float, default=2e-9, help='with --schedule: a stage ends when a block lowers error_2 by less (Ha)')
    ap.add_argument('--rank-every', type=int, default=1, help='with --order sdiag / cond: stages between recomputes of the rank table')
    ap.add_argument('--rho', type=float, default=0.01, help='with --order cond: the ridge, rho x diag(S_FF)')
    # Team ThemBones' in-stage Levenberg-Marquardt windows (StageLM; their final runs: --lm-until 0.1 --lm-lam-start 1e-3
    # --lm-stop-lam 0.1 --lm-steps 15 --lm-seconds 300 and --lm2-from 0.75 --lm2-until 1.0 --lm2-steps 30 --lm2-seconds 600)
    ap.add_argument('--lm-from', type=float, default=0.0)
    ap.add_argument('--lm-until', type=float, default=0.0, help='with --schedule: stages whose frozen share is in [lm-from, this] end with LM (0 = off)')
    ap.add_argument('--lm-steps', type=int, default=25)
    ap.add_argument('--lm-seconds', type=float, default=25.0)
    ap.add_argument('--lm2-from', type=float, default=0.0)
    ap.add_argument('--lm2-until', type=float, default=0.0, help='a second LM window (0 = off)')
    ap.add_argument('--lm2-steps', type=int, default=30)
    ap.add_argument('--lm2-seconds', type=float, default=600.0)
    ap.add_argument('--lm-stop', type=float, default=0.01, help='LM stops when its last 3 steps gained less (mHa^2)')
    ap.add_argument('--lm-lam-start', type=float, default=0.0, help='each stage\'s LM starts at this lam (0 = carried)')
    ap.add_argument('--lm-stop-lam', type=float, default=0.0, help='the stop rule only while lam is below this (0 = always)')
    ap.add_argument('--lm-cg', type=int, default=1500)
    ap.add_argument('--lm-cgtol', type=float, default=1e-2)
    ap.add_argument('--iters', type=int, default=300, help='L-BFGS iterations of the refit after every stage')
    ap.add_argument('--final', type=int, default=1000, help='L-BFGS iterations on the weights alone at the end')
    ap.add_argument('--pre', type=int, default=0, help='iterations with nothing frozen first (with --mu: drawing angles to words)')
    ap.add_argument('--mu', type=float, default=0.0)
    ap.add_argument('--eps', type=float, default=0.0, help='rounding-aware objective: mean error at theta +- eps d, d within half a step per free angle')
    ap.add_argument('--legal', action='store_true', help='the mu pull goes to each angle\'s nearest legal word (its planted residue, the range) '
                    'as s * (theta - h w)^2, instead of the plain grid\'s sin^2')
    ap.add_argument('--aware', type=float, default=0.0, help='weight of the expected rounding damage of the free angles (1 = in full)')
    ap.add_argument('--live', action='store_true', help='sensitivities inside the penalty follow the table (the fit may lower them)')
    ap.add_argument('--edge', default='1,1000,6', help='e0,e1,n: n refits first that draw the free angles outside the signed range back inside it, the penalty rising from e0 to e1; e1 then stays on through every later refit (signed range only; "0" turns it off)')
    ap.add_argument('--anneal', help='mu0,mu1,n: n refits with nothing frozen and mu rising from mu0 to mu1, before the stages')
    ap.add_argument('--any-range', action='store_true', help='words anywhere in [0, 2^bits) (the first version); default: the signed range')
    ap.add_argument('--residues', help='npz of plant_codes.py: res (n, N-1) residues mod `mod` (-1 free) for the two-body rows')
    ap.add_argument('--replant', help='npz of plant_levels.py: start from its residues and choose the codes again every --replant-every stages, '
                    'the frozen words pinned and the free angles priced where they are now (the public tool re-chooses its codewords at every stage)')
    ap.add_argument('--replant-every', type=int, default=4)
    ap.add_argument('--ahead', type=int, default=0, help='with --mu: the penalty acts on the K most sensitive free angles only')
    ap.add_argument('--tail', type=int, default=200)
    ap.add_argument('--budget', type=float, help='mHa^2 of predicted impact frozen per stage (instead of --share)')
    ap.add_argument('--seconds', type=float, default=None, help='after this many seconds every free angle is frozen (default 3000; '
                    'with --schedule no cap unless given)')
    ap.add_argument('--no-carriers', action='store_true', help='leave the words without the carrier gauge (default: gauge_table.gauge last)')
    ap.add_argument('--state', help='with --schedule: the rounding state is saved here after every stage, and a run that finds it '
                    'resumes after its last stage (same arguments)')
    ap.add_argument('--tree', help='a candidate directory whose tree to use (default: Flouro\'s)')
    ap.add_argument('--out')
    a = ap.parse_args()

    M = D.reference()['M']
    V, W = F.load_state(a.table)
    W = np.abs(W)
    tree = np.asarray(D.load_candidate(a.tree)['tree'], dtype=np.int64) if a.tree else A.default_tree()
    R, B, C = W.shape
    theta = (A.encode if a.any_range else A.encode_signed)(V.reshape(-1, N), tree)
    e_in = F.error2(V, W, M)
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    rd = Rounder(theta, W, M, tree, a.bits, dev, signed_range=not a.any_range)
    replant = None
    if a.replant:
        import plant_levels as PL
        zp = np.load(a.replant, allow_pickle=False)
        rd.set_residues(zp['res'], zp['mod'])
        replant = dict(levels=PL.parse_levels([str(x) for x in zp['levels']], int(zp['J'])), J=int(zp['J']), low=int(zp['low']),
                       theta_ob=zp['theta_ob'], s_ob=zp['s_ob'], codes=PL.codes_from_arrays(zp), PL=PL)
        print(f'  replanting every {a.replant_every} stages: {int((zp["res"] >= 0).sum()):,} angles restricted at the start ({a.replant})', flush=True)
    if a.residues:
        zr = np.load(a.residues, allow_pickle=False)
        rd.set_residues(zr['res'], zr['mod'])
        print(f'  planted residues: {int((zr["res"] >= 0).sum()):,} angles restricted, mod {sorted(set(np.unique(zr["mod"]).tolist()))} ({a.residues})', flush=True)
    rd.mu, rd.aware, rd.live, rd.ahead = a.mu, a.aware, a.live, a.ahead
    rd.legal = a.legal
    rd.eps = a.eps
    rd.recenter()
    print(f'rounding {a.table}: shape ({R},{B},{C}) to {a.bits} bits, {theta.size:,} angles; error_2 {1e3 * e_in:.4f} mHa '
          f'(on the GPU model {1e3 * math.sqrt(rd.f0):.4f}); share {a.share} order {a.order} iters {a.iters} mu {a.mu}', flush=True)
    t0 = time.time()

    def refit(iters):
        opt = F.LBFGS(rd, extra=rd.penalty())
        for _ in range(iters):
            if not opt.step():
                break
        return rd.recenter(), opt.it

    if a.pre:
        e, n = refit(a.pre)
        print(f'  pre: {n} iterations, error_2 {1e3 * e:.4f} mHa  {time.time() - t0:.0f} s', flush=True)
    if a.edge and a.edge != '0' and not a.any_range:
        e0, e1, ns = a.edge.split(',')
        e0, e1, ns = float(e0), float(e1), int(ns)
        top = rd.whi * rd.h + 0.5 * rd.h
        bot = rd.wlo * rd.h - 0.5 * rd.h
        for k in range(ns):
            rd.edge = e0 * (e1 / e0) ** (k / max(1, ns - 1))
            e, n = refit(a.iters)
            with torch.no_grad():
                over = ((rd.theta > top) | (rd.theta < bot)) & ~rd.frozen
                o = rd.offsets()
                dmg = float((rd.sens * o * o).sum())
            print(f'  edge {k + 1:3d}: penalty {rd.edge:9.2f}, {n:4d} it; error_2 {1e3 * e:8.4f} mHa; angles outside the range {int(over.sum()):5d}; '
                  f'nearest-word damage now {1e6 * dmg:10.1f} mHa^2  {time.time() - t0:5.0f} s', flush=True)
        rd.edge = e1                                     # held through every later refit
    if a.anneal:
        mu0, mu1, ns = a.anneal.split(',')
        mu0, mu1, ns = float(mu0), float(mu1), int(ns)
        for k in range(ns):
            rd.mu = mu0 * (mu1 / mu0) ** (k / max(1, ns - 1))
            e, n = refit(a.iters)
            o = rd.offsets()
            left = float((rd.sens * o * o)[~rd.frozen].sum())
            S = float(rd.sens.sum())
            print(f'  anneal {k + 1:3d}: mu {rd.mu:8.3f}, {n:4d} it; error_2 {1e3 * e:8.4f} mHa; rounding now would add {1e6 * left:10.2f} mHa^2 '
                  f'before any refit (S {S:7.2f}); angles within 5% of a step of a word: {float((o.abs() < 0.05 * rd.h).double().mean()):.3f}  {time.time() - t0:5.0f} s', flush=True)
        rd.mu = a.mu
    def do_replant():
        PL = replant['PL']
        with torch.no_grad():
            th2 = rd.angles_now().cpu().numpy()
            s2 = rd.sens.cpu().numpy()
            pin2 = rd.frozen.cpu().numpy()
        nob = replant['theta_ob'].shape[0]
        th_all = np.concatenate([replant['theta_ob'], th2])
        s_all = np.concatenate([replant['s_ob'], s2])
        pin = np.concatenate([np.zeros((nob, th2.shape[1]), dtype=bool), pin2])
        res, mod, codes, dmg = PL.choose(th_all, s_all, replant['levels'], replant['J'], replant['low'], a.bits, pinned=pin, codes=replant['codes'],
                                         any_range=a.any_range)
        replant['codes'] = codes
        replant['res'], replant['mod'] = res, mod
        rd.set_residues(res[nob:], mod[nob:])
        bad = int((pin2 & (res[nob:] >= 0) & (np.mod(np.round(th2 / rd.h).astype(np.int64), mod[nob:]) != res[nob:])).sum())
        return float(dmg[-1][3][nob:].sum()), bad

    def refit_blocks(iters):
        """Team ThemBones' stage refit: L-BFGS in blocks of --block iterations, recentered in float64 between
        blocks; the stage ends when a block lowers error_2 by less than --stop, and a block that raised it is undone
        (their R8 guard; only without penalties, which may raise the error on purpose)."""
        opt = F.LBFGS(rd, extra=rd.penalty())
        e_prev, done = opt.err, 0
        guard = rd.mu == 0.0 and rd.aware == 0.0 and rd.eps == 0.0
        while done < iters:
            saved = [p_.detach().clone() for p_ in rd.params()]
            n, stalled = 0, False
            while n < min(a.block, iters - done):
                if not opt.step():
                    stalled = True
                    break
                n += 1
            done += n
            opt.fresh()
            e = opt.err
            if guard and (not math.isfinite(e) or e > e_prev + 1e-7):
                with torch.no_grad():
                    for p_, v_ in zip(rd.params(), saved):
                        p_.copy_(v_)
                e = rd.recenter()
                break
            if stalled or e_prev - e < a.stop:
                e_prev = e
                break
            e_prev = e
        return rd.recenter(), done

    stage, total = 0, theta.size
    lm = StageLM(rd, cg=a.lm_cg, cgtol=a.lm_cgtol) if (a.lm_until > 0 or a.lm2_until > 0) else None
    if a.schedule:
        shares = schedule(a.schedule)
        k0 = 0
        if a.state and pathlib.Path(a.state).exists():
            zs = np.load(a.state, allow_pickle=False)
            with torch.no_grad():
                rd.theta.copy_(torch.as_tensor(zs['theta'], device=rd.dev))
                rd.q.copy_(torch.as_tensor(zs['q'], device=rd.dev))
                rd.frozen.copy_(torch.as_tensor(zs['frozen'], device=rd.dev))
                rd.fixed.copy_(torch.as_tensor(zs['fixed'], device=rd.dev))
            k0, stage = int(zs['k_st']) + 1, int(zs['stage'])
            if lm is not None:
                lm.lam = float(zs['lm_lam'])
            e_res = rd.recenter()
            print(f'  resumed from {a.state} after stage {stage} (frozen {float(rd.frozen.double().mean()):.4f}): error_2 {1e3 * e_res:.4f} mHa', flush=True)
        for k_st, frac in enumerate(shares):
            if k_st < k0:
                continue
            if a.seconds is not None and time.time() - t0 > a.seconds:
                frac = 1.0
            if a.order in ('sdiag', 'cond') and frac < 1.0 and (k_st % max(1, a.rank_every) == 0 or rd.rank_tab is None):
                t_r = time.time()
                rd.rank_table(a.order, a.rho)
                t_rank = time.time() - t_r
            else:
                t_rank = 0.0
            nfree = int((~rd.frozen).sum())
            k, imp = rd.freeze_count(int(round(frac * total)), a.order)
            e_hit = rd.recenter()
            iters = a.late_iters if (a.late_iters and frac > a.late_from) else a.iters
            e, n = refit_blocks(iters) if frac < 1.0 else (e_hit, 0)
            lm_note = ''
            if lm is not None and frac < 1.0:
                w1 = a.lm_until > 0 and a.lm_from <= frac <= a.lm_until
                w2 = a.lm2_until > 0 and a.lm2_from <= frac <= a.lm2_until
                if w1 or w2:
                    info = lm.refit(steps=a.lm_steps if w1 else a.lm2_steps, seconds=a.lm_seconds if w1 else a.lm2_seconds,
                                    stop=a.lm_stop, lam_start=a.lm_lam_start, stop_lam=a.lm_stop_lam)
                    e = rd.recenter()
                    lm_note = (f'; LM {info["steps"]} steps ({info["rejected"]} rejected, CG {info["cg_mean"]:.0f}, lam {info["lam"]:.1e}, '
                               f'{info["seconds"]:.0f} s) -> {1e3 * e:8.4f} mHa')
            stage += 1
            if replant is not None and stage % a.replant_every == 0 and frac < 1.0:
                t_r = time.time()
                dmg_r, bad_r = do_replant()
                print(f'  replant after stage {stage}: nearest-word damage of the free angles under the new codes {1e6 * dmg_r:,.0f} mHa^2; '
                      f'frozen words against their codes: {bad_r}; {time.time() - t_r:.1f} s', flush=True)
            print(f'  stage {stage:3d}: frozen {float(rd.frozen.double().mean()):.4f} (+{k:6d}, predicted +{1e6 * imp:9.2f} mHa^2); '
                  f'error_2 after the freeze {1e3 * e_hit:8.4f}, after the refit ({n:5d} it) {1e3 * e:8.4f} mHa{lm_note}; rank {t_rank:.0f} s  '
                  f'{time.time() - t0:5.0f} s', flush=True)
            if a.state and frac < 1.0:
                with torch.no_grad():
                    np.savez(a.state + '.tmp.npz', theta=rd.theta.detach().cpu().numpy(), q=rd.q.detach().cpu().numpy(),
                             frozen=rd.frozen.cpu().numpy(), fixed=rd.fixed.cpu().numpy(), k_st=k_st, stage=stage,
                             lm_lam=lm.lam if lm is not None else 0.0)
                pathlib.Path(a.state + '.tmp.npz').replace(a.state)
            if frac >= 1.0:
                break
    while not a.schedule:
        nfree = int((~rd.frozen).sum())
        if nfree == 0:
            break
        share = 1.0 if nfree <= a.tail or time.time() - t0 > (3000.0 if a.seconds is None else a.seconds) else a.share
        k, imp = rd.freeze(share, a.order, budget=None if a.budget is None else a.budget * 1e-6)
        e_hit = rd.recenter()
        e, n = refit(a.iters) if nfree - k > 0 else (e_hit, 0)
        stage += 1
        if replant is not None and stage % a.replant_every == 0 and nfree - k > 0:
            t_r = time.time()
            dmg_r, bad_r = do_replant()
            print(f'  replant after stage {stage}: nearest-word damage of the free angles under the new codes {1e6 * dmg_r:,.0f} mHa^2; '
                  f'frozen words against their codes: {bad_r}; {time.time() - t_r:.1f} s', flush=True)
        with torch.no_grad():
            outside = int((((rd.theta > rd.whi * rd.h + 0.5 * rd.h) | (rd.theta < rd.wlo * rd.h - 0.5 * rd.h)) & ~rd.frozen).sum())
        print(f'  stage {stage:3d}: froze {k:6d} (predicted +{1e6 * imp:9.2f} mHa^2), free {nfree - k:6d} of {total} ({outside} outside the range); '
              f'error_2 after the freeze {1e3 * e_hit:8.4f}, after the refit ({n:4d} it) {1e3 * e:8.4f} mHa  {time.time() - t0:5.0f} s', flush=True)
    rd.mu = rd.aware = 0.0
    e, n = refit_blocks(a.final) if a.schedule else refit(a.final)
    th = rd.angles_now().detach().cpu().numpy()
    words = A.to_words(th, a.bits) if a.any_range else A.to_signed_words(th, a.bits)
    if rd.res is not None:
        sw_ = np.where(words >= (1 << (a.bits - 1)), words - (1 << a.bits), words)
        rr = rd.res.cpu().numpy()
        mm = rd.mod if isinstance(rd.mod, int) else rd.mod.cpu().numpy().astype(np.int64)
        bad = int(((rr >= 0) & (np.mod(sw_, mm) != rr)).sum())
        print(f'  planted residues kept on the integer words: {"all" if bad == 0 else f"{bad} VIOLATED"}', flush=True)
    # the carrier gauge as a fixed last step (gauge_table.py; dfthcsos2, Dec 4 05:54: without it no loader slot is wired,
    # about 54 Toffolis a loader): every row's carriers set to the slot's low product at its address (76 + row). The
    # move negates some words, which keeps bit 0 but changes bits 1-5, so it is skipped when codes above bit 0 are planted.
    high_codes = rd.res is not None and int(np.max(rd.mod if isinstance(rd.mod, int) else rd.mod.cpu().numpy())) > 2
    if a.bits == 7 and not a.no_carriers and not high_codes:
        import gauge_table as GT
        words, dev = GT.gauge(words, np.asarray(tree, np.int64), first=N)
        print(f'  carrier gauge: every word carries its slot\'s low product at its address (vectors equal up to sign within {dev:.1e})', flush=True)
    elif a.bits == 7:
        print('  carrier gauge NOT applied (' + ('--no-carriers' if a.no_carriers else 'codes above bit 0 planted') + '): run gauge_table.py last', flush=True)
    Wn = (rd.q.detach() ** 2).cpu().numpy()
    Vw = A.decode_theta(A.from_words(words, a.bits), tree).reshape(R, B, N)
    e_cpu = F.error2(Vw, Wn, M)
    sw = np.where(words >= (1 << (a.bits - 1)), words - (1 << a.bits), words)
    print(f'  words: min {sw.min()} max {sw.max()}; bit {a.bits - 2} = bit {a.bits - 1} on {np.mean(((words >> (a.bits - 2)) & 1) == ((words >> (a.bits - 1)) & 1)):.4f} of them', flush=True)
    print(f'RESULT rounded ({R},{B},{C}) to {a.bits} bits: error_2 {1e3 * e_cpu:.4f} mHa from the integer words on the CPU '
          f'(continuous {1e3 * e_in:.4f}; {stage} stages, {time.time() - t0:.0f} s); share {a.share} order {a.order} iters {a.iters} mu {a.mu}', flush=True)
    if a.out:
        pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        extra = {}
        if replant is not None and 'res' in replant:
            nob = replant['theta_ob'].shape[0]
            extra = dict(onebody_res=replant['res'][:nob], onebody_mod=replant['mod'][:nob], res=replant['res'][nob:], mod=replant['mod'][nob:])
        np.savez(a.out, words=words, W=Wn, V=Vw, tree=tree, bits=a.bits, error_2=e_cpu, init=str(a.table), **extra)
        print(f'saved {a.out}', flush=True)


if __name__ == '__main__':
    main()
