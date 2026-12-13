#!/usr/bin/env python3
"""Product sites of a DQI netlist: which 42-Toffoli bursts are a plain product in GF(2^12), and
the same product written with another formula table, on the same wires, proved.

    .venv/bin/python docs/dqi/tools/ksites.py census <ranges.txt>
    .venv/bin/python docs/dqi/tools/ksites.py plan   <ranges.txt> <table.tbl> <sites.txt> [--affine]
    .venv/bin/python docs/dqi/tools/ksites.py prove  <ranges.txt of the base> <ranges.txt of the output>

<ranges.txt> is gen_dqi_ranges' dump of the bursts (one range a burst, from its first Toffoli to
its last). Within such a range R every instruction must be X, CX, SWAP or CCX with no classical
condition active, or a classical bit operation (which commutes with them). Then R acts on the
wires it touches as

    s' = L s + c + Q(s),   Q_w(s) = sum over the ANDs k added to wire w of  A_k(s) B_k(s),

with L linear (the CX/SWAP network), c constant (X gates), A_k, B_k linear forms of the entry
values, provided no AND reads a wire an earlier AND of R wrote ("ANDs feed ANDs": not a sum of
products). `census` classifies every range: which are a product of two 12-dimensional words into
exactly 12 output dimensions (a plain product in GF(2^12) in some bases: gf.field_gauge finds
them), which have more output dimensions (a product that leaves raw by-products, as the norm
of an inversion does), and which are something else.

`plan` writes, for every plain product site, the replacement: the table's rows as ANDs of
forms of the ENTRY wires added to wires chosen so that

    terms first, then R's own linear instructions in order  ==  R

(the terms add X(s) = L^-1 Q(s); then L(s + X(s)) + c = L s + c + Q(s)). A site where a wire
the terms add to is also read by a form is left out. Each planned site is proved by running the
replacement through the same symbolic simulation: equal linear part and equal quadratic
polynomial on every wire (exact, every input; the block's unitary is then the same permutation).
sites.txt is what gen_dqi_replay --ksub reads:

    site <id> <first> <end> <rows> <pre|post>
    and <wire list of form A> | <wire list of form B> | <wire list of the targets>   (rows lines)
    fix <target wire> <constant 0|1> <source wires>

Order `pre`: rows, fixes, then R's own non-Toffoli instructions. Order `post` (for a site where
the first order would read a wire it writes): R's non-Toffoli instructions first, then the rows on
the exit wires (forms pulled back through L^-1), then the fixes, which the plan computes as the
affine difference between the base range and the rest of the replacement.

An "affine product" is a product whose controls an X complements just before a CCX: its
linear leftover is added by the fix lines (CX from each source wire, X for the constant).

`prove` reads the ranges of an emitted circuit (gen_dqi_replay prints where each patch landed)
and proves each against the base's range of the same id, the same way.
"""
import collections
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from gf import check_gauge, field_gauge  # noqa: E402

LINEAR = {"X", "CX", "SWAP"}
CLASSICAL = {"BIT_STORE0", "BIT_STORE1", "BIT_INVERT", "BIT_STORE0_IF", "BIT_STORE1_IF", "BIT_INVERT_IF",
             "PUSH_CONDITION", "POP_CONDITION", "INFO_TAG", "NEG", "NEG_IF"}


def parse(path):
    """Yields (id, (first, end, depth, [(index, op, [qubits], '')...])) one range at a time."""
    cur = None
    rid = None
    with open(path) as f:
        for line in f:
            if line.startswith("#"):
                if cur is not None:
                    yield rid, cur
                _, rid, first, end, depth = line.split()
                cur = (int(first), int(end), int(depth), [])
                continue
            parts = line.split()
            qs = [int(p[1:]) for p in parts[2:] if p.startswith("q")]
            op = parts[1]
            if " if b" in line and op not in CLASSICAL:
                op += "_IF"      # the dump prints CX_IF as `CX ... if bN`: keep the condition
            cur[3].append((int(parts[0]), op, qs, ""))
    if cur is not None:
        yield rid, cur


