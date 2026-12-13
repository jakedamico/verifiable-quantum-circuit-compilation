#!/usr/bin/env python3
"""The failure table: for every failing input, its error weight and the first inversion of zero.

    .venv/bin/python docs/dqi/tools/failsites.py <bursts.tsv> <events root> <repro dir or files>...

<events root>/<name>/events.bin is `gen_dqi_tofsig --events --input <name>.json` (one input on
2,048 outcome streams). The weight is the Berlekamp-Massey length of the 70 syndromes in the
repro file. The site is the first burst of at least 15 Toffolis in which every Toffoli has both
controls 0 on every stream: both operands of a product are zero, which for the norm product of
an inversion in GF(2^24) means the inversion's input is zero. (Bursts of 9, the GF(16) blocks,
are zero on passing inputs too and are skipped.) Prints one row an input and the sites by count.
"""
import collections
import csv
import glob
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from gf import kinv, kmul  # noqa: E402

EV = np.dtype([("k", "<u8"), ("f", "u1")])


def bm_length(s):
    """Length of the shortest LFSR generating the sequence s over GF(2^12)."""
    c, b = [1], [1]
    L, m, bb = 0, 1, 1
    for n in range(len(s)):
        d = s[n]
        for i in range(1, L + 1):
            if i < len(c):
                d ^= kmul(c[i], s[n - i])
        if d == 0:
            m += 1
        else:
            coef = kmul(d, kinv(bb))
            t = list(c)
            need = len(b) + m
            if len(c) < need:
                c = c + [0] * (need - len(c))
            for i, x in enumerate(b):
                c[i + m] ^= kmul(coef, x)
            if 2 * L <= n:
                L, b, bb, m = n + 1 - L, t, d, 1
            else:
                m += 1
    return L


def main():
    rows = list(csv.DictReader(open(sys.argv[1]), delimiter="\t"))
    i0 = np.array([int(r["i0"]) for r in rows])
    n = np.array([int(r["n"]) for r in rows])
    root = sys.argv[2]
    files = []
    for a in sys.argv[3:]:
        files += sorted(glob.glob(os.path.join(a, "*.json"))) if os.path.isdir(a) else [a]
    sites = collections.Counter()
    by_weight = collections.Counter()
    print("input\tweight\tphase\tinstruction\tunit (Toffolis of the all-zero bursts that follow)")
    for path in files:
        name = os.path.basename(path)[:-5]
        ev_path = os.path.join(root, name, "events.bin")
        if not os.path.exists(ev_path):
            continue
        st = json.load(open(path))["set"]
        w = bm_length([st[f"S{i}"] for i in range(70)])
        f = np.fromfile(ev_path, dtype=EV)["f"]
        both0 = ((f & 1) & ((f >> 2) & 1)).astype(np.int64)
        cb = np.concatenate([[0], np.cumsum(both0)])
        nb = cb[i0 + n] - cb[i0]
        site = None
        for j in range(len(rows)):
            if rows[j]["phase"] != "I" and n[j] >= 15 and nb[j] == n[j]:
                unit = []
                k = j
                while k < len(rows) and (nb[k] == n[k] or n[k] <= 11) and len(unit) < 8:
                    if nb[k] == n[k] and n[k] >= 12:
                        unit.append(int(n[k]))
                    k += 1
                site = (rows[j]["phase"], int(rows[j]["k0"]), "+".join(map(str, unit)))
                break
        if site is None:
            print(f"{name}\t{w}\t-\t-\tno all-zero burst of 15 or more")
            sites[("none", 0, "")] += 1
        else:
            print(f"{name}\t{w}\t{site[0]}\t{site[1]}\t{site[2]}")
            sites[site] += 1
        by_weight[w] += 1
    print()
    print("sites by count:")
    for (ph, k, unit), m in sorted(sites.items(), key=lambda kv: (-kv[1], kv[0][1])):
        print(f"  {m:3d}  phase {ph}  instruction {k}  {unit}")
    print("weights:", dict(sorted(by_weight.items())))


if __name__ == "__main__":
    main()
