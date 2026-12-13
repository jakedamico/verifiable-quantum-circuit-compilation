#!/usr/bin/env python3
"""Floors for B1 invsqrt, computed over the whole domain (x = 1 .. 3,133,452).

    .venv/bin/python -I docs/invsqrt/tools/floors.py

Prints: the information in x; the counting bound on rotations; the rotation charge at
the largest margin any circuit can have; for a positional phase word (bit j gets angle
2^-j turn, weights 2^-1..2^-3 free) the largest margin an ideally rounded word of
length L can have and the charge that follows; the break-even table for fewer qubits.
Units as the official verifier: 2^-64 turn, target = round(2^64/sqrt(x)),
tol = floor(2^40/sqrt(x)).
"""
import math

import numpy as np

MAX_X = 3133452
T_PER_TOF = 4


def t_rot(eps):
    return 0.56 * math.log2(1 / eps) + 5.3


def charge(n_rot, margin_turn):
    eps = math.pi * margin_turn / n_rot
    return n_rot * t_rot(eps) / T_PER_TOF, eps


def main():
    xs = np.arange(1, MAX_X + 1, dtype=np.uint64)
    r = np.array([math.isqrt((1 << 130) // int(x)) for x in xs.tolist()], dtype=object)
    target = np.array([int((v + 1) >> 1) & ((1 << 64) - 1) for v in r], dtype=np.uint64)
    tol = np.array([min(int(v) >> 25, 1 << 63) for v in r], dtype=np.uint64)
    print(f"information in x: log2({MAX_X}) = {math.log2(MAX_X):.3f} bits")
    # are the tolerance intervals disjoint mod 1?  sort by target, compare neighbours
    order = np.argsort(target)
    t = target[order].astype(object)
    tl = tol[order].astype(object)
    gaps = [(int(t[i + 1]) - int(tl[i + 1])) - (int(t[i]) + int(tl[i])) for i in range(len(t) - 1)]
    wrap = (int(t[0]) + (1 << 64) - int(tl[0])) - (int(t[-1]) + int(tl[-1]))
    print(f"tolerance intervals disjoint mod 1: {min(min(gaps), wrap) > 0} (smallest gap {min(min(gaps), wrap) / 2**64:.3e} turn)")
    m = 0
    while 8 * 2 ** m < MAX_X:
        m += 1
    print(f"counting bound: 8 * 2^m >= {MAX_X} needs m >= {m} rotations (8 * 2^{m-1} = {8 * 2 ** (m - 1)})")
    tol_min = int(tol.min()) / 2 ** 64
    c, eps = charge(m, tol_min)
    print(f"largest margin any circuit can have: tol(max_x) = {tol_min:.4e} turn; {m} rotations then cost {c:.2f} Toffoli-equivalents (eps {eps:.3e})")
    print(f"cost floor for any circuit: 22 qubits x {c:.2f} = {22 * c:.0f}")
    # positional word of length L: the word is the target rounded to a multiple of 2^-L turn
    print("positional word, ideal rounding to 2^-L turn (weights 2^-1..2^-3 are Clifford/T, so L-3 rotations):")
    print("L\trotations\tbest margin (turn)\tworst x\tcharge (Toffoli-eq)\tT each")
    tg = target.astype(object)
    for L in range(33, 40):
        step = 1 << (64 - L)
        tt = target.astype(np.uint64)
        low = tt & np.uint64(step - 1)
        err = np.minimum(low, np.uint64(step) - low)          # distance to the nearest multiple of 2^-L
        margin = tol.astype(np.int64) - err.astype(np.int64)
        i = int(np.argmin(margin))
        mm = int(margin[i])
        if mm <= 0:
            print(f"{L}\t{L - 3}\tinfeasible at x = {i + 1}")
            continue
        c, eps = charge(L - 3, mm / 2 ** 64)
        print(f"{L}\t{L - 3}\t{mm / 2**64:.4e}\t{i + 1}\t{c:.2f}\t{t_rot(eps):.3f}")
    # the record
    rec_m = 58803256 / 2 ** 64
    c, eps = charge(33, rec_m)
    print(f"record 19ac00a3: margin {rec_m:.4e} turn, 33 rotations: charge {c:.2f}, eps {eps:.4e}, T each {t_rot(eps):.4f}")
    C = 1670.2038
    print("break-even for fewer qubits against Q 36 x C 1670.20 = %.1f:" % (36 * C))
    for q in range(35, 29, -1):
        print(f"  Q {q}: C <= {36 * C / q:.1f} (+{36 * C / q - C:.1f})")
    print(f"one qubit = C/Q = {C / 36:.2f} Toffoli-equivalents; one Toffoli = {100 / C:.4f}% of cost; one rotation = {28.5868 / 4:.3f} Toffoli-eq = {100 * 28.5868 / 4 / C:.3f}%")
    print(f"doubling the margin saves 33 x 0.56 / 4 = {33 * 0.56 / 4:.2f} Toffoli-eq")


if __name__ == "__main__":
    main()