class Sym:
    """Symbolic run of a range: every wire as (affine form of the entry values, set of ANDs)."""

    CONST = 1      # bit 0 of a form is the constant; entry variable v is bit v + 1

    def __init__(self):
        self.var = {}          # wire -> variable index
        self.lin = {}          # wire -> form (int)
        self.quad = {}         # wire -> int mask over AND indices
        self.ands = []         # (form A, form B)
        self.fault = None
        self.depth = 0

    def touch(self, w):
        if w not in self.var:
            v = len(self.var)
            self.var[w] = v
            self.lin[w] = 1 << (v + 1)
            self.quad[w] = 0

    def run(self, ops, depth=0):
        self.depth = depth
        for k, op, qs, text in ops:
            if op in ("PUSH_CONDITION",):
                self.depth += 1
                continue
            if op in ("POP_CONDITION",):
                self.depth -= 1
                continue
            if op in CLASSICAL:
                continue
            if self.depth:
                self.fault = f"conditional quantum instruction at {k}"
                return self
            for w in qs:
                self.touch(w)
            if op == "CX":
                c, t = qs
                self.lin[t] ^= self.lin[c]
                self.quad[t] ^= self.quad[c]
            elif op == "SWAP":
                a, b = qs
                self.lin[a], self.lin[b] = self.lin[b], self.lin[a]
                self.quad[a], self.quad[b] = self.quad[b], self.quad[a]
            elif op == "X":
                self.lin[qs[0]] ^= self.CONST
            elif op == "CCX":
                a, b, t = qs
                if self.quad[a] or self.quad[b]:
                    self.fault = f"an AND reads an earlier AND at {k}"
                    return self
                self.ands.append((self.lin[a], self.lin[b]))
                self.quad[t] ^= 1 << (len(self.ands) - 1)
            else:
                self.fault = f"{op} at {k}"
                return self
        return self

    def poly(self, w, varmap=None):
        """The quadratic part of wire w as a canonical pair (alternating rows, diagonal + linear
        contributions), over the entry variables (renamed through varmap if given)."""
        rows = collections.defaultdict(int)
        lin = 0
        q = self.quad[w]
        while q:
            low = q & -q
            a, b = self.ands[low.bit_length() - 1]
            q ^= low
            if varmap:
                a, b = varmap(a), varmap(b)
            # constants: (a0 + a')(b0 + b') = a0 b0 + a0 b' + b0 a' + a' b'
            a0, b0 = a & 1, b & 1
            a, b = a & ~1, b & ~1
            if a0 and b0:
                lin ^= 1
            if a0:
                lin ^= b
            if b0:
                lin ^= a
            x = a
            while x:
                lo = x & -x
                rows[lo.bit_length() - 1] ^= b
                x ^= lo
        # x_i x_j for i != j: alternating part; x_i x_i = x_i: diagonal to linear
        alt = {}
        for i, r in rows.items():
            if r >> i & 1:
                lin ^= 1 << i
                r ^= 1 << i
            alt[i] = alt.get(i, 0) ^ r
        # symmetrize: coefficient of x_i x_j (i < j) = M_ij + M_ji
        sym = collections.defaultdict(int)
        for i, r in alt.items():
            x = r
            while x:
                lo = x & -x
                j = lo.bit_length() - 1
                x ^= lo
                a, b = (i, j) if i < j else (j, i)
                sym[a] ^= 1 << b
        return frozenset((i, r) for i, r in sym.items() if r), lin


def bits(x):
    out = []
    while x:
        lo = x & -x
        out.append(lo.bit_length() - 1)
        x ^= lo
    return out


class Span:
    def __init__(self):
        self.rows = {}

    def reduce(self, v, tag=0):
        while v:
            p = v.bit_length() - 1
            r = self.rows.get(p)
            if r is None:
                return v, tag
            v ^= r[0]
            tag ^= r[1]
        return 0, tag

    def add(self, v, tag=0):
        v, tag = self.reduce(v, tag)
        if v:
            self.rows[v.bit_length() - 1] = (v, tag)
            return True
        return False


