#!/usr/bin/env python3
"""Run-length view of a DQI circuit's Toffoli stream, from gen_dqi_phases' tof.tsv.

Usage: .venv/bin/python -I docs/dqi/tools/tof_runs.py <phases_dir> [first_toffoli] [last_toffoli] [--min N]
Each Toffoli is reduced to the words it touches (S<i> for a qubit of syndrome register S<i>,
a<q> for workspace qubit q; the register of a qubit comes from qubits.tsv); consecutive Toffolis on the same words form a run. Prints one line per
run: first Toffoli ordinal, op index, count, executed mean per shot, controls -> target, live qubits.
"""
import sys

WORD = {}

def word(q):
    w = WORD.get(q, '-1')
    return 'S' + w if w != '-1' else 'a' + q

def main():
    d = sys.argv[1]
    args = [a for a in sys.argv[2:] if not a.startswith('--')]
    lo = int(args[0]) if args else 0
    hi = int(args[1]) if len(args) > 1 else 10**12
    minrun = int(sys.argv[sys.argv.index('--min') + 1]) if '--min' in sys.argv else 1
    shots = 2048
    with open(d + '/qubits.tsv') as f:
        head = next(f).rstrip('\n').split('\t')
        iw = head.index('sword')
        for line in f:
            c = line.split('\t')
            WORD[c[0]] = c[iw]
    run = None
    out = []
    with open(d + '/tof.tsv') as f:
        next(f)
        for i, line in enumerate(f):
            if i < lo:
                continue
            if i > hi:
                break
            k, kind, ex, q0, q1, q2, bc, depth, live = line.rstrip('\n').split('\t')
            cond = 'c' if (bc != '-1' or depth != '0') else ''
            key = (kind + cond, tuple(sorted((word(q0), word(q1)))), word(q2))
            if run and run[0] == key:
                run[3] += 1
                run[4] += int(ex)
                run[6] = int(k)
            else:
                if run:
                    out.append(run)
                run = [key, i, int(k), 1, int(ex), int(live), int(k)]
    if run:
        out.append(run)
    for key, i, k, n, ex, live, k1 in out:
        if n >= minrun:
            print('%7d %10d %5d %9.2f  %-8s %s,%s -> %s  live %d  ops %d' % (i, k, n, ex / shots, key[0], key[1][0], key[1][1], key[2], live, k1 - k))

main()
