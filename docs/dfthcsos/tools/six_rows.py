"""The 76 one-body rows of a table, rounded under planted residues: offsets, rows, annealer, and a table for refit.py.

    T=1 runs/dfthcsos/fits/cpu.sh NAME 2 docs/dfthcsos/tools/six_rows.py <two-body table> --residues <plant_codes npz> \\
        [--offsets stageA | <candidate dir>] [--sweeps 4000] [--cycles 0 --kappa 1e-4] --out runs/dfthcsos/rows/<name>.npz

Written by the dfthcsos3 lane for the co-design family (relations planted in the words while rounding), Dec 3
2026. <two-body table> is a round_gpu.py result (words, W = the weights w, tree, bits; with --residues there,
its two-body words keep the planted codes) or a candidate directory. The output is the npz refit.py and
pack_candidate.py read: words (the 76 one-body rows first, then the two-body rows), w, Wid (the offsets W),
tree, bits, and the official metrics.

Steps:
1. Offsets W: onebody.OneBody.offsets() (stage A: lambda_eff least with E_gap on its floor) by default. A
   candidate directory's own W only together with its own w: round_gpu.py's weights are one-signed (fit_gpu
   takes |w|) and the one-body side depends on the sign of a square together with its offset (dfthcsos, 16:35).
2. Which eigenvector goes to which row: the rows may sit in any order (the verifier matches them one to one on
   |overlap|), but a planted residue belongs to a row position. So the eigenvectors of h1' are given to the 76
   positions by a linear assignment on the first-order nearest-word damage of eigenvector k under row a's
   residues (s = 4 lam_k^2 m_ki, m the mass entering the angle). Without residues this is the identity.
   Every angle is encoded in the signed range with the end's remainders zeroed (six_gauge.encode_signed_zeroing).
3. Staged rounding (six_onebody.Rows, most sensitive angle first, --budget mHa^2 a stage, nearest word of its
   residue, round_gpu.Rounder.words_now's rule), then the C++ annealer gen_dfthcsos_six_onebody_sa (exact
   error_1 moves; a planted word moves by +-mod; a row keeps its own eigenvector as its largest overlap, so the
   verifier's assignment is the one used).
4. With --cycles n: n times, the offsets refitted with the rows fixed (error_1^2 + kappa lambda_eff, E_gap on
   its floor), then the annealer again from its result at a low temperature.
The planted residues are checked on the final words; the table is checked by dfthc_ref.official_metrics.
"""
import argparse, json, math, pathlib, subprocess, sys, time
import numpy as np
import torch
from scipy.optimize import linear_sum_assignment
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402
import angles as A  # noqa: E402
import onebody as OB  # noqa: E402
import six_gauge as G  # noqa: E402
import six_onebody as S  # noqa: E402

N = D.N
torch.set_default_dtype(torch.float64)


def masses(theta, tree):
    T, _ = A.tangents(theta, tree)
    return np.einsum('nip,nip->ni', T, T)


def assign(H, tree, bits, res, mod):
    """perm[a] = the eigenvector (ascending eigenvalue order) for row position a, and the encoded angles."""
    ev, V = np.linalg.eigh(H)
    th, _ = G.encode_signed_zeroing(V.T, tree, bits)          # (76, 75): eigenvector k's angles
    if res is None:
        return np.arange(N), th
    h = math.pi / (1 << (bits - 1))
    s = 4.0 * (ev ** 2)[:, None] * masses(th, tree)            # (k, i)
    q = 1 << (bits - 2)
    cost = np.zeros((N, N))
    x = torch.tensor(th / h)
    for a in range(N):
        r = torch.as_tensor(res[a]).unsqueeze(0).expand(N, -1)
        ma = torch.as_tensor(np.broadcast_to(mod, res.shape)[a]).unsqueeze(0).expand(N, -1)
        w = S.nearest_words(x, -q, q - 1, r, ma).numpy()
        cost[a] = (s * (th - h * w) ** 2).sum(axis=1)
    ra, ka = linear_sum_assignment(cost)
    perm = np.empty(N, dtype=np.int64)
    perm[ra] = ka
    return perm, th


