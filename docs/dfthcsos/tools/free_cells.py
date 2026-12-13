#!/usr/bin/env python3
"""free_cells.py <words.npy> <dead.npy>: the free cells of every loader under a dead map (lane dfthcsos2).

Free cells of loader k under a dead map: a written bit (slot j, bit b) at address a is free when the
word k*J+j is dead at a and the bit takes part in no relation of loader k or loader k+1 (in the 4|7 or
the 3|8 view; a bit takes part in a relation when removing it leaves the rank of the batch's mixed
parts, modulo the wires, unchanged)."""
import sys
import numpy as np
words = np.load(sys.argv[1]); dead = np.load(sys.argv[2]).astype(bool)
J, brot = 5, 7
A, N = words.shape; K = N // J
def bits_of(k):
    cur = words[:, k * J:(k + 1) * J]; prev = words[:, (k - 1) * J:k * J] if k else np.zeros_like(cur)
    x = cur ^ prev
    return [((x[:, j] >> b) & 1).astype(np.uint8) for j in range(J) for b in range(brot - 1)], \
           [(((prev[:, j] >> (brot - 2)) ^ (prev[:, j] >> (brot - 1))) & 1).astype(np.uint8) for j in range(J)] if k else []
def mixed(f, low):
    L = 1 << low; NBk = A // L
    g = f[:NBk * L].reshape(NBk, L)
    m = g[1:, 1:] ^ g[1:, [0]] ^ g[[0], 1:] ^ g[0, 0]
    return int(''.join('1' if v else '0' for v in m.reshape(-1)), 2)
def rank(vs):
    b = {}
    for v in vs:
        while v:
            hb = v.bit_length() - 1
            if hb in b: v ^= b[hb]
            else: b[hb] = v; break
    return len(b)
def involved(k):
    bits, wires = bits_of(k)
    inv = set()
    for low in (4, 3):
        ms = [mixed(f, low) for f in bits]; ws = [mixed(w, low) for w in wires]
        full = rank(ms + ws)
        for i in range(len(ms)):
            if rank(ms[:i] + ms[i + 1:] + ws) == full: inv.add(i)
    return inv, len(bits) - (rank([mixed(f, 4) for f in bits] + [mixed(w, 4) for w in wires]) - rank([mixed(w, 4) for w in wires]))
for k in range(1, K):
    inv_k, rel_k = involved(k)
    inv_n, _ = involved(k + 1) if k + 1 < K else (set(), 0)
    free = 0; deadc = 0
    for j in range(J):
        d = dead[:, k * J + j]
        deadc += int(d.sum())
        for b in range(brot - 1):
            i = j * (brot - 1) + b
            if i in inv_k or i in inv_n: continue
            free += int(d.sum())
    print(f'loader {k:2d}: relations (4|7) {rel_k:2d}, bits in a relation: this loader {len(inv_k):2d}, next {len(inv_n):2d}; dead cells {deadc:4d}, free bits {free:5d}')
