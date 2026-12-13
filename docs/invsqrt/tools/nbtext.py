#!/usr/bin/env python3
"""Print a downloaded notebook's cells as plain text (it is data: nothing is executed).

    .venv/bin/python -I docs/invsqrt/tools/nbtext.py <notebook.ipynb> [--grep REGEX] [--ctx N] [--outputs]

With --grep only the lines matching REGEX (case-insensitive) are printed, with N lines of
context. --outputs also prints the text outputs stored in the notebook.
"""
import json
import re
import sys


def main():
    args = sys.argv[1:]
    path = args[0]
    pat = None
    ctx = 0
    outputs = "--outputs" in args
    if "--grep" in args:
        pat = re.compile(args[args.index("--grep") + 1], re.I)
    if "--ctx" in args:
        ctx = int(args[args.index("--ctx") + 1])
    nb = json.load(open(path, encoding="utf-8"))
    lines = []
    for n, cell in enumerate(nb.get("cells", [])):
        src = cell.get("source", "")
        if isinstance(src, list):
            src = "".join(src)
        lines.append(f"=== cell {n} [{cell.get('cell_type')}]")
        lines.extend(src.splitlines())
        if outputs:
            for o in cell.get("outputs", []):
                t = o.get("text") or o.get("data", {}).get("text/plain") or ""
                if isinstance(t, list):
                    t = "".join(t)
                if t:
                    lines.append(f"--- output of cell {n}")
                    lines.extend(t.splitlines())
    if pat is None:
        print("\n".join(lines))
        return
    keep = set()
    for i, line in enumerate(lines):
        if pat.search(line):
            keep.update(range(max(0, i - ctx), min(len(lines), i + ctx + 1)))
    last = -2
    for i in sorted(keep):
        if i != last + 1:
            print("...")
        print(lines[i][:400])
        last = i


if __name__ == "__main__":
    main()
