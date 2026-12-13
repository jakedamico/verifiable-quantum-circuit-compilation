#!/usr/bin/env python3
"""sat_piggy.py: the piggyback's point system, exactly (lane dqi2; dfthcsos2's request, inbox 19:14).

    sat_piggy.py <instance.json> --at-least K [--linear] [--no-u] [--solver cadical|kissat|cms]
                 [--timeout S] [--seed N] [--keep f.cnf] [--out sol.json] [--outputs o1,o2,..]

--outputs fixes the set of outputs whose equations must all hold (no selectors, no counter): with
--solver cms every XOR stays native, which the selectors' guards would break.

The instance (gen_dfthcsos_piggy_price --dump; its "about" field): for every output o and bank h,
    sum over products i with o in outs_i of [hf_i D_G,i + hg_i D_F,i + D_F,i D_G,i](h) + D_o(h) = rhs_o(h)
with D_f = s_f + sum_j r_f,j Y_j + sum_{q in alpha_f} u_q for a form f (F or G of a product),
D_o = s_o + sum_j t_o,j Y_j, s, r, t bits, and u_q (q < merged) any function in the span of the
pure basis. Y_j are the helper functions. Everything is a function over the banks (76 points).

Encoding (exact; nothing dropped unless --linear): u_q(h) is a variable U[q,h] tied to the 40
coefficient bits of u_q by an XOR; D_F,i(h) and D_G,i(h) are variables tied to their terms by
XORs; their product is an AND; every output o has a selector z_o, and z_o forces all 76 of its
equations. At least K selectors hold (a sequential counter). SAT: a solution holding K outputs,
checked against the instance by direct evaluation before it is reported. UNSAT: no assignment holds
K outputs, under this model, exactly.

--linear drops D_F D_G (the linearized system dfthcsos2's compiler prices at 20 outputs);
--no-u fixes every u_q = 0 (the control, 12 outputs by Newton): both calibrate the encoding.
"""
import json
import os
import subprocess
import sys
import tempfile


def bits(s):
    return [int(c) for c in s]


class Cnf:
    def __init__(self, native=False):
        self.n = 0
        self.cl = []
        self.native = native  # cryptominisat: XORs as 'x' lines (Gauss-Jordan), not chains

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

    def xor3(self, lits, rhs):
        n = len(lits)
        for mask in range(1 << n):
            if bin(mask).count("1") % 2 != rhs:
                self.add(*[(l if not (mask >> i & 1) else -l) for i, l in enumerate(lits)])

    def xor_eq(self, lits, rhs, guard=None):
        """XOR(lits) = rhs; with guard g, only when g is true (each clause gets -g)."""
        lits = list(lits)
        if self.native and lits:
            if guard:  # XOR(lits) + e = rhs, and e only when the guard is off
                e = self.var()
                self.add(-guard, -e)
                lits = lits + [e]
            first = lits[0] if rhs else -lits[0]
            self.cl.append(("x", [first] + lits[1:]))
            return
        if not lits:
            if rhs:
                self.add(-guard) if guard else self.add()
            return
        while len(lits) > 3:
            a, b = lits[0], lits[1]
            t = self.var()
            self.xor3([a, b, t], 0)
            lits = [t] + lits[2:]
        n = len(lits)
        for mask in range(1 << n):
            if bin(mask).count("1") % 2 != rhs:
                cl = [(l if not (mask >> i & 1) else -l) for i, l in enumerate(lits)]
                if guard:
                    cl.append(-guard)
                self.add(*cl)

    def define_xor(self, lits):
        """A fresh variable equal to XOR(lits); a constant-false var if lits is empty."""
        t = self.var()
        if not lits:
            self.add(-t)
        else:
            self.xor_eq(list(lits) + [t], 0)
        return t

    def at_least(self, xs, k):
        """Sinz's sequential counter for sum(xs) >= k, as at_most(len - k) of the negations."""
        ys = [-x for x in xs]
        m = len(ys) - k
        if m < 0:
            self.add()
            return
        if m >= len(ys):
            return
        n = len(ys)
        s = [[self.var() for _ in range(m)] for _ in range(n)]
        for i in range(n):
            if m == 0:
                self.add(-ys[i])
                continue
            self.add(-ys[i], s[i][0])
            if i > 0:
                for j in range(m):
                    self.add(-s[i - 1][j], s[i][j])
                for j in range(1, m):
                    self.add(-ys[i], -s[i - 1][j - 1], s[i][j])
                self.add(-ys[i], -s[i - 1][m - 1])


