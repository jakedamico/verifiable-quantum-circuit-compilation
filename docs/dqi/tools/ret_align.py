#!/usr/bin/env python3
"""Align a forward stage of a DQI netlist with its return, unit by unit.

    .venv/bin/python docs/dqi/tools/ret_align.py <bursts.tsv> <sig0 dir> <f0> <f1> <r0> <r1> [--show N]

The bursts of [f0, f1) (forward) and [r0, r1) (return) are cut into units by burst shape (an
inverse in GF(2^24), a product of GF(2^24) as eleven GF(16) blocks, the jet, the normalizers,
divisions; everything else one burst a unit; see UNITS). The return should be the forward read
backwards with each unit replaced by its return form, so the forward list is reversed and the two
are aligned by dynamic programming (Needleman-Wunsch): a pair scores by kind (equal kinds, or a
kind and its known return form), a gap costs its Toffolis. Prints the premium by aligned kind
pair, and the units with no partner (extra on the return, or forward only), with Toffolis executed
per shot (ret_cost.py on our draw).
"""
import collections
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from ret_cost import Tof  # noqa: E402

UNITS = [("J", [42, 15, 36, 40, 20, 15] + [9] * 11), ("RJ", [15, 36, 40, 20, 15] + [9] * 11 + [15, 36, 47]),
         ("INV168", [42, 15, 36, 40, 20, 15]), ("LI", [42, 15, 36, 35, 37, 45]), ("RLI", [42, 15, 36, 35, 37]),
         ("N172", [42, 15, 37, 46, 32]), ("N184", [42, 15, 36, 48, 43]), ("D126", [15, 36, 40, 20, 15]),
         ("D140", [42, 15, 36, 47]), ("D98", [15, 36, 47]), ("L", [9] * 11)]
PARTNER = {("J", "RJ"), ("LI", "RLI"), ("N172", "N184"), ("INV168", "D126"), ("D126", "D126"), ("J", "J")}


def units(rows, t, a, b):
    bs = [r for r in rows if a <= int(r["k0"]) < b]
    toks = [(int(r["n"]), r["conditional"] != "0", int(r["k0"]), int(r["k1"])) for r in bs]
    out = []
    i = 0
    while i < len(toks):
        hit = None
        for name, p in UNITS:
            if [x[0] for x in toks[i:i + len(p)]] == p:
                hit = (name, len(p))
                break
        n = hit[1] if hit else 1
        name = hit[0] if hit else (("K" if toks[i][0] == 42 else str(toks[i][0])) + ("c" if toks[i][1] else ""))
        e = t.between(toks[i][2], toks[i + n - 1][3] + 1)[1]
        out.append((name, e, toks[i][2]))
        i += n
    return out


def score(x, y):
    if x[0] == y[0] or (x[0], y[0]) in PARTNER:
        return 2.0
    if x[0].rstrip("c") == y[0].rstrip("c"):
        return 1.0
    return None


def align(F, R):
    n, m = len(F), len(R)
    import numpy as np
    S = np.full((n + 1, m + 1), -1e18)
    S[0, 0] = 0
    bt = np.zeros((n + 1, m + 1), dtype=np.int8)
    gf = [x[1] / 50.0 for x in F]
    gr = [y[1] / 50.0 for y in R]
    for i in range(n + 1):
        for j in range(m + 1):
            if i == 0 and j == 0:
                continue
            best, how = -1e18, 0
            if i and j:
                s = score(F[i - 1], R[j - 1])
                if s is not None and S[i - 1, j - 1] + s > best:
                    best, how = S[i - 1, j - 1] + s, 1
            if i and S[i - 1, j] - gf[i - 1] - 0.5 > best:
                best, how = S[i - 1, j] - gf[i - 1] - 0.5, 2
            if j and S[i, j - 1] - gr[j - 1] - 0.5 > best:
                best, how = S[i, j - 1] - gr[j - 1] - 0.5, 3
            S[i, j], bt[i, j] = best, how
    i, j, path = n, m, []
    while i or j:
        h = bt[i, j]
        if h == 1:
            path.append((F[i - 1], R[j - 1]))
            i, j = i - 1, j - 1
        elif h == 2:
            path.append((F[i - 1], None))
            i -= 1
        else:
            path.append((None, R[j - 1]))
            j -= 1
    return path[::-1]


def main():
    bursts, sig = sys.argv[1], sys.argv[2]
    f0, f1, r0, r1 = (int(x) for x in sys.argv[3:7])
    show = int(sys.argv[sys.argv.index("--show") + 1]) if "--show" in sys.argv else 0
    rows = list(csv.DictReader(open(bursts), delimiter="\t"))
    t = Tof(sig)
    F = units(rows, t, f0, f1)[::-1]
    R = units(rows, t, r0, r1)
    path = align(F, R)
    pair = collections.defaultdict(lambda: [0, 0.0, 0.0])
    for x, y in path:
        key = (x[0] if x else "-", y[0] if y else "-")
        pair[key][0] += 1
        pair[key][1] += x[1] if x else 0
        pair[key][2] += y[1] if y else 0
    tf = sum(x[1] for x in F)
    tr = sum(y[1] for y in R)
    print(f"forward {tf:.1f}  return {tr:.1f}  premium {tr - tf:+.1f}  ({len(F)} and {len(R)} units)")
    print(f"{'forward':>8s} {'return':>8s} {'n':>5s} {'fwd':>10s} {'ret':>10s} {'premium':>9s}")
    for key, (c, a, b) in sorted(pair.items(), key=lambda kv: -abs(kv[1][2] - kv[1][1])):
        print(f"{key[0]:>8s} {key[1]:>8s} {c:5d} {a:10.1f} {b:10.1f} {b - a:+9.1f}")
    if show:
        for x, y in path[:show]:
            print(f"  {x[0] if x else '':8s} {x[2] if x else '':>10} | {y[0] if y else '':8s} {y[2] if y else '':>10}")


if __name__ == "__main__":
    main()
