#!/usr/bin/env python3
"""Tables for a rebuilt higher-order block (HO), with the two properties a circuit needs
that the score does not see: the carry into the operand bits parked on N's lowest wire,
and 2P + C injective on the patterns that occur.

    .venv/bin/python -I docs/invsqrt/tools/hodesign.py grid  <reach.npy> [--S 13,14,15] [--cube 0,3,4,5]
    .venv/bin/python -I docs/invsqrt/tools/hodesign.py write <reach.npy> <out.npy> --S 14 --cube 4 --off 0 [--park] [--xor-sign]

<reach.npy> is hoscore.py's --patterns output (the 2^19 sign patterns of DIV2 that occur).

The block computes N_reg = 2P + D on 20 wires, D(z) a function of the top signs:

    v(z) = 2048 - sum over pairs i < j, i + j <= S of (z_i xor z_j) 2^(13 - i - j)
                - (the mean of the pairs left out)  + cube(z_1 .. z_c) + off

  cube = Pc^3 / 2^51 with Pc the top c signed digits of P (0 for c = 0). The pair sum is
  exact to 2^(13 - S); the cube is taken at the same precision (rounded).
  Without --park:  D = floor(v + 1/2), the table the model lane scores.
  With --park:     D = 2 floor(v/2 + 1/2) (even), added to 2P's low 11 bits (positions 0..10),
                   and c = the carry out of that add into position 11 is written on position 0,
                   so N_reg = 2P + D + c. The operands z_1 .. z_9 sit at positions 11..19 and
                   change only by that carry: the undo reads it from position 0 and has its
                   operands back with one decrement (lane-invsqrt.md, Dec 3).
  --xor-sign       position 0 also gets z_1 (the record's margin CX q26 q24).

grid: for each (S, cube, park, xor-sign, off): the error C - ideal on the patterns that
occur (ideal = P^2/2^25 + P^3/2^51), whether 0 <= D < 2^11 there (the add must not borrow
from or carry past position 11 by more than the parked bit), and whether 2P + C is
injective there (else no undo can exist). write: one table as .npy for hoscore.py.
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


def table(z, P, S, cube_digits, off, park, xor_sign):
    g = max(S - 13, 0)                                  # guard bits below N's LSB
    A = np.zeros(len(P), dtype=np.int64)                # pair sum in units of 2^-g
    left_out = 0.0
    for i in range(1, 20):
        for j in range(i + 1, 20):
            if i + j <= S:
                A += (z[i] ^ z[j]) << (13 + g - i - j)
            else:
                left_out += 0.5 * 2.0 ** (13 - i - j)
    v = 2048.0 - A / float(1 << g) - left_out + off
    if cube_digits:
        Pc = np.zeros(len(P), dtype=np.float64)
        for j in range(1, cube_digits + 1):
            Pc += (1 - 2 * z[j]) * 2.0 ** (18 - j)
        v = v + np.floor(Pc ** 3 / 2.0 ** 51 * (1 << g) + 0.5) / (1 << g)
    if not park:
        D = np.floor(v + 0.5).astype(np.int64)
        C = D.copy()
        if xor_sign:
            C = C ^ z[1]
        return C, D, None
    D = 2 * np.floor(v / 2 + 0.5).astype(np.int64)
    low = (2 * P) & 0x7FF
    c = ((low + D) >> 11) & 1
    C = D + (c ^ (z[1] if xor_sign else 0))
    return C, D, c


def check(z, P, reach, C, D):
    ideal = P.astype(np.float64) ** 2 / 2.0 ** 25 + P.astype(np.float64) ** 3 / 2.0 ** 51
    e = (C - ideal)[reach]
    Dr = D[reach]
    in_range = bool((Dr >= 0).all() and (Dr < 2048).all())
    N = (2 * P + C)[reach]
    injective = len(np.unique(N)) == len(N)
    collisions = len(N) - len(np.unique(N))
    return e, in_range, injective, collisions, int(Dr.min()), int(Dr.max())


def main():
    mode, reach_path = sys.argv[1], sys.argv[2]
    args = sys.argv[3:]

    def opt(name, default):
        return args[args.index(name) + 1] if name in args else default
    reach = np.load(reach_path)
    z, P = signs_and_P()
    if mode == "grid":
        Ss = [int(v) for v in opt("--S", "13,14,15").split(",")]
        cubes = [int(v) for v in opt("--cube", "0,3,4,5").split(",")]
        offs = [float(v) for v in opt("--offs", "-2,-1,0,1,2").split(",")]
        print("S\tcube\tpark\txor\toff\tC - ideal: min\tmax\trms\tD range\tD fits 11 bits\tinjective (collisions)")
        for S in Ss:
            for cd in cubes:
                for park in (False, True):
                    for xs in (False, True):
                        for off in offs:
                            C, D, _ = table(z, P, S, cd, off, park, xs)
                            e, ok, inj, col, dmin, dmax = check(z, P, reach, C, D)
                            print(f"{S}\t{cd}\t{int(park)}\t{int(xs)}\t{off:+.1f}\t{e.min():+.2f}\t{e.max():+.2f}\t"
                                  f"{np.sqrt((e * e).mean()):.3f}\t[{dmin}, {dmax}]\t{ok}\t{inj} ({col})", flush=True)
        return
    if mode == "write":
        out = args[0]
        S, cd, off = int(opt("--S", "13")), int(opt("--cube", "4")), float(opt("--off", "0"))
        park, xs = "--park" in args, "--xor-sign" in args
        C, D, _ = table(z, P, S, cd, off, park, xs)
        e, ok, inj, col, dmin, dmax = check(z, P, reach, C, D)
        np.save(out, C)
        print(f"wrote {out}: S {S}, cube {cd}, off {off:+g}, park {park}, xor-sign {xs}; C - ideal in "
              f"[{e.min():+.2f}, {e.max():+.2f}], D in [{dmin}, {dmax}] (fits: {ok}), injective: {inj} ({col} collisions)")
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
