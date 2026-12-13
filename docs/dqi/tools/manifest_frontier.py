#!/usr/bin/env python3
"""The public DQI frontier over time, from the catalogue manifest.

Usage: .venv/bin/python -I docs/dqi/tools/manifest_frontier.py <manifest.csv> [--all]
Sorts the DQI rows by the date the file became public and prints each row that set a new
lowest zero-failure cost (R(0) x Q^2 x T). T is recovered as cost / (R0 x Q^2). --all prints
every row with its notes instead.
"""
import csv, sys

R0 = 1.1912621388  # R at zero failures in 102,400 shots (the verifier's formula)

def num(s):
    try:
        return float(s)
    except ValueError:
        return None

def main():
    path = sys.argv[1]
    show_all = '--all' in sys.argv
    csv.field_size_limit(10**9)
    rows = [r for r in csv.DictReader(open(path, newline='', encoding='utf-8')) if r['task'] == 'dqi']
    for r in rows:
        r['_zf'] = num(r['dqi_zero_failure_cost']) or num(r['local_task_score'])
        r['_date'] = (r['public_since'] or r['release_date'] or r['first_seen'])
        q = int(r['qubits'])
        r['_T'] = r['_zf'] / (R0 * q * q)
    rows.sort(key=lambda r: (r['_date'], r['_zf']))
    best = float('inf')
    for r in rows:
        new = r['_zf'] < best
        if new:
            best = r['_zf']
        if new or show_all:
            print('\t'.join([r['_date'][:16], r['sha12'], r['qubits'], f"{r['_T']:.1f}", f"{r['_zf']:.6g}",
                             f"{2.443946358e13 / r['_zf']:.3f}", r['author'], r['source_kind'],
                             r['source_notebook_url'].rsplit('/', 1)[-1],
                             (r['core_design'] or '')[:300], (r['notes'] or r['change_summary'] or '')[:400]]))

main()
