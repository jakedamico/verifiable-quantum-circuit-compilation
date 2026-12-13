#!/usr/bin/env python3
"""The integer model against a word scan of the record, on every x.

    .venv/bin/python -I docs/invsqrt/tools/modelcheck.py word   <scan-prefix> <ho-table.npy>
    .venv/bin/python -I docs/invsqrt/tools/modelcheck.py stages <scan-prefix> <ho-table.npy>
    .venv/bin/python -I docs/invsqrt/tools/modelcheck.py export <scan-prefix> <ho-table.npy> <out-prefix>

word: the mismatches between imodel.record_word and the scanned word (33 rotation bits and
the Clifford + T rest), in all and for x >= 16, where the model claims to be exact.
stages: the model's stage values against the wires of the scan at their cuts; needs
`gen_invsqrt_wordscan scan ... --state-at 1802,3939,5618,6453,9014`.
export: the model's word in the scan's own format (<out>.word.bin, with the scan's rotation
list, target and tolerance beside it), so `gen_invsqrt_wordscan margin <out>` runs the
verifier's check on the model's phase. The 15 inputs x <= 15 are taken from the scan.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import imodel  # noqa: E402
from wordlib import MAX_X, Word  # noqa: E402


def wires(prefix, i):
    st = np.fromfile(f"{prefix}.state.{i}.bin", dtype=np.uint64)
    return lambda q: ((st >> np.uint64(q)) & np.uint64(1)).astype(np.int64)


def main():
    mode, prefix, table = sys.argv[1], sys.argv[2], sys.argv[3]
    ho = np.load(table).astype(np.int64)
    x = np.arange(1, MAX_X + 1, dtype=np.int64)
    W, v = imodel.record_word(x, ho)
    if mode == "word":
        wd = Word(prefix)
        S = imodel.scan_word(wd)
        bad = np.nonzero(W != S)[0]
        print(f"word mismatches: {len(bad)} of {MAX_X}; for x >= 16: {int((bad >= 15).sum())} of {MAX_X - 15}")
        if len(bad):
            print("mismatching x:", (bad[:20] + 1).tolist())
        return 1 if (bad >= 15).any() else 0
    if mode == "stages":
        ok = True

        def check(name, model, got, skip=3):
            nonlocal ok
            bad = np.nonzero(model != got)[0]
            bad = bad[bad >= skip]
            ok &= len(bad) == 0
            print(f"{name}: {len(bad)} mismatches for x > {skip}" + (f", first x = {int(bad[0]) + 1}" if len(bad) else ""))

        w = wires(prefix, 1802)                                   # after CENTRE
        check("Q (q15..q21)", v["Q"] - 128, sum(w(15 + i) << i for i in range(7)), 0)
        d = sum(w(i) << i for i in range(15))
        check("delta (q0..q14)", v["delta"], np.where(d >= 1 << 14, d - (1 << 15), d), 0)
        w = wires(prefix, 3939)                                   # DIV2's dividend
        order = [29, 25, 31] + list(range(15))
        D = sum(w(q) << p for p, q in enumerate(order))
        check("DIV1 -> the 18-bit register of the root's signs", imodel.div2_dividend(v["s"], v["k"]),
              np.where(D >= 1 << 17, D - (1 << 18), D), 0)
        w = wires(prefix, 5618)                                   # DIV2's quotient, complemented signs
        quot = [14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0, 31, 25, 29]
        P = -(w(26) << 18) + sum(w(q) << (17 - i) for i, q in enumerate(quot))
        check("DIV2 -> quotient P", v["P"], P, 0)
        w = wires(prefix, 6453)                                   # MAIN's dividend register
        reg = [24, 29, 25, 31] + list(range(15)) + [26]
        N = sum(w(q) << p for p, q in enumerate(reg))
        check("HO -> N_reg", v["Nreg"], np.where(N >= 1 << 19, N - (1 << 20), N), 0)
        w = wires(prefix, 9014)                                   # MAIN's signs
        sign_wires = [34, 35, 30, 23, 26] + list(range(14, -1, -1)) + [31, 25]
        for j, q in zip(range(6, 28), sign_wires):
            check(f"MAIN sign y{j} (q{q})", v["y"][j], w(q), 0)
        return 0 if ok else 1
    if mode == "export":
        out = sys.argv[4]
        wd = Word(prefix)
        write_word(out, wd, W, prefix)
        print("wrote", out + ".word.bin")
        return 0
    raise SystemExit(__doc__)


def write_word(out, wd, W, scan_prefix, keep_small=15):
    """A 36-bit model word per x as <out>.word.bin in wordscan's format: rotation j of the scan
    gets bit 36 - weight, the top three bits become the rest. x <= keep_small keep the scan's word."""
    word = np.zeros(len(W), dtype=np.uint64)
    for r in wd.rots:
        word |= ((W >> (36 - r.weight)) & 1).astype(np.uint64) << np.uint64(r.j)
    word |= ((-(W >> 33)) & 7).astype(np.uint64) << np.uint64(61)
    word[:keep_small] = wd.word[:keep_small]
    word.tofile(out + ".word.bin")
    for ext in (".rot.tsv", ".target.bin", ".tol.bin", ".json"):
        src, dst = os.path.abspath(scan_prefix + ext), out + ext
        if os.path.lexists(dst):
            os.remove(dst)
        os.symlink(src, dst)


if __name__ == "__main__":
    sys.exit(main())
