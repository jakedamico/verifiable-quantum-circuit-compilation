"""The 76 one-body rows rounded under the bit-0 code in its coset form: a port of Team ThemBones' one-body rounding.

    T=1 runs/dfthcsos/fits/cpu.sh NAME 2 docs/dfthcsos/tools/tb_onebody.py <table> [--cols 15-74] [--uncoded]
        [--iters 300] [--sweeps 40] [--eig-order] [--pin76] [--out rows.npz]

Ported by the dfthcsos3 lane, Dec 3 2026, from Team ThemBones' chem_cd7_obcoset.py (Apache-2.0; with what it rests on:
r49_chem_free_obround.py, r48_chem_q7c_onebody.py, and shared_coset_bits / _shared_checks of chem_cd7_round.py), read
as text, never run (credits/dfthcsos/src-thembones-generators.md). The integrator's instruction (Dec 3, 20:30): port
their rounding faithfully before inventing more; the table lane ports the two-body side. What is theirs and what is
changed is said below; the numerics are ours (dfthc_ref.py, the verifier's reference, unchanged).

What it does (theirs):
  * h1' = h1_thc - (eta/2) S + beta_1 I - sum_rb (sum_c W_rc w_rbc) u_rb u_rb^T from the table's two-body rows and
    offsets; its eigenvectors, encoded on the table's tree in the signed gauge (their angles_and_mass), are the start;
    rows matched to the table's own one-body rows (or in eigenvalue order with --eig-order);
  * heavy5 placement: the 25 rows of largest |lambda| go to the low addresses 0, 1, 2, 4, 8 of the five 16-row blocks
    (affinely independent: the code can give each its own parity), the rest by |lambda| block by block;
  * staged rounding over their 26 cumulative shares (STAGES), the largest impact lambda^2 x mass x offset^2 first, an
    L-BFGS-B refit of the free angles on error_1^2 at fixed assignment after every stage (exact gradient);
  * the code (columns --cols, default 15-74: batches 3-14 at J = 5): per 16-row block and slot (column mod 5), every
    coded column's bit 0 over the block's 16 rows lies in ONE coset of RM(1,4) (the same syndrome under the 11 checks
    of degree <= 2 in the four low address bits), so the XOR of two coded columns of a slot is affine in the low
    address on every block. At every stage the parities of the words frozen in it come from the exact weighted
    decoder (shared_coset_bits, code 11): per (block, slot) the cheapest common syndrome given the words already
    frozen (priced 0 at their own parity and prohibitively at the other) and the free words (weights lambda^2 x mass,
    penalties from the present angles);
  * polish: exact coordinate descent on error_1 with the rows re-paired to eigenvalues by |overlap| after every sweep
    (the verifier's rule), moves of +-1 on uncoded columns and +-2 on coded ones (parity kept).
Changed: --pin76 puts the two-body rows 76-79 (block 4, low addresses 12-15) into the decoder as frozen pseudo-rows
with their own bits (their chem_cd7_oblay.py rule (1)); without it they are left out, as in their test mode. The
output is checked by dfthc_ref.official_metrics when the table's words are at hand.
"""
import argparse, math, pathlib, sys, time
import numpy as np
from scipy.optimize import linear_sum_assignment, minimize
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402

N = D.N
# their 26 cumulative frozen shares (r48_chem_q7c_onebody.STAGES)
STAGES = (0.005, 0.01, 0.02, 0.035, 0.05, 0.075, 0.1, 0.14, 0.18, 0.23, 0.28, 0.34, 0.4, 0.46, 0.52, 0.58, 0.64, 0.7,
          0.76, 0.82, 0.87, 0.91, 0.94, 0.97, 0.99, 1.0)
# all 32 codewords of RM(1,4) over the 16 low addresses: a0 xor (a . l)
CW = np.array([[(a0 ^ (bin(a & l).count('1') & 1)) for l in range(16)] for a0 in (0, 1) for a in range(16)], np.int64)


def decode_pi(th, edges):
    """Unit rows from angles in units of pi (the verifier's Givens convention)."""
    return D.dm.reconstruct_u_vectors(np.asarray(th, np.float64), edges)


