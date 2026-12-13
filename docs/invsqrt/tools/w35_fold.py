#!/usr/bin/env python3
"""Lane dqi4 (invsqrt, 35 qubits): which live wire can absorb a flag wire without losing x.

    .venv/bin/python -I docs/invsqrt/tools/w35_fold.py <state.bin> [--flags 28,32,33] [--into w1,w2,...]

<state.bin> is a gen_invsqrt_statescan dump (one u64 per x: bit q = wire q after one
instruction). For each flag wire f and each other live wire w, the fold `CX f w` followed by
dropping f (an HMR whose phase fix-up waits until f is known again) leaves the state with w
holding w XOR f and no f. The fold loses nothing if that state still tells every x apart: then
f is a function of the folded state on every x and can be remade later from it. Prints, per
flag, the wires that fold losslessly, and for the others the number of x that collide (pairs
of x that the folded state no longer separates: the count minus the distinct states).
Lossless is necessary, not sufficient: the arithmetic downstream then runs on w XOR f, so the
fold costs precision (the model's question) and a remake of f where f is needed again.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import depend  # noqa: E402


def main():
    st = depend.load(sys.argv[1])
    args = sys.argv[2:]
    live = depend.live_wires(st)
    flags = [int(v) for v in args[args.index('--flags') + 1].split(',')] if '--flags' in args else [28, 32, 33]
    into = [int(v) for v in args[args.index('--into') + 1].split(',')] if '--into' in args else live
    n = len(st)
    print(f'live wires: {len(live)}; distinct states: {len(np.unique(st))} of {n}')
    one = np.uint64(1)
    for f in flags:
        if f not in live:
            print(f'q{f}: not live')
            continue
        fb = (st >> np.uint64(f)) & one
        base = st & ~(one << np.uint64(f))
        ok, bad = [], []
        for w in into:
            if w == f or w not in live:
                continue
            folded = base ^ (fb << np.uint64(w))
            lost = n - len(np.unique(folded))
            (ok if lost == 0 else bad).append((w, lost))
        print(f'q{f} (set on {int(fb.sum())} x): lossless into ' + (' '.join(f'q{w}' for w, _ in ok) or 'none'))
        bad.sort(key=lambda t: t[1])
        print('   fewest collisions: ' + ' '.join(f'q{w}:{c}' for w, c in bad[:8]))


if __name__ == '__main__':
    main()
