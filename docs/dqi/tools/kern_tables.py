#!/usr/bin/env python3
"""Formula tables for the decoder's field kernels, built from first principles.

A table is a list of products: each row is two linear forms of the inputs and the set of
output bits the product is added to. `gen_dqi_kern` (gen/dqi/kern.cc) proves a table
against its target map and emits it as a circuit, one Toffoli a row.

    kern_tables.py k42-gf8  > gen/dqi/kernels/k42_gf8.tbl    K = GF(8)^4:  7 points x 6
    kern_tables.py k42-gf4  > gen/dqi/kernels/k42_gf4.tbl    K = GF(4)^6: 14 products of GF(4) x 3
    kern_tables.py l99      > gen/dqi/kernels/l99.tbl        L = GF(16)^6: 11 points x 9
    kern_tables.py norm42 <k42 table> > gen/dqi/kernels/norm_lk42.tbl
                                                            the norm L -> K, N(a + b y) = a^2 + a b + x^11 b^2:
                                                            the K product's rows on (a, b) and the squares as lin rows
    kern_tables.py from-d16 <inputs_70.tsv> <outputs_70.tsv> > gen/dqi/kernels/pair70_tonyli.tbl
                                                            Tony Li's 70-term "one word times two scalars"
                                                            (Apache-2.0), read as data: target times2K~
    kern_tables.py cancel70 <pair70 table> > gen/dqi/kernels/pair70_cancel28.tbl
                                                            pair70's garbage as 28 products l(d1) m(d2) + CX:
                                                            added once per scalar pair, it makes pair70 exact
    kern_tables.py join <table> <table> <target> > joined.tbl   the rows of two tables under one target
                                                            (pair70 + cancel28 is checked as times2K)
    kern_tables.py from-uvw <result.json> > table.tbl       an algorithm of gen_dqi_mu_frames over
                                                            GF(4) as a table: 3 ANDs a product

All three are evaluation and interpolation on the projective line over a subfield
(Winograd; Chudnovsky and Chudnovsky): write an operand as a polynomial over the
subfield, multiply the values at enough places, interpolate. The public decoders use the
same constructions (team ThemBones' kit `exp/arithmetic/field.py` and `exp/mul99/kernels.py`,
Gu et al.'s `gen_constants.py`; Apache-2.0, credits/dqi/src-thembones-generators.md,
src-andigu-uncompute.md). These tables are computed here, not copied: they are the bar a
new kernel has to beat, and the seeds of the searches.

Conventions. K = GF(2)[x]/(x^12 + x^6 + x^4 + x + 1) (0x1053, the verifier's
km.GF2Field(12)), an element is a 12-bit integer. L = K[y]/(y^2 + y + x^11), an element
a + b y is the 24-bit integer a | b << 12. Inputs are numbered x bits first, then y bits.
"""
import itertools
import sys

MOD12 = 0x1053
KAPPA = 1 << 11  # y^2 = y + KAPPA


def kmul(a, b):
    r = 0
    while b:
        if b & 1:
            r ^= a
        b >>= 1
        a <<= 1
        if a >> 12:
            a ^= MOD12
    return r


def kpow(a, e):
    r = 1
    while e:
        if e & 1:
            r = kmul(r, a)
        a = kmul(a, a)
        e >>= 1
    return r


def lmul(u, v):
    a, b = u & 0xFFF, u >> 12
    c, d = v & 0xFFF, v >> 12
    ac, bd = kmul(a, c), kmul(b, d)
    return (ac ^ kmul(KAPPA, bd)) | ((kmul(a, d) ^ kmul(b, c) ^ bd) << 12)


