"""The one-body rows at any word width: staged rounding, then word descent with exact prices; error_1 and the
four gates from the verifier's own function.

    OMP_NUM_THREADS=2 ./q -n 2 -m 2 -- <the table lane's venv>/bin/python -I docs/dfthcsos/tools/six_onebody.py \\
        TABLE --bits 6 [--offsets CANDIDATE_DIR] [--budget 10] [--rounds 30] [--pairs] --out runs/dfthcsos/fits/<name>.npz

Written by the dfthcsos3 lane (6-bit words), Dec 3 2026. TABLE is a two-body table (a public candidate directory, a
round_gpu.py result or a six_words.py checkpoint): its two-body words and weights w are kept as they are.
Imports the table lane's onebody.py (OneBody: h1', Lambda, E_gap, the offsets of stage A; error1_matched), its
angles.py, round_gpu.py (paths_of) and dfthc_ref.py, unchanged. Torch on the CPU, float64: the problem is small.

What the one-body side is (dfthc_math, read): h1' = H0 - sum_rc W_rc X_rc depends on the offsets W and on the
two-body table only. Its eigenvalues set Lambda and E_gap; the 76 one-body rows q_j set error_1 alone:
    error_1 = || sum_j lambda_j q_j q_j^T - h1' ||_F,
each row taking the eigenvalue of the eigenvector it is matched to (a one-to-one assignment on |overlap|).
So with W fixed the rows are a fit of a 76 x 76 matrix by 76 rank-one terms of fixed weights.

1. Offsets: W from --offsets (a candidate directory's own, H2_I - sum_b w) or onebody's stage A (lambda_eff
   least with E_gap on its floor).
2. Rows, staged rounding: the eigenvectors of h1' in the signed range (angles.encode_signed), frozen at their
   nearest words in stages (most sensitive first, s_ji = 4 lambda_j^2 m_ji, each stage sized to --budget mHa^2
   of predicted damage), every stage followed by an L-BFGS refit of the free angles. The assignment is the
   start's (row j <-> the j-th eigenvalue).
3. Word descent: every move of one word by +-k (--moves) and, with --pairs, every pair of +-1 moves on two
   words of one row, priced exactly: with E = sum_j lambda_j q_j q_j^T - h1' and Delta = lambda_j (q' q'^T - q q^T),
   ||E + Delta||^2 - ||E||^2 = 2 <E, Delta> + ||Delta||^2. The best move of each row is taken in order of gain,
   priced again first. Moves keep each word's wire (bit b-2 xor bit b-1).
The result's error_1 is the official matching's (error1_matched), and the four gates come from
dfthc_ref.official_metrics on the whole table.
"""
import argparse, math, pathlib, sys, time
import numpy as np
import torch
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402
import angles as A  # noqa: E402
import round_gpu as RG  # noqa: E402
import onebody as OB  # noqa: E402

N = D.N
torch.set_default_dtype(torch.float64)


def nearest_words(x, lo, hi, res=None, mod=1):
    """x in units of the step: the nearest integer word in [lo, hi], of residue res mod `mod` where res >= 0
    (mod a number, or a tensor of one modulus per word)."""
    w = torch.clamp(torch.round(x), lo, hi)
    if res is None:
        return w
    r = res.double()
    mod = torch.as_tensor(mod, dtype=torch.float64) if not torch.is_tensor(mod) else mod.double()
    wr = mod * torch.round((x - r) / mod) + r
    lo_r = lo + torch.remainder(r - lo, mod)
    hi_r = hi - torch.remainder(hi - r, mod)
    wr = torch.minimum(torch.maximum(wr, lo_r), hi_r)
    return torch.where(res >= 0, wr, w)


def residues_kept(sw, res, mod):
    """How many constrained words break their residue (0 when the table keeps every planted code)."""
    if res is None:
        return 0
    res = torch.as_tensor(res, dtype=torch.int64)
    mod = torch.as_tensor(mod, dtype=torch.int64)
    return int(((res >= 0) & (torch.remainder(sw, torch.clamp(mod, min=1)) != res)).sum())