def angles_and_mass(vectors, edges):
    """Signed-gauge angles in units of pi and the squared amplitude entering every rotation (their convention: at a
    zero parent the angle is -1/2 when the child is positive, +1/2 otherwise)."""
    a = np.array(vectors, dtype=np.float64)
    a /= np.linalg.norm(a, axis=1, keepdims=True)
    theta = np.zeros((len(a), len(edges)))
    mass = np.zeros((len(a), len(edges)))
    for t in range(len(edges) - 1, -1, -1):
        p, q = edges[t]
        s = np.where(a[:, p] > 0, 1.0, np.where(a[:, p] < 0, -1.0, np.where(a[:, q] > 0, -1.0, 1.0)))
        theta[:, t] = np.arctan2(s * a[:, q], s * a[:, p])
        h = np.hypot(a[:, p], a[:, q])
        mass[:, t] = h * h
        a[:, p] = s * h
        a[:, q] = 0.0
    return theta / np.pi, mass


def decode_jac(th, edges):
    """V (rows, N) and J (rows, ncol, N) = dV / d(theta / pi), by carrying one extra row per angle."""
    rows, ncol = th.shape
    ang = np.pi * th
    c, s = np.cos(ang), np.sin(ang)
    v = np.zeros((rows * (ncol + 1), ncol + 1))
    v[:, 0] = 1.0
    first = np.arange(rows) * (ncol + 1)
    for t, (p, q) in enumerate(edges):
        a = v[:, p].copy()
        v[:, p] = np.repeat(c[:, t], ncol + 1) * a
        v[:, q] = np.repeat(s[:, t], ncol + 1) * a
        i = first + t
        v[i] = 0.0
        v[i, p] = -s[:, t] * a[i]
        v[i, q] = c[:, t] * a[i]
    v = v.reshape(rows, ncol + 1, ncol + 1)
    return v[:, ncol], np.pi * v[:, :ncol]


def error1(V, H):
    """The verifier's error_1: rows paired one to one with exact eigenvectors of H by |overlap|."""
    lam, vec = np.linalg.eigh(H)
    rows, cols = linear_sum_assignment(-np.abs(V @ vec))
    perm = np.empty(len(lam), np.int64)
    perm[rows] = cols
    Dm = (V.T * lam[perm]) @ V - H
    return float(np.linalg.norm(Dm)), perm, Dm, lam


def near_par(x, p):
    return 2.0 * np.round((x - p) / 2.0) + p


def shared_checks_11():
    """The 11 parity checks of RM(1,4) (monomials of degree <= 2 of the four low address bits)."""
    p = np.arange(16)
    b = [(p >> i) & 1 for i in range(4)]
    return np.stack([np.ones(16, np.int64)] + b + [b[i] & b[j] for i in range(4) for j in range(i + 1, 4)])


def shared_coset_bits(t0, t1, cols):
    """Cheapest bits of the columns `cols` on every block with every column's syndrome equal to its slot group's (cols
    mod 5) common one: a dynamic program over the 16 positions per column for every syndrome, then the best common
    syndrome per block and slot, then the backtrack. t0, t1 (blocks, 16, ncols) prices of bit 0 and bit 1."""
    Hc = shared_checks_11()
    r = Hc.shape[0]
    S = 1 << r
    hm = (Hc * (1 << np.arange(r))[:, None]).sum(axis=0)
    nb, _, nc = t0.shape
    V = np.full((nb, nc, S), np.inf)
    V[:, :, 0] = 0.0
    choice = np.zeros((16, nb, nc, S), np.int8)
    for i in range(16):
        perm = np.arange(S) ^ int(hm[i])
        a0 = V + t0[:, i, :][:, :, None]
        a1 = V[:, :, perm] + t1[:, i, :][:, :, None]
        choice[i] = a1 < a0
        V = np.minimum(a0, a1)
    target = np.zeros((nb, nc), np.int64)
    for j in range(5):
        g = np.flatnonzero(np.asarray(cols) % 5 == j)
        if len(g):
            target[:, g] = V[:, g, :].sum(axis=1).argmin(axis=1)[:, None]
    out = np.zeros((nb, 16, nc), np.int64)
    s = target.copy()
    ib, ic = np.meshgrid(np.arange(nb), np.arange(nc), indexing='ij')
    for i in range(15, -1, -1):
        bit = choice[i][ib, ic, s].astype(np.int64)
        out[:, i, :] = bit
        s = np.where(bit == 1, s ^ int(hm[i]), s)
    assert not s.any()
    return out


