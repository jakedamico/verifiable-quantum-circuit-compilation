#!/usr/bin/env python3
"""shape_proxy.py: a proxy word table for a shape's loader price (lane dfthcsos2; brief 4 step 2).

    shape_proxy.py <A> <out.npy> [--seed S] [--cols 75] [--brot 7]

A shape (R, B, C) reaches the loaders only through its address count A = 76 + R B (75 angle columns: 15 loaders
of 5 words at 7 bits). Until a fitted table of the shape exists, its loaders are priced on this proxy: uniformly random
7-bit words, with the wire property imposed (dfthcsos, inbox Dec 4 04:37: bit 6 xor bit 5 of a word equals its slot's
carrier, a product of two low address bits, slot 0 = l0 l1, 1 = l0 l2, 2 = l1 l2, 3 = l0 l3, 4 = l1 l3, the same in
every batch), so the 4|7 cache has its 5 free low products as on Flouro's table. No relations and no dead words: a
generic price. Calibrate against a real table at the same A before trusting it.
"""
import sys

import numpy as np

CARRIERS = [(0, 1), (0, 2), (1, 2), (0, 3), (1, 3)]


def main():
    A, out = int(sys.argv[1]), sys.argv[2]
    seed = int(sys.argv[sys.argv.index('--seed') + 1]) if '--seed' in sys.argv else 1
    cols = int(sys.argv[sys.argv.index('--cols') + 1]) if '--cols' in sys.argv else 75
    brot = int(sys.argv[sys.argv.index('--brot') + 1]) if '--brot' in sys.argv else 7
    rng = np.random.default_rng(seed)
    w = rng.integers(0, 1 << brot, size=(A, cols), dtype=np.int64)
    low = np.arange(A) & 15
    for c in range(cols):
        x, y = CARRIERS[c % 5]
        carrier = ((low >> x) & (low >> y) & 1).astype(np.int64)
        b5 = (w[:, c] >> (brot - 2)) & 1
        w[:, c] = (w[:, c] & ~(1 << (brot - 1))) | ((b5 ^ carrier) << (brot - 1))
    np.save(out, w)
    print(f'proxy table {out}: {A} addresses x {cols} words, {brot} bits, wire property imposed (seed {seed})')


if __name__ == '__main__':
    main()
