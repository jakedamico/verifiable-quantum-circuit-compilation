#!/usr/bin/env python3
"""sat_piggy_lin.py: the piggyback's point system with the deviations u fixed: then it is linear.

    sat_piggy_lin.py <instance.json> [--u zero|random|file.json] [--orders N] [--seed S]
    sat_piggy_lin.py eval <instance.json> [--orders N] [--solution out.json]
                       the callable objective: one JSON line {cells_held, held, residual}; the instance
                       may carry 'u_coef' (merged x 40 bits; zero if absent); the solution is checked
                       by direct evaluation before it is returned
    sat_piggy_lin.py serve       the same for one instance path a line on stdin (no start-up per call)

With every u_q fixed (a_f(h) = sum_{q in alpha_f} u_q(h) known), output o's equations are linear in the
form bits (s_F, r_F, s_G, r_G of every product into o): s_F and r_F,j carry (hg + a_G)(h), and
(hg + a_G)(h) Y_j(h); s_G and r_G,j carry (hf + a_F); the constant is hf a_G + hg a_F + a_F a_G.
The cross terms of s and r land in span{1, Y_j} (the Y_j are disjoint), where the output's own free
s_o, t_o,j absorb them, so each output's 76 equations are taken modulo span{1, Y_1, Y_2, Y_3}.
The most outputs that hold together: greedy over several orders (an output is kept when its
equations stay consistent with those already kept). Exact for the u given; the search over u is
the caller's.
"""
import json
import random
import sys


def bits(s):
    return [int(c) for c in s]


def to_int(v):
    return sum(b << i for i, b in enumerate(v))


