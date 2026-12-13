"""The wire gauge: which half circle each word of a vector lives on, chosen per vector and per word slot.

    .venv/bin/python -I docs/dfthcsos/tools/six_gauge.py <checkpoint.npz | candidate dir> [--bits 6] [--J 6]

Written by the dfthcsos3 lane (6-bit words), Dec 3 2026; uses the table lane's angles.py, fit_gpu.py and
dfthc_ref.py unchanged.

Why. The loader compiler holds bit b-2 xor bit b-1 of the words of a slot (columns j, j+J, j+2J, ...) as one
function of the address, the "wire" (gen/dfthcsos/compile.cc); the table lane rounds with every wire 0 (the
signed range, angles in [-pi/2, pi/2)). The public tables do not: 25% of the public best's words have wire 1.
The wire of a word is the sign of the cosine of its angle, and that sign is a gauge: for any choice of the 75
cosine signs of a vector there is one choice of sine signs that decodes to the same vector up to its sign
(lane-dfthcsos2.md, "The wires are free functions"; checked here by decoding). The four angles that share
|cos| and |sin| sit at the same distance from the grid (the grid is symmetric under theta -> -theta and
theta -> pi - theta), except at the end of the half circle: a wire-0 word reaches -pi/2 but not +pi/2, a
wire-1 word +pi/2 but not 3pi/2. So the gauge decides nothing but which angles near |theta| = pi/2 can take
their nearest word, and the signed range pays for every such angle whose sine has the wrong sign.

What it does. For every vector and each of the 2^J wire patterns of its J slots it encodes the vector in
that gauge (encode_gauge: the cosine of edge i takes the sign of its slot's wire) and prices nearest-word
rounding with the first-order model of angles.py (s_bi o^2, s_bi = 4 |z_b|^2 m_bi, m_bi the mass entering
the edge: gauge invariant). It prints that damage for the signed range, for the best pattern per vector,
and for any range (every word on its own half circle, which the compiler cannot take), and saves the best
patterns with --out.
"""
import argparse, itertools, math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402
import angles as A  # noqa: E402
import fit_gpu as F  # noqa: E402

N, NP = D.N, D.NP


def encode_gauge(V, tree, neg):
    """theta (n, N-1) with decode(theta) = +-V and cos(theta_i) of the sign -1 where neg[:, i], else +1. At
    cos = 0 the angle is -pi/2 for a positive cosine sign and +pi/2 for a negative one (the words -2^(b-2) and
    2^(b-2), the ends of the two half circles that are inside them). neg=False everywhere is encode_signed."""
    r = np.array(V, dtype=np.float64)
    r /= np.linalg.norm(r, axis=1, keepdims=True)
    theta = np.zeros((r.shape[0], len(tree)))
    for i in range(len(tree) - 1, -1, -1):
        p, c = tree[i]
        rp, rc = r[:, p], r[:, c]
        h = np.hypot(rp, rc)
        sg = np.where(rp > 0, 1.0, np.where(rp < 0, -1.0, 0.0))
        cs = np.where(neg[:, i], -1.0, 1.0)
        zero_p = sg == 0
        # merged parent value: its sign makes cos = rp / merged carry the sign cs
        merged = np.where(zero_p, -cs * rc, cs * sg * h)
        co = np.divide(rp, merged, out=np.zeros_like(rp), where=merged != 0)
        si = np.divide(rc, merged, out=np.zeros_like(rc), where=merged != 0)
        th = np.arctan2(si, co)
        # put the angle on its half circle: [-pi/2, pi/2) for cs = +1, [pi/2, 3pi/2) for cs = -1 (as signed words: wrap past pi)
        th = np.where(cs > 0, np.where(th >= np.pi / 2, th - 2 * np.pi, th), np.where(th < np.pi / 2, th + 2 * np.pi, th))
        theta[:, i] = np.where(merged == 0, 0.0, th)
        r[:, p] = merged
        r[:, c] = 0.0
    return theta


