#!/usr/bin/env python3
"""dead_words.py <words.npy> <submission.npz> [brot] [out.npy]: the dead words of a word table (lane dfthcsos2).

Dead words of a word table: the angle at tree edge (parent, child) of a row does nothing when the
parent's amplitude is exactly zero there (the child is still zero). Exact zeros: cos = 0 at theta/pi =
+-1/2, sin = 0 at theta/pi in {0, +-1}; words are theta/pi * 2^(brot-1) (signed, two's complement)."""
import sys
import numpy as np
words = np.load(sys.argv[1]); tree = np.load(sys.argv[2])['tree_edges']; brot = int(sys.argv[3]) if len(sys.argv) > 3 else 7
A, E = words.shape
half = 1 << (brot - 1)
w = words.astype(np.int64)
w = np.where(w >= half, w - 2 * half, w)          # signed
dead = np.zeros((A, E), dtype=bool)
for a in range(A):
    nz = np.zeros(E + 1, dtype=bool); nz[0] = True
    for e, (p, c) in enumerate(tree):
        if not nz[p]:
            dead[a, e] = True          # both zero: the rotation does nothing
            continue
        t = w[a, e] / half             # theta / pi
        cos0 = abs(abs(t) - 0.5) < 1e-12
        sin0 = abs(t) < 1e-12 or abs(abs(t) - 1.0) < 1e-12
        nz[c] = not sin0
        nz[p] = not cos0
print('dead words', int(dead.sum()), 'of', A * E, '; rows with any', int(dead.any(axis=1).sum()), '; per column (first 15):', dead.sum(axis=0)[:15].tolist())
np.save(sys.argv[4], dead) if len(sys.argv) > 4 else None
