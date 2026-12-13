#!/usr/bin/env python3
"""Is there a circuit with K ANDs, an AND free to read other ANDs, for a small field kernel?

    xag_sat.py <target> <K> [--quadratic] [--timeout SECONDS] [--threads N] [--keep FILE.cnf]
                            [--dont-care-zero] [--seed N] [--rep I] [--solver cadical|kissat|cms] [--layers a,b,..]
    xag_sat.py <target> 0 --orbits      the first gate's possible spaces up to the target's symmetries

--layers a,b,.. (sizes adding up to K): a gate reads inputs and gates of earlier layers only, and
the gates of a layer are sorted (they commute); a search over a circuit shape, e.g. a tower.
--fix FILE [--fix-count N] fixes the first N gates to those of a JSON result of this tool
(its "gates"): a large-neighbourhood search keeps a prefix and asks for the rest.
Targets: mul<k> (GF(2^k) product), inv<k> (inverse, 0 to 0), pow<k>_<e> (x^e in GF(2^k)),\ndiv<k> ((N, u) -> u / N), divp<k> ((N, u1, u2) -> (u1 / N, u2 / N)); division by 0 gives 0;\nmulsh<k> ((a, b, c) -> (a b, a c)), mulsh<n>_<k> (a, b_1..b_n -> a b_1, .., a b_n).
--garbage a|b: the outputs may differ from the target by any function of a alone (a) or of
the b's alone (b): a kernel whose garbage is paid once for every product sharing that operand.
--split (with --quadratic): bilinear, side 0 reads a, side 1 the b's.

With --rep I the first gate is fixed to the I-th of those spaces: a circuit with K ANDs exists
iff one of the instances --rep 0, 1, .. is SAT (the symmetries move any first gate to one).

Targets: mul<k> (product in GF(2^k): 2k inputs, k outputs), inv<k> (inverse in GF(2^k), 0 to 0),
sq<k>x (x -> x^(2^j+1) kernels are quadratic and not listed: use mul).

The model is the general one (multiplicative complexity): K AND gates in a row, each ANDs two
XORs of inputs and of EARLIER gates; every output is an XOR of inputs and gates. Constants are
not needed (they move to the outputs). With --quadratic a gate may read inputs only: the
model of every public multiplier ("sum of products of forms"), for comparison on the same
instance. The instance is written as CNF with native XOR lines and handed to cryptominisat5
(kit/README.md, "Solvers"). A model is decoded and checked on every input before it is
reported; UNSAT is the solver's word.

Prints one JSON line: target, K, model, result (SAT / UNSAT / UNKNOWN), seconds, and for SAT
the gates as masks over (inputs, earlier gates) and the outputs as masks over (inputs, gates).

Run anything longer than a few seconds through the queue: ./q --long -n 1 -- ...
"""
import json
import os
import subprocess
import sys
import tempfile
import time

POLY = {2: 0b111, 3: 0b1011, 4: 0b10011, 5: 0b100101, 6: 0b1000011, 7: 0b10001001, 8: 0b100011101}


def gf_mul(a, b, k):
    r = 0
    for i in range(k):
        if b >> i & 1:
            r ^= a << i
    for i in range(2 * k - 2, k - 1, -1):
        if r >> i & 1:
            r ^= POLY[k] << (i - k)
    return r


def gf_pow(a, e, k):
    r, b = 1, a
    if a == 0:
        return 0 if e else 1
    while e:
        if e & 1:
            r = gf_mul(r, b, k)
        b = gf_mul(b, b, k)
        e >>= 1
    return r


def gf_inv(a, k):
    if a == 0:
        return 0
    r, e, b = 1, (1 << k) - 2, a
    while e:
        if e & 1:
            r = gf_mul(r, b, k)
        b = gf_mul(b, b, k)
        e >>= 1
    return r


def mat_of(fn, n):
    """Columns of a GF(2)-linear map on n bits: images of the unit vectors."""
    return [fn(1 << i) for i in range(n)]


