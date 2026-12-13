#!/usr/bin/env python3
"""point_ours.py: one special column of OUR loader (a stage A cover at 14 low points) as a point-stage instance
(lane dfthcsos2; item 0, day 2).

    point_ours.py <words.npy> <dead.npy> <k> <P, e.g. 6,11> <column index 0|1> <products.txt> <reach.txt> <out.txt>
                  [--tails N] [--single-column c0,c1,...]
    point_ours.py <words.npy> <dead.npy> <k> <P> <column index> <cover.json> - <out.txt> [--tails N] ...

The second form reads dqi2's cover as data (gen_dfthcsos_sat_kills --save-cover, packaged by stagea_cover_check.py:
products {y1, y2, a1, a2, outputs}, a product being (L(y1) + H(a2)) (L(y2) + H(a1)); basis_output_written_bits as word
qubits; cells_set, the dead cells its kills set) and checks it first, on its own: with the cells' values flipped in
batch k, every written bit's mixed part on the 14 points (from the table) equals the sum of the products that reach it.

The cover is in stagea_dump.py's coordinates (lane dqi2): Q = the 14 low points off P, l0 = Q[0]; a low vector y
(n = 13 bits) is a function on Q, 0 at l0; a high part (NB - 1 = 75 bits) is a bank function, 0 at bank 0. A product
line "yF yG s hG hF" is F G with F = L(yF) + H(hF) + const and G = L(yG) + H(hG) + const, fanned out by s over the
basis outputs; reach.txt gives, per basis output, the written bits (0..29, slot j bit b at 6 j + b) it reaches.
products.txt is the cover after its kills and re-fans; its header line ("n b nbank nprod") and tensor rows are skipped.
At the special column c every factor is its bank part plus a shift (its low value at c, its constant and its mixed
reads); the cover reproduces the batch on Q exactly with the rests' pure parts, so with the shifts unknown bank h needs
    M^T (alpha o t + s o beta + s o t) + r = y(h),   y_o(h) = T_o(16 h + c) + T_o(16 h + l0)
(the rests' bank parts and the products' alpha o beta cancel between c and l0; constants go to r). alpha = H(hF),
beta = H(hG). Corrections: a single (yG = 0) has G constant on Q, so F's bank part is free (absorbed off P): a free bit
a bank along its mask at a column where G's shift is 1. --single-column lists, per single in file order, the column
index (0 or 1, or - for neither) it serves; default: singles alternate between the columns. --tails N adds N tails of
our own: one product serving both columns, masks chosen greedily over both. Dead cells (dead.npy, A x N bool, batch k's words) are free. Writes
point_stage.cc's text format and a JSON (normal and active products, tails, dead cells).
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from point_column import kernel_rows  # noqa: E402


def mixed_rank(fs, A, low):
    """compile.cc's mixed_rank: the rank of the functions' mixed parts (low bits `low`, full banks only)"""
    L = 1 << low
    NB = A // L
    piv = {}
    r = 0
    for f in fs:
        g = f[:NB * L].reshape(NB, L)
        m = (g ^ g[0:1, :] ^ g[:, 0:1] ^ g[0, 0])[1:, 1:].astype(np.uint8).ravel()
        v = int.from_bytes(np.packbits(m, bitorder='little').tobytes(), 'little')
        while v:
            hb = v.bit_length() - 1
            if hb in piv:
                v ^= piv[hb]
            else:
                piv[hb] = v
                r += 1
                break
    return r


def involved_bits(words, k, J=5, brot=7):
    """compile.cc's involved_bits: the written bits (slot j, bit b < brot - 1, index j (brot - 1) + b) of loader k that
    take part in a relation, in the 4|7 or the 3|8 view (removing one leaves the rank with the wires unchanged)"""
    A, N = words.shape
    inv = np.zeros(J * (brot - 1), dtype=bool)
    if J * k >= N:
        return inv
    bit = lambda i, b: ((words[:, i] >> b) & 1).astype(np.uint8) if 0 <= i < N else np.zeros(A, dtype=np.uint8)
    bits = [bit(k * J + j, b) ^ bit((k - 1) * J + j if k else -1, b) for j in range(J) for b in range(brot - 1)]
    wires = [bit((k - 1) * J + j, brot - 2) ^ bit((k - 1) * J + j, brot - 1) for j in range(J)] if k else []
    for low in (4, 3):
        full = mixed_rank(bits + wires, A, low)
        for i in range(len(bits)):
            if mixed_rank(bits[:i] + bits[i + 1:] + wires, A, low) == full:
                inv[i] = True
    return inv


def main():
    a = sys.argv
    words, dead = np.load(a[1]).astype(np.int64), np.load(a[2]).astype(bool)
    k, P, ci = int(a[3]), [int(x) for x in a[4].split(',')], int(a[5])
    prod_file, reach_file, out = a[6], a[7], a[8]
    ntails = int(a[a.index('--tails') + 1]) if '--tails' in a else 0
    written = '--written' in a          # the words already carry the cover's cells (the compiler's words_written.npy)
    J, brot = 5, 7
    A = words.shape[0]
    NB = A // 16
    Q = [l for l in range(16) if l not in P]
    l0, c = Q[0], P[ci]
    # the written bits of batch k: slot j, bit b < 6
    prev = words[:, J * (k - 1):J * k] if k else np.zeros((A, J), dtype=np.int64)
    cur = words[:, J * k:J * (k + 1)]
    T = np.array([((cur[:, j] ^ prev[:, j]) >> b) & 1 for j in range(J) for b in range(brot - 1)], dtype=np.uint8)  # 30 x A
    if prod_file.endswith('.json'):
        cv = json.load(open(prod_file))
        assert cv['loader'] == k and cv['special_points'] == P and cv['reference_low_point'] == Q[0]
        sel = cv['sel']
        reach = [[6 * ((q - sel) // brot) + (q - sel) % brot for q in qs] for qs in cv['basis_output_written_bits']]
        b, n, nb1 = len(reach), cv['n_low_coordinates'], cv['high_coordinates']
        plines = []
        for pr in cv['products']:
            outs = json.loads(pr['outputs']) if isinstance(pr['outputs'], str) else pr['outputs']
            s_ = sum(1 << o for o in outs)
            plines.append(f"{pr['y1']} {pr['y2']} {s_} {pr['a1']} {pr['a2']}")
        # the cells its kills set: batch k's written bits flipped there (dead words)
        T = T.copy()
        for cell in cv['cells_set']:
            o, addr = cell['output'], cell['address']
            if addr >= A:
                continue                    # a cell past the table: no word there
            assert dead[addr, J * k + reach[o][0] // 6], 'a cell set on a live word'
            if not written:
                for q in reach[o]:
                    T[q, addr] ^= 1
        # the check: every written bit's mixed part on Q equals the sum of the products that reach it
        L = lambda y: np.array([0] + [(int(y) >> t) & 1 for t in range(n)], dtype=np.uint8)   # on Q, 0 at l0
        Hb = lambda bits: np.array([0] + [int(x) for x in bits], dtype=np.uint8)
        acc = np.zeros((30, NB, len(Q)), dtype=np.uint8)
        for pl in plines:
            y1, y2, s_, a1, a2 = pl.split()
            mixed = (np.outer(Hb(a1), L(y1)) ^ np.outer(Hb(a2), L(y2))).astype(np.uint8)
            m = np.zeros(30, dtype=np.uint8)
            for o in range(b):
                if (int(s_) >> o) & 1:
                    for q in reach[o]:
                        m[q] ^= 1
            for q in np.nonzero(m)[0]:
                acc[q] ^= mixed
        bad = 0
        for q in range(30):
            f = np.array([[T[q, 16 * h + l] for l in Q] for h in range(NB)], dtype=np.uint8)
            mix = f ^ f[0:1, :] ^ f[:, 0:1] ^ f[0, 0]
            bad += int((mix != acc[q]).any())
        print(f'cover check (from the table, {len(cv["cells_set"])} cells set): {30 - bad} of 30 written bits have their '
              f'mixed part on the 14 points equal to the products\' sum')
        assert bad == 0, 'the cover does not give the table'
        # back to stagea_dump's order: yF yG s hG hF with F = L(y1) + H(a2), G = L(y2) + H(a1)
        plines = [f'{y1} {y2} {s_} {a1} {a2}' for y1, y2, s_, a1, a2 in (pl.split() for pl in plines)]
    else:
        reach = [[int(x) for x in line.split()] for line in open(reach_file) if line.strip()]
        lines = [l for l in open(prod_file).read().split('\n') if l.strip()]
        n, b, nb1, nprod = map(int, lines[0].split())
        assert len(reach) == b and nb1 == NB - 1
        plines = lines[1 + nb1:1 + nb1 + nprod]
    H = lambda bits: np.array([0] + [int(x) for x in bits], dtype=np.uint8)          # bank function, 0 at bank 0
    al, be, M, singles = [], [], [], []
    for i, pl in enumerate(plines):
        yF, yG, s, hG, hF = pl.split()
        al.append(H(hF))
        be.append(H(hG))
        m = np.zeros(30, dtype=np.uint8)
        for o in range(b):
            if (int(s) >> o) & 1:
                for q in reach[o]:
                    m[q] ^= 1
        M.append(m)
        if int(yG) == 0 or int(yF) == 0:
            singles.append(i)
    al, be, M = np.array(al), np.array(be), np.array(M)
    if '--single-column' in a:
        serve = a[a.index('--single-column') + 1].split(',')
        active = [i for i, sv in zip(singles, serve) if sv == str(ci)]
    else:
        active = [i for j, i in enumerate(singles) if j % 2 == ci]
    normal = [i for i in range(len(plines)) if i not in active]
    nb = NB                   # full banks; the partial bank past them has column c only for c < A - 16 NB
    assert c >= A - 16 * NB, 'a special column inside the partial bank: not handled'
    y = np.zeros((30, nb), dtype=np.uint8)
    for h in range(nb):
        y[:, h] = T[:, 16 * h + c] ^ T[:, 16 * h + l0]
    inv = involved_bits(words, k) | involved_bits(words, k + 1)
    live = np.ones((30, nb), dtype=bool)
    for j in range(J):
        for b in range(brot - 1):
            if not inv[j * (brot - 1) + b]:
                live[6 * j + b, dead[16 * np.arange(nb) + c, J * k + j]] = False
    corr = [M[i] for i in active]

    # a tail is one product for both special columns (a free bank function at each), so its mask is chosen for both:
    # greedily, the mask that removes the most equations summed over the two columns' banks (with this column's singles)
    lives = []
    for cc in P:
        lvc = np.ones((30, nb), dtype=bool)
        for j in range(J):
            for b in range(brot - 1):
                if not inv[j * (brot - 1) + b]:
                    lvc[6 * j + b, dead[16 * np.arange(nb) + cc, J * k + j]] = False
        lives.append(lvc)

    def total_eq(masks):
        tot = 0
        for lvc in lives:
            for h in range(nb):
                lv = np.nonzero(lvc[:, h])[0]
                Mm = np.array([m[lv] for m in masks], dtype=np.uint8).T if masks else None
                tot += len(kernel_rows(Mm)) if masks else len(lv)
        return tot
    tails = []
    for _ in range(ntails):
        best = None
        for m in sorted({tuple(M[i]) for i in normal}):
            t = total_eq(corr + tails + [np.array(m, dtype=np.uint8)])
            if best is None or t < best[0]:
                best = (t, np.array(m, dtype=np.uint8))
        tails.append(best[1])
    bit = lambda v: sum(int(x) << i for i, x in enumerate(v))
    lines_out = [f'{k} {c} {nb} {len(normal)}', ' '.join(str(bit(M[i])) for i in normal)]
    neq = []
    for h in range(nb):
        lv = np.nonzero(live[:, h])[0]
        allc = corr + tails
        Mm = np.array([m[lv] for m in allc], dtype=np.uint8).T if allc else None
        nus = kernel_rows(Mm) if allc else [np.eye(len(lv), dtype=np.uint8)[i] for i in range(len(lv))]
        full = []
        for v in nus:
            w = np.zeros(30, dtype=np.uint8)
            w[lv] = v
            full.append(bit(w))
        neq.append(len(full))
        lines_out.append(f'{bit(y[:, h])} {bit(al[normal, h]):x} {bit(be[normal, h]):x} {len(full)} ' + ' '.join(map(str, full)))
    open(out, 'w').write('\n'.join(lines_out) + '\n')
    side = {'loader': k, 'column': c, 'column_index': ci, 'points': P, 'reference': l0, 'banks': nb,
            'products': len(plines), 'normal': normal, 'active': active, 'singles': singles,
            'tails': [[int(x) for x in m] for m in tails], 'dead_cells': int((~live).sum()), 'equations_per_bank': neq}
    json.dump(side, open(out.rsplit('.', 1)[0] + '.json', 'w'))
    print(f'loader {k} column {c} (reference {l0}): {nb} banks, {len(plines)} products ({len(singles)} singles, '
          f'{len(active)} serving here), {len(tails)} tails of ours, {int((~live).sum())} dead cells -> {out}')


if __name__ == '__main__':
    main()
