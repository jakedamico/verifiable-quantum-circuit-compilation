#!/usr/bin/env python3
"""Which words of the base model sit on the wires just before a given burst.

    .venv/bin/python docs/dqi/tools/seam.py <sig dir>[,<sig dir>...] <instruction> <name prefix>[,<prefix>...]

The dumps must come from gen_dqi_tofsig --syndromes (jet_model.py make) with --bounds; the state
is taken at the boundary at <instruction> (the first Toffoli of a burst). Every live wire is
solved over the bits of the model words whose names start with one of the prefixes (base_model.py:
a, b = heads; u, v = raw jets; U[, V[, N[, D[, L[ = chain values; W = local inverses; alpha, beta,
m = the point at infinity; Lambda, A[ = locator and numerator). Prints how many wires read one
word, a combination, or nothing, and the words found whole (12 wires).
"""
import collections
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import reader  # noqa: E402
from base_model import Model  # noqa: E402
from reader import Basis, ManyBounds, bits_of, planes_to_val, point  # noqa: E402
from sigio import load_meta, load_snap  # noqa: E402


def main():
    dirs = sys.argv[1].split(",")
    k_want = int(sys.argv[2])
    prefixes = tuple(sys.argv[3].split(","))
    reader.set_shots(2048 * len(dirs))
    meta = load_meta(dirs[0])
    nq = meta["num_qubits"]
    regs = meta["qubit_registers"]
    start = [0] * nq
    for j, d in enumerate(dirs):
        for q, v in enumerate(load_snap(d, meta["snaps"][0])):
            start[q] |= v << (2048 * j)
    syn = np.array([planes_to_val([(start[q], 1 << b) for b, q in enumerate(regs[f"S{i}"])]) for i in range(70)])
    m = Model(syn)
    good = ~m.bad
    mask = int.from_bytes(np.packbits(good.astype(np.uint8), bitorder="little").tobytes(), "little")
    names = [n for n in m.dict if n.startswith(prefixes) and not n.endswith(".a")]
    basis = Basis()
    for j, n in enumerate(names):
        for b, plane in enumerate(bits_of(m.dict[n])):
            basis.add(plane & mask, ("r", j, b))
    print(f"{len(names)} model words, rank {basis.n}; {int(m.bad.sum())} of {len(good)} shots left out")
    state = None
    for k, st, _ in ManyBounds(dirs, nq):
        if k >= k_want:
            state = list(st)
            break
    live = [q for q, v in enumerate(state) if v & mask]
    groups = collections.defaultdict(list)
    unread = []
    for q in live:
        res, g, _, _ = basis.solve(state[q] & mask)
        if res or not g:
            unread.append(q)
        else:
            groups[point(g)].append(q)
    single = {pt: v for pt, v in groups.items() if len(pt) == 1}
    print(f"instruction {k}: {len(live)} live wires; {sum(len(v) for v in single.values())} read one model word, "
          f"{sum(len(v) for pt, v in groups.items() if len(pt) > 1)} a combination, {len(unread)} neither")
    whole = sorted(names[pt[0][0]] for pt, v in single.items() if len(v) >= 12)
    print(f"words on 12 wires: {len(whole)}")
    print("   " + " ".join(whole))
    part = sorted((names[pt[0][0]], len(v)) for pt, v in single.items() if len(v) < 12)
    if part:
        print("partly: " + " ".join(f"{n}:{c}" for n, c in part))
    combos = [(pt, v) for pt, v in groups.items() if len(pt) > 1]
    for pt, v in combos[:8]:
        t = " + ".join(names[j] if c == 1 else f"{c:03x}*{names[j]}" for j, c in pt)
        print(f"   {len(v):3d} wires read {t[:150]}")
    if unread:
        print(f"neither: {unread[:30]}{' ...' if len(unread) > 30 else ''}")


if __name__ == "__main__":
    main()
