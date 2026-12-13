#!/usr/bin/env python3
"""Score every file in data/public/invsqrt/ with our own verifier.

    .venv/bin/python -I docs/invsqrt/tools/score.py            # vqk cost + every x once (rung 1)
    ./q --name "invsqrt public full" -- .venv/bin/python -I docs/invsqrt/tools/score.py --full [--only sha12,...]
                                                               # + 64 shots per x (rung 2 size, one salt)

Each vqk result is kept in runs/invsqrt/public/<sha12>.{cost,x1,full}.json and not run
again. The table goes to docs/invsqrt/public_scores.tsv. The circuits are parsed by
vqk only; nothing downloaded is executed.
"""
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
VQK = os.path.join(ROOT, "build", "clang-release", "vqk")
PUB = os.path.join(ROOT, "data", "public", "invsqrt")
RUN = os.path.join(ROOT, "runs", "invsqrt", "public")
REF = 2076774.233715282


def vqk(args, out):
    if os.path.isfile(out):
        try:
            return json.load(open(out))
        except ValueError:
            pass
    p = subprocess.run([VQK] + args, capture_output=True, text=True)
    try:
        j = json.loads(p.stdout)
    except ValueError:
        j = {"status": "ERROR", "error": (p.stderr or p.stdout).strip()[:300]}
    with open(out, "w") as f:
        json.dump(j, f, indent=1)
    return j


def main():
    full = "--full" in sys.argv
    only = None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))
    os.makedirs(RUN, exist_ok=True)
    rows = []
    for path in sorted(glob.glob(os.path.join(PUB, "*.kmb")) + glob.glob(os.path.join(PUB, "*.kmx"))):
        s12 = os.path.basename(path)[:12]
        cost = vqk(["cost", path], os.path.join(RUN, s12 + ".cost.json"))
        regs = cost.get("registers", [])
        ok_reg = len(regs) == 1 and regs[0].get("name") == "x" and regs[0].get("size") == 22
        x1 = vqk(["verify", "invsqrt", path, "--shots-per-x", "1"], os.path.join(RUN, s12 + ".x1.json"))
        fj = {}
        fpath = os.path.join(RUN, s12 + ".full.json")
        if full and (only is None or s12 in only):
            fj = vqk(["verify", "invsqrt", path, "--shots-per-x", "64"], fpath)
            print(s12, fj.get("status"), fj.get("score"), flush=True)
        elif os.path.isfile(fpath):
            fj = json.load(open(fpath))
        rows.append((s12, cost, x1, fj, ok_reg, os.path.getsize(path)))

    def g(j, k, fmt="{}"):
        v = j.get(k)
        return "" if v is None else fmt.format(v)

    rows.sort(key=lambda r: (r[3].get("score") or r[2].get("score") or 1e99))
    with open(os.path.join(ROOT, "docs", "invsqrt", "public_scores.tsv"), "w") as out:
        out.write("sha12\tbytes\tops\tQ\ttoffoli_static\tx1_status\tx1_toffoli\tx1_rotations\tx1_t\tx1_t_per_rotation\tx1_cost\tx1_ratio\t"
                  "x1_worst_err_over_tol\tx1_failed\tx1_worst_x\tfull_status\tfull_toffoli\tfull_cost\tfull_ratio\tfull_worst_err_over_tol\tfull_failed\tregister_ok\n")
        for s12, cost, x1, fj, ok_reg, size in rows:
            out.write("\t".join([
                s12, str(size), g(cost, "num_ops"), g(cost, "num_qubits"), g(cost, "max_toffoli_count"),
                g(x1, "status"), g(x1, "toffoli_count", "{:.4f}"), g(x1, "rotation_count", "{:.4f}"), g(x1, "t_count", "{:.4f}"),
                g(x1, "rotation_t_each", "{:.4f}"), g(x1, "score", "{:.2f}"),
                "" if not x1.get("score") else "{:.4f}".format(REF / x1["score"]),
                g(x1, "worst_error_over_tolerance", "{:.6f}"), g(x1, "failed_shots"), g(x1, "worst_x"),
                g(fj, "status"), g(fj, "toffoli_count", "{:.4f}"), g(fj, "score", "{:.2f}"),
                "" if not fj.get("score") else "{:.4f}".format(REF / fj["score"]),
                g(fj, "worst_error_over_tolerance", "{:.6f}"), g(fj, "failed_shots"), "yes" if ok_reg else "NO",
            ]) + "\n")
    print(len(rows), "files scored", file=sys.stderr)


if __name__ == "__main__":
    main()
