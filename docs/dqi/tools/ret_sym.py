#!/usr/bin/env python3
"""Values of a DQI netlist range as quadratic forms of the range's entry wires.

    build/clang-release/gen_dqi_dump <kmb> <k0> <count> --quantum | \
        .venv/bin/python docs/dqi/tools/ret_sym.py <k0> <values.tsv> [--out forms.json]

Runs the instructions from k0 symbolically. Every wire holds an affine form of the entry values
(the wires' contents just before k0; a bit mask over wires plus a constant) and a set of AND
terms; an AND term is the product of two affine forms of the entry values. X, CX, SWAP, CCX act
on these exactly; CZ, CCZ and Z change no value; HMR, R and M leave the wire zero (a new value).
A CCX whose control already carries AND terms makes a nested term, reported as such (the forms
then stop being quadratic). A classically conditioned phase is skipped like any phase; any other classically conditioned instruction stops the run with an error:
use ranges without them (convert's tail has none).

<values.tsv>: lines "id wire k": the value made on <wire> by instruction k (gen_dqi_nar_life's
born and wire0). Prints, for each, the number of entry wires in its linear part, the number of
AND terms, and whether any is nested; --out writes the forms (wire masks as lists).
"""
import json
import re
import sys

LINE = re.compile(r"^(\d+)\s+(\S+)\s+(.*?)(?:\s+if\s+(!?b\d+))?$")


def main():
    k0 = int(sys.argv[1])
    want = {}
    for line in open(sys.argv[2]):
        if line.strip():
            vid, wire, k = line.split()
            want.setdefault(int(k), []).append((int(vid), int(wire)))
    out_path = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
    last = max(want)
    lin = {}            # wire -> int mask over entry wires (bit q = entry value of wire q); bit 1000 = constant
    ands = {}           # wire -> frozenset of term ids
    terms = []          # id -> (formA, formB, nested)
    CONST = 1 << 1000

    def get(w):
        if w not in lin:
            lin[w] = 1 << w
            ands[w] = frozenset()
        return lin[w], ands[w]

    results = {}
    for raw in sys.stdin:
        m = LINE.match(raw.strip())
        if not m:
            continue
        k = int(m.group(1))
        if k < k0:
            continue
        if k > last:
            break
        op, rest, cond = m.group(2), m.group(3), m.group(4)
        if op.replace("_IF", "") in ("CZ", "CCZ", "Z"):
            continue                      # phases, under a condition or not, change no value
        if cond is not None or op.endswith("_IF"):
            raise SystemExit(f"classically conditioned instruction at {k}: {raw.strip()}")
        qs = [int(x) for x in re.findall(r"q(\d+)", rest)]
        if op == "X":
            f, a = get(qs[0])
            lin[qs[0]] = f ^ CONST
        elif op == "CX":
            c, t = qs
            fc, ac = get(c)
            ft, at = get(t)
            lin[t], ands[t] = ft ^ fc, at ^ ac
        elif op == "SWAP":
            a_, b_ = qs
            get(a_), get(b_)
            lin[a_], lin[b_] = lin[b_], lin[a_]
            ands[a_], ands[b_] = ands[b_], ands[a_]
        elif op == "CCX":
            a_, b_, t = qs
            fa, aa = get(a_)
            fb, ab = get(b_)
            ft, at = get(t)
            terms.append((fa, fb, bool(aa or ab)))
            ands[t] = at ^ frozenset([len(terms) - 1])
        elif op in ("HMR", "R", "M", "MR"):
            lin[qs[0]], ands[qs[0]] = 0, frozenset()
        elif op in ("CZ", "CCZ", "Z"):
            pass
        else:
            raise SystemExit(f"unhandled instruction at {k}: {raw.strip()}")
        for vid, wire in want.get(k, ()):
            f, a = get(wire)
            results[vid] = (wire, k, f, sorted(a))
    for vid, (wire, k, f, a) in sorted(results.items()):
        entry = [q for q in range(1000) if f >> q & 1]
        nested = any(terms[i][2] for i in a)
        print(f"{vid} q{wire} k={k}: linear part {len(entry)} entry wires{' + const' if f & CONST else ''}, "
              f"{len(a)} AND terms{' (nested)' if nested else ''}")
    if out_path:
        enc = lambda f: [q for q in range(1001) if f >> q & 1]
        json.dump({str(v): {"wire": w, "k": k, "linear": enc(f),
                            "ands": [[enc(terms[i][0]), enc(terms[i][1]), terms[i][2]] for i in a]}
                   for v, (w, k, f, a) in results.items()}, open(out_path, "w"))


if __name__ == "__main__":
    main()