class System:
    def __init__(self, inst):
        self.inst = inst
        self.B = inst["banks"]
        self.O = inst["outputs"]
        self.pure = [bits(p) for p in inst["pure_basis"]]
        self.Y = [bits(y) for y in inst["helpers"]]
        self.prods = inst["products"]
        self.rhs = [bits(r) for r in inst["rhs"]]
        nY = len(self.Y)
        self.per = 2 * (1 + nY)          # bits per product: sF, rF.., sG, rG..
        self.nvar = len(self.prods) * self.per
        # the quotient by span{1, Y_j}: reduce bank vectors (ints) against an echelon of these
        self.quot = []
        piv = {}
        for v in [[1] * self.B] + self.Y:
            w = to_int(v)
            while w:
                p = w.bit_length() - 1
                if p in piv:
                    w ^= piv[p]
                else:
                    piv[p] = w
                    break
        self.qpiv = piv

    def mod(self, w):
        """Reduce a bank vector modulo span{1, Y_j}: a canonical representative."""
        changed = True
        while changed:
            changed = False
            for p, v in self.qpiv.items():
                if w >> p & 1:
                    w ^= v
                    changed = True
        return w

    def output_rows(self, o, a):
        """Output o's equations as (row over form bits, rhs bit) per bank coordinate of the quotient,
        for deviations a[f] (a dict product -> (aF, aG) bank lists)."""
        B, nY = self.B, len(self.Y)
        # columns: for each product i into o, its per-bit coefficient vector over banks
        cols = []   # (variable index, bank-vector int)
        const = 0
        for i, p in enumerate(self.prods):
            if o not in p["outs"]:
                continue
            hf, hg = bits(p["hf"]), bits(p["hg"])
            aF, aG = a[i]
            cF = [(hg[h] ^ aG[h]) for h in range(B)]
            cG = [(hf[h] ^ aF[h]) for h in range(B)]
            base = i * self.per
            cols.append((base, to_int(cF)))
            for j in range(nY):
                cols.append((base + 1 + j, to_int([cF[h] & self.Y[j][h] for h in range(B)])))
            cols.append((base + 1 + nY, to_int(cG)))
            for j in range(nY):
                cols.append((base + 2 + nY + j, to_int([cG[h] & self.Y[j][h] for h in range(B)])))
            const ^= to_int([(hf[h] & aG[h]) ^ (hg[h] & aF[h]) ^ (aF[h] & aG[h]) for h in range(B)])
        if ("o", o) in a:
            const ^= to_int(a[("o", o)])
        target = self.mod(to_int(self.rhs[o]) ^ const)
        cols = [(v, self.mod(c)) for v, c in cols]
        # equations: one per bank bit not a quotient pivot
        rows = []
        for h in range(B):
            if h in self.qpiv:
                continue
            r = 0
            for v, c in cols:
                if c >> h & 1:
                    r ^= 1 << v
            rows.append((r, target >> h & 1))
        return rows

    def deviations(self, u):
        a = {}
        for i, p in enumerate(self.prods):
            aF = [0] * self.B
            aG = [0] * self.B
            for q in p["alpha_f"]:
                aF = [x ^ y for x, y in zip(aF, u[q])]
            for q in p["alpha_g"]:
                aG = [x ^ y for x, y in zip(aG, u[q])]
            a[i] = (aF, aG)
        # beta (dfthcsos2's transplant instances): output o's own linear layer reads the merged
        # directions in beta[o], so D_o also carries their u, fixed here: it joins the right-hand side
        for o, qs in enumerate(self.inst.get("beta", [])):
            if qs:
                bo = [0] * self.B
                for q in qs:
                    bo = [x ^ y for x, y in zip(bo, u[q])]
                a[("o", o)] = bo
        return a

    def inconsistency(self, u, outputs):
        """For a fixed u: the number of equations of `outputs` (taken together) that reduce to 0 = 1
        after elimination in a fixed order: 0 exactly when all of them hold for some form bits."""
        a = self.deviations(u)
        piv = {}
        bad = 0
        for o in outputs:
            for r, b in self.output_rows(o, a):
                w, rb = r, b
                while w:
                    p = w.bit_length() - 1
                    if p in piv:
                        w ^= piv[p][0]
                        rb ^= piv[p][1]
                    else:
                        piv[p] = (w, rb)
                        break
                else:
                    bad += rb
        return bad

    def best_subset(self, u, orders=8, seed=1):
        a = self.deviations(u)
        rows = {o: self.output_rows(o, a) for o in range(self.O)}
        rnd = random.Random(seed)
        best = []
        for t in range(orders):
            order = list(range(self.O))
            if t:
                rnd.shuffle(order)
            else:
                order.sort(key=lambda o: sum(1 for p in self.prods if o in p["outs"]))
            piv = {}
            kept = []
            for o in order:
                trial = dict(piv)
                ok = True
                for r, b in rows[o]:
                    w, rb = r, b
                    while w:
                        p = w.bit_length() - 1
                        if p in trial:
                            w ^= trial[p][0]
                            rb ^= trial[p][1]
                        else:
                            trial[p] = (w, rb)
                            break
                    else:
                        if rb:
                            ok = False
                            break
                if ok:
                    piv = trial
                    kept.append(o)
            if len(kept) > len(best):
                best = kept
        return best


