#!/usr/bin/env python3
"""Own arithmetic behind docs/dqi/headroom.md: the score formula, the weight law, the
exchange rates and the code bounds on multiplier rank.

    .venv/bin/python docs/dqi/tools/floors.py

Everything is computed from the verifier's own formulas (data/verifiers/dqi/verify_submission_dqi.py:
repetition_overhead, clopper_pearson_upper_bound, optimal_dqi_weights), re-implemented here so the
script needs only numpy.
"""
import math

import numpy as np

N = 102_400
REF = 24_439_463_583_672.93


def R(eps):
    return math.log(2.0) / -math.log(0.5 + 2.0 * math.sqrt(eps))


def cp_upper(k, n=N, log2_delta=-128.0):
    """One-sided Clopper-Pearson upper bound, as the verifier computes it."""
    log_delta = log2_delta * math.log(2.0)
    if k == 0:
        return -math.expm1(log_delta / n)
    j = np.arange(k + 1, dtype=np.float64)
    log_comb = np.r_[0.0, np.cumsum(np.log(n - j[1:] + 1.0) - np.log(j[1:]))]

    def log_tail(p):
        terms = log_comb + j * math.log(p) + (n - j) * math.log1p(-p)
        m = terms.max()
        return m + math.log(float(np.exp(terms - m).sum()))

    lo, hi = k / n, 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if log_tail(mid) > log_delta:
            lo = mid
        else:
            hi = mid
    return hi


def weights(m=4095, l=35, b=12, r=2016):
    q = 1 << b
    k = np.arange(l + 1, dtype=np.float64)
    off = np.sqrt(k[1:] * (m - k[1:] + 1))
    d = (q - 2 * r) / math.sqrt(r * (q - r))
    _, vecs = np.linalg.eigh(np.diag(k * d) + np.diag(off, 1) + np.diag(off, -1))
    w = np.abs(vecs[:, -1])
    w /= np.linalg.norm(w)
    return w ** 2


def griesmer(k, d):
    return sum(-(-d // (1 << i)) for i in range(k))


def cost(Q, T, lam=0.0):
    """Expected cost: R averaged over a Poisson(lam) number of failed shots per draw."""
    if lam == 0:
        return R(cp_upper(0)) * Q * Q * T
    tot, p = 0.0, math.exp(-lam)
    for k in range(60):
        tot += p * R(cp_upper(k))
        p *= lam / (k + 1)
    return tot * Q * Q * T


def main():
    print("== R(k failed shots of 102,400)")
    r0 = R(cp_upper(0))
    for k in (0, 1, 2, 3, 5, 10, 50, 100):
        e = cp_upper(k)
        print(f"  k={k:3d}  eps+={e:.4e}  R={R(e):.6f}  R/R0={R(e) / r0:.6f}")

    p = weights()
    print("== weight law: mean %.3f" % float(np.arange(36) @ p))
    cum = np.cumsum(p)
    for w in (10, 14, 16, 17, 18, 20, 22, 24, 26, 28, 30):
        print(f"  P(w<={w}) = {cum[w]:.3e}")
    for w in range(26, 36):
        print(f"  P(w={w}) = {p[w]:.4f}")

    print("== exchange rates at the public best (Q 900, T 316,112)")
    Q, T = 900, 316_112
    print(f"  1 qubit = {2 * T / Q:.0f} Toffolis; 1 failed shot = {(R(cp_upper(1)) / r0 - 1) * T:.0f} Toffolis")
    print(f"  cost at 0 failures {cost(Q, T):.4e}  ratio {REF / cost(Q, T):.3f}")
    for lam in (0.25, 0.5, 0.69, 0.89, 1.0):
        c = cost(Q, T, lam)
        print(f"  lam={lam:.2f} failed shots/draw: expected cost {c:.4e}  ratio {REF / c:.3f}  (+{c / cost(Q, T) - 1:.3%})")
    print(f"  Q floor 840 at the same T: x{(900 / 840) ** 2:.4f}; Q 852 (840 + one word): x{(900 / 852) ** 2:.4f};"
          f" Q 864: x{(900 / 864) ** 2:.4f}; Q 876: x{(900 / 876) ** 2:.4f}")

    print("== expected scan positions")
    print(f"  4,095 - 70 anchors = {4095 - 70}; x 11 = {(4095 - 70) * 11}")

    print("== Griesmer bound on bilinear rank: a rank-N multiplier of GF(2^n) gives an [N, n, >=n] binary code")
    for n in (3, 4, 6, 12, 24, 36):
        print(f"  n={n:2d}: N >= {griesmer(n, n)}   (2n-1 = {2 * n - 1})")

    print("== a wrong decode that restores S is caught with probability 1/2 (random record)")
    for pw in (1e-6, 1e-5, 1e-4):
        print(f"  p_wrong={pw:.0e}: value-error design {N * pw:.2f} failed shots/draw; clean-restore design {N * pw / 2:.2f}")


if __name__ == "__main__":
    main()
