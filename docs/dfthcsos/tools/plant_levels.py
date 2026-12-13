"""Choose codes for relations across slots, bit level by bit level, before rounding.

    runs/dfthcsos/venv-gpu/bin/python -I docs/dfthcsos/tools/plant_levels.py <continuous checkpoint.npz> <out.npz> \\
        --level 0:I:2,3,4,6,8,9,10,12,13,14 --level 1:11000,00110,11111:2,3,4,6,8,9,10,12,13,14 [--J 5] [--low 4] [--bits 7]

A relation (relations.py): in batch k, a GF(2) sum of output bits (bits of w_{kJ+s} xor w_{(k-1)J+s}) equal to
g(low(a)) xor h(high(a)) on every address. Here a relation lives on one bit level j and is a mask over the J
slots: parity(mask . y_j(k, a)) = g(low) xor h(high), with y_j(k, a) the J bits j of batch k xor batch k-1.
--level j:MASKS:BATCHES plants, in each listed batch, one relation per mask (I = the J single slots, as the
public's bit-0 relations; '11000' = slots 0 and 1 together, as its sixth and seventh). A cross-slot relation
lets an address fix its parity on whichever of the words involved costs least, so it costs less than a
single-slot one; it buys the same 5 or so Toffolis a loader (lane-dfthcsos.md, the price table).

Levels are solved in order, each given the lower levels' bits. On level j the J bits of a batch are one
2^J-state variable z(k); the cost of z at batch k is the sum over its slots of the first-order damage of the
nearest word whose low bits are the ones already decided plus z's bit (s * offset^2, s = 4 |z_b|^2 m,
angles.py; one-body addresses cost nothing here). Given the separable functions, every address takes its
exact best sequence z(0..K-1) (a dynamic program: in a batch with relations y = z(k) xor z(k-1) must satisfy
every mask's parity, elsewhere y is free); given the sequence, each relation's g and h are refitted by
weighted majority votes (weight: the cheapest flip of bit j among the words its mask touches, in either
batch). The best total of a level is kept. Written: res and mod per two-body angle (mod 2^(j+1) for a word
whose bits 0..j are fixed; -1 / 1 where free), onebody_res and onebody_mod likewise, and the price.
"""
import argparse, math, pathlib, sys, time
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402
import angles as A  # noqa: E402
import fit_gpu as F  # noqa: E402
from plant_codes import sensitivities, weighted_separable  # noqa: E402

N = D.N


def nearest_with_low_bits(theta, h, lo, hi, low, M):
    """The word nearest theta/h with word mod M == low (arrays), inside [lo, hi]."""
    x = theta / h
    w = M * np.round((x - low) / M) + low
    lo_r = lo + np.mod(low - lo, M)
    hi_r = hi - np.mod(hi - low, M)
    return np.clip(w, lo_r, hi_r)


def codes_to_arrays(codes):
    keys = sorted(codes)
    return dict(code_keys=np.array(keys, dtype=np.int64).reshape(-1, 3), code_g=np.array([codes[k][0] for k in keys]),
                code_h=np.array([codes[k][1] for k in keys]))


def codes_from_arrays(z):
    if 'code_keys' not in z.files:
        return None
    return {tuple(int(x) for x in k): (g.astype(bool), h.astype(bool)) for k, g, h in zip(z['code_keys'], z['code_g'], z['code_h'])}


def parse_levels(specs, J):
    """['j:MASKS:BATCHES', ...] -> [(j, {batch: [masks]})] (masks as J-bit ints, slot 0 = bit 0)."""
    bylevel = {}
    for spec in specs:
        j, masks, batches = spec.split(':')
        j = int(j)
        mk = [1 << sl for sl in range(J)] if masks == 'I' else [int(mm[::-1], 2) for mm in masks.split(',')]  # '11000' = slots 0, 1
        for k in {int(k) for k in batches.split(',') if k}:
            bylevel.setdefault(j, {}).setdefault(k, [])
            bylevel[j][k] += [mm for mm in mk if mm not in bylevel[j][k]]
    return [(j, bylevel[j]) for j in sorted(bylevel)]