class Rows:
    """76 rows as angles on the tree; the fit || sum_j lam_j q_j q_j^T - H ||^2 at fixed H and lam."""

    def __init__(self, H, lam, theta, tree, bits, res=None, mod=1):
        """res (76, 75) ints: the residue mod `mod` each row word must have (planted relations: plant_codes.py's
        onebody_res), -1 where free; None: no residues."""
        self.H, self.lam = H, lam
        self.res = None if res is None else torch.as_tensor(res, dtype=torch.int64)
        self.mod = torch.as_tensor(mod, dtype=torch.int64)          # a number or one modulus per word
        self.bits = bits
        self.h = math.pi / (1 << (bits - 1))
        self.quarter, self.half, self.full = 1 << (bits - 2), 1 << (bits - 1), 1 << bits
        self.theta = torch.tensor(theta, requires_grad=True)
        self.frozen = torch.zeros(theta.shape, dtype=torch.bool)
        self.fixed = torch.zeros(theta.shape)
        iv, im = RG.paths_of(tree)
        self.iv, self.im = torch.tensor(iv), torch.tensor(im)

    def decode(self, th):
        trig = torch.cat([torch.cos(th), torch.sin(th), torch.ones((th.shape[0], 1))], dim=1)
        return trig[:, self.iv].prod(dim=2), trig[:, self.im].prod(dim=2) ** 2

    def angles(self):
        return torch.where(self.frozen, self.fixed, self.theta)

    def loss(self):
        q, _ = self.decode(self.angles())
        R = torch.einsum('j,jp,jq->pq', self.lam, q, q) - self.H
        return (R * R).sum()

    @torch.no_grad()
    def nearest(self, th):
        """Nearest word in the signed range (clipped) and of its residue where one is planted, as an angle
        (round_gpu.Rounder.words_now's rule)."""
        return self.h * nearest_words(th / self.h, -self.quarter, self.quarter - 1, self.res, self.mod)

    def refit(self, iters):
        if not bool((~self.frozen).any()):
            return float(self.loss().detach())
        opt = torch.optim.LBFGS([self.theta], lr=1, max_iter=iters, tolerance_grad=1e-14, tolerance_change=1e-18,
                                history_size=30, line_search_fn='strong_wolfe')

        def closure():
            opt.zero_grad()
            f = self.loss()
            f.backward()
            self.theta.grad[self.frozen] = 0.0
            return f
        opt.step(closure)
        return float(self.loss().detach())

    @torch.no_grad()
    def freeze(self, budget):
        _, m = self.decode(self.angles())
        sens = 4.0 * (self.lam ** 2).unsqueeze(1) * m
        o = self.theta - self.nearest(self.theta)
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
        self.fixed[sel] = self.nearest(self.theta)[sel]
        self.frozen |= sel
        return k, float(imp[sel].sum())

    @torch.no_grad()
    def signed_words(self):
        return torch.round(self.angles() / self.h).long()