class Field:
    """GF(2^n) for n = 12 (K) or 24 (L), elements as integers."""

    def __init__(self, n):
        self.n = n
        self.mul = kmul if n == 12 else lmul
        self.order = (1 << n) - 1
        self.prim = self._primitive()

    def pow(self, a, e):
        r = 1
        while e:
            if e & 1:
                r = self.mul(r, a)
            a = self.mul(a, a)
            e >>= 1
        return r

    def _primitive(self):
        primes = [p for p in (3, 5, 7, 13, 17, 241) if self.order % p == 0]
        g = 2
        while True:
            if all(self.pow(g, self.order // p) != 1 for p in primes):
                return g
            g += 1


def solve_gf2(rows, nvars):
    """rows: (mask over nvars unknowns, right-hand side int). Returns one solution as a
    list of ints (free unknowns 0), or None if inconsistent."""
    piv = {}
    for row, rhs in rows:
        while row:
            p = row.bit_length() - 1
            if p in piv:
                row ^= piv[p][0]
                rhs ^= piv[p][1]
            else:
                piv[p] = (row, rhs)
                break
        else:
            if rhs:
                return None
    out = [0] * nvars
    for p in sorted(piv):
        row, rhs = piv[p]
        rest = row ^ (1 << p)
        while rest:
            q = rest.bit_length() - 1
            rhs ^= out[q]
            rest ^= 1 << q
        out[p] = rhs
    return out


def invert_columns(cols, n):
    """cols[j] = image of bit j under an invertible GF(2) map; returns rows of the inverse:
    inv[i] = mask over image bits giving coordinate i."""
    rows = [(sum(((cols[j] >> i) & 1) << j for j in range(n)), 1 << i) for i in range(n)]
    # rows[i]: (which coordinates j contribute to image bit i, unit i). Solve for coordinates.
    m = [[r, e] for r, e in rows]
    for j in range(n):
        p = next(i for i in range(j, n) if m[i][0] >> j & 1)
        m[j], m[p] = m[p], m[j]
        for i in range(n):
            if i != j and m[i][0] >> j & 1:
                m[i][0] ^= m[j][0]
                m[i][1] ^= m[j][1]
    return [m[j][1] for j in range(n)]


def parity(x):
    return bin(x).count("1") & 1


def sub_basis(F, k):
    """A GF(2)-basis 1, g, g^2, .. of the subfield GF(2^k) of F and the map from a
    subfield element to its k coordinates."""
    g = F.pow(F.prim, F.order // ((1 << k) - 1))
    basis = [F.pow(g, i) for i in range(k)]
    elems = {}
    for c in range(1 << k):
        v = 0
        for i in range(k):
            if c >> i & 1:
                v ^= basis[i]
        elems[v] = c
    assert len(elems) == 1 << k, "subfield basis is dependent"
    return basis, elems


def small_forms(F, k, elems, basis):
    """Linear forms on GF(2^k) (masks over its k coordinates) whose squares l(u) l(v) span
    the multiplication of GF(2^k): the fewest that do (3, 6, 9 for k = 2, 3, 4)."""
    pairs = [(i, j) for i in range(k) for j in range(i, k)]
    target = [elems[F.mul(basis[i], basis[j])] for i, j in pairs]
    for r in range(k, (1 << k)):
        for masks in itertools.combinations(range(1, 1 << k), r):
            rows = []
            for (i, j), t in zip(pairs, target):
                rows.append((sum(((m >> i & 1) & (m >> j & 1)) << q for q, m in enumerate(masks)), t))
            if solve_gf2(rows, r) is not None:
                return list(masks)
    raise AssertionError("no symmetric algorithm found")


def tower_forms(n, k, places):
    """The linear forms (masks over the n bits of an element of GF(2^n)) of an evaluation
    algorithm over GF(2^k). `places` is a list of ("pt", c) for the point with coordinates
    c in GF(2^k), ("inf",) and ("quad", (g0, g1)) for the place X^2 + g1 X + g0."""
    F = Field(n)
    d = n // k
    basis, elems = sub_basis(F, k)
    small = small_forms(F, k, elems, basis)
    sub_of = {c: v for v, c in elems.items()}

    def smul(a, b):  # product of two subfield coordinate vectors
        return elems[F.mul(sub_of[a], sub_of[b])]

    theta = F.prim
    cols = [F.mul(basis[i], F.pow(theta, j)) for j in range(d) for i in range(k)]
    assert len(set(cols)) == n
    inv = invert_columns(cols, n)  # inv[k*j + i]: mask giving coordinate i of coefficient j

    def coeff_masks(j):  # the k masks of coefficient a_j
        return [inv[k * j + i] for i in range(k)]

    def lin_comb(scalars):
        """masks of sum_j scalars[j] * a_j, scalars in subfield coordinates."""
        out = [0] * k
        for j, s in enumerate(scalars):
            if not s:
                continue
            cm = coeff_masks(j)
            for i in range(k):  # s * basis_i contributes to output coordinates
                prod = smul(s, 1 << i)
                for o in range(k):
                    if prod >> o & 1:
                        out[o] ^= cm[i]
        return out

    forms = []

    def add_value(masks_k):  # a GF(2^k)-valued form: one F2 form per small mask
        for m in small:
            f = 0
            for i in range(k):
                if m >> i & 1:
                    f ^= masks_k[i]
            forms.append(f)

    for place in places:
        if place[0] == "pt":
            c = place[1]
            scal, p = [], 1
            for j in range(d):
                scal.append(p)
                p = smul(p, c)
            add_value(lin_comb(scal))
        elif place[0] == "inf":
            add_value(lin_comb([0] * (d - 1) + [1]))
        else:
            g0, g1 = place[1]
            # X^j mod (X^2 + g1 X + g0) = r0[j] + r1[j] X
            r0, r1 = [1, 0], [0, 1]
            for j in range(2, d):
                # X * (r0 + r1 X) = r0 X + r1 (g1 X + g0)
                r0.append(smul(r1[-1], g0))
                r1.append(r0[-2] ^ smul(r1[-1], g1))
            c0, c1 = lin_comb(r0), lin_comb(r1)
            add_value(c0)
            add_value(c1)
            add_value([a ^ b for a, b in zip(c0, c1)])
    return F, forms


def outputs_for(F, forms):
    """Output vectors w_i with sum_i l_i(u) l_i(v) w_i = u v, or None."""
    n = F.n
    rows = []
    for s in range(n):
        for t in range(s, n):
            rows.append((sum(((f >> s & 1) & (f >> t & 1)) << q for q, f in enumerate(forms)), F.mul(1 << s, 1 << t)))
    return solve_gf2(rows, len(forms))


def irreducible_quadratics(F, k, elems, basis):
    sub_of = {c: v for v, c in elems.items()}
    out = []
    for g1 in range(1 << k):
        for g0 in range(1, 1 << k):
            if all(F.mul(sub_of[x], sub_of[x]) ^ F.mul(sub_of[g1], sub_of[x]) ^ sub_of[g0] for x in range(1 << k)):
                out.append((g0, g1))
    return out


def build(name):
    if name == "k42-gf8":
        n, k = 12, 3
        places = [("pt", c) for c in range(6)] + [("inf",)]
        what = "K = GF(8)[t]/(deg 4): 6 points of GF(8) and infinity, 6 products each"
    elif name == "l99":
        n, k = 24, 4
        places = [("pt", c) for c in range(10)] + [("inf",)]
        what = "L = GF(16)[t]/(deg 6): 10 points of GF(16) and infinity, 9 products each"
    elif name == "k42-gf4":
        n, k = 12, 2
        F = Field(n)
        basis, elems = sub_basis(F, k)
        quads = irreducible_quadratics(F, k, elems, basis)
        assert len(quads) == 6
        places = [("pt", c) for c in range(4)] + [("inf",)] + [("quad", q) for q in quads[:3]]
        what = "K = GF(4)[t]/(deg 6): 4 points, infinity and 3 quadratic places; 14 products of GF(4), 3 each"
    else:
        raise SystemExit(f"unknown table {name}")
    F, forms = tower_forms(n, k, places)
    outs = outputs_for(F, forms)
    assert outs is not None and all(outs), "interpolation failed"
    target = "mulK" if n == 12 else "mulL"
    print(f"# {name}: {what}")
    print("# made by docs/dqi/tools/kern_tables.py; rows: form of all inputs, form of all inputs, output bits (hex)")
    print(f"kernel {name}")
    print(f"regs x:{n} y:{n} z:{n}")
    print(f"target {target}")
    for f, w in zip(forms, outs):
        print(f"and {f:x} {f << n:x} {w:x}")


MU_POLY = {8: 0x11D, 12: 0x1053}  # gen_dqi_mu_frames' moduli (12: the verifier's K)


def from_uvw(path):
    """ab = sum_i Tr(u_i a) Tr(v_i b) w_i, Tr the trace to GF(4) = {0, 1, w, w + 1}: each GF(4)
    product (p0 + p1 w)(q0 + q1 w) is A = p0 q0, B = p1 q1, C = (p0 + p1)(q0 + q1), with real
    part A + B and w part A + C. The GF(4) inside F is generated by g^((2^m - 1) / 3), g the
    least element of order 2^m - 1 (as in gen_dqi_mu_frames)."""
    import json
    res = json.load(open(path))
    field = res["field"]  # "GF(4^n) over GF(4)"
    n = int(field.split("^")[1].split(")")[0])
    m = 2 * n
    poly = MU_POLY[m]

    def mul(a, b):
        r = 0
        for i in range(m):
            if b >> i & 1:
                r ^= a << i
        for i in range(2 * m - 2, m - 1, -1):
            if r >> i & 1:
                r ^= poly << (i - m)
        return r

    def pw(a, e):
        r = 1
        while e:
            if e & 1:
                r = mul(r, a)
            a = mul(a, a)
            e >>= 1
        return r

    N1 = (1 << m) - 1
    primes = [p for p in range(2, 300) if all(p % d for d in range(2, p)) and N1 % p == 0]
    g = next(x for x in range(2, 1 << m) if all(pw(x, N1 // p) != 1 for p in primes))
    w = pw(g, N1 // 3)
    assert mul(w, w) == w ^ 1

    def tr4(x):  # Tr_{F/GF(4)} as (c0, c1) with value c0 + c1 w
        t, y = 0, x
        for _ in range(n):
            t ^= y
            y = pw(y, 4)
        if t == 0:
            return 0, 0
        if t == 1:
            return 1, 0
        if t == w:
            return 0, 1
        assert t == w ^ 1, "trace outside GF(4)"
        return 1, 1

    def forms(u, shift):  # the two GF(2) forms of x -> Tr(u x), as masks over the input bits
        f0 = f1 = 0
        for j in range(m):
            c0, c1 = tr4(mul(u, 1 << j))
            f0 |= c0 << (j + shift)
            f1 |= c1 << (j + shift)
        return f0, f1

    rows = []
    for u, v, wi in res["first"]["uvw"]:
        p0, p1 = forms(u, 0)
        q0, q1 = forms(v, m)
        ww = mul(w, wi)
        rows.append((p0, q0, wi ^ ww))      # A: real and w parts
        rows.append((p1, q1, wi))           # B: real part
        rows.append((p0 ^ p1, q0 ^ q1, ww))  # C: w part
    target = "mulK" if m == 12 else f"mul{m}:{poly:x}"
    print(f"# from-uvw: {len(res['first']['uvw'])} products of GF(4) in {field}, made from {path}")
    print("# made by docs/dqi/tools/kern_tables.py from-uvw")
    print(f"kernel uvw{len(rows)}")
    print(f"regs x:{m} y:{m} z:{m}")
    print(f"target {target}")
    for a, b, o in rows:
        if a == 0 or b == 0:
            continue  # a zero form: that product is zero
        print(f"and {a:x} {b:x} {o:x}")


def from_d16(inputs, outputs):
    """Tony Li's D16 formula (quantum-ai-32-85306-task-generators, dqi/d16; Apache-2.0,
    credits/dqi/src-tonylica-generators.md): rows of two input masks over 36 wires (d1 bits
    0-11, d2 bits 12-23, the word g bits 24-35) and an output mask over 24 wires (g*d1, then
    g*d2), each row one AND. Copied as data; nothing of it is run."""
    import hashlib

    def rows(path):
        return [l.split() for l in open(path) if l.strip() and not l.startswith("#")]

    ins, outs = rows(inputs), rows(outputs)
    assert len(ins) == len(outs) == 70
    sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()
    print("# pair70: Tony Li's 70-term 'one word times two scalars' (D16), t1 ^= g*d1, t2 ^= g*d2,")
    print("# plus a function of the scalars alone (garbage). Apache-2.0, credits/dqi/src-tonylica-generators.md.")
    print(f"# from {inputs.split('/')[-1]} sha256 {sha(inputs)}")
    print(f"#  and {outputs.split('/')[-1]} sha256 {sha(outputs)}, read as data by docs/dqi/tools/kern_tables.py from-d16")
    print("kernel pair70-tonyli")
    print("regs d1:12 d2:12 g:12 t:24")
    print("target times2K~")
    for (a, b), (o,) in zip(ins, outs):
        print(f"and {int(a, 16):x} {int(b, 16):x} {int(o, 16):x}")


def _pair_rows(path):
    return [tuple(int(x, 16) for x in l.split()[1:]) for l in open(path) if l.startswith("and ")]


def cancel70(path):
    """pair70's garbage, made once per scalar pair. The 70 rows fall into 14 groups of 5 (the 14
    GF(4) products of the construction, grouped by the word's evaluation: the g-parts of a group
    span 3 dimensions or less); each group leaves one garbage form, a bilinear form d1 x d2 of rank 2;
    an output's garbage is the sum of its groups' forms. So: each group's form as 2 products
    l(d1) m(d2), on the outputs that group reaches, and the linear garbage as lin rows."""
    R = _pair_rows(path)

    def rank(vs):
        piv = {}
        for v in vs:
            while v:
                p = v.bit_length() - 1
                if p in piv:
                    v ^= piv[p]
                else:
                    piv[p] = v
                    break
        return len(piv)

    gp = [((a >> 24) & 0xFFF, (b >> 24) & 0xFFF) for a, b, o in R]
    groups = []
    for i, (ga, gb) in enumerate(gp):
        for G in groups:
            if rank([x for j in G for x in gp[j] if x] + [x for x in (ga, gb) if x]) <= 3:
                G.append(i)
                break
        else:
            groups.append([i])
    prods, lin = [], [0] * 24
    for G in groups:
        M, outs = None, 0  # the group's garbage form (s in d1, u in d2) and the outputs it reaches
        for j in range(24):
            Mj = [0] * 12
            for i in G:
                a, b, o = R[i]
                if not o >> j & 1:
                    continue
                for s in range(12):
                    for u in range(12):
                        if ((a >> s & 1) & (b >> (12 + u) & 1)) ^ ((a >> (12 + u) & 1) & (b >> s & 1)):
                            Mj[s] ^= 1 << u
            if any(Mj):
                M = M or Mj
                assert Mj == M, "a group's garbage is not a single form"
                outs |= 1 << j
        M = list(M or [0] * 12)
        while any(M):  # rank-1 terms
            i = next(k for k in range(12) if M[k])
            m = M[i]
            c = m.bit_length() - 1
            l = sum(1 << k for k in range(12) if M[k] >> c & 1)
            for k in range(12):
                if l >> k & 1:
                    M[k] ^= m
            prods.append((l, m << 12, outs))
    for a, b, o in R:
        for j in range(24):
            if o >> j & 1:
                lin[j] ^= (a & b) & 0xFFFFFF
    print(f"# pair70_cancel{len(prods)}: the garbage of {path}, made once per scalar pair (d1, d2): pair70 for")
    print("# every word g, then this once with its outputs fanned out to every word's targets, gives")
    print("# t1 ^= g*d1, t2 ^= g*d2 exactly. Each of pair70's 14 groups (one GF(4) product of the")
    print("# construction) leaves a bilinear form of rank 2: 2 products l(d1) m(d2) a group; linear garbage as lin.")
    print("# Made by docs/dqi/tools/kern_tables.py cancel70. Check: kern_tables.py join <pair70> <this> times2K")
    print(f"kernel pair70-cancel{len(prods)}")
    print("regs d1:12 d2:12 g:12 t:24")
    print("target none")
    for a, b, o in prods:
        print(f"and {a:x} {b:x} {o:x}")
    for sbit in range(24):
        m = sum(1 << j for j in range(24) if lin[j] >> sbit & 1)
        if m:
            print(f"lin {1 << sbit:x} {m:x}")


def join(t1, t2, target):
    regs = next(l for l in open(t1) if l.startswith("regs"))
    print(f"# join of {t1} and {t2}")
    print(f"kernel join")
    print(regs.strip())
    print(f"target {target}")
    for t in (t1, t2):
        for l in open(t):
            if l.startswith(("and ", "lin ", "tmp ")):
                print(l.strip())


def norm42(path):
    rows = [l.split() for l in open(path) if l.startswith("and ")]
    assert len(rows) == 42
    print(f"# norm42: the norm L -> K, N(a + b y) = a^2 + a b + x^11 b^2, from the product table {path}")
    print("# made by docs/dqi/tools/kern_tables.py norm42; inputs a (bits 0-11) and b (bits 12-23), as in mulL")
    print("kernel norm-lk42")
    print("regs u:24 z:12")
    print("target normLK")
    for r in rows:
        print(" ".join(r))
    for j in range(12):
        print(f"lin {1 << j:x} {kmul(1 << j, 1 << j):x}")
        print(f"lin {1 << (12 + j):x} {kmul(KAPPA, kmul(1 << j, 1 << j)):x}")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "norm42":
        norm42(sys.argv[2])
    elif len(sys.argv) == 3 and sys.argv[1] == "cancel70":
        cancel70(sys.argv[2])
    elif len(sys.argv) == 5 and sys.argv[1] == "join":
        join(sys.argv[2], sys.argv[3], sys.argv[4])
    elif len(sys.argv) == 4 and sys.argv[1] == "from-d16":
        from_d16(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 3 and sys.argv[1] == "from-uvw":
        from_uvw(sys.argv[2])
    elif len(sys.argv) == 2:
        build(sys.argv[1])
    else:
        raise SystemExit(__doc__)