def symmetries_shn(name):
    nn, k = map(int, name[5:].split("_"))
    lo = (1 << k) - 1
    N = (nn + 1) * k
    def parts(v):
        return [(v >> (k * i)) & lo for i in range(nn + 1)]
    def join(ps):
        return sum(p << (k * i) for i, p in enumerate(ps))
    gens = [mat_of(lambda v: join([gf_mul(parts(v)[0], 2, k)] + parts(v)[1:]), N),
            mat_of(lambda v: join(parts(v)[:1] + [gf_mul(parts(v)[1], 2, k)] + parts(v)[2:]), N),
            mat_of(lambda v: join([gf_mul(p, p, k) for p in parts(v)]), N)]
    if nn >= 2:
        gens.append(mat_of(lambda v: join(parts(v)[:1] + parts(v)[2:] + parts(v)[1:2]), N))  # cycle the b's
        gens.append(mat_of(lambda v: join(parts(v)[:1] + [parts(v)[1] ^ parts(v)[2]] + parts(v)[2:]), N))
    return N, gens


def symmetries(name):
    """Input-side linear maps g with f(g(x)) = (an invertible linear map of) f(x): the first
    gate can be moved by them. Each is a list of columns."""
    if name.startswith("mulsh") and "_" in name:
        return symmetries_shn(name)
    if name.startswith("divp") or name.startswith("mulsh"):
        k = int(name[5:]) if name.startswith("mulsh") else int(name[4:])
        lo = (1 << k) - 1
        def part(v, i):
            return (v >> (k * i)) & lo
        def join(a, b, c):
            return a | (b << k) | (c << (2 * k))
        gens = [mat_of(lambda v: join(gf_mul(part(v, 0), 2, k), part(v, 1), part(v, 2)), 3 * k),
                mat_of(lambda v: join(part(v, 0), gf_mul(part(v, 1), 2, k), part(v, 2)), 3 * k),
                mat_of(lambda v: join(part(v, 0), part(v, 2), part(v, 1)), 3 * k),
                mat_of(lambda v: join(part(v, 0), part(v, 1) ^ part(v, 2), part(v, 2)), 3 * k),
                mat_of(lambda v: join(gf_mul(part(v, 0), part(v, 0), k), gf_mul(part(v, 1), part(v, 1), k),
                                      gf_mul(part(v, 2), part(v, 2), k)), 3 * k)]
        return 3 * k, gens
    if name.startswith("mul"):
        k = int(name[3:])
        prim = 2
        lo = (1 << k) - 1
        gens = [mat_of(lambda v: gf_mul(v & lo, prim, k) | ((v >> k) << k), 2 * k),
                mat_of(lambda v: (v & lo) | (gf_mul(v >> k, prim, k) << k), 2 * k),
                mat_of(lambda v: gf_mul(v & lo, v & lo, k) | (gf_mul(v >> k, v >> k, k) << k), 2 * k),
                mat_of(lambda v: (v >> k) | ((v & lo) << k), 2 * k)]
        return 2 * k, gens
    if name.startswith("inv"):
        k = int(name[3:])
        return k, [mat_of(lambda v: gf_mul(v, 2, k), k), mat_of(lambda v: gf_mul(v, v, k), k)]
    if name.startswith("div"):
        k = int(name[3:])
        lo = (1 << k) - 1
        gens = [mat_of(lambda v: gf_mul(v & lo, 2, k) | ((v >> k) << k), 2 * k),
                mat_of(lambda v: (v & lo) | (gf_mul(v >> k, 2, k) << k), 2 * k),
                mat_of(lambda v: gf_mul(v & lo, v & lo, k) | (gf_mul(v >> k, v >> k, k) << k), 2 * k)]
        return 2 * k, gens
    raise SystemExit(f"no symmetries for {name}")


