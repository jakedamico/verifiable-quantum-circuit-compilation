#!/usr/bin/env python3
"""The row map of a public invsqrt circuit: every Toffoli of a phase, grouped into rows,
with what each row reads and writes.

    .venv/bin/python -I docs/invsqrt/tools/rowmap.py <scan-prefix> <cuts.json> [--phase NAME] [--tsv]

From a gen_invsqrt_pubscan scan and a cuts file ([[name, first instruction], ...]).
Within a phase a wire is "in scratch use" from a Toffoli that writes it to its next
X-basis measurement in the same phase; a wire a Toffoli writes that is not measured
again in the phase is data. A row is a maximal stretch of instructions during which some
wire is in scratch use, together with the Toffolis onto data that follow it before the
next stretch starts. For each row:

    first, last   instruction range (first Toffoli to last measurement or Toffoli)
    Tof           Toffolis as written / as run per shot on the scan's inputs
    stages        each Toffoli as  c1 c2 > t  ; a target in [brackets] is a data wire
                  (a carry added into the number, or a product kept); "?b" marks a
                  conditional one with its bit
    ctl           the wire that conditionally complements the row's window: the control
                  of 4 or more CX in the 24 instructions before the row whose targets
                  the row's Toffolis read (the quotient digit that selects add or subtract)
    bits          the measurement bits the row writes

--tsv prints one line per Toffoli instead (phase, row, instruction, name, c1, c2, target,
target kind, condition bit, runs per shot) for other tools.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scanlib import Scan, TOF  # noqa: E402


def rows_of(sc, a, b):
    ops = sc.ops[a:b]
    # next measurement of each wire inside the phase, per instruction
    hmr_after = {}
    nxt = {}
    for op in reversed(ops):
        if op["name"].startswith("HMR"):
            nxt[op["q"][0]] = op["i"]
        hmr_after[op["i"]] = dict(nxt)
    in_use = {}   # wire -> the measurement that ends its use
    rows = []
    cur = None
    for op in ops:
        i = op["i"]
        if op["name"].startswith("HMR") and op["q"][0] in in_use:
            del in_use[op["q"][0]]
            if cur is not None:
                cur["last"] = i
                if op["b0"] is not None:
                    cur["bits"].append(op["b0"])
        if op["name"] in TOF:
            tgt = op["q"][2]
            scratch = op["name"].startswith("CCX") and tgt in hmr_after[i]
            if cur is None or (not in_use and cur["closed"] and scratch):
                cur = dict(first=i, last=i, tofs=[], bits=[], closed=False)
                rows.append(cur)
            cur["tofs"].append((op, "scratch" if scratch else "data"))
            cur["last"] = i
            if scratch:
                in_use[tgt] = hmr_after[i][tgt]
        if cur is not None and not in_use:
            cur["closed"] = True
    for r in rows:
        reads = set()
        for op, _ in r["tofs"]:
            reads.update(op["q"])
        cnt = {}
        for op in sc.ops[max(a, r["first"] - 24):r["first"]]:
            if op["name"] == "CX" and op["q"][1] in reads:
                cnt[op["q"][0]] = cnt.get(op["q"][0], 0) + 1
        best = max(cnt.items(), key=lambda kv: kv[1]) if cnt else (None, 0)
        r["ctl"] = best[0] if best[1] >= 4 else None
    return rows


def main():
    sc = Scan(sys.argv[1])
    cuts = json.load(open(sys.argv[2]))
    only = sys.argv[sys.argv.index("--phase") + 1] if "--phase" in sys.argv else None
    tsv = "--tsv" in sys.argv
    bounds = [c[1] for c in cuts] + [len(sc.ops)]
    if tsv:
        print("phase\trow\tinstruction\tname\tc1\tc2\ttarget\tkind\tbit\truns")
    for (name, a), b in zip(cuts, bounds[1:]):
        if only and name != only:
            continue
        rows = rows_of(sc, a, b)
        if not tsv:
            tot = sum(op["exec"] for r in rows for op, _ in r["tofs"])
            print(f"## {name}: instructions {a} to {b - 1}, {len(rows)} rows, {tot:.2f} Toffolis a shot")
        for k, r in enumerate(rows):
            if tsv:
                for op, kind in r["tofs"]:
                    print(f"{name}\t{k + 1}\t{op['i']}\t{op['name']}\t{op['q'][0]}\t{op['q'][1]}\t{op['q'][2]}\t{kind}\t"
                          f"{'' if op['bc'] is None else op['bc']}\t{op['exec']:.4f}")
                continue
            stages = []
            for op, kind in r["tofs"]:
                t = f"q{op['q'][2]}" if kind == "scratch" else f"[q{op['q'][2]}]"
                s = f"q{op['q'][0]} q{op['q'][1]} > {t}"
                if op["name"].startswith("CSWAP"):
                    s = f"swap q{op['q'][1]} q{op['q'][2]} if q{op['q'][0]}"
                elif op["name"].startswith("CCZ"):
                    s = f"ccz q{op['q'][0]} q{op['q'][1]} q{op['q'][2]}"
                if op["bc"] is not None:
                    s += f" ?b{op['bc']}"
                stages.append(s)
            run = sum(op["exec"] for op, _ in r["tofs"])
            bits = f"b{r['bits'][0]}..b{r['bits'][-1]}" if r["bits"] else "-"
            ctl = f"q{r['ctl']}" if r["ctl"] is not None else "-"
            print(f"{k + 1}\t{r['first']}\t{r['last']}\t{len(r['tofs'])} / {run:.2f}\tctl {ctl}\tbits {bits}\t" + "; ".join(stages))


if __name__ == "__main__":
    main()