def analyze(rid, rng):
    first, end, depth, ops = rng
    s = Sym().run(ops, depth)
    info = {"id": rid, "first": first, "end": end, "ands": len(s.ands)}
    if s.fault:
        info["kind"] = "not a sum of products: " + s.fault.split(" at ")[0]
        return info, s
    # an X before a CCX makes a control affine: (a + al)(b + be) = ab + al b + be a + al be.
    # The products of the linear parts are the product; the rest is linear and is emitted as CX/X.
    affine = any((a | b) & 1 for a, b in s.ands)
    lin_k = []
    for a, b in s.ands:
        al, be, a0, b0 = a & 1, b & 1, a & ~1, b & ~1
        lin_k.append((b0 if al else 0) ^ (a0 if be else 0) ^ (al & be))
    stripped = [(a & ~1, b & ~1) for a, b in s.ands]
    # orient the ANDs into two operand spaces
    U, V = Span(), Span()
    orient = []
    for a, b in stripped:
        ra, rb = U.reduce(a)[0], V.reduce(b)[0]
        sa, sb = U.reduce(b)[0], V.reduce(a)[0]
        if (sa != 0) + (sb != 0) < (ra != 0) + (rb != 0):
            a, b = b, a
        U.add(a)
        V.add(b)
        orient.append((a, b))
    info["dimU"], info["dimV"] = len(U.rows), len(V.rows)
    targets = [w for w in s.quad if s.quad[w]]
    info["targets"] = len(targets)
    if (info["dimU"], info["dimV"]) != (12, 12):
        info["kind"] = f"operands {info['dimU']} x {info['dimV']}"
        return info, s
    # bases of U and V (as forms), coordinates of each AND's forms in them
    ubasis = [r[0] for r in U.rows.values()]
    vbasis = [r[0] for r in V.rows.values()]

    def coords(basis, f):
        sp = Span()
        for i, b in enumerate(basis):
            sp.add(b, 1 << i)
        r, tag = sp.reduce(f)
        assert r == 0
        return tag

    terms = [(coords(ubasis, a), coords(vbasis, b)) for a, b in orient]
    # the tensor of every wire's quadratic part: 144 bits (i * 12 + j)
    def tensor_of_mask(qmask):
        t = 0
        while qmask:
            lo = qmask & -qmask
            ca, cb = terms[lo.bit_length() - 1]
            qmask ^= lo
            for i in bits(ca):
                t ^= cb << (12 * i)
        return t

    # L (linear part, no constant): row i = which entry variables feed exit wire wires[i]
    wires = sorted(s.var, key=lambda w: s.var[w])
    n = len(wires)
    Lrows = [(s.lin[w] >> 1) for w in wires]

    # Q as a vector over the exit wires (index = position in `wires`)
    qt = {i: tensor_of_mask(s.quad[w]) for i, w in enumerate(wires) if s.quad[w]}
    # X = L^-1 Q: invert L ([L | I] -> [I | L^-1])
    M = np.zeros((n, 2 * n), dtype=np.uint8)
    for i, r in enumerate(Lrows):
        for v in bits(r):
            M[i, v] = 1
        M[i, n + i] = 1
    for col in range(n):
        piv = next((r for r in range(col, n) if M[r, col]), None)
        M[[col, piv]] = M[[piv, col]]
        for r in range(n):
            if r != col and M[r, col]:
                M[r] ^= M[col]
    Linv = M[:, n:]                                   # Linv[v][i]: X_v = sum_i Linv[v][i] Q_i
    # the linear leftovers of affine controls, on the exit wires, then pulled back the same way
    lx = {}
    for i, w in enumerate(wires):
        q, f = s.quad[w], 0
        while q:
            lo = q & -q
            f ^= lin_k[lo.bit_length() - 1]
            q ^= lo
        if f:
            lx[i] = f
    Y = {}
    for v in range(n):
        f = 0
        for i in np.nonzero(Linv[v])[0]:
            f ^= lx.get(int(i), 0)
        if f:
            Y[v] = f                                  # affine form added to wire wires[v] before L
    X = {}
    for v in range(n):
        t = 0
        for i in np.nonzero(Linv[v])[0]:
            t ^= qt.get(int(i), 0)
        if t:
            X[v] = t                                  # tensor added to wire wires[v] before L
    xs = Span()
    for v, t in X.items():
        xs.add(t)
    info["out_dims"] = len(xs.rows)
    if info["out_dims"] != 12:
        info["kind"] = f"product with {info['out_dims']} output dimensions"
        return info, s
    support = 0
    for a, b in orient:
        support |= a | b
    mode = "pre"
    if any(support >> (v + 1) & 1 for v in X):
        mode = "post"
    written = set(X) | set(Y)
    for v, f in Y.items():
        if any(f >> (u + 1) & 1 for u in written):
            mode = "post"
    if mode == "post":
        # the other order: R's linear instructions first, then the rows on the exit wires (the
        # forms pulled through L^-1), then the affine difference as fixes (plan_post)
        cmask = 0
        for i, w in enumerate(wires):
            if s.lin[w] & 1:
                cmask |= 1 << i
        Lv = [int("".join(str(int(x)) for x in reversed(Linv[v])), 2) for v in range(n)]

        def to_exit(f):
            g = 0
            for v in bits(f >> 1):
                g ^= Lv[v]
            return g, kparity(g & cmask)

        X = {i: t for i, t in qt.items()}
        targets = set(X)
        for a, b in orient:
            if any((to_exit(a)[0] | to_exit(b)[0]) >> i & 1 for i in targets):
                info["kind"] = "product in place (both orders read a written wire)"
                return info, s
        info["to_exit"] = to_exit
        info["mode"] = "post"
        Y = {}
    # field gauge on 12 independent outputs
    pick = []
    ps = Span()
    for v, t in sorted(X.items()):
        if ps.add(t):
            pick.append(v)
    G = np.zeros((12, 12, 12), dtype=np.uint8)
    for wi, v in enumerate(pick):
        t = X[v]
        for i in range(12):
            for j in range(12):
                G[wi, i, j] = t >> (12 * i + j) & 1
    fg = field_gauge(G)
    if fg is None or not check_gauge(G, *fg):
        info["kind"] = "12 x 12 -> 12 but not a field product"
        return info, s
    info["kind"] = "affine product" if affine else "plain product"
    info.setdefault("mode", "pre")
    info["plan"] = (ubasis, vbasis, fg, pick, X, wires, Y)
    return info, s


