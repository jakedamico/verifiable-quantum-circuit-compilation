#!/usr/bin/env python3
"""Toffoli count of a forward higher-order block that adds a pair table into N_reg by
column compression, for any S and cube width: what the block would cost before anyone
writes it.

    .venv/bin/python -I docs/invsqrt/tools/hocount.py [--S 13,14,15,16] [--cube 0,4,6] [--off 0]

The block adds D(z) = K - sum_{pairs i<j, i+j<=S} (z_i xor z_j) 2^(13-i-j) + cube into the
20 wires of N_reg = 2P (position 0 empty, positions 1..19 hold P). Each pair term is an
XOR of two operand wires: read-only, no Toffoli to form it (CX conjugation). A negated
term is its complement plus a constant, and every constant is gathered into K (mod 2^20).
The cube's value is made non-negative by adding 8 z_1 (cube has the sign of z_1 when
it is not 0) and its bits are functions of z_1 .. z_c that cost ANDs; they are counted
as `cube_ands` (an estimate: the number of ones in the truth tables' algebraic normal
forms of degree >= 2, a loose upper bound on what a solver would find).

Columns run from -g (g = S - 13 guard columns below N's LSB; their sum bits are dropped,
which is the floor) up to 19. In column k the items are: the register bit (positions
1..19), the term bits, the cube bits and K's bits there, and the carries from column
k - 1. A column is reduced to one bit with full adders (3 -> 1 + a carry, one Toffoli)
and at most one half adder (2 -> 1 + a carry, one Toffoli); carries out of column 19 are
dropped, so column 19 costs nothing. A guard column is reduced the same way and its last
bit dropped. This is the counting of a Wallace-style compression; the record's 57 is a
different construction of a coarser table, for comparison.
"""
import itertools
import sys


def cube_table(c):
    """cube' = round(Pc^3/2^51) + 8 z1 for every pattern of z_1..z_c, as a dict."""
    out = {}
    for bits in itertools.product((0, 1), repeat=c):
        Pc = sum((1 - 2 * b) * 2 ** (18 - j) for j, b in enumerate(bits, start=1))
        v = round(Pc ** 3 / 2 ** 51)
        out[bits] = v + 8 * bits[0]
    return out


def anf_cost(table, c, nbits):
    """Sum over output bits of the number of ANF monomials of degree >= 2 (an AND count bound)."""
    cost = 0
    for b in range(nbits):
        f = {k: (v >> b) & 1 for k, v in table.items()}
        # Mobius transform
        coef = dict(f)
        keys = sorted(coef, key=lambda t: sum(t))
        for i in range(c):
            for k in keys:
                if k[i] == 1:
                    lo = k[:i] + (0,) + k[i + 1:]
                    coef[k] ^= coef[lo]
        cost += sum(1 for k, v in coef.items() if v and sum(k) >= 2)
    return cost


def count(S, c, off=0):
    g = max(S - 13, 0)
    lo, hi = -g, 19
    items = {k: 0 for k in range(lo, hi + 1)}
    for k in range(1, 20):
        items[k] += 1                                   # the register bit
    const = 2048 * (1 << g) + off * (1 << g)            # K in units of 2^-g
    nterms = 0
    for i in range(1, 20):
        for j in range(i + 1, 20):
            if i + j <= S:
                w = 13 - i - j                          # weight 2^w
                items[w] += 1
                const -= 1 << (w + g)                   # -t = (not t) - 1
                nterms += 1
    cube_ands = 0
    if c:
        tab = cube_table(c)
        nb = max(tab.values()).bit_length()
        cube_ands = anf_cost(tab, c, nb)
        for b in range(nb):
            items[b] += 1
        items[3] += 1                                   # 8 (1 - z1) ...
        const -= 8 * (1 << g)                           # ... minus 8
    const %= 1 << (20 + g)
    for k in range(lo, hi + 1):
        if (const >> (k + g)) & 1:
            items[k] += 1
    ops, carry = 0, 0
    for k in range(lo, hi + 1):
        h = items[k] + carry
        red = max(h - 1, 0)
        n = (red + 1) // 2                              # FAs and at most one HA
        if k < hi:
            ops += n
            carry = n
    return dict(S=S, cube=c, terms=nterms, guard=g, compress=ops, cube_ands=cube_ands, total=ops + cube_ands)


def main():
    args = sys.argv[1:]

    def opt(name, default):
        return args[args.index(name) + 1] if name in args else default
    Ss = [int(v) for v in opt("--S", "13,14,15,16").split(",")]
    cubes = [int(v) for v in opt("--cube", "0,4,6").split(",")]
    off = int(opt("--off", "0"))
    print("S\tcube digits\tpair terms\tguard columns\tcompression Toffolis\tcube ANDs (bound)\tforward total")
    for S in Ss:
        for c in cubes:
            r = count(S, c, off)
            print(f"{r['S']}\t{r['cube']}\t{r['terms']}\t{r['guard']}\t{r['compress']}\t{r['cube_ands']}\t{r['total']}")


if __name__ == "__main__":
    main()