BIG = 1e30


def choose(theta, s, levels, J, low, bits, pinned=None, codes=None, iters=20, log=None, any_range=False, lo_hi=None):
    """The codes and every address's residues for `levels`, exact per address given the codes.

    theta, s (A, m): angles and first-order sensitivities of every address (one-body rows first; s = 0 means
    free of cost). pinned (A, m) bool with theta on its word: frozen words, whose bits are fixed (any other bit
    costs BIG). codes: {(j, k, mask): (g, h)} to start from (the previous call's). Returns res, mod (A, m)
    (-1 / 1 where free), the codes, and per level the damage of the words as decided."""
    A_, m = theta.shape
    K = m // J
    h = math.pi / (1 << (bits - 1))
    # words in the signed range, or anywhere on the circle (a table rounded in the any range is converted to
    # the signed range exactly afterwards: six_gauge.py convert keeps every word's parity, not its residue mod 4)
    lo_w, hi_w = (-(1 << (bits - 1)), (1 << (bits - 1)) - 1) if any_range else (-(1 << (bits - 2)), (1 << (bits - 2)) - 1)
    if lo_hi is None:
        addr = np.arange(A_)
        lo, hi = addr & ((1 << low) - 1), addr >> low
    else:                                              # rows priced at other addresses (deal(): row-address pairs)
        lo, hi = lo_hi
    nlo, nhi = 1 << low, max(int(hi.max()) + 1, max((int(v[1].shape[0]) for v in (codes or {}).values()), default=0))
    nst = 1 << J
    states = np.arange(nst)
    popc = np.array([bin(v).count('1') & 1 for v in range(nst)])
    pw = np.round(theta / h).astype(np.int64) if pinned is not None else None     # a pinned angle's word
    codes = {} if codes is None else dict(codes)
    lowbits = np.zeros((A_, m), dtype=np.int64)
    fixed_to = -np.ones(m, dtype=np.int64)
    damages = []
    for (j, bmasks) in levels:
        batches = sorted(bmasks)
        M2 = 1 << (j + 1)
        cost_b = np.empty((A_, m, 2))
        for b in (0, 1):
            w = nearest_with_low_bits(theta, h, lo_w, hi_w, lowbits + (b << j), M2)
            cost_b[..., b] = s * (theta - h * w) ** 2
        if pinned is not None:
            pb = (pw >> j) & 1
            for b in (0, 1):
                cost_b[..., b] = np.where(pinned, np.where(pb == b, 0.0, BIG), cost_b[..., b])
        cz = np.zeros((A_, K, nst))
        for k in range(K):
            for sl in range(J):
                cz[:, k, :] += cost_b[:, k * J + sl, :][:, (states >> sl) & 1]
        rel = {(k, mm): codes.get((j, k, mm), (np.zeros(nlo, dtype=bool), np.zeros(nhi, dtype=bool))) for k in batches for mm in bmasks[k]}
        zseq = np.zeros((A_, K), dtype=np.int64)

        def allowed(k):
            ok = np.ones((A_, nst), dtype=bool)
            for mm in bmasks.get(k, []):
                g, hh = rel[(k, mm)]
                c = (g[lo] ^ hh[hi]).astype(np.int64)
                ok &= popc[states & mm][None, :] == c[:, None]
            return ok

        def assign():
            dp = cz[:, 0, :].copy()
            back = []
            for k in range(1, K):
                if k in bmasks:
                    okk = allowed(k)
                    best = np.full((A_, nst), np.inf)
                    arg = np.zeros((A_, nst), dtype=np.int64)
                    for y in range(nst):
                        cand = np.where(okk[:, y][:, None], dp[:, states ^ y], np.inf)
                        better = cand < best
                        best = np.where(better, cand, best)
                        arg = np.where(better, states[None, :] ^ y, arg)
                    back.append(arg)
                    dp = best + cz[:, k, :]
                else:
                    pz = np.argmin(dp, axis=1)
                    back.append(np.repeat(pz[:, None], nst, axis=1))
                    dp = dp[np.arange(A_), pz][:, None] + cz[:, k, :]
            z = np.argmin(dp, axis=1)
            tot = dp[np.arange(A_), z].sum()
            zseq[:, K - 1] = z
            for k in range(K - 1, 0, -1):
                z = back[k - 1][np.arange(A_), z]
                zseq[:, k - 1] = z
            return tot

        def refit():
            ar = np.arange(A_)
            for (k, mm) in rel:
                y = zseq[:, k] ^ zseq[:, k - 1]
                t = popc[y & mm].astype(bool)
                fl = np.full(A_, np.inf)
                for sl in range(J):
                    if (mm >> sl) & 1:
                        for col, zz in ((k * J + sl, zseq[:, k]), ((k - 1) * J + sl, zseq[:, k - 1])):
                            b = (zz >> sl) & 1
                            fl = np.minimum(fl, np.abs(cost_b[ar, col, 1 - b] - cost_b[ar, col, b]))
                rel[(k, mm)] = weighted_separable(t, np.minimum(fl, 1e3) + 1e-18, lo, hi, nlo, nhi, rel[(k, mm)])

        if not any((j, k, mm) in codes for (k, mm) in rel):   # a fresh level: every word at its own cheapest bit, the codes fitted to that
            for k in range(K):
                zseq[:, k] = np.argmin(cz[:, k, :], axis=1)
            refit()
        best = None
        for it in range(iters):
            tot = assign()
            if best is not None and tot >= best[0] * (1 - 1e-6):
                break
            best = (tot, zseq.copy(), {kk: (v[0].copy(), v[1].copy()) for kk, v in rel.items()})
            refit()
        tot, zseq, rel = best
        for kk, v in rel.items():
            codes[(j, kk[0], kk[1])] = v
        related = sorted({(k - 1) * J + sl for k in batches for sl in range(J)} | {k * J + sl for k in batches for sl in range(J)})
        for k in range(K):
            for sl in range(J):
                lowbits[:, k * J + sl] |= ((zseq[:, k] >> sl) & 1) << j
        for col in related:
            fixed_to[col] = max(fixed_to[col], j)
        Mcol = np.where(fixed_to >= 0, 1 << (fixed_to + 1), 1)
        w = nearest_with_low_bits(theta, h, lo_w, hi_w, np.where(fixed_to >= 0, np.mod(lowbits, Mcol[None, :]), 0), Mcol[None, :])
        damages.append((j, len(rel), len(batches), s * (theta - h * w) ** 2))
        if log:
            log(j, len(rel), len(batches), damages[-1][3])
    Mcol = np.where(fixed_to >= 0, 1 << (fixed_to + 1), 1)
    res = np.where(fixed_to[None, :] >= 0, np.mod(lowbits, Mcol[None, :]), -1)
    mod = np.repeat(Mcol[None, :], A_, axis=0)
    return res, mod, codes, damages