class ResRowRounder(OB.RowRounder):
    """onebody.RowRounder (the table lane's stage B with the offsets free), unchanged but for three methods: the rows sit
    at positions with eigenvalue perm[a], and a frozen word takes the nearest word of its planted residue."""

    def __init__(self, H, tree, bits, ob, W, kappa, perm, theta0, res, mod):
        super().__init__(H, tree, bits, ob=ob, W=W, kappa=kappa)
        self.perm = torch.as_tensor(perm)
        self.res = None if res is None else torch.as_tensor(res)
        self.mod = torch.as_tensor(mod)
        with torch.no_grad():
            self.theta.copy_(torch.as_tensor(theta0))

    def loss(self, H=None, ev=None):
        q, _ = self.rows()
        H = self.H if H is None else H
        ev = self.ev if ev is None else ev
        R = torch.einsum('j,jp,jq->pq', ev[self.perm], q, q) - H
        return (R * R).sum()

    @torch.no_grad()
    def sensitivity(self):
        _, m = self.rows()
        return 4.0 * (self.ev[self.perm] ** 2).unsqueeze(1) * m

    @torch.no_grad()
    def offsets(self):
        return self.theta - self.h * S.nearest_words(self.theta / self.h, self.wlo, self.whi, self.res, self.mod)


