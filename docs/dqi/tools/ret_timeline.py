#!/usr/bin/env python3
"""Which model words sit whole on the wires, at every burst boundary of a DQI dump: a timeline.

    .venv/bin/python docs/dqi/tools/ret_timeline.py <sig dir> <model dir> [--shots 192] [--checks 32]
                     [--words heads,jets,inf,tail,synth,affine] [--from K] [--to K] [--out timeline.npz] [--events]

<sig dir> is a gen_dqi_tofsig --syndromes dump with --bounds (the state at every burst boundary as
deltas); <model dir> holds the syndromes it ran (jet_model.py make). base_model.py gives every model
word's value on every shot. A word d of GF(2^12) "sits on a wire" when the wire's value is in the span
of d's twelve bit-planes and the constant (any basis, any constant multiple, any Frobenius power:
those are GF(2)-linear in d). A word is present when 12 non-constant wires sit on it; an element of
GF(2^24) (a pair of words) when 24 wires sit in the span of its 24 planes.

The test is by random parity checks: for each word, --checks random vectors orthogonal to its span
over --shots good shots; a wire is in the span when all checks vanish (a wire outside it passes with
probability 2^-checks). Prints the presence of each word group at every boundary where it changes
(--events), and saves the full presence table (--out).

Used for the return trip (lane dqi3): node and head boundaries in extract and unextract, synthesis
and unsynthesis, read from the words themselves rather than from the texture.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from base_model import GROUPS, Model  # noqa: E402

SHOTS = 2048


def pick_words(m, groups):
    """(name, [value arrays]) for every word or pair of words to look for."""
    d = m.dict
    out = []
    if "heads" in groups:
        for i in range(2 * GROUPS):
            out.append((f"a{i}", [d[f"a{i}"]]))
            out.append((f"b{i}", [d[f"b{i}"]]))
            out.append((f"h{i}", [d[f"a{i}"], d[f"b{i}"]]))
    if "jets" in groups:
        for g in range(GROUPS):
            for n in ("u", "v"):
                out.append((f"{n}{g}.lo", [d[f"{n}{g}.lo"]]))
                out.append((f"{n}{g}.hi", [d[f"{n}{g}.hi"]]))
                out.append((f"{n}{g}", [d[f"{n}{g}.lo"], d[f"{n}{g}.hi"]]))
            out.append((f"U[{g},0]", [d[f"U[{g},0].lo"], d[f"U[{g},0].hi"]]))
            out.append((f"V[{g},0]", [d[f"V[{g},0].lo"], d[f"V[{g},0].hi"]]))
    if "inf" in groups:
        out.append(("m0", [d["m0"]]))
        out.append(("m1", [d["m1"]]))
    if "tail" in groups:
        for i in range(2 * GROUPS + 1):
            out.append((f"alpha{i}", [d[f"alpha{i}"]]))
            out.append((f"beta{i}", [d[f"beta{i}"]]))
    if "affine" in groups:
        # every L-valued word of the affine extract route (U, V, U + H, V + b, 1/(U + H), W, chain values)
        for name in d:
            if name.endswith(".lo") and name[:-3] + ".hi" in d and not name.startswith(("u", "v")):
                out.append((name[:-3], [d[name], d[name[:-3] + ".hi"]]))
    for grp in groups:
        if grp.startswith("proj:"):
            # proj:g0-g1:h0-h1 = the projective chains of heads h0..h1-1 through nodes g0..g1 (ret_model.py)
            from ret_model import proj_words
            _, gs, hs = grp.split(":")
            g0, g1 = (int(x) for x in gs.split("-"))
            h0, h1 = (int(x) for x in hs.split("-"))
            for g in range(g0, g1 + 1):
                for name, val in proj_words(m, g, h0, h1).items():
                    out.append((name, [val[0], val[1]]))
    if "conv" in groups:
        # the converted numerator C = A / Lambda' mod Lambda (base_model.converted), coefficient by coefficient
        for j, c in enumerate(m.converted()):
            out.append((f"C[{j}]", [c]))
    if "synth" in groups:
        for name in d:
            if name.startswith(("Lambda[", "A[", "P-1[", "P0[", "P1[")) or name == "lead":
                out.append((name, [d[name]]))
    return out


def planes(vals, idx):
    rows = []
    for v in vals:
        v = v[idx]
        for b in range(12):
            rows.append(((v >> b) & 1).astype(np.uint8))
    rows.append(np.ones(len(idx), dtype=np.uint8))
    return np.array(rows)


def null_checks(D, n, rng):
    """n random vectors c with D c = 0 over GF(2) (D: r x S)."""
    r, S = D.shape
    # reduced row echelon form of D, remembering pivot columns
    A = D.copy()
    piv = []
    row = 0
    for c in range(S):
        if row == r:
            break
        nz = np.nonzero(A[row:, c])[0]
        if len(nz) == 0:
            continue
        p = row + nz[0]
        if p != row:
            A[[row, p]] = A[[p, row]]
        for rr in range(r):
            if rr != row and A[rr, c]:
                A[rr] ^= A[row]
        piv.append(c)
        row += 1
    A = A[:row]
    free = np.ones(S, dtype=bool)
    free[piv] = False
    out = np.zeros((S, n), dtype=np.uint8)
    for j in range(n):
        x = np.zeros(S, dtype=np.uint8)
        x[free] = rng.integers(0, 2, free.sum(), dtype=np.uint8)
        # pivot variables: A x = 0  =>  x[piv_i] = sum over free columns of A[i] x
        x[piv] = (A[:, free].astype(np.int64) @ x[free].astype(np.int64)) % 2
        out[:, j] = x
    assert not ((D.astype(np.int64) @ out.astype(np.int64)) % 2).any()
    return out


def read_bounds(path):
    with open(path, "rb") as f:
        while True:
            head = f.read(12)
            if len(head) < 12:
                return
            k = int.from_bytes(head[:8], "little")
            n = int.from_bytes(head[8:], "little")
            raw = np.frombuffer(f.read(n * 260), dtype=np.uint8).reshape(n, 260)
            yield k, raw


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sig")
    ap.add_argument("model")
    ap.add_argument("--shots", type=int, default=192)
    ap.add_argument("--checks", type=int, default=32)
    ap.add_argument("--words", default="heads,jets,inf")
    ap.add_argument("--from", dest="k0", type=int, default=0)
    ap.add_argument("--to", dest="k1", type=int, default=1 << 62)
    ap.add_argument("--out")
    ap.add_argument("--events", action="store_true")
    ap.add_argument("--at", default="", help="comma-separated boundaries: print every present word there")
    ap.add_argument("--wires", default="", help="with --at: the words each of these wires lies in")
    a = ap.parse_args()

    syn = np.fromfile(os.path.join(a.model, "syndromes.bin"), dtype="<u2").reshape(70, SHOTS)
    m = Model(syn)
    good = np.nonzero(~m.bad)[0]
    rng = np.random.default_rng(7)
    idx = np.sort(rng.choice(good, a.shots, replace=False))
    words = pick_words(m, a.words.split(","))
    names = [w[0] for w in words]
    need = np.array([12 * len(w[1]) for w in words])
    C = np.concatenate([null_checks(planes(w[1], idx), a.checks, rng) for w in words], axis=1).astype(np.float32)
    nw = len(words)
    print(f"{nw} words, {a.shots} shots, {a.checks} checks each; {int(m.bad.sum())} shots of {SHOTS} left out",
          file=sys.stderr)
    nq = 900
    state = np.zeros((nq, a.shots), dtype=np.uint8)
    member = np.zeros((nq, nw), dtype=bool)
    at = {int(x) for x in a.at.split(",") if x}
    ks, pres_rows, counts_rows = [], [], []
    prev = None
    for k, raw in read_bounds(os.path.join(a.sig, "bounds.bin")):
        if k >= a.k1:
            break
        q = raw[:, :4].copy().view("<u4").ravel()
        bits = np.unpackbits(raw[:, 4:], axis=1, bitorder="little")[:, idx]
        state[q] = bits
        if k < a.k0:
            continue
        if prev is None:
            q = np.arange(nq)            # first boundary in range: test every wire
        x = state[q].astype(np.float32)
        par = (x @ C).astype(np.int64) % 2
        ok = ~par.reshape(len(q), nw, a.checks).any(axis=2)
        nonconst = state[q].min(axis=1) != state[q].max(axis=1)
        member[q] = ok & nonconst[:, None]
        cnt = member.sum(axis=0)
        pres = cnt >= need
        ks.append(k)
        pres_rows.append(pres.copy())
        counts_rows.append(cnt.astype(np.int16))
        if a.events:
            if prev is None:
                print(k, "start:", " ".join(n for n, p in zip(names, pres) if p))
            else:
                on = [names[i] for i in np.nonzero(pres & ~prev)[0]]
                off = [names[i] for i in np.nonzero(~pres & prev)[0]]
                if on or off:
                    print(k, " ".join(["+" + s for s in on] + ["-" + s for s in off]))
        if k in at:
            print(k, "present:", " ".join(n for n, p in zip(names, pres) if p))
            if a.wires:
                for w in (int(x) for x in a.wires.split(",")):
                    hit = [names[i] for i in np.nonzero(member[w])[0]]
                    print(f"  q{w}: {'constant' if state[w].min() == state[w].max() else ' '.join(hit) or '-'}")
        prev = pres
    if a.out:
        np.savez_compressed(a.out, k=np.array(ks), present=np.array(pres_rows), counts=np.array(counts_rows),
                            names=np.array(names), need=need)


if __name__ == "__main__":
    main()
