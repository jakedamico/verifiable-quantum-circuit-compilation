#!/usr/bin/env python3
"""Lane dqi4 (invsqrt, 35 qubits): the smallest set of live wires a wire is a function of, on every x.

    .venv/bin/python -I docs/invsqrt/tools/w35_support.py <state.bin> <target> [--keep w1,w2] [--order ...]

<state.bin> is a gen_invsqrt_statescan dump (one u64 per x: bit q = wire q after one instruction).
Starting from every other live wire, drops wires one at a time (lowest marginal loss first: the
wire whose removal leaves the target determined, tried in turn) while the target stays a function
of the rest on all 3,133,452 x. Prints the support it ends with, then the target's algebraic
normal form on that support from depend.py (monomials, degree, the plain monomial-sharing AND
bound), which prices a remake of the wire there. Greedy: another support may be smaller.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import depend  # noqa: E402


def undetermined(st, target, wires):
    """x on which `target` is not a function of `wires` (minority count per pattern)."""
    key = depend.extract(st, wires)
    tbit = ((st >> np.uint64(target)) & np.uint64(1)).astype(np.int64)
    order = np.argsort(key, kind='stable')
    k, t = key[order], tbit[order]
    starts = np.r_[0, np.flatnonzero(k[1:] != k[:-1]) + 1]
    ones = np.add.reduceat(t, starts)
    sizes = np.diff(np.r_[starts, len(k)])
    return int(np.minimum(ones, sizes - ones).sum())


def main():
    st = depend.load(sys.argv[1])
    target = int(sys.argv[2])
    keep = [int(w) for w in sys.argv[sys.argv.index('--keep') + 1].split(',')] if '--keep' in sys.argv else []
    live = [q for q in depend.live_wires(st) if q != target]
    if undetermined(st, target, live):
        print(f'q{target} is not a function of the other live wires ({undetermined(st, target, live)} x undetermined)')
        return
    sup = list(live)
    changed = True
    while changed:
        changed = False
        for w in sorted(sup, reverse=True):
            if w in keep:
                continue
            trial = [v for v in sup if v != w]
            if undetermined(st, target, trial) == 0:
                sup = trial
                changed = True
    print(f'q{target}: a function of {len(sup)} wires on every x: ' + ','.join(f'q{v}' for v in sup))
    sys.argv = ['depend.py', 'anf', sys.argv[1], str(target), ','.join(str(v) for v in sup)]
    depend.main()


if __name__ == '__main__':
    main()
