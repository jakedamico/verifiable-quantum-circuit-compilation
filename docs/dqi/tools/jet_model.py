#!/usr/bin/env python3
"""The decoder's algebra on field elements, in the confluent form the public line uses, to be
matched against the wires of a netlist (docs/dqi/kit-algebra.md has the source lines).

    .venv/bin/python docs/dqi/tools/jet_model.py make <out dir> [--weight 35] [--seed 1]
        2,048 random error patterns of one weight; writes syndromes.bin (for gen_dqi_tofsig
        --syndromes) and patterns.npz.
    .venv/bin/python docs/dqi/tools/jet_model.py seam <out dir> <sig dir> <instruction> [stage]
        which of the model's words sit on the wires of the snapshot gen_dqi_tofsig took just
        before <instruction> (it must have been run with --syndromes <out dir>/syndromes.bin).
        stage: initial | extract | synthesis (which words to look for; default all).

Design (kit-algebra.md sections 1 to 4): K = GF(2^12), L = K[y]/(y^2 + y + 2048); 17 double nodes
gamma_g = 2g + y and a double node at 0; r(z) = sum_e w_e/(z + X_e), w_e = eps_e X_e P(X_e),
P = x^2 prod_g (x^2 + x + kappa_g)^2. The initial linear map gives the jets (u_g, v_g) = (r, r')
at gamma_g and (r(0), r'(0)). Extraction, node by node, pulls every earlier head through
(u, v) -> (q/(u + H), q (v + b)/(u + H)^2 + 1/(u + H)) and ends each node with two heads:
head 2g = u as a + b x, head 2g+1 = 1/(v + b_2g). The model is the affine form; a circuit may
hold the same values projectively inside a node.

This is a classical model. A shot in which the model inverts zero is left out of every test.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from gf import (EXP, K0, LOG, ORD, kinv, kmul, linv, lmul, lmul_const, lscale, vinv, vmul,  # noqa: E402
                vscale)

SHOTS = 2048
GROUPS = 17
C = [2 * g for g in range(GROUPS)]                         # gamma_g = C[g] + y
KAPPA = [kmul(c, c) ^ c ^ K0 for c in C]
KS = [KAPPA[i // 2] for i in range(34)]                    # q_i = x^2 + x + KS[i], heads 0..33


def pmul(p, q):
    out = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        if a:
            for j, b in enumerate(q):
                out[i + j] ^= kmul(a, b)
    return out


def node_poly():
    P = [0, 0, 1]
    for k in KAPPA:
        q = [k, 1, 1]
        P = pmul(pmul(P, q), q)
    assert len(P) == 71 and P[70] == 1
    return P


def divide_linear(coeffs, gamma):
    """Coefficients (pairs in L) of coeffs(x)/(x + gamma); the remainder must be zero."""
    n = len(coeffs) - 1
    out = [None] * n
    out[n - 1] = coeffs[n]
    for j in range(n - 1, 0, -1):
        t = lmul_const(gamma, out[j])
        out[j - 1] = (coeffs[j][0] ^ t[0], coeffs[j][1] ^ t[1])
    t = lmul_const(gamma, out[0])
    assert (coeffs[0][0] ^ t[0], coeffs[0][1] ^ t[1]) == (0, 0)
    return out


def initial_rows():
    """Rows of the initial linear map: for each group the L-coefficients giving u_g and v_g from
    the syndromes, and the K-coefficients of the zero node's pair."""
    P = node_poly()
    PL = [(c, 0) for c in P]
    rows = []
    for g in range(GROUPS):
        gamma = (C[g], 1)
        q1 = divide_linear(PL, gamma)          # P/(x + gamma), 70 coefficients
        q2 = divide_linear(q1, gamma)          # P/(x + gamma)^2, 69 coefficients
        rows.append((q1, q2 + [(0, 0)]))
    zero = (P[1:], P[2:] + [0])
    return rows, zero


