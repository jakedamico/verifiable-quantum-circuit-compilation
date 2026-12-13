#!/usr/bin/env python3
"""A timeline of a circuit from gen_dqi_phases' win.tsv.

Usage: .venv/bin/python -I docs/dqi/tools/timeline.py <phases_dir> <first_op> <last_op> <windows per row>
Columns: Toffolis as written and executed per shot, cumulative executed, gate counts, measurements,
classical bit operations, record (E) reads, live qubits at the end and at the peak, quantum
instructions under a classical condition.
"""
import sys, csv

def main():
    d = sys.argv[1]; a = int(sys.argv[2]); b = int(sys.argv[3]); step = int(sys.argv[4])
    allrows = list(csv.DictReader(open(d + '/win.tsv'), delimiter='\t'))
    cum = sum(int(r['tof_exec']) for r in allrows if int(r['k0']) < a) / 2048
    rows = [r for r in allrows if a <= int(r['k0']) < b]
    print('%10s %6s %8s %9s %7s %6s %6s %5s %5s %7s %6s %6s %5s %5s %7s' % ('k0', 'tofS', 'tofE', 'cumE', 'cx', 'cz', 'swap', 'hmr', 'r', 'bitops', 'push', 'eread', 'live', 'peak', 'qcond'))
    for i in range(0, len(rows), step):
        seg = rows[i:i + step]
        f = lambda k: sum(int(r[k]) for r in seg)
        cum += f('tof_exec') / 2048
        print('%10d %6d %8.1f %9.0f %7d %6d %6d %5d %5d %7d %6d %6d %5d %5d %7d' % (int(seg[0]['k0']), f('tof_static'), f('tof_exec') / 2048, cum, f('cx'), f('cz'), f('swap'), f('hmr'), f('r'), f('bit_ops'), f('push'), f('e_reads'), int(seg[-1]['live_end']), max(int(r['live_peak']) for r in seg), f('q_cond')))

main()
