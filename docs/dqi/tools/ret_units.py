#!/usr/bin/env python3
"""Classify fused irregular bursts of a DQI netlist for a kernel search (lane dqi3, family C).

    .venv/bin/python docs/dqi/tools/ret_units.py <ranges.txt from gen_dqi_ranges> [--out units.tsv]

Each range is run symbolically by ksites.py's Sym (every wire an affine form of the range's entry
values plus ANDs of two entry forms). A range whose ANDs read no earlier AND's output is a quadratic
map s' = L s + c + Q(s): a formula search (dqi2's tools) can try to write Q with fewer ANDs. Prints,
per range: ANDs, operand dimensions, the number of wires whose quadratic part is nonzero, and for each
such wire the rank of its quadratic form's alternating matrix (an AND count lower bound for that
output alone is rank / 2); ranges where an AND feeds an AND are reported as nested. d = the dimension of the span of the outputs'
quadratic forms (mod linear forms) is a lower bound on the ANDs of any formula with the same outputs;
slack = ANDs - d is NOT a useful bound: a plain product of GF(2^12) has d = 12 and needs 42
(proved floor 34), so every product shows slack 30. Use it to list units, not to price them.
"""
import collections
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import ksites  # noqa: E402


def alt_rank(pairs):
    """Rank over GF(2) of the alternating matrix of sum a_k(s) b_k(s) (forms as bit masks, bit 0 = const)."""
    rows = collections.defaultdict(int)
    for a, b in pairs:
        a &= ~1
        b &= ~1
        ai = [i for i in range(a.bit_length()) if a >> i & 1]
        for i in ai:
            rows[i] ^= b        # x_i * (sum_j b_j x_j): row i gets b; symmetrize below
        bi = [j for j in range(b.bit_length()) if b >> j & 1]
        for j in bi:
            rows[j] ^= a
    # rows[i] has bit j set iff the coefficient of x_i x_j (i != j) is 1, counted from both sides;
    # diagonal terms (x_i^2 = x_i) are linear: clear them
    for i in list(rows):
        rows[i] &= ~(1 << i)
    basis = {}
    r = 0
    for v in rows.values():
        while v:
            p = v.bit_length() - 1
            if p in basis:
                v ^= basis[p]
            else:
                basis[p] = v
                r += 1
                break
    return r


def form_bits(a, b):
    """x-pair coefficients of the product of two forms (bit masks, bit 0 = const) as a set of (j, k), j < k."""
    a &= ~1
    b &= ~1
    ai = [i for i in range(a.bit_length()) if a >> i & 1]
    bi = [j for j in range(b.bit_length()) if b >> j & 1]
    out = set()
    for i in ai:
        for j in bi:
            if i != j:
                out ^= {(min(i, j), max(i, j))}
    return out


def span_dim(forms):
    """GF(2) rank of a list of quadratic forms (sets of (j, k) pairs)."""
    index = {}
    vecs = []
    for f in forms:
        v = 0
        for p in f:
            if p not in index:
                index[p] = len(index)
            v |= 1 << index[p]
        vecs.append(v)
    basis = {}
    r = 0
    for v in vecs:
        while v:
            h = v.bit_length() - 1
            if h in basis:
                v ^= basis[h]
            else:
                basis[h] = v
                r += 1
                break
    return r


def main():
    path = sys.argv[1]
    out = open(sys.argv[sys.argv.index("--out") + 1], "w") if "--out" in sys.argv else None
    tally = collections.Counter()
    for rid, rng in ksites.parse(path):
        first, end, depth, ops = rng
        s = ksites.Sym().run(ops, depth)
        n = sum(1 for o in ops if o[1].startswith("CCX"))
        if s.fault:
            kind = "nested"
            line = f"{rid}\t{first}\t{end}\t{n}\tnested\t{s.fault.split(' at ')[0]}"
        else:
            info, _ = ksites.analyze(rid, rng)
            per = []
            for w, mask in s.quad.items():
                if mask:
                    per.append(alt_rank([s.ands[i] for i in range(len(s.ands)) if mask >> i & 1]))
            kind = "quadratic"
            prods = [form_bits(a, b) for a, b in s.ands]
            outs = []
            for w, mask in s.quad.items():
                if mask:
                    f = set()
                    for i in range(len(s.ands)):
                        if mask >> i & 1:
                            f ^= prods[i]
                    outs.append(f)
            d = span_dim(outs)
            slack = n - d
            tally["slack Toffolis"] += slack
            line = (f"{rid}\t{first}\t{end}\t{n}\tquadratic\tdims {info.get('dimU')}x{info.get('dimV')}"
                    f"\ttargets {len(per)}\tmax rank/2 {max(per) // 2 if per else 0}\tspan d {d}\tslack {slack}")
        tally[kind] += 1
        tally[kind + " Toffolis"] += n
        print(line)
        if out:
            out.write(line + "\n")
    print(dict(tally))


if __name__ == "__main__":
    main()
