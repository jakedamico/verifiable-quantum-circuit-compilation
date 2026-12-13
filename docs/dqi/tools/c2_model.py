"""Lane dqi4, family C: the half-degree Euclid of the convert stage as words on every shot, and which
of them an inversion unit of the base inverts.

    c2_model.py <sig_dir> <model_dir> <bursts.tsv> <k0> <k1> [<k0> <k1> ...]

<model_dir> holds the syndromes a gen_dqi_tofsig --syndromes dump ran (jet_model.py make; e.g.
runs/dqi/map/w35 with sig35 in the dqi worktree). base_model.py gives the monic locator Lambda (B,
degree 35) on every shot. The kit's convert (kit-algebra.md 5.2) works on the square roots of B's
coefficients split by parity, B = E^2 + z O^2: O monic of degree 17, E of degree 17. The Euclid
runs on (O, R_1), R_1 = E mod O, then R_{j+1} = R_{j-1} mod R_j: with every degree drop equal to 1
(generic), 17 quotients q_j = q1_j x + q0_j and pivots a_j = lc(R_j). All of these depend on the
locator alone.

For every inversion unit in the ranges (a 15-Toffoli GF(64) block followed by a 36: the norm of a word
of K; or a 42 before it: the norm of an element of L), the space its norm's operands span on the
good shots is compared with the bit-planes of each word: pivots a_j, their inverses (the same span),
quotient coefficients q0_j, q1_j, products a_j a_{j+1}, and E_17 (the top reduction's scalar). A unit
is named when its space equals a word's span (with the constant).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from base_model import Model  # noqa: E402
from c2_units import read_bursts  # noqa: E402
from gf import kinv, kmul  # noqa: E402
from sigio import Span, load_tof, vec  # noqa: E402

SHOTS = 2048


def ksqrt(a):
    for _ in range(11):
        a = kmul(a, a)
    return a


def pdivmod(a, b):
    a = list(a)
    ib = kinv(b[-1])
    q = [0] * max(1, len(a) - len(b) + 1)
    for i in range(len(a) - len(b), -1, -1):
        c = kmul(a[i + len(b) - 1], ib)
        q[i] = c
        if c:
            for j, bj in enumerate(b):
                a[i + j] ^= kmul(c, bj)
    r = a[:len(b) - 1]
    while len(r) > 1 and r[-1] == 0:
        r.pop()
    return q, r


def euclid_words(m):
    """name -> array of 2,048 values (0 on bad or non-generic shots, which are marked in m.bad)."""
    lam_raw = m.polys[-1]
    words = {}
    good = np.nonzero(~m.bad)[0]

    def put(name, s, v):
        if name not in words:
            words[name] = np.zeros(SHOTS, dtype=np.uint16)
        words[name][s] = v

    for s in good:
        lead = int(lam_raw[-1][s])
        il = kinv(lead)
        B = [kmul(int(c[s]), il) for c in lam_raw]            # monic, B[35] = 1
        if len(B) != 36:
            m.bad[s] = True
            continue
        r = [ksqrt(c) for c in B]
        E, O = r[0::2], r[1::2]                               # 18 each; O[17] = 1
        put('E17', s, E[17])
        R1 = [E[i] ^ kmul(E[17], O[i]) for i in range(17)]
        seq = [O, R1]
        while len(seq[-1]) > 1 and seq[-1][-1] != 0:
            a, b = seq[-2], seq[-1]
            q, rem = pdivmod(a, b)
            if len(q) != 2:
                m.bad[s] = True
                break
            j = len(seq) - 1
            put(f'q1_{j}', s, q[1])
            put(f'q0_{j}', s, q[0])
            seq.append(rem)
            if len(seq) > 19:
                break
        for j, Rj in enumerate(seq):
            if Rj and Rj[-1]:
                put(f'a_{j}', s, Rj[-1])
        for j in range(1, len(seq) - 1):
            if seq[j] and seq[j + 1] and seq[j][-1] and seq[j + 1][-1]:
                put(f'a_{j}a_{j + 1}', s, kmul(seq[j][-1], seq[j + 1][-1]))
    return words


def plane_span(v, idx):
    s = Span()
    s.add((1 << len(idx)) - 1)  # the constant
    for b in range(12):
        bits = ((v[idx] >> b) & 1).astype(np.uint8)
        s.add(int.from_bytes(np.packbits(bits, bitorder='little').tobytes(), 'little'))
    return s


def project(x, idx):
    """A 2,048-shot vector (Python int) restricted to the shots idx, packed low first."""
    bits = np.array([(x >> int(s)) & 1 for s in idx], dtype=np.uint8)
    return int.from_bytes(np.packbits(bits, bitorder='little').tobytes(), 'little')


def main():
    sig, mdir, bpath = sys.argv[1], sys.argv[2], sys.argv[3]
    ranges = [(int(sys.argv[i]), int(sys.argv[i + 1])) for i in range(4, len(sys.argv), 2)]
    syn = np.fromfile(os.path.join(mdir, 'syndromes.bin'), dtype='<u2').reshape(70, SHOTS)
    m = Model(syn)
    words = euclid_words(m)
    idx = np.nonzero(~m.bad)[0]
    print(f'{len(idx)} good shots; {len(words)} words', file=sys.stderr)
    spans = {n: plane_span(v, idx) for n, v in words.items()}
    tof = load_tof(sig)
    bursts = read_bursts(bpath)
    for k0, k1 in ranges:
        bs = [b for b in bursts if k0 <= b[2] < k1]
        for j, b in enumerate(bs):
            if not (b[1] == 15 and j + 1 < len(bs) and bs[j + 1][1] == 36):
                continue
            src = bs[j - 1] if j > 0 and bs[j - 1][1] == 42 else b
            sp = Span()
            for i in range(src[0], src[0] + src[1]):
                sp.add(project(vec(tof[i]['a']), idx))
                sp.add(project(vec(tof[i]['b']), idx))
            dim = len(sp.rows)
            hits = []
            for n, ws in spans.items():
                if all(ws.reduce(v) == 0 for v in sp.rows.values()) and dim >= 12:
                    hits.append(n)
            kind = 'L-norm' if src is not b else 'K-norm'
            print(f'{b[2]:>12,} {kind} dim {dim:>2}: {", ".join(hits) if hits else "-"}')


if __name__ == '__main__':
    main()
