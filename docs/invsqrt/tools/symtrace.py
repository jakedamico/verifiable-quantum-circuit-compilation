#!/usr/bin/env python3
"""What each Toffoli of an instruction range computes, in symbols.

    .venv/bin/python -I docs/invsqrt/tools/symtrace.py <scan-prefix> <first> <end> [--names q5=z10,q6=z9,...]

Walks instructions first .. end-1 of a scanned circuit (only the instruction list of the
scan is used). Every wire is held as an XOR of symbols: at the start wire qN is the
symbol qN (or the name given for it with --names); X adds the constant 1; CX and SWAP
are linear; a CCX onto a wire adds a new symbol gK, the AND of its two controls as they
stand. A measurement (HMR) clears its wire. Z, CZ and their conditional forms change no
value and are skipped. A conditional X, CX, Toffoli or measurement is reported and
stops the trace: the forward stages do not have them.

Prints one line per Toffoli: gK = (first control) & (second control), and the wire it is
added to with what that wire holds afterwards; then every wire that changed over the
range, as its final XOR. With that listing an adder shows as its carries (g = (a + c) &
(b + c), then g + c) and a product as an AND of two plain inputs.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scanlib import Scan  # noqa: E402


def fmt(s):
    if not s:
        return "0"
    def key(t):
        return (t != "1", t[0] != "g", len(t), t)
    return " + ".join(sorted(s, key=key))


def main():
    sc = Scan(sys.argv[1])
    a, b = int(sys.argv[2]), int(sys.argv[3])
    names = {}
    if "--names" in sys.argv:
        for item in sys.argv[sys.argv.index("--names") + 1].split(","):
            w, n = item.split("=")
            names[int(w[1:])] = n
    wire = {q: frozenset([names.get(q, f"q{q}")]) for q in range(sc.nq)}
    start = dict(wire)
    ng = 0
    defs = {}
    for op in sc.ops[a:b]:
        n = op["name"]
        q = op["q"]
        if n in ("Z", "CZ", "CCZ", "NEG", "Z_IF", "CZ_IF", "CCZ_IF", "NEG_IF", "Z_POW", "Z_POW_IF", "INFO_TAG",
                 "PUSH_CONDITION", "POP_CONDITION", "BIT_INVERT", "BIT_INVERT_IF", "BIT_STORE0", "BIT_STORE1"):
            continue
        if n == "X":
            wire[q[0]] = wire[q[0]] ^ frozenset(["1"])
        elif n == "CX":
            wire[q[1]] = wire[q[1]] ^ wire[q[0]]
        elif n == "SWAP":
            wire[q[0]], wire[q[1]] = wire[q[1]], wire[q[0]]
        elif n == "CCX":
            ng += 1
            g = f"g{ng}"
            defs[g] = (wire[q[0]], wire[q[1]])
            wire[q[2]] = wire[q[2]] ^ frozenset([g])
            print(f"{op['i']}\t{g} = ({fmt(wire[q[0]])}) & ({fmt(wire[q[1]])})\t-> q{q[2]} = {fmt(wire[q[2]])}")
        elif n == "HMR":
            print(f"{op['i']}\tmeasure q{q[0]} holding {fmt(wire[q[0]])}")
            wire[q[0]] = frozenset()
        else:
            print(f"{op['i']}\t{n} {q}: not traced; stopping")
            break
    print("# wires changed over the range:")
    for qn in range(sc.nq):
        if wire[qn] != start[qn]:
            print(f"q{qn}\t{fmt(wire[qn])}")


if __name__ == "__main__":
    main()
