#!/usr/bin/env python3
"""point_save.py: the point stage's solutions of one loader, saved for the compiler (lane dfthcsos2; solve/points.h).

    point_save.py <words.npy> <dead.npy> <cover.json> <inst0.json> <res0.txt> <inst1.json> <res1.txt> <out.points> [--written]

cover.json is the compiler's own stage-A dump (gen_dfthcsos_compile --stage-a-dump) or dqi2's package; inst/res are
point_ours.py's instance JSON and gen_dfthcsos_point_stage's result for each of the two special points (index 0 and 1,
in the cover's order). --written: the words already carry the cover's cells (the compiler's words_written.npy).
Everything the compiler needs is computed here and checked: per bank of each point the outputs rebuilt from the cover
and the solution (as point_check_ours.py) must hold on every live written bit up to the tails' free bits; those are
solved bank by bank (a tail is F = H(alpha) + [LOW == p1], G = H(beta) + [LOW == p2]: it adds beta(h) at p1 and
alpha(h) at p2 along its written bits); the written bits that come out different from the table are free cells (dead
words, bits in no relation of loader k or k+1) and are listed as toggles. Format (text, solve/points.h):
    points 1
    loader K points P1 P2 products N banks NB cover HASH          (HASH: FNV-1a 64 of the cover's canonical lines)
    column P features F                                         (twice)
    labels l_0 .. l_NB-1                                         (bit g = mixed feature g)
    shift i cF aF cG aG                                          (each product: the factors' shifts at label 0 and reads)
    tails T
    tail q1,q2,... alpha(NB bits) beta(NB bits)                  (written bits 6 slot + bit; bank functions on the full banks)
    toggles M
    toggle address q
    end
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from point_ours import involved_bits  # noqa: E402


def fnv(text):
    h = 0xcbf29ce484222325
    for ch in text.encode():
        h ^= ch
        h = (h * 0x100000001b3) & 0xFFFFFFFFFFFFFFFF
    return h


def cover_lines(cv):
    out = []
    for p in cv['products']:
        outs = json.loads(p['outputs']) if isinstance(p['outputs'], str) else p['outputs']
        out.append(f"{p['y1']} {p['y2']} {p['a1']} {p['a2']} {','.join(str(o) for o in outs)}")
    return out


def solve_gf2(cols, t):
    """x with sum x_j cols[j] = t over GF(2), or None (cols: list of uint8 vectors)"""
    m = len(cols)
    rows = [(c.copy(), 1 << j) for j, c in enumerate(cols)]
    piv = []
    for v, tag in rows:
        for pv, pt, pc in piv:
            if v[pc]:
                v ^= pv
                tag ^= pt
        nz = np.nonzero(v)[0]
        if len(nz):
            piv.append((v, tag, nz[0]))
    t = t.copy()
    tag = 0
    for pv, pt, pc in piv:
        if t[pc]:
            t ^= pv
            tag ^= pt
    if t.any():
        return None
    return [(tag >> j) & 1 for j in range(m)]


def main():
    a = sys.argv
    words, dead = np.load(a[1]).astype(np.int64), np.load(a[2]).astype(bool)
    cv = json.load(open(a[3]))
    cols = [(json.load(open(a[4])), open(a[5]).read().split('\n')), (json.load(open(a[6])), open(a[7]).read().split('\n'))]
    out_path = a[8]
    written = '--written' in a
    k, (p1, p2) = cv['loader'], cv['special_points']
    J, brot, sel, l0 = cv['J'], cv['brot'], cv['sel'], cv['reference_low_point']
    NB = cv['full_banks']
    prev, cur = words[:, J * (k - 1):J * k], words[:, J * k:J * (k + 1)]
    T = np.array([((cur[:, j] ^ prev[:, j]) >> b) & 1 for j in range(J) for b in range(brot - 1)], dtype=np.uint8)
    reach = [[6 * ((q - sel) // brot) + (q - sel) % brot for q in qs] for qs in cv['basis_output_written_bits']]
    if not written:
        for cell in cv['cells_set']:
            if cell['address'] >= T.shape[1]:
                continue
            for q in reach[cell['output']]:
                T[q, cell['address']] ^= 1
    inv = involved_bits(words, k) | involved_bits(words, k + 1)
    prods = cv['products']
    Hb = lambda bits: np.array([0] + [int(x) for x in bits], dtype=np.uint8)
    al = np.array([Hb(p['a2']) for p in prods])
    be = np.array([Hb(p['a1']) for p in prods])
    M = np.zeros((len(prods), 30), dtype=np.uint8)
    for i, p in enumerate(prods):
        outs = json.loads(p['outputs']) if isinstance(p['outputs'], str) else p['outputs']
        for o in outs:
            for q in reach[o]:
                M[i, q] ^= 1
    tails = [np.array(m, dtype=np.uint8) for m in cols[0][0]['tails']]
    assert [m.tolist() for m in tails] == [list(m) for m in cols[1][0]['tails']], 'the two points need the same tails'
    assert not cols[0][0]['active'] and not cols[1][0]['active'], 'corrections of the cover: not handled here'
    free_bits = np.zeros((2, len(tails), NB), dtype=np.uint8)
    toggles = []
    lines = ['points 1', f'loader {k} points {p1} {p2} products {len(prods)} banks {NB} cover {fnv(chr(10).join(cover_lines(cv))):016x}']
    for ci, (side, res) in enumerate(cols):
        c = side['column']
        assert c == (p1, p2)[ci] and side['loader'] == k
        labels = res[1].split()
        basis = {}
        for line in res[2:]:
            if line.strip():
                name, s, t, r = line.split()
                basis[name] = (np.array([int(x) for x in s], dtype=np.uint8), np.array([int(x) for x in t], dtype=np.uint8),
                               np.array([(int(r) >> o) & 1 for o in range(30)], dtype=np.uint8))
        F = len(labels[0])
        names = ['e1', 'e2', 'e3', 'Z'][:F]
        X = basis['X']
        normal = side['normal']
        assert normal == list(range(len(prods)))
        lines.append(f'column {c} features {F}')
        lines.append('labels ' + ' '.join(str(sum(int(L[g]) << g for g in range(F))) for L in labels))
        for j, i in enumerate(normal):
            aF = sum((int(basis[n][0][j] ^ X[0][j])) << g for g, n in enumerate(names))
            aG = sum((int(basis[n][1][j] ^ X[1][j])) << g for g, n in enumerate(names))
            lines.append(f'shift {i} {int(X[0][j])} {aF} {int(X[1][j])} {aG}')

        def at(L):
            s, t, r = (v.copy() for v in X)
            for g, n in enumerate(names):
                if L[g] == '1':
                    s ^= basis[n][0] ^ X[0]
                    t ^= basis[n][1] ^ X[1]
                    r ^= basis[n][2] ^ X[2]
            return s, t, r
        for h in range(NB):
            s, t, r = at(labels[h])
            rest = T[:, 16 * h + l0].copy()
            for i in range(len(prods)):
                if al[i, h] & be[i, h]:
                    rest ^= M[i]
            out = rest ^ r
            for j, i in enumerate(normal):
                if (al[i, h] ^ s[j]) & (be[i, h] ^ t[j]):
                    out ^= M[i]
            live = np.array([inv[q] or not dead[16 * h + c, J * k + q // 6] for q in range(30)])
            want = T[:, 16 * h + c]
            z = solve_gf2([m[live] for m in tails], (out ^ want)[live]) if tails else ([] if not (out ^ want)[live].any() else None)
            assert z is not None, f'point {c}, bank {h}: the solution does not hold'
            for ti, zt in enumerate(z):
                free_bits[ci, ti, h] = zt
                if zt:
                    out ^= tails[ti]
            assert not ((out ^ want)[live]).any()
            for q in np.nonzero(out ^ want)[0]:
                toggles.append((16 * h + c, int(q)))
    lines.append(f'tails {len(tails)}')
    for ti, m in enumerate(tails):
        qs = ','.join(str(q) for q in np.nonzero(m)[0])
        alpha = ''.join(str(x) for x in free_bits[1, ti])    # its free bits at p2
        beta = ''.join(str(x) for x in free_bits[0, ti])     # its free bits at p1
        lines.append(f'tail {qs} {alpha} {beta}')
    lines.append(f'toggles {len(toggles)}')
    for addr, q in toggles:
        lines.append(f'toggle {addr} {q}')
    lines.append('end')
    open(out_path, 'w').write('\n'.join(lines) + '\n')
    print(f'loader {k} points {p1}, {p2}: {len(prods)} products, {len(tails)} tails, {len(toggles)} dead cells toggled '
          f'-> {out_path}')


if __name__ == '__main__':
    main()
