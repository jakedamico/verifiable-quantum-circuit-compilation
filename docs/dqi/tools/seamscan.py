#!/usr/bin/env python3
"""Find a stage seam of the DQI base on the wires: the burst boundaries in a range where the live
wires are all functions of one set of model words.

    .venv/bin/python docs/dqi/tools/seamscan.py <sig dirs, comma-separated> <from> <to> <dict> [--every N] [--kit]

--kit uses the parent kit's geometry (jet_model.py: nodes 2g + y and a double node at 0, the
fraction of r) instead of the base's: for the public files of team ThemBones' line.

<dict> is one of
    heads   the 34 heads (a_i, b_i) and the two moments m0, m1 (what extract hands to synthesis)
    synth   the coefficients of (P_-1, P_0) / lead(P_-1): the monic locator and the numerator in
            its gauge (what synthesis hands to convert)
    jets    the raw jets (u_g, v_g) and m0, m1 (the initial linear map of the syndromes)
    scan    the monic locator and C = A / Lambda' mod Lambda (what convert hands to the scan)
For every Nth boundary (default 1) it prints the number of live wires, how many are one word of
the set, how many are a linear combination of its words, and how many neither. A seam is a
boundary where "neither" is 0. Model: base_model.py, on the dumps' weight-35 inputs (jet_model.py
make, gen_dqi_tofsig --syndromes --bounds).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import reader  # noqa: E402
from base_model import GROUPS, Model  # noqa: E402
from gf import vinv, vmul  # noqa: E402
from reader import Basis, ManyBounds, bits_of, planes_to_val  # noqa: E402
from sigio import load_meta, load_snap  # noqa: E402


def words_of(m, kind):
    if getattr(m, "kit", False):
        # the parent kit's geometry (jet_model.py): heads of r, the zero node's pair at the end
        if kind == "heads":
            return [x for a, b in m.heads for x in (a, b)] + [m.uz, m.vz]
        if kind == "jets":
            out = []
            for g in range(len(m.u)):
                out += [m.u[g][0], m.u[g][1], m.v[g][0], m.v[g][1]]
            return out + [m.nz, m.lz]
        raise SystemExit(f"dictionary {kind} is not in the kit model")
    if kind == "heads":
        return [m.dict[f"{c}{i}"] for i in range(2 * GROUPS) for c in "ab"] + [m.m0, m.m1]
    if kind == "synth":
        inv = vinv(m.polys[-1][-1])
        return [vmul(c, inv) for c in m.polys[-1][:-1]] + [vmul(c, inv) for c in m.polys[0]]
    if kind == "scan":
        inv = vinv(m.polys[-1][-1])
        return [vmul(c, inv) for c in m.polys[-1][:-1]] + m.converted()
    if kind == "jets":
        out = []
        for g in range(GROUPS):
            out += [m.u[g][0], m.u[g][1], m.v[g][0], m.v[g][1]]
        return out + [m.m0, m.m1]
    raise SystemExit(f"unknown dictionary {kind}")


def main():
    dirs = sys.argv[1].split(",")
    lo, hi, kind = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    every = int(sys.argv[sys.argv.index("--every") + 1]) if "--every" in sys.argv else 1
    kit = "--kit" in sys.argv
    reader.set_shots(2048 * len(dirs))
    meta = load_meta(dirs[0])
    nq, regs = meta["num_qubits"], meta["qubit_registers"]
    start = [0] * nq
    for j, d in enumerate(dirs):
        for q, v in enumerate(load_snap(d, meta["snaps"][0])):
            start[q] |= v << (2048 * j)
    syn = np.array([planes_to_val([(start[q], 1 << b) for b, q in enumerate(regs[f"S{i}"])]) for i in range(70)])
    if kit:
        from jet_model import Model as KitModel
        m = KitModel(syn)
        m.kit = True
    else:
        m = Model(syn)
    good = ~m.bad
    mask = int.from_bytes(np.packbits(good.astype(np.uint8), bitorder="little").tobytes(), "little")
    B = Basis()
    B.add(mask, ("1",))
    for j, w in enumerate(words_of(m, kind)):
        for b, plane in enumerate(bits_of(w)):
            B.add(plane & mask, ("r", j, b))
    print(f"{kind}: rank {B.n}; {int(m.bad.sum())} shots left out")
    i = 0
    for k, st, _ in ManyBounds(dirs, nq):
        if k < lo:
            continue
        if k > hi:
            break
        i += 1
        if i % every:
            continue
        live = [q for q, v in enumerate(st) if v & mask]
        one = comb = none = 0
        for q in live:
            r, g, _, _ = B.solve(st[q] & mask)
            if r:
                none += 1
            elif len(g) <= 1:
                one += 1
            else:
                comb += 1
        print(f"{k}\t{len(live)}\t{one}\t{comb}\t{none}", flush=True)


if __name__ == "__main__":
    main()
