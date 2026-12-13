#!/usr/bin/env python3
"""List the DQI rows of the catalogue manifest (manwithacat/vqcc-apache-public-circuits).

Usage: .venv/bin/python -I docs/dqi/tools/manifest_dqi.py <manifest.csv> [--tsv]
Reads the CSV as data only. Prints one row per DQI file, sorted by cost.
"""
import csv, sys

def main():
    path = sys.argv[1]
    csv.field_size_limit(10**9)
    rows = [r for r in csv.DictReader(open(path, newline='', encoding='utf-8')) if r['task'] == 'dqi']
    def cost(r):
        for k in ('dqi_zero_failure_cost', 'local_task_score'):
            try:
                return float(r[k])
            except (ValueError, KeyError):
                pass
        return float('inf')
    rows.sort(key=cost)
    cols = ['sha12', 'qubits', 'local_task_score', 'dqi_zero_failure_cost', 'dqi_expected_cost', 'author',
            'core_author', 'release_date', 'first_seen', 'licence', 'source_kind', 'core_design',
            'source_notebook_url', 'output_path']
    w = csv.writer(sys.stdout, delimiter='\t')
    w.writerow(cols)
    for r in rows:
        w.writerow([r.get(c, '') for c in cols])

main()