def kparity(x):
    return bin(x).count("1") & 1


def plan_site(info, table):
    """The table's rows as (form A, form B, target wires) over the entry wires of the site."""
    ubasis, vbasis, (A, B, C), pick, X, wires, Y = info["plan"]
    # C: field elements of the W basis (the picked outputs). P = sum_t T_t C_t -> T = Cinv P
    Cm = np.zeros((12, 12), dtype=np.uint8)
    for t in range(12):
        for b in range(12):
            Cm[b, t] = C[t] >> b & 1
    from gf import mat_inv
    Cinv = mat_inv(Cm)
    # every target wire's tensor in the W basis: X_v = sum_t M[v][t] W_t
    ws = Span()
    for t, v in enumerate(pick):
        ws.add(X[v], 1 << t)
    Mv = {}
    for v, tv in X.items():
        r, tag = ws.reduce(tv)
        assert r == 0
        Mv[v] = tag
    rows = []
    for ax, by, o in table:
        fa = 0
        for i in range(12):
            if kparity(ax & A[i]):
                fa ^= ubasis[i]
        fb = 0
        for j in range(12):
            if kparity(by & B[j]):
                fb ^= vbasis[j]
        tmask = 0
        for t in range(12):
            if kparity(int("".join(str(int(Cinv[t, b])) for b in reversed(range(12))), 2) & o):
                tmask |= 1 << t
        targets = [wires[v] for v, m in Mv.items() if kparity(m & tmask)]
        if not targets or not fa or not fb:
            continue
        rows.append((fa, fb, targets))
    return rows


def form_wires(form, wires):
    return [wires[v] for v in bits(form >> 1)]


def fixes_of(Y, wires):
    """(target wire, constant, [source wires]) for each affine form added before L."""
    return [(wires[v], f & 1, form_wires(f, wires)) for v, f in sorted(Y.items())]


