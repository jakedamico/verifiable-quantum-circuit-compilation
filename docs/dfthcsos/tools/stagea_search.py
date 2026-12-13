#!/usr/bin/env python3
"""stagea_search.py: stage A's cover searched as a decomposition with K products (lane dqi2; item 0).

    stagea_search.py <cover.txt> <start_products.txt> --K K [--steps S] [--seed R] [--save out.txt]

The off-point tensor (stagea_dump.py) is covered by K products, each a low plane {y1, y2} on a fan-out
s: features y1 (x) s and y2 (x) s; their high parts are then solved linearly, so a set of products is a
cover exactly when the features' span F holds W. The search keeps K products and lowers the deficit
d = dim(W + F) - dim(F) (0 is a cover). A move takes a product out and puts in the product that lowers
the deficit most: its features in V = W + F_rest and independent of F_rest gain 2. Such planes are found
from the low side as in solve/stagea.h: for every low vector y, the fan-outs s with y (x) s in V are the
kernel of a c x b map (c = dim of V-perp), and a plane is a pair of low vectors whose kernels meet.
The start: the first K products of a cover file (lines "y1 y2 s"), e.g. the group law's.
Prints one JSON line per improvement and the final deficit.
"""
import json
import random
import sys


def load_cover(path):
    f = open(path)
    n, b, nb, npd = map(int, f.readline().split())
    rows = [int(f.readline().strip()[::-1], 2) for _ in range(nb)]
    return n, b, rows


def feature(y, s, n, b):
    v = 0
    for o in range(b):
        if (s >> o) & 1:
            v |= y << (n * o)
    return v


class Echelon:
    def __init__(self):
        self.piv = {}

    def reduce(self, v):
        while v:
            p = v.bit_length() - 1
            if p in self.piv:
                v ^= self.piv[p]
            else:
                return v
        return 0

    def add(self, v):
        v = self.reduce(v)
        if v:
            self.piv[v.bit_length() - 1] = v
            return True
        return False

    def dim(self):
        return len(self.piv)


def perp(basis_vecs, N):
    """A basis of the orthogonal complement of span(basis_vecs) in GF(2)^N."""
    piv = {}
    for v in basis_vecs:
        while v:
            p = v.bit_length() - 1
            if p in piv:
                v ^= piv[p]
            else:
                piv[p] = v
                break
    for p in sorted(piv):
        for q in list(piv):
            if q != p and (piv[q] >> p) & 1:
                piv[q] ^= piv[p]
    out = []
    for f in range(N):
        if f in piv:
            continue
        z = 1 << f
        for p, v in piv.items():
            if (v >> f) & 1:
                z |= 1 << p
        out.append(z)
    return out


def kernel24(rows, b):
    piv = {}
    for v in rows:
        while v:
            p = v.bit_length() - 1
            if p in piv:
                v ^= piv[p]
            else:
                piv[p] = v
                break
    for p in sorted(piv):
        for q in list(piv):
            if q != p and (piv[q] >> p) & 1:
                piv[q] ^= piv[p]
    out = []
    for f in range(b):
        if f in piv:
            continue
        z = 1 << f
        for p, v in piv.items():
            if (v >> f) & 1:
                z |= 1 << p
        out.append(z)
    return out


def main():
    a = sys.argv
    get = lambda f, d: a[a.index(f) + 1] if f in a else d
    n, b, W = load_cover(a[1])
    N = n * b
    start = [tuple(map(int, l.split())) for l in open(a[2]) if l.strip()]
    K = int(get("--K", str(len(start))))
    steps = int(get("--steps", "200"))
    rnd = random.Random(int(get("--seed", "1")))
    prods = list(start[:K])

    def feats_of(ps):
        out = []
        for y1, y2, s in ps:
            if y1:
                out.append(feature(y1, s, n, b))
            if y2:
                out.append(feature(y2, s, n, b))
        return out

    def deficit(ps):
        F = Echelon()
        for v in feats_of(ps):
            F.add(v)
        V = Echelon()
        for v in list(F.piv.values()) + W:
            V.add(v)
        return V.dim() - F.dim()

    d = deficit(prods)
    print(json.dumps({"start_K": K, "deficit": d}), flush=True)
    mask = (1 << n) - 1
    for step in range(steps):
        if d == 0:
            break
        p = rnd.randrange(K)
        rest = prods[:p] + prods[p + 1:]
        F = Echelon()
        for v in feats_of(rest):
            F.add(v)
        V = Echelon()
        for v in list(F.piv.values()) + W:
            V.add(v)
        d_rest = V.dim() - F.dim()
        phi = perp(list(V.piv.values()), N)
        c = len(phi)
        # per low vector: the fan-outs s with y (x) s in V (kernel of the c x b map)
        sl = [[(ph >> (n * o)) & mask for o in range(b)] for ph in phi]
        rowsY = {}
        for y in range(1, 1 << n):
            r = []
            for j in range(c):
                v = 0
                for o in range(b):
                    if bin(sl[j][o] & y).count('1') & 1:
                        v |= 1 << o
                r.append(v)
            rowsY[y] = r
        withK = [y for y in range(1, 1 << n) if kernel24(rowsY[y], b)]
        best = None
        # planes: pairs of low vectors with a common fan-out, features independent of F_rest
        rnd.shuffle(withK)
        for i, y1 in enumerate(withK[:400]):
            for y2 in withK[i + 1:i + 60]:
                if y1 == y2:
                    continue
                ker = kernel24(rowsY[y1] + rowsY[y2], b)
                if not ker:
                    continue
                s = 0
                while s == 0:
                    s = 0
                    for z in ker:
                        if rnd.random() < 0.5:
                            s ^= z
                f1, f2 = feature(y1, s, n, b), feature(y2, s, n, b)
                G = Echelon()
                G.piv = dict(F.piv)
                g = G.add(f1) + G.add(f2)
                if g == 2:
                    best = (y1, y2, s)
                    break
            if best:
                break
        if best:
            new = rest + [best]
            d_new = d_rest - 2
        else:
            continue
        if d_new <= d:
            prods, d = new, d_new
            print(json.dumps({"step": step, "deficit": d, "c": c, "low_vectors_with_fanouts": len(withK)}), flush=True)
    if "--save" in a:
        with open(get("--save", None), "w") as f:
            for y1, y2, s in prods:
                f.write(f"{y1} {y2} {s}\n")
    print(json.dumps({"K": K, "final_deficit": d}))


if __name__ == "__main__":
    main()
