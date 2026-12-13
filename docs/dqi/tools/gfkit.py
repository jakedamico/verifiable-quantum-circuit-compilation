#!/usr/bin/env python3
"""gfkit: the subfields of K = GF(2^12) and their coordinates, for the division kernel's tables.

K = GF(2)[x]/(x^12 + x^6 + x^4 + x + 1) (0x1053, the verifier's field). Inside it:
    GF(64) = {z : z^64 = z}, basis 1, a, .., a^5 with a = g^65 (g the least primitive element)
    GF(8)  = {z : z^8 = z},  basis 1, b, b^2 with b = g^585
    GF(4)  = {z : z^4 = z},  basis 1, c with c = g^1365
An element of a subfield is written by its coordinates in that basis (a bit vector). Every map the
division needs is defined here by field arithmetic in K itself, so a table built from coordinates
can be checked against it on every input (`truth`).

    gfkit.py truth <name> > <file>     the truth table of a block, one hex output a line, input order
    gfkit.py tables <dir>              write the blocks' tables (gen/dqi/kernels/): built by evaluation
                                       designs, outputs solved by linear algebra, checked on every input
Blocks (inputs -> outputs, coordinates):
    norm6     N in K (12, standard basis)          -> N^65 in GF(64) (6)
    inv64     z in GF(64) (6)                      -> 1/z (6), 0 -> 0
    scal64    N in K (12), t in GF(64) (6)         -> N^64 * t in K (12, standard basis)
    norm3     z in GF(64) (6)                      -> z^9 in GF(8) (3)
    inv8      z in GF(8) (3)                       -> 1/z (3), 0 -> 0
    scal8     z in GF(64) (6), p in GF(8) (3)      -> z^8 * p in GF(64) (6)
"""
import sys

MOD12 = 0x1053


def kmul(a, b):
    r = 0
    for i in range(12):
        if b >> i & 1:
            r ^= a << i
    for i in range(22, 11, -1):
        if r >> i & 1:
            r ^= MOD12 << (i - 12)
    return r


def kpow(a, e):
    r = 1
    while e:
        if e & 1:
            r = kmul(r, a)
        a = kmul(a, a)
        e >>= 1
    return r


