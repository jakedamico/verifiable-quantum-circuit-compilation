"""Ingest catalogue families that are in the shared cache and print one `./ev run` command per
candidate not yet in the ledger, with the catalogue's claim as hypothesis and predicted cost.
Run: .venv/bin/python -I docs/dfthcsos/tools/score_catalogue.py [--rung 2] <sha12> ... > cmds.sh
The commands are run by hand (bash cmds.sh); this script only hashes, copies and prints."""
import csv, json, pathlib, shlex, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
CAT = ROOT / 'data/public/_src/dataset/manwithacat/vqcc-apache-public-circuits'
rung = '2'
ids = sys.argv[1:]
if ids[:1] == ['--rung']:
    rung, ids = ids[1], ids[2:]
rows = {r['sha12']: r for r in csv.DictReader(open(CAT / 'manifest.csv', newline='', encoding='utf-8')) if r['task'] == 'chemistry'}
fam = {r['family']: r for r in csv.DictReader(open(CAT / 'parts/families.csv', newline='', encoding='utf-8'))}
done = set()
ledger = ROOT.parent / 'vqcc' / 'experiments.jsonl'
for line in open(ledger, encoding='utf-8'):
    e = json.loads(line)
    if e.get('task') == 'dfthcsos' and e.get('event') != 'open' and e.get('status') == 'PASS' and (e.get('rung') or 0) >= int(rung):
        done.add(pathlib.Path(e['path']).name)
for s in ids:
    r, f = rows[s], fam[s]
    src = CAT / 'circuits/chemistry' / s
    if not (src / 'submission.npz').exists():
        print(f'# {s}: not downloaded', file=sys.stderr)
        continue
    date = r['public_since'] or r['release_date'] or r['first_seen']
    got = subprocess.run([sys.executable, '-I', str(pathlib.Path(__file__).with_name('ingest.py')), '--src', str(src),
                          '--url', 'https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits',
                          '--inner', f'circuits/chemistry/{s}/', '--version', 'dataset files dated 2026-12-03 03:37 UTC',
                          '--author', r['author'], '--license', 'Apache-2.0 (catalogue: dataset licence; per-notebook footer evidence in manifest.csv)',
                          '--date', date], capture_output=True, text=True)
    cid = got.stdout.strip()
    if cid != s:
        print(f'# {s}: ingest gave {cid!r} {got.stderr.strip()}', file=sys.stderr)
        continue
    if s in done:
        continue
    hyp = (f"Public {r['author']}, {r['source_notebook_url'].split('/')[-1]} v{r['source_notebook_version']} ({date}): "
           f"(R,B,C)=({r['R']},{r['B']},{r['C']}) brot {r['brot']} J {f['J']}, catalogue claims lambda_eff {float(r['lambda_eff']):.6f}, "
           f"T {float(r['T_total']):.0f} (loaders {float(r['T_angles']):.0f}), Q {r['Q_total']}, cost {float(r['local_task_score']):.2f} "
           f"on its own local official verifier; the numerics are deterministic, so we expect the same cost to the last digit")
    print(f"./ev run dfthcsos data/public/dfthcsos/{s} --public --rung {rung} -H {shlex.quote(hyp)} -p {float(r['local_task_score'])!r} > runs/dfthcsos/_public_{s}.r{rung}.json 2> runs/dfthcsos/_public_{s}.r{rung}.err; "
          f"echo {s} $(.venv/bin/python -I -c \"import json,sys; d=json.load(open(sys.argv[1])); print(d.get('id'), d.get('status'), d.get('rung'), d.get('cost'))\" runs/dfthcsos/_public_{s}.r{rung}.json)")