def coset_targets(xs, wgt, frozen, val, coded, nrow, extra=None):
    """The decoder's bits (nrow, ncol) on the coded columns (others 0) and, with extra = (bits (4, ncol)) of the
    two-body rows 76-79, those rows' bits as the decoder sees them (pinned: their price is prohibitive)."""
    cols = np.array(sorted(coded), np.int64)
    t0 = np.zeros((5, 16, len(cols)))
    t1 = np.zeros((5, 16, len(cols)))
    x = xs[:, cols]
    c = wgt[:, cols]
    p0 = c * (near_par(x, 0) - x) ** 2
    p1 = c * (near_par(x, 1) - x) ** 2
    big = max(1e4 * max(float(p0.max()), float(p1.max()), 1e-30) + 1.0, 1e7)
    fb = val[:, cols] & 1
    fz = frozen[:, cols]
    p0 = np.where(fz, np.where(fb == 0, 0.0, big), p0)
    p1 = np.where(fz, np.where(fb == 1, 0.0, big), p1)
    rows = np.arange(nrow)
    t0[rows // 16, rows % 16] = p0
    t1[rows // 16, rows % 16] = p1
    if extra is not None:
        for i in range(4):
            t0[4, 12 + i] = np.where(extra[i, cols] == 0, 0.0, big)
            t1[4, 12 + i] = np.where(extra[i, cols] == 1, 0.0, big)
    bits = shared_coset_bits(t0, t1, cols)
    out = np.zeros(xs.shape, np.int64)
    out[:, cols] = bits[rows // 16, rows % 16]
    return out, (bits[4, 12:16] if extra is not None else None)


def progressive(th0, edges, lam_at, H, scale, iters, coded, extra=None, fixed=None):
    """Staged rounding of the rows (their progressive_cosetdp without the wires): returns the words and counts.
    fixed (nrow, ncol) int: a parity every word must take (-1: free), in place of the coset code (dfthcsos3)."""
    theta = th0.copy()
    frozen = np.zeros(theta.shape, bool)
    qv = np.zeros(theta.shape)
    val = np.zeros(theta.shape, np.int64)
    lam2 = lam_at[:, None] ** 2
    nrow = theta.shape[0]
    cmask = np.zeros(theta.shape[1], bool)
    cmask[sorted(coded)] = True
    nforced = nmoved = 0

    def fun(x, mask, base):
        t = base.copy()
        t[mask] = x
        V, J = decode_jac(t, edges)
        Dm = (V.T * lam_at) @ V - H
        gV = 4.0 * lam_at[:, None] * (V @ Dm)
        return float(np.sum(Dm * Dm)), np.einsum('jn,jkn->jk', gV, J)[mask]

    for frac in STAGES:
        need = int(round(frac * theta.size)) - int(frozen.sum())
        if need > 0:
            now = np.where(frozen, qv, theta)
            mass = angles_and_mass(decode_pi(now, edges), edges)[1]
            q = np.round(now * scale) / scale
            impact = lam2 * mass * (q - now) ** 2
            impact[frozen] = -np.inf
            pick = np.argsort(-impact, axis=None)[:need]
            xs = now * scale
            tb = coset_targets(xs, lam2 * mass + 1e-30, frozen, val, coded, nrow, extra)[0] if coded else None
            for fl in pick:
                j, t = divmod(int(fl), theta.shape[1])
                z = np.round(xs[j, t])
                if fixed is not None:
                    if fixed[j, t] >= 0:
                        z2 = near_par(xs[j, t], int(fixed[j, t]))
                        nforced += 1
                        nmoved += int(z2 != z)
                        z = z2
                elif cmask[t]:
                    z2 = near_par(xs[j, t], int(tb[j, t]))
                    nforced += 1
                    nmoved += int(z2 != z)
                    z = z2
                frozen[j, t] = True
                qv[j, t] = z / scale
                val[j, t] = int(z)
        free = ~frozen
        if free.any():
            base = np.where(frozen, qv, theta)
            r = minimize(fun, theta[free], args=(free, base), jac=True, method='L-BFGS-B',
                         options={'maxiter': iters, 'maxcor': 20, 'ftol': 1e-14, 'gtol': 1e-10})
            theta = base.copy()
            theta[free] = r.x
        else:
            theta = qv.copy()
    return np.round(qv * scale).astype(np.int64), nforced, nmoved


def polish(wq, edges, H, brot, sweeps, coded, inner=25, fixed=None):
    """Exact coordinate descent on error_1 (rows re-paired every sweep), +-2 on coded columns (or on the words
    with a fixed parity), +-1 elsewhere."""
    scale, mod = float(1 << (brot - 1)), 1 << brot
    ncol = wq.shape[1]
    wq = np.mod(np.array(wq, np.int64), mod)
    V = decode_pi(wq / scale, edges)
    e1, perm, Dm, lam = error1(V, H)
    ar = np.arange(ncol)
    step = np.array([2 if t in coded else 1 for t in range(ncol)], np.int64)
    step = np.where(fixed >= 0, 2, 1) if fixed is not None else np.tile(step, (N, 1))
    for _ in range(sweeps):
        moved = 0
        for j in range(N):
            lj = lam[perm[j]]
            base = Dm - lj * np.outer(V[j], V[j])
            for _ in range(inner):
                v0 = V[j]
                cand = np.repeat(wq[j][None, :], 2 * ncol, axis=0)
                cand[ar, ar] += step[j]
                cand[ncol + ar, ar] -= step[j]
                cand = np.mod(cand, mod)
                Vc = decode_pi(cand / scale, edges)
                val = 2 * lj * np.einsum('ip,pq,iq->i', Vc, base, Vc) + lj * lj * np.sum(Vc * Vc, axis=1) ** 2
                cur = 2 * lj * float(v0 @ base @ v0) + lj * lj * float(v0 @ v0) ** 2
                i = int(np.argmin(val))
                if val[i] >= cur - 1e-13:
                    break
                wq[j] = cand[i]
                V[j] = Vc[i]
                moved += 1
            Dm = base + lj * np.outer(V[j], V[j])
        e_prev = e1
        e1, perm, Dm, lam = error1(V, H)
        if not moved or e_prev - e1 < 1e-7 * e1:
            break
    return wq, e1


def coset_violations(wq, coded, b76=None):
    """(block, coded column pair) whose bit-0 XOR is not affine in the low address (with rows 76-79 on block 4)."""
    bad = 0
    cols = sorted(coded)
    for blk in range(5):
        rows = np.arange(16 * blk, min(16 * blk + 16, wq.shape[0]))
        for t in cols:
            if t + 5 in coded:
                bits = (wq[rows, t] ^ wq[rows, t + 5]) & 1
                if blk == 4 and b76 is not None:
                    ci, ci5 = cols.index(t), cols.index(t + 5)
                    bits = np.concatenate([bits, (b76[:, ci] ^ b76[:, ci5]) & 1])
                if not (CW[:, :len(bits)] == bits[None, :]).all(axis=1).any():
                    bad += 1
    return bad


def heavy5(lam_at):
    rank = np.argsort(-np.abs(lam_at), kind='stable')
    ind = [16 * b_ + l_ for l_ in (0, 1, 2, 4, 8) for b_ in range(5)]
    rest = sorted((a_ for a_ in range(N) if a_ not in ind), key=lambda a_: (a_ % 16, a_ // 16))
    row_at = np.empty(N, np.int64)
    row_at[np.array(ind + rest)] = rank
    return row_at


def load_table(path):
    """words (76 + R*B, 75) or None, w (R, B, C), W (R, C), tree, bits from a candidate directory or an npz with
    (words | angle_words), w | W (weights), Wid | H2_I, tree | tree_edges, bits."""
    p = pathlib.Path(path)
    if p.is_dir():
        c = D.load_candidate(p)
        words = c['words']
        return words, c['w'], c['W'], np.asarray(c['tree'], np.int64), int(words.max()).bit_length()
    z = np.load(p, allow_pickle=False)
    words = z['words'] if 'words' in z.files else z['angle_words']
    w = z['w'] if 'w' in z.files else z['W']
    W = z['Wid'] if 'Wid' in z.files else (z['H2_I'] - w.sum(axis=1))
    tree = z['tree'] if 'tree' in z.files else z['tree_edges']
    return words, w, W, np.asarray(tree, np.int64), int(z['bits']) if 'bits' in z.files else 7


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('--cols', default='15-74')
    ap.add_argument('--uncoded', action='store_true')
    ap.add_argument('--iters', type=int, default=300)
    ap.add_argument('--sweeps', type=int, default=40)
    ap.add_argument('--eig-order', action='store_true')
    ap.add_argument('--pin76', action='store_true')
    ap.add_argument('--row-bits', type=int, help='round the rows at this width instead of the table\'s (a feasibility probe: '
                    'no official metrics, a table has one width)')
    ap.add_argument('--residues', help='codes npz (onebody_res (76, 75), mod 2): every row word keeps that parity '
                    '(-1 free) instead of the coset code; the rows sit where the codes put them (no heavy5)')
    ap.add_argument('--row-perm', help='with --residues: npz whose perm (76,) gives the eigenvector at each row address '
                    '(six_rows.py --costs-out writes it with the row costs)')
    ap.add_argument('--out')
    a = ap.parse_args()
    t0 = time.time()
    words, w, W, edges, bits = load_table(a.table)
    words = np.mod(np.asarray(words, np.int64), 1 << bits)
    scale = float(1 << (bits - 1))
    R, B, C = w.shape
    ref = D.reference()
    allv = decode_pi(words / scale, edges)
    allv /= np.linalg.norm(allv, axis=1, keepdims=True)
    u = allv[N:].reshape(R, B, N)
    k = np.einsum('rc,rbc->rb', W, w)
    H = (np.asarray(ref['h1_thc']) - 0.5 * ref['electrons'] * ref['S'] + ref['beta_1'] * np.eye(N)
         - np.einsum('rb,rbp,rbq->pq', k, u, u, optimize=True))
    e_own, perm, _, _ = error1(allv[:N], H)
    print(f'{a.table}: ({R},{B},{C}) {bits} bits; its own one-body rows error_1 {1e3 * e_own:.4f} mHa  {time.time() - t0:.0f} s', flush=True)
    lam_e, vec = np.linalg.eigh(H)
    if a.eig_order:
        th0, _ = angles_and_mass(vec.T, edges)
        lam_at = lam_e
    else:
        th0, _ = angles_and_mass(vec[:, perm].T, edges)
        lam_at = lam_e[perm]
    fixed = None
    if a.residues:
        zr = np.load(a.residues)
        assert int(np.asarray(zr['mod']).max()) == 2, '--residues: bit-0 codes only'
        fixed = np.asarray(zr['onebody_res'], np.int64)
        if a.row_perm:
            # the eigenvector (ascending order) each row address holds, as the codes' row costs had it
            zp = np.load(a.row_perm)
            rp = np.asarray(zp['row_perm'] if 'row_perm' in zp.files else zp['perm'], np.int64)
            assert rp.shape == (N,), '--row-perm: perm (76,)'
            th0, _ = angles_and_mass(vec[:, rp].T, edges)
            lam_at = lam_e[rp]
        a.uncoded = True
        print(f'  residues: {int((fixed >= 0).sum())} of {fixed.size} row words with a fixed parity', flush=True)
    else:
        row_at = heavy5(lam_at)
        th0, lam_at = th0[row_at], lam_at[row_at]
    lo, hi = (int(v) for v in a.cols.split('-'))
    coded = set() if a.uncoded else set(range(lo, hi + 1))
    extra = None
    if a.pin76 and coded:
        extra = np.mod(words[N:N + 4], 2)
    rb = a.row_bits or bits
    rscale = float(1 << (rb - 1))
    wq, nf, nm = progressive(th0, edges, lam_at, H, rscale, a.iters, coded, extra, fixed)
    e_p = error1(decode_pi(wq / rscale, edges), H)[0]
    wq2, e_f = polish(wq, edges, H, rb, a.sweeps, coded, fixed=fixed)
    if fixed is not None:
        broken = int(((np.mod(wq2, 2) != fixed) & (fixed >= 0)).sum())
        print(f'  fixed parities broken: {broken}', flush=True)
    if rb != bits:
        print(f'RESULT rows at {rb} bits (table {bits}): staged {1e3 * e_p:.4f} mHa, polished {1e3 * e_f:.4f} mHa  {time.time() - t0:.0f} s', flush=True)
        if a.out:
            np.savez(a.out, words1=np.mod(wq2, 1 << rb), words=np.mod(wq2, 1 << rb), tree=edges, bits=rb, error_1=e_f)
        return
    b76 = extra if extra is not None else None
    bad = coset_violations(wq2, coded, b76) if coded else 0
    print(f'  {"uncoded" if not coded else f"coset code on columns {a.cols}"}{", rows 76-79 pinned" if extra is not None else ""}: '
          f'staged {1e3 * e_p:.4f} mHa, polished {1e3 * e_f:.4f} mHa; coded words {nf}, moved off nearest {nm}; '
          f'coset violations {bad}  {time.time() - t0:.0f} s', flush=True)
    full = words.copy()
    full[:N] = np.mod(wq2, 1 << bits)
    m = D.official_metrics(full, edges, w, W, bits)
    print('RESULT official_metrics:', {k_: (round(v, 9) if isinstance(v, float) else v) for k_, v in m.items()},
          f'coset violations {bad}; {time.time() - t0:.0f} s', flush=True)
    if a.out:
        np.savez(a.out, words1=np.mod(wq2, 1 << bits), words=full, w=w, Wid=W, tree=edges, bits=bits, coset_violations=bad,
                 **{k_: v for k_, v in m.items() if isinstance(v, float)})
        print('saved', a.out, flush=True)


if __name__ == '__main__':
    main()