def refit_offsets(ob, W, q, perm, kappa, iters=200, eps=1e-6):
    """The offsets with the rows fixed: error_1^2 at the assignment perm + kappa lambda_eff (smoothed) + E_gap held
    on its floor (onebody.RowRounder.loss_w's objective, with the eigenvalues permuted to the rows)."""
    Wv = W.clone().requires_grad_(True)
    opt = torch.optim.LBFGS([Wv], lr=1, max_iter=iters, tolerance_grad=1e-14, tolerance_change=1e-18, history_size=30,
                            line_search_fn='strong_wolfe')
    pt = torch.as_tensor(perm)

    def closure():
        opt.zero_grad()
        H = ob.h1p(Wv)
        ev, le, Ex = ob.penalty_terms(Wv, eps)
        R = torch.einsum('j,jp,jq->pq', ev[pt], q, q) - H
        f = (R * R).sum() + kappa * le + 1e6 * torch.relu(ob.floor + 2e-9 - Ex) ** 2
        f.backward()
        return f
    opt.step(closure)
    return Wv.detach()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('--residues', help='npz of plant_codes.py: onebody_res (76, 75), mod')
    ap.add_argument('--offsets', default='stageA', help='stageA, or a candidate directory whose w and W go together')
    ap.add_argument('--bits', type=int, help='row width (default: the table\'s)')
    ap.add_argument('--budget', type=float, default=10.0)
    ap.add_argument('--iters', type=int, default=200)
    ap.add_argument('--sweeps', type=int, default=4000)
    ap.add_argument('--t0', type=float, default=2e-6)
    ap.add_argument('--t1', type=float, default=1e-9)
    ap.add_argument('--cycles', type=int, default=0)
    ap.add_argument('--kappa', type=float, default=1e-4)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--segments', action='store_true', help='with --residues of bit-0 relations: the annealer also flips the parities '
                    'of a whole chain of one row (the codes move, every relation holds)')
    ap.add_argument('--any-range', action='store_true', help='anneal the rows on the whole circle, then convert them back to the '
                    'signed range exactly (six_gauge.py convert\'s rule); only with residues mod 2 at most')
    ap.add_argument('--sa-bin', default='build/clang-release/gen_dfthcsos_six_onebody_sa')
    ap.add_argument('--work', help='directory for the annealer\'s files (default: next to --out)')
    ap.add_argument('--kappa-round', type=float, help='stage-round the rows with the offsets free (onebody.RowRounder under the '
                    'residues), at this kappa: Ha^2 of error_1^2 per Ha of lambda_eff')
    ap.add_argument('--perm-from', help='a candidate directory: give the row positions the eigenvectors its own rows are matched to')
    ap.add_argument('--hold-cols', help='with --start-rows: hold the parities the start rows have on these columns (e.g. 15-74, '
                    'the coset-coded columns of tb_onebody.py), instead of --residues')
    ap.add_argument('--start-rows', help='a candidate directory: start the annealer from its one-body rows (re-encoded in the signed '
                    'range, positions kept, eigenvalues by the verifier\'s matching) instead of the staged rounding')
    ap.add_argument('--costs-out', help='write the one-body residue costs for plant_codes.py and stop: c1 (76, 75, mod) Ha^2, '
                    'the first-order error_1^2 damage of the nearest word of each residue, rows in eigenvalue order (or --perm)')
    ap.add_argument('--mod', type=int, default=2, help='with --costs-out')
    ap.add_argument('--perm', help='with --costs-out: an npz of this tool whose row assignment (perm) to use')
    ap.add_argument('--kick-chains', type=float, default=0.0, help='with --start-rows that hold every relation and --segments: '
                    'flip each (row, chain) parity with this probability before annealing (iterated local search)')
    ap.add_argument('--out')
    a = ap.parse_args()
    t0 = time.time()

    words2, w, tree, bits2 = OB.load_two_body(a.table)
    bits = a.bits or bits2
    ob = OB.OneBody(words2, w, tree, bits2)
    if a.offsets == 'stageA':
        W = ob.offsets()
    else:
        c = D.load_candidate(a.offsets)
        if not np.allclose(c['w'], w):
            raise SystemExit('--offsets: that candidate\'s weights are not this table\'s; its W would not fit them (use stageA)')
        W = torch.tensor(c['W'])
    res, mod = None, 1
    if a.residues:
        z = np.load(a.residues, allow_pickle=False)
        if a.any_range and int(np.max(z['onebody_mod'] if 'onebody_mod' in z.files else z['mod'])) > 2:
            raise SystemExit('--any-range keeps residues mod 2 only (w -> -w changes them mod 4)')
        res = np.asarray(z['onebody_res'], dtype=np.int64)
        mod = np.asarray(z['onebody_mod'], dtype=np.int64) if 'onebody_mod' in z.files else np.full(res.shape, int(z['mod']), dtype=np.int64)
        mod = np.where(res >= 0, np.maximum(mod, 1), 1)
        print(f'  planted: {int((res >= 0).sum())} one-body words keep a residue (moduli {sorted(set(mod[res >= 0].tolist()))}) '
              f'({a.residues})', flush=True)
        chains = []
        if a.segments:
            if int(mod.max()) > 2:
                raise SystemExit('--segments: bit-0 relations only')
            J = int(z['J'])
            parent = list(range(N - 1))

            def find(x):
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x
            tied = set()
            for k, sl, bit in np.asarray(z['pairs']):
                c0, c1 = (int(k) - 1) * J + int(sl), int(k) * J + int(sl)
                if c1 < N - 1:
                    parent[find(c0)] = find(c1)
                    tied |= {c0, c1}
            groups = {}
            for c in sorted(tied):
                groups.setdefault(find(c), []).append(c)
            chains = list(groups.values())
            pairs_ = [(int(k) * J + int(sl), (int(k) - 1) * J + int(sl)) for k, sl, _ in np.asarray(z['pairs']) if int(k) * J + int(sl) < N - 1]
            print(f'  segment moves: {len(chains)} chains of lengths {sorted({len(c) for c in chains})}', flush=True)
    H = ob.h1p(W).detach()
    ev = torch.linalg.eigvalsh(H)
    print(f'{a.table}: ({ob.R},{ob.B},{ob.C}), rows at {bits} bits; offsets {a.offsets}: {ob.report(W)}  {time.time() - t0:.0f} s', flush=True)
    if a.costs_out:
        # the one-body side of plant_codes.py's residue costs (its residue_costs, for the rows): row a holds the
        # eigenvector perm[a]; c1[a, i, x] = s (theta - h word_x)^2, s = 4 lam^2 m, word_x the nearest word of residue x
        perm = np.asarray(np.load(a.perm)['perm']) if a.perm else np.arange(N)
        evn, V = np.linalg.eigh(H.numpy())
        th, _ = G.encode_signed_zeroing(V.T, tree, bits)
        th, lam = th[perm], evn[perm]
        sens = 4.0 * (lam ** 2)[:, None] * masses(th, tree)
        h = math.pi / (1 << (bits - 1))
        q = 1 << (bits - 2)
        c1 = np.empty((N, N - 1, a.mod))
        for x in range(a.mod):
            r = torch.full(th.shape, x, dtype=torch.int64)
            wx = S.nearest_words(torch.tensor(th / h), -q, q - 1, r, a.mod).numpy()
            c1[..., x] = sens * (th - h * wx) ** 2
        np.savez(a.costs_out, c1=c1, perm=perm, mod=a.mod, bits=bits, W=W.numpy())
        best = c1.min(axis=2).sum()
        print(f'COSTS written to {a.costs_out}: (76, 75, {a.mod}); nearest-word damage {1e6 * best:.1f} mHa^2 with every residue free, '
              f'{1e6 * c1.max(axis=2).sum():.1f} with every one the worse', flush=True)
        return

    if a.start_rows:
        if a.start_rows.endswith('.npz'):                     # an npz with words (the 76 rows first) and tree: tb_onebody.py's
            zs = np.load(a.start_rows, allow_pickle=False)
            c = {'words': zs['words'], 'tree': zs['tree']}
        else:
            c = D.load_candidate(a.start_rows)
        U = D.decode(c['words'][:N], c['tree'], bits)
        if not np.array_equal(np.asarray(c['tree']), np.asarray(tree)):
            raise SystemExit('--start-rows: that candidate has another tree')
        th0, _ = G.encode_signed_zeroing(U, tree, bits)
        sw = torch.tensor(np.rint(th0 / (math.pi / (1 << (bits - 1)))).astype(np.int64))
        moved = 0
        if a.hold_cols:
            lo_c, hi_c = (int(v) for v in a.hold_cols.split('-'))
            res = np.full((N, N - 1), -1, np.int64)
            res[:, lo_c:hi_c + 1] = np.remainder(sw.numpy()[:, lo_c:hi_c + 1], 2)
            mod = np.where(res >= 0, 2, 1)
            print(f'  holding the start rows\' parities on columns {a.hold_cols} ({int((res >= 0).sum())} words)', flush=True)
        if res is not None and a.residues and not a.hold_cols and int(mod.max()) <= 2:
            # start rows that hold every bit-0 relation keep their own residues: chain moves (--segments) flip
            # residues, never relations, so the codes file's residues are one choice among several
            zr = np.load(a.residues, allow_pickle=False)
            if all(k_ in zr.files for k_ in ('pairs', 'g', 'h', 'J', 'low')):
                own = np.remainder(np.asarray(c['words'][:N], np.int64), 2)      # the stored words (a re-encoding may move a dead angle)
                Jr, lowr = int(zr['J']), int(zr['low'])
                ad = np.arange(N)
                lo_, hi_ = ad & ((1 << lowr) - 1), ad >> lowr
                if 'split' in zr.files and str(zr['split']) == 'high':      # g reads the top address bits
                    nb_ = int(len(zr['res']) + N - 1).bit_length() if 'res' in zr.files else 11
                    lo_, hi_ = ad >> (nb_ - lowr), ad & ((1 << (nb_ - lowr)) - 1)
                ok = all(int(b) == 0 and bool(((own[:, int(k) * Jr + int(sl)] ^ own[:, (int(k) - 1) * Jr + int(sl)])
                                               == (zr['g'][i][lo_] ^ zr['h'][i][hi_])).all())
                         for i, (k, sl, b) in enumerate(np.asarray(zr['pairs'])) if int(k) * Jr + int(sl) < N - 1)
                if ok:
                    res = np.where(res >= 0, own, -1).astype(np.int64)
                    print('  the start rows hold every relation: their own residues are kept', flush=True)
                    if a.kick_chains > 0 and chains:
                        # iterated local search: flip each (row, chain) parity with probability P (every relation
                        # holds), the start is then repaired to the new parities and the annealer goes on from there
                        rk = np.random.default_rng(a.seed + 1000)
                        nflip = 0
                        for ch in chains:
                            f = rk.random(N) < a.kick_chains
                            res[np.ix_(f, ch)] ^= 1
                            nflip += int(f.sum())
                        print(f'  kick: {nflip} (row, chain) parities flipped (P {a.kick_chains})', flush=True)
        if res is not None:
            rt, mt = torch.as_tensor(res), torch.as_tensor(mod)
            bad = (rt >= 0) & (torch.remainder(sw, mt) != rt)
            # an angle with no mass entering it (encode gives 0 there) may take any word: give it its residue
            dead = torch.as_tensor(masses(th0, tree) < 1e-24)
            sw[bad & dead] = rt[bad & dead]
            # any other word that breaks its residue goes to the nearest word that keeps it (the annealer repairs the rest)
            q = 1 << (bits - 2)
            fix = bad & ~dead
            near = S.nearest_words(sw.double(), -q, q - 1, rt, mt).long()
            sw[fix] = near[fix]
            moved = int(fix.sum())
        back = A.decode_theta(sw.numpy() * (math.pi / (1 << (bits - 1))), tree)
        dev = np.abs(np.abs(np.einsum('np,np->n', back, U / np.linalg.norm(U, axis=1, keepdims=True))) - 1).max()
        if moved:
            print(f'  {moved} words of the start moved by one to keep their planted residue', flush=True)
        _, V = np.linalg.eigh(H.numpy())
        qi, ii = linear_sum_assignment(-np.abs(back @ V))
        perm = np.empty(N, dtype=np.int64)
        perm[qi] = ii
        stage = 0
        print(f'  start: the rows of {a.start_rows} in the signed range (decode deviation {dev:.1e}); residues broken: '
              f'{S.residues_kept(sw, res, mod)}', flush=True)
    elif a.kappa_round is not None:
        perm, th = assign(H.numpy(), tree, bits, res, mod)
        rr = ResRowRounder(H, tree, bits, ob, W, a.kappa_round, perm, th[perm], res, mod if res is not None else 1)
        stage = 0
        while bool((~rr.frozen).any()):
            rr.freeze(a.budget * 1e-6)
            rr.refit(a.iters)
            stage += 1
        sw = torch.round(torch.where(rr.frozen, rr.fixed, rr.theta).detach() / (math.pi / (1 << (bits - 1)))).long()
        W = rr.W.detach()
        H = ob.h1p(W).detach()
        ev = torch.linalg.eigvalsh(H)
        print(f'  rounded with the offsets free (kappa {a.kappa_round}): {ob.report(W)}', flush=True)
    else:
        perm, th = assign(H.numpy(), tree, bits, res, mod)
        if a.perm_from:
            c = D.load_candidate(a.perm_from)
            Uc = D.decode(c['words'][:N], c['tree'], bits)
            _, V = np.linalg.eigh(H.numpy())
            qi, ii = linear_sum_assignment(-np.abs(Uc @ V))
            perm = np.empty(N, dtype=np.int64)
            perm[qi] = ii
            print(f'  row positions take the eigenvectors {a.perm_from}\'s rows are matched to', flush=True)
        rows = S.Rows(H, ev[torch.as_tensor(perm)], th[perm], tree, bits, res=res, mod=mod)
        stage = 0
        while bool((~rows.frozen).any()):
            rows.freeze(a.budget * 1e-6)
            rows.refit(a.iters)
            stage += 1
        sw = rows.signed_words()
    lam = ev[torch.as_tensor(perm)]
    de = S.Descent(sw, H, lam, tree, bits, res=res, mod=mod)
    print(f'  staged rounding ({stage} stages): error_1 {1e3 * math.sqrt(de.F):.4f} mHa at the assignment, '
          f'{1e3 * OB.error1_matched(de.q, H):.4f} official; residues broken: {S.residues_kept(sw, res, mod)}  {time.time() - t0:.0f} s', flush=True)

    work = pathlib.Path(a.work or (str(pathlib.Path(a.out).with_suffix('')) + '_sa'))
    work.mkdir(parents=True, exist_ok=True)

    def anneal(sw, H, perm, t_hi, cyc):
        _, V = np.linalg.eigh(H.numpy())
        e = np.linalg.eigvalsh(H.numpy())
        H.numpy().astype(np.float64).tofile(work / 'H.f64')
        e[perm].astype(np.float64).tofile(work / 'lam.f64')
        np.ascontiguousarray(V[:, perm].T).astype(np.float64).tofile(work / 'vec.f64')
        np.asarray(tree, dtype=np.int64).tofile(work / 'tree.i64')
        sw.numpy().astype(np.int64).tofile(work / 'words.i64')
        if res is not None:
            # the residues of the start (segment moves may have moved them since the codes were read)
            cur = np.where(res >= 0, np.remainder(sw.numpy(), np.maximum(mod, 1)), -1)
            cur.astype(np.int64).tofile(work / 'res.i64')
            np.broadcast_to(np.asarray(mod, dtype=np.int64), res.shape).astype(np.int64).tofile(work / 'mod.i64')
            if a.segments:
                flat = [len(chains)] + [x for ch in chains for x in [len(ch)] + ch]
                np.asarray(flat, dtype=np.int64).tofile(work / 'seg.i64')
        out = subprocess.run([a.sa_bin, str(work), '--bits', str(bits), '--sweeps', str(a.sweeps), '--t0', str(t_hi), '--t1', str(a.t1),
                              '--seed', str(a.seed + cyc), '--any-range', '1' if a.any_range else '0'], capture_output=True, text=True)
        if out.returncode != 0:
            raise SystemExit(f'annealer failed: {out.stderr.strip()[-500:]}')
        best = np.fromfile(work / 'words_best.i64', dtype=np.int64).reshape(N, N - 1)
        if a.any_range:
            best = to_signed(best)
        return torch.tensor(best), json.loads(out.stdout.strip().splitlines()[-1])

    def to_signed(sw_any):
        """The rows' words on the whole circle as the same vectors in the signed range (six_gauge.py convert's rule:
        exact; massless angles keep their word's parity)."""
        h = math.pi / (1 << (bits - 1))
        full, qq = 1 << bits, 1 << (bits - 2)
        U = A.decode_theta(sw_any * h, tree)
        th, _ = G.encode_signed_zeroing(U, tree, bits)
        k = np.rint(th / h).astype(np.int64)
        dead = masses(k * h, tree) < 1e-20
        k = np.where(dead, np.where((sw_any >= -qq) & (sw_any < qq), sw_any, np.remainder(sw_any, 2)), k)
        U2 = A.decode_theta(k * h, tree)
        dev = np.abs(1.0 - np.abs(np.einsum('np,np->n', U, U2))).max()
        if dev > 1e-12 or np.abs(th / h - np.rint(th / h)).max() > 1e-9:
            raise SystemExit(f'the any-range rows did not convert exactly ({dev:.1e})')
        return k

    sw, r = anneal(sw, H, perm, a.t0, 0)
    q = S.Descent(sw, H, lam, tree, bits).q
    print(f'  annealed ({a.sweeps} sweeps): error_1 {1e3 * r["error_1_best"]:.4f} mHa at the assignment, {1e3 * OB.error1_matched(q, H):.4f} official  '
          f'{time.time() - t0:.0f} s', flush=True)
    for cyc in range(1, a.cycles + 1):
        W = refit_offsets(ob, W, q, perm, a.kappa)
        H = ob.h1p(W).detach()
        sw, r = anneal(sw, H, perm, a.t1 * 30.0, cyc)
        q = S.Descent(sw, H, torch.linalg.eigvalsh(H)[torch.as_tensor(perm)], tree, bits).q
        print(f'  cycle {cyc}: offsets refitted, annealed: error_1 {1e3 * OB.error1_matched(q, H):.4f} official; {ob.report(W)}  '
              f'{time.time() - t0:.0f} s', flush=True)

    e1 = OB.error1_matched(q, H)
    if a.segments:
        # what must hold is every relation: bit 0 of w_k xor w_(k-1) as the codes have it
        swn = sw.numpy()
        broken = sum(int((np.remainder(swn[:, c1] ^ swn[:, c0], 2) != np.remainder(res[:, c1] ^ res[:, c0], 2)).sum()) for c1, c0 in pairs_)
    else:
        broken = S.residues_kept(sw, res, mod)
    words1 = (sw.numpy() % (1 << bits)).astype(np.int64)
    out = dict(words1=words1, Wid=W.numpy(), tree=tree, bits=bits, error_1_rows=e1, perm=perm, residues_broken=broken)
    if bits == bits2:
        words = np.concatenate([words1, np.asarray(words2) % (1 << bits)], axis=0)
        m = D.official_metrics(words, tree, w, W.numpy(), bits)
        print('RESULT official_metrics:', {k: (round(v, 9) if isinstance(v, float) else v) for k, v in m.items()},
              f'planted residues broken: {broken}; {time.time() - t0:.0f} s', flush=True)
        out.update(words=words, w=w, **{k: v for k, v in m.items() if isinstance(v, float)})
    else:
        print(f'RESULT rows at {bits} bits on a {bits2}-bit two-body table: error_1 {1e3 * e1:.4f} mHa; residues broken {broken}', flush=True)
    pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    np.savez(a.out, **out)
    print('saved', a.out, flush=True)


if __name__ == '__main__':
    main()