def emit_ops(rows, ops, wires, fixes=()):
    """The replacement as instructions (the same text form as the dump): every row as Tony Li's
    product_term (load the two forms onto one wire each, CCX into a pivot target fanned out,
    unload), then the linear fixes (CX from each source, X for a constant), then R's own
    non-Toffoli instructions in order."""
    out = []
    for fa, fb, targets in rows:
        lhs = set(form_wires(fa, wires))
        rhs = set(form_wires(fb, wires))
        a = min(lhs)
        if a in rhs:
            rhs = rhs ^ (lhs - {a})
        b = min(rhs - {a})
        t = min(targets)
        setup = [(x, a) for x in sorted(lhs - {a})] + [(x, b) for x in sorted(rhs - {b})] + \
                [(t, d) for d in sorted(set(targets) - {t})]
        for x, y in setup:
            out.append((0, "CX", [x, y], ""))
        out.append((0, "CCX", [a, b, t], ""))
        for x, y in reversed(setup):
            out.append((0, "CX", [x, y], ""))
    for t, c, srcs in fixes:
        for x in srcs:
            out.append((0, "CX", [x, t], ""))
        if c:
            out.append((0, "X", [t], ""))
    for op in ops:
        if op[1] != "CCX":
            out.append(op)
    return out


def affine_diff(s1, s2):
    """{wire: affine form over s1's entry variables} by which s1's map exceeds s2's on each wire,
    or None if their quadratic parts differ anywhere."""
    ws = set(s1.var) | set(s2.var)
    for w in ws:
        s1.touch(w)
        s2.touch(w)
    ren = {s2.var[w] + 1: s1.var[w] + 1 for w in ws}

    def vm(f):
        out = f & 1
        for b in bits(f >> 1):
            out |= 1 << ren[b + 1]
        return out

    out = {}
    for w in ws:
        alt1, lin1 = s1.poly(w)
        alt2, lin2 = s2.poly(w, vm)
        if alt1 != alt2:
            return None
        d = (s1.lin[w] ^ lin1) ^ (vm(s2.lin[w]) ^ lin2)
        if d:
            out[w] = d
    return out


def plan_post(info, rng, table):
    """Rows and fixes for the order: R's linear instructions, rows on exit wires, fixes."""
    wires = info["plan"][5]
    to_exit = info["to_exit"]
    rows_entry = plan_site(info, table)
    rows = []
    for fa, fb, targets in rows_entry:
        ga, _ = to_exit(fa)
        gb, _ = to_exit(fb)
        rows.append(([wires[i] for i in bits(ga)], [wires[i] for i in bits(gb)], targets))
    linear = [op for op in rng[3] if op[1] != "CCX"]
    part = linear + rows_ops(rows)
    d = affine_diff(Sym().run(rng[3], rng[2]), Sym().run(part, rng[2]))
    if d is None:
        return None, None
    s0 = Sym().run(rng[3], rng[2])
    vindex = {v: w for w, v in s0.var.items()}
    fixes = []
    written = set(t for _, _, ts in rows for t in ts)
    for w, f in sorted(d.items()):
        # f over entry variables -> over the exit values the wires hold when the fixes run
        g, c = to_exit(f & ~1)
        c ^= f & 1
        srcs = [wires[i] for i in bits(g)]
        if w in srcs or any(x in written for x in srcs):
            return None, None
        fixes.append((w, c, srcs))
        written.add(w)
    return rows, fixes


def rows_ops(rows):
    """Rows given as wire lists, as instructions (Tony Li's product_term)."""
    out = []
    for lhs, rhs, targets in rows:
        lhs, rhs = set(lhs), set(rhs)
        a = min(lhs)
        if a in rhs:
            rhs = rhs ^ (lhs - {a})
        b = min(rhs - {a})
        t = min(targets)
        setup = [(x, a) for x in sorted(lhs - {a})] + [(x, b) for x in sorted(rhs - {b})] + \
                [(t, d) for d in sorted(set(targets) - {t})]
        for x, y in setup:
            out.append((0, "CX", [x, y], ""))
        out.append((0, "CCX", [a, b, t], ""))
        for x, y in reversed(setup):
            out.append((0, "CX", [x, y], ""))
    return out


