#!/usr/bin/env python3
"""Lane dqi4 (invsqrt, 35 qubits): what a k flag parked on a data wire costs in precision, on
every x, through the integer model (imodel.py, the invsqrt2 lane's).

    .venv/bin/python -I docs/invsqrt/tools/w35_foldprec.py <scan-prefix> <ho-table.npy> <out-prefix>
        [--n-lsb k==9,k>=4,...] [--d2-lsb k>=8,...]

The record parks two exponent flags on data wires: [k >= 8] on DIV2's lowest dividend bit and
[k = 9] on N_reg's lowest bit (model.md section 1). This runs the record's chain with other
flags XORed onto those two wires (each option is the list of conditions XORed there; the
defaults are the record's) and writes the model's word in the scan's format, so that
`gen_invsqrt_wordscan margin <out-prefix>` checks it with the file's angles and
`anglelp.py solve <out-prefix>` re-solves them. Conditions: k==j, k>=j, k0, k1 (the flags
q32 and q33 hold after NORM: k's two low bits for k < 8, both 1 for k >= 8). The 15 inputs
x <= 15 keep the scan's words (the model is not exact there; their tolerance is >= 1,057 LSBs).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imodel  # noqa: E402
import modelcheck  # noqa: E402
from wordlib import MAX_X, Word  # noqa: E402


def flag(k, cond):
    if cond == 'k0':
        return np.where(k >= 8, 1, k & 1)
    if cond == 'k1':
        return np.where(k >= 8, 1, (k >> 1) & 1)
    for op in ('==', '>='):
        if cond.startswith('k' + op):
            j = int(cond[len('k' + op):])
            return (k == j if op == '==' else k >= j).astype(np.int64)
    raise SystemExit(f'unknown condition {cond}')


def xor_of(k, conds):
    v = np.zeros(len(k), dtype=np.int64)
    for c in conds:
        v ^= flag(k, c)
    return v


def main():
    prefix, table, out = sys.argv[1], sys.argv[2], sys.argv[3]
    args = sys.argv[4:]
    opt = lambda name, dflt: args[args.index(name) + 1].split(',') if name in args else dflt
    n_conds = opt('--n-lsb', ['k==9'])
    d2_conds = opt('--d2-lsb', ['k>=8'])
    ho = np.load(table).astype(np.int64)
    x = np.arange(1, MAX_X + 1, dtype=np.int64)
    k, n, Q, delta = imodel.norm_root(x)
    s, U = imodel.div1(Q, delta)
    D = imodel.div2_dividend(s, k)                      # carries s18 ^ [k >= 8]
    D = imodel._wrap(D ^ (k >= 8).astype(np.int64) ^ xor_of(k, d2_conds), 18)
    z, V2 = imodel.div2(Q, D)
    pat, P = imodel.quotient(z)
    C = ho[pat]
    Nreg = imodel.n_reg(P, C, k)                        # carries N0 ^ [k = 9]
    Nreg = imodel._wrap(Nreg ^ (k == 9).astype(np.int64) ^ xor_of(k, n_conds), 20)
    y, V3 = imodel.main_div(Q, Nreg)
    W = imodel.end_word(k, y)
    wd = Word(prefix)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    modelcheck.write_word(out, wd, W, prefix)
    hit_n, hit_d = xor_of(k, n_conds) != (k == 9), xor_of(k, d2_conds) != (k >= 8)
    print(f'N_reg LSB ^= {"^".join(n_conds)}; DIV2 dividend LSB ^= {"^".join(d2_conds)}; '
          f'x changed from the record: {int((hit_n | hit_d)[15:].sum())} (x >= 16); wrote {out}.word.bin')


if __name__ == '__main__':
    main()
