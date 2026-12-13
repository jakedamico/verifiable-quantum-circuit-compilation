#!/usr/bin/env python3
"""A pair table with garbage (target times2K~: t_i ^= g*d_i plus a quadratic function of the
scalars d_1, d_2 alone) made exact (target times2K) by the fewest extra ANDs.

    .venv/bin/python docs/dqi/tools/pairfix.py <table with garbage> > <exact table>

The garbage is what the table computes minus g*(d1, d2), output by output. Its degree-2 part is a
space of alternating forms in the 24 scalar bits; any basis of it made of rank-2 forms (u ^ v,
one AND u*v each) cancels it with as many ANDs as the space has dimensions. Linear leftovers are
cancelled by `lin` rows (CX only). The rows of the input table are copied unchanged; the new rows
follow. gen_dqi_kern check <exact table> is the proof.
"""
import itertools
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from gf import kmul  # noqa: E402

N_D = 24  # scalar bits (d1, d2)


def read(path):
    head, rows = [], []
    for line in open(path):
        p = line.split("#")[0].split()
        if p and p[0] == "and":
            rows.append(tuple(int(x, 16) for x in p[1:4]))
        elif p and p[0] == "lin":
            raise SystemExit("pairfix: lin rows in the input are not handled")
        else:
            head.append(line)
    return head, rows


def bits(x):
    return [i for i in range(x.bit_length()) if x >> i & 1]


def main():
    head, rows = read(sys.argv[1])
    n_in = 36
    # quadratic polynomial of every output bit, as alternating part (pairs i<j) and linear part
    def poly_of(rowlist):
        alt = [dict() for _ in range(24)]
        lin = [0] * 24
        for a, b, o in rowlist:
            for w in bits(o):
                for i in bits(a):
                    for j in bits(b):
                        if i == j:
                            lin[w] ^= 1 << i
                        else:
                            key = (min(i, j), max(i, j))
                            alt[w][key] = alt[w].get(key, 0) ^ 1
        return [{k for k, v in d.items() if v} for d in alt], lin
    alt_t, lin_t = poly_of(rows)
    # the target g*(d1, d2): outputs t1 (0-11) = g*d1, t2 (12-23) = g*d2; g = bits 24-35
    target = [set() for _ in range(24)]
    for i in range(12):          # g bit i
        for j in range(12):      # d bit j
            p = kmul(1 << i, 1 << j)
            for w in bits(p):
                target[w].add((j, 24 + i))          # d1 bit j times g bit i
                target[12 + w].add((12 + j, 24 + i))  # d2 bit j times g bit i
    garbage = [alt_t[w] ^ target[w] for w in range(24)]
    # every garbage pair must be between scalar bits
    for w in range(24):
        for i, j in garbage[w]:
            if j >= N_D:
                raise SystemExit(f"pairfix: output {w} differs from g*d by a term with g: not a garbage table")
    # alternating matrices (24 x 24 over the scalar bits), as row bitmasks
    def matrix(pairs):
        m = [0] * N_D
        for i, j in pairs:
            m[i] ^= 1 << j
            m[j] ^= 1 << i
        return tuple(m)
    mats = [matrix(garbage[w]) for w in range(24)]
    # span of the garbage matrices
    def flat(m):
        v = 0
        for i, r in enumerate(m):
            v |= r << (N_D * i)
        return v
    basis = {}
    def reduce(v, store=False):
        while v:
            p = v.bit_length() - 1
            if p in basis:
                v ^= basis[p]
            else:
                if store:
                    basis[p] = v
                return v
        return 0
    span = []
    for m in mats:
        if reduce(flat(m), store=True):
            span.append(m)
    dim = len(span)
    # rank-2 elements of the span: every combination of the span's basis (2^dim of them)
    def rank(m):
        rows_ = list(m)
        r = 0
        for col in range(N_D):
            piv = next((k for k in range(r, N_D) if rows_[k] >> col & 1), None)
            if piv is None:
                continue
            rows_[r], rows_[piv] = rows_[piv], rows_[r]
            for k in range(N_D):
                if k != r and rows_[k] >> col & 1:
                    rows_[k] ^= rows_[r]
            r += 1
        return r
    rank2 = []
    for mask in range(1, 1 << dim):
        m = [0] * N_D
        for k in range(dim):
            if mask >> k & 1:
                m = [x ^ y for x, y in zip(m, span[k])]
        if rank(m) == 2:
            rank2.append(tuple(m))
    # a basis of the span from rank-2 elements
    basis.clear()
    chosen = []
    for m in rank2:
        if reduce(flat(m), store=True):
            chosen.append(m)
    if len(chosen) != dim:
        raise SystemExit(f"pairfix: the garbage span has dimension {dim} but only {len(chosen)} independent rank-2 forms")
    # each rank-2 alternating matrix is u ^ v: rows are 0 except on span{u, v}; m = u v^T + v u^T
    def split(m):
        nz = [i for i in range(N_D) if m[i]]
        # m[i] = u_i v + v_i u; pick two independent nonzero rows as v and u (up to the plane)
        r1 = m[nz[0]]
        r2 = next(m[i] for i in nz if m[i] != r1 and m[i])
        # find u, v with m = u v^T + v u^T: u = r1, v = r2 works up to a change of basis of the plane;
        for u, v in ((r1, r2), (r1, r1 ^ r2), (r2, r1 ^ r2)):
            mm = [((u >> i & 1) * v) ^ ((v >> i & 1) * u) for i in range(N_D)]
            if tuple(mm) == m:
                return u, v
        raise SystemExit("pairfix: a rank-2 form did not split")
    pieces = [split(m) for m in chosen]
    # output masks: express every garbage matrix in the chosen basis
    tagbasis = {}
    for k, m in enumerate(chosen):
        v, tag = flat(m), 1 << k
        while v:
            p = v.bit_length() - 1
            if p in tagbasis:
                v ^= tagbasis[p][0]
                tag ^= tagbasis[p][1]
            else:
                tagbasis[p] = (v, tag)
                break
    out_masks = [0] * dim
    for w in range(24):
        v, tag = flat(mats[w]), 0
        while v:
            p = v.bit_length() - 1
            v ^= tagbasis[p][0]
            tag ^= tagbasis[p][1]
        for k in range(dim):
            if tag >> k & 1:
                out_masks[k] |= 1 << w
    new_rows = [(u, v, o) for (u, v), o in zip(pieces, out_masks) if o]
    # linear leftovers after the new rows: cancel with lin rows (diagonal terms and none else)
    alt_all, lin_all = poly_of(rows + new_rows)
    lin_rows = {}
    for w in range(24):
        for i in bits(lin_all[w]):
            lin_rows[1 << i] = lin_rows.get(1 << i, 0) | (1 << w)
    for line in head:
        if line.startswith("target"):
            sys.stdout.write("target times2K\n")
        elif line.startswith("kernel"):
            sys.stdout.write(line.rstrip() + "-exact\n")
        else:
            sys.stdout.write(line)
    sys.stdout.write(f"# + {len(new_rows)} ANDs that cancel the garbage (pairfix.py), and {len(lin_rows)} lin rows\n")
    for a, b, o in rows + new_rows:
        sys.stdout.write(f"and {a:x} {b:x} {o:x}\n")
    for a, o in sorted(lin_rows.items()):
        sys.stdout.write(f"lin {a:x} {o:x}\n")
    print(f"garbage span {dim}; {len(new_rows)} ANDs added: {len(rows) + len(new_rows)} in all", file=sys.stderr)


if __name__ == "__main__":
    main()
