#!/usr/bin/env python3
"""sat_piggy_block.py: the point system solved by exact block steps (lane dqi2; item 0).

    sat_piggy_block.py <instance.json> [--start zero|random|his:<flips>] [--rounds R] [--seed S]
                       [--save out.json]

On dfthcsos2's transplant instances the merged directions u_q are any bank functions (the pure basis
is the unit functions) and every term is pointwise in the bank h. So with the shared bits fixed (each
form's constant s_f, each output's s_o) the system falls apart into one small system per bank: the
M unknowns u_q(h) against the outputs' equations at h, quadratic, solved here by enumerating all
2^M values (numpy). With u fixed it is linear in the shared bits (sat_piggy_lin's exact solve).
The two exact block steps alternate: s-step (sat_piggy_lin.evaluate_instance: the most outputs that
hold, and their bits), u-step (per bank, the u(h) that satisfies the most of the outputs' equations,
the outputs held so far weighted first, ties kept at the current value). Prints one JSON line: the
cells held after each round, the best, and the distance of the best u to the instance's own u_coef.
Helpers are not supported (none in the transplant instances).
"""
import json
import random
import sys
import os

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sat_piggy_lin as L  # noqa: E402


def main():
    a = sys.argv
    inst = json.load(open(a[1]))
    get = lambda f, d: a[a.index(f) + 1] if f in a else d
    start, rounds, seed = get("--start", "zero"), int(get("--rounds", "20")), int(get("--seed", "1"))
    if inst.get("helpers"):
        raise SystemExit("helpers are not supported here")
    S = L.System(inst)
    B, O, M = S.B, S.O, inst["merged"]
    rnd = random.Random(seed)
    his = L.u_of(inst, S)
    if start == "zero":
        u = [[0] * B for _ in range(M)]
    elif start == "random":
        u = [[rnd.randrange(2) for _ in range(B)] for _ in range(M)]
    else:
        u = [row[:] for row in his]
        for _ in range(int(start.split(":")[1])):
            u[rnd.randrange(M)][rnd.randrange(B)] ^= 1
    prods = inst["products"]
    hf = np.array([[int(c) for c in p["hf"]] for p in prods], dtype=np.uint8)   # products x banks
    hg = np.array([[int(c) for c in p["hg"]] for p in prods], dtype=np.uint8)
    rhs = np.array([[int(c) for c in r] for r in inst["rhs"]], dtype=np.uint8)  # outputs x banks
    mF = [sum(1 << q for q in p["alpha_f"]) for p in prods]
    mG = [sum(1 << q for q in p["alpha_g"]) for p in prods]
    beta = [sum(1 << q for q in qs) for qs in inst.get("beta", [[]] * O)]
    outs_of = [p["outs"] for p in prods]
    cand = np.arange(1 << M, dtype=np.int64)
    pc = np.array([bin(x).count("1") & 1 for x in range(1 << min(M, 16))], dtype=np.uint8)

    def parity(x):
        if M <= 16:
            return pc[x]
        return (pc[x & 0xFFFF] ^ pc[x >> 16]).astype(np.uint8)
    parF = [parity(cand & m) for m in mF]
    parG = [parity(cand & m) for m in mG]
    parB = [parity(cand & m) for m in beta]

    def u_step(sF, sG, so, held):
        """Per bank: the u(h) satisfying the most outputs' equations (held outputs weighted O+1)."""
        w = np.array([O + 1 if o in held else 1 for o in range(O)], dtype=np.int64)
        changed = 0
        for h in range(B):
            lhs = np.zeros((O, 1 << M), dtype=np.uint8)
            for i in range(len(prods)):
                dF = parF[i] ^ sF[i]
                dG = parG[i] ^ sG[i]
                t = (hf[i, h] & dG) ^ (hg[i, h] & dF) ^ (dF & dG)
                for o in outs_of[i]:
                    lhs[o] ^= t
            for o in range(O):
                lhs[o] ^= parB[o] ^ so[o] ^ rhs[o, h]
            score = ((1 - lhs).astype(np.int64) * w[:, None]).sum(axis=0)
            cur = sum(((u[q][h]) << q) for q in range(M))
            best = int(score.max())
            if score[cur] < best:
                x = int(np.argmax(score))
                for q in range(M):
                    if u[q][h] != (x >> q) & 1:
                        u[q][h] ^= 1
                        changed += 1
        return changed

    hist, best, best_u = [], -1, None
    for r in range(rounds):
        inst["u_coef"] = u
        ev = L.evaluate_instance(inst, orders=4, seed=r + 1)
        cells = ev["cells_held"]
        hist.append(cells)
        if cells > best:
            best, best_u = cells, [row[:] for row in u]
        if cells == O:
            break
        sol = ev["solution"]
        sF = [f[0] for f in sol["forms"]]
        sG = [f[2] for f in sol["forms"]]
        if u_step(sF, sG, sol["so"], set(ev["held"])) == 0:
            # stuck: perturb the shared bits of a random output's products and go on
            for i in range(len(prods)):
                if rnd.random() < 0.05:
                    sF[i] ^= 1
            u_step(sF, sG, sol["so"], set(ev["held"]))
    dist = sum(best_u[q][h] != his[q][h] for q in range(M) for h in range(B))
    if "--save" in a:
        json.dump({"u_coef": best_u}, open(get("--save", None), "w"))
    print(json.dumps({"instance": a[1], "start": start, "M": M, "rounds": len(hist), "cells_by_round": hist,
                      "best_cells": best, "distance_to_his_u": dist, "u_bits": M * B}))


if __name__ == "__main__":
    main()
