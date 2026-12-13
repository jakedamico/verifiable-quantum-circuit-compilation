#!/usr/bin/env python3
"""Where a circuit holds its peak number of live wires, and what fills them.

    .venv/bin/python -I docs/invsqrt/tools/live36.py <scan-prefix> <cuts.json> [--peak 36] [--gap 0] [--detail PHASE]

From a gen_invsqrt_pubscan scan (a wire is live after an instruction if it is nonzero on
some scanned input; 65,536 inputs with --steps 32). An instruction is "at peak" when its
live count equals --peak (default: the circuit's maximum). Consecutive peak instructions
(allowing --gap instructions below the peak between them) form a stretch. Per phase of
cuts.json: the number of peak instructions and stretches, the longest stretch, and the
wires that are live at every peak instruction of the phase (the ones a 35-wide circuit has
to find room for), with how many of the phase's peak stretches each other wire takes part
in. --detail PHASE prints every stretch of that phase: first, last, length, and the wires
that change liveness inside it (the short-lived values that make the peak).

Liveness is sampled: a wire nonzero only on inputs the scan did not draw looks idle.
Confirm a candidate on every x with gen_invsqrt_statescan before building on it.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scanlib import Scan  # noqa: E402


def main():
    sc = Scan(sys.argv[1])
    cuts = json.load(open(sys.argv[2]))
    args = sys.argv[3:]

    def opt(name, default):
        return args[args.index(name) + 1] if name in args else default
    live = [op["live"] for op in sc.ops]
    peak = int(opt("--peak", str(max(live))))
    gap = int(opt("--gap", "0"))
    detail = opt("--detail", None)
    bounds = [c[1] for c in cuts] + [len(sc.ops)]
    print(f"# {sc.sha[:12]}: {sc.nq} wires, peak {max(live)}; instructions at {peak}: {sum(1 for v in live if v == peak)} of {len(live)}")
    print("phase\tinstructions\tat peak\tstretches\tlongest\twires live at every peak instruction\tothers (stretches they are in)")
    for (name, a), b in zip(cuts, bounds[1:]):
        idx = [i for i in range(a, b) if live[i] == peak]
        if not idx:
            print(f"{name}\t{b - a}\t0\t0\t0\t\t")
            continue
        stretches = []
        for i in idx:
            if stretches and i - stretches[-1][1] <= gap + 1:
                stretches[-1][1] = i
            else:
                stretches.append([i, i])
        always = None
        count = {}
        for s, e in stretches:
            m = [w for w in range(sc.nq) if sc.ops[s]["mask"][w] == "1"]
            for w in m:
                count[w] = count.get(w, 0) + 1
            always = set(m) if always is None else always & set(m)
        others = {w: c for w, c in count.items() if w not in always}
        longest = max(e - s + 1 for s, e in stretches)
        print(f"{name}\t{b - a}\t{len(idx)}\t{len(stretches)}\t{longest}\t{len(always)}: "
              f"{','.join('q%d' % w for w in sorted(always))}\t"
              + ", ".join(f"q{w}({c})" for w, c in sorted(others.items(), key=lambda kv: -kv[1])))
        if detail == name:
            for s, e in stretches:
                before = sc.ops[s - 1]["mask"] if s > 0 else "0" * sc.nq
                born = [w for w in range(sc.nq) if before[w] == "0" and sc.ops[s]["mask"][w] == "1"]
                after = sc.ops[e + 1]["mask"] if e + 1 < len(sc.ops) else "0" * sc.nq
                dies = [w for w in range(sc.nq) if sc.ops[e]["mask"][w] == "1" and after[w] == "0"]
                print(f"#   {s}..{e} ({e - s + 1}): enters with {sc.ops[s]['name']} {sc.ops[s]['q']} "
                      f"(wires made live: {born}); leaves with {sc.ops[e + 1]['name'] if e + 1 < len(sc.ops) else '-'} "
                      f"{sc.ops[e + 1]['q'] if e + 1 < len(sc.ops) else ''} (wires cleared: {dies})")


if __name__ == "__main__":
    main()
