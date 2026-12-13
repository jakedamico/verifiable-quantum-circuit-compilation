"""Place the vectors of every group on its addresses so that planted bit-0 relations cost what they would cost
anyway: a pre-pass to plant_codes.py's codes, before round_gpu.py --residues.

    T=1 runs/dfthcsos/fits/cpu.sh NAME 2 docs/dfthcsos/tools/six_place.py <continuous checkpoint.npz> <codes.npz> \\
        <out prefix> [--rounds 6] [--onebody-costs c1.npz --onebody-weight 6] [--any-range]
    writes <prefix>.npz (the checkpoint, vectors and weight rows permuted within groups) and <prefix>_codes.npz
    (the codes for that placement, plant_codes.py's format: res, mod, pairs, g, h, onebody_res, J, low, bits, ...)

Written by the dfthcsos3 lane for the co-design family, Dec 3 2026; uses the table lane's plant_codes.py
(residue_costs, sensitivities, weighted_separable), angles.py, fit_gpu.py, dfthc_ref.py unchanged.

Why. A bit-0 relation asks, of every ADDRESS a, that bit 0 of w_k xor w_(k-1) in a slot equal g(low(a)) xor
h(high(a)). The vectors of a group may sit at its 127 addresses in any order (X_rc = sum_b w_bc u_b u_b^T does
not see the order; the weight rows move with them), so a vector can go where the address's pattern is what
its own parities already want. Team ThemBones did this ('rows of a group placed on addresses by an
assignment', tools/chem_rk7_relplace.py, read as text: credits/dfthcsos/src-thembones-generators.md); this
is written from that sentence. On ctrlL with the public pattern's 50 relations the first-order coded damage
falls from 1.120 to 1.007 times the uncoded one by the placement alone, before g and h are refitted.

The loop (each step lowers the first-order cost s (theta - h word)^2 summed over the table):
  1. given g, h: per group, the cost of vector b at address a is the best parity sequence along each slot
     under the codes (a dynamic program: a relation batch's parity is the previous one's xor f(a), any other
     batch is free); a linear assignment per group places the vectors;
  2. given the placement: the dynamic program again with backtracking gives each address its parities, and
     each relation's g and h are refitted to them by weighted majority (plant_codes.weighted_separable,
     an address weighted by the cheaper flip at either end of the relation).
The one-body addresses (0-75) take part in step 2 with the rows' costs from six_rows.py --costs-out (rows in
eigenvalue order at those positions; six_rows.py places the rows itself afterwards), or with no cost.
"""
import argparse, math, pathlib, sys, time
import numpy as np
from scipy.optimize import linear_sum_assignment
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402
import angles as A  # noqa: E402
import fit_gpu as F  # noqa: E402
import plant_codes as P  # noqa: E402

N = D.N


