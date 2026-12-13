#!/usr/bin/env python3
"""The algebra of the DQI base 3fb3bafb43fe on field elements: the kit's confluent design
(docs/dqi/kit-algebra.md) on the base's own geometry, as read from the netlist on Dec 3
(docs/dqi/lane-dqi.md):

  - 17 double nodes gamma_g = c_g + y in L = K[y]/(y^2 + y + 2048), in the order the base takes
    them, with minimal polynomials x^2 + x + kappa_g; P = prod_g (x^2 + x + kappa_g)^2 has
    degree 68 and no node at 0;
  - r(z) = sum_e w_e/(z + X_e), w_e = eps_e X_e P(X_e); the jets (u_g, v_g) = (r, r')(gamma_g)
    use the syndromes S_0..S_67; the two moments m_0 = sum w_e, m_1 = sum w_e X_e (the value
    and derivative at infinity) use S_0..S_69;
  - the fraction expanded is f_0 = 1/r: f_i = h_i + q_i/f_{i+1}, heads h_i = a_i + b_i x,
    i = 0..33, two per node; node g starts from the jet (1/u_g, v_g/u_g^2), pulls every earlier
    head through (U, V) -> (q/(U + H), q (V + b)/(U + H)^2 + 1/(U + H)), then head 2g = U and
    head 2g+1 = 1/(V + b_2g);
  - at infinity f_i = alpha_i z + beta_i + O(1/z) with alpha_0 = 1/m_0, beta_0 = m_1/m_0^2 and
    alpha' = 1/(alpha + b_i), beta' = alpha' + (beta + a_i) alpha'^2; for weight 35 the tail
    f_34 = alpha_34 z + beta_34 is exact;
  - synthesis: P_34 = 1, P_33 = f_34, P_{i-1} = h_i P_i + q_i P_{i+1}; then P_{-1} is the
    locator and P_0 the numerator of r, up to one common factor.

    .venv/bin/python docs/dqi/tools/base_model.py check <dir of jet_model.py make>
        checks the model against the true locator of every pattern.

A classical model; it builds nothing. `Model(syn).names()` is the dictionary reader.py --model uses.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from gf import EXPN, K0, LOGN, ORD, kinv, kmul, linv, lmul, lmul_const, vinv, vmul, vscale  # noqa: E402

SHOTS = 2048
# the base's nodes, in its order (nodes.py)
KAPPA = [0xc61, 0xcb9, 0xc3e, 0xce6, 0xe8f, 0xe57, 0xed0, 0xe08, 0xd67, 0xdbf, 0xd38, 0xf89, 0xde0, 0xf51,
         0xfd6, 0xf0e, 0xe31]
GROUPS = len(KAPPA)


def node_constant(kappa):
    for c in range(4096):
        if kmul(c, c) ^ c ^ K0 == kappa:
            return c
    raise ValueError("no node with this kappa")


C = [node_constant(k) for k in KAPPA]
KS = [KAPPA[i // 2] for i in range(2 * GROUPS)]


def pmul(p, q):
    out = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        if a:
            for j, b in enumerate(q):
                out[i + j] ^= kmul(a, b)
    return out


def node_poly():
    P = [1]
    for k in KAPPA:
        q = [k, 1, 1]
        P = pmul(pmul(P, q), q)
    return P


def divide_linear(coeffs, gamma):
    n = len(coeffs) - 1
    out = [None] * n
    out[n - 1] = coeffs[n]
    for j in range(n - 1, 0, -1):
        t = lmul_const(gamma, out[j])
        out[j - 1] = (coeffs[j][0] ^ t[0], coeffs[j][1] ^ t[1])
    t = lmul_const(gamma, out[0])
    assert (coeffs[0][0] ^ t[0], coeffs[0][1] ^ t[1]) == (0, 0)
    return out


def vsqrt(a):
    out = EXPN[(LOGN[a].astype(np.int64) * 2048) % ORD]
    out[a == 0] = 0
    return out


class Model:
    def __init__(self, syn):
        self.syn = syn
        self.n = syn.shape[1]
        self.bad = np.zeros(self.n, dtype=bool)
        self.dict = {}
        P = node_poly()
        PL = [(c, 0) for c in P]
        self.u, self.v = [], []
        for g in range(GROUPS):
            gamma = (C[g], 1)
            q1 = divide_linear(PL, gamma)
            q2 = divide_linear(q1, gamma)
            self.u.append(self.combo(q1))
            self.v.append(self.combo(q2))
        self.m0 = self.kcombo(P, 0)
        self.m1 = self.kcombo(P, 1)
        self.extract()
        self.infinity()
        self.synthesize()

    def combo(self, coeffs):
        lo = np.zeros(self.n, dtype=np.uint16)
        hi = np.zeros(self.n, dtype=np.uint16)
        for j, (c0, c1) in enumerate(coeffs):
            if c0:
                lo ^= vscale(c0, self.syn[j])
            if c1:
                hi ^= vscale(c1, self.syn[j])
        return (lo, hi)

    def kcombo(self, coeffs, shift):
        out = np.zeros(self.n, dtype=np.uint16)
        for j, c in enumerate(coeffs):
            if c:
                out ^= vscale(c, self.syn[j + shift])
        return out

    def zero(self, lo, hi=None):
        self.bad |= (lo == 0) if hi is None else ((lo == 0) & (hi == 0))

    def put(self, name, val):
        if isinstance(val, tuple):
            self.dict[name + ".lo"] = val[0]
            self.dict[name + ".hi"] = val[1]
            self.dict[name + ".a"] = val[0] ^ vscale(self.cg, val[1])     # head form lo + c_g hi
        else:
            self.dict[name] = val

    def extract(self):
        heads = []
        for g in range(GROUPS):
            self.cg = C[g]
            u, v = self.u[g], self.v[g]
            self.put(f"u{g}", u)
            self.put(f"v{g}", v)
            self.zero(*u)
            self.dict[f"N(u{g})"] = vmul(u[0], u[0]) ^ vmul(u[0], u[1]) ^ vscale(K0, vmul(u[1], u[1]))
            z = linv(u)
            U, V = z, lmul(v, lmul(z, z))
            self.put(f"U[{g},0]", U)
            self.put(f"V[{g},0]", V)
            # the same node held projectively (kit-algebra.md 3.3, started from 1/r):
            # N/D = U and L = V D^2 + c N D, from (N, D, L) = (1, u, v)
            one = np.ones(self.n, dtype=np.uint16)
            nil = np.zeros(self.n, dtype=np.uint16)
            pn, pd, pl, csum = (one, nil), u, v, 0
            for h in range(2 * g):
                a, d = heads[h]
                hv = (a ^ vscale(C[g], d), d)
                q = KS[h] ^ KAPPA[g]
                t = (d ^ vscale(csum, hv[0]), vscale(csum, hv[1]))          # b + c H
                add = lmul(t, lmul(pd, pd))
                pl = (vscale(q, pl[0] ^ add[0]), vscale(q, pl[1] ^ add[1]))
                hd = lmul(hv, pd)
                self.put(f"H{h}*D[{g},{h}]", hd)
                pn, pd = (vscale(q, pd[0]), vscale(q, pd[1])), (pn[0] ^ hd[0], pn[1] ^ hd[1])
                csum ^= kinv(q)
                self.put(f"N[{g},{h + 1}]", pn)
                self.put(f"D[{g},{h + 1}]", pd)
                self.put(f"L[{g},{h + 1}]", pl)
            for h in range(2 * g):
                a, d = heads[h]
                hv = (a ^ vscale(C[g], d), d)
                q = KS[h] ^ KAPPA[g]
                U = (U[0] ^ hv[0], U[1] ^ hv[1])
                V = (V[0] ^ d, V[1])
                self.put(f"U[{g},{h}]+H{h}", U)
                self.put(f"V[{g},{h}]+b{h}", V)
                self.zero(*U)
                z = linv(U)
                self.put(f"1/(U[{g},{h}]+H{h})", z)
                V = lmul(V, lmul(z, z))
                V = (vscale(q, V[0]) ^ z[0], vscale(q, V[1]) ^ z[1])
                U = (vscale(q, z[0]), vscale(q, z[1]))
                self.put(f"U[{g},{h + 1}]", U)
                self.put(f"V[{g},{h + 1}]", V)
            a, b = U[0] ^ vscale(C[g], U[1]), U[1]
            heads.append((a, b))
            W = (V[0] ^ b, V[1])
            self.put(f"V[{g}]+b{2 * g}", W)
            self.zero(*W)
            W = linv(W)
            self.put(f"W{g}", W)
            heads.append((W[0] ^ vscale(C[g], W[1]), W[1]))
        self.heads = heads
        for i, (a, b) in enumerate(heads):
            self.dict[f"a{i}"] = a
            self.dict[f"b{i}"] = b

    def infinity(self):
        self.dict["m0"], self.dict["m1"] = self.m0, self.m1
        self.zero(self.m0)
        al = vinv(self.m0)
        be = vmul(self.m1, vmul(al, al))
        self.dict["alpha0"], self.dict["beta0"] = al, be
        for i, (a, b) in enumerate(self.heads):
            A, B = al ^ b, be ^ a
            self.zero(A)
            al = vinv(A)
            be = al ^ vmul(B, vmul(al, al))
            self.dict[f"alpha{i + 1}"] = al
            self.dict[f"beta{i + 1}"] = be
        self.t1, self.t0 = al, be

    def synthesize(self):
        zero = np.zeros(self.n, dtype=np.uint16)
        one = np.ones(self.n, dtype=np.uint16)
        hi_p, lo_p = [self.t0, self.t1], [one]          # P_33, P_34
        keep = {}
        self.polys = {34: lo_p, 33: hi_p}                # every P_i, coefficients low first
        for i in range(2 * GROUPS - 1, -1, -1):
            a, b = self.heads[i]
            new = [zero.copy() for _ in range(max(len(hi_p) + 1, len(lo_p) + 2))]
            for j, c in enumerate(hi_p):
                new[j] = new[j] ^ vmul(a, c)
                new[j + 1] = new[j + 1] ^ vmul(b, c)
            for j, c in enumerate(lo_p):
                new[j] = new[j] ^ vscale(KS[i], c)
                new[j + 1] = new[j + 1] ^ c
                new[j + 2] = new[j + 2] ^ c
            hi_p, lo_p = new, hi_p
            self.polys[i - 1] = new
            if i in (0, 1, 2):
                keep[i - 1] = new
                for j, c in enumerate(new):
                    self.dict[f"P{i - 1}[{j}]"] = c
        self.locator, self.numerator = hi_p, lo_p        # P_-1, P_0
        lead = self.locator[-1]
        self.zero(lead)
        li = vinv(lead)
        for j, c in enumerate(self.locator[:-1]):
            self.dict[f"Lambda[{j}]"] = vmul(c, li)
        for j, c in enumerate(self.numerator):
            self.dict[f"A[{j}]/lead"] = vmul(c, li)
        self.dict["lead"] = lead
        # the same polynomials made monic by each other's leading coefficients (a circuit keeps
        # leaders implicit; which one it divides by is read from the wires)
        for i, p in keep.items():
            for k, pk in keep.items():
                if (i, k) == (-1, -1):
                    continue
                lk = vinv(pk[-1])
                for j, c in enumerate(p):
                    self.dict[f"P{i}[{j}]/lead(P{k})"] = vmul(c, lk)

    def converted(self):
        """C = A / Lambda' mod Lambda for every good shot (Lambda the monic locator, A the numerator
        divided by the same leader, Lambda' the formal derivative): what convert hands to the scan
        (kit-algebra.md 5.1). Returns 35 arrays (coefficients low first); zero on bad shots."""
        from gf import kmul, kinv
        lam = [vmul(c, vinv(self.polys[-1][-1])) for c in self.polys[-1]]
        num = [vmul(c, vinv(self.polys[-1][-1])) for c in self.polys[0]]
        n = self.n
        out = [np.zeros(n, dtype=np.uint16) for _ in range(35)]

        def pdivmod(a, b):
            a = list(a)
            ib = kinv(b[-1])
            q = [0] * max(1, len(a) - len(b) + 1)
            for i in range(len(a) - len(b), -1, -1):
                c = kmul(a[i + len(b) - 1], ib)
                q[i] = c
                if c:
                    for j, bj in enumerate(b):
                        a[i + j] ^= kmul(c, bj)
            r = a[:len(b) - 1]
            while len(r) > 1 and r[-1] == 0:
                r.pop()
            return q, r

        def pmul(a, b):
            o = [0] * (len(a) + len(b) - 1)
            for i, x in enumerate(a):
                if x:
                    for j, y in enumerate(b):
                        o[i + j] ^= kmul(x, y)
            return o

        def padd(a, b):
            m = max(len(a), len(b))
            return [(a[i] if i < len(a) else 0) ^ (b[i] if i < len(b) else 0) for i in range(m)]

        for s in np.nonzero(~self.bad)[0]:
            L = [int(c[s]) for c in lam]
            A = [int(c[s]) for c in num]
            D = [L[i] if i % 2 else 0 for i in range(1, len(L))]     # formal derivative
            while len(D) > 1 and D[-1] == 0:
                D.pop()
            # extended Euclid: inverse of D mod L
            r0, r1, t0, t1 = L, D, [0], [1]
            while len(r1) > 1 or r1[0] != 0:
                if len(r1) == 1:
                    break
                q, r = pdivmod(r0, r1)
                r0, r1 = r1, r
                t0, t1 = t1, padd(t0, pmul(q, t1))
            if len(r1) != 1 or r1[0] == 0:
                self.bad[s] = True
                continue
            inv = [kmul(c, kinv(r1[0])) for c in t1]
            _, C = pdivmod(pmul(A, inv), L)
            for j, c in enumerate(C[:35]):
                out[j][s] = c
        return out

    def names(self):
        good = np.nonzero(~self.bad)[0]
        out = {}
        for name, val in self.dict.items():
            for tag, arr in ((name, val), (f"sqrt({name})", vsqrt(val))):
                v = arr[good]
                nz = np.nonzero(v)[0]
                if len(nz) == 0:
                    continue
                c = int(v[nz[0]])
                out.setdefault(vscale(kinv(c), v).tobytes(), (tag, c))
        return out, good


def check(d):
    syn = np.fromfile(os.path.join(d, "syndromes.bin"), dtype="<u2").reshape(70, SHOTS)
    pat = np.load(os.path.join(d, "patterns.npz"))
    m = Model(syn)
    n = SHOTS
    X = EXPN[pat["pos"]]
    lam = np.zeros((36, n), dtype=np.uint16)
    lam[0] = 1
    for e in range(X.shape[1]):
        new = np.zeros_like(lam)
        new[1:] = lam[:-1]
        for j in range(36):
            new[j] ^= vmul(lam[j], X[:, e])
        lam = new
    good = ~m.bad
    print(f"{int(m.bad.sum())} shots with an inversion of zero in the model are left out")
    print("degree of the model's P_-1:", len(m.locator) - 1, "; of its P_0:", len(m.numerator) - 1)
    agree = np.ones(n, dtype=bool)
    for j in range(35):
        agree &= m.dict[f"Lambda[{j}]"] == lam[j]
    print(f"P_-1/lead equals the true locator in {int((agree & good).sum())} of {int(good.sum())} shots")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "check":
        check(sys.argv[2])
    else:
        raise SystemExit(__doc__)
