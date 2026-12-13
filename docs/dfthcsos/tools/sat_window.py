#!/usr/bin/env python3
"""sat_window.py: can a window of a loader plan's output products be done with one product fewer?

    sat_window.py <plan> [--k 2..6] [--timeout S] [--limit N] [--json out.json]

A plan (gen/dfthcsos/plan.h) is a list of steps; a run of consecutive output products ('s' steps
whose target is a word qubit) whose forms read no qubit the run writes adds, to each output bit o it
touches, the quadratic polynomial sum over its products of (A.v)(B.v), v the values of the qubits
read (fixed through the run). Up to linear and constant terms (free: CX and X), that is the
alternating matrix M_o = sum A wedge B over the span S of the run's forms (dim S <= 2k). A window of k
products can be replaced by k - 1 when there are k - 1 products with forms in S and fan-outs over the
touched outputs whose wedges sum to every M_o: a small SAT problem (CaDiCaL), asked per window.

Prints one JSON line per reducible window (where, k, the new products) and a summary. Nothing is
rewritten here; a hit is turned into a plan by the caller and accepted only through
gen_dfthcsos_prove (every address, every outcome record).

Lane dqi2 (docs/dfthcsos/lane-dqi2.md). Forms are taken in S only: a decomposition that leaves S is
not searched (a narrower question, sound for the hits it finds).
"""
import itertools
import json
import os
import subprocess
import sys
import tempfile


# ---- the plan ----

def parse_plan(path):
    sel = words = brot = scratch = None
    steps = []
    for raw in open(path):
        line = raw.split("#")[0].strip()
        if not line:
            continue
        tok = line.split()
        if tok[0] == "sel":
            sel = int(tok[1])
        elif tok[0] == "words":
            words, brot = int(tok[1]), int(tok[2])
        elif tok[0] == "scratch":
            scratch = int(tok[1])
        elif tok[0] == "s":
            t = int(tok[1])
            rest = tok[3:]
            fan = []
            if ">" in rest:
                i = rest.index(">")
                fan = [int(x) for x in rest[i + 1:]]
                rest = rest[:i]
            star = rest.index("*")
            fa, fb = rest[:star], rest[star + 1:]

            def form(ts):
                neg = "~" in ts
                qs = [int(x) for x in ts if x != "~"]
                return qs, neg
            A, na = form(fa)
            B, nb = form(fb)
            steps.append(("s", t, A, na, B, nb, fan))
        else:
            steps.append((tok[0], line))
    return sel, words, brot, scratch, steps


def word_qubit(q, sel, words, brot):
    return sel <= q < sel + words * brot


# ---- GF(2) linear algebra on int masks ----

def basis_of(vecs):
    piv = {}
    order = []
    for v in vecs:
        w = v
        while w:
            p = w.bit_length() - 1
            if p in piv:
                w ^= piv[p][0]
            else:
                piv[p] = (w, None)
                order.append(w)
                break
    return order


def coords_in(basis, v):
    """v as a combination of `basis` (ints), or None."""
    piv = {}
    for i, b in enumerate(basis):
        w, c = b, 1 << i
        while w:
            p = w.bit_length() - 1
            if p in piv:
                w ^= piv[p][0]
                c ^= piv[p][1]
            else:
                piv[p] = (w, c)
                break
    w, c = v, 0
    while w:
        p = w.bit_length() - 1
        if p not in piv:
            return None
        w ^= piv[p][0]
        c ^= piv[p][1]
    return c


def wedge(a, b, d):
    """The alternating matrix a^b over d coordinates, as a set of (p, q), p < q."""
    m = set()
    for p in range(d):
        for q in range(p + 1, d):
            if ((a >> p & 1) & (b >> q & 1)) ^ ((a >> q & 1) & (b >> p & 1)):
                m ^= {(p, q)}
    return m


# ---- the SAT question ----

class Cnf:
    def __init__(self):
        self.n = 0
        self.cl = []

    def var(self):
        self.n += 1
        return self.n

    def add(self, *lits):
        self.cl.append(lits)

    def AND(self, a, b):
        t = self.var()
        self.add(-t, a)
        self.add(-t, b)
        self.add(t, -a, -b)
        return t

    def xor_eq(self, lits, rhs):
        """XOR of lits == rhs, chained through fresh variables (3 literals a link)."""
        lits = list(lits)
        if not lits:
            if rhs:
                self.add()
            return
        while len(lits) > 3:
            a, b = lits[0], lits[1]
            t = self.var()
            self._xor3([a, b, t], 0)  # t = a ^ b
            lits = [t] + lits[2:]
        self._xor3(lits, rhs)

    def _xor3(self, lits, rhs):
        n = len(lits)
        for mask in range(1 << n):
            # forbid assignments whose parity != rhs: literal i true iff mask bit i
            if bin(mask).count("1") % 2 != rhs:
                self.add(*[(l if not (mask >> i & 1) else -l) for i, l in enumerate(lits)])


