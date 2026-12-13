#!/usr/bin/env python3
"""Write credits/invsqrt/<sha12>.md for the public files studied in docs/invsqrt/public.md.

    .venv/bin/python -I docs/invsqrt/tools/credits.py

Source, version, date, other carriers and the licence evidence come from the catalogue's
manifest.csv; the measured line from our own runs (table.py's rows); author, licence
wording and "what it is" for each file are written here by hand from what we read.
"""
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import table  # noqa: E402

ROOT = table.ROOT
REF = table.REF

# sha12 -> (one line, author, licence statement or None for the catalogue's, what it is)
STUDIED = {
    "19ac00a3612d": (
        "the public best on Dec 2 2026: 36-qubit family-C inverse square root",
        "Aaron Flouro and team (Kaggle `aaronflouro`); built on Elias T.-H. Shieh (`b05204047elias`), goodpjw2008 and maoxin123; upstream Syed Asad Ali, team ThemBones, Rithvik Redrouthu, varianceofx, evgendvorkin (per the bundle's NOTICE)",
        "Apache-2.0, stated in `NOTICE.txt` of the dataset `aaronflouro/vqcc-33-62172-bundle` (read Dec 3: \"released under Apache-2.0\", with these credits) and in the dataset's licence field",
        "maoxin123's 36-qubit family-C circuit (normalize; an in-place root whose exact digits reach at least 2^-3, with a 13-bit root register on q9 to q21; correction stages; a higher-order stage; a main division of 22 rows; 33 positional rotations on 4 wires) with Shieh's deferred phase repair and his one-branch block, re-implemented by the Flouro team, plus their own fold (\"H1-return pre-block CCZ fold\"). 1,762 Toffolis as written, 48 never run. Taken apart in docs/invsqrt/public.md section 5."),
    "4c903fac9442": (
        "Shieh's second pass on the 36-qubit record (the parent of the public best)",
        "Elias T.-H. Shieh (Kaggle `b05204047elias`), notebook version 4 per goodpjw2008's notes; the catalogue records the copy in goodpjw2008's notebook as first seen",
        None,
        "`c04bf1d0` with one measurement written to a fresh bit so that one branch of a two-branch repair never runs; the phase is paid by nine conditional T and S gates. 1.22 fewer Toffolis a shot by our scan (the notes say 1.25), 3.5 more T."),
    "c04bf1d09ff7": (
        "Shieh's deferred phase repair on maoxin123's 36-qubit file",
        "Elias T.-H. Shieh (Kaggle `b05204047elias`), on maoxin123's `c52e0b94`",
        None,
        "three measurement kicks that `c52e0b94` repaid at once with Toffolis are repaid later by Z and CZ on values the circuit holds anyway: 1,446.31 to 1,435.00 Toffolis a shot at the same 36 qubits and the same margin. Known to us from goodpjw2008's notes and our diff of executed counts; the author's notebook is not readable through the API (403)."),
    "c52e0b946cdd": (
        "maoxin123's first 36-qubit inverse square root",
        "maoxin123 (Kaggle `maoxin123`); credits Syed Asad Ali, team ThemBones (Danish Ali), Rithvik Redrouthu, varianceofx, evgendvorkin",
        "Apache-2.0, stated in the notebook text (read Dec 3: \"The notebook code and our `invsqrt` circuit are licensed under Apache-2.0\")",
        "the family-C plan at 36 qubits (the author's parameters m = 7, R = 0, MR = 0, H = 0): one wire fewer than `fb9f8e5a` for +44.4 Toffolis, and a paired zero-Toffoli CX that raises the rotation margin. Embedded in the notebook as lzma + base64; no generator."),
    "fb9f8e5aa5ce": (
        "maoxin123's best 37-qubit inverse square root",
        "maoxin123 (Kaggle `maoxin123`); same credits as `c52e0b94`",
        "Apache-2.0, stated in the notebook text (read Dec 3)",
        "the 37-qubit family-C netlist (36,521 instructions, 2,023 Toffolis as written of which 785 conditional, 1,401.9 run; rotations on 4 wires). Stage list from the notebook: shift normalisation, a short square root, two correction divisions, a higher-order stage, the main divider, an end router into 33 Z rotations."),
    "d2148a7cd7a4": (
        "team Shut up and Calculate's 37-qubit milestone file",
        "Rithvik Redrouthu and team Shut up and Calculate (Kaggle `rithvikredrouthu`); Syed Asad Ali credited first in their dataset NOTICE (per the catalogue)",
        None,
        "a 37-qubit layout released as a compiled circuit only: 60,767 instructions, 1,553 Toffolis as written of which 264 sit inside condition blocks, 33 rotations on 8 wires. Holds exact root digits down to 2^-3 like the maoxin123 line. Profiled by one line in public.md section 6."),
    "bb676b95f94c": (
        "the best file of the Shut up and Calculate 37-qubit layout",
        "varianceofx (phase edit) on team Shut up and Calculate's `d2148a7c`",
        None,
        "`d2148a7c` with three T rotations replaced by two S gates (5.5 T-like gates a shot instead of 8.5)."),
    "68eb8c13ebc7": (
        "the public file with the fewest Toffolis below 62 qubits (39 qubits)",
        "Areeb Ali (Kaggle `areebbb`), on team ThemBones' family C",
        None,
        "a 39-qubit family-C file at 1,339.87 Toffolis a shot (the ThemBones milestone file runs 1,379.37), with a tighter margin (29.31 T per rotation). Published as outputs only. Its phase table is in docs/invsqrt/public.md section 5.7: ordinary 7-carry adders in DIV1 and DIV2 (two fixed-divisor divisions), the two-wire adder with deferred repair in MAIN only."),
    "c639a045edc8": (
        "team ThemBones' 39-qubit family-C milestone file",
        "Danish Ali and team ThemBones (Kaggle `danishlynxthembones`); fork of Syed Asad Ali's generator",
        "Apache-2.0: the dataset licence field, and the `LICENSE` and `NOTICE` files of the generator dataset `danishlynxthembones/vqcc-thembones-milestone-generators` (read Dec 3), which reproduce Syed Asad Ali's notice",
        "family C as its generator's docstring gives it: normalize, an 8-digit in-place root Q, δ = n − (8Q+4)², two correction divisions by d = 2Q+1, a higher-order stage, a main division, a 27-slot word routed by k into the rotations. 33 rotations on 27 wires. The generator and an exact integer model are public; we read them and did not run them."),
    "70fe5f79d56b": (
        "Syed Asad Ali's last own-generator file (43 qubits)",
        "Syed Asad Ali (Kaggle `syed3000`), with a team of AI agents (per his NOTICE)",
        None,
        "root + table + divider at 43 qubits, 34 rotations on 28 wires. The catalogue marks it as rebuilt byte for byte from the public generator dataset `syed3000/vqcc-own-circuit-portfolio`."),
    "47b318383a03": (
        "Syed Asad Ali's first 44-qubit file",
        "Syed Asad Ali (Kaggle `syed3000`)",
        None,
        "the 46-qubit design two wires narrower: 1,458.25 Toffolis, 34 rotations (not 33)."),
    "89fb0a721df8": (
        "the best 44-qubit file",
        "maoxin123, on Syed Asad Ali's 44-qubit generator line",
        None,
        "Syed Asad Ali's 44-qubit design after maoxin123's edits: 1,449.93 Toffolis, 33 rotations on 28 wires."),
    "321aff836362": (
        "Syed Asad Ali's 46-qubit file, the first root + table + divider design",
        "Syed Asad Ali (Kaggle `syed3000`)",
        None,
        "normalize, an in-place square root (exact root digits down to 2^-3 are on the wires for most of the circuit), a 128-row table and a product, one divider; 33 rotations, one per weight 2^-4 to 2^-36, on 27 wires. The subject of manwithacat's Fortysix."),
    "1ba197b02771": (
        "the best 46-qubit file",
        "Inevitable (Kaggle `masonbradleygilhool`), on Syed Asad Ali's 46-qubit line",
        None,
        "Syed Asad Ali's 46-qubit design after public single-gate edits: 1,478.75 Toffolis."),
    "9c708f7b9abc": (
        "the best 62-qubit table + Horner file",
        "Asterios Panoras (splice), of WCao24's and Thomas Gamet's files, on maoxin123's and Syed Asad Ali's 62-qubit line (mrmeows, busyaprime, yoyobar upstream)",
        None,
        "8-bit semi-log table, degree-2 Horner evaluation, the phase streamed out on 4 wires in two streams: 41 rotations (weights 2^-11 to 2^-18 twice), 240 Toffolis before the first rotation, 497 between the first and the last. 1,213.87 Toffolis, the fewest of any public file, on 62 wires."),
    "85ead04e2462": (
        "an early table design at 76 qubits",
        "Magmucot (Kaggle `magmacot`)",
        None,
        "coefficient lookup and polynomial, 44 rotations applied on 2 wires while the arithmetic runs."),
    "12729d9fd6bf": (
        "the best of the early compute-rotate-uncompute designs (105 qubits)",
        "Farhana Zahra (Kaggle `farhanazahra`)",
        None,
        "computes a result register, rotates its 35 wires, uncomputes: 1,610 Toffolis, 35 rotations."),
}