def linearized_subset(inst, orders=16, seed=1):
    """The linearized system (D_F D_G dropped; u's coefficient bits as unknowns beside the form bits):
    the most outputs that hold together (greedy over orders), and which."""
    S = System(inst)
    M, K, B, nY = inst["merged"], len(S.pure), S.B, len(S.Y)
    base_u = S.nvar  # coef bit (q, k) is variable base_u + q*K + k
    rows = {}
    for o in range(S.O):
        cols, const = [], 0
        for i, p in enumerate(S.prods):
            if o not in p["outs"]:
                continue
            hf, hg = bits(p["hf"]), bits(p["hg"])
            b0 = i * S.per
            cols.append((b0, to_int(hg)))
            for j in range(nY):
                cols.append((b0 + 1 + j, to_int([hg[h] & S.Y[j][h] for h in range(B)])))
            cols.append((b0 + 1 + nY, to_int(hf)))
            for j in range(nY):
                cols.append((b0 + 2 + nY + j, to_int([hf[h] & S.Y[j][h] for h in range(B)])))
            for q in p["alpha_g"]:   # hf D_G: hf u_q
                for k in range(K):
                    cols.append((base_u + q * K + k, to_int([hf[h] & S.pure[k][h] for h in range(B)])))
            for q in p["alpha_f"]:   # hg D_F: hg u_q
                for k in range(K):
                    cols.append((base_u + q * K + k, to_int([hg[h] & S.pure[k][h] for h in range(B)])))
        target = S.mod(to_int(S.rhs[o]))
        cols = [(v, S.mod(cc)) for v, cc in cols]
        rr = []
        for h in range(B):
            if h in S.qpiv:
                continue
            r = 0
            for v, cc in cols:
                if cc >> h & 1:
                    r ^= 1 << v
            rr.append((r, target >> h & 1))
        rows[o] = rr
    rnd = random.Random(seed)
    best = []
    for t in range(orders):
        order = list(range(S.O))
        if t:
            rnd.shuffle(order)
        piv, kept = {}, []
        for o in order:
            trial = dict(piv)
            ok = True
            for r, b in rows[o]:
                w, rb = r, b
                while w:
                    p = w.bit_length() - 1
                    if p in trial:
                        w ^= trial[p][0]
                        rb ^= trial[p][1]
                    else:
                        trial[p] = (w, rb)
                        break
                else:
                    if rb:
                        ok = False
                        break
            if ok:
                piv, kept = trial, kept + [o]
        if len(kept) > len(best):
            best = kept
    return sorted(best)


def main():
    inst = json.load(open(sys.argv[1]))
    if "--linearized" in sys.argv:
        best = linearized_subset(inst)
        print(json.dumps({"linearized_outputs_held": len(best), "held": best}))
        return
    opt = sys.argv[2:]
    get = lambda f, d: opt[opt.index(f) + 1] if f in opt else d
    S = System(inst)
    rnd = random.Random(int(get("--seed", "1")))
    mode = get("--u", "zero")
    M = inst["merged"]
    if mode == "zero":
        u = [[0] * S.B for _ in range(M)]
    elif mode == "random":
        u = []
        for q in range(M):
            f = [0] * S.B
            for p in S.pure:
                if rnd.random() < 0.5:
                    f = [x ^ y for x, y in zip(f, p)]
            u.append(f)
    else:
        sol = json.load(open(mode))
        u = []
        for q in range(M):
            f = [0] * S.B
            for k, cbit in enumerate(sol["coef"][q]):
                if cbit:
                    f = [x ^ y for x, y in zip(f, S.pure[k])]
            u.append(f)
    best = S.best_subset(u, int(get("--orders", "8")))
    print(json.dumps({"u": mode, "outputs_held": len(best), "held": sorted(best)}))


if __name__ == "__main__" and "--anneal" not in sys.argv and "--anneal-set" not in sys.argv \
        and sys.argv[1:2] not in (["eval"], ["serve"], ["anneal_u"]):
    main()


def anneal_set(inst, outputs, steps, seed, out=None):
    """Search u to make every equation of `outputs` consistent: minimize the inconsistent count."""
    S = System(inst)
    rnd = random.Random(seed)
    M, K = inst["merged"], len(S.pure)
    coef = [[0] * K for _ in range(M)]
    u = [[0] * S.B for _ in range(M)]
    cur = S.inconsistency(u, outputs)
    best, best_coef, trace = cur, [row[:] for row in coef], [cur]
    T = 2.0
    for step in range(steps):
        q, k = rnd.randrange(M), rnd.randrange(K)
        coef[q][k] ^= 1
        u[q] = [x ^ y for x, y in zip(u[q], S.pure[k])]
        c = S.inconsistency(u, outputs)
        import math
        if c <= cur or rnd.random() < math.exp(-(c - cur) / T):
            cur = c
            if c < best:
                best, best_coef = c, [row[:] for row in coef]
        else:
            coef[q][k] ^= 1
            u[q] = [x ^ y for x, y in zip(u[q], S.pure[k])]
        T = max(0.05, T * 0.999)
        if step % 500 == 0:
            trace.append(cur)
    if out:
        json.dump({"coef": best_coef}, open(out, "w"))
    return best, trace


