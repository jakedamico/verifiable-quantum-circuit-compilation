#!/usr/bin/env python3
"""Is there a T-AND circuit for multiplication in GF(2^n)?  A SAT probe (headroom.md, family K).

    <python with python-sat> docs/dqi/tools/quad_rank.py <n> <T> [bilinear|quadratic] [--vec m]

With --vec m the target is one element of GF(2^n) times a vector of m elements (the shared-operand
product: 70 Toffolis for n = 12, m = 2 in Tony Li's netlist against 2 x 42).

Model. One AND is the product of two GF(2)-linear forms. In the `bilinear` model the first form
reads x only and the second y only: T is then the bilinear rank (42 for n = 12, 99 for n = 24 in
every public circuit). In the `quadratic` model both forms may read x and y. That is what a
kickmix circuit can do at the same price: CCX of two CX-parities into a clean qubit, CX fan-out
into the targets, HMR, and a fix-up that is a quadratic phase of the operands, so CZ and Z only.
The pure-x and pure-y parts of the products must cancel in every output; the outputs are XORs of
ANDs (plus linear terms, which are free).

Output: SAT with the forms, or UNSAT. Needs python-sat (not in the project's .venv on Dec 3:
the run in headroom.md used a scratch environment). Reads and writes no file.
"""
import sys
import time

from pysat.formula import CNF
from pysat.solvers import Cadical153

MODULUS = {2: 0b111, 3: 0b1011, 4: 0b10011, 5: 0b100101, 6: 0b1000011, 8: 0b100011011}


def field_targets(n, vec=1):
    """Q[k] = set of (i, j), i < j over z = (x_0..x_{n-1}, y_0.., y'_0.., ...), with coefficient 1 in
    output bit k of (x*y, x*y', ...)."""
    mod = MODULUS[n]
    red = []
    for d in range(2 * n - 1):
        v = 1 << d
        for b in range(2 * n - 2, n - 1, -1):
            if v >> b & 1:
                v ^= mod << (b - n)
        red.append(v)
    Q = [set() for _ in range(n * vec)]
    for c in range(vec):
        for i in range(n):
            for j in range(n):
                v = red[i + j]
                for k in range(n):
                    if v >> k & 1:
                        Q[c * n + k].add((i, n + c * n + j))
    return Q


def build(n, T, model, vec=1):
    cnf = CNF()
    nv = [0]

    def new():
        nv[0] += 1
        return nv[0]

    m = n + n * vec
    nout = n * vec
    a = [[new() for _ in range(m)] for _ in range(T)]
    b = [[new() for _ in range(m)] for _ in range(T)]
    c = [[new() for _ in range(T)] for _ in range(nout)]
    if model == "bilinear":
        for t in range(T):
            for i in range(n, m):
                cnf.append([-a[t][i]])
            for i in range(n):
                cnf.append([-b[t][i]])

    def AND(x, y):
        z = new()
        cnf.extend([[-z, x], [-z, y], [z, -x, -y]])
        return z

    def XOR(x, y):
        z = new()
        cnf.extend([[-z, x, y], [-z, -x, -y], [z, -x, y], [z, x, -y]])
        return z

    p = [[[AND(a[t][i], b[t][j]) if i != j else None for j in range(m)] for i in range(m)] for t in range(T)]
    s = [[[XOR(p[t][i][j], p[t][j][i]) if i < j else None for j in range(m)] for i in range(m)] for t in range(T)]
    Q = field_targets(n, vec)
    for k in range(nout):
        for i in range(m):
            for j in range(i + 1, m):
                terms = [AND(c[k][t], s[t][i][j]) for t in range(T)]
                acc = terms[0]
                for x in terms[1:]:
                    acc = XOR(acc, x)
                cnf.append([acc] if (i, j) in Q[k] else [-acc])
    # symmetry: every product is used by some output
    for t in range(T):
        cnf.append([c[k][t] for k in range(nout)])
    return cnf, a, b, c


def main():
    n, T = int(sys.argv[1]), int(sys.argv[2])
    model = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith("-") else "quadratic"
    vec = int(sys.argv[sys.argv.index("--vec") + 1]) if "--vec" in sys.argv else 1
    cnf, a, b, c = build(n, T, model, vec)
    t0 = time.time()
    with Cadical153(bootstrap_with=cnf.clauses) as sol:
        ok = sol.solve()
        dt = time.time() - t0
        what = f"GF(2^{n}) multiply" if vec == 1 else f"GF(2^{n}) element times {vec} elements"
        print(f"{what}, {T} ANDs, {model} model: {'SAT' if ok else 'UNSAT'} "
              f"({cnf.nv} variables, {len(cnf.clauses)} clauses, {dt:.1f} s)")
        if ok:
            val = set(x for x in sol.get_model() if x > 0)
            names = [f"x{i}" for i in range(n)] + [f"y{c}_{i}" for c in range(vec) for i in range(n)]
            for t in range(T):
                l = "+".join(names[i] for i in range(len(names)) if a[t][i] in val) or "0"
                r = "+".join(names[i] for i in range(len(names)) if b[t][i] in val) or "0"
                outs = "".join(str(int(c[k][t] in val)) for k in range(n * vec))
                print(f"  AND {t}: ({l}) * ({r})   feeds output bits {outs}")


if __name__ == "__main__":
    main()