class Codes:
    """Bit-0 relations of plant_codes.py's format (pairs, g, h, J, low) and the two dynamic programs over them."""

    def __init__(self, z, m=N - 1):
        self.J, self.low, self.m = int(z['J']), int(z['low']), m
        self.K = (m + self.J - 1) // self.J
        self.pairs = [tuple(int(x) for x in p) for p in z['pairs']]
        if any(j != 0 for _, _, j in self.pairs):
            raise SystemExit('bit-0 relations only')
        self.pidx = {(k, sl): i for i, (k, sl, _) in enumerate(self.pairs)}
        self.g, self.h = np.asarray(z['g']).astype(bool).copy(), np.asarray(z['h']).astype(bool).copy()
        self.tied = np.zeros(m, dtype=bool)
        for k, sl, _ in self.pairs:
            self.tied[(k - 1) * self.J + sl] = self.tied[k * self.J + sl] = True

    def split(self, addr):
        return addr & ((1 << self.low) - 1), addr >> self.low

    def cost(self, cv, addr):
        """cv (nb, m, 2) word costs of nb vectors; addr (na,): (nb, na) best total under the codes."""
        lo, hi = self.split(addr)
        nb, na = cv.shape[0], len(addr)
        tot = np.zeros((nb, na))
        for sl in range(self.J):
            cols = [k * self.J + sl for k in range(self.K) if k * self.J + sl < self.m]
            dp = np.broadcast_to(cv[:, cols[0], :][:, None, :], (nb, na, 2)).copy()
            for k in range(1, len(cols)):
                cc = cv[:, cols[k], :][:, None, :]
                if (k, sl) in self.pidx:
                    i = self.pidx[(k, sl)]
                    f = (self.g[i][lo] ^ self.h[i][hi])[None, :]
                    dp = np.stack([np.where(f, dp[..., 1], dp[..., 0]), np.where(f, dp[..., 0], dp[..., 1])], -1) + cc
                else:
                    dp = dp.min(-1, keepdims=True) + cc
            tot += dp.min(-1)
        return tot

    def parities(self, cost_all, addr):
        """cost_all (na, m, 2) per address: the best parities (na, m) under the codes, and their total."""
        lo, hi = self.split(addr)
        na = len(addr)
        par = np.zeros((na, self.m), dtype=np.int64)
        total = 0.0
        for sl in range(self.J):
            cols = [k * self.J + sl for k in range(self.K) if k * self.J + sl < self.m]
            dp = cost_all[:, cols[0], :].copy()
            back = []
            for k in range(1, len(cols)):
                cc = cost_all[:, cols[k], :]
                if (k, sl) in self.pidx:
                    i = self.pidx[(k, sl)]
                    f = self.g[i][lo] ^ self.h[i][hi]
                    dp = np.stack([np.where(f, dp[:, 1], dp[:, 0]), np.where(f, dp[:, 0], dp[:, 1])], -1) + cc
                    back.append(('rel', f))
                else:
                    arg = dp.argmin(-1)
                    dp = dp.min(-1, keepdims=True) + cc
                    back.append(('free', arg))
            p = dp.argmin(-1)
            total += dp.min(-1).sum()
            par[:, cols[-1]] = p
            for k in range(len(cols) - 1, 0, -1):
                kind, x = back[k - 1]
                p = (p ^ x) if kind == 'rel' else x
                par[:, cols[k - 1]] = p
        return par, total


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('codes')
    ap.add_argument('out')
    ap.add_argument('--rounds', type=int, default=6)
    ap.add_argument('--onebody-costs', help='c1 (76, 75, 2) of six_rows.py --costs-out')
    ap.add_argument('--onebody-weight', type=float, default=6.0)
    ap.add_argument('--any-range', action='store_true', help='costs of words anywhere on the circle (for round_gpu --any-range)')
    ap.add_argument('--split', choices=['low', 'high'], default='low', help='which address bits g reads: the low `low` bits '
                    '(the engines of today) or the top ones (a question to the loader lane); a codes file\'s own split wins')
    ap.add_argument('--deal-rows', action='store_true', help='with --onebody-costs: deal the 76 rows to their addresses too '
                    '(written as row_perm, the eigenvector at each row address, for tb_onebody.py --row-perm)')
    ap.add_argument('--refit-from', choices=['natural', 'dp'], default='natural', help='g, h fitted to the words\' own cheapest '
                    'parities (natural) or to the parities the present codes give (dp: the first version, stuck at codes 0)')
    a = ap.parse_args()
    t0 = time.time()
    V, W = F.load_state(a.table)
    W = np.abs(W)
    R, B, C = W.shape
    z = np.load(a.codes, allow_pickle=False)
    bits, J, low = int(z['bits']), int(z['J']), int(z['low'])
    pairs = [tuple(int(x) for x in p) for p in z['pairs']]
    if any(j != 0 for _, _, j in pairs):
        raise SystemExit('bit-0 relations only')
    g, hh = z['g'].astype(bool).copy(), z['h'].astype(bool).copy()
    tree = A.default_tree()
    h = math.pi / (1 << (bits - 1))
    lo_w, hi_w = ((-(1 << (bits - 1)), (1 << (bits - 1)) - 1) if a.any_range else (-(1 << (bits - 2)), (1 << (bits - 2)) - 1))
    m = N - 1
    K = (m + J - 1) // J
    pidx = {(k, sl): i for i, (k, sl, _) in enumerate(pairs)}
    nA = N + R * B
    addr = np.arange(nA)
    split = str(z['split']) if 'split' in z.files else a.split
    if split == 'high':
        # g reads the TOP `low` address bits and h the rest: every one-body row (address < 128) has its own h value
        nb_ = int(nA - 1).bit_length()
        lo_a, hi_a = addr >> (nb_ - low), addr & ((1 << (nb_ - low)) - 1)
        nlo, nhi = 1 << low, 1 << (nb_ - low)
    else:
        lo_a, hi_a = addr & ((1 << low) - 1), addr >> low
        nlo, nhi = 1 << low, int(hi_a.max()) + 1
    if g.shape[1] != nlo or hh.shape[1] < nhi:
        raise SystemExit('codes and table disagree on the address split')
    c1 = None
    rowperm = None
    if a.onebody_costs:
        zc = np.load(a.onebody_costs)
        c1 = a.onebody_weight * zc['c1'][..., :2]
        # rowperm[a]: the eigenvector (six_rows.py's order) at row address a; c1e[e]: eigenvector e's costs
        rowperm = np.asarray(zc['perm'], np.int64) if 'perm' in zc.files else np.arange(N)
        c1e = np.empty_like(c1)
        c1e[rowperm] = c1
    elif a.deal_rows:
        raise SystemExit('--deal-rows needs --onebody-costs')

    def costs_of(Vp, Wp):
        th = (A.encode if a.any_range else A.encode_signed)(Vp.reshape(-1, N), tree)
        if a.any_range:
            th = np.mod(th + math.pi, 2 * math.pi) - math.pi          # [-pi, pi): word -2^(b-1) for pi, not a clipped +2^(b-1)
        s = P.sensitivities(Vp, Wp, th, tree)
        return P.residue_costs(th, s, h, lo_w, hi_w, 2)                  # (n, 75, 2)

    def dp_cost(cv, lo, hi):
        """cv (nb, 75, 2) costs of nb vectors; lo, hi (na,) of na addresses: (nb, na) best total under the codes."""
        nb, na = cv.shape[0], len(lo)
        tot = np.zeros((nb, na))
        for sl in range(J):
            cols = [k * J + sl for k in range(K) if k * J + sl < m]
            dp = np.broadcast_to(cv[:, cols[0], :][:, None, :], (nb, na, 2)).copy()
            for k in range(1, len(cols)):
                cc = cv[:, cols[k], :][:, None, :]
                if (k, sl) in pidx:
                    i = pidx[(k, sl)]
                    f = (g[i][lo] ^ hh[i][hi])[None, :]
                    dp = np.stack([np.where(f, dp[..., 1], dp[..., 0]), np.where(f, dp[..., 0], dp[..., 1])], -1) + cc
                else:
                    dp = dp.min(-1, keepdims=True) + cc
            tot += dp.min(-1)
        return tot

    def dp_parities(cost_all):
        """cost_all (nA, 75, 2) per address: the best parities (nA, 75) under the codes, by backtracking."""
        par = np.zeros((nA, m), dtype=np.int64)
        total = 0.0
        for sl in range(J):
            cols = [k * J + sl for k in range(K) if k * J + sl < m]
            dp = cost_all[:, cols[0], :].copy()
            back = []
            for k in range(1, len(cols)):
                cc = cost_all[:, cols[k], :]
                if (k, sl) in pidx:
                    i = pidx[(k, sl)]
                    f = g[i][lo_a] ^ hh[i][hi_a]
                    new = np.stack([np.where(f, dp[:, 1], dp[:, 0]), np.where(f, dp[:, 0], dp[:, 1])], -1) + cc
                    back.append(('rel', f))
                else:
                    arg = dp.argmin(-1)
                    new = dp.min(-1, keepdims=True) + cc
                    back.append(('free', arg))
                dp = new
            p = dp.argmin(-1)
            total += dp.min(-1).sum()
            par[:, cols[-1]] = p
            for k in range(len(cols) - 1, 0, -1):
                kind, x = back[k - 1]
                p = (p ^ x) if kind == 'rel' else x
                par[:, cols[k - 1]] = p
        return par, total

    perm = np.tile(np.arange(B), (R, 1))                                  # perm[r, position] = original b
    Vp, Wp = V.copy(), W.copy()
    best = None
    cv = costs_of(Vp, Wp)
    free = cv.min(-1).sum()
    for rnd in range(1, a.rounds + 1):
        # 1. placement per group
        placed = 0.0
        newV, newW, newperm = Vp.copy(), Wp.copy(), perm.copy()
        for r in range(R):
            addrs = N + r * B + np.arange(B)
            gc = dp_cost(cv[r * B:(r + 1) * B], lo_a[addrs], hi_a[addrs])     # (vector, position)
            ri, ci = linear_sum_assignment(gc)
            placed += gc[ri, ci].sum()
            newV[r, ci] = Vp[r, ri]
            newW[r, ci] = Wp[r, ri]
            newperm[r, ci] = perm[r, ri]
        Vp, Wp, perm = newV, newW, newperm
        if a.deal_rows:
            # the rows dealt like a group: the verifier pairs rows with eigenvectors itself, so any order is a table
            gc = dp_cost(c1e, lo_a[:N], hi_a[:N])                         # (eigenvector, row address)
            ri, ci = linear_sum_assignment(gc)
            rowperm = np.empty(N, np.int64)
            rowperm[ci] = ri
            c1 = c1e[rowperm]
        cv = costs_of(Vp, Wp)
        cost_all = np.zeros((nA, m, 2))
        cost_all[N:] = cv
        if c1 is not None:
            cost_all[:N] = c1
        par, total = dp_parities(cost_all)
        got = np.take_along_axis(cost_all, par[..., None], 2)[..., 0]
        key = got.sum() if a.deal_rows else got[N:].sum()
        if best is None or key < best[0]:
            # the state this round placed for, with the codes it placed for: what is written at the end
            best = (key, Vp.copy(), Wp.copy(), perm.copy(), g.copy(), hh.copy(), par.copy(), got[:N].sum(), got[N:].sum(),
                    None if rowperm is None else rowperm.copy())
        # 2. g and h refitted
        # each relation's g and h are fitted to the XOR the words WANT (their own cheapest parities, not the ones the
        # present codes force: from codes all 0 those would vote for 0 forever)
        nat = cost_all.argmin(-1) if a.refit_from == 'natural' else par
        for (k, sl), i in pidx.items():
            c0, cc1 = (k - 1) * J + sl, k * J + sl
            t = (nat[:, c0] ^ nat[:, cc1]).astype(bool)
            # the cheaper of flipping either end, as the weight of an address's vote
            fl = np.minimum(np.abs(cost_all[np.arange(nA), c0, 1] - cost_all[np.arange(nA), c0, 0]),
                            np.abs(cost_all[np.arange(nA), cc1, 1] - cost_all[np.arange(nA), cc1, 0])) + 1e-18
            g[i], hh[i][:nhi] = P.weighted_separable(t, fl, lo_a, hi_a, nlo, nhi, g0=(g[i], hh[i][:nhi]))
        par, total = dp_parities(cost_all)
        got = np.take_along_axis(cost_all, par[..., None], 2)[..., 0]
        two, one = got[N:].sum(), got[:N].sum()
        print(f'  round {rnd}: placed {1e6 * placed:.0f} mHa^2; after g, h refitted: two-body {1e6 * two:.0f} (free {1e6 * free:.0f}, '
              f'x{two / free:.4f}), rows {1e6 * one:.0f}{"" if c1 is not None else " (no row costs given)"}  {time.time() - t0:.0f} s', flush=True)
    # outputs: the best placement with the codes it was placed for
    _, Vp, Wp, perm, g, hh, par, one, two, rowperm = best
    print(f'  best: two-body {1e6 * two:.0f} mHa^2 first order, rows {1e6 * one:.0f}', flush=True)
    res = par[N:].astype(np.int64)
    onebody_res = par[:N].astype(np.int64)
    tied = np.zeros(m, dtype=bool)
    for k, sl, _ in pairs:
        tied[(k - 1) * J + sl] = tied[k * J + sl] = True
    res[:, ~tied] = -1
    onebody_res[:, ~tied] = -1
    out = pathlib.Path(a.out)
    np.savez(str(out) + '.npz', V=Vp, W=Wp, error_2=F.error2(Vp, Wp, D.reference()['M']), init=str(a.table),
             ops=f'vectors placed for the codes {a.codes} (six_place.py)', perm=perm)
    keep = {k: z[k] for k in z.files if k not in ('res', 'onebody_res', 'g', 'h', 'mod', 'onebody_mod', 'damage', 'damage_free')}
    keep['split'] = split
    np.savez(str(out) + '_codes.npz', **keep, res=res, mod=2, onebody_res=onebody_res, onebody_mod=np.where(onebody_res >= 0, 2, 1),
             g=g, h=hh, damage=two, damage_free=free, perm=perm,
             **({} if rowperm is None else {'row_perm': rowperm}))
    print(f'RESULT placement: first-order coded two-body damage {1e6 * two:.0f} mHa^2 against {1e6 * free:.0f} free (x{two / free:.4f}); '
          f'{int((res >= 0).sum()):,} two-body and {int((onebody_res >= 0).sum())} one-body words planted; wrote {out}.npz and {out}_codes.npz', flush=True)


if __name__ == '__main__':
    main()