class Model:
    def __init__(self, syn):
        """syn: array [70][shots] of syndromes S_j."""
        self.syn = syn
        self.n = syn.shape[1]
        self.bad = np.zeros(self.n, dtype=bool)      # shots in which an inversion met zero
        self.words = {}                              # name -> array of K elements
        rows, zero = initial_rows()
        self.u, self.v = [], []
        for g in range(GROUPS):
            u = self.combo(rows[g][0])
            v = self.combo(rows[g][1])
            self.u.append(u)
            self.v.append(v)
            for nm, val in (("u", u), ("v", v)):
                self.words[f"{nm}{g}.lo"] = val[0]
                self.words[f"{nm}{g}.hi"] = val[1]
        self.nz = self.kcombo(zero[0])
        self.lz = self.kcombo(zero[1])
        self.words["N_Z"] = self.nz
        self.words["L_Z"] = self.lz
        self.extract()
        self.synthesize()

    def combo(self, coeffs):
        lo = np.zeros(self.n, dtype=np.uint16)
        hi = np.zeros(self.n, dtype=np.uint16)
        for j, (c0, c1) in enumerate(coeffs):
            if c0:
                lo ^= vscale(c0, self.syn[j])
            if c1:
                hi ^= vscale(c1, self.syn[j])
        return (lo, hi)

    def kcombo(self, coeffs):
        out = np.zeros(self.n, dtype=np.uint16)
        for j, c in enumerate(coeffs):
            if c:
                out ^= vscale(c, self.syn[j])
        return out

    def note_zero(self, lo, hi=None):
        z = (lo == 0) if hi is None else ((lo == 0) & (hi == 0))
        self.bad |= z

    def put(self, name, val):
        """A word of the dictionary: an element of K, or of L as its two halves."""
        if isinstance(val, tuple):
            self.dict[name + ".lo"] = val[0]
            self.dict[name + ".hi"] = val[1]
        else:
            self.dict[name] = val

    def extract(self):
        heads = []                                   # (a_i, b_i) arrays
        self.jets = {}                               # (g, i) -> (u, v) of node g after i heads
        self.dict = {}
        one = np.ones(self.n, dtype=np.uint16)
        zero = np.zeros(self.n, dtype=np.uint16)
        for g in range(GROUPS):
            u, v = self.u[g], self.v[g]
            self.jets[(g, 0)] = (u, v)
            self.put(f"u{g}", u)
            self.put(f"v{g}", v)
            # the projective chain of the kit (D starts at 1): N/D = u, L = v D^2 + c N D
            pn, pd, pl, csum = u, (one, zero), v, 0
            for h in range(2 * g):
                a, d = heads[h]
                hv = (a ^ vscale(C[g], d), d)                    # H = h_h(gamma_g)
                q = KS[h] ^ KAPPA[g]
                if h == 0:
                    pl = (vscale(q, pl[0] ^ d), vscale(q, pl[1]))
                    pd = (pn[0] ^ hv[0], pn[1] ^ hv[1])
                    pn = (vscale(q, one), zero)
                else:
                    t = (d ^ vscale(csum, hv[0]), vscale(csum, hv[1]))      # b + c H
                    add = lmul(t, lmul(pd, pd))
                    pl = (vscale(q, pl[0] ^ add[0]), vscale(q, pl[1] ^ add[1]))
                    hd = lmul(hv, pd)
                    pn, pd = (vscale(q, pd[0]), vscale(q, pd[1])), (pn[0] ^ hd[0], pn[1] ^ hd[1])
                csum ^= kinv(q)
                self.put(f"N[{g},{h + 1}]", pn)
                self.put(f"D[{g},{h + 1}]", pd)
                self.put(f"L[{g},{h + 1}]", pl)
                self.put(f"H[{g},{h}]", hv)
                u = (u[0] ^ hv[0], u[1] ^ hv[1])                 # u + H
                v = (v[0] ^ d, v[1])                             # v + b_h
                self.put(f"u{g}+H{h}", u)
                self.put(f"v{g}+b{h}", v)
                self.note_zero(*u)
                self.dict[f"N(u{g}+H{h})"] = (vmul(u[0], u[0]) ^ vmul(u[0], u[1]) ^ vscale(K0, vmul(u[1], u[1])))
                z = linv(u)
                self.put(f"1/(u{g}+H{h})", z)
                v = lmul(v, lmul(z, z))
                self.put(f"(v{g}+b{h})/(u{g}+H{h})^2", v)
                v = (vscale(q, v[0]) ^ z[0], vscale(q, v[1]) ^ z[1])
                u = (vscale(q, z[0]), vscale(q, z[1]))
                self.jets[(g, h + 1)] = (u, v)
                self.put(f"u[{g},{h + 1}]", u)
                self.put(f"v[{g},{h + 1}]", v)
            a, b = u[0] ^ vscale(C[g], u[1]), u[1]
            heads.append((a, b))
            w = (v[0] ^ b, v[1])
            self.put(f"v[{g}]+b{2 * g}", w)
            self.dict[f"N(v[{g}]+b{2 * g})"] = (vmul(w[0], w[0]) ^ vmul(w[0], w[1]) ^ vscale(K0, vmul(w[1], w[1])))
            self.note_zero(*w)
            w = linv(w)
            self.put(f"w{g}=1/(v[{g}]+b{2 * g})", w)
            heads.append((w[0] ^ vscale(C[g], w[1]), w[1]))
        # the zero node, in K
        u, v = self.nz, self.lz
        for h in range(34):
            a, d = heads[h]
            u = u ^ a
            v = v ^ d
            self.note_zero(u)
            z = vinv(u)
            v = vmul(v, vmul(z, z))
            q = KS[h]
            v = vscale(q, v) ^ z
            u = vscale(q, z)
        self.heads = heads
        self.uz, self.vz = u, v
        for i, (a, b) in enumerate(heads):
            self.words[f"a{i}"] = a
            self.words[f"b{i}"] = b
            self.dict[f"a{i}"] = a
            self.dict[f"b{i}"] = b
        self.words["u_Z"] = u
        self.words["v_Z"] = v
        self.dict["N_Z"], self.dict["L_Z"] = self.nz, self.lz
        self.dict["u_Z"], self.dict["v_Z"] = u, v

    def synthesize(self):
        """P_33 and P_34 from the zero node, then P_{i-1} = h_i P_i + q_i P_{i+1} down to P_0, P_1
        (coefficient arrays, low first). f_i = P_{i-1}/P_i; head 0 is not folded in."""
        zero = np.zeros(self.n, dtype=np.uint16)
        one = np.ones(self.n, dtype=np.uint16)
        # f_34 = u_Z + (x-terms): the tail is the value pair at 0; take f_34 ~ linear with f_34(0) = u_Z,
        # f_34'(0) = v_Z, i.e. P_33/P_34 = u_Z + v_Z x  (exact for weight 35: deg 70 = 2*35)
        hi_p = [self.uz, self.vz]        # P_33
        lo_p = [one]                     # P_34
        for i in range(33, 0, -1):
            a, b = self.heads[i]
            new = [zero.copy() for _ in range(max(len(hi_p) + 1, len(lo_p) + 2))]
            for j, c in enumerate(hi_p):
                new[j] = new[j] ^ vmul(a, c)
                new[j + 1] = new[j + 1] ^ vmul(b, c)
            for j, c in enumerate(lo_p):
                new[j] = new[j] ^ vscale(KS[i], c)
                new[j + 1] = new[j + 1] ^ c
                new[j + 2] = new[j + 2] ^ c
            hi_p, lo_p = new, hi_p
        self.P0, self.P1 = hi_p, lo_p
        lead = self.P0[-1]
        self.note_zero(lead)
        li = vinv(lead)
        for j, c in enumerate(self.P0[:-1]):
            self.words[f"P0[{j}]/lead"] = vmul(c, li)
            self.words[f"P0[{j}]"] = c
        for j, c in enumerate(self.P1):
            self.words[f"P1[{j}]/lead"] = vmul(c, li)
            self.words[f"P1[{j}]"] = c
        self.words["lead(P0)"] = lead
        for n, val in self.words.items():
            if n.startswith(("P0", "P1", "lead")):
                self.dict[n] = val

    def names(self):
        """{key: (name, first good shot, value there)}: a word of the dictionary by its values on
        the good shots, up to a constant factor (the key is the word divided by its first nonzero
        value). Square roots are listed too: a register may hold sqrt(L) for L."""
        good = np.nonzero(~self.bad)[0]
        out = {}
        for name, val in self.dict.items():
            for tag, arr in ((name, val), (f"sqrt({name})", EXPN_SQRT(val))):
                v = arr[good]
                nz = np.nonzero(v)[0]
                if len(nz) == 0:
                    continue
                c = int(v[nz[0]])
                key = vscale(kinv(c), v).tobytes()
                out.setdefault(key, (tag, c))
        return out, good