def anneal(inst, steps, seed, out=None):
    """Search u (the 480 coefficient bits): flip one, keep when the outputs held do not drop
    (a random restart of the order set each evaluation would be noise: a fixed seed per run)."""
    S = System(inst)
    rnd = random.Random(seed)
    M, K = inst["merged"], len(S.pure)
    coef = [[0] * K for _ in range(M)]
    u = [[0] * S.B for _ in range(M)]
    cur = len(S.best_subset(u, 4, seed))
    best = cur
    best_coef = [row[:] for row in coef]
    for step in range(steps):
        q, k = rnd.randrange(M), rnd.randrange(K)
        coef[q][k] ^= 1
        u[q] = [x ^ y for x, y in zip(u[q], S.pure[k])]
        sc = len(S.best_subset(u, 4, seed))
        if sc >= cur or rnd.random() < 0.02:
            cur = sc
            if sc > best:
                best = sc
                best_coef = [row[:] for row in coef]
        else:
            coef[q][k] ^= 1
            u[q] = [x ^ y for x, y in zip(u[q], S.pure[k])]
    if out:
        json.dump({"coef": best_coef}, open(out, "w"))
    return best


if __name__ == "__main__" and "--anneal-set" in sys.argv:
    a = sys.argv
    outs = [int(x) for x in a[a.index("--anneal-set") + 1].split(",")]
    steps = int(a[a.index("--steps") + 1]) if "--steps" in a else 2000
    best, trace = anneal_set(json.load(open(a[1])), outs, steps, int(a[a.index("--seed") + 1]) if "--seed" in a else 1,
                             a[a.index("--save") + 1] if "--save" in a else None)
    print(json.dumps({"outputs": outs, "steps": steps, "least_inconsistent": best, "trace": trace}))

if __name__ == "__main__" and "--anneal" in sys.argv:
    a = sys.argv
    print(json.dumps({"anneal_steps": int(a[a.index("--anneal") + 1]),
                      "best_outputs_held": anneal(json.load(open(a[1])), int(a[a.index("--anneal") + 1]),
                                                  int(a[a.index("--seed") + 1]) if "--seed" in a else 1,
                                                  a[a.index("--save") + 1] if "--save" in a else None)}))


# ---- the callable objective (dfthcsos2's joint search, inbox 19:50) ---------------------------------

def u_of(inst, S):
    """The deviations of an instance: from its optional 'u_coef' (merged x len(pure_basis) bits, as
    lists or 0/1 strings), else zero."""
    M = inst["merged"]
    coef = inst.get("u_coef")
    u = []
    for q in range(M):
        f = [0] * S.B
        if coef is not None:
            row = coef[q]
            row = [int(c) for c in row] if isinstance(row, str) else row
            for k, cbit in enumerate(row):
                if cbit:
                    f = [x ^ y for x, y in zip(f, S.pure[k])]
        u.append(f)
    return u


