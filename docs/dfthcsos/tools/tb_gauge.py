"""The signed range without a wall: a port of Team ThemBones' re-gauging, for a staged rounding in progress.

    import tb_gauge as G
    NB = G.neighbour_matrix(tree)
    negat, flip_ok = G.negatable(frozen, words, hcol, NB)            # which entries may change sign / cross
    theta, nflip, nneg, nclip = G.regauge(theta, frozen, flip_ok, negat, tree, lo, hi)

    .venv-gpu python -I docs/dfthcsos/tools/tb_gauge.py --selftest     (checks against six_gauge.py convert)

Ported by the dfthcsos3 lane, Dec 3 2026, from Team ThemBones' chem_lens_gauge.py (Apache-2.0; neighbour_matrix,
negatable, regauge), read as text, never run (credits/dfthcsos/src-thembones-generators.md). Angles are in units of pi
here, as theirs (theta / pi; a word is theta * 2^(b-1)).

What it is (theirs). The decode is the same vector (up to its sign) under the exact gauge move at edge t = (p -> c):
theta_t -> theta_t +- 1 (a half turn), and theta -> -theta on the edge into p and on p's earlier children. A free angle
may therefore cross +-1/2 (leave the signed range) during a refit, and at the end of the stage every row is re-gauged
exactly into [lo, hi): edges last to first, each entry negated where an earlier crossing flipped its sign, and a
crossing applied where it left the range. That is allowed where every entry the crossing negates is NEGATABLE: free
(its code residues are chosen again anyway), or frozen in a column with no code above bit 0 (a negation keeps bit 0;
-2^(b-1) is the exception: its negation is itself plus a half turn, so it passes the sign on to its own neighbours,
allowed exactly when that cascade is), and in a column coded above bit 0 only if the caller does not protect it. A free
angle whose crossing is not allowed is clipped to the range. So nothing is held back by a penalty: only what the codes
forbid. With no codes above bit 0 every crossing is allowed and the final re-gauge is six_gauge.py convert's.
"""
import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory


def neighbour_matrix(edges):
    """NB[t, k] = 1 when a crossing at edge t negates edge k: the edge into t's parent and t's earlier siblings."""
    edges = np.asarray(edges, np.int64)
    n = len(edges)
    NB = np.zeros((n, n), np.int32)
    for t, (p, _) in enumerate(edges):
        for k, (pp, qq) in enumerate(edges):
            if qq == p or (pp == p and k < t):
                NB[t, k] = 1
    return NB


def negatable(frozen, wv, hcol, NB, protected=None, cascade=True, half=64):
    """(negat, flip_ok), both (rows, ncol): which entries may change sign, and which crossings are allowed.
    frozen, wv: frozen mask and frozen signed words (-half .. half-1); hcol (ncol,): columns coded above bit 0;
    protected: frozen entries of such columns whose word must not change (their rule 'slack' or 'strict'; default:
    every frozen entry of a column coded above bit 0, unless the word is 0). A frozen -half is negatable exactly when
    its own crossing is allowed (cascade: the least fixed point)."""
    edge = frozen & (wv == -half)
    if protected is None:
        protected = frozen & (wv != 0)
    negat = ~edge & ~(protected & hcol[None, :] & ~edge)
    if cascade:
        for _ in range(NB.shape[0] + 1):
            flip_ok = ((~negat).astype(np.int32) @ NB.T) == 0
            new = np.where(edge, flip_ok, negat)
            if np.array_equal(new, negat):
                break
            negat = new
    flip_ok = ((~negat).astype(np.int32) @ NB.T) == 0
    return negat, flip_ok


def regauge(th, frozen, flip_ok, negat, edges, lo, hi):
    """Every row re-gauged exactly into [lo, hi) (units of pi). Free entries whose crossing is allowed take a half
    turn where they leave the range, and the entries it negates change sign; free entries whose crossing is not
    allowed are clipped; frozen entries only change sign, where `negat` allows. Returns (angles, crossings, frozen
    entries negated, clipped entries)."""
    edges = np.asarray(edges, np.int64)
    out = np.where(frozen, th, np.mod(th + 1.0, 2.0) - 1.0)
    free = ~frozen
    sign = np.ones((th.shape[0], edges.shape[0] + 1), np.int8)
    nflip = nneg = nclip = 0
    for k in range(edges.shape[0] - 1, -1, -1):
        p, q = edges[k]
        neg = sign[:, p] != sign[:, q]
        assert not np.any(neg & ~negat[:, k]), 'a protected entry would be negated'
        a = np.where(neg, -out[:, k], out[:, k])
        nneg += int(np.sum(neg & frozen[:, k]))
        oor = (a >= hi) | (a < lo)
        fl = oor & flip_ok[:, k]
        a = np.where(fl, np.where(a >= hi, a - 1.0, a + 1.0), a)
        cl = oor & free[:, k] & ~flip_ok[:, k]
        a = np.where(cl, np.clip(a, lo, hi - 1e-9), a)
        assert not np.any(oor & frozen[:, k] & ~flip_ok[:, k]), 'a frozen entry left the signed range'
        out[:, k] = a
        nflip += int(fl.sum())
        nclip += int(cl.sum())
        sign[fl, p] *= -1
        sign[:, q] = 1
    return out, nflip, nneg, nclip


def selftest():
    """Any-range words of a rounded table, everything frozen, no code above bit 0: the re-gauge must give the same
    vectors in the signed range (six_gauge.py convert's result)."""
    import math
    import angles as A
    import dfthc_ref as D
    rng = np.random.default_rng(0)
    tree = A.default_tree()
    bits = 7
    half = 1 << (bits - 1)
    w = rng.integers(-half, half, size=(500, 75))
    th = w / half
    V = D.dm.reconstruct_u_vectors(th, tree)
    frozen = np.ones(th.shape, bool)
    NB = neighbour_matrix(tree)
    negat, flip_ok = negatable(frozen, w, np.zeros(75, bool), NB, half=half)
    early = 0.5 / half
    out, nflip, nneg, nclip = regauge(th, frozen, flip_ok, negat, tree, -0.5 - early, 0.5 - early)
    V2 = D.dm.reconstruct_u_vectors(out, tree)
    dev = np.abs(1.0 - np.abs(np.einsum('np,np->n', V, V2))).max()
    k = np.rint(out * half)
    grid = np.abs(out * half - k).max()
    print(f'selftest: 500 random any-range rows, {nflip} crossings, {nneg} frozen negations, {nclip} clips; vectors equal to '
          f'{dev:.1e}; on the grid to {grid:.1e}; words in [{int(k.min())}, {int(k.max())}]; parities kept: '
          f'{bool((np.remainder(k.astype(np.int64), 2) == np.remainder(w, 2)).all())}')
    assert dev < 1e-12 and grid < 1e-9 and k.min() >= -half // 2 and k.max() <= half // 2 - 1


if __name__ == '__main__':
    if '--selftest' in sys.argv:
        selftest()
