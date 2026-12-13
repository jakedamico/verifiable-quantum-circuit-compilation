#!/usr/bin/env python3
"""A word-level model of the public decoder architecture, to check the algebra the headroom map
prices and to count its field operations.

    .venv/bin/python docs/dqi/tools/cf_model.py [--shots 200] [--weight 35] [--seed 1]

The architecture (James Day's, as the public sources describe it; docs/dqi/headroom.md section 1.4):
  nodes     alpha_i = 2i + y in L = K[y]/(y^2 + y + K0), K = GF(2^12) mod 0x1053, i = 0..34
  q_i(x)    = x^2 + x + kappa_i, the minimal polynomial of alpha_i;  P = prod q_i (degree 70)
  values    v_i = r(alpha_i),  r(z) = sum_k w_k / (z - x_k),  w_k = e_k x_k P(x_k)   (linear in S)
  extract   f_0 = 1/r;  head h_i = the linear polynomial with h_i(alpha_i) = f_i(alpha_i);
            f_{i+1} = q_i / (f_i - h_i)                    (35 heads of two K-words: 70 words)
            For weight w the function f_{w-1} is exactly linear, so the fraction ends after w heads
            (the model stops there; a circuit runs all 35 steps and needs pole logic for w < 35).
  synthesis from the tail:  (N, B) <- (h_i N + q_i B, N)   => 1/r = N / B: N is the error locator
  convert   C = N / B' mod B  (not modelled: priced from the public profiles)

This is a classical model on field elements. It is not a circuit and builds nothing.
It checks, per random error pattern, that B vanishes exactly on the error positions and that
N(x_k)/B'(x_k) = w_k, and it counts operations in both formulations of extract:
  affine      one L-inversion per (head, later node) pair
  projective  one L-product per (head, later node) pair, one division per node
"""
import argparse
import random

MOD, DEG, ORD = 0x1053, 12, 4095
EXP, LOG = [0] * (2 * ORD), [0] * (ORD + 1)
_x = 1
for _i in range(ORD):
    EXP[_i] = _x
    LOG[_x] = _i
    _x <<= 1
    if _x >> DEG:
        _x ^= MOD
for _i in range(ORD, 2 * ORD):
    EXP[_i] = EXP[_i - ORD]

COUNT = {"Kmul": 0, "Kinv": 0, "Lmul": 0, "Linv": 0}


def kmul(a, b):
    return EXP[LOG[a] + LOG[b]] if a and b else 0


def kinv(a):
    return EXP[ORD - LOG[a]] if a else 0


K0 = 2048  # y^2 + y + K0 irreducible over K iff Tr(K0) = 1 (checked in main)


# L = K[y]/(y^2+y+K0); an element is (c0, c1) = c0 + c1 y
def lmul(a, b, count=True):
    if count:
        COUNT["Lmul"] += 1
    p00, p11 = kmul(a[0], b[0]), kmul(a[1], b[1])
    cross = kmul(a[0] ^ a[1], b[0] ^ b[1]) ^ p00 ^ p11
    return (p00 ^ kmul(p11, K0), cross ^ p11)


def linv(a, count=True):
    if count:
        COUNT["Linv"] += 1
    n = kmul(a[0], a[0]) ^ kmul(a[0], a[1]) ^ kmul(kmul(a[1], a[1]), K0)  # norm a * conj(a)
    ni = kinv(n)
    return (kmul(a[0] ^ a[1], ni), kmul(a[1], ni))  # conj(a) / norm; 0 -> 0


def ladd(a, b):
    return (a[0] ^ b[0], a[1] ^ b[1])


def peval_L(p, a):
    """K-polynomial p (list, low first) at a in L. Linear in p: free in a circuit."""
    acc = (0, 0)
    for c in reversed(p):
        acc = lmul(acc, a, count=False)
        acc = (acc[0] ^ c, acc[1])
    return acc


def peval_K(p, x):
    acc = 0
    for c in reversed(p):
        acc = kmul(acc, x) ^ c
    return acc


def pmul(p, q, count_as=None):
    out = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        if a:
            for j, b in enumerate(q):
                out[i + j] ^= kmul(a, b)
    if count_as:
        COUNT["Kmul"] += count_as
    return out


def padd(p, q):
    n = max(len(p), len(q))
    return [(p[i] if i < len(p) else 0) ^ (q[i] if i < len(q) else 0) for i in range(n)]


def trim(p):
    while len(p) > 1 and p[-1] == 0:
        p = p[:-1]
    return p


