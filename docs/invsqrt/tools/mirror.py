#!/usr/bin/env python3
"""Mirror points of a compute / phase / uncompute circuit: pairs (f, u) of instructions,
f in the forward half and u in the undo half, after which the wires hold the same values.

    .venv/bin/python -I docs/invsqrt/tools/mirror.py <scan-prefix> <first undo instruction> [--min-x 64] [--tsv] [--blocks]

From a gen_invsqrt_pubscan scan (2,048 inputs; every wire after every instruction). Two
instructions match if every wire's column is equal on the scanned inputs with x >=
--min-x (the record encodes the exponent's flags differently in its undo half for
x <= 63, so those inputs are left out of the comparison by default), and the condition
stack is empty after both. The longest chain of matches with f rising and u falling is
printed: consecutive entries (f1, u1), (f2, u2) bound a forward block f1+1 .. f2 and its
undo block u2+1 .. u1, with the Toffolis each runs per shot and the wires that are zero
at the block's start (its scratch). Those are the pairs for gen_invsqrt_blockcheck.

--blocks keeps only the mirror points where the scratch is clear (the number of zero
wires is at a local maximum along the chain), so each line is a whole row or block with
its undo. A match on 2,048 inputs is a candidate; the proof of a pair is blockcheck's.
"""
import bisect
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scanlib import Scan, TOF  # noqa: E402


def main():
    sc = Scan(sys.argv[1])
    split = int(sys.argv[2])
    min_x = int(sys.argv[sys.argv.index("--min-x") + 1]) if "--min-x" in sys.argv else 64
    tsv = "--tsv" in sys.argv
    keep = 0
    for s, x in enumerate(sc.xs):
        if x >= min_x:
            keep |= 1 << s
    fwd, und = {}, {}
    cur = None
    for i, cols in sc.states():
        op = sc.ops[i]
        if sc.delta.get(i) or cur is None:
            cur = hash(tuple(c & keep for c in cols))
        depth_after = op["depth"] + (1 if op["name"] == "PUSH_CONDITION" else 0)
        if depth_after != 0:
            continue
        if i < split:
            fwd[cur] = i                      # the last forward instruction with this state
        else:
            und.setdefault(cur, i)            # the first undo instruction with this state
    pairs = sorted((f, und[h]) for h, f in fwd.items() if h in und)
    # longest chain with f rising and u falling
    seq = [(-u, f) for f, u in pairs]
    tails, idx, prev = [], [], [None] * len(seq)
    for n, (nu, f) in enumerate(seq):
        k = bisect.bisect_left(tails, nu)
        if k == len(tails):
            tails.append(nu)
            idx.append(n)
        else:
            tails[k] = nu
            idx[k] = n
        prev[n] = idx[k - 1] if k else None
    chain = []
    n = idx[-1] if idx else None
    while n is not None:
        chain.append(pairs[n])
        n = prev[n]
    chain.reverse()

    def tof(a, b):
        return sum(o["exec"] for o in sc.ops[a:b] if o["name"] in TOF)
    if "--blocks" in sys.argv:
        zeros = [sc.ops[f]["mask"].count("0") for f, _ in chain]
        kept = []
        for n, z in enumerate(zeros):
            lo, hi = max(0, n - 6), min(len(zeros), n + 7)
            if z == max(zeros[lo:hi]) and (not kept or zeros[kept[-1]] != z or n - kept[-1] > 1 or True):
                kept.append(n)
        # of a run of neighbours at the same maximum keep the first
        pruned = []
        for n in kept:
            if pruned and n - pruned[-1] == 1 and zeros[n] == zeros[pruned[-1]]:
                continue
            pruned.append(n)
        chain = [chain[n] for n in pruned]
    print(f"# {len(chain)} mirror points; forward half 0..{split - 1}, undo half {split}..{len(sc.ops) - 1}")
    print("forward first\tforward end\tundo first\tundo end\tTof forward\tTof undo\tzero wires at the block's start")
    for (f1, u1), (f2, u2) in zip(chain, chain[1:]):
        if f2 == f1:
            continue
        tf, tu = tof(f1 + 1, f2 + 1), tof(u2 + 1, u1 + 1)
        if tf == 0 and tu == 0 and not tsv:
            continue
        mask = sc.ops[f1]["mask"]
        zero = ",".join(f"q{w}" for w in range(sc.nq) if mask[w] == "0")
        print(f"{f1 + 1}\t{f2 + 1}\t{u2 + 1}\t{u1 + 1}\t{tf:.2f}\t{tu:.2f}\t{zero}")


if __name__ == "__main__":
    main()
