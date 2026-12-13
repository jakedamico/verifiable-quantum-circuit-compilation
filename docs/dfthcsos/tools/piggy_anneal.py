#!/usr/bin/env python3
"""piggy_anneal.py: the joint search of the piggyback, cover and point together (lane dfthcsos2).

    piggy_anneal.py <instance.json> [--group G] [--steps N] [--seed S] [--t0 T] [--t1 T] [--u-share F] [--out best.json]

<instance.json> is a point system as gen_dfthcsos_piggy_price --stage2 --dump writes it, with its
"groups" (rows, chosen features, products of each group of the stage-A cover), "basis_all" and
"merged_basis_index". The objective is dqi2's exact solve at fixed u (sat_piggy_lin.py,
evaluate_instance): (cells_held, -residual), annealed.

State: the products of one group G of the cover (the last by default) and the merged deviations u.
Moves:
  - exchange: drop a product of G, add one with another fan-out s' whose plane lies in the group's
    feature space V (the annihilator of the group's relation space, so Y_s' = {y : y (x) s' in V}),
    accepted only if the group's rows stay inside the span of its features (off P exact); the
    products' bank parts are then re-solved exactly (each row over the features), and their
    coefficients on the point's merged directions re-read in the bank basis;
  - u: flip one coefficient of one merged deviation.
The other groups' products are kept as dumped. Every candidate is scored by evaluate_instance,
which checks its solution by direct evaluation.
"""
import argparse
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sat_piggy_lin import evaluate_instance  # noqa: E402


def bits_int(s):
    return sum(1 << i for i, c in enumerate(s) if c == '1')


def int_bits(v, n):
    return ''.join('1' if (v >> i) & 1 else '0' for i in range(n))


