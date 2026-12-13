"""GF(2^12) = GF(2)[x]/(x^12 + x^6 + x^4 + x + 1) (0x1053, the verifier's field) and small
GF(2) matrix helpers for reading bilinear maps out of a netlist. No output of its own."""
import numpy as np

MOD, DEG, ORD = 0x1053, 12, 4095
EXP, LOG = [0] * (2 * ORD), [0] * (ORD + 1)
_x = 1
for _i in range(ORD):
    EXP[_i] = _x
    LOG[_x] = _i
    _x <<= 1
    if _x >> DEG:
        _x ^= MOD
for _i in range(ORD, 2 * ORD):
    EXP[_i] = EXP[_i - ORD]


def kmul(a, b):
    return EXP[LOG[a] + LOG[b]] if a and b else 0


def kinv(a):
    return EXP[ORD - LOG[a]] if a else 0


def ksq(a, times=1):
    for _ in range(times):
        a = kmul(a, a)
    return a


def mat_inv(m):
    """Inverse of a square GF(2) matrix (numpy uint8), or None if singular."""
    n = m.shape[0]
    a = np.concatenate([m.copy() % 2, np.eye(n, dtype=np.uint8)], axis=1)
    for c in range(n):
        piv = None
        for r in range(c, n):
            if a[r, c]:
                piv = r
                break
        if piv is None:
            return None
        if piv != c:
            a[[c, piv]] = a[[piv, c]]
        for r in range(n):
            if r != c and a[r, c]:
                a[r] ^= a[c]
    return a[:, n:]


def mm(a, b):
    return (a.astype(np.uint16) @ b.astype(np.uint16) % 2).astype(np.uint8)


def field_gauge(G):
    """G[w] (12 x 12 x 12, uint8): out_w = u^T G[w] v, a bilinear map known to be GF(2^12)
    multiplication in unknown bases. Returns (A, B, C): lists of 12 field elements, the images
    of the basis vectors of U, V and W, with C(T(u, v)) = A(u) * B(v), A(e_0) = 1, B(e_0) = 1.
    They are fixed up to a Frobenius power applied to all three. None if G is not such a map."""
    n = 12
    # L_v: U -> W, row w = (G[w] v)^T
    L = [G[:, :, t].copy() for t in range(n)]          # L[t][w, s] = G[w, s, t]
    L0i = mat_inv(L[0])
    if L0i is None:
        return None
    Phi = [mm(L0i, L[t]) for t in range(n)]            # U -> U, "times B(e_t)/B(e_0)"
    eye = np.eye(n, dtype=np.uint8)
    X = None
    for mask in range(1, 1 << n):
        m = np.zeros((n, n), dtype=np.uint8)
        for t in range(n):
            if mask >> t & 1:
                m ^= Phi[t]
        m2 = mm(m, m)
        m4 = mm(m2, m2)
        m6 = mm(m4, m2)
        m12 = mm(m6, m6)
        if not ((m12 ^ m6 ^ m4 ^ m ^ eye).any()):
            X = m
            break
    if X is None:
        return None
    # basis of U as a 1-dimensional K-space: X^i e_0
    cols = []
    v = eye[:, 0].copy()
    for _ in range(n):
        cols.append(v.copy())
        v = mm(X, v.reshape(n, 1)).reshape(n)
    P = np.stack(cols, axis=1)                         # column i = X^i e_0
    Pi = mat_inv(P)
    if Pi is None:
        return None

    def to_field(vec):
        c = mm(Pi, vec.reshape(n, 1)).reshape(n)
        return sum(int(c[i]) << i for i in range(n))

    A = [to_field(eye[:, s]) for s in range(n)]
    B = [to_field(mm(Phi[t], eye[:, 0].reshape(n, 1)).reshape(n)) for t in range(n)]
    # C: w = T(u, e_0) = L[0] u  ->  A(u)
    C = [to_field(mm(L0i, eye[:, w].reshape(n, 1)).reshape(n)) for w in range(n)]
    return A, B, C


def check_gauge(G, A, B, C, trials=40, seed=1):
    """True if C(T(u, v)) = A(u) B(v) on random u, v."""
    rng = np.random.default_rng(seed)
    for _ in range(trials):
        u = rng.integers(0, 2, 12).astype(np.uint8)
        v = rng.integers(0, 2, 12).astype(np.uint8)
        w = (np.einsum("wst,s,t->w", G.astype(np.int64), u, v) % 2)
        fa = fb = fc = 0
        for i in range(12):
            if u[i]:
                fa ^= A[i]
            if v[i]:
                fb ^= B[i]
            if w[i]:
                fc ^= C[i]
        if kmul(fa, fb) != fc:
            return False
    return True


def monomial_order(vals):
    """If the 12 field elements are c * x^(d_j) for one c and distinct d_j in a window of 12,
    returns [d_j - min d]: the bit position each wire holds. Else None."""
    logs = [LOG[v] for v in vals]
    for base in logs:
        d = [(l - base) % ORD for l in logs]
        d = [x if x < 12 else x - ORD for x in d]
        if all(0 <= x < 12 for x in d) and len(set(d)) == 12:
            return d
    return None


# ---- arrays of field elements (one per shot) ----
EXPN = np.array(EXP, dtype=np.uint16)
LOGN = np.array(LOG, dtype=np.int32)
K0 = 2048   # L = K[y]/(y^2 + y + K0); an element of L is a pair (lo, hi) = lo + hi*y


def vmul(a, b):
    out = EXPN[LOGN[a] + LOGN[b]]
    out[(a == 0) | (b == 0)] = 0
    return out


def vscale(c, a):
    if c == 0:
        return np.zeros_like(a)
    if c == 1:
        return a.copy()
    out = EXPN[LOGN[a] + LOG[c]]
    out[a == 0] = 0
    return out


def vinv(a):
    out = EXPN[(ORD - LOGN[a]) % ORD]
    out[a == 0] = 0
    return out


def lmul(a, b):
    """(a0 + a1 y)(b0 + b1 y) in L, on arrays."""
    p00, p11 = vmul(a[0], b[0]), vmul(a[1], b[1])
    cross = vmul(a[0] ^ a[1], b[0] ^ b[1]) ^ p00 ^ p11
    return (p00 ^ vscale(K0, p11), cross ^ p11)


def lscale(c, a):
    """A constant c of L (a pair of ints) times an array element of L."""
    p00, p11 = vscale(c[0], a[0]), vscale(c[1], a[1])
    cross = vscale(c[0] ^ c[1], a[0] ^ a[1]) ^ p00 ^ p11
    return (p00 ^ vscale(K0, p11), cross ^ p11)


def lnorm(a):
    return vmul(a[0], a[0]) ^ vmul(a[0], a[1]) ^ vscale(K0, vmul(a[1], a[1]))


def linv(a):
    t = vinv(lnorm(a))
    return (vmul(a[0] ^ a[1], t), vmul(a[1], t))


def lmul_const(a, b):
    """Product of two constants of L (pairs of ints)."""
    p00, p11 = kmul(a[0], b[0]), kmul(a[1], b[1])
    cross = kmul(a[0] ^ a[1], b[0] ^ b[1]) ^ p00 ^ p11
    return (p00 ^ kmul(K0, p11), cross ^ p11)