class Descent:
    """Word moves on the rows at fixed H and lam, exact in float64."""

    def __init__(self, sw, H, lam, tree, bits, any_range=False, res=None, mod=1):
        self.sw, self.H, self.lam = sw.clone(), H, lam
        self.mod = torch.as_tensor(mod, dtype=torch.int64)
        self.step = torch.ones(sw.shape, dtype=torch.int64) if res is None else \
            torch.where(torch.as_tensor(res) >= 0, self.mod, torch.ones_like(self.mod)).to(torch.int64)   # a planted word moves by +-mod
        self.h = math.pi / (1 << (bits - 1))
        self.quarter, self.half, self.full = 1 << (bits - 2), 1 << (bits - 1), 1 << bits
        self.any_range = any_range
        iv, _ = RG.paths_of(tree)
        self.iv = torch.tensor(iv)
        self.rebuild()

    def decode(self, sw):
        th = sw.double() * self.h
        trig = torch.cat([torch.cos(th), torch.sin(th), torch.ones((th.shape[0], 1))], dim=1)
        return trig[:, self.iv].prod(dim=2)

    def rebuild(self):
        self.q = self.decode(self.sw)
        self.E = torch.einsum('j,jp,jq->pq', self.lam, self.q, self.q) - self.H
        self.F = float((self.E * self.E).sum())

    def allowed(self, cur, k):
        new = cur + k
        ok = (new >= -self.half) & (new < self.half)
        if not self.any_range:
            u = (cur + self.quarter) % self.full
            ok &= (u + k >= 0) & (u + k < self.full) & ((u + k) // self.half == u // self.half)
        return ok

    def price(self, rows, sws):
        """Gains of replacing row rows[t] by the words sws[t]."""
        qn = self.decode(sws)
        q = self.q[rows]
        lam = self.lam[rows]
        # Delta = lam (qn qn^T - q q^T); <E, Delta> = lam (qn^T E qn - q^T E q)
        Eqn = qn @ self.E
        Eq = q @ self.E
        ed = lam * ((Eqn * qn).sum(1) - (Eq * q).sum(1))
        # ||Delta||^2 = lam^2 (1 + 1 - 2 (q.qn)^2) for unit vectors
        c = (q * qn).sum(1)
        dd = lam * lam * (2.0 - 2.0 * c * c)
        return 2.0 * ed + dd, qn

    def candidates(self, j, moves, pairs):
        """The moves of row j: words +-k on one word, and with pairs +-1 on two words."""
        cur = self.sw[j]
        st = self.step[j]                                   # 1, or mod for a word with a planted residue
        m = len(cur)
        sws = []
        for k in moves:
            for kk in (k, -k):
                kk_ = kk * st
                idx = torch.nonzero(self.allowed(cur, kk_)).squeeze(1)
                s = cur.repeat(len(idx), 1)
                s[torch.arange(len(idx)), idx] += kk_[idx]
                sws.append(s)
        if pairs:
            okp, okm = self.allowed(cur, st), self.allowed(cur, -st)
            for a in range(m):
                for sa in (1, -1):
                    if not bool((okp if sa > 0 else okm)[a]):
                        continue
                    for sb in (1, -1):
                        okb = (okp if sb > 0 else okm).clone()
                        okb[:a + 1] = False
                        idx = torch.nonzero(okb).squeeze(1)
                        s = cur.repeat(len(idx), 1)
                        s[:, a] += sa * st[a]
                        s[torch.arange(len(idx)), idx] += sb * st[idx]
                        sws.append(s)
        return torch.cat(sws)

    def heat_bath(self, T, moves, gen):
        """One sweep of a heat bath at temperature T (Ha^2): every row in a random order draws one of its
        moves (or none) with probability proportional to exp(-gain / T), priced exactly against the current E."""
        n = self.sw.shape[0]
        taken = 0
        for j in gen.permutation(n).tolist():
            sws = self.candidates(j, moves, False)
            g, qn = self.price(torch.full((len(sws),), j, dtype=torch.long), sws)
            g = torch.cat([torch.zeros(1), g])
            p = torch.softmax(-g / T, 0).numpy()
            t = int(gen.choice(len(p), p=p / p.sum()))
            if t == 0:
                continue
            lam = float(self.lam[j])
            self.E += lam * (torch.outer(qn[t - 1], qn[t - 1]) - torch.outer(self.q[j], self.q[j]))
            self.q[j] = qn[t - 1]
            self.sw[j] = sws[t - 1]
            self.F += float(g[t])
            taken += 1
        return taken

    def sweep(self, moves, pairs, tol=1e-13, chunk=8000):
        """Best move of every row (priced at the state of the sweep's start), then taken in order of gain,
        each priced again first."""
        n = self.sw.shape[0]
        best = torch.zeros(n)
        arg = [None] * n
        screened = improving = 0
        for j in range(n):
            sws = self.candidates(j, moves, pairs)
            screened += len(sws)
            for s in range(0, len(sws), chunk):
                c = sws[s:s + chunk]
                g, _ = self.price(torch.full((len(c),), j, dtype=torch.long), c)
                improving += int((g < -tol).sum())
                i = int(torch.argmin(g))
                if float(g[i]) < float(best[j]) - tol:
                    best[j], arg[j] = g[i], c[i].clone()
        taken, gain = 0, 0.0
        for j in torch.argsort(best).tolist():
            if arg[j] is None:
                continue
            gg, qn = self.price(torch.tensor([j]), arg[j].unsqueeze(0))
            if float(gg[0]) < -tol:
                lam = float(self.lam[j])
                self.E += lam * (torch.outer(qn[0], qn[0]) - torch.outer(self.q[j], self.q[j]))
                self.q[j] = qn[0]
                self.sw[j] = arg[j]
                self.F += float(gg[0])
                taken += 1
                gain += float(gg[0])
        return screened, improving, taken, gain


def align(sw, H, tree, bits):
    """The rows reordered so that the verifier's assignment (one-to-one on |overlap|) is the identity: row k then
    goes with the k-th eigenvalue of H in ascending order, which every fit here assumes. The verifier takes
    the rows in any order."""
    from scipy.optimize import linear_sum_assignment
    h = math.pi / (1 << (bits - 1))
    q = A.decode_theta(sw.numpy().astype(np.float64) * h, tree)
    _, V = np.linalg.eigh(H.numpy())
    qi, ii = linear_sum_assignment(-np.abs(q @ V))
    out = sw.clone()
    out[torch.tensor(ii)] = sw[torch.tensor(qi)]
    return out, int((qi != ii).sum())


def make_tree(kind):
    """(75, 2) parent-before-child edges rooted at 0 over the 76 orbitals."""
    if kind == 'star':
        return np.array([(0, k) for k in range(1, N)], dtype=np.int64)
    if kind == 'chain':
        return np.array([(k - 1, k) for k in range(1, N)], dtype=np.int64)
    if kind == 'binary':
        return np.array([((k - 1) // 2, k) for k in range(1, N)], dtype=np.int64)
    if kind.startswith('random:'):
        g = np.random.default_rng(int(kind[7:]))
        order = [0] + list(g.permutation(np.arange(1, N)))
        return np.array([(order[g.integers(0, i)], order[i]) for i in range(1, N)], dtype=np.int64)
    raise SystemExit(f'unknown tree {kind}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('--bits', type=int, help='word width of the rows (default: the two-body table\'s)')
    ap.add_argument('--offsets', help='a candidate directory whose offsets W to use (default: stage A)')
    ap.add_argument('--budget', type=float, default=10.0, help='mHa^2 of predicted error_1^2 frozen per stage')
    ap.add_argument('--iters', type=int, default=200)
    ap.add_argument('--moves', default='1,2')
    ap.add_argument('--pairs', action='store_true')
    ap.add_argument('--rounds', type=int, default=50)
    ap.add_argument('--anneal', help='T0,T1,n: n heat-bath sweeps over the rows, T falling geometrically from T0 to T1 (mHa^2), before each descent')
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--sa-cycles', type=int, default=0, help='rounds of the C++ annealer (and, with --kappa, an offsets refit after each)')
    ap.add_argument('--sa-bin', default='build/clang-release/gen_dfthcsos_six_onebody_sa')
    ap.add_argument('--sa-dir', default='runs/dfthcsos/sa/_cycle')
    ap.add_argument('--sa-sweeps', type=int, default=4000)
    ap.add_argument('--sa-t0', type=float, default=8e-6)
    ap.add_argument('--sa-t1', type=float, default=4e-9)
    ap.add_argument('--row-tree', default='table', help='the tree of the one-body rows: table (the two-body table\'s), star, chain, '
                    'binary, random:<seed>: a feasibility test only (a submission has one tree for all rows)')
    ap.add_argument('--dump', help='after the staged rounding write H.f64, lam.f64, tree.i64, words.i64, W.f64 to this directory '
                    'for gen_dfthcsos_six_onebody_sa, and stop')
    ap.add_argument('--load', help='a directory of --dump with the annealer\'s words_best.i64: start from those words and offsets')
    ap.add_argument('--cycles', type=int, default=1, help='with --kappa: descent, then the offsets refit with the rows fixed, this many times')
    ap.add_argument('--kappa', type=float, help='round with the offsets free (onebody.RowRounder): Ha^2 of error_1^2 per Ha of lambda_eff')
    ap.add_argument('--out')
    a = ap.parse_args()
    t0 = time.time()
    words2, w, tree, bits2 = OB.load_two_body(a.table)
    bits = a.bits or bits2
    ob = OB.OneBody(words2, w, tree, bits2)
    if a.row_tree != 'table':
        tree = make_tree(a.row_tree)
        print(f'  rows on the tree "{a.row_tree}" (feasibility test: the two-body table keeps its own)', flush=True)
    if a.offsets:
        W = torch.tensor(D.load_candidate(a.offsets)['W'])
        src = a.offsets
    else:
        W = ob.offsets()
        src = 'stage A'
    if a.load:
        W = torch.tensor(np.fromfile(f'{a.load}/W.f64', dtype=np.float64).reshape(ob.R, ob.C))
        src = a.load
    H = ob.h1p(W).detach()
    ev, E = torch.linalg.eigh(H)
    print(f'{a.table}: ({ob.R},{ob.B},{ob.C}), two-body {bits2} bits, rows at {bits} bits; offsets from {src}: {ob.report(W)}  {time.time() - t0:.0f} s', flush=True)
    if a.load:
        sw = torch.tensor(np.fromfile(f'{a.load}/words_best.i64', dtype=np.int64).reshape(N, N - 1))
        sw, moved = align(sw, H, tree, bits)
        print(f'  rows reordered to the verifier\'s assignment: {moved} moved', flush=True)
        lam_file = np.fromfile(f'{a.load}/lam.f64', dtype=np.float64)
        print(f'  words from {a.load}/words_best.i64 (eigenvalues now against the dump: {np.abs(lam_file - ev.numpy()).max():.2e})', flush=True)
    elif a.kappa is not None:
        # the table lane's stage B with the offsets free (onebody.RowRounder, unchanged), at our row width
        rr = OB.RowRounder(H, tree, bits, ob=ob, W=W, kappa=a.kappa)
        stage = 0
        while bool((~rr.frozen).any()):
            k, imp = rr.freeze(a.budget * 1e-6)
            f = rr.refit(a.iters)
            stage += 1
            if stage % 10 == 0 or not bool((~rr.frozen).any()):
                print(f'  stage {stage:3d}: froze {k:5d} (predicted +{1e6 * imp:8.3f} mHa^2), free {int((~rr.frozen).sum()):5d}; '
                      f'error_1 (start assignment) {1e3 * math.sqrt(f):.4f} mHa  {time.time() - t0:.0f} s', flush=True)
        W = rr.W.detach()
        H = ob.h1p(W).detach()
        ev = torch.linalg.eigvalsh(H)
        print(f'  offsets after the rounding: {ob.report(W)}', flush=True)
        sw = torch.round(torch.where(rr.frozen, rr.fixed, rr.theta).detach() / (math.pi / (1 << (bits - 1)))).long()
    else:
        rows = Rows(H, ev, A.encode_signed(E.T.numpy(), tree), tree, bits)
        with torch.no_grad():
            th0 = rows.theta.detach().clone()
            qn, _ = rows.decode(rows.nearest(th0))
        print(f'  rows = eigenvectors: nearest words give error_1 {1e3 * OB.error1_matched(qn, H):.3f} mHa', flush=True)
        stage = 0
        while bool((~rows.frozen).any()):
            k, imp = rows.freeze(a.budget * 1e-6)
            f = rows.refit(a.iters)
            stage += 1
            if stage % 10 == 0 or not bool((~rows.frozen).any()):
                print(f'  stage {stage:3d}: froze {k:5d} (predicted +{1e6 * imp:8.3f} mHa^2), free {int((~rows.frozen).sum()):5d}; '
                      f'error_1 (start assignment) {1e3 * math.sqrt(f):.4f} mHa  {time.time() - t0:.0f} s', flush=True)
        sw = rows.signed_words()
    def dump(d, sw, H, W):
        d = pathlib.Path(d)
        d.mkdir(parents=True, exist_ok=True)
        e, V = torch.linalg.eigh(H)
        H.numpy().astype(np.float64).tofile(d / 'H.f64')
        e.numpy().astype(np.float64).tofile(d / 'lam.f64')
        V.T.contiguous().numpy().astype(np.float64).tofile(d / 'vec.f64')
        np.asarray(tree, dtype=np.int64).tofile(d / 'tree.i64')
        sw.numpy().astype(np.int64).tofile(d / 'words.i64')
        W.numpy().astype(np.float64).tofile(d / 'W.f64')

    if a.sa_cycles:
        # the annealer and an offsets refit in turn: SA at fixed offsets (gen_dfthcsos_six_onebody_sa), then the
        # offsets refitted with the rows fixed (onebody.RowRounder, every angle frozen, kappa), and again
        import json, subprocess
        d = pathlib.Path(a.sa_dir)
        for cyc in range(1, a.sa_cycles + 1):
            dump(d, sw, H, W)
            t0c, t1c = (a.sa_t0, a.sa_t1) if cyc == 1 else (a.sa_t1 * 30.0, a.sa_t1)
            out = subprocess.run([a.sa_bin, str(d), '--bits', str(bits), '--sweeps', str(a.sa_sweeps), '--t0', str(t0c), '--t1', str(t1c),
                                  '--seed', str(a.seed + cyc)], capture_output=True, text=True, check=True)
            r = json.loads(out.stdout.strip().splitlines()[-1])
            sw = torch.tensor(np.fromfile(d / 'words_best.i64', dtype=np.int64).reshape(N, N - 1))
            sw, moved = align(sw, H, tree, bits)
            ev = torch.linalg.eigvalsh(H)
            de = Descent(sw, H, ev, tree, bits)
            e_sa = OB.error1_matched(de.q, H)
            if a.kappa is None:
                print(f'  sa cycle {cyc}: annealer {1e3 * r["error_1_best"]:.4f} mHa, official {1e3 * e_sa:.4f}  {time.time() - t0:.0f} s', flush=True)
                break
            rr = OB.RowRounder(H, tree, bits, ob=ob, W=W, kappa=a.kappa)
            with torch.no_grad():
                rr.fixed.copy_(sw.double() * (math.pi / (1 << (bits - 1))))
                rr.frozen[:] = True
                rr.theta.copy_(rr.fixed)
            rr.refit(a.iters)
            W = rr.W.detach()
            H = ob.h1p(W).detach()
            sw, moved2 = align(sw, H, tree, bits)
            ev = torch.linalg.eigvalsh(H)
            de = Descent(sw, H, ev, tree, bits)
            print(f'  sa cycle {cyc} ({moved} + {moved2} rows reordered): annealer {1e3 * r["error_1_best"]:.4f} mHa (official {1e3 * e_sa:.4f}); offsets refitted: error_1 '
                  f'{1e3 * OB.error1_matched(de.q, H):.4f} (official); {ob.report(W)}  {time.time() - t0:.0f} s', flush=True)
    if a.dump:
        dump(a.dump, sw, H, W)
        d = pathlib.Path(a.dump)
        de = Descent(sw, H, ev, tree, bits)
        print(f'DUMPED to {d}: error_1 {1e3 * math.sqrt(de.F):.4f} mHa (start assignment), {1e3 * OB.error1_matched(de.q, H):.4f} (official)', flush=True)
        return
    de = Descent(sw, H, ev, tree, bits)
    print(f'  staged rounding: error_1 {1e3 * math.sqrt(de.F):.4f} mHa (start assignment), '
          f'{1e3 * OB.error1_matched(de.q, H):.4f} (official matching)  {time.time() - t0:.0f} s', flush=True)
    moves = [int(x) for x in a.moves.split(',')]
    gen = np.random.default_rng(a.seed)
    for cyc in range(1, a.cycles + 1):
        if a.anneal:
            T0, T1, ns = a.anneal.split(',')
            T0, T1, ns = float(T0) * 1e-6, float(T1) * 1e-6, int(ns)
            best = (de.F, de.sw.clone())
            for k in range(ns):
                T = T0 * (T1 / T0) ** (k / max(1, ns - 1))
                tk = de.heat_bath(T, moves, gen)
                if de.F < best[0]:
                    best = (de.F, de.sw.clone())
                if k % max(1, ns // 10) == 0 or k == ns - 1:
                    de.rebuild()
                    print(f'  anneal {k + 1:5d}: T {1e6 * T:9.3f} mHa^2, {tk:3d} rows moved; error_1 {1e3 * math.sqrt(de.F):.4f} mHa '
                          f'(best {1e3 * math.sqrt(best[0]):.4f})  {time.time() - t0:.0f} s', flush=True)
            de.sw = best[1]
            de.rebuild()
        for rnd in range(1, a.rounds + 1):
            scr, imp, taken, gain = de.sweep(moves, a.pairs)
            de.rebuild()
            if rnd % 10 == 0 or taken == 0 or rnd == 1:
                print(f'  descent {rnd:3d}: {scr:,} moves, {imp:,} gain, {taken} taken ({1e6 * gain:+.3f} mHa^2); error_1 {1e3 * math.sqrt(de.F):.4f} mHa  '
                      f'{time.time() - t0:.0f} s', flush=True)
            if taken == 0:
                break
        if a.kappa is None or cyc == a.cycles:
            break
        # the offsets refitted with the rows fixed (onebody.RowRounder with every angle frozen)
        rr = OB.RowRounder(H, tree, bits, ob=ob, W=W, kappa=a.kappa)
        with torch.no_grad():
            rr.fixed.copy_(de.sw.double() * (math.pi / (1 << (bits - 1))))
            rr.frozen[:] = True
            rr.theta.copy_(rr.fixed)
        f = rr.refit(a.iters)
        W = rr.W.detach()
        H = ob.h1p(W).detach()
        ev = torch.linalg.eigvalsh(H)
        de = Descent(de.sw, H, ev, tree, bits)
        print(f'  cycle {cyc}: offsets refitted, error_1 {1e3 * math.sqrt(de.F):.4f} mHa (start assignment), {1e3 * OB.error1_matched(de.q, H):.4f} '
              f'(official); {ob.report(W)}  {time.time() - t0:.0f} s', flush=True)
    e1 = OB.error1_matched(de.q, H)
    words1 = (de.sw.numpy() % (1 << bits)).astype(np.int64)
    print(f'  rows: error_1 {1e3 * e1:.4f} mHa (official matching); offsets {ob.report(W)}', flush=True)
    if bits == bits2:
        words = np.concatenate([words1, np.asarray(words2) % (1 << bits)], axis=0)
        m = D.official_metrics(words, tree, w, W.numpy(), bits)
        print('RESULT official_metrics:', {k: (round(v, 9) if isinstance(v, float) else v) for k, v in m.items()}, f'{time.time() - t0:.0f} s', flush=True)
    else:
        m = {}
        print(f'RESULT rows at {bits} bits on a {bits2}-bit two-body table: error_1 {1e3 * e1:.4f} mHa (no official metrics: the widths differ)  '
              f'{time.time() - t0:.0f} s', flush=True)
    if a.out:
        np.savez(a.out, words1=words1, Wid=W.numpy(), tree=tree, bits=bits, error_1_rows=e1, **{k: v for k, v in m.items() if isinstance(v, float)})
        print('saved', a.out)


if __name__ == '__main__':
    main()