def evaluate_instance(inst, orders=4, seed=1):
    """JSON instance in; cells held (greedy over `orders` output orders, each output kept when its
    equations stay consistent with those kept), which, a finer score for an annealer (the equations
    of all outputs left inconsistent after elimination, outputs in a fixed order), and a solution
    verified by direct evaluation: the form bits, and s_o, t_o for every held output."""
    S = System(inst)
    u = u_of(inst, S)
    a = S.deviations(u)
    rows = {o: S.output_rows(o, a) for o in range(S.O)}
    by_count = sorted(range(S.O), key=lambda o: sum(1 for p in S.prods if o in p["outs"]))
    # the finer score: all outputs, fixed order
    piv, residual = {}, 0
    for o in by_count:
        for r, b in rows[o]:
            w, rb = r, b
            while w:
                p = w.bit_length() - 1
                if p in piv:
                    w ^= piv[p][0]
                    rb ^= piv[p][1]
                else:
                    piv[p] = (w, rb)
                    break
            else:
                residual += rb
    # cells held: greedy over orders, keeping the echelon of the best
    rnd = random.Random(seed)
    best, best_piv = [], {}
    for t in range(orders):
        order = list(by_count)
        if t:
            rnd.shuffle(order)
        pv, kept = {}, []
        for o in order:
            trial = dict(pv)
            ok = True
            for r, b in rows[o]:
                w, rb = r, b
                while w:
                    p = w.bit_length() - 1
                    if p in trial:
                        w ^= trial[p][0]
                        rb ^= trial[p][1]
                    else:
                        trial[p] = (w, rb)
                        break
                else:
                    if rb:
                        ok = False
                        break
            if ok:
                pv, kept = trial, kept + [o]
        if len(kept) > len(best):
            best, best_piv = kept, pv
    # a solution of the kept outputs' equations: back-substitution, free bits 0
    x = 0
    for lead in sorted(best_piv):
        row, rb = best_piv[lead]
        val = rb ^ (bin((row ^ (1 << lead)) & x).count("1") & 1)
        if val:
            x |= 1 << lead
    nY = len(S.Y)
    forms = []
    for i in range(len(S.prods)):
        b0 = i * S.per
        bitf = lambda v: (x >> v) & 1
        forms.append((bitf(b0), [bitf(b0 + 1 + j) for j in range(nY)], bitf(b0 + 1 + nY),
                      [bitf(b0 + 2 + nY + j) for j in range(nY)]))
    # direct evaluation of every output with these bits; s_o, t_o from its residual when it fits
    held, so, to = [], [0] * S.O, [[0] * nY for _ in range(S.O)]
    for o in range(S.O):
        res = list(S.rhs[o])
        if ("o", o) in a:
            res = [x ^ y for x, y in zip(res, a[("o", o)])]
        for i, p in enumerate(S.prods):
            if o not in p["outs"]:
                continue
            sF, rF, sG, rG = forms[i]
            aF, aG = a[i]
            hf, hg = bits(p["hf"]), bits(p["hg"])
            for h in range(S.B):
                dF = (sF + sum(rF[j] & S.Y[j][h] for j in range(nY)) + aF[h]) & 1
                dG = (sG + sum(rG[j] & S.Y[j][h] for j in range(nY)) + aG[h]) & 1
                res[h] ^= (hf[h] & dG) ^ (hg[h] & dF) ^ (dF & dG)
        # res must equal s_o + sum t_j Y_j: constant off the Y's, constant on each Y_j
        outside = [res[h] for h in range(S.B) if not any(S.Y[j][h] for j in range(nY))]
        ok = len(set(outside)) <= 1
        s0 = outside[0] if outside else 0
        tj = []
        for j in range(nY):
            on = [res[h] for h in range(S.B) if S.Y[j][h]]
            ok = ok and len(set(on)) <= 1
            tj.append((on[0] ^ s0) if on else 0)
        if ok:
            held.append(o)
            so[o], to[o] = s0, tj
    assert set(best) <= set(held), "the elimination's outputs do not all hold on direct evaluation"
    return {"cells_held": len(held), "held": sorted(held), "residual": residual,
            "solution": {"forms": forms, "so": so, "to": to}}


if __name__ == "__main__" and len(sys.argv) >= 3 and sys.argv[1] == "eval":
    inst = json.load(open(sys.argv[2]))
    r = evaluate_instance(inst, int(sys.argv[sys.argv.index("--orders") + 1]) if "--orders" in sys.argv else 4)
    if "--solution" in sys.argv:
        json.dump(r["solution"], open(sys.argv[sys.argv.index("--solution") + 1], "w"))
    del r["solution"]
    print(json.dumps(r))

