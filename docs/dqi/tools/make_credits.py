#!/usr/bin/env python3
"""Write credits/dqi/<sha12>.md for every public DQI file in data/public/dqi/.

Usage: .venv/bin/python -I docs/dqi/tools/make_credits.py <manifest.csv> <data/public/dqi> <runs/dqi/public> <credits/dqi> [ledger.jsonl]

Facts come from three places and each line says which: the catalogue manifest
(manwithacat/vqcc-apache-public-circuits: author, source notebook, licence as its curator read
it, other notebooks with the same bytes), our own measurements (runs/dqi/public/<sha12>/verify.json
from `vqk verify dqi`, and the ledger for files taken to rung 3), and the notes below, which
are our reading of the sources and of our profiles. Everything read here is data.
"""
import csv, json, math, os, sys

REF = 24439463583672.93
R0 = 1.1912604648115832

# sha12 -> (one line, what it is). Our reading; sources named in docs/dqi/public.md.
NOTES = {
    '3fb3bafb43fe': ('the public best DQI on Dec 2 2026 (Konrad / The Loose Goose, on Tony Li\'s decoder)',
                     'Tony Li\'s 900-qubit decoder 4b572141 with ten public gate rewrites (goodpjw2008\'s eight zero-test cuts, evgendvorkin\'s CCZ to CZ, ozertuu\'s deleted CCZ) and Konrad\'s classical selector: residuals by an additive FFT over GF(2^12), six anchors. In-place continued-fraction decoder in the syndrome bank; 4,025 scan positions at 10 CCX + 1 CCZ each, skipped where the classical residual is zero. 132.0M instructions, 82.2M of them the classical selector. Fails about 0.85 shots per 102,400 (docs/dqi/public.md section 1).'),
    '6f292c66cf0b': ('Konrad\'s first selector rewrite on Tony Li\'s decoder (three anchors)',
                     'The same quantum decoder as 3fb3bafb43fe (318,962 static Toffolis) with the earlier, shorter classical selector (97.5M instructions). 1.5 Toffolis a shot more than 3fb3bafb43fe on our draw.'),
    '6f78ecdd6360': ('Tony Li\'s decoder with goodpjw2008\'s zero-test cuts',
                     '4b572141 with three local patches that remove 10 static Toffolis (318,962). The catalogue calls the cuts priced probabilistic rewrites, not exact ones.'),
    'dbb2ada3a4da': ('goodpjw2008\'s 6f78ecdd with one more Toffoli removed (Atakan Aldemir)',
                     '318,961 static Toffolis, same width. Two failed shots on our default draw.'),
    '4b5721411adc': ('Tony Li (Entangled Team) 900-qubit decoder, the base of the public best',
                     'The "compact PA001" decoder (credited to team ThemBones\' decoder) with four "D16" replacements: a 70-term formula for a GF(2^24) x GF(2^12) product and an 84-term companion block. Published as a netlist; tonylica/quantum-ai-32-85306-task-generators rebuilds it from recovered KMX stages. 69.8M instructions, 318,972 static Toffolis.'),
    '47480efbb7b9': ('Ertuğrul Özer\'s edit of the 890-qubit decoder 175a61e3',
                     'Same tagged stages as 175a61e31f5a (extract, synthesis, outer, finish, scan and their reverses), 143 fewer Toffolis a shot. One failed shot on our default draw.'),
    '175a61e31f5a': ('Rithvik Redrouthu (team Shut up and Calculate) 890-qubit decoder',
                     'Carries its own stage tags. Our profile: extract 61,541, synthesis 27,846, outer 41,453, finish 1,752, scan 44,212, unfinish 5,576, unouter 41,527, unsynthesis 37,058, unextract 66,980 Toffolis a shot. Stage names follow Syed Asad Ali\'s decoder line (projective finish).'),
    '3c03fa53dd86': ('Matt Liston\'s 889-qubit decoder: the narrowest file within 3% of the public best',
                     'Built by his own compiler on Syed Asad Ali\'s v12 decoder source, with a "hoisted block" after team ThemBones; generator in mliston/vqcc-milestone-generators-32-30740 (rebuilt byte for byte by the catalogue\'s curator; not run by us). No stage tags.'),
    'c4cbeafd7b5c': ('Almond Labs\' rewrites of ThemBones\' file A (901 qubits)',
                     'ThemBones\' decoder with a liveness and value-numbering rewriter: products held on proved-zero idle wires, CCX pairs merged. Same tagged stages as 2c043a9afc55; 192 fewer Toffolis a shot.'),
    '2c043a9afc55': ('team ThemBones\' file A (901 qubits): the tagged ancestor of the frontier decoder',
                     'Quadratic-extension continued-fraction decoder with projective finish and CRT closing, cached 12-bit inverses at the converter\'s pivots, direct-product kernels from flip-graph searches. Carries 8,921 tagged regions. Our profile: extract 57,807, synthesis 31,674, convert 52,667, scan 44,218, unconvert 56,385, padded_unsynthesis 39,962, unextract 61,286 Toffolis a shot; inverse12 = 58 Toffolis, inverse24 = 172, GF(2^24) multiply = 99.'),
    'a31716fa3d89': ('Syed Asad Ali\'s D70 lane B (890 qubits): the best decoder with complete public generator source',
                     'Fixed-schedule decoder with windows, retained head coordinate, deferred bulk cleanup; generator in syed3000/vqcc-own-circuit-portfolio (dqi_generator/, not run by us). No stage tags.'),
    'db0a845f71b8': ('the last file of the patch line on Syed Asad Ali\'s v13 890-qubit decoder (Leo Tang)',
                     'Syed\'s v13 decoder plus the public patches of Nov 16 to 20 (GF(2^24) closings, converter, pair-window measure-outs, swap collapse, 19-Toffoli GF(2^6) inverse leaf).'),
    '46446af11865': ('Syed Asad Ali\'s first 890-qubit decoder (v13, Nov 15)',
                     'The file the Nov 16 to 20 patch line edits.'),
    '6668c3913104': ('デワンシュ (shade012) 904-qubit decoder, source-generated',
                     'Tagged with the same stage names as ThemBones\' file (extract 60,085, synthesis 32,343, convert 58,470, scan 44,264, unconvert 62,359, padded_unsynthesis 41,007, unextract 64,175 Toffolis a shot in our profile).'),
    '7cbe8ecf6f6e': ('Syed Asad Ali\'s own 889-qubit decoder (v12, Nov 12)',
                     'From-scratch fixed schedule; the catalogue notes an adaptive scan that normalises residual masks by a classical phase-weight choice. The source Matt Liston\'s compiler grew from.'),
    'a05922adc1d5': ('the 392k-Toffoli 892-qubit decoder (maoxin123) with two retained products (Areeb Ali)',
                     'End point of the 892-qubit line of early November.'),
    'fc3ba81614e1': ('Syed Asad Ali\'s 891-qubit decoder (Nov 3)',
                     'Retained-head chain with a block-Wronskian telescoped prefix jump; pole flags X-measured forward and repaid by CZ.'),
    'b7ca9bce749d': ('SomeJoint\'s q26 892-qubit decoder (Nov 1)',
                     'Completed coefficient return in the reverse extraction, matched normalization, shared trace repayment, flag carry.'),
    '38f0ac173b0f': ('SomeJoint\'s first 900-qubit decoder (Oct 31): qubits traded for Toffolis',
                     'A "narrow return" for the reverse of extraction; +11 qubits for about 15,900 fewer Toffolis a shot than the 888-qubit file of the day.'),
    'fe98677c61ef': ('the cheapest 888-qubit decoder (Ahmed Berat Özer on yoyobar, Oct 31)',
                     '130 exact history caches on the 888-qubit SomeJoint-line decoder.'),
    '7a378f475560': ('hengck23\'s iteration 014 (889 qubits, Oct 29)',
                     'Projective extraction and reverse, rolling continuants. Carries stage tags; our profile reproduces the author\'s stage table: extract 63,991, synthesis 32,337, convert 63,446, scan 44,275, unconvert 65,803, unsynthesis 41,094, unextract 122,838.'),
    '53d8b2edf251': ('SomeJoint\'s 897-qubit fused decoder (Oct 29)',
                     'Convert and unconvert rebuilt with aligned routing. Two phase errors on our default draw.'),
    'ef334fee63f3': ('SomeJoint\'s 883-qubit decoder (Oct 28)', 'An early narrow decoder of the continued-fraction line.'),
    'f3d335c3f693': ('the narrowest public decoder: 877 qubits (Ahmed Berat Özer, Oct 27)', 'Narrowed register schedule at 482.5k Toffolis a shot.'),
    '545189b999f4': ('an 882-qubit decoder (alex chilton\'s portfolio, Oct 28)', 'Same Toffoli count as 569863ae0faf at one qubit fewer; five failed shots on our default draw.'),
    '569863ae0faf': ('the first frontier point in the catalogue: 883 qubits (Vladislav Lavrentev, "Bezout-Schur", Oct 26)', 'Two failed shots on our default draw.'),
    'e8083195cec2': ('an 880-qubit decoder at 906k Toffolis (Magmucot, Oct 26)', 'A narrow, Toffoli-heavy line; not developed further in the catalogue.'),
    '05453a3aec72': ('a wide decoder: 1,818 qubits, 583k Toffolis (alex chilton\'s portfolio, Oct 28)', 'A two-bank design of the Gu et al. kind (not confirmed against their source); Q^2 rules it out.'),
    '76a31222b2a5': ('Leo Tang\'s independent 1,797-qubit decoder (Oct 30)', 'Not from the public decoder lineages per the catalogue; every Toffoli unconditional.'),
    'cb47e4908286': ('a 3,299-qubit decoder that fails 105 of 102,400 shots (hypery11, Nov 13)', 'Listed for completeness: about the reference\'s cost.'),
    'c8d6272154ac': ('codrin18\'s own decoder "C16" (not in the catalogue)', 'The architecture of the frontier family written plainly, with tags on every iteration: 34 extraction steps growing by 99 Toffolis a step, 35 synthesis steps growing by 42, 4,095 scan positions at 11 (no mask projection); docs/dqi/public.md section 5.6. Its author describes the method in the notebook codrin18/vqcc-private-submission (not read).'),
    '23c18fc7bdee': ('the reference decoder with cheaper arithmetic: 1,869 qubits, 5.10M Toffolis (Hassan Alghamoudi, Nov 24)', 'Listed for completeness.'),
}

