#!/usr/bin/env python3
"""Read each product of a DQI netlist as field arithmetic on named wires.

    .venv/bin/python docs/dqi/tools/lift.py <sig dir> <bursts.tsv> [--phase F] [--limit N] [--out lifted.tsv]

For every burst of 42 Toffolis with two 12-dimensional operand spaces (regions.py), this
  1. finds the 12 wires that hold each operand just before the burst (the wires whose value
     lies in the operand space) and the wires the burst changes,
  2. fits each changed wire as  (a GF(2) combination of the wires before)  +  (a bilinear form
     of the two operands): 2,048 shots, at most 900 + 144 unknowns,
  3. solves for the bases in which that bilinear map is multiplication in GF(2^12)
     (gf.field_gauge), checks it, and tests whether each word sits on its wires in the
     polynomial basis (wire j = the coefficient of x^(d_j)).
One row a burst: where, the three wire lists in bit order, and what was found.
"""
import csv
import sys
import time

import numpy as np

sys.path.insert(0, __import__("os").path.dirname(__file__))
from gf import check_gauge, field_gauge, monomial_order  # noqa: E402
from sigio import Bounds, Solver, Span, load_tof, vec  # noqa: E402


def pick_wires(space, state, want):
    """Qubits whose value lies in `space`, an independent subset that spans it (or None)."""
    sp = Span()
    wires = []
    for q, v in enumerate(state):
        if v and space.has(v) and sp.add(v):
            wires.append(q)
            if len(wires) == want:
                break
    return wires if len(wires) == want else None


def oriented(T, i0, i1):
    """The control values of records i0..i1 split into the two operand sides."""
    U, V = Span(), Span()
    for i in range(i0, i1):
        r = T[i]
        a, b = vec(r["a"]), vec(r["b"])
        if i > i0:
            straight = (U.reduce(a) != 0) + (V.reduce(b) != 0)
            swapped = (U.reduce(b) != 0) + (V.reduce(a) != 0)
            if swapped < straight:
                a, b = b, a
        U.add(a)
        V.add(b)
    return U, V


def lift_burst(T, i0, i1, pre, post):
    U, V = oriented(T, i0, i1)
    if U.rank != 12 or V.rank != 12:
        return {"status": "not 12x12"}
    uw = pick_wires(U, pre, 12)
    vw = pick_wires(V, pre, 12)
    if uw is None or vw is None:
        return {"status": "operand not on 12 wires"}
    live = [q for q, v in enumerate(pre) if v]
    gens = [pre[q] for q in live]
    for s in range(12):
        for t in range(12):
            gens.append(pre[uw[s]] & pre[vw[t]])
    solver = Solver(gens)
    nl = len(live)
    outs = []
    for q in range(len(pre)):
        if post[q] == pre[q]:
            continue
        sol = solver.solve(post[q])
        if sol is None:
            return {"status": "a changed wire is not linear + bilinear", "wire": q, "U": uw, "V": vw}
        g = sol >> nl
        if g:
            lin = [live[j] for j in range(nl) if sol >> j & 1]
            outs.append((q, g, lin))
    # 12 output wires with independent forms
    sp = Span()
    ow = []
    for q, g, lin in outs:
        if sp.add(g):
            ow.append((q, g, lin))
    if len(ow) != 12:
        return {"status": f"{len(ow)} independent outputs", "U": uw, "V": vw, "outs": [o[0] for o in outs]}
    G = np.zeros((12, 12, 12), dtype=np.uint8)
    for w, (q, g, lin) in enumerate(ow):
        for s in range(12):
            for t in range(12):
                G[w, s, t] = g >> (12 * s + t) & 1
    fg = field_gauge(G)
    if fg is None or not check_gauge(G, *fg):
        return {"status": "not a field product", "U": uw, "V": vw, "W": [o[0] for o in ow]}
    A, B, C = fg
    # Frobenius: all three maps may be raised to 2^e together; find e that makes them monomial
    from gf import ksq
    best = None
    for e in range(12):
        Ae, Be, Ce = [ksq(x, e) for x in A], [ksq(x, e) for x in B], [ksq(x, e) for x in C]
        oa, ob, oc = monomial_order(Ae), monomial_order(Be), monomial_order(Ce)
        score = (oa is not None) + (ob is not None) + (oc is not None)
        if best is None or score > best[0]:
            best = (score, e, oa, ob, oc, Ae, Be, Ce)
    score, e, oa, ob, oc, Ae, Be, Ce = best
    return {"status": "field product", "U": uw, "V": vw, "W": [o[0] for o in ow], "frob": e,
            "orderU": oa, "orderV": ob, "orderW": oc, "A": Ae, "B": Be, "C": Ce,
            "extra_outs": len(outs) - 12,
            "accumulates": [sorted(set(lin)) for (_, _, lin) in ow]}


def main():
    d, bursts_path = sys.argv[1], sys.argv[2]
    phase = sys.argv[sys.argv.index("--phase") + 1] if "--phase" in sys.argv else None
    limit = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    T = load_tof(d)
    rows = [r for r in csv.DictReader(open(bursts_path), delimiter="\t") if r["phase"] != "I"]
    it = iter(Bounds(d))
    k, state, _ = next(it)
    pre = list(state)
    done = 0
    t0 = time.time()
    tally = {}
    for r in rows:
        k, state, _ = next(it)
        post = list(state)
        if (r["n"], r["dimU"], r["dimV"]) == ("42", "12", "12") and (phase is None or r["phase"] == phase):
            res = lift_burst(T, int(r["i0"]), int(r["i0"]) + 42, pre, post)
            tally[res["status"]] = tally.get(res["status"], 0) + 1
            if done < 12 or res["status"] != "field product":
                show = {x: res[x] for x in res if x not in ("A", "B", "C", "accumulates")}
                print(r["phase"], r["k0"], show)
            done += 1
            if limit and done >= limit:
                break
        pre = post
    print(tally, f"{time.time() - t0:.1f} s for {done} bursts")


if __name__ == "__main__":
    main()