if __name__ == "__main__" and len(sys.argv) >= 2 and sys.argv[1] == "serve":
    # one instance path a line on stdin, one JSON result a line on stdout (no solution unless the
    # line is "<path> <solution-out-path>")
    for line in sys.stdin:
        parts = line.split()
        if not parts:
            continue
        r = evaluate_instance(json.load(open(parts[0])))
        if len(parts) > 1:
            json.dump(r["solution"], open(parts[1], "w"))
        del r["solution"]
        r["instance"] = parts[0]
        print(json.dumps(r), flush=True)


# ---- E1 on dfthcsos2's transplant instances: u annealed from a start, scored (cells, -residual) ----

def score_u(S, u, orders=2, seed=1):
    a = S.deviations(u)
    rows = {o: S.output_rows(o, a) for o in range(S.O)}
    by_count = sorted(range(S.O), key=lambda o: sum(1 for p in S.prods if o in p["outs"]))

    def eliminate(order, stop_on_bad):
        piv, kept, bad = {}, [], 0
        for o in order:
            trial = dict(piv) if stop_on_bad else piv
            ok = True
            for r, b in rows[o]:
                w, rb = r, b
                while w:
                    p = w.bit_length() - 1
                    if p in trial:
                        w ^= trial[p][0]
                        rb ^= trial[p][1]
                    else:
                        trial[p] = (w, rb)
                        break
                else:
                    if rb:
                        bad += 1
                        ok = False
                        if stop_on_bad:
                            break
            if stop_on_bad and ok:
                piv = trial
                kept.append(o)
        return kept, bad
    _, residual = eliminate(by_count, False)
    rnd = random.Random(seed)
    best = 0
    for t in range(orders):
        order = list(by_count)
        if t:
            rnd.shuffle(order)
        kept, _ = eliminate(order, True)
        best = max(best, len(kept))
    return best, residual


def anneal_u(inst, start, steps, seed, out=None):
    import math
    S = System(inst)
    rnd = random.Random(seed)
    M, B = inst["merged"], S.B
    his = u_of(inst, S)
    if start == "zero":
        u = [[0] * B for _ in range(M)]
    elif start == "random":
        u = [[rnd.randrange(2) for _ in range(B)] for _ in range(M)]
    elif start.startswith("his:"):
        u = [row[:] for row in his]
        for _ in range(int(start[4:])):
            q, h = rnd.randrange(M), rnd.randrange(B)
            u[q][h] ^= 1
    else:
        raise SystemExit("start: zero, random or his:<flips>")
    cells, res = score_u(S, u)
    cur = (cells, -res)
    best, best_u, trace = cur, [row[:] for row in u], [cur]
    T = 1.0
    for step in range(steps):
        q, h = rnd.randrange(M), rnd.randrange(B)
        u[q][h] ^= 1
        c2, r2 = score_u(S, u)
        new = (c2, -r2)
        gain = (new[0] - cur[0]) * 50 + (new[1] - cur[1])
        if gain >= 0 or rnd.random() < math.exp(gain / max(T, 1e-3)):
            cur = new
            if new > best:
                best, best_u = new, [row[:] for row in u]
        else:
            u[q][h] ^= 1
        T = max(0.05, T * 0.999)
        if step % 250 == 0:
            trace.append(cur)
    dist = sum(best_u[q][h] != his[q][h] for q in range(M) for h in range(B))
    if out:
        json.dump({"u_coef": best_u}, open(out, "w"))
    return {"start": start, "steps": steps, "seed": seed, "best_cells": best[0], "best_residual": -best[1],
            "distance_to_his_u": dist, "u_bits": M * B, "trace": trace}


if __name__ == "__main__" and len(sys.argv) >= 3 and sys.argv[1] == "anneal_u":
    a = sys.argv
    get = lambda f, d: a[a.index(f) + 1] if f in a else d
    r = anneal_u(json.load(open(a[2])), get("--start", "zero"), int(get("--steps", "2000")), int(get("--seed", "1")),
                 get("--save", None))
    r["instance"] = a[2]
    print(json.dumps(r))
