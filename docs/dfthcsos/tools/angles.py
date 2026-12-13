"""Vectors <-> angle words on the verifier's Givens tree, and what rounding the angles costs.

The verifier decodes a row of angles into a vector by rotating e_0 along the tree's edges in order
(dfthc_math.reconstruct_u_vectors, imported unchanged through dfthc_ref.decode). This file has the inverse
(`encode`), the rounding to b-bit words, and the first-order model of the rounding noise:

    a table with squares x_c = sum_b w_bc pack(v_b v_b^T) represents A = sum_c x_c x_c^T. An error d on
    angle i of vector b changes A by d * (p z^T + z p^T), with p = pack(dv v^T + v dv^T), dv = dv_b/dtheta_i
    and z = sum_c w_bc x_c. For independent errors of variance s2 the expected rise of error_2^2 is

        s2 * S,   S = sum_b sum_i 2 |p_bi|^2 |z_b|^2 + 2 (p_bi . z_b)^2
                    = sum_b [ 4 |z_b|^2 sum_i a_bi^2  +  8 sum_i (dv_bi^T Z_b v_b)^2 ],   Z_b = unpack(z_b),

    where a_bi = |dv_bi| is the amplitude that enters edge i. Rounding to b bits is a uniform error of
    step pi / 2^(b-1): s2 = (pi / 2^(b-1))^2 / 12.

    .venv/bin/python -I docs/dfthcsos/tools/angles.py <candidate dir | checkpoint.npz> [--bits 7]

prints the model's S and checks it against rounding done for real (the continuous vectors rounded to the
grid, error_2 with the same weights), and against random angle errors of the same variance.
"""
import math, pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))   # -I drops the script directory
import dfthc_ref as D  # noqa: E402

N, NP = D.N, D.NP


def default_tree():
    """The tree of the public best (every public (9,127,*) table we hold uses its own; this is Flouro's)."""
    return np.asarray(D.load_candidate(D.ROOT / 'data/public/dfthcsos/a6f864cf6dea')['tree'], dtype=np.int64)


def encode(V, tree):
    """theta (n, N-1) in (-pi, pi] with decode(theta) = V up to each row's sign. Rows of V are normalized."""
    r = np.array(V, dtype=np.float64)
    r /= np.linalg.norm(r, axis=1, keepdims=True)
    theta = np.zeros((r.shape[0], len(tree)))
    for i in range(len(tree) - 1, -1, -1):
        p, c = tree[i]
        theta[:, i] = np.arctan2(r[:, c], r[:, p])
        r[:, p] = np.hypot(r[:, p], r[:, c])
        r[:, c] = 0.0
    return theta


def encode_signed(V, tree):
    """theta (n, N-1) in [-pi/2, pi/2] with decode(theta) = V up to each row's sign: the signed range.
    Words of an angle in [-pi/2, pi/2) have bit 5 = bit 6 at 7 bits (two's complement), which is what
    the loader compiler asks of a table (gen/dfthcsos/compile.cc, "wires"). The merged parent value keeps
    the sign of the parent (r_p' = sign(r_p) hypot(r_p, r_c)), so cos(theta) >= 0 at every edge."""
    r = np.array(V, dtype=np.float64)
    r /= np.linalg.norm(r, axis=1, keepdims=True)
    theta = np.zeros((r.shape[0], len(tree)))
    for i in range(len(tree) - 1, -1, -1):
        p, c = tree[i]
        rp, rc = r[:, p], r[:, c]
        h = np.hypot(rp, rc)
        sg = np.where(rp > 0, 1.0, np.where(rp < 0, -1.0, 0.0))
        zero_p = sg == 0
        theta[:, i] = np.where(zero_p, -np.pi / 2, np.arctan(np.divide(rc, rp, out=np.zeros_like(rc), where=~zero_p)))
        r[:, p] = np.where(zero_p, -rc, sg * h)
        r[:, c] = 0.0
    return theta


def entering_counts(tree):
    """d_k: how many edges of the tree have orbital k's final amplitude in the mass entering them. On these
    trees (a child is zero before its own edge) the mass entering edge i = (p, c) is the sum of v_k^2 over
    p itself and every node created later from p, so the first-order rounding damage of a row is
    (h^2/12) * 4|z|^2 * sum_k d_k v_k^2 (noise_S's first term, exactly)."""
    n = len(tree) + 1
    children = {k: [] for k in range(n)}
    for i, (p, c) in enumerate(tree):
        children[int(p)].append((i, int(c)))

    def subtree(k):
        out = {k}
        for _, c in children[k]:
            out |= subtree(c)
        return out
    full = {k: subtree(k) for k in range(n)}
    d = np.zeros(n)
    for i, (p, c) in enumerate(tree):
        members = {int(p)}
        for j, cc in children[int(p)]:
            if j >= i:
                members |= full[cc]
        for k in members:
            d[k] += 1
    return d