class Echelon:
    """GF(2) span of int vectors with the combination of offered vectors for each row."""

    def __init__(self):
        self.piv = {}      # lead bit -> (vector, combination mask)
        self.count = 0

    def add(self, v):
        c = 1 << self.count
        self.count += 1
        while v:
            p = v.bit_length() - 1
            if p in self.piv:
                pv, pc = self.piv[p]
                v ^= pv
                c ^= pc
            else:
                self.piv[p] = (v, c)
                return True
        return False

    def solve(self, v):
        """combination mask of offered vectors giving v, or None"""
        c = 0
        while v:
            p = v.bit_length() - 1
            if p not in self.piv:
                return None
            pv, pc = self.piv[p]
            v ^= pv
            c ^= pc
        return c

    def reduce(self, v):
        for p in sorted(self.piv, reverse=True):
            if (v >> p) & 1:
                v ^= self.piv[p][0]
        return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('instance')
    ap.add_argument('--group', type=int, default=-1)
    ap.add_argument('--steps', type=int, default=2000)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--t0', type=float, default=3.0)
    ap.add_argument('--t1', type=float, default=0.2)
    ap.add_argument('--u-share', type=float, default=0.5)
    ap.add_argument('--out', default=None)
    a = ap.parse_args()
    rnd = random.Random(a.seed)
    inst = json.load(open(a.instance))
    n = inst['n']
    banks = inst['banks']
    G = inst['groups'][a.group]
    o0, b = G['o0'], G['b']
    cells = n * b
    feat = lambda y, s: sum(((y << (n * o)) if (s >> o) & 1 else 0) for o in range(b))
    rows = [bits_int(r) for r in G['rows']]                    # bank h = index + 1
    # the group's feature space V and, per fan-out, the plane space Y_s inside it
    V = Echelon()
    for y, s in G['chosen']:
        V.add(feat(y, s))
    Ys = {}
    for s in range(1, 1 << b):
        red = [V.reduce(feat(1 << t, s)) for t in range(n)]
        E = Echelon()
        kern = []
        for t, v in enumerate(red):
            if not E.add(v):
                c = E.solve(v)
                kern.append((1 << t) ^ c)     # combination of coordinates with zero image
        if len(kern) >= 2:
            # kernel combos are over the order offered (coordinate t at bit t), so they are y's
            Ys[s] = kern
    print(f'group {a.group}: outputs {o0}..{o0 + b - 1}, {len(G["prods"])} products, fan-outs with a plane: {len(Ys)} of {(1 << b) - 1}',
          flush=True)
    # the bank basis and the point's merged directions
    basis = [bits_int(x) for x in inst['basis_all']]
    Bech = Echelon()
    for v in basis:
        Bech.add(v)
    midx = inst['merged_basis_index']

    def alpha(H):
        c = Bech.solve(H)
        if c is None:
            raise RuntimeError('a bank function outside the basis')
        return [t for t, idx in enumerate(midx) if (c >> idx) & 1]

    fixed = [p for p in inst['products'] if not any(o0 <= o < o0 + b for o in p['outs'])]
    # the group's products as (s, y1, y2)
    sel = []
    for f1, f2 in G['prods']:
        y1, s = G['chosen'][f1]
        y2 = G['chosen'][f2][0] if f2 >= 0 else 0
        sel.append((s, y1, y2))

    def products_of(sel):
        """bank parts by solving every row over the features; None if a row is not covered"""
        E = Echelon()
        order = []
        for s, y1, y2 in sel:
            E.add(feat(y1, s))
            order.append(('g', s, y1))
            E.add(feat(y2, s) if y2 else 0)
            order.append(('f', s, y2))
        carried = [0] * len(order)
        for h, r in enumerate(rows):
            c = E.solve(r)
            if c is None:
                return None
            for k in range(len(order)):
                if (c >> k) & 1:
                    carried[k] |= 1 << (h + 1)
        out = []
        for i, (s, y1, y2) in enumerate(sel):
            hg, hf = carried[2 * i], carried[2 * i + 1]
            if not hg and not hf:
                continue
            out.append({'outs': [o0 + o for o in range(b) if (s >> o) & 1], 'hf': int_bits(hf, banks), 'hg': int_bits(hg, banks),
                        'alpha_f': alpha(hf), 'alpha_g': alpha(hg)})
        return out

    M = inst['merged']
    npure = len(inst['pure_basis'])
    u = [[0] * npure for _ in range(M)]

    def score(sel, u):
        prods = products_of(sel)
        if prods is None:
            return None, None
        cand = dict(inst)
        cand['products'] = fixed + prods
        cand['u_coef'] = u
        r = evaluate_instance(cand)
        return (r['cells_held'], -r['residual']), cand

    cur_s, cur_c = score(sel, u)
    best = (cur_s, sel, [row[:] for row in u], cur_c)
    print(f'start: cells {cur_s[0]}, residual {-cur_s[1]}', flush=True)
    val = lambda sc: sc[0] * 100 + sc[1] / 10.0
    tried = accepted = 0
    for step in range(a.steps):
        T = a.t0 * (a.t1 / a.t0) ** (step / max(1, a.steps - 1))
        if rnd.random() < a.u_share:
            q, k = rnd.randrange(M), rnd.randrange(npure)
            nu = [row[:] for row in u]
            nu[q][k] ^= 1
            nsel = sel
        else:
            i = rnd.randrange(len(sel))
            s2 = rnd.choice(list(Ys))
            ks = Ys[s2]
            # a random plane inside Y_s2
            while True:
                y1 = 0
                y2 = 0
                for kv in ks:
                    if rnd.random() < 0.5:
                        y1 ^= kv
                    if rnd.random() < 0.5:
                        y2 ^= kv
                if y1 and y2 and y1 != y2:
                    break
            nsel = sel[:i] + [(s2, y1, y2)] + sel[i + 1:]
            nu = u
        sc, cand = score(nsel, nu)
        tried += 1
        if sc is None:
            continue
        d = val(sc) - val(cur_s)
        if d >= 0 or rnd.random() < math.exp(d / T):
            sel, u, cur_s, cur_c = nsel, nu, sc, cand
            accepted += 1
            if sc > best[0]:
                best = (sc, sel, [row[:] for row in u], cand)
                if a.out:
                    json.dump(cand, open(a.out, 'w'))
        if step % 100 == 0:
            print(f'step {step}: T {T:.2f}, current cells {cur_s[0]} residual {-cur_s[1]}, best cells {best[0][0]} residual {-best[0][1]}, '
                  f'accepted {accepted}/{tried}', flush=True)
    print(f'best: cells {best[0][0]}, residual {-best[0][1]}', flush=True)


if __name__ == '__main__':
    main()
