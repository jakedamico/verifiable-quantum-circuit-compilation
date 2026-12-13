#!/usr/bin/env python3
"""Look for iteration steps inside an instruction range of an untagged DQI file.

Usage: .venv/bin/python -I docs/dqi/tools/steps.py <phases_dir> <k0> <k1> [min_gap_ops] [kinds]

Measurements (HMR, R) come in bursts where a step cleans up. This prints the bursts found in
[k0, k1): bursts are runs of measurements separated by at least min_gap_ops instructions
(default 3000), with the number of Toffolis as written between one burst's start and the next.
If the steps of a triangular recurrence are there, those counts form an arithmetic progression.
"""
import sys, bisect

def main():
    d, k0, k1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    gap = int(sys.argv[4]) if len(sys.argv) > 4 else 3000
    kinds = sys.argv[5].split(',') if len(sys.argv) > 5 else ['HMR', 'R', 'HMR_IF']
    tk = []
    with open(d + '/tof.tsv') as f:
        next(f)
        for line in f:
            tk.append(int(line.split('\t', 1)[0]))
    mk = []
    with open(d + '/meas.tsv') as f:
        next(f)
        for line in f:
            c = line.split('\t', 2)
            k = int(c[0])
            if k0 <= k < k1 and c[1] in kinds:
                mk.append(k)
    bursts = []
    for k in mk:
        if bursts and k - bursts[-1][1] < gap:
            bursts[-1][1] = k
            bursts[-1][2] += 1
        else:
            bursts.append([k, k, 1])
    print('%d measurements in %d bursts' % (len(mk), len(bursts)))
    prev = None
    out = []
    for a, b, n in bursts:
        t = bisect.bisect_left(tk, a)
        if prev is not None:
            out.append(t - prev)
        prev = t
    print('Toffolis between burst starts:', out)
    print('measurements per burst:', [n for _, _, n in bursts])

main()