def nearest_on_half(theta, neg, bits):
    """Nearest word on each angle's own half circle; returns the angle of that word and the offset."""
    h = math.pi / (1 << (bits - 1))
    q = 1 << (bits - 2)
    red = theta - np.where(neg, math.pi, 0.0)                 # reduced to [-pi/2, pi/2)
    k = np.clip(np.rint(red / h), -q, q - 1)
    return k * h + np.where(neg, math.pi, 0.0), red - k * h


def sensitivities(V, W, tree):
    """s_bi = 4 |z_b|^2 m_bi (n, N-1), the first-order damage per rad^2 (round_gpu.py's impact)."""
    R, B, C = W.shape
    P = V[:, :, D.ROWS] * V[:, :, D.COLS] * D.PACKW
    X = np.einsum('rbc,rbp->rcp', W, P, optimize=True)
    Z = np.einsum('rbc,rcp->rbp', W, X, optimize=True)
    z2 = np.einsum('rbp,rbp->rb', Z, Z).reshape(-1)
    theta = A.encode_signed(V.reshape(-1, N), tree)
    # the mass entering edge i is |dv/dtheta_i|^2 (rotation of the parent's remaining amplitude)
    T, _ = A.tangents(theta, tree)
    m = np.einsum('nip,nip->ni', T, T)
    return 4.0 * z2[:, None] * m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('--bits', type=int, default=6)
    ap.add_argument('--J', type=int, default=6)
    ap.add_argument('--out')
    a = ap.parse_args()
    M = D.reference()['M']
    V, W = F.load_state(a.table)
    W = np.abs(W)
    R, B, C = W.shape
    tree = A.default_tree()
    Vf = V.reshape(-1, N)
    n = len(Vf)
    S = sensitivities(V, W, tree)
    slot = np.arange(N - 1) % a.J
    pats = np.array(list(itertools.product([False, True], repeat=a.J)))
    dmg = np.zeros((n, len(pats)))
    for t, pat in enumerate(pats):
        neg = np.broadcast_to(pat[slot], (n, N - 1))
        th = encode_gauge(Vf, tree, neg)
        back = A.decode_theta(th, tree)
        dev = np.abs(np.abs(np.einsum('np,np->n', back, Vf / np.linalg.norm(Vf, axis=1, keepdims=True))) - 1).max()
        assert dev < 1e-9, (t, dev)
        _, o = nearest_on_half(th, neg, a.bits)
        dmg[:, t] = (S * o * o).sum(axis=1)
    # any range: every word free to take its nearest word anywhere
    h = math.pi / (1 << (a.bits - 1))
    th_any = A.encode(Vf, tree)
    o_any = th_any - h * np.rint(th_any / h)
    any_d = (S * o_any * o_any).sum(axis=1)
    best = dmg.argmin(axis=1)
    print(f'{a.table}: ({R},{B},{C}), {n} vectors, rounding to {a.bits} bits, J = {a.J} ({len(pats)} wire patterns a vector)')
    print(f'  nearest-word damage, first-order model (mHa^2):  signed range {1e6 * dmg[:, 0].sum():12.1f}   best pattern per vector '
          f'{1e6 * dmg[np.arange(n), best].sum():12.1f}   any range {1e6 * any_d.sum():12.1f}')
    print(f'  vectors whose best pattern is not all zero: {int((best != 0).sum())}; words with wire 1 in the best patterns: '
          f'{float(pats[best][:, slot].mean()):.4f}')
    exc = dmg[:, 0] - dmg[np.arange(n), best]
    top = np.argsort(-exc)[:5]
    print('  largest gains: ' + ', '.join(f'vector {b}: {1e6 * exc[b]:.0f}' for b in top))
    # the angles at the end of the half circle in the signed range
    th0 = encode_gauge(Vf, tree, np.zeros((n, N - 1), dtype=bool))
    edge = th0 > (((1 << (a.bits - 2)) - 0.5) * h)
    print(f'  signed range: {int(edge.sum())} angles beyond the last word but one half step; their damage {1e6 * (S * (th0 - h * ((1 << (a.bits - 2)) - 1)) ** 2)[edge].sum():.1f}')
    if a.out:
        np.savez(a.out, patterns=pats[best], slot=slot, damage=dmg[np.arange(n), best], signed_damage=dmg[:, 0], bits=a.bits, J=a.J)
        print('saved', a.out)


