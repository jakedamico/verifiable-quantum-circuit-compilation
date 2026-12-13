"""Lane dqi4, family C (convert's ends): the units of a range of the base, and which element each
inversion inverts.

    c2_units.py <sig_dir> <bursts.tsv> <k0> <k1> [<k0> <k1> ...] [--list]

<sig_dir> is a gen_dqi_tofsig output (tof.bin: the values of every Toffoli's three qubits on 2,048
shots), <bursts.tsv> regions.py's bursts (runs/dqi/map/bursts_g3.tsv of the dqi worktree). For every
range it cuts the bursts into units at each 15-Toffoli GF(64) block that opens an inversion (the
norm of a word of K on its way to its inverse: 15 + 36 + 47 = D98, one word divided by another;
15 + 36 + 40 + 20 + 15 = D126, two words divided by a third; 42 + 15 + ... an inversion in L, the 42
being the norm). The element a unit inverts is named by the space its norm's operands span over
GF(2) on the 2,048 shots (12 dimensions for a word of K): two units invert the same element, up to a
linear map of it (a constant factor, a Frobenius power), exactly when the spaces are equal.

Prints each range's units (first instruction, burst sizes, Toffolis) with a label for the element
inverted, and a table of the elements that appear more than once. --list prints every burst.
"""
import sys

import numpy as np

from sigio import Span, load_tof, vec


def read_bursts(path):
    rows = []
    with open(path) as f:
        head = f.readline().rstrip('\n').split('\t')
        col = {h: i for i, h in enumerate(head)}
        for line in f:
            a = line.rstrip('\n').split('\t')
            rows.append((int(a[col['i0']]), int(a[col['n']]), int(a[col['k0']]), int(a[col['k1']])))
    return rows


def operand_space(tof, i0, n):
    s = Span()
    for i in range(i0, i0 + n):
        r = tof[i]
        s.add(vec(r['a']))
        s.add(vec(r['b']))
    return s


def key(span):
    """A canonical form of a span: its reduced row echelon basis."""
    rows = dict(span.rows)
    for p in sorted(rows):
        for q in sorted(rows):
            if q != p and rows[q] >> p & 1:
                rows[q] ^= rows[p]
    return tuple(sorted(rows.values()))


def main():
    sig, bpath = sys.argv[1], sys.argv[2]
    args = [a for a in sys.argv[3:] if not a.startswith('--')]
    ranges = [(int(args[i]), int(args[i + 1])) for i in range(0, len(args), 2)]
    tof = load_tof(sig)
    bursts = read_bursts(bpath)
    names, seen = {}, {}
    for k0, k1 in ranges:
        bs = [b for b in bursts if k0 <= b[2] < k1]
        print(f'range {k0:,} to {k1:,}: {len(bs)} bursts, {sum(b[1] for b in bs):,} Toffolis written')
        units, cur = [], []
        for j, b in enumerate(bs):
            opens = b[1] == 15 and j + 1 < len(bs) and bs[j + 1][1] == 36
            if opens and cur:
                # a 42 just before the 15 is the norm of an L element: it belongs to the unit
                if cur[-1][1] == 42 and len(cur) > 1:
                    units.append(cur[:-1])
                    cur = [cur[-1]]
                elif cur[-1][1] != 42:
                    units.append(cur)
                    cur = []
            cur.append(b)
        if cur:
            units.append(cur)
        for u in units:
            sizes = [b[1] for b in u]
            label = ''
            idx = next((t for t, b in enumerate(u) if b[1] == 15), None)
            if idx is not None and idx + 1 < len(u) and u[idx + 1][1] == 36:
                sp = operand_space(tof, u[idx][0], u[idx][1])
                if idx > 0 and u[idx - 1][1] == 42:  # the norm of an L element: name the L element
                    sp = operand_space(tof, u[idx - 1][0], u[idx - 1][1])
                kk = key(sp)
                if kk not in names:
                    names[kk] = f'e{len(names)} (dim {len(kk)})'
                label = names[kk]
                seen.setdefault(label, []).append(u[0][2])
            run = []
            for s in sizes:
                if run and run[-1][0] == s:
                    run[-1][1] += 1
                else:
                    run.append([s, 1])
            text = ' '.join(f'{c}x{s}' if c > 1 else f'{s}' for s, c in run)
            print(f'  {u[0][2]:>11,}  {sum(sizes):>6,}  {text:<60} {label}')
            if '--list' in sys.argv:
                for b in u:
                    print(f'      {b[2]:,} {b[1]}')
    rep = {k: v for k, v in seen.items() if len(v) > 1}
    print(f'{len(names)} distinct inverted elements; {len(rep)} inverted more than once')
    for k, v in rep.items():
        print(f'  {k}: at ' + ', '.join(f'{x:,}' for x in v))


if __name__ == '__main__':
    main()
