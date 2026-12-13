"""Map of the chemistry families in the catalogue manifest (manwithacat/vqcc-apache-public-circuits):
distinct shapes, the best family per shape, and the running public best over time.
The catalogue's numbers are its own (local official verifier, default salt); nothing here is ours.
Run: .venv/bin/python -I docs/dfthcsos/tools/catalogue_map.py <catalogue dir> [shapes|frontier|tables]"""
import csv, sys, collections
root = sys.argv[1]
mode = sys.argv[2] if len(sys.argv) > 2 else 'shapes'
man = [r for r in csv.DictReader(open(f'{root}/manifest.csv', newline='', encoding='utf-8')) if r['task'] == 'chemistry']
fam = {r['family']: r for r in csv.DictReader(open(f'{root}/parts/families.csv', newline='', encoding='utf-8'))}
for r in man:
    f = fam.get(r['sha12'], {})
    r['J'] = r['J'] or f.get('J', '')
    r['table'] = f.get('stable_label', '')
    r['cost'] = float(r['local_task_score']) if r['local_task_score'] else float('inf')
    r['date'] = r['public_since'] or r['release_date'] or r['first_seen']
def f0(x):
    try: return f'{float(x):.0f}'
    except ValueError: return x
if mode == 'shapes':
    by = collections.defaultdict(list)
    for r in man:
        by[(r['R'], r['B'], r['C'], r['brot'], r['J'])].append(r)
    print('R\tB\tC\tbrot\tJ\tn\tfirst\tbest_sha12\tbest_cost\tlambda_eff\tT\tT_angles\tQ\tbest_date\tbest_author\ttables')
    for k, v in sorted(by.items(), key=lambda kv: min(x['cost'] for x in kv[1])):
        b = min(v, key=lambda x: x['cost'])
        print('\t'.join(k), len(v), min(x['date'] for x in v)[:10], b['sha12'], f"{b['cost']:.0f}", b['lambda_eff'][:8],
              f0(b['T_total']), f0(b['T_angles']), b['Q_total'], b['date'][:16], b['author'],
              ','.join(sorted({x['table'] for x in v})), sep='\t')
elif mode == 'frontier':
    best = float('inf')
    print('date\tsha12\tcost\tlambda_eff\tT\tT_angles\tQ\tR,B,C\tbrot\tJ\ttable\tauthor\tnotebook')
    for r in sorted(man, key=lambda x: (x['date'], x['cost'])):
        if r['cost'] < best:
            best = r['cost']
            print(r['date'][:16], r['sha12'], f"{r['cost']:.2f}", r['lambda_eff'][:9], f0(r['T_total']), f0(r['T_angles']), r['Q_total'],
                  f"{r['R']},{r['B']},{r['C']}", r['brot'], r['J'], r['table'], r['author'], r['source_notebook_url'].split('/')[-1], sep='\t')
elif mode == 'tables':
    by = collections.defaultdict(list)
    for r in man:
        by[r['table']].append(r)
    print('table\tn\tfirst\tR,B,C\tbrot\tJ\tbest_sha12\tbest_cost\tlambda\tT\tT_angles\tQ\tbest_author')
    for k, v in sorted(by.items(), key=lambda kv: min(x['cost'] for x in kv[1])):
        b = min(v, key=lambda x: x['cost'])
        print(k, len(v), min(x['date'] for x in v)[:10], f"{b['R']},{b['B']},{b['C']}", b['brot'], b['J'], b['sha12'], f"{b['cost']:.0f}",
              b['lambda_eff'][:8], f0(b['T_total']), f0(b['T_angles']), b['Q_total'], b['author'], sep='\t')
