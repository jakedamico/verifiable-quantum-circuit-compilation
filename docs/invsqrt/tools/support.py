#!/usr/bin/env python3
"""The fewest other wires that determine one wire on every x, at one instruction.

    .venv/bin/python -I docs/invsqrt/tools/support.py <state.bin> <target> [--max 10] [--min-x 1]
                                                       [--start q15,q16,...] [--sample 400000]

<state.bin> is a gen_invsqrt_statescan dump (one u64 per x, bit q = wire q). Greedy forward
selection over the live wires: each step adds the wire that leaves the fewest x on which the
target is not determined by the chosen set (a pattern of the chosen wires seen with both
target values counts its minority). The search runs on a random sample of x (--sample) and
the final set is checked on every x >= --min-x. --start seeds the set. Memory: about 8
bytes a sampled x per array, a few arrays: under 100 MB at the default sample.

A small set is a candidate for a remake; its AND cost is mcsynth.py's question.
"""
import sys

import numpy as np


def undetermined(key, t, nbits):
    n = 1 << nbits
    ones = np.bincount(key, weights=t, minlength=n)
    tot = np.bincount(key, minlength=n)
    return int(np.minimum(ones, tot - ones).sum())


def main():
    path, target = sys.argv[1], int(sys.argv[2].lstrip("q"))
    args = sys.argv[3:]

    def opt(name, default):
        return args[args.index(name) + 1] if name in args else default
    mx, min_x, sample = int(opt("--max", "10")), int(opt("--min-x", "1")), int(opt("--sample", "400000"))
    start = [int(w.lstrip("q")) for w in opt("--start", "").split(",") if w]
    st = np.fromfile(path, dtype=np.uint64)[min_x - 1:]
    live = int(np.bitwise_or.reduce(st))
    cand = [q for q in range(64) if (live >> q) & 1 and q != target]
    rng = np.random.default_rng(1)
    idx = rng.choice(len(st), size=min(sample, len(st)), replace=False)
    sub = st[idx]
    bits = {q: ((sub >> np.uint64(q)) & np.uint64(1)).astype(np.int64) for q in cand + [target]}
    t = bits[target]
    chosen = list(start)
    key = np.zeros(len(sub), dtype=np.int64)
    for j, q in enumerate(chosen):
        key |= bits[q] << j
    u = undetermined(key, t, len(chosen)) if chosen else int(min(t.sum(), len(t) - t.sum()))
    print(f"q{target}: 1 on {int(t.sum())} of {len(t)} sampled x; start {['q%d' % q for q in chosen]}: undetermined {u}")
    while u > 0 and len(chosen) < mx:
        best = None
        for q in cand:
            if q in chosen:
                continue
            k2 = key | (bits[q] << len(chosen))
            v = undetermined(k2, t, len(chosen) + 1)
            if best is None or v < best[0]:
                best = (v, q)
        u, q = best
        key |= bits[q] << len(chosen)
        chosen.append(q)
        print(f"  + q{q}: {len(chosen)} wires, undetermined on {u} sampled x", flush=True)
    # every x
    allk = np.zeros(len(st), dtype=np.int64)
    for j, q in enumerate(chosen):
        allk |= ((st >> np.uint64(q)) & np.uint64(1)).astype(np.int64) << j
    tall = ((st >> np.uint64(target)) & np.uint64(1)).astype(np.int64)
    print(f"q{target} given {['q%d' % q for q in chosen]}: undetermined on {undetermined(allk, tall, len(chosen))} "
          f"of {len(st)} x (x >= {min_x})")


if __name__ == "__main__":
    main()
