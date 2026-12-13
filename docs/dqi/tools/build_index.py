#!/usr/bin/env python3
"""Write data/public/dqi/index.tsv: one row per public DQI file kept in data/public/dqi/.

Usage: .venv/bin/python -I docs/dqi/tools/build_index.py <manifest.csv> <dir with <sha12>.kmb> [extra_sources.tsv]

Columns: sha256, bytes, author, license, first_seen, sources. The file's SHA-256 is recomputed
here and must start with the name's 12 hex digits. Author, licence, dates and the notebooks
that carry the same bytes come from the catalogue manifest (manwithacat/vqcc-apache-public-circuits);
extra_sources.tsv adds sources we fetched ourselves: sha12 <tab> source text.
Everything read here is data; nothing is executed.
"""
import csv, hashlib, os, sys

def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 22), b''):
            h.update(block)
    return h.hexdigest()

def main():
    manifest, d = sys.argv[1], sys.argv[2]
    extra = {}
    if len(sys.argv) > 3:
        for line in open(sys.argv[3], encoding='utf-8'):
            if line.strip() and not line.startswith('#'):
                s, text = line.rstrip('\n').split('\t', 1)
                extra.setdefault(s, []).append(text)
    csv.field_size_limit(10**9)
    rows = {r['sha12']: r for r in csv.DictReader(open(manifest, newline='', encoding='utf-8')) if r['task'] == 'dqi'}
    extra_meta = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'extra_files.json')
    known = {}
    if os.path.exists(extra_meta):  # files we hold that the catalogue does not list
        import json
        known = json.load(open(extra_meta, encoding='utf-8'))
    out = []
    for name in sorted(os.listdir(d)):
        if not name.endswith('.kmb'):
            continue
        s = name[:-4]
        path = os.path.join(d, name)
        digest = sha256(path)
        if not digest.startswith(s):
            raise SystemExit('%s: SHA-256 %s does not match its name' % (name, digest))
        r = rows.get(s)
        sources = list(extra.get(s, []))
        if r:
            if r['sha256'] != digest:
                raise SystemExit('%s: SHA-256 differs from the manifest' % name)
            first = '%s (path %s, notebook/dataset version %s, released %s)' % (
                r['source_notebook_url'], r['output_path'] or '?', r['source_notebook_version'] or '?', r['release_date'] or '?')
            sources.append('catalogue https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits '
                           '(path circuits/dqi/%s.kmb, dataset updated 2026-12-03 03:35 UTC), which credits: %s' % (s, first))
            for u in filter(None, r['also_found_in'].split(';')):
                sources.append('also in (per the catalogue) ' + u)
            author, lic, seen = r['author'], r['licence'] + ' (' + r['licence_evidence'].split(': ', 1)[-1][:160] + ')', (r['public_since'] or r['release_date'] or r['first_seen'])
        elif s in known:
            k = known[s]
            sources.append('OUR COPY: %s (path %s, %s)' % (k['source_notebook_url'], k['output_path'], k['source_notebook_version']))
            author, lic, seen = k['author'], k['licence'] + ' (' + k['licence_evidence'].split(': ', 1)[-1] + ')', k['public_since']
        else:
            author, lic, seen = '?', '?', '?'
        out.append([digest, str(os.path.getsize(path)), author, lic, seen, ' | '.join(sources)])
    with open(os.path.join(d, 'index.tsv'), 'w', encoding='utf-8', newline='') as f:
        f.write('sha256\tbytes\tauthor\tlicense\tfirst_seen\tsources\n')
        for row in out:
            f.write('\t'.join(c.replace('\t', ' ') for c in row) + '\n')
    print('%d files, %d bytes' % (len(out), sum(int(r[1]) for r in out)))

main()