def same(s1, s2):
    """Equal maps on every wire either touches (entry variables matched by wire)."""
    ws = set(s1.var) | set(s2.var)
    for w in ws:
        s1.touch(w)
        s2.touch(w)
    # rename s2's variables to s1's
    ren = {s2.var[w] + 1: s1.var[w] + 1 for w in ws}

    def vm(f):
        out = f & 1
        for b in bits(f >> 1):
            out |= 1 << ren[b + 1]
        return out

    for w in ws:
        # the whole polynomial of the wire: its degree-2 part, and its affine part, which is the
        # wire's own affine form plus what its ANDs contribute (x x = x, constants)
        alt1, lin1 = s1.poly(w)
        alt2, lin2 = s2.poly(w, vm)
        if alt1 != alt2:
            return False, f"quadratic part of q{w}"
        if s1.lin[w] ^ lin1 != vm(s2.lin[w]) ^ lin2:
            return False, f"affine part of q{w}"
    return True, ""


def read_table(path):
    rows = []
    for line in open(path):
        line = line.split("#")[0].split()
        if line and line[0] == "and":
            a, b, o = (int(x, 16) for x in line[1:4])
            rows.append((a & 0xfff, b >> 12, o))
        elif line and line[0] in ("tmp", "lin"):
            raise SystemExit("ksites: tables with tmp or lin rows are not supported")
    return rows


def main():
    cmd = sys.argv[1]
    if cmd == "census":
        kinds = collections.Counter()
        tof = collections.Counter()
        for rid, rng in parse(sys.argv[2]):
            info, _ = analyze(rid, rng)
            kinds[info["kind"]] += 1
            tof[info["kind"]] += info["ands"]
        for k, m in kinds.most_common():
            print(f"{m:6d} sites, {tof[k]:7d} Toffolis: {k}")
    elif cmd == "plan":
        table = read_table(sys.argv[3])
        kinds_wanted = {"plain product"} | ({"affine product"} if "--affine" in sys.argv else set())
        out = open(sys.argv[4], "w")
        n_ok = n_bad = 0
        for rid, rng in parse(sys.argv[2]):
            info, s = analyze(rid, rng)
            if info["kind"] not in kinds_wanted:
                continue
            wires = info["plan"][5]
            if info.get("mode") == "post":
                rows_w, fixes = plan_post(info, rng, table)
                if rows_w is None:
                    n_bad += 1
                    print(f"{rid}: no plan in the post order; left out")
                    continue
                linear = [op for op in rng[3] if op[1] != "CCX"]
                new = linear + rows_ops(rows_w)
                for t, c, srcs in fixes:
                    for x in srcs:
                        new.append((0, "CX", [x, t], ""))
                    if c:
                        new.append((0, "X", [t], ""))
            else:
                rows = plan_site(info, table)
                fixes = fixes_of(info["plan"][6], wires)
                new = emit_ops(rows, rng[3], wires, fixes)
                rows_w = [(form_wires(fa, wires), form_wires(fb, wires), targets) for fa, fb, targets in rows]
            s2 = Sym().run(new, rng[2])
            ok, why = same(Sym().run(rng[3], rng[2]), s2) if not s2.fault else (False, s2.fault)
            if not ok:
                n_bad += 1
                print(f"{rid}: the plan is not equal to the base ({why}); left out")
                continue
            n_ok += 1
            order = info.get("mode", "pre")
            out.write(f"site {rid} {rng[0]} {rng[1]} {len(rows_w)} {order}\n")
            for la, lb, targets in rows_w:
                out.write("and " + " ".join(map(str, la)) + " | " + " ".join(map(str, lb)) + " | " +
                          " ".join(map(str, targets)) + "\n")
            for t, c, srcs in fixes:
                out.write(f"fix {t} {c} " + " ".join(map(str, srcs)) + "\n")
        out.close()
        print(f"{n_ok} sites planned and proved, {n_bad} left out -> {sys.argv[4]}")
    elif cmd == "prove":
        base = parse(sys.argv[2])
        ok = bad = 0
        for rid, rng in parse(sys.argv[3]):
            brng = None
            for bid, b in base:
                if bid == rid:
                    brng = b
                    break
            if brng is None:
                print(f"{rid}: no base range (the two files must list ranges in the same order)")
                bad += 1
                break
            good, why = same(Sym().run(brng[3], brng[2]), Sym().run(rng[3], rng[2]))
            if good:
                ok += 1
            else:
                bad += 1
                print(f"{rid}: differs ({why})")
        print(f"{ok} ranges equal to the base, {bad} not")
        sys.exit(1 if bad else 0)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
