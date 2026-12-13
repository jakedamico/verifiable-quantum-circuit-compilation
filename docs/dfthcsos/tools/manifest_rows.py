"""Print the dfthcsos rows of the catalogue manifest (manwithacat/vqcc-apache-public-circuits).
Reads the CSV as data only. Run: .venv/bin/python -I docs/dfthcsos/tools/manifest_rows.py <manifest.csv> [cols]"""
import csv, sys
rows = [r for r in csv.DictReader(open(sys.argv[1], newline='', encoding='utf-8'))]
tasks = {}
for r in rows:
    tasks[r['task']] = tasks.get(r['task'], 0) + 1
print('rows by task:', tasks, file=sys.stderr)
cols = sys.argv[2].split(',') if len(sys.argv) > 2 else None
ch = [r for r in rows if r['task'] not in ('invsqrt', 'dqi')]
if cols is None:
    for k in ch[0]:
        print(k, '=', repr(ch[0][k])[:300])
else:
    print('\t'.join(cols))
    for r in ch:
        print('\t'.join((r.get(c) or '')[:int(1e9)] for c in cols))
