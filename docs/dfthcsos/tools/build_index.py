"""Write data/public/dfthcsos/index.tsv from the candidate directories, _sources.tsv and the ledger,
and print the candidate table as markdown (for docs/dfthcsos/public.md).

Every measured number comes from the ledger (experiments.jsonl in the main checkout) and the run's
result.json; the highest rung that passed is the one reported. Shapes are read from submission.npz
with numpy, allow_pickle=False.
Run: .venv/bin/python -I docs/dfthcsos/tools/build_index.py [--md]"""
import collections, hashlib, json, pathlib, sys
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[3]
DEST = ROOT / 'data' / 'public' / 'dfthcsos'
LEDGER = ROOT.parent / 'vqcc' / 'experiments.jsonl'
REF = 3355599588.3155365


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


sources = collections.defaultdict(list)
for line in (DEST / '_sources.tsv').read_text(encoding='utf-8').splitlines():
    cid, url, inner, version, author, lic, date = line.split('\t')
    sources[cid].append(dict(url=url, inner=inner, version=version, author=author, license=lic, date=date))

runs = collections.defaultdict(list)
for line in open(LEDGER, encoding='utf-8'):
    e = json.loads(line)
    if e.get('task', 'dfthcsos') != 'dfthcsos' or e.get('event') != 'result':
        continue
    det = e.get('details')
    if not det or not pathlib.Path(det).exists():
        continue
    d = json.loads(pathlib.Path(det).read_text())
    p = pathlib.Path(d['path'])
    if p.parent.name == 'dfthcsos' and p.parent.parent.name == 'public':
        runs[p.name].append(d)

rows = []
for d in sorted(p for p in DEST.iterdir() if p.is_dir() and not p.name.startswith('_')):
    files = sorted(d.iterdir(), key=lambda p: p.name)
    shas = {p.name: sha(p) for p in files}
    cid = hashlib.sha256(''.join(f'{n}\t{h}\n' for n, h in sorted(shas.items())).encode()).hexdigest()
    assert cid[:12] == d.name, d
    with np.load(d / 'submission.npz', allow_pickle=False) as z:
        R, B, C = z['W'].shape
        N = z['U'].shape[-1]
        extra = sorted(set(z.files) - {'U', 'W', 'H2_I', 'H1_I', 'Hsym_lower', 'tree_edges'})
    src = sorted(sources[cid], key=lambda s: s['date'])
    best = max(runs.get(d.name, []), key=lambda r: (r['status'] == 'PASS', r['rung'], r['id']), default=None)
    row = dict(candidate_sha256=cid, loaders_family_sha256='', npz_sha256=shas['submission.npz'],
               loader_sha256=';'.join(shas[f'angle_k_{k}.kmb'] for k in range(len(files) - 1)),
               bytes=sum(p.stat().st_size for p in files), author=src[0]['author'] if src else '', license=src[0]['license'] if src else '',
               first_seen=src[0]['date'] if src else '',
               sources=' || '.join(f"{s['url']} | {s['inner']} | {s['version']} | {s['author']} | {s['date']}" for s in src),
               N=N, R=R, B=B, C=C, npz_extra_arrays=','.join(extra))
    if best:
        r0 = best['rungs']['0']
        res, m = r0['resources'], best.get('margin') or {}
        ids = sorted({r['id'] for r in runs[d.name]})
        row.update(loaders_family_sha256=r0['family_sha256'], brot=r0['brot'], J=r0['batch_size'], K=r0['num_circuits'], A=r0['num_vectors'],
                   status=best['status'], rung=best['rung'], lambda_eff=m.get('lambda_eff'), Lambda=m.get('Lambda'), E_gap=m.get('E_gap'),
                   error_1=m.get('error_1'), error_2=m.get('error_2'),
                   T_tot=best['toffoli_per_shot'], T_loaders=res['angles_toffoli'], T_inner=res['inner_state_prep_toffoli'],
                   T_givens=res['givens_rotations_toffoli'], T_outer=res['outer_state_prep_toffoli'], Q_tot=best['num_qubits'],
                   Q_persistent=res['persistent_qubits'], Q_temporary=res['temporary_qubits'], loader_qubits=res['angles_qubits'],
                   cost=best.get('cost'), ratio=(REF / best['cost']) if best.get('cost') else None, ledger_ids=','.join(ids),
                   best_ledger_id=best['id'])
    rows.append(row)

rows.sort(key=lambda r: r.get('cost') or float('inf'))
cols = ['candidate_sha256', 'loaders_family_sha256', 'npz_sha256', 'N', 'R', 'B', 'C', 'brot', 'J', 'K', 'A', 'status', 'rung', 'lambda_eff', 'Lambda',
        'E_gap', 'error_1', 'error_2', 'T_tot', 'T_loaders', 'T_inner', 'T_givens', 'T_outer', 'Q_tot', 'Q_persistent', 'Q_temporary', 'loader_qubits',
        'cost', 'ratio', 'bytes', 'author', 'license', 'first_seen', 'best_ledger_id', 'ledger_ids', 'npz_extra_arrays', 'sources', 'loader_sha256']
with open(DEST / 'index.tsv', 'w', encoding='utf-8') as f:
    f.write('# candidate_sha256 = SHA-256 of "<file name>\\t<file sha256>\\n" over all files sorted by name (covers submission.npz; equals the '
            'catalogue sha12). loaders_family_sha256 = what `vqk verify dfthcsos` prints as family_sha256 (the loader circuits only).\n')
    f.write('\t'.join(cols) + '\n')
    for r in rows:
        f.write('\t'.join('' if r.get(c) is None else str(r.get(c)) for c in cols) + '\n')

if '--md' in sys.argv:
    g = lambda r, k, fmt='{}': '' if r.get(k) is None else fmt.format(r[k])
    print('| id | loader set | npz | (R,B,C) | brot | J | K | λ_eff | Λ | E_gap − floor | ε₁ mHa | ε₂ mHa | T_tot | loaders | inner | Givens | outer | Q_tot | pers. | temp | cost | ratio | rung | ledger id | first public | author of this exact family |')
    print('|---|---|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|---|---|---|')
    for r in rows:
        if not r.get('cost'):
            continue
        print(f"| `{r['candidate_sha256'][:12]}` | `{r['loaders_family_sha256'][:8]}` | `{r['npz_sha256'][:8]}` | ({r['R']},{r['B']},{r['C']}) | {r['brot']} | {r['J']} | {r['K']} | "
              f"{r['lambda_eff']:.6f} | {r['Lambda']:.4f} | {r['E_gap'] - 3.914898:.2e} | {r['error_1'] * 1e3:.6f} | {r['error_2'] * 1e3:.6f} | "
              f"{r['T_tot']:,.0f} | {r['T_loaders']:,.0f} | {r['T_inner']:,} | {r['T_givens']:,} | {r['T_outer']:,} | {r['Q_tot']} | {r['Q_persistent']} | {r['Q_temporary']} | "
              f"{r['cost']:,.2f} | {r['ratio']:.4f} | {r['rung']} | {r['best_ledger_id']} | {r['first_seen']} | {r['author']} |")
print(f'{len(rows)} candidates, {sum(1 for r in rows if r.get("cost"))} scored -> {DEST / "index.tsv"}', file=sys.stderr)