def apply_cols(cols, v):
    r = 0
    i = 0
    while v:
        if v & 1:
            r ^= cols[i]
        v >>= 1
        i += 1
    return r


def form_image(cols, n, form):
    """A form l (mask over inputs) composed with g: l(g(x)) as a mask over x."""
    r = 0
    for i in range(n):
        if bin(form & cols[i]).count("1") & 1:
            r |= 1 << i
    return r


def reduced_pair(a, b):
    """The reduced basis (lower leading bit first) of span(a, b) over GF(2)."""
    if a.bit_length() > b.bit_length():
        a, b = b, a
    if a.bit_length() == b.bit_length():
        b ^= a
        if a.bit_length() < b.bit_length():
            a, b = b, a
        if a.bit_length() > b.bit_length():
            a, b = b, a
    if a and (b >> (a.bit_length() - 1)) & 1:
        b ^= a
    return a, b


def first_gate_orbits(name):
    """Representatives of the 2-dimensional spaces of input forms up to the target's symmetries."""
    n, gens = symmetries(name)
    def key(a, b):
        return tuple(sorted((a, b, a ^ b)))
    seen = {}
    reps = []
    for a in range(1, 1 << n):
        for b in range(a + 1, 1 << n):
            k0 = key(a, b)
            if k0 in seen:
                continue
            reps.append(reduced_pair(a, b))
            stack = [(a, b)]
            seen[k0] = len(reps) - 1
            while stack:
                x, y = stack.pop()
                for g in gens:
                    x2, y2 = form_image(g, n, x), form_image(g, n, y)
                    k2 = key(x2, y2)
                    if k2 not in seen:
                        seen[k2] = len(reps) - 1
                        stack.append((x2, y2))
    return reps


def target(name):
    if name.startswith("mulsh") and "_" in name:  # a, b_1..b_n -> (a b_1, .., a b_n)
        nn, k = map(int, name[5:].split("_"))
        lo = (1 << k) - 1
        def f(x):
            a, out = x & lo, 0
            for i in range(nn):
                out |= gf_mul(a, (x >> (k * (i + 1))) & lo, k) << (k * i)
            return out
        return (nn + 1) * k, nn * k, f
    if name.startswith("mulsh"):  # (a, b, c) -> (a b, a c): one element times two
        k = int(name[5:])
        lo = (1 << k) - 1
        return 3 * k, 2 * k, lambda x: gf_mul(x & lo, (x >> k) & lo, k) | (gf_mul(x & lo, x >> (2 * k), k) << k)
    if name.startswith("mul"):
        k = int(name[3:])
        return 2 * k, k, lambda x: gf_mul(x & ((1 << k) - 1), x >> k, k)
    if name.startswith("inv"):
        k = int(name[3:])
        return k, k, lambda x: gf_inv(x, k)
    if name.startswith("pow"):
        k, e = map(int, name[3:].split("_"))
        return k, k, lambda x: gf_pow(x, e, k)
    if name.startswith("divp"):  # (N, u1, u2) -> (u1 / N, u2 / N), 0 when N = 0
        k = int(name[4:])
        lo = (1 << k) - 1
        def f(x):
            inv = gf_inv(x & lo, k)
            return gf_mul((x >> k) & lo, inv, k) | (gf_mul(x >> (2 * k), inv, k) << k)
        return 3 * k, 2 * k, f
    if name.startswith("div"):  # (N, u) -> u / N, 0 when N = 0
        k = int(name[3:])
        lo = (1 << k) - 1
        return 2 * k, k, lambda x: gf_mul(x >> k, gf_inv(x & lo, k), k)
    raise SystemExit(f"unknown target {name}")


