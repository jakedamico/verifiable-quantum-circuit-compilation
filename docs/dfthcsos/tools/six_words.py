"""Word-level descent on an integer DFTHC two-body table: single-word moves priced exactly, on the GPU.

    runs/dfthcsos/fits/words.sh NAME TABLE [--moves 1,2] [--rounds 20] [--refit 300] ...
    (= ./q --gpu -n 2 -m 4 -- <the table lane's venv>/bin/python -I docs/dfthcsos/tools/six_words.py TABLE --out ...)

TABLE is a rounded table of round_gpu.py (words, W, tree, bits) or a checkpoint of this tool. Written by the
dfthcsos3 lane (6-bit words), Dec 3 2026; it imports the table lane's dfthc_ref.py, angles.py, fit_gpu.py and
round_gpu.py unchanged.

Staged rounding (round_gpu.py) puts every angle on the grid with continuous refits in between; what it
cannot do is look at the words themselves once they are frozen. This tool does: it tries every single
word move w -> w + k (k in --moves, both signs) and prices it exactly at fixed weights. A move keeps the
word's wire (bit b-2 xor bit b-1, what the loader compiler holds per slot: gen/dfthcsos/compile.cc), so a
table in the signed range stays in it and a table with other wires keeps them; --any-range drops that.

Moving vector b of group r from v to v' changes its packed pair density by d = pack(v'v'^T) - pack(vv^T),
every square c of the group by w_bc d, and the Gram A = sum_l x_l x_l^T by
    Delta = z d^T + d z^T + s2 d d^T,      z = sum_c w_bc x_c,  s2 = sum_c w_bc^2.
With E = M - A,
    ||E - Delta||^2 - ||E||^2 = -4 z.Ed - 2 s2 d.Ed + 2 (z.z)(d.d) + 2 (z.d)^2 + 4 s2 (z.d)(d.d) + s2^2 (d.d)^2,
exact (no expansion is cut). One move needs E d: a sweep over all moves is one product of the candidates'
d (float32, in batches) with E, a few hundred GFlop. The moves are screened that way, the best move of every
vector is kept, and they are applied in order of their screened gain, each priced again in float64 against
the current E (moves in the same group change each other's z) and taken only if it still gains. E, the
squares X and z are updated in float64 after every move, so the error printed is exact.

After every round (one sweep and its moves) the weights are refitted alone (--refit L-BFGS iterations,
fit_gpu.LBFGS with the vectors fixed), and the state is rebuilt from scratch. The result is checked on the
CPU with the verifier's own decode from the integer words.

A word-level search after rounding is in the public lineage (the brief cites the public's 8-to-7-bit move "by
word-level search"; the table lane's descent_gpu.py, written the same afternoon from the same formula, credits
goodpjw2008's "word descent" in 'QCC | Shorter Chemistry Loaders', Apache-2.0). Nothing public was read as code
for this file.
"""
import argparse, math, pathlib, sys, time
import numpy as np
import torch
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402
import angles as A  # noqa: E402
import fit_gpu as F  # noqa: E402
import round_gpu as RG  # noqa: E402

N, NP = D.N, D.NP


def load_table(path):
    """signed words (n, 75), W (R, B, C), tree, bits from a round_gpu.py result or a checkpoint of this tool."""
    z = np.load(path, allow_pickle=False)
    bits = int(z['bits'])
    words = np.asarray(z['words'], dtype=np.int64) % (1 << bits)
    sw = np.where(words >= (1 << (bits - 1)), words - (1 << bits), words)
    return sw, np.asarray(z['W'], dtype=np.float64), np.asarray(z['tree'], dtype=np.int64), bits


class WeightsFit(F.Core):
    """The weights alone, vectors fixed: variables q with W = q^2."""

    def __init__(self, V, W, M, dev):
        self.setup(M, W.shape, dev)
        f64 = dict(dtype=torch.float64, device=dev)
        self.Vfix = torch.tensor(V, **f64)
        self.q = torch.tensor(np.sqrt(np.maximum(W, 0.0)), **f64, requires_grad=True)
        self.recenter()

    def params(self):
        return [self.q]

    def table(self):
        return self.Vfix, self.q * self.q

    @torch.no_grad()
    def precond(self):
        hw = 4.0 * self.x2.unsqueeze(1) * (self.V0 * self.V0).sum(dim=2).unsqueeze(2) ** 2
        hq = 4.0 * self.q * self.q * hw
        return [1.0 / (hq + 1e-2 * hq.mean()).expand_as(self.q)]


