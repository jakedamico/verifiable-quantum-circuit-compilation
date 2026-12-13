#!/usr/bin/env python3
"""Every adder row of a public invsqrt circuit against the pebbling optimum.

    .venv/bin/python -I docs/invsqrt/tools/rowfit.py <scan-prefix> <cuts.json> [--phase NAME] [--rows]

For each phase of cuts.json ([[name, first instruction], ...]) the rows are found from the
scan (gen_invsqrt_pubscan): a scratch wire is one that Toffolis with two or more
different control pairs write in the phase (a wire reused for different carries). A row
pairs each operand wire with one partner (divisor bit j with window bit j), so a Toffoli
on two data wires of which one already has another partner starts the next row; a row
runs to the instruction before the next row's first Toffoli. Per row:

    n       distinct control pairs whose Toffoli writes a scratch wire: the carries
    tops    Toffolis that write a wire that is not scratch (a carry added into data)
    s       scratch wires the row uses
    idle    wires that are zero on every scanned input through the whole row
    paid    Toffolis a shot as executed on the scan's inputs
    opt(s)  tops + the fewest expected Toffolis for n carries on s scratch wires
            (gen_invsqrt_pebble; the game is described in gen/invsqrt/pebble.cc)
    opt(s + idle)  the same with the idle wires used as scratch as well

paid - opt(s) is what the row loses to the optimum on its own wires; opt(s) - opt(s + idle)
is what the idle wires would buy. Liveness is sampled (65,536 inputs): a wire that is
nonzero only on rare inputs can look idle; an all-x scan (gen_invsqrt_statescan) decides.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scanlib import Scan, TOF  # noqa: E402

# The solver's table is 4^n numbers: it refuses n over 13 itself, and nothing here asks for
# more than MAX_N. A "row" with more carries than that is a stretch this tool failed to
# cut into rows; it is reported as it is and no optimum is claimed for it.
MAX_N = 12

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
_cache = {}


def optimum(n, s):
    if n == 0:
        return 0.0
    if n > MAX_N:
        return None
    s = max(1, min(s, n))
    if (n, s) not in _cache:
        if s < 2 and n > 1:
            _cache[(n, s)] = float("inf")
        else:
            out = subprocess.run([os.path.join(ROOT, "build/clang-release/gen_invsqrt_pebble"), "solve", str(n), str(s)],
                                 capture_output=True, text=True, check=True).stdout
            _cache[(n, s)] = float(out.split(":")[1].split()[0])
    return _cache[(n, s)]


def phase_rows(sc, a, b):
    ops = sc.ops[a:b]
    pairs_by_target = {}
    for op in ops:
        if op["name"] in ("CCX", "CCX_IF"):
            pairs_by_target.setdefault(op["q"][2], set()).add(frozenset(op["q"][:2]))
    scratch = {t for t, ps in pairs_by_target.items() if len(ps) >= 2}
    # A row pairs each operand wire with one partner (divisor bit j with window bit j). A
    # Toffoli on two data wires of which one already has another partner starts a new row.
    rows = []
    cur = None
    partner = {}
    for op in ops:
        if op["name"] not in TOF:
            continue
        u, v = op["q"][0], op["q"][1]
        data_pair = op["name"] in ("CCX", "CCX_IF") and u not in scratch and v not in scratch
        clash = data_pair and (partner.get(u, v) != v or partner.get(v, u) != u)
        if cur is None or clash:
            cur = dict(first=op["i"], ops=[])
            rows.append(cur)
            partner = {}
        if data_pair:
            partner[u], partner[v] = v, u
        cur["ops"].append(op)
    out = []
    for k, r in enumerate(rows):
        last = rows[k + 1]["first"] - 1 if k + 1 < len(rows) else b - 1
        seg = sc.ops[r["first"]:last + 1]
        carries = set()
        tops = 0
        tops_paid = 0.0
        used = set()
        paid = 0.0
        for op in r["ops"]:
            paid += op["exec"]
            tgt = op["q"][2]
            if op["name"] in ("CCX", "CCX_IF") and tgt in scratch:
                carries.add(frozenset(op["q"][:2]))
                used.add(tgt)
            else:
                tops += 1
                tops_paid += op["exec"]
        ever = [any(o["mask"][w] == "1" for o in seg) for w in range(sc.nq)]
        idle = sum(1 for v in ever if not v)
        out.append(dict(first=r["first"], last=last, written=len(r["ops"]), paid=paid, n=len(carries), tops=tops,
                        tops_paid=tops_paid, s=len(used), idle=idle, peak=max(o["live"] for o in seg),
                        scratch=sorted(used)))
    return scratch, out


def main():
    sc = Scan(sys.argv[1])
    cuts = json.load(open(sys.argv[2]))
    only = sys.argv[sys.argv.index("--phase") + 1] if "--phase" in sys.argv else None
    show_rows = "--rows" in sys.argv
    bounds = [c[1] for c in cuts] + [len(sc.ops)]
    print("phase\trows\tpaid\topt on own wires\tloss to it\topt with idle wires\twhat idle wires buy")
    tot = [0.0, 0.0, 0.0]
    for (name, a), b in zip(cuts, bounds[1:]):
        if only and name != only:
            continue
        scratch, rows = phase_rows(sc, a, b)
        p = o1 = o2 = 0.0
        uncut = 0
        if show_rows:
            print(f"# {name}: scratch wires {sorted(scratch)}")
            print("#  first\tlast\twritten\tpaid\tn\ttops\ts\tidle\tpeak\topt(s)\topt(s+idle)\tscratch")
        for r in rows:
            base = r["tops_paid"]
            if optimum(r["n"], r["s"]) is None:
                # not cut into rows: no optimum claimed, counted at what it pays
                a1 = a2 = r["paid"]
                uncut += 1
            else:
                a1 = base + optimum(r["n"], r["s"])
                a2 = base + optimum(r["n"], r["s"] + r["idle"])
            p += r["paid"]
            o1 += a1
            o2 += a2
            if show_rows:
                print(f"#  {r['first']}\t{r['last']}\t{r['written']}\t{r['paid']:.2f}\t{r['n']}\t{r['tops']}\t{r['s']}\t"
                      f"{r['idle']}\t{r['peak']}\t{a1:.2f}\t{a2:.2f}\t{r['scratch']}")
        print(f"{name}\t{len(rows)}\t{p:.2f}\t{o1:.2f}\t{p - o1:+.2f}\t{o2:.2f}\t{o1 - o2:+.2f}"
              + (f"\t({uncut} stretches not cut into rows, counted as paid)" if uncut else ""))
        tot[0] += p
        tot[1] += o1
        tot[2] += o2
    print(f"total\t\t{tot[0]:.2f}\t{tot[1]:.2f}\t{tot[0] - tot[1]:+.2f}\t{tot[2]:.2f}\t{tot[1] - tot[2]:+.2f}")


if __name__ == "__main__":
    main()