class Cnf:
    def __init__(self):
        self.n = 0
        self.lines = []

    def var(self):
        self.n += 1
        return self.n

    def clause(self, *lits):
        self.lines.append(" ".join(map(str, lits)) + " 0")

    def xor(self, vs, rhs):
        """XOR of the variables vs equals rhs (0 or 1)."""
        vs = list(vs)
        if not vs:
            if rhs:
                self.clause()  # empty clause: unsatisfiable
            return
        first = vs[0] if rhs else -vs[0]
        self.lines.append("x" + " ".join(map(str, [first] + vs[1:])) + " 0")

    def and_gate(self, out, a, b):
        self.clause(-out, a)
        self.clause(-out, b)
        self.clause(out, -a, -b)

    def write(self, path):
        with open(path, "w") as f:
            f.write(f"p cnf {self.n} {len(self.lines)}\n")
            f.write("\n".join(self.lines) + "\n")


def encode(n, m, f, K, quadratic, dont_care_zero, first=None, fixed=(), layers=None, garbage_mask=0, split=None):
    c = Cnf()
    # layers: sizes of consecutive gate groups; a gate reads inputs and gates of earlier layers
    # only, and the gates of a layer are sorted by side 1's leading source (they commute).
    layer_of = []
    if layers:
        assert sum(layers) == K, "layer sizes must add up to K"
        for li, size in enumerate(layers):
            layer_of += [li] * size
    rows = list(range(1, 1 << n))
    # selectors: sel[g][side][w], w over inputs then earlier gates
    sel = [[[c.var() for _ in range(n + (0 if quadratic else g))] for _ in range(2)] for g in range(K)]
    osel = [[c.var() for _ in range(n + K)] for _ in range(m)]
    t = {}
    for r in rows:
        for g in range(K):
            sides = []
            for s in range(2):
                terms = [sel[g][s][i] for i in range(n) if r >> i & 1]
                if not quadratic:
                    for h in range(g):
                        if layers and layer_of[h] >= layer_of[g]:
                            continue
                        p = c.var()
                        c.and_gate(p, sel[g][s][n + h], t[r, h])
                        terms.append(p)
                L = c.var()
                c.xor(terms + [L], 0)
                sides.append(L)
            t[r, g] = c.var()
            c.and_gate(t[r, g], sides[0], sides[1])
    out_terms = {}

    def oterms(r, j):  # the XOR terms of output j on row r (row 0: none)
        if r == 0:
            return []
        if (r, j) not in out_terms:
            terms = [osel[j][i] for i in range(n) if r >> i & 1]
            for g in range(K):
                p = c.var()
                c.and_gate(p, osel[j][n + g], t[r, g])
                terms.append(p)
            out_terms[r, j] = terms
        return out_terms[r, j]

    for r in rows:
        if dont_care_zero and f(r) == 0 and r != 0:
            continue
        # garbage: the outputs may differ from f by a function of the garbage inputs alone, so
        # only out(r) + f(r) = out(r') + f(r') is asked, r' = r with the other inputs zeroed
        pr = r & garbage_mask
        if pr == r and garbage_mask:
            continue
        val = f(r) ^ f(pr)
        for j in range(m):
            c.xor(oterms(r, j) + oterms(pr, j), val >> j & 1)
    if split is not None:
        # bilinear: side 0 reads inputs below `split`, side 1 inputs from `split` on
        for g in range(K):
            for i in range(n):
                c.clause(-sel[g][0][i] if i >= split else -sel[g][1][i])
    # Symmetry. A gate is fixed by the 2-dimensional space its two forms span: a.b, a.(a+b)
    # and (a+b).b differ by a form already in the span, which the readers absorb. So the two
    # forms are asked to be the reduced basis of that space: the leading (highest) source of
    # side 0 is below that of side 1, and side 1 does not read side 0's leading source.
    leads = []
    for g in range(K):
        width = len(sel[g][0])
        lead = []
        for s in range(2):
            v = sel[g][s]
            ld = [c.var() for _ in range(width)]
            for i in range(width):
                # ld[i] <-> v[i] and not v[k] for every k > i
                higher = v[i + 1:]
                c.clause(-ld[i], v[i])
                for h in higher:
                    c.clause(-ld[i], -h)
                c.clause(ld[i], -v[i], *higher)
            c.clause(*ld)  # the form is not zero
            lead.append(ld)
        leads.append(lead)
        for i in range(width):
            # side 0 leads at i: side 1 leads above i and does not read i
            c.clause(-lead[0][i], -sel[g][1][i])
            c.clause(-lead[0][i], *lead[1][i + 1:]) if i + 1 < width else c.clause(-lead[0][i])
    if layers:
        for g in range(K):
            for s_ in range(2):
                for h in range(g):
                    if layer_of[h] >= layer_of[g]:
                        c.clause(-sel[g][s_][n + h])
        for g in range(K - 1):
            if layer_of[g] != layer_of[g + 1]:
                continue
            la, lb = leads[g][1], leads[g + 1][1]
            for i in range(len(la)):
                for j in range(min(i, len(lb))):
                    c.clause(-la[i], -lb[j])
    for g, pair in enumerate(fixed):
        for s_, form in enumerate(reduced_pair(*pair)):
            for i, v in enumerate(sel[g][s_]):
                c.clause(v if (form >> i & 1) else -v)
    if first is not None:
        for s_, form in enumerate(first):
            for i, v in enumerate(sel[0][s_]):
                c.clause(v if (i < n and form >> i & 1) else -v)
    # No useless gate: every gate is read by a later gate or an output.
    if not quadratic:
        for g in range(K):
            readers = [sel[h][s][n + g] for h in range(g + 1, K) for s in range(2)]
            readers += [osel[j][n + g] for j in range(m)]
            c.clause(*readers)
    else:
        for g in range(K):
            c.clause(*[osel[j][n + g] for j in range(m)])
    return c, sel, osel