def decide(targets, d, kk, timeout):
    """Products j < kk with forms a_j, b_j in GF(2)^d and fan-outs c_jo with sum_j c_jo a_j^b_j = M_o.
    targets: list of sets (one per output). Returns (status, solution)."""
    c = Cnf()
    O = len(targets)
    a = [[c.var() for _ in range(d)] for _ in range(kk)]
    b = [[c.var() for _ in range(d)] for _ in range(kk)]
    f = [[c.var() for _ in range(O)] for _ in range(kk)]
    w = {}
    for j in range(kk):
        for p in range(d):
            for q in range(p + 1, d):
                u1 = c.AND(a[j][p], b[j][q])
                u2 = c.AND(a[j][q], b[j][p])
                t = c.var()
                c._xor3([u1, u2, t], 0)
                w[j, p, q] = t
    for o in range(O):
        for p in range(d):
            for q in range(p + 1, d):
                terms = [c.AND(f[j][o], w[j, p, q]) for j in range(kk)]
                c.xor_eq(terms, 1 if (p, q) in targets[o] else 0)
    # symmetry: a product's forms in reduced order (a's lead below b's lead), products sorted by a's lead
    path = tempfile.mktemp(suffix=".cnf")
    with open(path, "w") as fh:
        fh.write(f"p cnf {c.n} {len(c.cl)}\n")
        for cl in c.cl:
            fh.write(" ".join(map(str, cl)) + " 0\n")
    out = subprocess.run(["cadical", "-q", "-t", str(int(timeout)), path], capture_output=True, text=True).stdout
    os.remove(path)
    if "s UNSATISFIABLE" in out:
        return "UNSAT", None
    if "s SATISFIABLE" not in out:
        return "UNKNOWN", None
    val = {}
    for line in out.splitlines():
        if line.startswith("v "):
            for t in line.split()[1:]:
                v = int(t)
                if v:
                    val[abs(v)] = v > 0
    sol = []
    for j in range(kk):
        A = sum(1 << p for p in range(d) if val.get(a[j][p]))
        B = sum(1 << p for p in range(d) if val.get(b[j][p]))
        F = sum(1 << o for o in range(O) if val.get(f[j][o]))
        sol.append((A, B, F))
    # check
    for o in range(O):
        m = set()
        for A, B, F in sol:
            if F >> o & 1:
                m ^= wedge(A, B, d)
        if m != targets[o]:
            return "WRONG", None
    return "SAT", sol


def windows(steps, sel, words, brot, kmax):
    """Runs of consecutive output products with no read-after-write inside; windows of 2..kmax."""
    runs, cur = [], []
    for i, st in enumerate(steps):
        if st[0] == "s" and word_qubit(st[1], sel, words, brot):
            cur.append(i)
        else:
            if cur:
                runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    for run in runs:
        for k in range(2, kmax + 1):
            for start in range(0, len(run) - k + 1):
                idx = run[start:start + k]
                written, read = set(), set()
                for i in idx:
                    _, t, A, na, B, nb, fan = steps[i]
                    written |= {t, *fan}
                    read |= set(A) | set(B)
                if written & read:
                    continue
                yield idx


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    path = sys.argv[1]
    opt = sys.argv[2:]
    get = lambda f, dflt: opt[opt.index(f) + 1] if f in opt else dflt
    kmax = int(get("--k", "4"))
    timeout = float(get("--timeout", "20"))
    limit = int(get("--limit", "1000000"))
    sel, words, brot, scratch, steps = parse_plan(path)
    tried = hits = unknown = 0
    for idx in windows(steps, sel, words, brot, kmax):
        if tried >= limit:
            break
        tried += 1
        forms = []
        for i in idx:
            _, t, A, na, B, nb, fan = steps[i]
            ma = sum(1 << q for q in A)
            mb = sum(1 << q for q in B)
            forms.append((ma, mb, [t] + fan))
        S = basis_of([m for fa, fb, _ in forms for m in (fa, fb)])
        d = len(S)
        outs = sorted({o for _, _, os_ in forms for o in os_})
        targets = []
        for o in outs:
            m = set()
            for fa, fb, os_ in forms:
                if o in os_:
                    m ^= wedge(coords_in(S, fa), coords_in(S, fb), d)
            targets.append(m)
        # an output with nothing left, or every M_o zero: drops products for free
        status, sol = decide(targets, d, len(idx) - 1, timeout)
        if status == "SAT":
            hits += 1
            print(json.dumps({"window": idx, "k": len(idx), "dim_S": d, "outputs": len(outs), "result": "reducible",
                              "products": [[hex(A), hex(B), hex(F)] for A, B, F in sol]}))
        elif status != "UNSAT":
            unknown += 1
    print(json.dumps({"plan": path, "windows": tried, "reducible": hits, "undecided": unknown}))


if __name__ == "__main__":
    main()
