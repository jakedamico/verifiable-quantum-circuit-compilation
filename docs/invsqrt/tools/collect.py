#!/usr/bin/env python3
"""Collect every public invsqrt candidate in the shared cache into data/public/invsqrt/.

    .venv/bin/python -I docs/invsqrt/tools/collect.py

Reads (never executes) data/public/_src/: the catalogue's manifest.csv and its
circuits/invsqrt/*.kmb, and every other file named in docs/invsqrt/tools/sources.tsv
(columns: path under data/public/_src, URL, path inside the source, version or date,
author, licence, licence evidence). Files are de-duplicated by SHA-256, copied to
data/public/invsqrt/<sha12>.kmb (the Circuit Atlas's text files stay .kmx and are indexed
under the SHA-256 of the .kmb they serialize to, from `vqk sha`), and listed in
data/public/invsqrt/index.tsv:
sha256, bytes, author, license, first seen, sources ("URL | path inside | version or
date", separated by " ;; ").
"""
import csv
import glob
import hashlib
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
SRC = os.path.join(ROOT, "data", "public", "_src")
OUT = os.path.join(ROOT, "data", "public", "invsqrt")
CAT = os.path.join(SRC, "dataset", "manwithacat", "vqcc-apache-public-circuits")
CAT_URL = "https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    os.makedirs(OUT, exist_ok=True)
    cand = {}  # sha -> dict

    def add(path, author, licence, first_seen, source, rank):
        if not os.path.isfile(path):
            print("missing:", path, file=sys.stderr)
            return None
        s = sha256(path)
        c = cand.setdefault(s, dict(path=path, bytes=os.path.getsize(path), authors=[], licences=[], seen=[], sources=[]))
        if author:
            c["authors"].append((rank, author))
        if licence:
            c["licences"].append((rank, licence))
        if first_seen:
            c["seen"].append(first_seen)
        if source and source not in c["sources"]:
            c["sources"].append(source)
        return s

    # 1. the catalogue
    manifest = os.path.join(CAT, "manifest.csv")
    rows = [r for r in csv.DictReader(open(manifest, newline="", encoding="utf-8")) if r["task"] == "invsqrt"]
    missing = 0
    # the catalogue's structure/index.csv has the release time where manifest.csv has only the date
    release = {}
    sidx = os.path.join(CAT, "structure", "index.csv")
    if os.path.isfile(sidx):
        for r in csv.DictReader(open(sidx, newline="", encoding="utf-8")):
            if r["task"] == "invsqrt":
                release[r["sha12"]] = r["release"]
    for r in rows:
        t = release.get(r["sha12"], "")
        if ":" not in r["release_date"] and t.startswith(r["release_date"]) and ":" in t:
            r["release_date"] = t[:16]
    for r in rows:
        p = os.path.join(CAT, "circuits", "invsqrt", r["sha12"] + ".kmb")
        if not os.path.isfile(p):
            missing += 1
            continue
        s = sha256(p)
        if s != r["sha256"]:
            print("catalogue hash mismatch:", r["sha12"], s, file=sys.stderr)
        src = f"{r['source_notebook_url']} | {r['output_path']} | v{r['source_notebook_version']} {r['release_date']}"
        add(p, r["author"], r["licence"] + " (catalogue: " + r["licence_evidence"].split(": ", 1)[-1][:90] + ")",
            r["release_date"] or r["first_seen"], src, 1)
        for u in filter(None, r["also_found_in"].split(";")):
            add(p, None, None, None, f"{u} | (per catalogue also_found_in) | -", 9)
        add(p, None, None, None, f"{CAT_URL} | circuits/invsqrt/{r['sha12']}.kmb | fetched 2026-12-03", 9)
    print(f"catalogue: {len(rows)} invsqrt rows, {missing} files not fetched", file=sys.stderr)

    # 2. our own fetches
    extra = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sources.tsv")
    if os.path.isfile(extra):
        for line in open(extra, encoding="utf-8"):
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            f = line.split("\t")
            rel, url, inside, ver, author, licence, evidence = (f + [""] * 7)[:7]
            lic = f"{licence} ({evidence})" if evidence else licence
            add(os.path.join(SRC, rel), author, lic, ver, f"{url} | {inside} | {ver}", int(f[7]) if len(f) > 7 and f[7] else 5)

    # 3. the QCC Circuit Atlas: invsqrt circuits it holds as .kmx text, named by the SHA-256
    # of the .kmb they were converted from. vqk parses the text and gives the SHA-256 of the
    # canonical .kmb serialization; that is the hash a .kmx candidate is indexed under.
    atlas = os.path.join(SRC, "dataset", "asteriospanoras", "qcc-circuit-atlas")
    acsv = os.path.join(atlas, "circuits.csv")
    if os.path.isfile(acsv):
        arows = {r["sha12"]: r for r in csv.DictReader(open(acsv, newline="", encoding="utf-8")) if r["task"] == "invsqrt"}
        for f in sorted(glob.glob(os.path.join(atlas, "kmx", "invsqrt", "*.kmx"))):
            s12 = os.path.basename(f)[:12]
            p = subprocess.run([os.path.join(ROOT, "build", "clang-release", "vqk"), "sha", f], capture_output=True, text=True)
            try:
                canon = json.loads(p.stdout)["circuit_sha256"]
            except (ValueError, KeyError):
                print("vqk cannot read", f, p.stderr.strip()[:200], file=sys.stderr)
                continue
            if canon[:12] != s12:
                print(f"atlas {s12}.kmx re-serializes to {canon[:12]}", file=sys.stderr)
            r = arows.get(s12, {})
            c = cand.setdefault(canon, dict(path=f, bytes=os.path.getsize(f), authors=[], licences=[], seen=[], sources=[]))
            c["authors"].append((3, r.get("author", "?") + " (Kaggle handle, per the Atlas)"))
            c["licences"].append((3, "Apache-2.0 (Atlas: " + r.get("licence_basis", "")[:110] + ")"))
            if r.get("first_seen_date"):
                c["seen"].append(r["first_seen_date"] + " (Atlas scan date)")
            c["sources"].append(f"{r.get('first_source_url', '?')} | {r.get('first_source_path', '?')} | per the Atlas")
            c["sources"].append(f"https://www.kaggle.com/datasets/asteriospanoras/qcc-circuit-atlas | kmx/invsqrt/{s12}.kmx "
                                f"(text form, SHA-256 of the text {sha256(f)[:16]}...) | dataset of 2026-11-20, fetched 2026-12-03")

    with open(os.path.join(OUT, "index.tsv"), "w", encoding="utf-8") as out:
        out.write("sha256\tbytes\tauthor\tlicense\tfirst_seen\tsources\n")
        for s, c in sorted(cand.items()):
            ext = ".kmx" if c["path"].endswith(".kmx") else ".kmb"
            dst = os.path.join(OUT, s[:12] + ext)
            if not os.path.isfile(dst):
                shutil.copyfile(c["path"], dst)
                os.chmod(dst, 0o444)
            elif sha256(dst) != (s if ext == ".kmb" else sha256(c["path"])):
                raise SystemExit("hash clash or edited copy: " + dst)
            author = sorted(c["authors"])[0][1] if c["authors"] else "?"
            licence = sorted(c["licences"])[0][1] if c["licences"] else "none stated"
            seen = sorted(c["seen"])[0] if c["seen"] else "?"
            out.write("\t".join([s, str(c["bytes"]), author, licence, seen, " ;; ".join(c["sources"])]) + "\n")
    print(f"{len(cand)} distinct files in {OUT}", file=sys.stderr)


if __name__ == "__main__":
    main()