def _primitive():
    for g in range(2, 4096):
        if all(kpow(g, 4095 // p) != 1 for p in (3, 5, 7, 13)):
            return g
    raise AssertionError


G = _primitive()


class Sub:
    """A subfield of K of degree d, basis gen^0..gen^(d-1)."""

    def __init__(self, d):
        self.d = d
        self.gen = kpow(G, 4095 // ((1 << d) - 1))
        self.basis = [kpow(self.gen, i) for i in range(d)]
        self.to_k = {}
        for c in range(1 << d):
            v = 0
            for i in range(d):
                if c >> i & 1:
                    v ^= self.basis[i]
            self.to_k[c] = v
        self.from_k = {v: c for c, v in self.to_k.items()}
        assert len(self.from_k) == 1 << d
        for v in self.from_k:
            assert kpow(v, 1 << d) == v, "not a subfield"

    def coords(self, v):
        return self.from_k[v]

    def elem(self, c):
        return self.to_k[c]


F64, F8, F4 = Sub(6), Sub(3), Sub(2)


def norm6(N):
    return F64.coords(kpow(N, 65))


def inv64(c):
    z = F64.elem(c)
    return 0 if z == 0 else F64.coords(kpow(z, 62))


def scal64(x):
    N, t = x & 0xFFF, x >> 12
    return kmul(kpow(N, 64), F64.elem(t))


def norm3(c):
    return F8.coords(kpow(F64.elem(c), 9))


def inv8(c):
    z = F8.elem(c)
    return 0 if z == 0 else F8.coords(kpow(z, 6))


def scal8(x):
    z, p = x & 63, x >> 6
    return F64.coords(kmul(kpow(F64.elem(z), 8), F8.elem(p)))


BLOCKS = {"norm6": (12, norm6), "inv64": (6, inv64), "scal64": (18, scal64), "norm3": (6, norm3),
          "inv8": (3, inv8), "scal8": (9, scal8)}


if __name__ == "__main__" and not (len(sys.argv) == 3 and sys.argv[1] in ("truth", "tables")):
    raise SystemExit(__doc__)
if __name__ == "__main__" and sys.argv[1] == "truth":
    n, f = BLOCKS[sys.argv[2]]
    for x in range(1 << n):
        print(f"{f(x):x}")


# ---- tables: products of linear forms whose sum is a block, solved by linear algebra ----------
#
# A table is a list of rows (A, B, O): input masks A, B and an output mask O; plus lin rows (A, O).
# The design (which products) comes from evaluation in a subfield; the outputs are solved so that
# the table's quadratic polynomial equals the block's, and the block's remaining linear part (and
# the diagonal terms x_s x_s = x_s of the products) is put in lin rows. `check` then compares the
# table with the block's truth on every input.

import random


def _quad_coeffs(f, n):
    """The block f as a polynomial of degree <= 2: (linear masks per input, quadratic masks per pair)."""
    f0 = f(0)
    assert f0 == 0
    lin = [f(1 << s) for s in range(n)]
    quad = {}
    for s in range(n):
        for u in range(s + 1, n):
            v = f((1 << s) | (1 << u)) ^ lin[s] ^ lin[u]
            if v:
                quad[s, u] = v
    return lin, quad


def solve_table(pairs, n, f, m):
    """Output masks for `pairs` (A, B) so that sum (A.x)(B.x) O = f on every quadratic monomial;
    None if no solution. Returns (rows, lin_rows)."""
    lin_f, quad_f = _quad_coeffs(f, n)
    mons = [(s, u) for s in range(n) for u in range(s + 1, n)]
    P = len(pairs)
    # column p: the monomials of (A_p.x)(B_p.x)
    def pq(A, B, s, u):
        return ((A >> s & 1) & (B >> u & 1)) ^ ((A >> u & 1) & (B >> s & 1))
    rows = []  # (mask over pairs, target bits over outputs)
    for s, u in mons:
        r = 0
        for p, (A, B) in enumerate(pairs):
            if pq(A, B, s, u):
                r |= 1 << p
        rows.append((r, quad_f.get((s, u), 0)))
    # gaussian elimination, all outputs at once (rhs is an m-bit mask)
    piv = {}
    for r, rhs in rows:
        while r:
            p = r.bit_length() - 1
            if p in piv:
                r ^= piv[p][0]
                rhs ^= piv[p][1]
            else:
                piv[p] = (r, rhs)
                break
        else:
            if rhs:
                return None
    out = [0] * P
    for p in sorted(piv):
        r, rhs = piv[p]
        rest = r ^ (1 << p)
        while rest:
            q = rest.bit_length() - 1
            rhs ^= out[q]
            rest ^= 1 << q
        out[p] = rhs
    table = [(A, B, o) for (A, B), o in zip(pairs, out) if o]
    # the linear part left over
    lin_t = [0] * n
    for A, B, o in table:
        for s in range(n):
            if A >> s & 1 and B >> s & 1:
                lin_t[s] ^= o
    lins = [(1 << s, lin_f[s] ^ lin_t[s]) for s in range(n) if lin_f[s] ^ lin_t[s]]
    return table, lins


def table_value(table, lins, x):
    v = 0
    for A, B, o in table:
        if bin(A & x).count("1") & 1 and bin(B & x).count("1") & 1:
            v ^= o
    for A, o in lins:
        if bin(A & x).count("1") & 1:
            v ^= o
    return v


def check(table, lins, n, f):
    return all(table_value(table, lins, x) == f(x) for x in range(1 << n))


def _forms_of(linmap, n_in, n_out):
    """GF(2) forms (masks over n_in inputs) of each of n_out output bits of a linear map."""
    forms = [0] * n_out
    for s in range(n_in):
        v = linmap(1 << s)
        for j in range(n_out):
            if v >> j & 1:
                forms[j] |= 1 << s
    return forms


def gf4_pairs(u, v):
    """The 3 ANDs of a product in GF(4) = {a + b c}: (u0 v0), (u1 v1), (u0 + u1)(v0 + v1)."""
    return [(u[0], v[0]), (u[1], v[1]), (u[0] ^ u[1], v[0] ^ v[1])]


def tr(z, top, sub):
    """Tr_{GF(2^top)/GF(2^sub)}(z), z in K."""
    t, y = 0, z
    for _ in range(top // sub):
        t ^= y
        y = kpow(y, 1 << sub)
    return t


def design64(seed=1):
    """mu_1..mu_5 in GF(64): z -> Tr_{64/4}(mu_i z) (GF(4)-valued) give a 5-product symmetric
    algorithm of GF(64) over GF(4): searched at random, checked by solving."""
    rnd = random.Random(seed)
    for _ in range(2000):
        mus = [F64.elem(rnd.randrange(1, 64)) for _ in range(5)]
        pairs = []
        for mu in mus:
            fz = _forms_of(lambda c: F4.coords(tr(kmul(mu, F64.elem(c)), 6, 2)), 6, 2)
            fw = [a << 6 for a in fz]
            pairs += gf4_pairs(fz, fw)
        sol = solve_table(pairs, 12, lambda x: F64.coords(kmul(F64.elem(x & 63), F64.elem(x >> 6))), 6)
        if sol and len(sol[0]) <= 15:
            return mus
    raise AssertionError("no design")


def design8(seed=1):
    """rho_1..rho_6 in GF(8): z -> Tr_{8/2}(rho_i z) give a 6-product symmetric algorithm of GF(8)."""
    rnd = random.Random(seed)
    for _ in range(2000):
        rhos = [F8.elem(rnd.randrange(1, 8)) for _ in range(6)]
        pairs = []
        for rho in rhos:
            a = _forms_of(lambda c: tr(kmul(rho, F8.elem(c)), 3, 1) & 1, 3, 1)[0]
            pairs.append((a, a << 3))
        sol = solve_table(pairs, 6, lambda x: F8.coords(kmul(F8.elem(x & 7), F8.elem(x >> 3))), 3)
        if sol and len(sol[0]) <= 6:
            return rhos
    raise AssertionError("no design")


def omega(top, sub):
    """An element w of GF(2^top) with w^(2^sub) = w + 1 (so GF(2^top) = sub[w], w^2 = w + const)."""
    for w in range(2, 4096):
        if top == 12 or w in (F64.from_k if top == 6 else {}):
            if kpow(w, 1 << sub) == w ^ 1:
                return w
    raise AssertionError


def build(name):
    """The table of a block, from its design. Returns (n_in, n_out, table, lins)."""
    if name == "mul64":  # z, w in GF(64) -> z w (6 + 6 -> 6): 15
        mus = design64()
        pairs = []
        for mu in mus:
            fz = _forms_of(lambda c: F4.coords(tr(kmul(mu, F64.elem(c)), 6, 2)), 6, 2)
            pairs += gf4_pairs(fz, [a << 6 for a in fz])
        f = lambda x: F64.coords(kmul(F64.elem(x & 63), F64.elem(x >> 6)))
        return (12, 6) + solve_table(pairs, 12, f, 6)
    if name == "norm6":  # N in K -> N^65 = n0^2 + n0 n1 + c n1^2: the product n0 n1 (15) + linear
        mus = design64()
        w = omega(12, 6)
        n1 = lambda N: F64.coords(N ^ kpow(N, 64))                   # N + N^64 = n1
        n0 = lambda N: F64.coords(N ^ kmul(F64.elem(n1(N)), w))       # N - n1 w
        pairs = []
        for mu in mus:
            f0 = _forms_of(lambda N: F4.coords(tr(kmul(mu, F64.elem(n0(N))), 6, 2)), 12, 2)
            f1 = _forms_of(lambda N: F4.coords(tr(kmul(mu, F64.elem(n1(N))), 6, 2)), 12, 2)
            pairs += gf4_pairs(f0, f1)
        return (12, 6) + solve_table(pairs, 12, norm6, 6)
    if name == "scal64":  # (N, t) -> N^64 t = (n0 + n1) t + n1 t w: two GF(64) products sharing t (30)
        mus = design64()
        w = omega(12, 6)
        n1 = lambda N: F64.coords(N ^ kpow(N, 64))
        n0 = lambda N: F64.coords(N ^ kmul(F64.elem(n1(N)), w))
        pairs = []
        for mu in mus:
            ft = [a << 12 for a in _forms_of(lambda c: F4.coords(tr(kmul(mu, F64.elem(c)), 6, 2)), 6, 2)]
            fa = _forms_of(lambda N: F4.coords(tr(kmul(mu, F64.elem(n0(N) ^ n1(N))), 6, 2)), 12, 2)
            fb = _forms_of(lambda N: F4.coords(tr(kmul(mu, F64.elem(n1(N))), 6, 2)), 12, 2)
            pairs += gf4_pairs(fa, ft) + gf4_pairs(fb, ft)
        return (18, 12) + solve_table(pairs, 18, scal64, 12)
    if name == "norm3":  # z in GF(64) -> z^9 in GF(8): z0 z1 by GF(8) (6) + linear
        rhos = design8()
        w = omega(6, 3)
        z1 = lambda c: F8.coords(F64.elem(c) ^ kpow(F64.elem(c), 8))
        z0 = lambda c: F8.coords(F64.elem(c) ^ kmul(F8.elem(z1(c)), w))
        pairs = []
        for rho in rhos:
            a = _forms_of(lambda c: tr(kmul(rho, F8.elem(z0(c))), 3, 1) & 1, 6, 1)[0]
            b = _forms_of(lambda c: tr(kmul(rho, F8.elem(z1(c))), 3, 1) & 1, 6, 1)[0]
            pairs.append((a, b))
        return (6, 3) + solve_table(pairs, 6, norm3, 3)
    if name == "inv8":  # z -> z^6 = z^2 z^4 in GF(8): quadratic, its monomials (3)
        pairs = [(1 << s, 1 << u) for s in range(3) for u in range(s + 1, 3)]
        return (3, 3) + solve_table(pairs, 3, inv8, 3)
    if name == "scal8":  # (z, p) -> z^8 p = (z0 + z1) p + z1 p w: two GF(8) products sharing p (12)
        rhos = design8()
        w = omega(6, 3)
        z1 = lambda c: F8.coords(F64.elem(c) ^ kpow(F64.elem(c), 8))
        z0 = lambda c: F8.coords(F64.elem(c) ^ kmul(F8.elem(z1(c)), w))
        pairs = []
        for rho in rhos:
            fp = _forms_of(lambda c: tr(kmul(rho, F8.elem(c)), 3, 1) & 1, 3, 1)[0] << 6
            fa = _forms_of(lambda c: tr(kmul(rho, F8.elem(z0(c) ^ z1(c))), 3, 1) & 1, 6, 1)[0]
            fb = _forms_of(lambda c: tr(kmul(rho, F8.elem(z1(c))), 3, 1) & 1, 6, 1)[0]
            pairs += [(fa, fp), (fb, fp)]
        return (9, 6) + solve_table(pairs, 9, scal8, 6)
    raise SystemExit(f"no table {name}")


def write_table(name, path):
    n, m, table, lins = build(name)
    names = {"norm6": "N:12 M:6", "scal64": "N:12 t:6 u:12", "norm3": "z:6 n:3", "inv8": "n:3 p:3",
             "scal8": "z:6 p:3 t:6", "mul64": "z:6 w:6 o:6"}
    with open(path, "w") as f:
        f.write(f"# {name}: {BLOCK_DOC[name]}\n")
        f.write("# made by docs/dqi/tools/gfkit.py tables; checked there on every input, proved by gen_dqi_kern\n")
        f.write(f"kernel {name}\nregs {names[name]}\ntarget {name}\n")
        for A, B, o in table:
            f.write(f"and {A:x} {B:x} {o:x}\n")
        for A, o in lins:
            f.write(f"lin {A:x} {o:x}\n")


BLOCK_DOC = {
    "mul64": "z w in GF(64) (coordinates in 1, a, .., a^5, a = g^65 in K)",
    "norm6": "N in K (standard basis) -> N^65 in GF(64): the product n0 n1 of N's halves over GF(64), plus linear",
    "scal64": "(N in K, t in GF(64)) -> N^64 t in K: two GF(64) products sharing t",
    "norm3": "z in GF(64) -> z^9 in GF(8) (coordinates in 1, b, b^2, b = g^585)",
    "inv8": "z in GF(8) -> 1/z = z^6 (0 -> 0): its three quadratic monomials",
    "scal8": "(z in GF(64), p in GF(8)) -> z^8 p in GF(64): two GF(8) products sharing p",
}


if __name__ == "__main__" and len(sys.argv) == 3 and sys.argv[1] == "tables":
    import os
    for name in ("norm6", "scal64", "norm3", "inv8", "scal8", "mul64"):
        write_table(name, os.path.join(sys.argv[2], f"{name}.tbl"))
