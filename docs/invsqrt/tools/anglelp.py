#!/usr/bin/env python3
"""The angle LP on a word scan: max-min-margin rotation angles for a set of word bits,
over every x, by cutting planes (scipy's HiGHS).

    .venv/bin/python -I docs/invsqrt/tools/anglelp.py show  <scan-prefix>
    .venv/bin/python -I docs/invsqrt/tools/anglelp.py solve <scan-prefix> [--drop j,j,...]
                              [--fix j,j,...] [--constant] [--out angles.txt]

show: the rotations by weight, the file's angle against its power of two, and the margin
of the file's angles and of plain powers of two (computed here in units of 2^-64 turn).
solve: the LP. --drop removes rotations from the word; --fix keeps rotations at their
power of two; --constant allows a free constant phase (one more rotation if nonzero).
--out writes "j hex32" lines for `gen_invsqrt_wordscan margin <prefix> --angles`, which
is the exact check (the LP works in doubles).
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wordlib import UNIT, Word, angle_hex, solve_angles  # noqa: E402


def margin_of(wd, err):
    used = np.abs(err).astype(np.uint64)
    ok = used <= wd.tol
    if not ok.all():
        return None, int(np.argmin(ok)) + 1, int((~ok).sum())
    m = wd.tol - used
    i = int(np.argmin(m))
    return int(m[i]), i + 1, 0


def ints(s):
    return {int(v) for v in s.split(",") if v != ""}


def main():
    mode, prefix = sys.argv[1], sys.argv[2]
    args = sys.argv[3:]
    wd = Word(prefix)
    if mode == "show":
        phase = np.fromfile(prefix + ".phase.bin", dtype=np.uint64)
        m, x, bad = margin_of(wd, (phase - wd.target).astype(np.int64))
        print(f"file's angles: margin {m} units = {m * UNIT:.4e} turn at x = {x}")
        m, x, bad = margin_of(wd, wd.error_units())
        if m is None:
            print(f"powers of two: fails on {bad} x, first x = {x}")
        else:
            print(f"powers of two: margin {m} units = {m * UNIT:.4e} turn at x = {x}")
        print("j\top\twire\tweight\tfile/nominal - 1\tfile - nominal (units)\tones")
        for r in sorted(wd.rots, key=lambda r: r.weight):
            dev = r.file_units() - r.nominal_units()
            print(f"{r.j}\t{r.op}\tq{r.wire}\t{'-' if r.sign < 0 else '+'}2^-{r.weight}\t"
                  f"{dev / r.nominal_units():+.3e}\t{dev:+.1f}\t{wd.bits[r.j].mean():.3f}")
        rest = np.bincount(wd.rest.astype(np.int64), minlength=8) / len(wd.rest)
        print("rest (eighths of a turn):", " ".join(f"{k}:{v:.3f}" for k, v in enumerate(rest)))
        return
    if mode == "solve":
        drop, fixed, constant, out = set(), set(), False, None
        i = 0
        while i < len(args):
            if args[i] == "--drop":
                drop = ints(args[i + 1]); i += 2
            elif args[i] == "--fix":
                fixed = ints(args[i + 1]); i += 2
            elif args[i] == "--constant":
                constant = True; i += 1
            elif args[i] == "--out":
                out = args[i + 1]; i += 2
            else:
                raise SystemExit(f"unknown option {args[i]}")
        keep = {r.j for r in wd.rots} - drop
        m, dev, c, info = solve_angles(wd, keep=keep, constant=constant, fixed=fixed)
        print(f"LP margin {m:.0f} units = {m * UNIT:.4e} turn; {len(keep)} rotations"
              f"{', constant ' + format(c, '.1f') + ' units' if constant else ''}; {info}")
        for r in sorted(wd.rots, key=lambda r: r.weight):
            if r.j in keep:
                print(f"  j {r.j}\t2^-{r.weight}\tdeviation {dev[r.j]:+.1f} units\t"
                      f"(file {r.file_units() - r.nominal_units():+.1f})")
        if out:
            with open(out, "w") as f:
                f.write(f"# anglelp.py solve {prefix} {' '.join(args)}\n# LP margin {m:.0f} units (doubles)\n")
                for r in wd.rots:
                    if r.j in keep:
                        f.write(f"{r.j} {angle_hex(dev[r.j], r.nominal_units())}\n")
            print("wrote", out)
        return
    raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
