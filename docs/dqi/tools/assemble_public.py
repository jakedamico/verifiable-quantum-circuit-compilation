#!/usr/bin/env python3
"""Fill the generated parts of docs/dqi/public.md from public.md.in.

Usage: .venv/bin/python -I docs/dqi/tools/assemble_public.py <manifest.csv> <runs/dqi/public> <ledger.jsonl> <notes.json>

@@TABLE_MAIN@@ and @@TABLE_REST@@ come from table.py, @@RUNG3_TABLE@@ from the ledger (public dqi runs
that reached rung 3) and each run's result.json; the other @@NAME@@ marks from notes.json (hand-written
sentences that depend on late results).
"""
import json, os, subprocess, sys

REF = 24439463583672.93

def main():
    manifest, runs, ledger, notes = sys.argv[1:5]
    here = os.path.dirname(os.path.abspath(__file__))
    text = open(os.path.join(here, '..', 'public.md.in'), encoding='utf-8').read()
    py = sys.executable
    main_t = subprocess.run([py, '-I', os.path.join(here, 'table.py'), manifest, runs], capture_output=True, text=True, check=True).stdout
    main_t = main_t.split('\n\nR(0)')[0].rstrip()
    rest_t = subprocess.run([py, '-I', os.path.join(here, 'table.py'), manifest, runs, '--rest'], capture_output=True, text=True, check=True).stdout.rstrip()
    by = {}
    for line in open(ledger, encoding='utf-8'):
        if line.strip():
            rec = json.loads(line)
            by.setdefault(rec['id'], {}).update(rec)
    rows = ['| sha12 | ledger id | salt | official: failed shots | official: T per shot | official: cost | ratio | our verifier, same salt: failed |',
            '|---|---|---|---:|---:|---:|---:|---:|']
    for rid, r in sorted(by.items()):
        if r.get('task') != 'dqi' or r.get('origin') != 'public' or r.get('rung') != 3:
            continue
        det = json.load(open(r['details']))
        ours = {x['salt']: x['value_errors'] + x['phase_errors'] for x in det['rungs'].get('2', [])}
        for x in det['rungs']['3']:
            rows.append('| `%s` | `%s` | `%s` | %d value, %d phase | %s | %s | %.3f | %s |' % (
                r['sha256'][:12], rid, x['salt'], x['value_errors'], x['phase_errors'], format(x['toffoli_count'], ',.2f'),
                format(x['score'], ',.0f'), REF / x['score'], ours.get(x['salt'], '')))
    sub = {'TABLE_MAIN': main_t, 'TABLE_REST': rest_t, 'RUNG3_TABLE': '\n'.join(rows)}
    sub.update(json.load(open(notes, encoding='utf-8')))
    for k, v in sub.items():
        text = text.replace('@@' + k + '@@', v)
    if '@@' in text:
        raise SystemExit('unfilled mark: ' + text[text.index('@@'):text.index('@@') + 40])
    open(os.path.join(here, '..', 'public.md'), 'w', encoding='utf-8').write(text)
    print('wrote public.md, %d lines' % text.count('\n'))

main()