def run(weight, rng, n_nodes=35):
    nodes = [(2 * i, 1) for i in range(n_nodes)]
    kappa = [kmul(2 * i, 2 * i) ^ (2 * i) ^ K0 for i in range(n_nodes)]
    qpoly = [[kappa[i], 1, 1] for i in range(n_nodes)]
    P = [1]
    for q in qpoly:
        P = pmul(P, q)
    pos = rng.sample(range(ORD), weight)
    xs = [EXP[j] for j in pos]
    es = [rng.randrange(1, ORD + 1) for _ in pos]
    ws = [kmul(kmul(e, x), peval_K(P, x)) for e, x in zip(es, xs)]
    # node values (linear in the syndromes; computed here from the error pattern)
    v = []
    for a in nodes:
        acc = (0, 0)
        for w, x in zip(ws, xs):
            acc = ladd(acc, lmul((w, 0), linv((a[0] ^ x, a[1]), count=False), count=False))
        v.append(acc)
    # extract, affine form: f_j <- q_i(alpha_j) / (f_j - h_i(alpha_j)) for every later node j
    f = [linv(x, count=False) for x in v]   # the fraction of 1/r
    heads = []
    zero_div = 0
    for i in range(n_nodes):
        c1 = f[i][1]                      # f_i(alpha_i) = c0 + c1*y = a + b*(2i + y)
        a, b = f[i][0] ^ kmul(c1, 2 * i), c1
        heads.append((a, b))
        ds = []
        for j in range(i + 1, n_nodes):
            hj = (a ^ kmul(b, 2 * j), b)  # h_i(alpha_j): linear in the head, free
            ds.append(ladd(f[j], hj))
        if ds and all(d == (0, 0) for d in ds):
            break                         # f_i was exactly linear: the fraction ends here
        for j, d in zip(range(i + 1, n_nodes), ds):
            if d == (0, 0):
                zero_div += 1
            qij = (kappa[i] ^ kappa[j], 0)  # q_i(alpha_j) = kappa_i + kappa_j: a constant
            f[j] = lmul(qij, linv(d, count=False), count=False)
    n_heads = len(heads)
    pairs = n_nodes * (n_nodes - 1) // 2
    # synthesis from the tail
    N, B = [heads[-1][0], heads[-1][1]], [1]
    synth_products = 0
    for i in range(n_heads - 2, -1, -1):
        h = [heads[i][0], heads[i][1]]
        N, B = padd(pmul(h, N), pmul(qpoly[i], B)), N
    for m in range(2, n_nodes + 1):       # the full 35-step schedule a circuit runs
        synth_products += m + 1           # (a + b x) * N, len(N) = m, at m + 1 points
    N, B = trim(B), trim(N)               # 1/r = N/B: the locator is the numerator; rename
    # from here on B is the locator and N the numerator of r
    # checks
    ok_roots = all(peval_K(B, x) == 0 for x in xs)
    Bd = [B[i] if i % 2 else 0 for i in range(1, len(B))]  # formal derivative in characteristic 2
    ok_vals = True
    lead = B[-1]
    for w, x in zip(ws, xs):
        bd = peval_K(Bd, x)
        if bd == 0 or kmul(peval_K(N, x), kinv(bd)) != w:
            ok_vals = False
    return {
        "ok": ok_roots and ok_vals and len(B) - 1 == weight,
        "ok_roots": ok_roots, "deg_B": len(B) - 1, "deg_N": len(N) - 1, "heads": n_heads,
        "pairs": pairs, "synth_products": synth_products, "zero_div": zero_div, "lead": lead,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", type=int, default=200)
    ap.add_argument("--weight", type=int, default=35)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    tr = 0
    t = K0
    for _ in range(DEG):
        tr ^= t
        t = kmul(t, t)
    assert tr == 1, "y^2 + y + K0 must be irreducible"
    rng = random.Random(a.seed)
    good = bad = zero = 0
    last = None
    degs = {}
    for _ in range(a.shots):
        r = run(a.weight, rng)
        last = r
        good += r["ok"]
        bad += not r["ok"]
        zero += r["zero_div"] > 0
        degs[r["deg_B"]] = degs.get(r["deg_B"], 0) + 1
    print(f"weight {a.weight}: {good} of {a.shots} patterns decoded exactly "
          f"(B vanishes on the error positions, deg B = weight, N/B' = w at every root); "
          f"{bad} not; {zero} with a zero denominator in extract")
    print(f"  deg B seen: {degs}")
    print(f"  per pattern: (head, later node) pairs {last['pairs']}; synthesis products "
          f"{last['synth_products']} K-products (len(N)+1 per step)")
    p, s = last["pairs"], last["synth_products"]
    print(f"  priced: affine extract {p} x 192 = {p * 192:,}; projective extract {p} x 99 = {p * 99:,} "
          f"(+35 divisions at 325 = {35 * 325:,}); synthesis {s} x 42 = {s * 42:,}")


if __name__ == "__main__":
    main()
