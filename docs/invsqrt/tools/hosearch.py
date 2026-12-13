#!/usr/bin/env python3
"""Search on paper for a higher-order table cheaper than the record's block: pair terms
dropped one at a time from pairs to S, keeping 2P + C injective on the patterns that
occur, with the forward compression cost counted as hocount.py counts it.

    ./q -n 1 -m 2 -- .venv/bin/python -I docs/invsqrt/tools/hosearch.py <reach.npy> [--S 14] [--cube 4]
                                                                       [--steps 25] [--cube-ands 6]

A table here is: 2048 - sum over the kept pairs of (z_i xor z_j) 2^(13-i-j) - the mean of
the dropped pairs + the rounded cube of the top c digits + an offset, floored at N's LSB.
Each step drops the kept pair whose removal leaves the smallest worst error (|C - ideal|
on the patterns that occur, best offset of -2..+2 in quarter steps) among the removals
that keep 2P + C injective. Printed per step: the pairs kept, the forward Toffolis
(compression + `--cube-ands` for the cube's bits), the error range and rms, and the
pair dropped. The record's block: 57 Toffolis forward, error [-4.55, +4.31], rms 0.91.
A line that is cheaper than 57 at no larger error is a candidate for hoscore.py; nothing
here is a circuit.
"""
import sys

import numpy as np


def signs_and_P():
    idx = np.arange(1 << 19, dtype=np.int64)
    z = {j: (idx >> (j - 1)) & 1 for j in range(1, 20)}
    P = -(z[1] << 18)
    for j in range(2, 20):
        P = P + ((1 - z[j]) << (19 - j))
    return z, P


def compress_cost(weights, guard, cube_bits, const_units):
    """Toffolis of a Wallace compression into N_reg for terms at the given weights."""
    lo, hi = -guard, 19
    items = {k: 0 for k in range(lo, hi + 1)}
    for k in range(1, 20):
        items[k] += 1
    for w in weights:
        items[w] += 1
    for b in range(cube_bits):
        items[b] += 1
    const = const_units % (1 << (20 + guard))
    for k in range(lo, hi + 1):
        if (const >> (k + guard)) & 1:
            items[k] += 1
    ops, carry = 0, 0
    for k in range(lo, hi + 1):
        n = (max(items[k] + carry - 1, 0) + 1) // 2
        if k < hi:
            ops += n
            carry = n
    return ops


def main():
    args = sys.argv[1:]
    reach = np.load(args[0])

    def opt(name, default):
        return args[args.index(name) + 1] if name in args else default
    S, cd = int(opt("--S", "14")), int(opt("--cube", "4"))
    steps, cube_ands = int(opt("--steps", "25")), int(opt("--cube-ands", "6"))
    z, P = signs_and_P()
    Pr = P[reach]
    zr = {j: z[j][reach] for j in z}
    ideal = Pr.astype(np.float64) ** 2 / 2.0 ** 25 + Pr.astype(np.float64) ** 3 / 2.0 ** 51
    g = max(S - 13, 0)
    pairs = [(i, j) for i in range(1, 20) for j in range(i + 1, 20) if i + j <= S]
    term = {p: (zr[p[0]] ^ zr[p[1]]).astype(np.float64) * 2.0 ** (13 - p[0] - p[1]) for p in pairs}
    mean = {p: 0.5 * 2.0 ** (13 - p[0] - p[1]) for p in pairs}
    left_out_beyond = sum(0.5 * 2.0 ** (13 - i - j) for i in range(1, 20) for j in range(i + 1, 20) if i + j > S)
    cube = np.zeros(len(Pr))
    cube_bits = 0
    if cd:
        Pc = np.zeros(len(Pr))
        for j in range(1, cd + 1):
            Pc += (1 - 2 * zr[j]) * 2.0 ** (18 - j)
        cube = np.floor(Pc ** 3 / 2.0 ** 51 * (1 << g) + 0.5) / (1 << g)
        cube_bits = 5                                   # cube' in [0, 8] on 4 wires, and 8 (1 - z1)
    offs = [k / 4 for k in range(-8, 9)]

    def evaluate(kept):
        base = 2048.0 - sum(term[p] for p in kept) - sum(mean[p] for p in pairs if p not in kept) - left_out_beyond + cube
        best = None
        for off in offs:
            C = np.floor(base + off + 0.5)
            e = C - ideal
            worst = max(-e.min(), e.max())
            if best is None or worst < best[0]:
                best = (worst, off, C, e)
        worst, off, C, e = best
        N = 2 * Pr + C.astype(np.int64)
        inj = len(np.unique(N)) == len(N)
        const = int(round((2048 - sum(2.0 ** (13 - a - b) for a, b in kept) - 8 + off) * (1 << g)))
        cost = compress_cost([13 - a - b for a, b in kept], g, cube_bits, const) + (cube_ands if cd else 0)
        return worst, off, e, inj, cost

    kept = list(pairs)
    worst, off, e, inj, cost = evaluate(kept)
    print(f"start: pairs to {S}, cube {cd}: {len(kept)} pairs, forward {cost}, error [{e.min():+.2f}, {e.max():+.2f}] "
          f"rms {np.sqrt((e * e).mean()):.3f}, offset {off:+.2f}, injective {inj}", flush=True)
    print("step\tpairs\tforward\terror min\tmax\trms\toffset\tdropped")
    for step in range(1, steps + 1):
        best = None
        for p in kept:
            trial = [q for q in kept if q != p]
            w2, o2, e2, inj2, c2 = evaluate(trial)
            if not inj2:
                continue
            if best is None or w2 < best[0]:
                best = (w2, o2, e2, c2, p)
        if best is None:
            print("no removal keeps the table injective")
            break
        w2, o2, e2, c2, p = best
        kept.remove(p)
        print(f"{step}\t{len(kept)}\t{c2}\t{e2.min():+.2f}\t{e2.max():+.2f}\t{np.sqrt((e2 * e2).mean()):.3f}\t{o2:+.2f}\t{p}",
              flush=True)


if __name__ == "__main__":
    main()
