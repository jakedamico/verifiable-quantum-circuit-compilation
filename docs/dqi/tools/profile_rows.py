#!/usr/bin/env python3
"""Print the region rows of a `vqk profile` JSON as a table.

Usage: .venv/bin/python -I docs/dqi/tools/profile_rows.py <profile.json> [max_depth] [min_toffoli_per_shot]
"""
import json, sys

def main():
    d = json.load(open(sys.argv[1]))
    maxd = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    mint = float(sys.argv[3]) if len(sys.argv) > 3 else 0
    print({k: d[k] for k in d if k not in ('regions', 'live_qubits', 'live_curve')})
    lq = dict(d.get('live_qubits', {}))
    print('live_qubits', {k: v for k, v in lq.items() if not isinstance(v, list)})
    for r in d['regions']:
        if r['depth'] > maxd or r['toffoli_per_shot'] < mint:
            continue
        name = r['region'].split(' > ')[-1]
        print('%s%-44s T/shot %10.1f  static %8d  share %5.1f%%  calls %6d  ops %10d  peak_live %d' % (
            '  ' * r['depth'], name[:44], r['toffoli_per_shot'], r['toffoli_as_written'], 100 * r['share'], r['calls'], r['ops'], r['peak_live_qubits']))

main()