def build(inst, K, linear=False, no_u=False, native=False, fixed=None):
    B = inst["banks"]
    O = inst["outputs"]
    pure = [bits(p) for p in inst["pure_basis"]]
    Y = [bits(y) for y in inst["helpers"]]
    M = inst["merged"]
    prods = inst["products"]
    rhs = [bits(r) for r in inst["rhs"]]
    c = Cnf(native)
    coef = [[c.var() for _ in pure] for _ in range(M)]
    if no_u:
        for row in coef:
            for v in row:
                c.add(-v)
    U = [[c.define_xor([coef[q][k] for k in range(len(pure)) if pure[k][h]]) for h in range(B)] for q in range(M)]
    forms = []  # per product: (sF, rF[], sG, rG[])
    for p in prods:
        forms.append((c.var(), [c.var() for _ in Y], c.var(), [c.var() for _ in Y]))
    so = [c.var() for _ in range(O)]
    to = [[c.var() for _ in Y] for _ in range(O)]
    z = [c.var() for _ in range(O)]
    # D_F,i(h), D_G,i(h), and their product, once per (i, h)
    term = {}  # (i, h) -> list of literals the product i contributes to every output in outs_i at h
    for i, p in enumerate(prods):
        hf, hg = bits(p["hf"]), bits(p["hg"])
        sF, rF, sG, rG = forms[i]
        for h in range(B):
            dF_lits = [sF] + [rF[j] for j in range(len(Y)) if Y[j][h]] + [U[q][h] for q in p["alpha_f"]]
            dG_lits = [sG] + [rG[j] for j in range(len(Y)) if Y[j][h]] + [U[q][h] for q in p["alpha_g"]]
            lits = []
            if hf[h]:
                lits += dG_lits      # hf D_G
            if hg[h]:
                lits += dF_lits      # hg D_F
            if not linear:
                dF = c.define_xor(dF_lits)
                dG = c.define_xor(dG_lits)
                lits.append(c.AND(dF, dG))
            term[i, h] = lits
    for o in range(O):
        for h in range(B):
            lits = [so[o]] + [to[o][j] for j in range(len(Y)) if Y[j][h]]
            for i, p in enumerate(prods):
                if o in p["outs"]:
                    lits += term[i, h]
            # cancel pairs of equal literals (an XOR of x with x)
            cnt = {}
            for l in lits:
                cnt[l] = cnt.get(l, 0) ^ 1
            lits = [l for l, v in cnt.items() if v]
            if fixed is not None:
                if o in fixed:
                    c.xor_eq(lits, rhs[o][h])
            else:
                c.xor_eq(lits, rhs[o][h], guard=z[o])
    if fixed is None:
        c.at_least(z, K)
    return c, coef, forms, so, to, z


