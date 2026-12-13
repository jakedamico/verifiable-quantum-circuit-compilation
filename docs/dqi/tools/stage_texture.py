#!/usr/bin/env python3
"""Texture of op ranges of a DQI circuit, from gen_dqi_phases' tables.

Usage: .venv/bin/python -I docs/dqi/tools/stage_texture.py <phases_dir> [name=k0:k1 ...]
With no ranges: the top-level regions of tags.tsv (files that carry @enter/@exit INFO_TAGs).
Per range: instructions, Toffolis as written and executed per shot (from tof.tsv, exact),
measurements (from meas.tsv, exact), and window-level counts (win.tsv; a window that straddles
a boundary is counted where it starts).
"""
import csv, sys, bisect

def main():
    d = sys.argv[1]
    ranges = []
    for a in sys.argv[2:]:
        name, r = a.split('=')
        k0, k1 = r.split(':')
        ranges.append((name, int(k0), int(k1)))
    if not ranges:
        depth = 0
        start = None
        for line in open(d + '/tags.tsv'):
            k, _, tag = line.rstrip('\n').partition('\t')
            if k == 'k':
                continue
            if tag.startswith('@enter:'):
                if depth == 0:
                    start = (tag[7:], int(k))
                depth += 1
            elif tag.startswith('@exit:'):
                depth -= 1
                if depth == 0 and start:
                    ranges.append((start[0], start[1], int(k)))
    tk, te = [], []
    with open(d + '/tof.tsv') as f:
        next(f)
        for line in f:
            c = line.split('\t', 3)
            tk.append(int(c[0])); te.append(int(c[2]))
    mk, mkind = [], []
    with open(d + '/meas.tsv') as f:
        next(f)
        for line in f:
            c = line.split('\t', 2)
            mk.append(int(c[0])); mkind.append(c[1])
    wins = list(csv.DictReader(open(d + '/win.tsv'), delimiter='\t'))
    wk = [int(w['k0']) for w in wins]
    import json
    shots = json.load(open(d + '/summary.json'))['shots']
    print('%-28s %11s %11s %9s %10s %7s %7s %9s %8s %8s %9s %9s %8s %5s' % ('range', 'k0', 'k1', 'T static', 'T/shot', 'HMR', 'R', 'CX', 'CZ', 'SWAP', 'bit ops', 'q cond', 'E reads', 'peak'))
    tot = 0.0
    for name, k0, k1 in ranges:
        a, b = bisect.bisect_left(tk, k0), bisect.bisect_left(tk, k1)
        ex = sum(te[a:b]) / shots
        tot += ex
        ma, mb = bisect.bisect_left(mk, k0), bisect.bisect_left(mk, k1)
        hmr = sum(1 for x in mkind[ma:mb] if x.startswith('HMR'))
        wa, wb = bisect.bisect_left(wk, k0), bisect.bisect_left(wk, k1)
        f = lambda key: sum(int(w[key]) for w in wins[wa:wb])
        peak = max([int(w['live_peak']) for w in wins[wa:wb]] or [0])
        print('%-28s %11d %11d %9d %10.1f %7d %7d %9d %8d %8d %9d %9d %8d %5d' % (name[:28], k0, k1, b - a, ex, hmr, (mb - ma) - hmr, f('cx'), f('cz'), f('swap'), f('bit_ops'), f('q_cond'), f('e_reads'), peak))
    print('total T/shot in the listed ranges: %.1f' % tot)

main()
