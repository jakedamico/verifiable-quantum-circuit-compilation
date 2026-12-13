#!/usr/bin/env python3
"""c4_check.py <words.npy>: does a 68-AND cache set V exist for each loader (lane dfthcsos2; the idea is ThemBones', credited to Syed Asad Ali)?

Does a 68-AND cache set V exist for loader k? V: a set of banks (of 77, bank 76 the partial one)
with |V| even, XOR of indices 0, 76 in V, and for every written bit f of the loader: sum over V of
f(l, h) the same for l = 0, 1, 2 (the low points bank 76 holds; the others are set through the cells
past the table). Linear over GF(2) in the indicator of V: prints the solution space's dimension."""
import sys
import numpy as np
words = np.load(sys.argv[1]); J, brot = 5, 7
A, N = words.shape; NB = (A + 15) // 16; K = N // J
def solve_dim(rows, nvar, fixed_one):
    # rows: list of (int mask over nvar, rhs); plus variable fixed_one = 1. returns dim of solutions or -1
    piv = {}
    for m, b in rows + [(1 << fixed_one, 1)]:
        while m:
            p = m.bit_length() - 1
            if p in piv:
                pm, pb = piv[p]; m ^= pm; b ^= pb
            else:
                piv[p] = (m, b); break
        else:
            if b: return -1
    return nvar - len(piv)
for k in range(1, K):
    cur = words[:, k * J:(k + 1) * J]; prev = words[:, (k - 1) * J:k * J]
    x = cur ^ prev
    rows = []
    rows.append(((1 << NB) - 1, 0))                       # |V| even
    for i in range(7):                                    # XOR of indices 0
        rows.append((sum(1 << h for h in range(NB) if (h >> i) & 1), 0))
    for j in range(J):
        for b in range(brot - 1):
            f = (x[:, j] >> b) & 1
            def val(l, h):
                a = 16 * h + l
                return int(f[a]) if a < A else 0
            for l in (1, 2):
                m = sum(1 << h for h in range(NB) if val(l, h) ^ val(0, h))
                rows.append((m, 0))
    print(f'loader {k:2d}: solutions for V: dimension {solve_dim(rows, NB, NB - 1)}')
