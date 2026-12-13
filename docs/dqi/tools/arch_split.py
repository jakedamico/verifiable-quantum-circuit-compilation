#!/usr/bin/env python3
"""arch_split.py: brief 7's first experiment, the split chain (lane dqi2, Dec 4).

    .venv/bin/python docs/dqi/tools/arch_split.py [--shots 1000] [--weights 35,34,31,20,3] [--seed 1]

The base's extract is the one-row Schur (Thiele) recursion on the Frobenius-Hermitian Loewner matrix
L_ij = (v_i + conj v_j)/(alpha_i + conj alpha_j) (cf_model.py's architecture: nodes alpha_i = 2i + y in L,
q_i = x^2 + x + kappa_i). Step i takes the head h_i = a_i + b_i x (a_i, b_i in K) from f_i(alpha_i) and
updates every later node j by f_j <- q_i(alpha_j) / (f_j + h_i(alpha_j)); projectively the one quantum
product a pair is h_i(alpha_j) d_j, an L x L product, because the per-pair multiplier
m_ij = h_i(alpha_j) = a_i + b_i alpha_j is an element of L.

The split lead (brief 7, direction 1; Delsarte-Genin 1986, Bistritz-Lev-Ari-Kailath 1989): their gain is the move from
the scattering domain (forward and backward predictors, two rows coupled by a reflection coefficient) to the immittance
domain (one row, a three-term recursion with real coefficients). The base is already there. In projective form,
f_i(alpha_j) = N_j / D_j with N' = q_ij D, D' = N + m_ij D, so at every node j

    D^(i+1) = h_i(alpha_j) D^(i) + q_{i-1}(alpha_j) D^(i-1),     D^(-1) = 1, D^(0) = v_j, q_{-1} = 1,

a three-term recursion whose coefficient polynomials are real (in K[x]): h_i = a_i + b_i x carries the step's data, and
q_{i-1}(alpha_j) = kappa_{i-1} + kappa_j is a classical element of K. This is the immittance three-term recursion of
the Thiele (Stieltjes-type) fraction of f_0 = 1/r, in its one-row form (the second generator of the Loewner matrix is the
conjugate of the first, free in characteristic 2). What the split algorithms make real is the coefficient polynomial;
its value at a node off the real axis is not real. Here the per-pair multiplier m_ij = h_i(alpha_j) = a_i + b_i alpha_j.

Exact statement: 1 and alpha_j are a K-basis of L, so m_ij / m_i'j' is in K iff a_i b_i' = a_i' b_i, i.e. iff the two
heads have the same ratio t = a/b, whatever the nodes. So the multipliers at a node lie in one K-line s_j K (a K x L
pair after a classical rescaling) only if t_i is the same for every step and every input. And the step's two data words
cannot both be moved off the pair by rescaling: with monic heads (t_i + x, one K x L product t_i D, alpha_j D linear)
the partial numerator becomes lambda_{i-1} q with lambda_{i-1} = 1/(b_{i-1} b_i) quantum, a second K x L product; a
per-step common scale sigma_i of D satisfies only one of the two conditions (sigma_{i+1} = sigma_i for the first,
sigma_{i+1}/sigma_{i-1} = b_{i-1} b_i for the second). For fixed alpha_j the map ((a, b), D) -> (a + b alpha_j) D is
the L x L product itself, so a pair costs one L x L (99) or two K x L (168), never one K x L (84).

Measured here, on random error patterns at each weight:
 (a) the three-term form decodes exactly (heads from node i: f_i(alpha_i) = q_{i-1}(alpha_i) D_i^(i-1) / D_i^(i), one
     division a node; synthesis from the tail as cf_model), and its multipliers: how often b_i = 0, how often two
     multipliers at one node have their ratio in K (generic: 1 in 4097) and in which subfield of L every multiplier
     and every ratio lies (smallest GF(2^d), d | 24);
 (b) the recursion that does have K coefficients: the three-term recurrence of the polynomials orthogonal for the
     error measure mu = sum_k e_k delta_{x_k} (moments: the syndromes S_m = sum e_k x_k^m),
     p_{k+1} = (x + beta_k) p_k + gamma_k p_{k-1}, beta_k, gamma_k in K. Measured: whether p_w is the locator and how
     often it breaks down (a zero <p_k, p_k>). It is the Hankel (Lanczos) route: its coefficients need <x p_k, p_k> and
     <p_k, p_k>, i.e. the moments or modified moments, a second row (headroom 2.1; B1 in-place BM, closed).
Nothing is built; a classical model on field elements.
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
K0 = 2048


def kmul(a, b):
    return EXP[LOG[a] + LOG[b]] if a and b else 0


def kinv(a):
    return EXP[ORD - LOG[a]] if a else 0


def lmul(a, b):
    p00, p11 = kmul(a[0], b[0]), kmul(a[1], b[1])
    cross = kmul(a[0] ^ a[1], b[0] ^ b[1]) ^ p00 ^ p11
    return (p00 ^ kmul(p11, K0), cross ^ p11)


def linv(a):
    n = kmul(a[0], a[0]) ^ kmul(a[0], a[1]) ^ kmul(kmul(a[1], a[1]), K0)
    ni = kinv(n)
    return (kmul(a[0] ^ a[1], ni), kmul(a[1], ni))


def in_K(a):
    return a[1] == 0


def lpow2(a, k):
    for _ in range(k):
        a = lmul(a, a)
    return a


def subfield_degree(a):
    """The smallest d | 24 with a in GF(2^d) (a^(2^d) = a). GF(2^12) = K and GF(2^8) are the maximal subfields of
    GF(2^24), so an element in neither is generic (d = 24) after one test and 8 squarings."""
    in12, in8 = in_K(a), lpow2(a, 8) == a
    if not in12 and not in8:
        return 24
    for d in (1, 2, 3, 4, 6, 8, 12):
        if lpow2(a, d) == a:
            return d


def peval_K(p, x):
    acc = 0
    for c in reversed(p):
        acc = kmul(acc, x) ^ c
    return acc


def weights(xs, es, n_nodes=35):
    kappa = [kmul(2 * i, 2 * i) ^ (2 * i) ^ K0 for i in range(n_nodes)]
    P = [1]
    for i in range(n_nodes):
        q = [kappa[i], 1, 1]
        out = [0] * (len(P) + 2)
        for s, a in enumerate(P):
            for t, b in enumerate(q):
                out[s + t] ^= kmul(a, b)
        P = out
    return kappa, [kmul(kmul(e, x), peval_K(P, x)) for e, x in zip(es, xs)]


def pmulK(p, q):
    out = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        if a:
            for j, b in enumerate(q):
                out[i + j] ^= kmul(a, b)
    return out


def three_term(xs, es, n_nodes=35):
    """The chain as the three-term recursion D^(i+1) = h_i(alpha_j) D^(i) + q_{i-1}(alpha_j) D^(i-1), one L x L
    product a pair (the q term is a classical K constant times D: linear). Returns (decoded exactly, heads,
    multipliers per node, pairs, divisions)."""
    kappa, ws = weights(xs, es, n_nodes)
    v = []
    for i in range(n_nodes):
        acc = (0, 0)
        for w, x in zip(ws, xs):
            t = lmul((w, 0), linv((2 * i ^ x, 1)))
            acc = (acc[0] ^ t[0], acc[1] ^ t[1])
        v.append(acc)
    Dm = [(1, 0)] * n_nodes          # D^(i-1)
    D = list(v)                      # D^(i)
    qprev = [1] * n_nodes            # q_{i-1}(alpha_j); q_{-1} = 1
    heads, mult = [], {j: [] for j in range(n_nodes)}
    pairs = divisions = 0
    for i in range(n_nodes):
        if D[i] == (0, 0):
            return False, heads, mult, pairs, divisions       # a pole at node i (not handled by the model)
        f = lmul(lmul((qprev[i], 0), Dm[i]), linv(D[i]))    # f_i(alpha_i)
        divisions += 1
        c1 = f[1]
        a, b = f[0] ^ kmul(c1, 2 * i), c1
        heads.append((a, b))
        later = range(i + 1, n_nodes)
        if all(lmul((qprev[j], 0), Dm[j]) == lmul((a ^ kmul(b, 2 * j), b), D[j]) for j in later):
            break                                             # f_i = h_i exactly: the fraction ends
        for j in later:
            m = (a ^ kmul(b, 2 * j), b)                       # h_i(alpha_j), generic in L
            mult[j].append(m)
            pairs += 1
            t = lmul(m, D[j])
            u = lmul((qprev[j], 0), Dm[j])                    # classical K constant: linear
            Dm[j], D[j] = D[j], (t[0] ^ u[0], t[1] ^ u[1])
            qprev[j] = kappa[i] ^ kappa[j]
    # synthesis from the tail (cf_model), then the checks
    qpoly = [[kappa[i], 1, 1] for i in range(n_nodes)]
    N, B = [heads[-1][0], heads[-1][1]], [1]
    for i in range(len(heads) - 2, -1, -1):
        h = [heads[i][0], heads[i][1]]
        hn, qb = pmulK(h, N), pmulK(qpoly[i], B)
        n = max(len(hn), len(qb))
        N, B = [(hn[k] if k < len(hn) else 0) ^ (qb[k] if k < len(qb) else 0) for k in range(n)], N
    while len(N) > 1 and N[-1] == 0:
        N = N[:-1]
    B, N = N, B                      # 1/r = N/B: the locator is the numerator
    while len(B) > 1 and B[-1] == 0:
        B = B[:-1]
    ok = len(B) - 1 == len(xs) and all(peval_K(B, x) == 0 for x in xs)
    Bd = [B[k] if k % 2 else 0 for k in range(1, len(B))]
    for w, x in zip(ws, xs):
        bd = peval_K(Bd, x)
        if bd == 0 or kmul(peval_K(N, x), kinv(bd)) != w:
            ok = False
    return ok, heads, mult, pairs, divisions


def orthogonal(xs, es, w):
    """The three-term recurrence of the polynomials orthogonal for mu = sum e_k delta_{x_k}, from the
    moments (the syndromes). Returns (p_w is the locator, breakdown, coefficients all in K)."""
    def ip(p, q):   # <p, q> = sum e_k p(x_k) q(x_k)
        s = 0
        for e, x in zip(es, xs):
            s ^= kmul(e, kmul(peval_K(p, x), peval_K(q, x)))
        return s
    pm, p = [0], [1]
    nprev = None
    for k in range(w):
        nk = ip(p, p)
        if nk == 0:
            return False, True, True
        xp = [0] + p
        beta = kmul(ip(xp, p), kinv(nk))
        gamma = kmul(nk, kinv(nprev)) if nprev else 0
        nxt = [0] * (len(p) + 1)
        for i, c in enumerate(xp):
            nxt[i] ^= c
        for i, c in enumerate(p):
            nxt[i] ^= kmul(beta, c)
        for i, c in enumerate(pm):
            nxt[i] ^= kmul(gamma, c)
        pm, p, nprev = p, nxt, nk
    ok = all(peval_K(p, x) == 0 for x in xs) and len(p) - 1 == w
    return ok, False, True   # beta, gamma are K-valued by construction


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", type=int, default=1000)
    ap.add_argument("--weights", default="35,34,31,20,3")
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    tot_pairs = None
    for w in [int(t) for t in a.weights.split(",")]:
        heads_b0 = heads_all = 0
        ratio_in_K = ratio_all = 0
        op_ok = op_break = 0
        tt_ok = 0
        sub_m, sub_r = {}, {}
        tvals = set()
        per_node = {j: [] for j in range(35)}
        for _ in range(a.shots):
            pos = rng.sample(range(ORD), w)
            xs = [EXP[j] for j in pos]
            es = [rng.randrange(1, ORD + 1) for _ in pos]
            ok, heads, mult, pairs, divs = three_term(xs, es)
            tt_ok += ok
            if w == 35:
                tot_pairs = (pairs, divs)
            heads_all += len(heads)
            heads_b0 += sum(1 for (_, b) in heads if b == 0)
            tvals.update(kmul(ah, kinv(bh)) for (ah, bh) in heads if bh)
            for j, ms in mult.items():
                for m in ms:
                    d = subfield_degree(m)
                    sub_m[d] = sub_m.get(d, 0) + 1
                if ms:
                    per_node[j].append(ms[rng.randrange(len(ms))])
            ok, br, _ = orthogonal(xs, es, w)
            op_ok += ok
            op_break += br
        # one fixed K-line per node? ratios of two multipliers at one node, across inputs
        for j, ms in per_node.items():
            for t in range(1, len(ms)):
                m, m2 = ms[t - 1], ms[t]
                if m == (0, 0) or m2 == (0, 0):
                    continue
                ratio_all += 1
                r = lmul(m, linv(m2))
                ratio_in_K += in_K(r)
                d = subfield_degree(r)
                sub_r[d] = sub_r.get(d, 0) + 1
        print(f"weight {w}: three-term chain decodes {tt_ok} of {a.shots} exactly; heads with b = 0: {heads_b0} "
              f"of {heads_all}; distinct head ratios t = a/b: {len(tvals)} of 4096; multipliers by subfield "
              f"GF(2^d): {dict(sorted(sub_m.items()))}; ratios of two at one node in K: {ratio_in_K} of {ratio_all} "
              f"(generic 1 in 4097), by subfield {dict(sorted(sub_r.items()))}; orthogonal recurrence (K "
              f"coefficients, Hankel route): locator {op_ok} of {a.shots}, breakdowns {op_break}")
    if tot_pairs:
        p, dv = tot_pairs
        print(f"priced, extract one way at weight 35 ({p} pairs, {dv} divisions): the base's form {p} x 99 = "
              f"{p * 99:,}; monic heads (two K x L a pair) {p} x 168 = {p * 168:,} (+{p * 69:,}); the hoped-for "
              f"one K x L a pair {p} x 84 = {p * 84:,} (-{p * 15:,}) and one K x K {p} x 42 = {p * 42:,} "
              f"(-{p * 57:,}): unreachable, the pair is an L x L product")

if __name__ == "__main__":
    main()
