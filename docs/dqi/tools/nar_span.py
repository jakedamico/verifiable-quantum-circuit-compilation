"""Lane dqi4: linear dependencies among the live wires of a DQI circuit at a snapshot.

    nar_span.py <snap.bin> [--wires w1,w2,...]

A snapshot (gen_dqi_tofsig --snap) holds every wire's value on 2,048 shots. The live wires
(nonzero in some shot) and the constant 1 are reduced over GF(2): prints the rank, and for each
wire listed (default: every live wire) whether it is a combination of the others and the
constant (then it can be dropped and rebuilt by CX alone).
"""
import sys

import numpy as np

SHOTS = 2048


def load(path, nq=900):
    raw = np.fromfile(path, dtype='<u8').reshape(nq, SHOTS // 64)
    return raw


def rank_and_dependents(vecs):
    """vecs: list of (name, python int). Returns rank and, for each, whether it lies in the span of the others."""
    n = len(vecs)
    # Gaussian elimination with tracking of combinations (as python ints over the vector index).
    basis = {}  # pivot bit -> (vector, combo)
    dep = []
    for i, (name, v) in enumerate(vecs):
        combo = 1 << i
        while v:
            p = v.bit_length() - 1
            if p in basis:
                bv, bc = basis[p]
                v ^= bv
                combo ^= bc
            else:
                basis[p] = (v, combo)
                break
        if not v:
            dep.append(combo)  # a relation among the vectors
    return len(basis), dep


def main():
    path = sys.argv[1]
    raw = load(path)
    ints = [int.from_bytes(raw[q].tobytes(), 'little') for q in range(raw.shape[0])]
    live = [q for q in range(len(ints)) if ints[q]]
    vecs = [('one', (1 << SHOTS) - 1)] + [(f'q{q}', ints[q]) for q in live]
    r, rel = rank_and_dependents(vecs)
    print(f'{path}: {len(live)} live wires, rank with the constant {r} of {len(vecs)}; {len(rel)} relations')
    inrel = set()
    for c in rel:
        names = [vecs[i][0] for i in range(len(vecs)) if c >> i & 1]
        inrel.update(n for n in names if n != 'one')
        if len(names) <= 12:
            print('  relation:', ' + '.join(names))
        else:
            print(f'  relation over {len(names)} vectors')
    if '--wires' in sys.argv:
        ws = sys.argv[sys.argv.index('--wires') + 1].split(',')
        print('  listed wires in a relation:', [w for w in ws if f'q{w}' in inrel])


if __name__ == '__main__':
    main()
