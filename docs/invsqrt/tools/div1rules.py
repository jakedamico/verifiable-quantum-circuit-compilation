#!/usr/bin/env python3
"""A search for DIV1's carry rules at the record's price (one AND a truncated row).

    .venv/bin/python -I docs/invsqrt/tools/div1rules.py search [--sample N] [--sweeps S] [--out rules.json]
    .venv/bin/python -I docs/invsqrt/tools/div1rules.py check <rules.json>
    .venv/bin/python -I docs/invsqrt/tools/div1rules.py uniform [--sample N] [--out ranked.json]

The root continued (imodel.div1) cuts its operand at 2^-5 from row 7 and takes one carry bit
per row from a rule; the record's is digit(-7) if s_j = s_6 else digit(-6) (one AND), and row
17 takes digit(-6) (no AND). Here a rule is

    cin = A xor (B and C)          (one AND; B = 0 or C = 0 gives a rule with none)

with A, C affine in the operand digits just under the window (digit(-6), digit(-7),
digit(-8)) and B affine in the row's sign, s_6 and the previous row's sign: every one of
them is an XOR of wires the row can read for nothing (CX conjugation), so every rule costs
what the record's does. The search walks rows 7 to 17 in turn (coordinate descent, --sweeps
times), keeping the other rows' rules, and minimises the worst final error of the register
against the exact remainder over the inputs (|e| after row 17, units of 2^-5), on a sample
of x (all x where the record's error is above 1.2 units, plus N random); `check` runs a rule
set on every x >= 16. The objective is DIV1's own error, not the margin: score the winner with
the LP (the model's record_word with these rules, model.md section 9).
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imodel  # noqa: E402
from imodel import _wrap  # noqa: E402
from wordlib import MAX_X  # noqa: E402

F = 5
ROWS = 17
SC = ROWS + 2
FR = 2 * SC - F
LOW = {1: 2, 2: 0, 3: 1, 4: 0, 5: -2, 6: -3}
RECORD = {j: {"A": [0, 1, 0, 0], "B": [1, 1, 1, 0], "C": [0, 1, 1, 0]} for j in range(7, 17)}
RECORD[17] = {"A": [0, 1, 0, 0], "B": [0, 0, 0, 0], "C": [0, 0, 0, 0]}
# A, C coefficients: [1, digit(-6), digit(-7), digit(-8)]; B coefficients: [1, s_j, s_6, s_(j-1)]


class State:
    """DIV1 up to the start of row 7 (rows 1..6 as the record), with the exact remainder beside it."""

    def __init__(self, x):
        k, n, Q, delta = imodel.norm_root(x)
        self.Q = Q
        U = _wrap(delta.astype(np.int64) << F, 15 + F)
        c = (8 * Q + 4).astype(np.int64) << SC
        self.nn = ((8 * Q + 4) ** 2 + delta).astype(np.int64) << (2 * SC)
        s = {1: (U < 0).astype(np.int64)}
        b = {}
        for j in range(1, 7):
            b[j] = 1 - s[j]
            p = LOW[j]
            T = np.zeros_like(U)
            for pos in range(p, 14 - j):
                T = T + (self.digit(pos, j, b) << (pos + F))
            if j <= 2:
                T = T + ((1 + 2 * s[j]) << (2 * (2 - j) + F))
                cin = 0
            elif j <= 5:
                cin = self.digit(p - 1, j, b)
            else:
                cin = s[6]
            ext = 0
            if j == 5:
                ext = ((1 ^ s[4] ^ s[3]) << (F - 1)) + (1 << (F - 2))
            elif j == 6:
                ext = (1 ^ s[5] ^ s[4]) << (F - 3)
            U = U + ext - (1 - 2 * s[j]) * (T + (cin << (p + F)))
            U = _wrap(U, 15 - j + F)
            s[j + 1] = (U < 0).astype(np.int64)
            c = c + (1 - 2 * s[j]) * (np.int64(1) << (SC + 2 - j))
        self.U6, self.c6, self.s6, self.b6 = U, c, s, b

    def digit(self, pos, j, b):
        if pos == 13 - j:
            return 1
        i = pos - 6 + j
        if 0 <= i <= 6:
            return (self.Q >> i) & 1
        i = 6 - j - pos
        if 1 <= i <= j:
            return b[i]
        return 0

    def start(self):
        """the state at the start of row 7"""
        return self.U6.copy(), self.c6.copy(), dict(self.s6), dict(self.b6)

    def run(self, rules, upto=ROWS, frm=7, state=None, keep=None):
        """rows frm..upto with the given rules from `state` (default: row 7's start); returns (signs,
        final register error in units of 2^-5). keep = a row: the state at that row's start is stored
        in self.kept"""
        U, c, s, b = self.start() if state is None else (state[0].copy(), state[1].copy(), dict(state[2]), dict(state[3]))
        zero = np.zeros(len(U), dtype=np.int64)
        for j in range(frm, upto + 1):
            if keep == j:
                self.kept = (U.copy(), c.copy(), dict(s), dict(b))
            b[j] = 1 - s[j]
            T = np.zeros_like(U)
            for pos in range(-F, 14 - j):
                T = T + (self.digit(pos, j, b) << (pos + F))
            dg = [np.ones_like(U), self.digit(-6, j, b) + zero, self.digit(-7, j, b) + zero, self.digit(-8, j, b) + zero]
            sg = [np.ones_like(U), s[j], s[6], s[j - 1]]
            r = rules[j]
            A = sum(a * v for a, v in zip(r["A"], dg)) & 1
            Bv = sum(a * v for a, v in zip(r["B"], sg)) & 1
            Cv = sum(a * v for a, v in zip(r["C"], dg)) & 1
            cin = A ^ (Bv & Cv)
            ext = ((s[6] ^ s[4]) << (F - 4)) + (s[6] ^ s[5]) if j == 7 else 0
            U = U + ext - (1 - 2 * s[j]) * (T + (cin << (-F + F)))
            U = _wrap(U, 15 - j + F)
            s[j + 1] = (U < 0).astype(np.int64)
            c = c + (1 - 2 * s[j]) * (np.int64(1) << (SC + 2 - j))
        R = self.nn - c * c
        e = (U.astype(np.float64) * 2.0 ** FR - R.astype(np.float64)) / 2.0 ** FR
        return s, e


def candidates():
    """every rule of the family: (A, B, C) with B, C both nonzero non-constant-1, or the AND-free rules"""
    out = []
    aff = [[a0, a1, a2, a3] for a0 in (0, 1) for a1 in (0, 1) for a2 in (0, 1) for a3 in (0, 1)]
    for A in aff:
        out.append({"A": A, "B": [0, 0, 0, 0], "C": [0, 0, 0, 0]})
        for Bv in aff:
            if not any(Bv[1:]):
                continue
            for Cv in aff:
                if not any(Cv[1:]):
                    continue
                out.append({"A": A, "B": Bv, "C": Cv})
    return out


TOPK = 2000


def objective(e):
    """(mean |e| of the worst TOPK inputs, worst |e|, rms): the plain maximum is reached by many
    inputs through different rows, so a one-row change cannot move it; the top-k mean can"""
    a = np.abs(e)
    top = np.partition(a, len(a) - TOPK)[len(a) - TOPK:] if len(a) > TOPK else a
    return float(top.mean()), float(a.max()), float(np.sqrt((e * e).mean()))


def admissible(o, best):
    """a candidate may not raise the worst error above the best rule's: the top-k mean alone let a
    rule through that wraps the register on a few inputs (MAIN row -1, worst 32, Dec 3)"""
    return o[1] <= best[1] + 1e-9


def uniform(nsample, out):
    """every rule of the family applied to all of rows 7..16 at once (row 17 as the record), ranked"""
    full = State(np.arange(16, MAX_X + 1, dtype=np.int64))
    _, e_rec = full.run(RECORD)
    rng = np.random.default_rng(7)
    hard = np.nonzero(np.abs(e_rec) > 1.2)[0]
    idx = np.unique(np.concatenate([hard, rng.choice(len(e_rec), nsample, replace=False)]))
    del full
    st = State(np.arange(16, MAX_X + 1, dtype=np.int64)[idx])
    rec = objective(st.run(RECORD)[1])
    print(f"the record's rules: top-{TOPK} mean {rec[0]:.3f}, worst {rec[1]:.3f}, rms {rec[2]:.3f}", flush=True)
    res = []
    for cand in candidates():
        rules = {j: cand for j in range(7, 17)}
        rules[17] = RECORD[17]
        res.append((objective(st.run(rules)[1]), cand))
    res.sort(key=lambda t: t[0])
    for o, cand in res[:12]:
        print(f"  top-{TOPK} mean {o[0]:.3f}, worst {o[1]:.3f}, rms {o[2]:.3f}: A={cand['A']} B={cand['B']} C={cand['C']}")
    json.dump([{"objective": o, "rule": c} for o, c in res[:50]], open(out, "w"), indent=1)


def main():
    mode = sys.argv[1]
    if mode == "uniform":
        args = dict(zip(sys.argv[2::2], sys.argv[3::2]))
        return uniform(int(args.get("--sample", 100000)), args.get("--out", "div1uniform.json"))
    if mode == "check":
        rules = {int(j): r for j, r in json.load(open(sys.argv[2])).items()}
        st = State(np.arange(16, MAX_X + 1, dtype=np.int64))
        for name, rs in (("the record's rules", RECORD), (sys.argv[2], rules)):
            _, e = st.run(rs)
            o = objective(e)
            print(f"{name}: after row 17, mean of the worst {TOPK} |e| {o[0]:.3f}, worst {o[1]:.3f}, rms {o[2]:.3f} (units of 2^-5)")
        return
    args = dict(zip(sys.argv[2::2], sys.argv[3::2]))
    nsample = int(args.get("--sample", 200000))
    sweeps = int(args.get("--sweeps", 2))
    out = args.get("--out", "div1rules.json")
    full = State(np.arange(16, MAX_X + 1, dtype=np.int64))
    _, e_rec = full.run(RECORD)
    rng = np.random.default_rng(7)
    hard = np.nonzero(np.abs(e_rec) > 1.2)[0]
    idx = np.unique(np.concatenate([hard, rng.choice(len(e_rec), nsample, replace=False)]))
    xs = np.arange(16, MAX_X + 1, dtype=np.int64)[idx]
    del full
    st = State(xs)
    rules = {j: dict(r) for j, r in RECORD.items()}
    best = objective(st.run(rules)[1])
    print(f"sample {len(xs)} x ({len(hard)} hard); the record's rules: top-{TOPK} mean {best[0]:.3f}, worst {best[1]:.3f}, rms {best[2]:.3f}", flush=True)
    cands = candidates()
    for sweep in range(sweeps):
        for j in range(7, ROWS + 1):
            cur = rules[j]
            st.run(rules, keep=j)
            pre = st.kept
            scores = []
            for cand in cands:
                rules[j] = cand
                scores.append((objective(st.run(rules, frm=j, state=pre)[1]), cand))
            scores = [u for u in scores if admissible(u[0], best)] or [(best, cur)]
            scores.sort(key=lambda t: t[0])
            o, pick = scores[0]
            ands = int(any(pick["B"][1:]) and any(pick["C"][1:]))
            rules[j] = pick if o < best else cur
            if o < best:
                best = o
            print(f"sweep {sweep} row {j}: best top-{TOPK} mean {o[0]:.3f}, worst {o[1]:.3f}, rms {o[2]:.3f} with A={pick['A']} "
                  f"B={pick['B']} C={pick['C']} ({ands} AND); kept {'new' if rules[j] is pick else 'old'}", flush=True)
        json.dump({str(j): r for j, r in rules.items()}, open(out, "w"), indent=1)
    print(f"wrote {out}: sample top-{TOPK} mean {best[0]:.3f}, worst {best[1]:.3f}, rms {best[2]:.3f}")


if __name__ == "__main__":
    main()
