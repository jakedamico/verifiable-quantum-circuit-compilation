"""Print the per-loader table from the anatomy_<k>.json files family_anatomy.sh wrote.
Run: .venv/bin/python -I docs/dfthcsos/tools/anatomy_table.py <work dir>"""
import glob, json, sys
rows = sorted((json.load(open(f)) for f in glob.glob(sys.argv[1] + '/anatomy_*.json')), key=lambda r: r['k'])
cols = ['k', 'qubits', 'toffoli', 'cache_toffoli', 'output_toffoli', 'toffoli_before_first_hmr', 'HMR', 'CX', 'fixups', 'scratch', 'peak', 'low_bits',
        'wires', 'nz_words', 'zero_words', 'rank', 'ok']
print('\t'.join(cols))
tot = dict.fromkeys(cols, 0)
phases = {}
for r in rows:
    c = r['counts']
    v = dict(k=r['k'], qubits=r['qubits'], toffoli=r['toffoli'], cache_toffoli=r['cache_toffoli'], output_toffoli=r['output_toffoli'],
             toffoli_before_first_hmr=r['toffoli_before_first_hmr'], HMR=c.get('HMR', 0), CX=c.get('CX', 0),
             fixups=c.get('CZ_IF', 0) + c.get('Z_IF', 0) + c.get('CX_IF', 0) + c.get('X_IF', 0), scratch=r['scratch_qubits_touched'], peak=r['peak_nonzero_qubits'],
             low_bits=r['low_bits'], wires=r['wire_cx_at_start'], nz_words=r['delta']['nonzero_words'], zero_words=r['delta']['zero_words_in_batch'],
             rank=r['delta']['gf2_rank_of_delta_bits'], ok=int(r['loads_expected_words'] and r['scratch_clean'] and r['selection_unchanged']))
    print('\t'.join(str(v[x]) for x in cols))
    for x in cols:
        tot[x] += v[x]
    for p, n in r['phases'].items():
        phases[p] = phases.get(p, 0) + n
print('\t'.join(['sum'] + [str(tot[x]) for x in cols[1:]]))
print('ops by kind, summed:', {k: sum(r['counts'].get(k, 0) for r in rows) for k in sorted({k for r in rows for k in r['counts']})})
print('Toffolis by class, summed over the loaders:')
for p, n in sorted(phases.items(), key=lambda kv: -kv[1]):
    print(f'  {n:6d}  {p}')