def EXPN_SQRT(a):
    """Elementwise square root in K (x^(2^11))."""
    from gf import EXPN, LOGN
    out = EXPN[(LOGN[a].astype(np.int64) * 2048) % ORD]
    out[a == 0] = 0
    return out


def make(out, weight, seed):
    rng = np.random.default_rng(seed)
    os.makedirs(out, exist_ok=True)
    syn = np.zeros((70, SHOTS), dtype=np.uint16)
    pos = np.zeros((SHOTS, weight), dtype=np.int32)
    val = np.zeros((SHOTS, weight), dtype=np.int32)
    expn = np.array(EXP, dtype=np.uint16)
    for s in range(SHOTS):
        p = rng.choice(ORD, size=weight, replace=False)
        e = rng.integers(1, ORD + 1, size=weight)
        pos[s], val[s] = p, e
        le = np.array([LOG[int(x)] for x in e])
        for j in range(70):
            ex = (le + (j + 1) * p) % ORD
            syn[j, s] = np.bitwise_xor.reduce(expn[ex])
    syn.astype("<u2").tofile(os.path.join(out, "syndromes.bin"))
    np.savez(os.path.join(out, "patterns.npz"), pos=pos, val=val, weight=weight, seed=seed)
    print(f"{SHOTS} patterns of weight {weight} -> {out}/syndromes.bin")