def to_signed_words(theta, bits):
    """Nearest signed-range words, clipped to [-2^(bits-2), 2^(bits-2) - 1], as integers in [0, 2^bits)."""
    lim = 1 << (bits - 2)
    return np.clip(np.rint(theta / np.pi * (1 << (bits - 1))), -lim, lim - 1).astype(np.int64) % (1 << bits)


def decode_theta(theta, tree):
    return D.dm.reconstruct_u_vectors(theta / np.pi, tree)


def to_words(theta, bits):
    return np.rint(theta / np.pi * (1 << (bits - 1))).astype(np.int64) % (1 << bits)


def from_words(words, bits):
    return np.asarray(words, dtype=np.float64) * np.pi / (1 << (bits - 1))


def tangents(theta, tree):
    """dV/dtheta_i for every vector and angle: (n, N-1, N), by the product rule on the decode."""
    n, m = theta.shape
    out = np.zeros((n, m, N))
    vec = np.zeros((n, N))
    vec[:, 0] = 1.0
    for i, (p, c) in enumerate(tree):
        co, si = np.cos(theta[:, i]), np.sin(theta[:, i])
        vp, vc = vec[:, p].copy(), vec[:, c].copy()
        # earlier derivatives rotate like the vector itself
        dp, dc = out[:, :i, p].copy(), out[:, :i, c].copy()
        out[:, :i, p] = co[:, None] * dp - si[:, None] * dc
        out[:, :i, c] = si[:, None] * dp + co[:, None] * dc
        # this angle's own derivative
        out[:, i, p] = -si * vp - co * vc
        out[:, i, c] = co * vp - si * vc
        vec[:, p] = co * vp - si * vc
        vec[:, c] = si * vp + co * vc
    return out, vec


def noise_S(V, W, tree):
    """S of the model above (Ha^2 per rad^2), and its two parts, for V (R,B,N) unit vectors and W (R,B,C)."""
    R, B, C = W.shape
    P = V[:, :, D.ROWS] * V[:, :, D.COLS] * D.PACKW                     # (R, B, NP)
    X = np.einsum('rbc,rbp->rcp', W, P, optimize=True)                  # (R, C, NP)
    Zp = np.einsum('rbc,rcp->rbp', W, X, optimize=True)                 # z_b packed, (R, B, NP)
    z2 = np.einsum('rbp,rbp->rb', Zp, Zp)
    Zm = np.zeros((R, B, N, N))
    Zm[:, :, D.ROWS, D.COLS] = Zp / D.PACKW
    Zm = Zm + np.swapaxes(np.tril(Zm, -1), -1, -2)
    Zv = np.einsum('rbpq,rbq->rbp', Zm, V)                              # Z_b v_b
    theta = encode(V.reshape(-1, N), tree)
    T, _ = tangents(theta, tree)                                        # (n, N-1, N)
    a2 = np.einsum('nip,nip->ni', T, T).reshape(R, B, -1)
    proj = np.einsum('nip,np->ni', T, Zv.reshape(-1, N)).reshape(R, B, -1)
    s1 = 4.0 * float((z2 * a2.sum(axis=2)).sum())
    s2 = 8.0 * float((proj ** 2).sum())
    return s1 + s2, s1, s2


def main():
    import argparse
    import fit_gpu as F
    ap = argparse.ArgumentParser()
    ap.add_argument('table')
    ap.add_argument('--bits', type=int, default=7)
    a = ap.parse_args()
    M = D.reference()['M']
    V, W = F.load_state(a.table)
    W = np.abs(W)
    tree = default_tree()
    R, B, C = W.shape
    e0 = F.error2(V, W, M)
    theta = encode(V.reshape(-1, N), tree)
    back = decode_theta(theta, tree)
    sign = np.sign(np.einsum('np,np->n', back, V.reshape(-1, N)))
    print(f'table {a.table}: shape ({R},{B},{C}), error_2 {1e3 * e0:.4f} mHa; encode/decode round trip: max deviation '
          f'{np.abs(back * sign[:, None] - V.reshape(-1, N)).max():.2e}')
    S, s1, s2 = noise_S(V, W, tree)
    for bits in sorted({a.bits, a.bits + 1, a.bits - 1}):
        var = (np.pi / (1 << (bits - 1))) ** 2 / 12.0
        Vr = decode_theta(from_words(to_words(theta, bits), bits), tree).reshape(R, B, N)
        er = F.error2(Vr, W, M)
        rng = np.random.default_rng(0)
        em = []
        for _ in range(3):
            Vn = decode_theta(theta + rng.uniform(-0.5, 0.5, theta.shape) * np.pi / (1 << (bits - 1)), tree).reshape(R, B, N)
            em.append(F.error2(Vn, W, M) ** 2)
        print(f'  {bits} bits: model rise s2*S = {1e6 * var * S:8.2f} mHa^2 (S {S:.4f} = {s1:.4f} + {s2:.4f}); nearest words, same weights: '
              f'{1e6 * (er ** 2 - e0 ** 2):8.2f} mHa^2 (error_2 {1e3 * er:.3f} mHa); random errors of that size: '
              f'{1e6 * (np.mean(em) - e0 ** 2):8.2f} mHa^2')


if __name__ == '__main__':
    main()