def handle(url):
    parts = url.rstrip('/').split('/')
    return parts[-2] if len(parts) >= 2 else '?'

def main():
    manifest, data, runs, out = sys.argv[1:5]
    ledger = sys.argv[5] if len(sys.argv) > 5 else None
    csv.field_size_limit(10**9)
    rows = {r['sha12']: r for r in csv.DictReader(open(manifest, newline='', encoding='utf-8')) if r['task'] == 'dqi'}
    extra_meta = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'extra_files.json')
    if os.path.exists(extra_meta):  # files we hold that the catalogue does not list
        rows.update(json.load(open(extra_meta, encoding='utf-8')))
    index = {l.split('\t')[0][:12]: l.rstrip('\n').split('\t') for l in open(os.path.join(data, 'index.tsv'), encoding='utf-8') if not l.startswith('sha256')}
    rung3 = {}
    if ledger and os.path.exists(ledger):
        runs_by_id = {}
        for line in open(ledger, encoding='utf-8'):
            if line.strip():
                rec = json.loads(line)
                runs_by_id.setdefault(rec['id'], {}).update(rec)
        for rid, r in runs_by_id.items():
            if r.get('task') == 'dqi' and r.get('origin') == 'public' and r.get('rung') == 3 and r.get('sha256'):
                rung3[r['sha256'][:12]] = r
    os.makedirs(out, exist_ok=True)
    n = 0
    for s, idx in sorted(index.items()):
        digest, size = idx[0], int(idx[1])
        r = rows.get(s, {})
        v = json.load(open(os.path.join(runs, s, 'verify.json')))
        q, t = v['num_qubits'], v['toffoli_count']
        fails = v['value_errors'] + v['phase_errors']
        title, what = NOTES.get(s, ('a public DQI circuit', ''))
        url = r.get('source_notebook_url', '?')
        also = [u for u in r.get('also_found_in', '').split(';') if u]
        extra = [x for x in idx[5].split(' | ') if not x.startswith('catalogue ') and not x.startswith('also in (per the catalogue)')]
        claimed = r.get('dqi_zero_failure_cost') or r.get('local_task_score')
        lines = ['# %s — %s' % (s, title), '']
        lines.append('- **File**: `data/public/dqi/%s.kmb`, %s bytes' % (s, format(size, ',')))
        lines.append('- **SHA-256**: `%s`' % digest)
        lines.append('- **Author**: %s (Kaggle `%s`)%s' % (r.get('author', '?'), handle(url), ('. Core design, per the catalogue: ' + r['core_author']) if r.get('core_author') else ''))
        src = '- **Source**: %s (version %s, published %s; path `%s`), as credited by the catalogue. Our bytes: ' % (
            url, r.get('source_notebook_version') or '?', r.get('release_date') or r.get('first_seen') or '?', r.get('output_path') or '?')
        own = [x for x in extra if x.startswith('OUR COPY')]
        outside = 'claim_note' in r  # a file the catalogue does not list (extra_files.json)
        if outside:
            src = '- **Source**: %s (%s; path `%s`), retrieved 2026-12-03 UTC through `tools/kfetch`. Not in the catalogue.' % (
                url, r.get('source_notebook_version'), r.get('output_path'))
        elif own:
            src += own[0].replace('OUR COPY: ', '') + '.'
        else:
            src += 'https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits, `circuits/dqi/%s.kmb` (dataset updated 2026-12-03 03:35 UTC), retrieved 2026-12-03 UTC through `tools/kfetch`.' % s
        lines.append(src)
        others = [x for x in extra if not x.startswith('OUR COPY')] + also
        if outside:
            others = []
        elif own:
            others.insert(0, 'https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits (`circuits/dqi/%s.kmb`, same SHA-256 in its manifest; not downloaded from there)' % s)
        if others:
            shown = others[:8]
            more = len(others) - len(shown)
            lines.append('  Also in: ' + '; '.join(shown) + ((' and %d more notebooks with the same bytes, listed in `data/public/dqi/index.tsv`' % more) if more > 0 else ''))
        lic = r.get('licence', '?')
        ev = r.get('licence_evidence', '')
        text = '- **License**: %s. Stated where: ' % lic
        if outside:
            text += 'the dataset\'s licence field (Kaggle API `datasets metadata`, read by us 2026-12-03).'
        elif own:
            text += 'the dataset\'s licence field (Kaggle API `datasets metadata`: `apache-2.0`, read by us 2026-12-03) and its subtitle ("Apache-2.0"); the dataset carries Syed Asad Ali\'s NOTICE, which asks every redistribution of the decoder line to carry it and to name Syed Asad Ali first. '
        if not outside:
            text += 'The catalogue\'s `licence_evidence` for the source it credits: "%s". ' % ev if ev else ''
        if not own and not outside:
            text += 'We did not open that page ourselves (the Kaggle API returns no licence for a notebook); the catalogue dataset we took the bytes from has licence field `apache-2.0` (Kaggle API, read by us 2026-12-03) and admits only circuits whose source it confirmed as Apache 2.0.'
        lines.append(text.rstrip())
        lines.append('- **Use**: studied and measured, reference only')
        m = '- **Measured**: Q %d, Toffoli %s per shot (%s as written), %d failed shot%s (%d value, %d phase), cost %s, %.3fx the reference' % (
            q, format(t, ',.1f'), format(v['max_toffoli_count'], ','), fails, '' if fails == 1 else 's', v['value_errors'], v['phase_errors'], format(v['score'], ',.0f'), REF / v['score'])
        m += ' (rung 1: `vqk verify dqi`, 102,400 shots of our draw, default salt; `runs/dqi/public/%s/verify.json`, no ledger entry)' % s
        if s in rung3:
            g = rung3[s]
            fb = g.get('failures_by_salt', {})
            m += '. Rung 3 (official verifier on Kaggle\'s `kickmix.so`, ledger id %s): failed shots per salt %s, costs %s, worst %.3fx' % (
                g['id'], ', '.join('%s: %d' % kv for kv in fb.items()), ', '.join(format(x, ',.0f') for x in g.get('official_scores', [])), REF / g['cost'])
        if outside:
            m += '; ' + r['claim_note']
        elif claimed:
            m += '; the catalogue lists %s at zero failures' % format(float(claimed), ',.0f') if r.get('dqi_zero_failure_cost') else '; the catalogue lists %s on its default-salt run' % format(float(claimed), ',.0f')
            if r.get('dqi_expected_cost'):
                m += ' and %s expected over its salt sweep (%s)' % (format(float(r['dqi_expected_cost']), ',.0f'), r.get('dqi_expected_basis') or 'sweep')
        lines.append(m)
        lines.append('- **What it is**: %s' % what)
        open(os.path.join(out, s + '.md'), 'w', encoding='utf-8').write('\n'.join(lines) + '\n')
        n += 1
    print('%d credit files written to %s' % (n, out))

main()