def seam(out, sig, k, stage):
    from reader import Basis, bits_of
    from sigio import load_snap
    syn = np.fromfile(os.path.join(out, "syndromes.bin"), dtype="<u2").reshape(70, SHOTS)
    m = Model(syn)
    good = ~m.bad
    mask = int.from_bytes(np.packbits(good.astype(np.uint8), bitorder="little").tobytes(), "little")
    print(f"model: {int(m.bad.sum())} of {SHOTS} shots left out (an inversion of zero)")
    state = load_snap(sig, k)
    names = [n for n in m.words if stage in (None, "all")
             or (stage == "initial" and (n[0] in "uv" and n[1].isdigit() or n in ("N_Z", "L_Z")))
             or (stage == "extract" and (n[0] in "ab" and n[1:].isdigit() or n in ("u_Z", "v_Z")))
             or (stage == "synthesis" and n.startswith(("P0", "P1", "lead")))]
    basis = Basis()
    for j, n in enumerate(names):
        for b, plane in enumerate(bits_of(m.words[n])):
            basis.add(plane & mask, ("r", j, b))
    print(f"{len(names)} model words, rank of their bits {basis.n} (of {12 * len(names)})")
    from reader import point
    live = [q for q, v in enumerate(state) if v & mask]
    groups = {}
    unread = []
    for q in live:
        res, g, atoms, const = basis.solve(state[q] & mask)
        if res or not g:
            unread.append(q)
        else:
            groups.setdefault(point(g), []).append(q)
    single = sum(len(v) for pt, v in groups.items() if len(pt) == 1)
    print(f"instruction {k}: {len(live)} live wires; {single} read one model word, "
          f"{sum(len(v) for v in groups.values()) - single} a combination of several, {len(unread)} neither")

    def text(pt):
        return " + ".join(names[j] if c == 1 else f"{c:03x}*{names[j]}" for j, c in pt)

    whole = sorted((pt for pt, v in groups.items() if len(v) >= 12), key=lambda pt: pt)
    print(f"words on 12 or more wires: {len(whole)} ({sum(len(groups[pt]) for pt in whole)} wires)")
    for pt in whole:
        t = text(pt)
        print(f"   {len(groups[pt]):3d} wires  {t if len(t) < 150 else t[:150] + ' ... (' + str(len(pt)) + ' terms)'}")
    rest = [(pt, v) for pt, v in groups.items() if len(v) < 12]
    if rest:
        print(f"other combinations: {len(rest)} on {sum(len(v) for _, v in rest)} wires, e.g.")
        for pt, v in rest[:6]:
            t = text(pt)
            print(f"   {len(v):3d} wires  {t if len(t) < 150 else t[:150] + ' ... (' + str(len(pt)) + ' terms)'}")
    if unread:
        print(f"neither: wires {unread[:40]}{' ...' if len(unread) > 40 else ''}")


def main():
    cmd = sys.argv[1]
    if cmd == "make":
        w = int(sys.argv[sys.argv.index("--weight") + 1]) if "--weight" in sys.argv else 35
        seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 1
        make(sys.argv[2], w, seed)
    elif cmd == "seam":
        seam(sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5] if len(sys.argv) > 5 else None)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