def encode_signed_zeroing(V, tree, bits):
    """encode_signed, except that an angle that would sit past the last word of the signed range by more than
    half a step (theta > (2^(b-2) - 1/2) h, where only the word 2^(b-2) - 1 is near and +pi/2 is not legal) has
    the remainder of its parent zeroed first: the parent's own component and the subtrees of its later
    children, at most sin^2(h/2) of the mass entering the edge (0.24% at 6 bits). With the remainder at zero the
    angle is -pi/2, the lowest legal word, and the vector is the one the word +pi/2 would have given: the
    parent's earlier children and the edge into the parent take the sign change (encode_signed does that on
    its own when rp = 0). Edges are taken last to first, as encode does, so each decision sees the final values
    below it. Returns theta and the number of remainders zeroed."""
    h = math.pi / (1 << (bits - 1))
    top = ((1 << (bits - 2)) - 0.5) * h
    r = np.array(V, dtype=np.float64)
    r /= np.linalg.norm(r, axis=1, keepdims=True)
    theta = np.zeros((r.shape[0], len(tree)))
    zeroed = 0
    for i in range(len(tree) - 1, -1, -1):
        p, c = tree[i]
        rp, rc = r[:, p].copy(), r[:, c]
        sg = np.where(rp > 0, 1.0, np.where(rp < 0, -1.0, 0.0))
        th = np.where(sg == 0, -np.pi / 2, np.arctan(np.divide(rc, rp, out=np.zeros_like(rc), where=sg != 0)))
        beyond = th > top
        zeroed += int(beyond.sum())
        rp[beyond] = 0.0
        sg = np.where(beyond, 0.0, sg)
        h_ = np.hypot(rp, rc)
        theta[:, i] = np.where(sg == 0, -np.pi / 2, np.arctan(np.divide(rc, rp, out=np.zeros_like(rc), where=sg != 0)))
        r[:, p] = np.where(sg == 0, -rc, sg * h_)
        r[:, c] = 0.0
    return theta, zeroed


def prep_main():
    """six_gauge.py prep <checkpoint.npz> <out.npz> [--bits 6]: the checkpoint with every beyond-the-range
    remainder zeroed (encode_signed_zeroing), for round_gpu.py, which then rounds it in the signed range."""
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd')
    ap.add_argument('table')
    ap.add_argument('out')
    ap.add_argument('--bits', type=int, default=6)
    a = ap.parse_args()
    M = D.reference()['M']
    V, W = F.load_state(a.table)
    W = np.abs(W)
    R, B, C = W.shape
    tree = A.default_tree()
    Vf = V.reshape(-1, N)
    S = sensitivities(V, W, tree)
    h = math.pi / (1 << (a.bits - 1))
    q = 1 << (a.bits - 2)
    th0 = A.encode_signed(Vf, tree)
    th1, z = encode_signed_zeroing(Vf, tree, a.bits)
    V1 = A.decode_theta(th1, tree).reshape(R, B, N)

    def dmg(th):
        k = np.clip(np.rint(th / h), -q, q - 1)
        o = th - k * h
        return float((S * o * o).sum())
    th_any = A.encode(Vf, tree)
    o_any = th_any - h * np.rint(th_any / h)
    e0, e1 = F.error2(V, W, M), F.error2(V1, W, M)
    print(f'{a.table}: {z} remainders zeroed at {a.bits} bits; error_2 {1e3 * e0:.4f} -> {1e3 * e1:.4f} mHa (same weights); '
          f'nearest-word damage (first-order, mHa^2): signed {1e6 * dmg(th0):.1f}, after zeroing {1e6 * dmg(th1):.1f}, any range '
          f'{1e6 * float((S * o_any * o_any).sum()):.1f}; angles still beyond: {int((th1 > (q - 0.5) * h).sum())}')
    np.savez(a.out, V=V1, W=W, error_2=e1, init=str(a.table), ops=f'zeroed {z} remainders at {a.bits} bits (six_gauge.py prep)')
    print('saved', a.out)