class Words:
    def __init__(self, sw, W, tree, bits, M, dev, any_range=False, extra=None, movable=None, res=None, mod=1):
        """extra (n, 75) float angles added to sw * h (the free, continuous angles of a rounding in progress:
        sw = 0 there) and movable (n, 75) bool, the words moves may touch: six_round.py's descent between
        stages. Without them every angle is a word and every word may move."""
        self.extra = None if extra is None else torch.as_tensor(extra, dtype=torch.float64, device=dev)
        self.movable = None if movable is None else torch.as_tensor(movable, dtype=torch.bool, device=dev)
        # planted residues (plant_codes.py's res, -1 where free): such a word moves by +-mod and keeps them
        self.res = None if res is None else torch.as_tensor(res, dtype=torch.int64, device=dev)
        self.mod = torch.as_tensor(np.broadcast_to(np.asarray(mod if not torch.is_tensor(mod) else mod.cpu().numpy()), sw.shape).copy(),
                                   dtype=torch.int64, device=dev)            # one modulus per word
        self.step = (torch.ones(sw.shape, dtype=torch.int64, device=dev) if res is None
                     else torch.where(self.res >= 0, self.mod, torch.ones_like(self.mod)).to(torch.int64))
        self.dev, self.bits = dev, bits
        self.h = math.pi / (1 << (bits - 1))
        self.any_range = any_range
        self.quarter, self.half, self.full = 1 << (bits - 2), 1 << (bits - 1), 1 << bits
        self.R, self.B, self.C = W.shape
        self.n = self.R * self.B
        f64 = dict(dtype=torch.float64, device=dev)
        self.M = torch.tensor(M, **f64)
        self.sw = torch.tensor(sw, dtype=torch.int64, device=dev)
        self.W = torch.tensor(W, **f64)
        iv, im = RG.paths_of(tree)
        self.iv, self.im = torch.tensor(iv, device=dev), torch.tensor(im, device=dev)
        self.pairs_k = 0
        self.rows, self.cols = torch.tensor(D.ROWS, device=dev), torch.tensor(D.COLS, device=dev)
        self.packw = torch.tensor(D.PACKW, **f64)
        self.group = torch.arange(self.n, device=dev) // self.B
        F_ = np.zeros((len(tree), len(tree)), dtype=bool)          # F(e): e, the parent's earlier edges, the edge into the parent
        into = {int(c): i for i, (p, c) in enumerate(tree)}
        for e, (p, c) in enumerate(tree):
            F_[e, e] = True
            for i in range(e):
                if int(tree[i][0]) == int(p):
                    F_[e, i] = True
            if int(p) in into:
                F_[e, into[int(p)]] = True
        self.Fmask = torch.tensor(F_, device=dev)
        self.rebuild()

    def decode(self, sw, nb=None):
        th = sw.double() * self.h
        if self.extra is not None:
            th = th + (self.extra if nb is None else self.extra[nb])
        trig = torch.cat([torch.cos(th), torch.sin(th), torch.ones((th.shape[0], 1), dtype=th.dtype, device=th.device)], dim=1)
        return trig[:, self.iv].prod(dim=2)

    def pack(self, V):
        return V[:, self.rows] * V[:, self.cols] * self.packw

    def wires(self, sw):
        """bit b-2 xor bit b-1 of signed words: 0 on [-2^(b-2), 2^(b-2)), 1 on the other half circle."""
        return ((sw + self.quarter) % self.full) // self.half

    def allowed(self, cur, k):
        """Moves cur -> cur + k that stay inside the signed words and keep the wire (unless --any-range)."""
        new = cur + k
        ok = (new >= -self.half) & (new < self.half)
        if not self.any_range:
            u = (cur + self.quarter) % self.full
            ok &= (u + k >= 0) & (u + k < self.full) & ((u + k) // self.half == u // self.half)
        return ok

    @torch.no_grad()
    def rebuild(self):
        """Everything from the words and the weights, in float64."""
        self.V = self.decode(self.sw)                                     # (n, N), unit vectors
        self.P = self.pack(self.V)                                        # (n, NP)
        Wr = self.W                                                       # (R, B, C)
        self.X = torch.einsum('rbc,rbp->rcp', Wr, self.P.view(self.R, self.B, NP))   # (R, C, NP)
        Xf = self.X.reshape(-1, NP)
        self.E = self.M - Xf.T @ Xf
        self.F = float((self.E * self.E).sum())
        self.Z = torch.einsum('rbc,rcp->rbp', Wr, self.X).reshape(self.n, NP)          # z_b
        self.s2 = (Wr * Wr).sum(dim=2).reshape(self.n)
        self.E32 = self.E.float()
        return math.sqrt(self.F)

    @torch.no_grad()
    def gains(self, nb, sw, exact=False):
        """Screened (float32) or exact (float64) change of error_2^2 when vectors nb take the words sw."""
        Pn = self.pack(self.decode(sw, nb))
        d = Pn - self.P[nb]
        z = self.Z[nb]
        s2 = self.s2[nb]
        if exact:
            Ed = d @ self.E
            zEd = (z * Ed).sum(1)
            dEd = (d * Ed).sum(1)
        else:
            d32 = d.float()
            Ed = d32 @ self.E32
            zEd = (z.float() * Ed).sum(1, dtype=torch.float64)
            dEd = (d32 * Ed).sum(1, dtype=torch.float64)
        zz = (z * z).sum(1)
        dd = (d * d).sum(1)
        zd = (z * d).sum(1)
        g = -4.0 * zEd - 2.0 * s2 * dEd + 2.0 * zz * dd + 2.0 * zd * zd + 4.0 * s2 * zd * dd + s2 * s2 * dd * dd
        return g, Pn, d

    @torch.no_grad()
    def apply(self, b, swb, Pb, d):
        """Take the move of vector b (its new words swb, pair density Pb, d = Pb - P[b]), float64 throughout."""
        r = int(self.group[b])
        z, s2 = self.Z[b].clone(), float(self.s2[b])
        self.E -= torch.outer(z, d) + torch.outer(d, z) + s2 * torch.outer(d, d)
        wb = self.W[r, b - r * self.B]                                    # (C,)
        self.X[r] += torch.outer(wb, d)
        self.Z[r * self.B:(r + 1) * self.B] += torch.outer(self.W[r] @ wb, d)
        self.P[b] = Pb
        self.sw[b] = swb
        if self.res is not None:
            # a segment flip moves a planted segment's parities together: the residues follow the words
            self.res[b] = torch.where(self.res[b] >= 0, torch.remainder(swb, torch.clamp(self.mod[b], min=1)), self.res[b])

    def set_segments(self, pairs, J, m):
        """Segments of bit-0 relations (plant_codes.py's pairs: batch k, slot, bit): a relation at batch k ties word
        (k-1)J+s to word kJ+s, so the words of a chain move their parities together without breaking any
        relation. self.segments: list of column-index tensors, one per (slot, chain)."""
        parent = list(range(m))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        tied = set()
        for k, sl, bit in pairs:
            if int(bit) != 0:
                raise SystemExit('segments: bit-0 relations only')
            a_, b_ = (int(k) - 1) * J + int(sl), int(k) * J + int(sl)
            if b_ < m:
                parent[find(a_)] = find(b_)
                tied |= {a_, b_}
        groups = {}
        for c in sorted(tied):
            groups.setdefault(find(c), []).append(c)
        self.segments = [torch.tensor(g, device=self.dev) for g in groups.values()]

    def batches(self, moves, flips, batch):
        """Candidate moves as (vectors, their new words), batch by batch.
        Single moves: one word + k. Flips (--flips): the words of F(e) negated, then word e + k for k in
        (-1, 0, 1), where F(e) is edge e, the parent's earlier edges and the edge into the parent: the vector
        with the parent's remainder after edge e negated (its own component and its later children's
        subtrees), exact on the grid. Near |theta_e| = pi/2 that remainder is tiny, and the flip with k
        reaches the word the signed range lacks there."""
        n, m = self.sw.shape
        allb = torch.arange(n, device=self.dev).repeat_interleave(m)
        alli = torch.arange(m, device=self.dev).repeat(n)
        for k in moves:
            for kk in (k, -k):
                kv = kk * self.step[allb, alli]
                ok = self.allowed(self.sw[allb, alli], kv)
                if self.movable is not None:
                    ok &= self.movable[allb, alli]
                nb_all, ib_all, kv_all = allb[ok], alli[ok], kv[ok]
                for s in range(0, len(nb_all), batch):
                    nb, ib = nb_all[s:s + batch], ib_all[s:s + batch]
                    sw = self.sw[nb].clone()
                    sw[torch.arange(len(nb), device=self.dev), ib] += kv_all[s:s + batch]
                    yield nb, sw
        if self.pairs_k > 1:
            # pairs of +-1 moves on two of the pairs_k most sensitive words of each vector (s_bi = 4 |z_b|^2 m_bi)
            th = self.sw.double() * self.h
            if self.extra is not None:
                th = th + self.extra
            trig = torch.cat([torch.cos(th), torch.sin(th), torch.ones((n, 1), dtype=th.dtype, device=self.dev)], dim=1)
            mass = trig[:, self.im].prod(dim=2) ** 2
            sens = (self.Z * self.Z).sum(1, keepdim=True) * mass
            if self.movable is not None:
                sens = torch.where(self.movable, sens, torch.full_like(sens, -1.0))
            K = min(self.pairs_k, m)
            top = torch.topk(sens, K, dim=1).indices                       # (n, K)
            ta, tb = torch.triu_indices(K, K, 1, device=self.dev)
            ia, ib = top[:, ta].reshape(-1), top[:, tb].reshape(-1)
            nbp = torch.arange(n, device=self.dev).repeat_interleave(len(ta))
            for sa in (1, -1):
                for sb in (1, -1):
                    ka, kb = sa * self.step[nbp, ia], sb * self.step[nbp, ib]
                    ok = self.allowed(self.sw[nbp, ia], ka) & self.allowed(self.sw[nbp, ib], kb)
                    if self.movable is not None:
                        ok &= self.movable[nbp, ia] & self.movable[nbp, ib]
                    nb_all, a_all, b_all, ka_all, kb_all = nbp[ok], ia[ok], ib[ok], ka[ok], kb[ok]
                    for s0 in range(0, len(nb_all), batch):
                        nb = nb_all[s0:s0 + batch]
                        sw = self.sw[nb].clone()
                        r = torch.arange(len(nb), device=self.dev)
                        sw[r, a_all[s0:s0 + batch]] += ka_all[s0:s0 + batch]
                        sw[r, b_all[s0:s0 + batch]] += kb_all[s0:s0 + batch]
                        yield nb, sw
        if getattr(self, 'segments', None) and self.res is not None:
            # segment flips: every word of one chain of one vector by +-1 (all sign patterns), parities flipped together
            for seg in self.segments:
                L = len(seg)
                signs = torch.tensor([[1 if (t >> i) & 1 else -1 for i in range(L)] for t in range(1 << L)], device=self.dev)
                nbs = torch.arange(n, device=self.dev).repeat_interleave(len(signs))
                sg = signs.repeat(n, 1)
                sw = self.sw[nbs].clone()
                sw[:, seg] += sg
                ok = ((sw[:, seg] >= -self.half) & (sw[:, seg] < self.half)).all(1)
                if not self.any_range:
                    ok &= (self.wires(sw[:, seg]) == self.wires(self.sw[nbs][:, seg])).all(1)
                if self.movable is not None:
                    ok &= self.movable[nbs][:, seg].all(1)
                nbs, sw = nbs[ok], sw[ok]
                for s0 in range(0, len(nbs), batch):
                    yield nbs[s0:s0 + batch], sw[s0:s0 + batch]
        if flips and self.extra is None:
            for kk in (-1, 0, 1):
                for s in range(0, len(allb), batch):
                    nb, e = allb[s:s + batch], alli[s:s + batch]
                    old = self.sw[nb]
                    sw = torch.where(self.Fmask[e], -old, old)
                    sw[torch.arange(len(nb), device=self.dev), e] += kk
                    ok = ((sw >= -self.half) & (sw < self.half)).all(1)
                    if not self.any_range:
                        ok &= (self.wires(sw) == self.wires(old)).all(1)
                    if self.res is not None:
                        rr = self.res[nb]
                        ok &= ((rr < 0) | (torch.remainder(sw, torch.clamp(self.mod[nb], min=1)) == rr)).all(1)
                    yield nb[ok], sw[ok]

    @torch.no_grad()
    def sweep(self, moves, flips=False, batch=6144, tol=1e-12):
        """One round: screen every move, then take the best move of each vector in order, each priced
        exactly again first. Returns (moves screened, moves that gained when screened, moves taken, gain)."""
        n, m = self.sw.shape
        best_g = torch.zeros(n, dtype=torch.float64, device=self.dev)
        best_sw = self.sw.clone()
        screened = improving = 0
        for nb, sw in self.batches(moves, flips, batch):
            if len(nb) == 0:
                continue
            g, _, _ = self.gains(nb, sw)
            screened += len(nb)
            improving += int((g < -tol).sum())
            gb = torch.full((n,), float('inf'), dtype=torch.float64, device=self.dev)
            gb.scatter_reduce_(0, nb, g, reduce='amin')
            better = gb < best_g
            if bool(better.any()):
                hit = better[nb] & (g == gb[nb])
                idx = torch.nonzero(hit).squeeze(1)
                best_g[nb[idx]] = g[idx]
                best_sw[nb[idx]] = sw[idx]
        order = torch.argsort(best_g)
        taken, gain = 0, 0.0
        for b in order.tolist():
            if float(best_g[b]) >= -tol:
                break
            nb = torch.tensor([b], device=self.dev)
            g, Pn, d = self.gains(nb, best_sw[b:b + 1], exact=True)
            if float(g[0]) < -tol:
                self.apply(b, best_sw[b], Pn[0], d[0])
                self.F += float(g[0])
                gain += float(g[0])
                taken += 1
        self.E32 = self.E.float()
        return screened, improving, taken, gain

    @torch.no_grad()
    def heat_bath(self, T, gen):
        """One sweep of a heat bath at temperature T (Ha^2): every vector in a random order draws one of its
        +-1 word moves, or none, with probability proportional to exp(-gain / T); gains screened in float32
        against the current E, the move taken in float64. Returns the number of vectors that moved."""
        n, m = self.sw.shape
        ar = torch.arange(m, device=self.dev)
        moved = 0
        for b in gen.permutation(n).tolist():
            cur = self.sw[b]
            cand = []
            for k in (1, -1):
                kv = k * self.step[b]
                ok = self.allowed(cur, kv)
                if self.movable is not None:
                    ok &= self.movable[b]
                idx = ar[ok]
                sw = cur.repeat(len(idx), 1)
                sw[torch.arange(len(idx), device=self.dev), idx] += kv[idx]
                cand.append(sw)
            sw = torch.cat(cand)
            nb = torch.full((len(sw),), b, device=self.dev, dtype=torch.long)
            g, Pn, d = self.gains(nb, sw)
            g = torch.cat([torch.zeros(1, dtype=g.dtype, device=self.dev), g])
            p = torch.softmax(-g / T, 0)
            t = int(torch.multinomial(p.float(), 1, generator=None))
            if t == 0:
                continue
            gx, Px, dx = self.gains(nb[:1], sw[t - 1:t], exact=True)
            self.apply(b, sw[t - 1], Px[0], dx[0])
            self.F += float(gx[0])
            self.E32 = self.E.float()
            moved += 1
        return moved

    def refit(self, M, iters):
        """The weights alone (vectors fixed), then the state rebuilt."""
        if iters <= 0:
            return self.rebuild()
        Vn = self.V.view(self.R, self.B, N).cpu().numpy()
        wf = WeightsFit(Vn, self.W.cpu().numpy(), M, self.dev)
        opt = F.LBFGS(wf)
        for _ in range(iters):
            if not opt.step():
                break
        wf.recenter()
        self.W = (wf.q.detach() ** 2).clone()
        return self.rebuild()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('--moves', default='1', help='word steps to try, both signs (e.g. 1,2)')
    ap.add_argument('--rounds', type=int, default=20)
    ap.add_argument('--residues', help='npz of plant_codes.py: res (two-body rows, 75), mod: planted residues every move keeps')
    ap.add_argument('--segments', action='store_true', help='with --residues: also flip the parities of a whole chain of bit-0 relations '
                    'for one vector (every word of the chain by +-1); the codes move, the relations hold')
    ap.add_argument('--anneal', help='T0,T1,n: n heat-bath sweeps over the vectors first, T from T0 to T1 (mHa^2), then the descent rounds')
    ap.add_argument('--anneal-refit', type=int, default=0, help='a weights refit every this many anneal sweeps')
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--pairs', type=int, default=0, help='also pairs of +-1 moves among the K most sensitive words of each vector')
    ap.add_argument('--flips', action='store_true', help='also the remainder flips F(e) (see Words.batches)')
    ap.add_argument('--refit', type=int, default=300, help='L-BFGS iterations on the weights after every round')
    ap.add_argument('--first-refit', type=int, default=0, help='a weights refit before the first round')
    ap.add_argument('--any-range', action='store_true')
    ap.add_argument('--seconds', type=float, default=3000.0)
    ap.add_argument('--stop', type=float, default=0.0, help='stop when a round gains less than this many mHa^2')
    ap.add_argument('--check', action='store_true', help='compare screened, exact and recomputed gains on a sample of moves, then stop')
    ap.add_argument('--cpu', action='store_true')
    ap.add_argument('--out')
    a = ap.parse_args()

    M = D.reference()['M']
    sw, W, tree, bits = load_table(a.table)
    R, B, C = W.shape
    dev = 'cpu' if a.cpu or not torch.cuda.is_available() else 'cuda'
    t0 = time.time()
    res, mod = None, 1
    if a.residues:
        zr = np.load(a.residues, allow_pickle=False)
        res = np.asarray(zr['res'], dtype=np.int64)
        mod = np.maximum(np.broadcast_to(np.asarray(zr['mod'], dtype=np.int64), res.shape), 1)
        bad = int(((res >= 0) & (np.remainder(sw, mod) != res)).sum())
        print(f'  planted residues: {int((res >= 0).sum()):,} words; broken at the start: {bad}', flush=True)
        if bad:
            raise SystemExit('the table breaks its planted residues')
    st = Words(sw, W, tree, bits, M, dev, a.any_range, res=res, mod=mod)
    if a.segments:
        st.set_segments(np.asarray(zr['pairs']), int(zr['J']), sw.shape[1])
        print(f'  segment flips: {len(st.segments)} chains, lengths {sorted({len(x) for x in st.segments})}', flush=True)
    wire0 = st.wires(st.sw)
    e = math.sqrt(st.F)
    print(f'words {a.table}: shape ({R},{B},{C}), {bits} bits, {sw.size:,} words, {float(wire0.double().mean()):.4f} of them with wire 1 '
          f'({"moves may change wires" if a.any_range else "kept"}); error_2 {1e3 * e:.4f} mHa '
          f'(file: {1e3 * float(np.load(a.table)["error_2"]):.4f})', flush=True)

    if a.check:
        rng = np.random.default_rng(0)
        nb = torch.tensor(rng.integers(0, st.n, 64), device=dev)
        ib = torch.tensor(rng.integers(0, 75, 64), device=dev)
        k = torch.where(st.allowed(st.sw[nb, ib], 1), 1, -1)
        for j in range(8):
            swn = st.sw[nb[j:j + 1]].clone()
            if j % 2:                                   # a flip of F(e), checked against the vector it should give
                swn = torch.where(st.Fmask[ib[j]], -swn, swn)
            else:
                swn[0, ib[j]] += k[j]
            g32, _, _ = st.gains(nb[j:j + 1], swn)
            g64, _, _ = st.gains(nb[j:j + 1], swn, exact=True)
            # recompute from scratch
            old = st.sw.clone()
            st.sw[int(nb[j])] = swn[0]
            f_new = st.rebuild() ** 2
            st.sw = old
            f_old = st.rebuild() ** 2
            print(f'  move {j}: screened {1e6 * float(g32[0]):+.6f} exact {1e6 * float(g64[0]):+.6f} recomputed {1e6 * (f_new - f_old):+.6f} mHa^2')
        return

    moves = [int(x) for x in a.moves.split(',')]
    st.pairs_k = a.pairs
    if a.first_refit:
        e = st.refit(M, a.first_refit)
        print(f'  weights refit: error_2 {1e3 * e:.4f} mHa  {time.time() - t0:.0f} s', flush=True)
    if a.anneal:
        T0, T1, ns = a.anneal.split(',')
        T0, T1, ns = float(T0) * 1e-6, float(T1) * 1e-6, int(ns)
        gen = np.random.default_rng(a.seed)
        torch.manual_seed(a.seed)
        best = (st.F, st.sw.clone(), st.W.clone())
        for k in range(ns):
            T = T0 * (T1 / T0) ** (k / max(1, ns - 1))
            mv = st.heat_bath(T, gen)
            if st.F < best[0]:
                best = (st.F, st.sw.clone(), st.W.clone())
            if a.anneal_refit and (k + 1) % a.anneal_refit == 0:
                st.refit(M, 100)
                if st.F < best[0]:
                    best = (st.F, st.sw.clone(), st.W.clone())
            print(f'  anneal {k + 1:4d}: T {1e6 * T:9.4f} mHa^2, {mv:4d} vectors moved; error_2 {1e3 * math.sqrt(st.F):.4f} mHa '
                  f'(best {1e3 * math.sqrt(best[0]):.4f})  {time.time() - t0:.0f} s', flush=True)
            if time.time() - t0 > a.seconds:
                break
        st.sw, st.W = best[1], best[2]
        st.rebuild()
    for rnd in range(1, a.rounds + 1):
        f0 = st.F
        scr, imp, taken, gain = st.sweep(moves, a.flips)
        e_moves = math.sqrt(st.F)
        e_check = st.rebuild()
        e = st.refit(M, a.refit)
        print(f'  round {rnd:3d}: {scr:,} moves screened, {imp:,} gained, {taken} taken ({1e6 * gain:+.2f} mHa^2); error_2 after the moves '
              f'{1e3 * e_moves:.4f} (rebuilt {1e3 * e_check:.4f}), after the weights refit {1e3 * e:.4f} mHa  {time.time() - t0:.0f} s', flush=True)
        if 1e6 * (f0 - st.F) < a.stop or taken == 0 or time.time() - t0 > a.seconds:
            break
    words = (st.sw.cpu().numpy() % (1 << bits)).astype(np.int64)
    Wn = st.W.cpu().numpy()
    Vw = A.decode_theta(A.from_words(words, bits), tree).reshape(R, B, N)
    e_cpu = F.error2(Vw, Wn, M)
    s = st.sw.cpu().numpy()
    if res is None:
        broken = 0
    elif a.segments:
        # segment flips move residues; what must hold is every relation: bit 0 of w_k xor w_(k-1) as at the start
        broken = 0
        for k, sl, _ in np.asarray(zr['pairs']):
            c1, c0 = int(k) * int(zr['J']) + int(sl), (int(k) - 1) * int(zr['J']) + int(sl)
            if c1 < s.shape[1]:
                broken += int(((np.remainder(s[:, c1] ^ s[:, c0], 2)) != (np.remainder(sw[:, c1] ^ sw[:, c0], 2))).sum())
    else:
        broken = int(((res >= 0) & (np.remainder(s, mod) != res)).sum())
    print(f'  words: min {s.min()} max {s.max()}; wires changed on {int((st.wires(st.sw) != wire0).sum())} words; planted '
          f'{"relations" if a.segments else "residues"} broken: {broken}', flush=True)
    print(f'RESULT words ({R},{B},{C}) {bits} bits: error_2 {1e3 * e_cpu:.4f} mHa from the integer words on the CPU; {rnd} rounds, '
          f'moves {a.moves}, {time.time() - t0:.0f} s; from {a.table}', flush=True)
    if a.out:
        pathlib.Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        np.savez(a.out, words=words, W=Wn, V=Vw, tree=tree, bits=bits, error_2=e_cpu, init=str(a.table))
        print(f'saved {a.out}', flush=True)


if __name__ == '__main__':
    main()
