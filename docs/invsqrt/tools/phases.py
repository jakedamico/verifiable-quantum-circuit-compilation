#!/usr/bin/env python3
"""Cut a public invsqrt circuit into phases from a gen_invsqrt_pubscan scan.

    .venv/bin/python -I docs/invsqrt/tools/phases.py summary <scan-prefix>
    .venv/bin/python -I docs/invsqrt/tools/phases.py phases  <scan-prefix> <cuts.json>
    .venv/bin/python -I docs/invsqrt/tools/phases.py rows    <scan-prefix> [gap]
    .venv/bin/python -I docs/invsqrt/tools/phases.py values  <scan-prefix>

summary: one JSON line: Toffolis executed per shot before the first fine rotation, between
the first and the last, and after the last; live-qubit statistics; conditional and
never-executed Toffolis. phases: the same counts for the named cuts in cuts.json
([[name, first op], ...]). rows: clusters of Toffolis (adder rows). values: when the
family-C chain values (x, n, k, Q, delta) are held on some wire (scanlib.chain_series).
"""
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scanlib import Scan, TOF, chain_series  # noqa: E402


def seg_stats(ops, a, b, nq):
    seg = ops[a:b]
    tof = [o for o in seg if o["name"] in TOF]
    live = [o["live"] for o in seg]
    return dict(
        first=a, last=b - 1, ops=len(seg),
        toffoli_static=len(tof), toffoli_per_shot=round(sum(o["exec"] for o in tof), 3),
        cswap=sum(1 for o in tof if o["name"].startswith("CSWAP")),
        toffoli_conditional_static=sum(1 for o in tof if o["name"].endswith("_IF") or o["depth"] > 0),
        toffoli_conditional_per_shot=round(sum(o["exec"] for o in tof if o["name"].endswith("_IF") or o["depth"] > 0), 3),
        toffoli_never_executed=sum(1 for o in tof if o["exec"] == 0),
        hmr=sum(1 for o in seg if o["name"].startswith("HMR")),
        conditional_ops=sum(1 for o in seg if o["name"].endswith("_IF") or (o["depth"] > 0 and not o["name"].endswith("_CONDITION"))),
        rotations=sum(1 for o in seg if o["level"] is not None and o["level"] >= 4),
        t_like_per_shot=round(sum(o["exec"] for o in seg if o["level"] == 3), 3),
        live_min=min(live), live_max=max(live), ops_at_full_width=sum(1 for v in live if v == nq),
        live_mean=round(sum(live) / len(live), 2))


def summary(sc):
    ops = sc.ops
    rot = [o["i"] for o in ops if o["level"] is not None and o["level"] >= 4]
    out = dict(sha12=sc.sha[:12], qubits=sc.nq, ops=len(ops), shots=sc.total_shots)
    if rot:
        a, b = rot[0], rot[-1] + 1
        out["before_first_rotation"] = seg_stats(ops, 0, a, sc.nq)
        out["first_to_last_rotation"] = seg_stats(ops, a, b, sc.nq)
        out["after_last_rotation"] = seg_stats(ops, b, len(ops), sc.nq)
        out["rotation_qubits"] = sorted({o["q"][0] for o in ops if o["i"] in set(rot)})
    out["whole"] = seg_stats(ops, 0, len(ops), sc.nq)
    return out


def main():
    mode, prefix = sys.argv[1], sys.argv[2]
    sc = Scan(prefix)
    if mode == "summary":
        print(json.dumps(summary(sc)))
    elif mode == "phases":
        cuts = json.load(open(sys.argv[3]))
        cuts = [(n, int(a)) for n, a in cuts] + [("(end)", len(sc.ops))]
        total = sum(o["exec"] for o in sc.ops if o["name"] in TOF)
        print("phase\tfirst_op\tlast_op\tops\ttoffoli_per_shot\tshare\ttoffoli_static\tcswap\tnever_executed\thmr\tconditional_ops\trotations\tt_like\tlive_min\tlive_mean\tlive_max\tops_at_full_width")
        for (name, a), (_, b) in zip(cuts, cuts[1:]):
            s = seg_stats(sc.ops, a, b, sc.nq)
            print("\t".join(str(v) for v in [
                name, s["first"], s["last"], s["ops"], s["toffoli_per_shot"], f"{s['toffoli_per_shot'] / total:.4f}",
                s["toffoli_static"], s["cswap"], s["toffoli_never_executed"], s["hmr"], s["conditional_ops"], s["rotations"],
                s["t_like_per_shot"], s["live_min"], s["live_mean"], s["live_max"], s["ops_at_full_width"]]))
        print(f"total\t0\t{len(sc.ops) - 1}\t{len(sc.ops)}\t{total:.3f}")
    elif mode == "rows":
        gap = int(sys.argv[3]) if len(sys.argv) > 3 else 25
        cur = None
        rows = []
        for o in sc.ops:
            if o["name"] in TOF:
                if cur is None or o["i"] - cur["b"] > gap:
                    cur = dict(a=o["i"], b=o["i"], n=0, e=0.0, t=set())
                    rows.append(cur)
                cur["b"] = o["i"]
                cur["n"] += 1
                cur["e"] += o["exec"]
                cur["t"].add(o["q"][-1])
        for r in rows:
            seg = sc.ops[r["a"]:r["b"] + 1]
            print(f"{r['a']}\t{r['b']}\t{r['n']}\t{r['e']:.2f}\t{sum(1 for o in seg if o['name'].startswith('HMR'))}\t"
                  f"{max(o['live'] for o in seg)}\t{sorted(r['t'])}")
    elif mode == "values":
        ms = chain_series(sc.xs)
        full = (1 << sc.shots) - 1
        inv = {}
        for name, c in ms.items():
            if c in (0, full) or name.startswith("isqrt"):
                continue
            inv.setdefault(c, name)
            inv.setdefault(c ^ full, name)
        first, last, held = {}, {}, {}
        for i, cols in sc.states():
            for c in cols:
                nm = inv.get(c)
                if nm:
                    first.setdefault(nm, i)
                    last[nm] = i
                    held[nm] = held.get(nm, 0) + 1
        print("value\tfirst_op\tlast_op\tops_held")
        for nm in first:
            print(f"{nm}\t{first[nm]}\t{last[nm]}\t{held[nm]}")


if __name__ == "__main__":
    main()
