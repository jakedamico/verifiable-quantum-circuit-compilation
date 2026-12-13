#!/usr/bin/env python3
"""Toffolis of the DQI base between stage seams read on the wires (seamscan.py), forward against
reverse.

    .venv/bin/python docs/dqi/tools/stages.py <phases dir> <seams.tsv>

<phases dir> is gen_dqi_phases' output (tof.tsv: every Toffoli-like instruction with the shots it
ran in, of 2,048). seams.tsv: lines `name instruction` in order, e.g.
    start 0
    extract.end 92077303
    ...
A stage is the stretch from one seam to the next. Prints Toffolis as written and as run a shot,
and the live-qubit maximum before a Toffoli, per stage.
"""
import csv
import sys


def main():
    rows = list(csv.DictReader(open(sys.argv[1] + "/tof.tsv"), delimiter="\t"))
    seams = [(l.split()[0], int(l.split()[1])) for l in open(sys.argv[2]) if l.strip() and not l.startswith("#")]
    tot_w = tot_r = 0
    print(f"{'stage':<34}{'from':>12}{'to':>12}{'written':>10}{'run':>11}{'live max':>9}")
    for (a, ka), (b, kb) in zip(seams, seams[1:]):
        sel = [r for r in rows if ka <= int(r["k"]) < kb]
        w = len(sel)
        run = sum(int(r["exec"]) for r in sel) / 2048
        live = max((int(r["live"]) for r in sel), default=0)
        tot_w += w
        tot_r += run
        print(f"{a + ' -> ' + b:<34}{ka:>12}{kb:>12}{w:>10}{run:>11.1f}{live:>9}")
    print(f"{'all':<58}{tot_w:>10}{tot_r:>11.1f}")


if __name__ == "__main__":
    main()