# sha12 -> the "Use" line, for the files we build on (every other entry is reference only)
USE = {
    "19ac00a3612d": "built on by `gen/invsqrt/base.cc`: the generator's input, named by this SHA-256 and re-emitted exactly "
                    "(`gen/invsqrt/replay.h`); every change of ours is a named instruction range replaced in that generator",
}


def main():
    man = {}
    mp = os.path.join(ROOT, "data/public/_src/dataset/manwithacat/vqcc-apache-public-circuits/manifest.csv")
    for r in csv.DictReader(open(mp, newline="", encoding="utf-8")):
        if r["task"] == "invsqrt":
            man[r["sha12"]] = r
    rs = {r["sha12"]: r for r in table.rows()}
    idx = table.load()[0]
    out = os.path.join(ROOT, "credits", "invsqrt")
    os.makedirs(out, exist_ok=True)
    for s, (line, author, licence, what) in STUDIED.items():
        m, r, i = man[s], rs[s], idx[s]
        src = f"{m['source_notebook_url']} (version {m['source_notebook_version']}, {m['release_date']} UTC; inside it: `{m['output_path']}`)"
        if s == "19ac00a3612d":
            src = ("https://www.kaggle.com/datasets/aaronflouro/vqcc-33-62172-bundle (version 1, 2026-12-02 17:24 UTC; inside it: "
                   "`submission_zip.bin:invsqrt.kmb`), with the notebook https://www.kaggle.com/code/aaronflouro/pushing-the-limits-bundle-apache-2-0")
        also = [u for u in m["also_found_in"].split(";") if u][:6]
        if s == "19ac00a3612d":
            also = [m["source_notebook_url"] + " (version 97, 2026-12-02 17:35 UTC, the catalogue's first sighting)"] + also[:5]
        also.append(f"https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits (`circuits/invsqrt/{s}.kmb`, our copy)")
        if licence is None:
            licence = f"{m['licence']}, as the catalogue records it ({m['licence_evidence'].split(': ', 1)[-1]}); not re-read by us"
        rung = f"rung {r['rung']}" + (f", ledger id `{r['lid']}`" if r["lid"] else ", every x once (`vqk verify invsqrt --shots-per-x 1`), no ledger entry")
        claim = f"{float(m['local_task_score']):,.2f}" if m.get("local_task_score") else "nothing"
        text = f"""# {s} — {line}

- **File**: `data/public/invsqrt/{s}.kmb`, {int(i['bytes']):,} bytes
- **SHA-256**: `{i['sha256']}`
- **Author**: {author}
- **Source**: {src}, retrieved 2026-12-03.
  Also in: {'; '.join(also)}
- **License**: {licence}
- **Use**: {USE.get(s, "studied and measured, reference only")}
- **Measured**: Q {r['q']}, Toffoli {r['tof']:,.2f} per shot, {r['rot']:.0f} rotations at {r['tper']:.2f} T, cost {r['cost']:,.2f},
  {REF / r['cost']:.4f}x the reference ({rung}); worst error {r['worst']:.6f} of the tolerance;
  the catalogue's official-verifier run at the default salt gives {claim}
- **What it is**: {what}
"""
        # one spelling in the prose ("license"); names in code spans, such as the catalogue's
        # `licence` columns, are left as they are
        parts = re.split(r"(`[^`]*`)", text)
        for k in range(0, len(parts), 2):
            parts[k] = parts[k].replace("licences", "licenses").replace("licence", "license")
        open(os.path.join(out, s + ".md"), "w", encoding="utf-8").write("".join(parts))
    print(len(STUDIED), "credit entries written to", out)


if __name__ == "__main__":
    main()
