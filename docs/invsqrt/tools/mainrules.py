#!/usr/bin/env python3
"""A search for MAIN's tail carry rules at the record's price, against the record's own block.

    .venv/bin/python -I docs/invsqrt/tools/mainrules.py search [--sample N] [--sweeps S] [--out rules.json]
    .venv/bin/python -I docs/invsqrt/tools/mainrules.py check <rules.json>

MAIN's seven tail rows (t = -1 .. -7, imodel.main_div) keep the divisor's bits at positions
>= 0 (>= 1 in the last) and take one carry bit each from a rule. The record's: y (row -1),
1 - y (-2), digit(-2) if y = y_ref else digit(-1) (-3, -4; y_ref the sign of row -2),
digit(-1) | (y ^ y_ref ^ digit(-2)) (-5), digit(-1) (-6), digit(0) (-7): three ANDs. Here a
rule is cin = A xor (B and C), A and C affine in the divisor digits just under the window
(digit(p-1), digit(p-2), digit(p-3)) and B affine in the row's sign, y_ref and the previous
row's sign: XORs of wires the row can read, so each rule costs one AND (or none). The search
walks the rows in turn and minimises the worst final error of the quotient: the exact
remainder of N for the circuit's own signs, over d, in units of the last row's weight
(|e| <= 1 for an exact division). Rows the record does without an AND may be given one: the
tool says how many ANDs the winner has against the record's three.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imodel  # noqa: E402
from imodel import _wrap  # noqa: E402
from wordlib import MAX_X  # noqa: E402

TAIL = 7
RECORD = {
    -1: {"A": [0, 0, 0, 0], "B": [0, 1, 0, 0], "C": [1, 0, 0, 0]},       # y        = 0 ^ (y & 1)
    -2: {"A": [1, 0, 0, 0], "B": [0, 1, 0, 0], "C": [1, 0, 0, 0]},       # 1 - y    = 1 ^ (y & 1)
    -3: {"A": [0, 1, 0, 0], "B": [1, 1, 1, 0], "C": [0, 1, 1, 0]},       # y==yref ? d-2 : d-1
    -4: {"A": [0, 1, 0, 0], "B": [1, 1, 1, 0], "C": [0, 1, 1, 0]},
    -5: {"A": [0, 1, 0, 0], "B": [0, 0, 0, 0], "C": [0, 0, 0, 0], "or": True},   # d-1 | (y ^ yref ^ d-2): special form
    -6: {"A": [0, 1, 0, 0], "B": [0, 0, 0, 0], "C": [0, 0, 0, 0]},       # d-1
    -7: {"A": [0, 1, 0, 0], "B": [0, 0, 0, 0], "C": [0, 0, 0, 0]},       # digit(0) at p = 1: d(p-1)
}
# A, C coefficients: [1, d(p-1), d(p-2), d(p-3)]; B coefficients: [1, y, y_ref, y_prev]


def ands(r):
    if r.get("or"):
        return 1
    return int(any(r["B"][1:]) and any(r["C"][1:])) if (any(r["B"]) and any(r["C"])) else 0


class State:
    def __init__(self, x, ho):
        k, n, Q, delta = imodel.norm_root(x)
        s, _ = imodel.div1(Q, delta)
        z, _ = imodel.div2(Q, imodel.div2_dividend(s, k))
        pat, P = imodel.quotient(z)
        Nreg = imodel.n_reg(P, ho[pat], k, 0)
        self.Q, self.d = Q, 2 * Q + 1
        self.N = (np.int64(1) << 27) + Nreg
        V = self.N.copy()
        y = {1: np.zeros(len(V), dtype=np.int64)}
        j = 1
        for t in range(18, -1, -1):
            V = V - (1 - 2 * y[j]) * (self.d << t)
            j += 1
            y[j] = (V < 0).astype(np.int64)
        self.V0, self.y0, self.j0 = V, y, j

    def digit(self, pos, t):
        i = pos - t
        if i == 0 or i == 8:
            return np.ones(len(self.Q), dtype=np.int64)
        if 1 <= i <= 7:
            return (self.Q >> (i - 1)) & 1
        return np.zeros(len(self.Q), dtype=np.int64)

    def run(self, rules):
        V, y, j = self.V0.copy(), dict(self.y0), self.j0
        Rex = V << TAIL                                  # the exact remainder for the circuit's own signs
        yref = np.zeros(len(V), dtype=np.int64)
        yprev = y[j - 1]
        for t in range(-1, -1 - TAIL, -1):
            sp, p = 10 + t, (1 if t == -7 else 0)
            yc = y[j]
            if t == -2:
                yref = yc
            sg = 1 - 2 * yc
            T = sum(self.digit(pos, t) << pos for pos in range(p, sp) if pos <= t + 8)
            r = rules[t]
            dg = [np.ones_like(V), self.digit(p - 1, t), self.digit(p - 2, t), self.digit(p - 3, t)]
            if r.get("or"):
                cin = self.digit(-1, t) | (yc ^ yref ^ self.digit(-2, t))
            else:
                sv = [np.ones_like(V), yc, yref, yprev]
                A = sum(a * v for a, v in zip(r["A"], dg)) & 1
                B = sum(a * v for a, v in zip(r["B"], sv)) & 1
                C = sum(a * v for a, v in zip(r["C"], dg)) & 1
                cin = A ^ (B & C)
            Rex = Rex - sg * (self.d << (t + TAIL))
            V = _wrap(V - sg * (T + (cin << p)), sp)
            yprev = yc
            j += 1
            y[j] = (V < 0).astype(np.int64)
        # the last sign adds -1 or +1 at the last weight: the quotient's own error, in units of 2^-7
        sg = 1 - 2 * y[j]
        e = (Rex - sg * self.d).astype(np.float64) / self.d.astype(np.float64)
        return y, e


def candidates():
    aff = [[a0, a1, a2, a3] for a0 in (0, 1) for a1 in (0, 1) for a2 in (0, 1) for a3 in (0, 1)]
    out = []
    for A in aff:
        out.append({"A": A, "B": [0, 0, 0, 0], "C": [0, 0, 0, 0]})
        for B in aff:
            if not any(B[1:]):
                continue
            out.append({"A": A, "B": B, "C": [1, 0, 0, 0]})          # cin = A ^ B: no AND
            for C in aff:
                if not any(C[1:]):
                    continue
                out.append({"A": A, "B": B, "C": C})
    return out


TOPK = 2000


def objective(e):
    """(mean |e| of the worst TOPK inputs, worst |e|, rms): see div1rules.py for why not the plain max"""
    a = np.abs(e)
    top = np.partition(a, len(a) - TOPK)[len(a) - TOPK:] if len(a) > TOPK else a
    return float(top.mean()), float(a.max()), float(np.sqrt((e * e).mean()))


def admissible(o, best):
    """a candidate may not raise the worst error above the best rule's: the top-k mean alone let a
    rule through that wraps the register on a few inputs (MAIN row -1, worst 32, Dec 3)"""
    return o[1] <= best[1] + 1e-9


def main():
    mode = sys.argv[1]
    here = os.path.dirname(os.path.abspath(__file__))
    ho = np.load(os.path.join(here, "../../../runs/invsqrt/model/ho_19ac00a3612d.npy")).astype(np.int64)
    if mode == "check":
        rules = {int(t): r for t, r in json.load(open(sys.argv[2])).items()}
        st = State(np.arange(16, MAX_X + 1, dtype=np.int64), ho)
        for name, rs in (("the record's rules", RECORD), (sys.argv[2], rules)):
            _, e = st.run(rs)
            o = objective(e)
            print(f"{name}: top-{TOPK} mean |e| {o[0]:.3f}, worst {o[1]:.3f}, rms {o[2]:.3f} (units of 2^-7 of the quotient), "
                  f"{sum(ands(r) for r in rs.values())} ANDs")
        return
    args = dict(zip(sys.argv[2::2], sys.argv[3::2]))
    nsample, sweeps = int(args.get("--sample", 200000)), int(args.get("--sweeps", 2))
    out = args.get("--out", "mainrules.json")
    full = State(np.arange(16, MAX_X + 1, dtype=np.int64), ho)
    _, e_rec = full.run(RECORD)
    rng = np.random.default_rng(7)
    hard = np.nonzero(np.abs(e_rec) > 0.6 * np.abs(e_rec).max())[0]
    idx = np.unique(np.concatenate([hard, rng.choice(len(e_rec), nsample, replace=False)]))
    xs = np.arange(16, MAX_X + 1, dtype=np.int64)[idx]
    del full
    st = State(xs, ho)
    rules = {t: dict(r) for t, r in RECORD.items()}
    best = objective(st.run(rules)[1])
    print(f"sample {len(xs)} x ({len(hard)} hard); the record's rules: top-{TOPK} mean {best[0]:.3f}, worst {best[1]:.3f}, rms {best[2]:.3f}", flush=True)
    cands = candidates()
    for sweep in range(sweeps):
        for t in range(-1, -1 - TAIL, -1):
            cur = rules[t]
            scores = []
            for cand in cands:
                rules[t] = cand
                scores.append((objective(st.run(rules)[1]), ands(cand), cand))
            scores = [u for u in scores if admissible(u[0], best)] or [(best, ands(cur), cur)]
            scores.sort(key=lambda u: (u[0], u[1]))
            o, na, pick = scores[0]
            if o < best:
                rules[t], best = pick, o
            else:
                rules[t] = cur
            print(f"sweep {sweep} row {t}: best top-{TOPK} mean {o[0]:.3f}, worst {o[1]:.3f}, rms {o[2]:.3f} ({na} AND) A={pick['A']} "
                  f"B={pick['B']} C={pick['C']}; kept {'new' if rules[t] is pick else 'old'}", flush=True)
        json.dump({str(t): r for t, r in rules.items()}, open(out, "w"), indent=1)
    print(f"wrote {out}: sample top-{TOPK} mean {best[0]:.3f}, worst {best[1]:.3f}, rms {best[2]:.3f}, {sum(ands(r) for r in rules.values())} ANDs (the record: 3)")


if __name__ == "__main__":
    main()
