#!/usr/bin/env python3
"""Which candidate words sit on the wires, burst boundary by burst boundary, in a short range.

    .venv/bin/python docs/dqi/tools/ret_probe.py <sig dir> <model dir> <k0> <k1> <spec> [--shots 256]

Like ret_timeline.py, with a dictionary built for one kernel instance. <spec>:
  jet:g:h   node g's jet whose value word is model word U[g,h]-ish: u = u_g (h = 0) and the
            derivative word P = L[g,4]; candidates are u, z = 1/u, the norms n = N(u), t = 1/n,
            the GF(64) norms n^65, t^65, P and its products with powers of u and z, ...
A word of GF(2^24) needs 24 wires, of GF(2^12) 12, of GF(64) 6 (the rank of its bit-planes).
Prints, at every boundary where something changes, the words present and the partial counts.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from base_model import Model  # noqa: E402
from gf import linv, lmul, lnorm, vinv, vmul  # noqa: E402
from ret_timeline import null_checks, read_bounds  # noqa: E402

SHOTS = 2048


def kpow(a, e):
    out = np.ones_like(a)
    base = a.copy()
    while e:
        if e & 1:
            out = vmul(out, base)
        base = vmul(base, base)
        e >>= 1
    return out


def conj(a):
    return (a[0] ^ a[1], a[1])


def candidates(m, spec):
    kind, g, h = spec.split(":")
    g = int(g)
    d = m.dict
    W = {}
    u = (d[f"u{g}.lo"], d[f"u{g}.hi"])
    P = (d[f"L[{g},4].lo"], d[f"L[{g},4].hi"])
    v = (d[f"v{g}.lo"], d[f"v{g}.hi"])
    z = linv(u)
    n = lnorm(u)
    t = vinv(n)
    W["u"] = u
    W["z=1/u"] = z
    W["v"] = v
    W["P=L4"] = P
    W["n=N(u)"] = n
    W["t=1/n"] = t
    W["n^65"] = kpow(n, 65)
    W["t^65"] = kpow(t, 65)
    W["n^64"] = kpow(n, 64)
    W["u.lo"], W["u.hi"] = u
    W["z.lo"], W["z.hi"] = z
    W["P.lo"], W["P.hi"] = P
    W["Pz"] = lmul(P, z)
    W["Pz2"] = lmul(P, lmul(z, z))
    W["Pu"] = lmul(P, u)
    W["Pu2"] = lmul(P, lmul(u, u))
    W["Pconj(u)"] = lmul(P, conj(u))
    W["Pconj(u)^2"] = lmul(P, lmul(conj(u), conj(u)))
    W["Pconj(z)"] = lmul(P, conj(z))
    W["N(P)"] = lnorm(P)
    W["V[g,0]"] = (d[f"V[{g},0].lo"], d[f"V[{g},0].hi"])
    W["u*t"] = (vmul(u[0], t), vmul(u[1], t))
    W["P*t"] = (vmul(P[0], t), vmul(P[1], t))
    W["P*n"] = (vmul(P[0], n), vmul(P[1], n))
    W["P*t2"] = (vmul(P[0], vmul(t, t)), vmul(P[1], vmul(t, t)))
    W["Pconj(u)^2*t"] = tuple(vmul(x, t) for x in W["Pconj(u)^2"])
    W["conj(u)*n^64"] = tuple(vmul(x, W["n^64"]) for x in conj(u))
    W["Pconj(u)^2*n^128"] = tuple(vmul(x, kpow(n, 128)) for x in W["Pconj(u)^2"])
    W["N(z)*t^64"] = vmul(t, kpow(t, 64))
    # the same with the roles of u and P exchanged (the base may invert the derivative word)
    zP = linv(P)
    nP = lnorm(P)
    tP = vinv(nP)
    W["1/P"] = zP
    W["1/N(P)"] = tP
    W["N(P)^65"] = kpow(nP, 65)
    W["1/N(P)^65"] = kpow(tP, 65)
    W["N(P)^64"] = kpow(nP, 64)
    W["u/P"] = lmul(u, zP)
    W["u/P^2"] = lmul(u, lmul(zP, zP))
    W["u*conj(P)"] = lmul(u, conj(P))
    W["u*conj(P)^2"] = lmul(u, lmul(conj(P), conj(P)))
    W["conj(P)*N(P)^64"] = tuple(vmul(x, W["N(P)^64"]) for x in conj(P))
    W["u*conj(P)^2*N(P)^128"] = tuple(vmul(x, kpow(nP, 128)) for x in W["u*conj(P)^2"])
    W["u*conj(P)*N(P)^64"] = tuple(vmul(x, W["N(P)^64"]) for x in W["u*conj(P)"])
    W["(1/P).lo"], W["(1/P).hi"] = zP
    W["P/u"] = lmul(P, z)
    return W


def planes(val, idx):
    vals = val if isinstance(val, tuple) else (val,)
    rows = []
    for x in vals:
        x = x[idx]
        for b in range(12):
            rows.append(((x >> b) & 1).astype(np.uint8))
    rows.append(np.ones(len(idx), dtype=np.uint8))
    return np.array(rows)


def rank2(M):
    A = M.copy() % 2
    r = 0
    for c in range(A.shape[1]):
        nz = np.nonzero(A[r:, c])[0]
        if not len(nz):
            continue
        p = r + nz[0]
        A[[r, p]] = A[[p, r]]
        for rr in range(A.shape[0]):
            if rr != r and A[rr, c]:
                A[rr] ^= A[r]
        r += 1
        if r == A.shape[0]:
            break
    return r


def main():
    sig, model, k0, k1, spec = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    nshots = int(sys.argv[sys.argv.index("--shots") + 1]) if "--shots" in sys.argv else 256
    syn = np.fromfile(os.path.join(model, "syndromes.bin"), dtype="<u2").reshape(70, SHOTS)
    m = Model(syn)
    rng = np.random.default_rng(3)
    idx = np.sort(rng.choice(np.nonzero(~m.bad)[0], nshots, replace=False))
    W = candidates(m, spec)
    names = list(W)
    Ds = [planes(W[nm], idx) for nm in names]
    need = np.array([rank2(D) - 1 for D in Ds])
    C = np.concatenate([null_checks(D, 40, rng) for D in Ds], axis=1).astype(np.float32)
    nw = len(names)
    state = np.zeros((900, nshots), dtype=np.uint8)
    prev = None
    for k, raw in read_bounds(os.path.join(sig, "bounds.bin")):
        if k >= k1:
            break
        q = raw[:, :4].copy().view("<u4").ravel()
        state[q] = np.unpackbits(raw[:, 4:], axis=1, bitorder="little")[:, idx]
        if k < k0:
            continue
        x = state.astype(np.float32)
        ok = ~((x @ C).astype(np.int64) % 2).reshape(900, nw, 40).any(axis=2)
        nonconst = state.min(axis=1) != state.max(axis=1)
        cnt = (ok & nonconst[:, None]).sum(axis=0)
        cur = tuple(min(c, n) for c, n in zip(cnt, need))
        if cur != prev:
            full = [names[i] for i in range(nw) if cnt[i] >= need[i]]
            part = [f"{names[i]}({cnt[i]}/{need[i]})" for i in range(nw) if 0 < cnt[i] < need[i]]
            print(k, "FULL:", " ".join(full), "| part:", " ".join(part))
        prev = cur


if __name__ == "__main__":
    main()
