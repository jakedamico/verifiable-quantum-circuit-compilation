#!/usr/bin/env python3
"""Pair sites: two consecutive products by one word, x*y1 and x*y2, re-emitted together from a
fused table (one word times two scalars, e.g. Tony Li's 70-term block against 2 x 42), proved.

    .venv/bin/python docs/dqi/tools/kpairs.py plan <pair ranges.txt> <pair table> <sites.txt>
    .venv/bin/python docs/dqi/tools/kpairs.py twin <table.tbl> > <pair table>

<pair ranges.txt> is gen_dqi_ranges' dump of candidate pairs (each range from the first Toffoli of
the first product to the last Toffoli of the second; ksites.py's sites file lists the products).
A pair table has rows `and A B O` with A, B hex masks over 36 inputs (x bits 0-11, y1 12-23,
y2 24-35) and O a hex mask over 24 outputs (z1 = x*y1 bits 0-11, z2 = x*y2 bits 12-23), all in
the standard basis of K (0x1053); `lin` rows are ignored (the plan adds the whole affine
difference as fixes). `twin` writes the trivial pair table, two copies of a 42-row product table
(84 rows): it tests the machinery and gains nothing.

The plan, per pair: run the combined range symbolically (ksites.Sym); the first 42 ANDs are the
first product, the rest the second; the shared operand space X is the one both products read;
each product is put in a field gauge (gf.field_gauge) with X in one common basis; the two gauges
must agree on x up to a constant and a Frobenius power (x2 = c x^(2^k)), which is absorbed into
the second product's y and output, both linear. The table's rows are then ANDs of entry forms,
pulled through L^-1 onto the exit wires; the range is emitted as its linear instructions, the
rows, and the affine difference as CX/X fixes (ksites `post` order), and the result is proved
equal to the base range on every input (ksites.same). sites.txt has ksites' format, so
gen_dqi_replay --ksub emits it; a pair site replaces both products' sites.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import ksites  # noqa: E402
from gf import field_gauge, kinv, kmul, ksq, mat_inv  # noqa: E402
from ksites import Span, Sym, affine_diff, bits, kparity, parse, rows_ops, same  # noqa: E402


def frob(a, k):
    return ksq(a, k % 12)


def orient(ands, X=None):
    """Two spaces (U, V) for a list of ANDs; with X given, every AND is put as (x form, other)."""
    U, V = Span(), Span()
    out = []
    for a, b in ands:
        if X is not None:
            if X.reduce(a)[0] != 0:
                a, b = b, a
            if X.reduce(a)[0] != 0:
                return None
            V.add(b)
            out.append((a, b))
            continue
        ra, rb = U.reduce(a)[0], V.reduce(b)[0]
        sa, sb = U.reduce(b)[0], V.reduce(a)[0]
        if (sa != 0) + (sb != 0) < (ra != 0) + (rb != 0):
            a, b = b, a
        U.add(a)
        V.add(b)
        out.append((a, b))
    return U, V, out


def same_space(A, B):
    return len(A.rows) == len(B.rows) and all(A.reduce(r[0])[0] == 0 for r in B.rows.values())


def coords(basis, f):
    sp = Span()
    for i, b in enumerate(basis):
        sp.add(b, 1 << i)
    r, tag = sp.reduce(f)
    assert r == 0
    return tag


def field_matrix(elems):
    """12 x 12 GF(2) matrix whose column i is the field element elems[i]."""
    m = np.zeros((12, 12), dtype=np.uint8)
    for i, e in enumerate(elems):
        for b in range(12):
            m[b, i] = e >> b & 1
    return m


def apply(m, v):
    out = 0
    for b in range(12):
        if kparity(int("".join(str(int(x)) for x in reversed(m[b])), 2) & v):
            out |= 1 << b
    return out


def analyze_pair(rng, n_first=42):
    first, end, depth, ops = rng
    s = Sym().run(ops, depth)
    if s.fault:
        return None, "not a sum of products: " + s.fault
    ands = [(a & ~1, b & ~1) for a, b in s.ands]
    if len(ands) != 2 * n_first:
        return None, f"{len(ands)} ANDs"
    oa, ob = orient(ands[:n_first]), orient(ands[n_first:])
    UA, VA, _ = oa
    UB, VB, _ = ob
    X = None
    for P in (UA, VA):
        for Q in (UB, VB):
            if same_space(P, Q):
                X = P
    if X is None or len(X.rows) != 12:
        return None, "no shared 12-dimensional operand"
    ra, rb = orient(ands[:n_first], X), orient(ands[n_first:], X)
    if ra is None or rb is None:
        return None, "an AND does not read the shared word"
    _, YA, partA = ra
    _, YB, partB = rb
    if len(YA.rows) != 12 or len(YB.rows) != 12:
        return None, "the other operands are not 12-dimensional"
    xb = [r[0] for r in X.rows.values()]
    ya = [r[0] for r in YA.rows.values()]
    yb = [r[0] for r in YB.rows.values()]
    termsA = [(coords(xb, a), coords(ya, b)) for a, b in partA]
    termsB = [(coords(xb, a), coords(yb, b)) for a, b in partB]
    terms = termsA + [(ca, cb) for ca, cb in termsB]

    def tensor(qmask):
        t = 0
        while qmask:
            lo = qmask & -qmask
            k = lo.bit_length() - 1
            qmask ^= lo
            ca, cb = terms[k]
            shift = 0 if k < n_first else 144
            for i in bits(ca):
                t ^= cb << (shift + 12 * i)
        return t

    wires = sorted(s.var, key=lambda w: s.var[w])
    n = len(wires)
    qt = {i: tensor(s.quad[w]) for i, w in enumerate(wires) if s.quad[w]}
    # outputs that are one product only: A-part (bits < 144) or B-part
    lowA, lowB = Span(), Span()
    for i, t in qt.items():
        lowA.add(t, 1 << i)
        lowB.add((t >> 144) | ((t & ((1 << 144) - 1)) << 144), 1 << i)
    WA = [(v, tag) for p, (v, tag) in lowA.rows.items() if p < 144]
    WB = [(v & ((1 << 144) - 1), tag) for p, (v, tag) in lowB.rows.items() if p < 144]
    if len(WA) != 12 or len(WB) != 12 or len(lowA.rows) != 24:
        return None, f"outputs {len(WA)} + {len(WB)} of {len(lowA.rows)}"

    def gauge(W):
        G = np.zeros((12, 12, 12), dtype=np.uint8)
        for wi, (t, _) in enumerate(W):
            for i in range(12):
                for j in range(12):
                    G[wi, i, j] = t >> (12 * i + j) & 1
        return field_gauge(G)

    gA, gB = gauge(WA), gauge(WB)
    if gA is None or gB is None:
        return None, "not field products"
    A1, B1, C1 = gA
    A2, B2, C2 = gB
    # x2 = phi(x1) with phi = A2 o A1^-1; it must be c * x^(2^k)
    A1inv = mat_inv(field_matrix(A1))

    def phi(e):
        return sum_elems(A2, apply(A1inv, e))

    c = phi(1)
    k_found = None
    for k in range(12):
        if all(phi(1 << b) == kmul(c, frob(1 << b, k)) for b in range(12)):
            k_found = k
            break
    if k_found is None or c == 0:
        return None, "the two products do not multiply the same word"
    # Linv and the exit map, as ksites' post order
    M = np.zeros((n, 2 * n), dtype=np.uint8)
    for i, w in enumerate(wires):
        for v in bits(s.lin[w] >> 1):
            M[i, v] = 1
        M[i, n + i] = 1
    for col in range(n):
        piv = next((r for r in range(col, n) if M[r, col]), None)
        M[[col, piv]] = M[[piv, col]]
        for r in range(n):
            if r != col and M[r, col]:
                M[r] ^= M[col]
    Linv = M[:, n:]
    Lv = [int("".join(str(int(x)) for x in reversed(Linv[v])), 2) for v in range(n)]
    cmask = 0
    for i, w in enumerate(wires):
        if s.lin[w] & 1:
            cmask |= 1 << i

    def to_exit(f):
        g = 0
        for v in bits(f >> 1):
            g ^= Lv[v]
        return g, kparity(g & cmask)

    targets = set(qt)
    for a, b in partA + partB:
        if any((to_exit(a)[0] | to_exit(b)[0]) >> i & 1 for i in targets):
            return None, "a product reads a wire the pair writes"
    return dict(s=s, wires=wires, xb=xb, ya=ya, yb=yb, A1=A1, B1=B1, C1=C1, A2=A2, B2=B2, C2=C2,
                c=c, k=k_found, WA=WA, WB=WB, qt=qt, to_exit=to_exit), ""


def sum_elems(E, u):
    acc = 0
    for i in range(12):
        if u >> i & 1:
            acc ^= E[i]
    return acc


def plan_pair(P, table, rng):
    wires, to_exit = P["wires"], P["to_exit"]
    xb, ya, yb = P["xb"], P["ya"], P["yb"]
    A1, B1, C1, B2, C2, c, k = P["A1"], P["B1"], P["C1"], P["B2"], P["C2"], P["c"], P["k"]
    # the second product's y, as the table sees it: y2 = Frob^-k(c * y'')
    B2t = [frob(kmul(c, e), 12 - k) for e in B2]
    xform = [0] * 12
    y1form = [0] * 12
    y2form = [0] * 12
    for b in range(12):
        for i in range(12):
            if A1[i] >> b & 1:
                xform[b] ^= xb[i]
            if B1[i] >> b & 1:
                y1form[b] ^= ya[i]
            if B2t[i] >> b & 1:
                y2form[b] ^= yb[i]
    C1inv, C2inv = mat_inv(field_matrix(C1)), mat_inv(field_matrix(C2))
    # every target wire in the basis WA + WB (24 coordinates)
    W = Span()
    for t, (v, _) in enumerate(P["WA"]):
        W.add(v, 1 << t)
    for t, (v, _) in enumerate(P["WB"]):
        W.add(v << 144, 1 << (12 + t))
    Mw = {}
    for i, t in P["qt"].items():
        r, tag = W.reduce(t)
        if r:
            return None, None
        Mw[i] = tag
    rows = []
    for amask, bmask, omask in table:
        fa = fb = 0
        for b in range(36):
            forms = xform if b < 12 else y1form if b < 24 else y2form
            if amask >> b & 1:
                fa ^= forms[b % 12]
            if bmask >> b & 1:
                fb ^= forms[b % 12]
        o1, o2 = omask & 0xfff, omask >> 12
        T1 = apply(C1inv, o1)
        T2 = apply(C2inv, frob(o2, k)) if o2 else 0
        rowT = T1 | T2 << 12
        tw = [wires[i] for i, m in Mw.items() if kparity(m & rowT)]
        ga, _ = to_exit(fa)
        gb, _ = to_exit(fb)
        if not tw or not ga or not gb:
            continue
        rows.append(([wires[i] for i in bits(ga)], [wires[i] for i in bits(gb)], tw))
    linear = [op for op in rng[3] if op[1] != "CCX"]
    d = affine_diff(Sym().run(rng[3], rng[2]), Sym().run(linear + rows_ops(rows), rng[2]))
    if d is None:
        return None, None
    fixes = []
    written = set(t for _, _, ts in rows for t in ts)
    for w, f in sorted(d.items()):
        g, cc = to_exit(f & ~1)
        cc ^= f & 1
        srcs = [wires[i] for i in bits(g)]
        if w in srcs or any(x in written for x in srcs):
            return None, None
        fixes.append((w, cc, srcs))
        written.add(w)
    return rows, fixes


def read_pair_table(path):
    rows = []
    for line in open(path):
        p = line.split("#")[0].split()
        if p and p[0] == "and":
            rows.append(tuple(int(x, 16) for x in p[1:4]))
    return rows


def main():
    cmd = sys.argv[1]
    if cmd == "twin":
        rows = ksites.read_table(sys.argv[2])
        print("# the trivial pair table: two copies of " + os.path.basename(sys.argv[2]) + " (x*y1, then x*y2)")
        print("kernel pair-twin\nregs x:12 y1:12 y2:12 z:24\ntarget mulKpair")
        for a, b, o in rows:
            print(f"and {a:x} {b << 12:x} {o:x}")
        for a, b, o in rows:
            print(f"and {a:x} {b << 24:x} {o << 12:x}")
    elif cmd == "plan":
        table = read_pair_table(sys.argv[3])
        out = open(sys.argv[4], "w")
        ok = bad = 0
        for rid, rng in parse(sys.argv[2]):
            P, why = analyze_pair(rng)
            if P is None:
                print(f"{rid}: {why}")
                bad += 1
                continue
            rows, fixes = plan_pair(P, table, rng)
            if rows is None:
                print(f"{rid}: no plan")
                bad += 1
                continue
            linear = [op for op in rng[3] if op[1] != "CCX"]
            new = linear + rows_ops(rows)
            for t, cc, srcs in fixes:
                for x in srcs:
                    new.append((0, "CX", [x, t], ""))
                if cc:
                    new.append((0, "X", [t], ""))
            good, why = same(Sym().run(rng[3], rng[2]), Sym().run(new, rng[2]))
            if not good:
                print(f"{rid}: the plan is not equal to the base ({why})")
                bad += 1
                continue
            ok += 1
            out.write(f"site {rid} {rng[0]} {rng[1]} {len(rows)} post\n")
            for la, lb, tw in rows:
                out.write("and " + " ".join(map(str, la)) + " | " + " ".join(map(str, lb)) + " | " +
                          " ".join(map(str, tw)) + "\n")
            for t, cc, srcs in fixes:
                out.write(f"fix {t} {cc} " + " ".join(map(str, srcs)) + "\n")
        out.close()
        print(f"{ok} pair sites planned and proved, {bad} left out -> {sys.argv[4]}")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
