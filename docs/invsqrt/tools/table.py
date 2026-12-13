#!/usr/bin/env python3
"""Build the generated tables of docs/invsqrt/public.md from our own measurements.

    .venv/bin/python -I docs/invsqrt/tools/table.py            # rewrites the marked blocks in public.md

Inputs: data/public/invsqrt/index.tsv (collect.py), docs/invsqrt/public_scores.tsv
(score.py), docs/invsqrt/public_structure.jsonl (structure_all.sh), the catalogue's
manifest.csv (the cost its maintainer measured, used as the claimed cost) and
runs/invsqrt/public/ev-*.json (the ./ev runs). Blocks replaced: candidates, frontier.
"""
import csv
import glob
import json
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
REF = 2076774.233715282


def family(q, ops, rot):
    if q >= 190:
        return "A baseline NR"
    if q >= 100:
        return "B early own"
    if q >= 69:
        return "C early table"
    if q >= 62:
        return "D 62q table+Horner"
    if q == 46:
        return "E Syed 46q"
    if q in (43, 44):
        return "E Syed 44q"
    if q == 39:
        return "F family C 39q"
    if q == 37 and ops > 50000:
        return "G 37q SUaC layout"
    if q == 37:
        return "H family C 37q"
    if q == 36:
        return "H family C 36q"
    return "?"


def load():
    idx = {}
    for r in csv.DictReader(open(os.path.join(ROOT, "data/public/invsqrt/index.tsv"), encoding="utf-8"), delimiter="\t"):
        idx[r["sha256"][:12]] = r
    sc = {r["sha12"]: r for r in csv.DictReader(open(os.path.join(ROOT, "docs/invsqrt/public_scores.tsv")), delimiter="\t")}
    st = {}
    p = os.path.join(ROOT, "docs/invsqrt/public_structure.jsonl")
    if os.path.isfile(p):
        for line in open(p):
            j = json.loads(line)
            st[j["sha12"]] = j
    man = {}
    mp = os.path.join(ROOT, "data/public/_src/dataset/manwithacat/vqcc-apache-public-circuits/manifest.csv")
    for r in csv.DictReader(open(mp, newline="", encoding="utf-8")):
        if r["task"] == "invsqrt":
            man[r["sha12"]] = r
    ev = {}
    for f in glob.glob(os.path.join(ROOT, "runs/invsqrt/public/ev-*.json")):
        try:
            j = json.load(open(f))
        except ValueError:
            continue
        ev[j["sha256"][:12]] = j
    return idx, sc, st, man, ev


def rows():
    idx, sc, st, man, ev = load()
    out = []
    for s, i in idx.items():
        x = sc.get(s, {})
        e = ev.get(s)
        m = man.get(s, {})
        q = int(x.get("Q") or 0)
        ops = int(x.get("ops") or 0)
        if e and e.get("status") == "PASS" and e.get("cost"):
            cost, rung, lid = float(e["cost"]), int(e["rung"]), e["id"]
        elif x.get("full_cost"):
            cost, rung, lid = float(x["full_cost"]), 2, ""
        else:
            cost, rung, lid = float(x["x1_cost"]), 1, ""
        status = e["status"] if e else (x.get("full_status") or x.get("x1_status"))
        out.append(dict(
            sha12=s, q=q, ops=ops, tof=float(x["x1_toffoli"]), rot=float(x["x1_rotations"]), t=float(x["x1_t"]),
            tper=float(x["x1_t_per_rotation"]), cost=cost, rung=rung, lid=lid, status=status,
            worst=float(x["x1_worst_err_over_tol"]), claimed=float(m["local_task_score"]) if m.get("local_task_score") else None,
            author=i["author"], seen=i["first_seen"], licence=i["license"].split(" (")[0], fam=family(q, ops, float(x["x1_rotations"])),
            struct=st.get(s)))
    out.sort(key=lambda r: r["cost"])
    return out


def seen_text(s):
    return s[:10] + " (Atlas scan)" if "Atlas" in s else s[:16]


def candidates_md(rs):
    lines = ["| sha12 | Q | Toffoli/shot | rot. | T/rot. | cost | ratio | verdict (worst error / tol) | claimed | author (first publisher) | first seen (UTC) | license | family |",
             "|---|---:|---:|---:|---:|---:|---:|---|---:|---|---|---|---|"]
    for r in rs:
        verdict = f"{r['status']} rung {r['rung']}" + (f" `{r['lid']}`" if r["lid"] else "") + f" ({r['worst']:.4f})"
        claimed = f"{r['claimed']:,.2f}" if r["claimed"] else "-"
        lines.append(f"| `{r['sha12']}` | {r['q']} | {r['tof']:,.2f} | {r['rot']:.0f} | {r['tper']:.2f} | {r['cost']:,.2f} | {REF / r['cost']:.4f} | "
                     f"{verdict} | {claimed} | {r['author'][:44]} | {seen_text(r['seen'])} | {r['licence']} | {r['fam']} |")
    return "\n".join(lines)


def frontier_md(rs):
    best = None
    lines = ["| first seen (UTC) | sha12 | Q | Toffoli/shot | rot. | cost | ratio | step | author (first publisher) | family |",
             "|---|---|---:|---:|---:|---:|---:|---:|---|---|"]
    n = 0
    for r in sorted(rs, key=lambda r: (r["seen"], r["cost"])):
        # a step must beat the best by more than 1.5 cost units: fresh draws and the same file
        # measured at another rung differ by up to about 0.7
        if best is None or r["cost"] < best - 1.5:
            step = "" if best is None else f"{100 * (r['cost'] / best - 1):+.3f}%"
            best = r["cost"]
            n += 1
            lines.append(f"| {seen_text(r['seen'])} | `{r['sha12']}` | {r['q']} | {r['tof']:,.2f} | {r['rot']:.0f} | {r['cost']:,.2f} | {REF / r['cost']:.4f} | {step} | {r['author'][:40]} | {r['fam']} |")
    return "\n".join(lines), n


def main():
    rs = rows()
    blocks = {"candidates": candidates_md(rs)}
    blocks["frontier"], n = frontier_md(rs)
    path = os.path.join(ROOT, "docs/invsqrt/public.md")
    text = open(path, encoding="utf-8").read()
    for name, md in blocks.items():
        pat = re.compile(rf"(<!-- {name}:begin -->\n).*?(<!-- {name}:end -->)", re.S)
        if not pat.search(text):
            raise SystemExit(f"marker for {name} not found")
        text = pat.sub(lambda m: m.group(1) + md + "\n" + m.group(2), text)
    open(path, "w", encoding="utf-8").write(text)
    print(len(rs), "candidates;", n, "frontier steps")


if __name__ == "__main__":
    main()
