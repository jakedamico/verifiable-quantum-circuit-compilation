#!/usr/bin/env python3
"""gpj_decode.py: goodpjw2008's compact relation loaders, decoded as data (lane dfthcsos2; item 0, the point stage).

    gpj_decode.py <notebook.ipynb> <out.npz>

Our own reader of the format described by cell 5 of goodpjw2008's notebook 'QCC | Shorter Chemistry Loaders | LB
33.62285' (Apache-2.0; credits/dfthcsos/src-goodpjw2008-loaders.md; the notebook is read as text, nothing of it runs).
The loaders follow maoxin123's layout. A loader of batch k XORs into the 30 written bits (bits 0 to 5 of the five
slots) of every address a (bank a >> 4, 77 banks; low a & 15)
    T_o(a) = sum over products i with M[i, o] of (U_i . f(a)) (V_i . f(a))  +  R_o . f(a)
over 99 features f: 1; the 11 address bits; 5 low products (QUADS, held by the wires); 68 cached bank ANDs (each
row of `ands` XORs at most 3 earlier generators on each side; generators start with the 7 bank bits); 6 low ANDs
(LOW_ANDS); 8 mixed features [LOW == col] * B_g(bank), the first 4 on cols[0], the last 4 on cols[1].
Writes, per loader k: F_k (99 x 1219 features), U_k, V_k (nP x 99), M_k (nP x 30), R_k (30 x 99), cols_k, B_k (8 x
77), and T_k (30 x 1219, the loader's written bits). Only the relation loaders stored as products (KS) are decoded.
"""
import base64
import hashlib
import json
import sys

import numpy as np

NV = 1219
ADDR = np.arange(NV)
BANK, LOW = ADDR >> 4, ADDR & 15
LOW_ANDS = [((2,), 3), ((0, 1), 2), ((0, 1), 3), ((0, 2), 3), ((1, 2), 3), ((0, 1, 2), 3)]
QUADS = [(0, 1), (0, 2), (1, 2), (0, 3), (1, 3)]
BLOB_SHA = '112333d2d868d360876d9c31367cbccb61bf6926f7267849b760ee9f3923fa98'
KS = [[2, 131, 0, 5, 13], [3, 130, 0, 7, 3], [4, 130, 0, 3, 7], [6, 131, 0, 4, 11], [8, 123, 0, 11, 4],
      [9, 130, 0, 13, 7], [10, 130, 0, 7, 6], [12, 127, 0, 6, 8], [13, 124, 0, 11, 3], [14, 123, 0, 6, 9]]


def pack_text(nb_path):
    nb = json.load(open(nb_path))
    src = ''.join(nb['cells'][5]['source'])
    i = src.index("PACK = r'''") + len("PACK = r'''")
    j = src.index("'''", i)
    return src[i:j]


def features(ands, B, cols):
    F = np.zeros((99, NV), dtype=np.uint8)
    F[0] = 1
    for i in range(11):
        F[1 + i] = (ADDR >> i) & 1
    for j, (x, y) in enumerate(QUADS):
        F[12 + j] = (LOW >> x) & (LOW >> y) & 1
    gens = [np.array([(x >> i) & 1 for x in range(77)], dtype=np.uint8) for i in range(7)]
    for n, row in enumerate(ands):
        u = np.zeros(77, dtype=np.uint8)
        v = np.zeros(77, dtype=np.uint8)
        for i in row[:3]:
            if i < 255:
                u ^= gens[i]
        for i in row[3:]:
            if i < 255:
                v ^= gens[i]
        gens.append(u & v)
        F[17 + n] = (u & v)[BANK]
    lb = [(LOW >> i) & 1 for i in range(4)]
    for n, (s, t) in enumerate(LOW_ANDS):
        u = np.ones(NV, dtype=np.int64)
        for x in s:
            u &= lb[x]
        F[85 + n] = u & lb[t]
    for g in range(8):
        F[91 + g] = (LOW == cols[0 if g < 4 else 1]) & B[g][BANK]
    return F


def main():
    nb_path, out = sys.argv[1], sys.argv[2]
    blob = base64.b85decode(pack_text(nb_path).replace('\n', ''))
    assert hashlib.sha256(blob).hexdigest() == BLOB_SHA, 'compact data differs from the notebook\'s'
    pos = 0

    def take(shape):
        nonlocal pos
        n = int(np.prod(shape))
        a = np.frombuffer(blob[pos:pos + n], np.uint8).reshape(shape)
        pos += n
        return a
    res = {}
    for k, nP, early, c1, c2 in KS:
        assert early == 0
        nf, nm = 99, 8
        ands = take((68, 6))
        B = np.unpackbits(take((nm, 10)), axis=1)[:, :77]
        U = np.unpackbits(take((nP, 13)), axis=1)[:, :nf]
        V = np.unpackbits(take((nP, 13)), axis=1)[:, :nf]
        M = np.unpackbits(take((nP, 4)), axis=1)[:, :30]
        R = np.unpackbits(take((30, 13)), axis=1)[:, :nf]
        F = features(ands, B, (c1, c2))
        u = (U.astype(np.int64) @ F) & 1
        v = (V.astype(np.int64) @ F) & 1
        T = ((M.T.astype(np.int64) @ (u & v)) & 1) ^ ((R.astype(np.int64) @ F) & 1)
        res.update({f'F_{k}': F, f'U_{k}': U, f'V_{k}': V, f'M_{k}': M, f'R_{k}': R, f'B_{k}': B,
                    f'cols_{k}': np.array([c1, c2]), f'T_{k}': T.astype(np.uint8), f'ands_{k}': ands})
        print(f'loader {k}: {nP} products, special columns {c1} and {c2}, {82 + nP} Toffolis')
    np.savez_compressed(out, **res)
    print(f'decoded {len(KS)} loaders from {pos:,} bytes -> {out}')


if __name__ == '__main__':
    main()
