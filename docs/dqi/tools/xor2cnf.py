#!/usr/bin/env python3
"""xor2cnf.py <in.cnf> <out.cnf>: turn cryptominisat's native XOR lines ('x1 2 -3 0') into plain
clauses for kissat or CaDiCaL, chaining long XORs through fresh variables (3 literals a link)."""
import sys


def main():
    convert(sys.argv[1], sys.argv[2])


def convert(src, dst):
    lines = open(src).read().split("\n")
    nv = int(lines[0].split()[2])
    out = []

    def xor3(lits):  # clauses for XOR(lits) = 1, len <= 3; a literal's sign flips parity
        n = len(lits)
        for mask in range(1 << n):
            # forbid assignments with even parity: assignment where literal i is false iff mask bit i
            if bin(mask).count("1") % 2 == n % 2:  # number of true literals even -> forbidden
                out.append(" ".join(str(-l if not (mask >> i & 1) else l) for i, l in enumerate(lits)) + " 0")

    for line in lines[1:]:
        if not line.strip():
            continue
        if not line.startswith("x"):
            out.append(line)
            continue
        lits = [int(t) for t in line[1:].split()[:-1]]
        # XOR of lits = 1 (cryptominisat's convention: the line's XOR is true)
        while len(lits) > 3:
            nv += 1
            a, b = lits[0], lits[1]
            # t = a XOR b  <=>  a XOR b XOR t = 0  <=> a XOR b XOR -t = 1
            xor3([a, b, -nv])
            lits = [nv] + lits[2:]
        xor3(lits)
    with open(dst, "w") as f:
        f.write(f"p cnf {nv} {len(out)}\n" + "\n".join(out) + "\n")


if __name__ == "__main__":
    main()