def deal(theta, s, levels, J, low, bits, R, B, rounds=8, any_range=False, log=None):
    """Codes and the order of each group's rows over its addresses, together. The rows of group r may sit at the
    group's addresses N + rB .. N + rB + B - 1 in any order (error_2 does not see the order; the codes do, through
    the address). Each round: choose() at the present order, then per group a linear assignment of rows to
    addresses on what a row would cost at an address under every level's codes (choose() itself on all
    row-address pairs, codes fixed); the next round's choose() starts from the codes.
    The public tool deals rows round-robin by strength over the 16-address blocks (chem_cd7_round.py,
    deal_order; read as text) for the same reason; this solves the placement instead.
    Returns order (R*B,), order[i] = the original two-body row placed at position i, and choose()'s outputs."""
    from scipy.optimize import linear_sum_assignment
    A_, m = theta.shape
    K = m // J
    h = math.pi / (1 << (bits - 1))
    lo_w, hi_w = (-(1 << (bits - 1)), (1 << (bits - 1)) - 1) if any_range else (-(1 << (bits - 2)), (1 << (bits - 2)) - 1)
    addr = np.arange(A_)
    lo, hi = addr & ((1 << low) - 1), addr >> low
    order = np.arange(R * B)
    th, ss = theta.copy(), s.copy()
    codes, best = None, None
    for rd_ in range(rounds):
        th[N:], ss[N:] = theta[N + order], s[N + order]
        res, mod, codes, dmg = choose(th, ss, levels, J, low, bits, codes=codes, any_range=any_range)
        tot = float(dmg[-1][3][N:].sum())
        if log:
            log(rd_, tot)
        if best is not None and tot >= best[0] * (1 - 1e-6):
            break
        best = (tot, order.copy(), res, mod, {k_: (v[0].copy(), v[1].copy()) for k_, v in codes.items()}, dmg)
        new = order.copy()
        for r in range(R):
            pos = np.arange(r * B, (r + 1) * B)                       # positions of group r (address N + pos)
            rows = order[pos]
            # every row of the group at every address of the group, priced by the dynamic program at these codes
            pr = np.repeat(N + rows, B)                                # pair (b, a): row rows[b] at address N + pos[a]
            pa = np.tile(N + pos, B)
            _, _, _, dm = choose(theta[pr], s[pr], levels, J, low, bits, codes=codes, iters=1, any_range=any_range,
                                 lo_hi=(pa & ((1 << low) - 1), pa >> low))
            C = dm[-1][3].sum(axis=1).reshape(B, B)
            ri, ai = linear_sum_assignment(C)
            new[pos[ai]] = rows[ri]
        order = new
    tot, order, res, mod, codes, dmg = best
    return order, res, mod, codes, dmg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('out')
    ap.add_argument('--level', action='append', required=True, help='j:MASKS:BATCHES (MASKS: I or comma list of J-char bit strings)')
    ap.add_argument('--J', type=int, default=5)
    ap.add_argument('--low', type=int, default=4)
    ap.add_argument('--bits', type=int, default=7)
    ap.add_argument('--tree')
    ap.add_argument('--iters', type=int, default=20)
    ap.add_argument('--onebody', help='candidate dir or onebody.py table: the one-body rows (addresses 0-75) get costs from its h1prime '
                    '(stage-A offsets of onebody.py; rows = eigenvectors, s = 4 lambda_j^2 m); without it they cost nothing')
    ap.add_argument('--deal', type=int, default=0, help='rounds of dealing (the order of each group\'s rows over its addresses, '
                    'solved with the codes); writes the reordered table to --out-table')
    ap.add_argument('--out-table', help='with --deal: the reordered checkpoint (V, W) the rounding must start from')
    ap.add_argument('--onebody-weight', type=float, default=6.0, help='a one-body cost counts this many times a two-body one: the rows '
                    'keep about 2%% of their first-order damage after repair, the two-body words about 0.3%% (dfthcsos3, inbox 16:49)')
    a = ap.parse_args()
    t0 = time.time()
    V, W = F.load_state(a.table)
    W = np.abs(W)
    tree = np.asarray(D.load_candidate(a.tree)['tree'], dtype=np.int64) if a.tree else A.default_tree()
    theta2 = A.encode_signed(V.reshape(-1, N), tree)
    n, m = theta2.shape
    J = a.J
    assert m % J == 0, 'the table must fill its batches'
    h = math.pi / (1 << (a.bits - 1))
    lo_w, hi_w = -(1 << (a.bits - 2)), (1 << (a.bits - 2)) - 1
    s2 = sensitivities(V, W, theta2, tree)
    A_ = N + n
    theta = np.zeros((A_, m))
    theta[N:] = theta2
    s = np.zeros((A_, m))
    s[N:] = s2
    base = (s2 * (theta2 - h * np.clip(np.round(theta2 / h), lo_w, hi_w)) ** 2).sum()
    wob = a.onebody_weight if a.onebody else 1.0
    if a.onebody:
        import torch
        import onebody as OB
        words2, w2, tree2, bits2 = OB.load_two_body(a.onebody)
        ob = OB.OneBody(words2, w2, tree2, bits2)
        Woff = ob.offsets()
        with torch.no_grad():
            ev, E = torch.linalg.eigh(ob.h1p(Woff))
        th1 = A.encode_signed(E.T.numpy(), tree)
        T1, _ = A.tangents(th1, tree)
        s1 = 4.0 * (ev.numpy() ** 2)[:, None] * np.einsum('nip,nip->ni', T1, T1)
        theta[:N], s[:N] = th1, wob * s1
        base1 = (s1 * (th1 - h * np.clip(np.round(th1 / h), lo_w, hi_w)) ** 2).sum()
        print(f'  one-body rows priced from {a.onebody}: nearest-word damage {1e6 * base1:,.0f} mHa^2 of error_1^2 (first order)', flush=True)

    def log(j, nrel, nb, dmg):
        print(f'  level {j}: {nrel} relations in {nb} batches; damage now {1e6 * float(dmg[N:].sum()):,.0f} mHa^2'
              + (f' (one-body rows: {1e6 * float(dmg[:N].sum()) / wob:,.0f} of error_1^2)' if a.onebody else ''), flush=True)
    levels = parse_levels(a.level, J)
    if a.deal:
        R, B, _ = W.shape
        order, res, mod, codes, damages = deal(theta, s, levels, J, a.low, a.bits, R, B, rounds=a.deal,
                                               log=lambda r_, t_: print(f'  dealing round {r_ + 1}: damage {1e6 * t_:,.0f} mHa^2', flush=True))
        Vp = V.reshape(R * B, N)[order].reshape(R, B, N)
        Wp = W.reshape(R * B, -1)[order].reshape(W.shape)
        assert all(set(order[r * B:(r + 1) * B].tolist()) == set(range(r * B, (r + 1) * B)) for r in range(R)), 'rows left their group'
        np.savez(a.out_table, V=Vp, W=Wp, error_2=F.error2(Vp, Wp, D.reference()['M']), init=str(a.table), ops=f'rows dealt by plant_levels.py ({a.out})')
        print(f'  reordered table written to {a.out_table} (error_2 unchanged by construction)', flush=True)
        theta[N:] = theta[N + order]
        s[N:] = s[N + order]
        log_ = None
    else:
        order = np.arange(n)
        res, mod, codes, damages = choose(theta, s, levels, J, a.low, a.bits, iters=a.iters, log=log)
    total_damage = float(damages[-1][3][N:].sum())
    nrel = sum(len(v) for (_, bm) in levels for v in bm.values())
    print(f'RESULT {nrel} relations on {len(levels)} levels; {int((res[N] >= 0).sum())} of {m} columns constrained; first-order nearest-word '
          f'damage {1e6 * total_damage:,.0f} mHa^2 with the codes against {1e6 * base:,.0f} without (x{total_damage / base:.2f}); {time.time() - t0:.0f} s', flush=True)
    np.savez(a.out, res=res[N:], mod=mod[N:], onebody_res=res[:N], onebody_mod=mod[:N], bits=a.bits, J=J, low=a.low,
             levels=np.array(a.level), damage=total_damage, damage_free=base, theta_ob=theta[:N], s_ob=s[:N], order=order,
             **codes_to_arrays(codes))


if __name__ == '__main__':
    main()
