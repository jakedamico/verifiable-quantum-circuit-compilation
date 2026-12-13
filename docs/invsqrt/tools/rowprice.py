#!/usr/bin/env python3
"""The price of each forward row of the record and of its undo, from a gen_invsqrt_pubscan scan.

    .venv/bin/python -I docs/invsqrt/tools/rowprice.py <pubscan-prefix>

A forward row is the instructions up to the end of its adder chain (Toffolis linked by their
carry wire; the model's rows of docs/invsqrt/model.md). Its undo is found by repayment: the
measurement outcomes a row produces are used as conditions where the undo holds that row's
carries again. Every Toffoli of the undo half is given to the row whose outcome bits are
referenced nearest to it (before or after), inside the stage's own undo. Prints, per stage and
row: Toffolis per shot forward and in the undo, and the measurements of the row.
"""
import bisect
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scanlib import TOF, Scan  # noqa: E402

# the model's forward cuts (model.md section 1): stage, first, last
STAGES = [("NORM..CENTRE", 0, 1802), ("DIV1", 1803, 3939), ("DIV2", 3940, 5618), ("HO", 5619, 6453),
          ("MAIN", 6454, 9014)]
UNDO_FIRST = 12120
UNDO_HEAD = 33720          # from here the undo is CENTRE's, ROOT's and NORM's (public.md 5.1): no outcome of theirs is used late


def chains(ops, a, b):
    """ends of the adder chains (>= 2 linked Toffolis) in [a, b]"""
    idx = [o["i"] for o in ops[a:b + 1] if o["name"] == "CCX"]
    ends, k = [], 0
    while k < len(idx):
        n = 1
        while k + 1 < len(idx) and idx[k + 1] - idx[k] <= 12 and ops[idx[k]]["q"][2] in (
                ops[idx[k + 1] - 1]["q"][:1] + ops[idx[k + 1] - 2]["q"][:1]):
            k += 1
            n += 1
        if n >= 2:
            ends.append(idx[k])
        k += 1
    return ends


def main():
    sc = Scan(sys.argv[1])
    ops = sc.ops
    rows = []                                   # (stage, row number, first, last)
    for name, a, b in STAGES:
        if name in ("NORM..CENTRE", "HO"):
            rows.append((name, 0, a, b))
            continue
        ends = chains(ops, a, b)
        # a chain ends 6 instructions after its last Toffoli (the top step); the row runs to there
        prev = a
        for r, e in enumerate(ends, start=1):
            last = min(b, e + 6) if r < len(ends) else b
            rows.append((name, r, prev, last))
            prev = last + 1
    owner = {}                                  # outcome bit -> row index
    for ri, (name, r, a, b) in enumerate(rows):
        for o in ops[a:b + 1]:
            if o["name"].startswith("HMR") and o["b0"] is not None:
                owner[o["b0"]] = ri
    # undo: instructions that use a forward outcome as their condition
    marks = [(o["i"], owner[o["bc"]]) for o in ops[UNDO_FIRST:] if o["bc"] is not None and o["bc"] in owner]
    pos = [m[0] for m in marks]
    undo = [0.0] * len(rows)
    for o in ops[UNDO_FIRST:]:
        if o["name"] not in TOF or not marks:
            continue
        if o["i"] >= UNDO_HEAD:
            undo[0] += o["exec"]
            continue
        k = bisect.bisect_left(pos, o["i"])
        cands = [marks[j] for j in (k - 1, k) if 0 <= j < len(marks)]
        ri = min(cands, key=lambda m: abs(m[0] - o["i"]))[1]
        undo[ri] += o["exec"]
    fwd = [sum(o["exec"] for o in ops[a:b + 1] if o["name"] in TOF) for (_, _, a, b) in rows]
    hmr = [sum(1 for o in ops[a:b + 1] if o["name"].startswith("HMR")) for (_, _, a, b) in rows]
    print("stage\trow\tfirst\tlast\tforward\tundo\tboth\tHMR")
    tot = {}
    for (name, r, a, b), f, u, h in zip(rows, fwd, undo, hmr):
        print(f"{name}\t{r}\t{a}\t{b}\t{f:.2f}\t{u:.2f}\t{f + u:.2f}\t{h}")
        t = tot.setdefault(name, [0.0, 0.0])
        t[0] += f
        t[1] += u
    print()
    for name, (f, u) in tot.items():
        print(f"{name}\tall\t\t\t{f:.2f}\t{u:.2f}\t{f + u:.2f}")
    end = sum(o["exec"] for o in ops[9015:UNDO_FIRST] if o["name"] in TOF)
    print(f"END\tall\t9015\t{UNDO_FIRST - 1}\t{end:.2f}")
    print(f"total\t\t\t\t{sum(fwd):.2f}\t{sum(undo):.2f}\t{sum(fwd) + sum(undo) + end:.2f}")


if __name__ == "__main__":
    main()