def decode(model, sel, osel):
    val = lambda v: 1 if model.get(v, False) else 0
    gates = [[sum(val(v) << i for i, v in enumerate(side)) for side in g] for g in sel]
    outs = [sum(val(v) << i for i, v in enumerate(o)) for o in osel]
    return gates, outs


def evaluate(n, m, K, gates, outs, x):
    w = [(x >> i) & 1 for i in range(n)]
    for a, b in gates:
        va = sum(w[i] for i in range(len(w)) if a >> i & 1) & 1
        vb = sum(w[i] for i in range(len(w)) if b >> i & 1) & 1
        w.append(va & vb)
    y = 0
    for j, o in enumerate(outs):
        y |= (sum(w[i] for i in range(n + K) if o >> i & 1) & 1) << j
    return y


def main():
    args = sys.argv[1:]
    if len(args) < 2:
        raise SystemExit(__doc__)
    name, K = args[0], int(args[1])
    opt = args[2:]
    quadratic = "--quadratic" in opt
    dcz = "--dont-care-zero" in opt

    def get(flag, default):
        return opt[opt.index(flag) + 1] if flag in opt else default

    timeout = float(get("--timeout", "0"))
    threads = int(get("--threads", "1"))
    seed = get("--seed", None)
    n, m, f = target(name)
    if "--orbits" in opt:
        reps = first_gate_orbits(name)
        print(json.dumps({"target": name, "first_gate_orbits": len(reps), "reps": [[f"{a:x}", f"{b:x}"] for a, b in reps]}))
        return
    garbage_mask = 0
    if "--garbage" in opt:  # a: the first operand's bits; b: all the others'
        if not name.startswith("mulsh"):
            raise SystemExit("--garbage is defined for mulsh targets")
        k = int(name.split("_")[1]) if "_" in name else int(name[5:])
        side = get("--garbage", "")
        garbage_mask = ((1 << k) - 1) if side == "a" else (((1 << n) - 1) ^ ((1 << k) - 1))
    split = None
    if "--split" in opt:  # bilinear: side 0 reads the first operand, side 1 the others
        if not quadratic:
            raise SystemExit("--split needs --quadratic")
        k = int(name.split("_")[1]) if "_" in name else int(name[5:])
        split = k
    layers = None
    if "--layers" in opt:
        layers = [int(v) for v in get("--layers", "").split(",")]
        if "--rep" in opt:
            raise SystemExit("--layers sorts the gates of a layer: it does not combine with --rep")
    fixed = []
    if "--fix" in opt:
        spec = json.load(open(get("--fix", "")))
        fixed = [(int(a, 16), int(b, 16)) for a, b in spec["gates"]][: int(get("--fix-count", "1000"))]
    first = None
    if "--rep" in opt:
        reps = first_gate_orbits(name)
        first = reps[int(get("--rep", "0"))]
    c, sel, osel = encode(n, m, f, K, quadratic, dcz, first, fixed, layers, garbage_mask, split)
    keep = get("--keep", None)
    path = keep or tempfile.mktemp(suffix=".cnf")
    c.write(path)
    solver = get("--solver", "cadical")
    t0 = time.time()
    if solver == "cms":
        cmd = ["cryptominisat5", "--verb", "0", "-t", str(threads)]
        if timeout:
            cmd += ["--maxtime", str(timeout)]
        if seed is not None:
            cmd += ["-r", seed]
        out = subprocess.run(cmd + [path], capture_output=True, text=True).stdout
    else:
        # CaDiCaL and kissat take plain clauses: the XORs are chained through fresh variables
        # (xor2cnf.py). On the nested instances CaDiCaL was 6x to 10x faster than
        # cryptominisat (Dec 3: GF(4) shared-operand product, 5 ANDs, 10 s against > 60 s).
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import xor2cnf
        plain = path + ".plain.cnf"
        xor2cnf.convert(path, plain)
        cmd = [solver, "-q"]
        if timeout and solver == "cadical":
            cmd += ["-t", str(int(timeout))]
        if timeout and solver == "kissat":
            cmd += [f"--time={int(timeout)}"]
        if seed is not None:
            cmd += [f"--seed={seed}"]
        out = subprocess.run(cmd + [plain], capture_output=True, text=True).stdout
        if not keep:
            os.remove(plain)
    secs = time.time() - t0
    if not keep:
        os.remove(path)
    res = {"target": name, "K": K, "model": "quadratic" if quadratic else "nested", "solver": solver, "vars": c.n,
           "constraints": len(c.lines), "seconds": round(secs, 2)}
    if dcz:
        res["dont_care_zero"] = True
    if fixed:
        res["fixed_gates"] = len(fixed)
    if layers:
        res["layers"] = layers
    if garbage_mask:
        res["garbage"] = get("--garbage", "")
    if split is not None:
        res["bilinear"] = True
    if first is not None:
        res["first_gate"] = [f"{first[0]:x}", f"{first[1]:x}"]
        res["rep"] = int(get("--rep", "0"))
    if "s SATISFIABLE" in out:
        model = {}
        for line in out.splitlines():
            if line.startswith("v "):
                for tok in line.split()[1:]:
                    v = int(tok)
                    if v:
                        model[abs(v)] = v > 0
        gates, outs = decode(model, sel, osel)
        def ok(x):
            if dcz and f(x) == 0 and x:
                return True
            px = x & garbage_mask
            return evaluate(n, m, K, gates, outs, x) ^ f(x) == evaluate(n, m, K, gates, outs, px) ^ f(px)
        bad = [x for x in range(1 << n) if not ok(x)]
        res["result"] = "SAT" if not bad else "SAT-BUT-WRONG"
        res["gates"] = [[f"{a:x}", f"{b:x}"] for a, b in gates]
        res["outputs"] = [f"{o:x}" for o in outs]
        res["nested_reads"] = sum(1 for a, b in gates if (a | b) >> n)
    elif "s UNSATISFIABLE" in out:
        res["result"] = "UNSAT"
    else:
        res["result"] = "UNKNOWN"
    print(json.dumps(res))


if __name__ == "__main__":
    main()
