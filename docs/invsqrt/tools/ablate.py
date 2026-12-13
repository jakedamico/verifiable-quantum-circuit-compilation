#!/usr/bin/env python3
"""Ablation probe: what the margin does when one product carry of a truncation triangle
is taken out of the base, forward and undo together.

    ./q -n 4 --name "invsqrt ablation" -- .venv/bin/python -I docs/invsqrt/tools/ablate.py <scan-prefix> <cuts.json> [stage:u,v ...]

A product carry is the Toffoli `CCX qu qv > scratch` at the head of a triangle row
(docs/invsqrt/rowmap.md). The probe deletes, in the stage and in its undo, every CCX with
controls (qu, qv) in that order and every CZ on that pair within 200 instructions after
one of them (the repairs of its measurements), emits the variant with gen_invsqrt_probe, and runs our verifier on every
x once. Printed per carry: the instructions deleted (forward, undo), the Toffolis a shot,
the number of x that fail, and the worst error over tolerance among those that pass.

A variant that fails on a handful of x by a wide margin shows a carry that is part of
the recurrence (a digit goes wrong); one that fails narrowly, or passes, shows a carry
that only buys precision. Nothing here is a candidate: a kept change is a patch in
gen/invsqrt/base.cc with its pair proved by gen_invsqrt_blockcheck.
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scanlib import Scan  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
B = os.path.join(ROOT, "build/clang-release")
NEAR = 200   # a repair CZ belongs to the carry if it comes within this many instructions after its Toffoli
DEFAULT = (["DIV1:%d,%d" % p for p in [(8, 10), (7, 10), (6, 11), (5, 12), (4, 13), (3, 14), (2, 15), (1, 16), (0, 17), (9, 18)]]
           + ["DIV2:%d,%d" % p for p in [(4, 15), (3, 15), (2, 16), (1, 17), (0, 18), (31, 19), (25, 20)]]
           + ["MAIN:%d,%d" % p for p in [(3, 16), (2, 17), (1, 18)]])


def main():
    sc = Scan(sys.argv[1])
    cuts = json.load(open(sys.argv[2]))
    names = [c[0] for c in cuts]
    bounds = [c[1] for c in cuts] + [len(sc.ops)]
    rng = {n: (bounds[k], bounds[k + 1]) for k, n in enumerate(names)}
    items = sys.argv[3:] or DEFAULT
    out_dir = os.path.join(ROOT, "runs/invsqrt/probe")
    os.makedirs(out_dir, exist_ok=True)
    print("carry\tdeleted forward\tdeleted undo\tToffolis a shot\tx failed\tworst error / tolerance\tfirst failed x")
    for item in items:
        stage, pair = item.split(":")
        u, v = (int(t) for t in pair.split(","))
        fwd, und = [], []
        for ph, acc in ((stage, fwd), (stage + " undo", und)):
            a, b = rng[ph]
            ccx = [op["i"] for op in sc.ops[a:b] if op["name"].replace("_IF", "") == "CCX" and op["q"][:2] == [u, v]]
            acc.extend(ccx)
            # the repairs of the carry's measurements: CZ on the pair, close after one of its Toffolis
            for op in sc.ops[a:b]:
                if op["name"].replace("_IF", "") == "CZ" and sorted(op["q"]) == sorted([u, v]):
                    if any(0 < op["i"] - c <= NEAR for c in ccx):
                        acc.append(op["i"])
            acc.sort()
        path = os.path.join(out_dir, f"ablate_{stage}_{u}_{v}.kmb")
        subprocess.run([os.path.join(B, "gen_invsqrt_probe"), "emit", path, "--delete", ",".join(str(i) for i in fwd + und)],
                       check=True, capture_output=True)
        r = subprocess.run([os.path.join(B, "vqk"), "verify", "invsqrt", path, "--shots-per-x", "1", "--threads", "4"],
                           capture_output=True, text=True)
        try:
            d = json.loads(r.stdout)
        except json.JSONDecodeError:
            print(f"{stage} q{u} q{v}\t{fwd}\t{und}\tverifier gave no result: {r.stdout[-120:]} {r.stderr[-120:]}")
            continue
        print(f"{stage} q{u} q{v}\t{fwd}\t{und}\t{d.get('toffoli_count', 0):.2f}\t{d.get('failed_shots', 0)}\t"
              f"{d.get('worst_error_over_tolerance', float('nan')):.6f}\t{d.get('first_failed_x', d.get('worst_x', ''))}")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