def convert_main():
    """six_gauge.py convert <rounded.npz> <out.npz>: an integer table in any range (round_gpu.py --any-range) as the same
    vectors in the signed range, exactly. Every word w has the same |cos| and |sin| as -w, 2^(b-1) - w and 2^(b-1) + w,
    all on the grid, and the cosine signs of a vector are a gauge (the sine signs follow); the one word the signed
    range lacks, +pi/2, sits where the parent's remainder is exactly zero, and there encode_signed gives -pi/2 with
    the edge into the parent and its earlier children taking the sign. So the re-encoded angles are grid points: the
    words change, the vectors do not (up to each vector's sign), error_2 is the same, and every wire is 0.
    Parities (residues mod 2) are kept, since 2^(b-1) is even; residues mod 4 and more are not (w -> -w)."""
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd')
    ap.add_argument('table')
    ap.add_argument('out')
    a = ap.parse_args()
    M = D.reference()['M']
    z = np.load(a.table, allow_pickle=False)
    words, W, tree, bits = np.asarray(z['words']), np.asarray(z['W']), np.asarray(z['tree'], dtype=np.int64), int(z['bits'])
    h = math.pi / (1 << (bits - 1))
    V = A.decode_theta(A.from_words(words, bits), tree)
    th, zeroed = encode_signed_zeroing(V, tree, bits)
    k = np.rint(th / h)
    off = np.abs(th / h - k).max()
    V2 = A.decode_theta(k * h, tree)
    dev = np.abs(1.0 - np.abs(np.einsum('np,np->n', V, V2))).max()
    if off > 1e-9 or dev > 1e-12:
        raise SystemExit(f'not exact: largest distance from the grid {off:.2e}, largest vector change {dev:.2e}')
    full = 1 << bits
    sw0 = np.where(words >= full // 2, words - full, words)
    k = k.astype(np.int64)
    # an angle with no mass entering it may hold any word: it keeps its old one (in range) or that word's parity
    T, _ = A.tangents(k * h, tree)
    dead = np.einsum('nip,nip->ni', T, T) < 1e-20
    keep = np.where((sw0 >= -full // 4) & (sw0 < full // 4), sw0, np.remainder(sw0, 2))
    k = np.where(dead, keep, k)
    w2 = k % full
    par = int((np.remainder(sw0, 2) != np.remainder(k, 2)).sum())
    shape = W.shape if W.ndim == 3 else None
    e0 = e1 = float('nan')
    if shape is not None and V.shape[0] == shape[0] * shape[1]:
        e0 = F.error2(V.reshape(shape[0], shape[1], -1), W, M)
        e1 = F.error2(V2.reshape(shape[0], shape[1], -1), W, M)
    wires = float(np.mean(((w2 >> (bits - 2)) & 1) == ((w2 >> (bits - 1)) & 1)))
    print(f'{a.table}: {np.mean((sw0 < -full // 4) | (sw0 >= full // 4)):.4f} of the words outside the signed range; converted exactly '
          f'(grid {off:.1e}, vectors {dev:.1e}, {zeroed} angles at -pi/2 for +pi/2); error_2 {1e3 * e0:.6f} -> {1e3 * e1:.6f} mHa; '
          f'zero wires on {wires:.4f} of the words; parities changed: {par}')
    out = {k_: z[k_] for k_ in z.files}
    out.update(words=w2, V=V2.reshape(V.shape if shape is None else (shape[0], shape[1], -1)), error_2=e1,
               init=f'{a.table} converted to the signed range (six_gauge.py convert)')
    np.savez(a.out, **out)
    print('saved', a.out)


if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'prep':
    prep_main()
    sys.exit(0)
if __name__ == '__main__' and len(sys.argv) > 1 and sys.argv[1] == 'convert':
    convert_main()
    sys.exit(0)


if __name__ == '__main__':
    main()
