#!/usr/bin/env python3
"""The cross-file table: two public invsqrt files compared interval by interval between
the instructions where they hold the same values.

    .venv/bin/python -I docs/invsqrt/tools/xfile.py cuts <scanA> <scanB> [--all] [--map]
    .venv/bin/python -I docs/invsqrt/tools/xfile.py wires <scan> <first> <last>
    .venv/bin/python -I docs/invsqrt/tools/xfile.py near  <scanA> <scanB> <A instruction> [...]
    .venv/bin/python -I docs/invsqrt/tools/xfile.py live  <scan> <cuts.json>

Both scans come from `gen_invsqrt_pubscan ... --inputs common`, so shot s is the same x
in both. A cut is an instruction after which the condition stack is empty. Its signature
is the multiset of the nonzero wire columns: which values the circuit holds, not on which
wires. Two files agree at a pair of cuts with one signature. `cuts` finds the longest
chain of such pairs in order and prints, for every interval between neighbours in the
chain where the two files spend different Toffolis (or every interval with --all):

    A's instructions, B's instructions, Toffolis a shot in each (as executed on the
    scan's inputs), the most wires live inside the interval in each, the wires each
    touches, and the classical bits that cross the interval's ends in each (written
    before and read inside, written inside and read after): an interval with no crossing
    bits and no more wires than the base has free is a transplant as it stands.

2,048 inputs suggest that two states agree; only an all-x run or a proof of the block
shows it. `wires` lists, for one file and one instruction range, the wires touched and
the live count along it. `near` finds, for an instruction of A, the cuts of B whose values
are closest to A's there (values in common less values only one of them holds), for files
that never agree exactly because one holds a wire more. `live` gives, per phase of a cuts
file, how many instructions run at each live-wire count: where a file has wires free.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scanlib import Scan, TOF  # noqa: E402


def cut_signatures(sc):
    """[(instruction, signature, columns)] for the last instruction of every run of
    instructions that leave the same values with an empty condition stack."""
    out = []
    sig = None
    cur = None
    for i, cols in sc.states():
        op = sc.ops[i]
        if sc.delta.get(i) or sig is None:
            cur = tuple(sorted(c for c in cols if c))
            sig = hash(cur)
        depth_after = op["depth"] + (1 if op["name"] == "PUSH_CONDITION" else 0)
        if depth_after != 0:
            continue
        if out and out[-1][1] == sig and out[-1][3] == i - 1:
            out[-1] = (i, sig, cur, i)
        else:
            out.append((i, sig, cur, i))
    return [(i, s, c) for i, s, c, _ in out]


def longest_chain(pairs):
    """The longest sequence of (i, j) increasing in both, by patience sorting."""
    pairs = sorted(pairs, key=lambda p: (p[0], -p[1]))
    import bisect
    tails, tail_idx, prev = [], [], [None] * len(pairs)
    for n, (_, j) in enumerate(pairs):
        k = bisect.bisect_left(tails, j)
        if k == len(tails):
            tails.append(j)
            tail_idx.append(n)
        else:
            tails[k] = j
            tail_idx[k] = n
        prev[n] = tail_idx[k - 1] if k else None
    chain = []
    n = tail_idx[-1] if tail_idx else None
    while n is not None:
        chain.append(pairs[n])
        n = prev[n]
    return chain[::-1]


def interval(sc, first, last):
    """Costs and footprint of instructions first..last inclusive."""
    tof = 0.0
    written = 0
    live = 0
    wires = set()
    bits_written, bits_read = set(), set()
    for op in sc.ops[first:last + 1]:
        if op["name"] in TOF:
            tof += op["exec"]
            written += 1
        live = max(live, op["live"])
        wires.update(op["q"])
        if op["bc"] is not None:
            bits_read.add(op["bc"])
        if op["b0"] is not None:
            bits_written.add(op["b0"])
    return dict(tof=tof, written=written, live=live, wires=wires, bw=bits_written, br=bits_read)


def bit_use(sc):
    """bit -> (first instruction that writes it, last instruction that reads it)."""
    first_w, last_r = {}, {}
    for op in sc.ops:
        if op["b0"] is not None:
            first_w.setdefault(op["b0"], op["i"])
        if op["bc"] is not None:
            last_r[op["bc"]] = op["i"]
    return first_w, last_r


def crossing(sc, iv, first, last, use):
    first_w, last_r = use
    into = sum(1 for b in iv["br"] if first_w.get(b, first) < first)
    out = sum(1 for b in iv["bw"] if last_r.get(b, -1) > last)
    return into, out


def fmt_wires(ws):
    return ",".join(str(w) for w in sorted(ws))


def main():
    mode = sys.argv[1]
    if mode == "wires":
        sc = Scan(sys.argv[2])
        a, b = int(sys.argv[3]), int(sys.argv[4])
        iv = interval(sc, a, b)
        print(f"instructions {a}..{b}: {iv['tof']:.2f} Toffolis a shot ({iv['written']} written), "
              f"most wires live {iv['live']}, wires touched ({len(iv['wires'])}): {fmt_wires(iv['wires'])}")
        return
    if mode == "live":
        import json
        sc = Scan(sys.argv[2])
        cuts = json.load(open(sys.argv[3]))
        bounds = [c[1] for c in cuts] + [len(sc.ops)]
        print("phase\tfirst\tlast\tTof\tmin live\tmax live\tinstructions at max, max-1, max-2, fewer")
        for (name, a), b in zip(cuts, bounds[1:]):
            lv = [op["live"] for op in sc.ops[a:b]]
            top = max(lv)
            hist = [sum(1 for v in lv if v == top - d) for d in range(3)]
            iv = interval(sc, a, b - 1)
            print(f"{name}\t{a}\t{b - 1}\t{iv['tof']:.2f}\t{min(lv)}\t{top}\t{hist[0]}, {hist[1]}, {hist[2]}, {len(lv) - sum(hist)}")
        return
    if mode == "near":
        A, B = Scan(sys.argv[2]), Scan(sys.argv[3])
        if A.xs != B.xs:
            sys.exit("the two scans are not on the same inputs: scan both with --inputs common")
        targets = [int(v) for v in sys.argv[4:]]
        want = {}
        for i, cols in A.states():
            if i in targets:
                want[i] = set(c for c in cols if c)
        best = {t: [] for t in targets}
        for j, _, cols in cut_signatures(B):
            sb = set(cols)
            for t in targets:
                common = len(want[t] & sb)
                score = common - len(want[t] ^ sb)
                best[t].append((score, common, len(want[t]), len(sb), j))
        for t in targets:
            top = sorted(best[t], key=lambda r: (-r[0], r[4]))[:4]
            print(f"A {t} ({len(want[t])} values): " + "; ".join(
                f"B {j}: {common} in common of {nb} (score {score})" for score, common, na, nb, j in top))
        return
    A, B = Scan(sys.argv[2]), Scan(sys.argv[3])
    show_all = "--all" in sys.argv
    show_map = "--map" in sys.argv
    if A.xs != B.xs:
        sys.exit("the two scans are not on the same inputs: scan both with --inputs common")
    ca, cb = cut_signatures(A), cut_signatures(B)
    where_b = {}
    for j, s, _ in cb:
        where_b.setdefault(s, []).append(j)
    cols_a = {i: c for i, _, c in ca}
    pairs = [(i, j) for i, s, _ in ca for j in where_b.get(s, ())]
    chain = longest_chain(pairs)
    ua, ub = bit_use(A), bit_use(B)
    print(f"# A {A.sha[:12]} ({A.nq} wires, {len(A.ops)} instructions, {len(ca)} cuts); "
          f"B {B.sha[:12]} ({B.nq} wires, {len(B.ops)} instructions, {len(cb)} cuts); "
          f"{len(chain)} cuts in common")
    print("A first\tA last\tB first\tB last\tTof A\tTof B\tB - A\tlive A\tlive B\twires A\twires B\tbits in/out A\tbits in/out B")
    pa, pb = -1, -1
    tot_a = tot_b = 0.0
    same_a = same_b = 0.0
    n_same = 0
    for i, j in chain + [(len(A.ops) - 1, len(B.ops) - 1)]:
        if i <= pa and j <= pb:
            continue
        ia = interval(A, pa + 1, i)
        ib = interval(B, pb + 1, j)
        tot_a += ia["tof"]
        tot_b += ib["tof"]
        if abs(ia["tof"] - ib["tof"]) < 0.005 and not show_all:
            same_a += ia["tof"]
            same_b += ib["tof"]
            n_same += 1
        else:
            xa = crossing(A, ia, pa + 1, i, ua)
            xb = crossing(B, ib, pb + 1, j, ub)
            print(f"{pa + 1}\t{i}\t{pb + 1}\t{j}\t{ia['tof']:.2f}\t{ib['tof']:.2f}\t{ib['tof'] - ia['tof']:+.2f}\t"
                  f"{ia['live']}\t{ib['live']}\t{len(ia['wires'])}\t{len(ib['wires'])}\t{xa[0]}/{xa[1]}\t{xb[0]}/{xb[1]}")
            if show_map:
                print(f"#   A wires: {fmt_wires(ia['wires'])}")
                print(f"#   B wires: {fmt_wires(ib['wires'])}")
        pa, pb = i, j
    print(f"# {n_same} intervals at equal cost: {same_a:.2f} Toffolis in each")
    print(f"# totals: A {tot_a:.2f}, B {tot_b:.2f}, B - A {tot_b - tot_a:+.2f}")
    _ = cols_a


if __name__ == "__main__":
    main()
