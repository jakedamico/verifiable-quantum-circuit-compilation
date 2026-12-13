#!/usr/bin/env python3
"""Fewest AND gates for one wire as a function of a few others, by SAT (CryptoMiniSat).

    .venv/bin/python -I docs/invsqrt/tools/mcsynth.py <state.bin> <target> <w1,w2,...> [--min K] [--max K]
                                                      [--seconds S] [--threads N] [--work DIR]

The truth table comes from a gen_invsqrt_statescan dump (every x): the patterns of the
input wires that occur are the care set, the rest are free. For k = --min .. --max the
question "is there a circuit of k AND gates and any number of XORs and NOTs that agrees
on every care pattern" goes to cryptominisat5 as CNF with native XOR clauses:

  gate i:  g_i = (an XOR of the constant, inputs and earlier gates) AND (another such XOR)
  output:  an XOR of the constant, inputs and gates

UNSATISFIABLE for k proves that k gates are not enough; the first SATISFIABLE k is the
optimum and its circuit is printed. A k that times out (--seconds, default 120) proves
nothing; the tool says so. Each solver call is bounded by the timeout and by an address-space
limit of 2 GB on the solver's process; run a long sweep through ./q.
"""
import os
import subprocess
import sys

import numpy as np

MAX_X = 3133452
SOLVER_BYTES = 2 << 30


def limit_memory():
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (SOLVER_BYTES, SOLVER_BYTES))


def truth_table(path, target, wires):
    st = np.fromfile(path, dtype=np.uint64)
    assert len(st) == MAX_X, len(st)
    key = np.zeros(len(st), dtype=np.int64)
    for j, q in enumerate(wires):
        key |= (((st >> np.uint64(q)) & np.uint64(1)).astype(np.int64)) << j
    tv = ((st >> np.uint64(target)) & np.uint64(1)).astype(np.int64)
    n = 1 << len(wires)
    ones = np.bincount(key, weights=tv, minlength=n).astype(np.int64)
    tot = np.bincount(key, minlength=n)
    table = {}
    for p in range(n):
        if tot[p] == 0:
            continue
        if ones[p] not in (0, tot[p]):
            sys.exit(f"q{target} is not a function of the given wires: pattern {p:b} has both values")
        table[p] = int(ones[p] > 0)
    return table


class Cnf:
    def __init__(self):
        self.n = 0
        self.lines = []

    def var(self):
        self.n += 1
        return self.n

    def clause(self, *lits):
        self.lines.append(" ".join(str(v) for v in lits) + " 0")

    def xor(self, lits, rhs):
        """XOR of the variables in lits equals rhs."""
        lits = list(lits)
        if not lits:
            if rhs:
                self.clause()  # empty clause: contradiction
            return
        if not rhs:
            lits[0] = -lits[0]
        self.lines.append("x" + " ".join(str(v) for v in lits) + " 0")

    def and_(self, a, b):
        m = self.var()
        self.clause(-m, a)
        self.clause(-m, b)
        self.clause(m, -a, -b)
        return m

    def write(self, path):
        with open(path, "w") as f:
            f.write(f"p cnf {self.n} {sum(1 for l in self.lines)}\n")
            f.write("\n".join(self.lines))
            f.write("\n")


def encode(table, n_in, k):
    c = Cnf()
    sel = []  # per gate: (A, B) each a dict: 'c' | ('x', j) | ('g', j) -> var
    for i in range(k):
        ab = []
        for _ in range(2):
            d = {"c": c.var()}
            for j in range(n_in):
                d[("x", j)] = c.var()
            for j in range(i):
                d[("g", j)] = c.var()
            ab.append(d)
        sel.append(ab)
    out = {"c": c.var()}
    for j in range(n_in):
        out[("x", j)] = c.var()
    for j in range(k):
        out[("g", j)] = c.var()
    for p, val in table.items():
        g = []
        for i in range(k):
            ops = []
            for d in sel[i]:
                v = c.var()
                lits = [v, d["c"]] + [d[("x", j)] for j in range(n_in) if (p >> j) & 1]
                lits += [c.and_(d[("g", j)], g[j]) for j in range(i)]
                c.xor(lits, 0)
                ops.append(v)
            g.append(c.and_(ops[0], ops[1]))
        lits = [out["c"]] + [out[("x", j)] for j in range(n_in) if (p >> j) & 1]
        lits += [c.and_(out[("g", j)], g[j]) for j in range(k)]
        c.xor(lits, val)
    return c, sel, out


def decode(model, sel, out, n_in, wires):
    def term(d, i_max):
        names = (["1"] if model.get(d["c"]) else [])
        names += [f"q{wires[j]}" for j in range(n_in) if model.get(d[("x", j)])]
        names += [f"g{j}" for j in range(i_max) if model.get(d[("g", j)])]
        return " + ".join(names) if names else "0"
    lines = []
    for i, (a, b) in enumerate(sel):
        lines.append(f"g{i} = ({term(a, i)}) & ({term(b, i)})")
    lines.append(f"out = {term(out, len(sel))}")
    return lines


def main():
    args = sys.argv[1:]

    def opt(name, default):
        return type(default)(args[args.index(name) + 1]) if name in args else default
    path, target, wires = args[0], int(args[1]), [int(v) for v in args[2].split(",")]
    kmin, kmax = opt("--min", 1), opt("--max", 12)
    seconds, threads = opt("--seconds", 120), opt("--threads", 4)
    work = opt("--work", "/tmp")
    table = truth_table(path, target, wires)
    ones = sum(table.values())
    print(f"q{target} from {len(wires)} wires: {len(table)} of {1 << len(wires)} patterns occur, {ones} of them give 1")
    for k in range(kmin, kmax + 1):
        cnf, sel, out = encode(table, len(wires), k)
        f = os.path.join(work, f"mcsynth_q{target}_k{k}.cnf")
        cnf.write(f)
        try:
            r = subprocess.run(["cryptominisat5", "--verb", "0", "--threads", str(threads), f],
                               capture_output=True, text=True, timeout=seconds, preexec_fn=limit_memory)
        except subprocess.TimeoutExpired:
            print(f"k = {k}: no answer in {seconds} s (proves nothing)")
            continue
        status = [l for l in r.stdout.splitlines() if l.startswith("s ")]
        if status and "UNSATISFIABLE" in status[0]:
            print(f"k = {k}: UNSATISFIABLE ({cnf.n} variables): {k} AND gates are not enough")
            continue
        if status and "SATISFIABLE" in status[0]:
            model = {}
            for l in r.stdout.splitlines():
                if l.startswith("v "):
                    for tok in l[2:].split():
                        v = int(tok)
                        if v:
                            model[abs(v)] = v > 0
            print(f"k = {k}: SATISFIABLE: {k} AND gates")
            for line in decode(model, sel, out, len(wires), wires):
                print("   ", line)
            return
        print(f"k = {k}: solver gave no status: {r.stdout[-200:]} {r.stderr[-200:]}")


if __name__ == "__main__":
    main()