def evaluate(inst, sol, linear=False):
    """The outputs whose 76 equations hold for a solution (direct evaluation)."""
    B, O = inst["banks"], inst["outputs"]
    pure = [bits(p) for p in inst["pure_basis"]]
    Y = [bits(y) for y in inst["helpers"]]
    rhs = [bits(r) for r in inst["rhs"]]
    u = []
    for q in range(inst["merged"]):
        f = [0] * B
        for k, cbit in enumerate(sol["coef"][q]):
            if cbit:
                f = [a ^ b for a, b in zip(f, pure[k])]
        u.append(f)
    held = []
    for o in range(O):
        ok = True
        for h in range(B):
            v = sol["so"][o] ^ (sum(sol["to"][o][j] & Y[j][h] for j in range(len(Y))) & 1)
            for q in (inst.get("beta") or [[]] * O)[o]:   # D_o carries the u of its beta directions
                v ^= u[q][h]
            for i, p in enumerate(inst["products"]):
                if o not in p["outs"]:
                    continue
                sF, rF, sG, rG = sol["forms"][i]
                dF = (sF + sum(rF[j] & Y[j][h] for j in range(len(Y))) + sum(u[q][h] for q in p["alpha_f"])) & 1
                dG = (sG + sum(rG[j] & Y[j][h] for j in range(len(Y))) + sum(u[q][h] for q in p["alpha_g"])) & 1
                hf, hg = int(p["hf"][h]), int(p["hg"][h])
                v ^= (hf & dG) ^ (hg & dF) ^ (0 if linear else (dF & dG))
            if v != int(inst["rhs"][o][h]):
                ok = False
                break
        if ok:
            held.append(o)
    return held


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    path = sys.argv[1]
    opt = sys.argv[2:]
    get = lambda f, d: opt[opt.index(f) + 1] if f in opt else d
    K = int(get("--at-least", "1"))
    linear, no_u = "--linear" in opt, "--no-u" in opt
    solver = get("--solver", "cadical")
    timeout = int(get("--timeout", "600"))
    seed = get("--seed", None)
    inst = json.load(open(path))
    fixed = [int(x) for x in get("--outputs", "").split(",") if x] if "--outputs" in opt else None
    c, coef, forms, so, to, z = build(inst, K, linear, no_u, native=(solver == "cms"), fixed=fixed)
    cnf = get("--keep", None) or tempfile.mktemp(suffix=".cnf", dir=os.environ.get("TMPDIR"))
    with open(cnf, "w") as f:
        f.write(f"p cnf {c.n} {len(c.cl)}\n")
        for cl in c.cl:
            if cl and cl[0] == "x":
                f.write("x" + " ".join(map(str, cl[1])) + " 0\n")
            else:
                f.write(" ".join(map(str, cl)) + " 0\n")
    if solver == "cms":
        cmd = ["cryptominisat5", "--verb", "0", "--maxtime", str(timeout)]
        if seed is not None:
            cmd += ["-r", str(seed)]
    else:
        cmd = [solver, "-q"]
        cmd += ["-t", str(timeout)] if solver == "cadical" else [f"--time={timeout}"]
        if seed is not None:
            cmd.append(f"--seed={seed}")
    out = subprocess.run(cmd + [cnf], capture_output=True, text=True).stdout
    if "--keep" not in opt:
        os.remove(cnf)
    res = {"instance": path, "at_least": K, "fixed_outputs": fixed, "linear": linear, "no_u": no_u, "vars": c.n, "clauses": len(c.cl),
           "solver": solver}
    if "s UNSATISFIABLE" in out:
        res["result"] = "UNSAT"
    elif "s SATISFIABLE" in out:
        val = {}
        for line in out.splitlines():
            if line.startswith("v "):
                for t in line.split()[1:]:
                    v = int(t)
                    if v:
                        val[abs(v)] = 1 if v > 0 else 0
        g = lambda v: val.get(v, 0)
        sol = {"coef": [[g(v) for v in row] for row in coef],
               "forms": [(g(a), [g(x) for x in b], g(cc), [g(x) for x in d]) for a, b, cc, d in forms],
               "so": [g(v) for v in so], "to": [[g(v) for v in row] for row in to]}
        held = evaluate(inst, sol, linear)
        res["result"] = "SAT"
        res["outputs_held"] = len(held)
        res["held"] = held
        res["checked"] = (set(fixed) <= set(held)) if fixed is not None else len(held) >= K
        if "--out" in opt:
            json.dump(sol, open(get("--out", ""), "w"))
    else:
        res["result"] = "UNKNOWN"
    print(json.dumps(res))


if __name__ == "__main__" and sys.argv[1:2] != ["check"]:
    main()


if __name__ == "__main__" and len(sys.argv) == 4 and sys.argv[1] == "check":
    # check <instance.json> <solution.json>: the outputs whose 76 equations hold, by direct
    # evaluation, u from the instance's u_coef (zero if absent), bits from the solution
    inst = json.load(open(sys.argv[2]))
    sol = json.load(open(sys.argv[3]))
    K = len(inst["pure_basis"])
    coef = inst.get("u_coef") or [[0] * K for _ in range(inst["merged"])]
    sol["coef"] = [[int(c) for c in row] if isinstance(row, str) else row for row in coef]
    held = evaluate(inst, sol)
    print(json.dumps({"check": "direct evaluation (sat_piggy.py)", "cells_held": len(held), "held": held}))
