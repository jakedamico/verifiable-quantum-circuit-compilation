# B1 invsqrt: the public circuit set, measured

Written Dec 3 2026, 04:10 to 05:15 UTC (the night of Dec 2), by the invsqrt public-circuit
agent. `docs/invsqrt/research.md` is the literature and field report; this file is the
part it did not do: the public files on this machine, measured with our own verifier, and
the best one taken apart. Nothing here is submitted; public circuits are reference and
starting-point material (CLAUDE.md).

How each number was measured:

| Tag | Command | What it is |
|---|---|---|
| **[cost]** | `vqk cost <file>` | counts as written, Q, registers, SHA-256 |
| **[rung 1]** | `vqk verify invsqrt <file> --shots-per-x 1` | every x in [1, 3,133,452] once, our verifier; exact margin, Toffoli mean over one draw of outcomes |
| **[rung 2]** | `./ev run ... --rung 2` | our verifier, 64 shots per x, 3 random salts; the cost is the worst salt's |
| **[rung 3]** | `./ev run ... --public --rung 3` | the official verifier, unchanged, on Kaggle's `kickmix.so`, 64 shots per x, 3 random salts; the cost is the worst salt's |
| **[scan]** | `gen_invsqrt_pubscan <file> <out> --steps 32` then `docs/invsqrt/tools/phases.py` | 65,536 inputs (every bit length of x equally often) stepped one instruction at a time; Toffolis per shot by phase, live qubits after every instruction |
| **[catalogue]** | `manifest.csv` of `manwithacat/vqcc-apache-public-circuits`, fetched Dec 3 04:12 UTC | its maintainer's official-verifier run at the default salt; used as the *claimed* cost |

Ledger ids are `experiments.jsonl` ids (`./ev log`). The rung-1 table is
`docs/invsqrt/public_scores.tsv` (`docs/invsqrt/tools/score.py`); the raw vqk output of
every file is in `runs/invsqrt/public/`.

To redo it, from the worktree, with `P=.venv/bin/python -I` (the scripts read downloaded
files as data and run nothing downloaded):

```
$P docs/invsqrt/tools/collect.py            # data/public/_src -> data/public/invsqrt/ + index.tsv
$P docs/invsqrt/tools/score.py              # vqk cost + every x once -> public_scores.tsv (1 min)
docs/invsqrt/tools/structure_all.sh         # one summary line per file -> public_structure.jsonl (1 min)
build/clang-release/gen_invsqrt_pubscan data/public/invsqrt/19ac00a3612d.kmb runs/invsqrt/pubscan/19ac00a3612d --steps 32
$P docs/invsqrt/tools/phases.py phases runs/invsqrt/pubscan/19ac00a3612d docs/invsqrt/tools/cuts_19ac00a3612d.json
$P docs/invsqrt/tools/phases.py rows|values runs/invsqrt/pubscan/19ac00a3612d
$P docs/invsqrt/tools/table.py              # the tables of sections 3 and 4 of this file
$P docs/invsqrt/tools/credits.py            # credits/invsqrt/<sha12>.md
```

## 1. The public best tonight

| | |
|---|---|
| File | `19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1`, 300,783 bytes, 35,426 instructions **[cost]** |
| Author | Aaron Flouro's team (Kaggle `aaronflouro`), on Elias T.-H. Shieh's two passes over maoxin123's 36-qubit `c52e0b94`. First published Dec 2 17:24 UTC in the dataset `aaronflouro/vqcc-33-62172-bundle` (Apache-2.0 NOTICE). The catalogue credits Ertuğrul Özer, whose notebook carried the same bytes 11 minutes later |
| Q | 36 **[cost]** |
| Toffolis per shot | 1,433.237 **[rung 1]**; 1,433.251 **[rung 2, first salt]**; 1,762 as written |
| Rotations per shot | 33, all unconditional; 28.5868 T each (ε = 3.0347e-13) = 7.1467 Toffoli-equivalents each, 235.84 in all **[rung 1]** |
| T-like gates per shot | 4.50 (1.126 Toffoli-equivalents) **[rung 1]** |
| C = Toffoli + T/4 | 1,670.204 **[rung 1]**; 1,670.217 **[rung 2]** |
| Cost | **60,127.78** (worst of 3 official salts: 60,127.746, 60,127.783, 60,127.762) **[rung 3, ledger `20261202-232454-4298`]** |
| Ratio to the baseline (2,076,774.23) | **34.5393** **[rung 3]** |
| Margin | worst error 0.998823 of the tolerance, at x = 484; smallest margin 58,803,256 units of 2^-64 turn = 3.188e-12 turn **[rung 1; the same at rungs 2 and 3]** |
| Claimed | 60,127.79 (the bundle's notebook, "on the shipped verifier"); 60,127.786 **[catalogue]** |

No later or cheaper file was found. The outputs of the notebooks that ran after the bundle were hashed
here (ozertuu *SOTA Apex 33.62315*, Dec 3 02:21; prvsiyan, Dec 3 01:34; thomasgamet,
Dec 3 04:02) or pin the hash in their source (jinusun *33.62317*, Dec 3 00:20;
goodpjw2008 *33.62285*): all carry `19ac00a3`. The board's jump from 33.40 to 33.62 on
Dec 2 came from the bundle's chemistry (3,225 Toffolis a pass instead of 3,304, per
jinusun's notebook), not from invsqrt, which moved by 0.03%.

## 2. Sources

Fetched through `tools/kfetch` into `data/public/_src/` unless marked. "License" says
what the source states and where; a Kaggle notebook's license is the Apache-2.0 footer of
its page as the catalogue recorded it per notebook (`licence_evidence` column), which we
did not re-read.

| Source | License, and where it is stated | Date (UTC) | What it holds |
|---|---|---|---|
| Dataset [`manwithacat/vqcc-apache-public-circuits`](https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits) (the catalogue) | Apache-2.0: dataset license field (`License(s): apache-2.0` from the Kaggle CLI) and its `NOTICE` | updated Dec 3 03:35 | `manifest.csv`: 845 public circuits (156 invsqrt) with SHA-256, author, source notebook and version, release time, the maintainer's official-verifier cost, license evidence, lineage notes. `circuits/invsqrt/<sha12>.kmb`: the files, all 156 fetched one by one (56 MB). `structure/index.csv`: parent and kind of change per file |
| Dataset [`aaronflouro/vqcc-33-62172-bundle`](https://www.kaggle.com/datasets/aaronflouro/vqcc-33-62172-bundle) and notebook [`aaronflouro/pushing-the-limits-bundle-apache-2-0`](https://www.kaggle.com/code/aaronflouro/pushing-the-limits-bundle-apache-2-0) | Apache-2.0: `NOTICE.txt` in the dataset ("released under Apache-2.0", with per-task credits); notebook title and text | Dec 2 17:24 | `submission_zip.bin` (78 MB, SHA-256 `8ad8ecbd...`): the team's whole 33.62172 submission; its `invsqrt.kmb` is `19ac00a3` (extracted by hand to `submission_zip.bin.d/` in the shared cache, and hashed). No generator |
| Notebook [`ozertuu/google-quantum-ai-vqcc-33-62315-sota-apex`](https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-62315-sota-apex) | Apache-2.0 (catalogue, page footer) | run Dec 3 02:21 | output `submission/invsqrt.kmb` = `19ac00a3` (hashed here); copies files from the dataset `ozertuu/quantum-sim-linalg-cache`; no invsqrt text |
| Notebook [`jinusun/vqcc-lb-33-62317-slack-tightened-chem-audit`](https://www.kaggle.com/code/jinusun/vqcc-lb-33-62317-slack-tightened-chem-audit) | Apache-2.0 (catalogue lists the author's earlier version) | run Dec 3 00:20 | the highest public score tonight; pins `19ac00a3` and names the bundle as its origin; two invsqrt audits (sections 5.4 and 5.5) |
| Notebook [`goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285`](https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285) | Apache-2.0 (catalogue, page footer) | run Dec 2 20:33 | version notes that describe Shieh's edits gate by gate (section 5.5) and the "fresh draw" files (section 3) |
| Notebooks [`maoxin123/qcc-33-328-36-qubit-invsqrt-at-60-566`](https://www.kaggle.com/code/maoxin123/qcc-33-328-36-qubit-invsqrt-at-60-566), [`maoxin123/qcc-33-314-37-qubit-invsqrt-at-60-639`](https://www.kaggle.com/code/maoxin123/qcc-33-314-37-qubit-invsqrt-at-60-639) | Apache-2.0: stated in the notebook text ("The notebook code and our `invsqrt` circuit are licensed under Apache-2.0") | Nov 30 03:14, Nov 29 13:35 | `c52e0b94` (36 qubits) and `fb9f8e5a` (37) embedded as lzma + base64; parameters and the stage list; no generator |
| Notebook `b05204047elias/vqcc-33-40-sota-deferred-phase-repair` | Apache-2.0 (catalogue, page footer) | Dec 1 04:18 | **not readable**: the Kaggle API answers 403 for its source. Its two files `c04bf1d0` and `4c903fac` came from the catalogue; its method is known from goodpjw2008's notes |
| Notebooks `prvsiyan/verifier-guided-quantum-circuit-optimization`, `thomasgamet/quantum-attempt-reset`, `darkgobelin/qc-36q-invsqrt`, `darkgobelin/qc-invsqrt-swap` | Apache-2.0 (catalogue, for the first two) | Dec 3 01:34, Dec 3 04:02, Dec 1, Nov 29 | outputs hashed here: `19ac00a3`, `c04bf1d0`, `fb9f8e5a`; nothing new |
| Dataset [`danishlynxthembones/vqcc-thembones-milestone-generators`](https://www.kaggle.com/datasets/danishlynxthembones/vqcc-thembones-milestone-generators) | Apache-2.0: `LICENSE` and `NOTICE` files in the dataset, and the dataset license field | Nov 20 16:02 | the family-C generator of the 39-qubit file: `invsqrt/src_dq18c/` (19,049 lines of Python in 29 modules), configurations, the exact integer model `invsqrt_sw_model.py`, the build log. Its `NOTICE` carries Syed Asad Ali's upstream notice. Read, not run |
| Dataset [`danishlynxthembones/vqcc-thembones-milestone-set`](https://www.kaggle.com/datasets/danishlynxthembones/vqcc-thembones-milestone-set) | Apache-2.0 (dataset license field; catalogue) | Nov 20 14:05 | the 39-qubit `c639a045` (fetched by another agent; our copy is the catalogue's, same hash) |
| Dataset [`asteriospanoras/qcc-circuit-atlas`](https://www.kaggle.com/datasets/asteriospanoras/qcc-circuit-atlas) ("QCC Circuit Atlas", 750 MB, 1,895 files) | Apache-2.0: dataset license field (Kaggle metadata). Per circuit, `circuits.csv` gives `licence` and `licence_basis`; for the 15 files we took it is "Kaggle default license of public notebooks and their outputs (Apache 2.0)", not a statement by the author | last updated Nov 20 21:24 | file list read in full; `circuits.csv` (1,840 rows) and the invsqrt files fetched one by one. 58 invsqrt circuits as `.kmx` text under `kmx/invsqrt/`, named by the SHA-256 of the `.kmb` they came from: 43 are catalogue files, **15 are not** (Q 62 to 260, the organizers' reference among them). Five `.kmb` under `best/` and `frontier/` hash to catalogue entries. It stopped on Nov 20; the catalogue is the live set |
| Notebook `manwithacat/the-real-150k-was-the-friends-we-made` | Apache-2.0 (catalogue author's own) | run Dec 3 03:55 | output `frontier_steps.csv`: 69 invsqrt frontier steps with what each changed; used for section 4's "what changed" |
| GitHub `any-context/kaggle-google-quantum-ai` (commit `9c1c1d5`, Dec 2) | Apache-2.0: `LICENSE` and `NOTICE` files | cloned Dec 3 | notes and tools named by research.md; no invsqrt circuit file |
| GitHub `andigu/uncompute` (`64b5a13`, Oct 15), `AsteriosPanoras/kaggle-portfolio` (`ecd58e7`, Dec 3), `afei8732-hub/kickmix-compiler` (`e1f57b8`, Nov 28) | Apache-2.0: `LICENSE` file in each | cloned Dec 3 | no invsqrt circuit file |
| GitHub `zikuanqi/google-verifiable-quantum-circuit-compilation` (`96190e9`, Nov 3) | MIT: `LICENSE` file | cloned Dec 3 | no invsqrt circuit file |

The GitHub clones are in `data/public/_src/github/<owner>/<repo>/` (plain
`git clone --depth 1`, read only).

## 3. All distinct candidates

171 distinct circuits (by SHA-256) in `data/public/invsqrt/`, indexed in
`data/public/invsqrt/index.tsv` with every source that carried the bytes: the catalogue's
156 as `<sha12>.kmb`, and 15 that only the Circuit Atlas holds, as `<sha12>.kmx` (the
Atlas's text form; `vqk sha` re-serializes each to the `.kmb` hash in its name, and that
hash is the one indexed). The notebook outputs and the bundle added no new bytes. Every
one of the 171 has the single 22-qubit register `x` and **passes our verifier on every
x** **[rung 1]**; the ones marked rung 2 or 3 also passed 3 salts of 64 shots per x. The
15 Atlas-only files are all at 62 qubits or more (best 94,537.5); their *claimed* column
is empty and their first-seen date is the Atlas's scan date.

Columns: Toffoli/shot, rotations, T per rotation and the worst error over tolerance are
**[rung 1]**; cost and ratio are from the highest rung reached (the ledger id is given
for rungs 2 and 3); *claimed* is **[catalogue]**. The author is the first publisher of
those bytes, which is not always the designer: lineage is in section 4.

21 of the catalogue's 156 files have exactly the gate counts of an earlier file (same Q, same
instruction count, same count of every instruction kind **[cost]**): 135 distinct gate
lists. They are of two kinds. "Fresh draws" are a public circuit with two commuting CX
gates swapped (4 bytes differ), published to get a different SHA-256 and so a different
public test draw (goodpjw2008's notes say so for `764422f0` and `446917c9`, jinusun's
for `b05cce12`). "Angle refits" keep the gates and re-solve the rotation angles; they show
as the same cost with a different worst error (`485da015` 0.9834 against `864f81cd`
0.9995). Either kind costs the same as its parent to within the shot noise of the
Toffoli mean (about ±0.3 in cost).

<!-- candidates:begin -->
| sha12 | Q | Toffoli/shot | rot. | T/rot. | cost | ratio | verdict (worst error / tol) | claimed | author (first publisher) | first seen (UTC) | license | family |
|---|---:|---:|---:|---:|---:|---:|---|---:|---|---|---|---|
| `19ac00a3612d` | 36 | 1,433.24 | 33 | 28.59 | 60,127.78 | 34.5393 | PASS rung 3 `20261202-232454-4298` (0.9988) | 60,127.79 | Aaron Flouro (team; built on Elias T.-H. Shi | 2026-12-02 17:24 | Apache-2.0 | H family C 36q |
| `b05cce1288c3` | 36 | 1,433.75 | 33 | 28.59 | 60,145.75 | 34.5290 | PASS rung 1 (0.9988) | 60,145.76 | jindata | 2026-12-02 17:51 | Apache-2.0 | H family C 36q |
| `4bce5fc08155` | 36 | 1,433.75 | 33 | 28.59 | 60,145.76 | 34.5290 | PASS rung 1 (0.9988) | 60,145.79 | Kydyrbek Kozykorpesh | 2026-12-02 01:38 | Apache-2.0 | H family C 36q |
| `4c903fac9442` | 36 | 1,433.75 | 33 | 28.59 | 60,145.80 | 34.5290 | PASS rung 3 `20261202-232834-3c2c` (0.9988) | 60,145.77 | Elias T.-H. Shieh (second pass; bytes first  | 2026-12-01 18:01 | Apache-2.0 | H family C 36q |
| `c04bf1d09ff7` | 36 | 1,434.99 | 33 | 28.59 | 60,159.25 | 34.5213 | PASS rung 3 `20261202-233637-1049` (0.9988) | 60,159.25 | Elias T.-H. Shieh | 2026-12-01 04:18 | Apache-2.0 | H family C 36q |
| `446917c980ae` | 36 | 1,435.00 | 33 | 28.59 | 60,159.32 | 34.5212 | PASS rung 1 (0.9988) | 60,159.25 | goodpjw2008 | 2026-12-01 12:16 | Apache-2.0 | H family C 36q |
| `e8620457dec3` | 36 | 1,435.00 | 33 | 28.59 | 60,159.36 | 34.5212 | PASS rung 1 (0.9988) | 60,159.25 | Kydyrbek Kozykorpesh | 2026-12-01 15:26 | Apache-2.0 | H family C 36q |
| `764422f0a153` | 36 | 1,446.31 | 33 | 28.59 | 60,566.39 | 34.2892 | PASS rung 1 (0.9988) | 60,566.50 | goodpjw2008 | 2026-11-30 04:34 | Apache-2.0 | H family C 36q |
| `c52e0b946cdd` | 36 | 1,446.31 | 33 | 28.59 | 60,566.55 | 34.2891 | PASS rung 3 `20261202-235036-b747` (0.9988) | 60,566.49 | maoxin123 | 2026-11-30 03:14 | Apache-2.0 | H family C 36q |
| `5d6f5f723a03` | 37 | 1,401.87 | 33 | 28.66 | 60,639.82 | 34.2477 | PASS rung 1 (0.9993) | 60,639.92 | Kydyrbek Kozykorpesh | 2026-11-29 15:12 | Apache-2.0 | H family C 37q |
| `fb9f8e5aa5ce` | 37 | 1,401.88 | 33 | 28.66 | 60,639.94 | 34.2476 | PASS rung 3 `20261202-235609-6d40` (0.9990) | 60,639.93 | maoxin123 | 2026-11-29 13:35 | Apache-2.0 | H family C 37q |
| `af767af281ad` | 37 | 1,401.88 | 33 | 28.66 | 60,640.16 | 34.2475 | PASS rung 1 (0.9990) | 60,639.86 | goodpjw2008 | 2026-11-30 00:08 | Apache-2.0 | H family C 37q |
| `353ca11c604a` | 37 | 1,402.37 | 33 | 28.66 | 60,658.07 | 34.2374 | PASS rung 1 (0.9993) | 60,658.39 | Kydyrbek Kozykorpesh | 2026-11-29 05:45 | Apache-2.0 | H family C 37q |
| `6709af702c0d` | 37 | 1,402.38 | 33 | 28.66 | 60,658.54 | 34.2371 | PASS rung 1 (0.9990) | 60,658.40 | maoxin123 | 2026-11-28 13:32 | Apache-2.0 | H family C 37q |
| `b08370f271ba` | 37 | 1,405.37 | 33 | 28.66 | 60,769.30 | 34.1747 | PASS rung 1 (0.9990) | 60,769.42 | YALICKJ | 2026-11-27 14:24 | Apache-2.0 | H family C 37q |
| `75e43352b4cd` | 37 | 1,405.38 | 33 | 28.66 | 60,774.06 | 34.1721 | PASS rung 1 (0.9990) | 60,774.11 | maoxin123 | 2026-11-27 03:30 | Apache-2.0 | H family C 37q |
| `bb676b95f94c` | 37 | 1,406.31 | 33 | 28.97 | 60,927.40 | 34.0860 | PASS rung 1 (0.9995) | 60,927.58 | varianceofx | 2026-11-22 06:45 | Apache-2.0 | G 37q SUaC layout |
| `6b5921453010` | 37 | 1,406.31 | 33 | 28.97 | 60,927.43 | 34.0860 | PASS rung 1 (0.9995) | 60,927.55 | prvsiyan | 2026-11-23 20:16 | Apache-2.0 | G 37q SUaC layout |
| `194ef1ad80b0` | 37 | 1,406.31 | 33 | 28.97 | 60,927.56 | 34.0860 | PASS rung 1 (0.9995) | 60,927.57 | AK1FPS | 2026-11-26 12:02 | Apache-2.0 | G 37q SUaC layout |
| `5cc06c8402ec` | 37 | 1,406.31 | 33 | 28.97 | 60,927.59 | 34.0859 | PASS rung 1 (0.9995) | 60,927.59 | Arsen Zakaryan | 2026-11-24 13:44 | Apache-2.0 | G 37q SUaC layout |
| `a6bd372f8f15` | 37 | 1,406.32 | 33 | 28.97 | 60,927.71 | 34.0859 | PASS rung 1 (0.9995) | 60,927.61 | Sachidanand | 2026-11-23 08:23 | Apache-2.0 | G 37q SUaC layout |
| `d2148a7cd7a4` | 37 | 1,406.32 | 33 | 28.97 | 60,955.36 | 34.0704 | PASS rung 3 `20261203-000018-2c53` (0.9995) | 60,955.33 | Rithvik Redrouthu (team Shut up and Calculat | 2026-11-20 23:57 | Apache-2.0 | G 37q SUaC layout |
| `52e8d4e6649b` | 37 | 1,406.32 | 33 | 28.97 | 60,955.58 | 34.0703 | PASS rung 1 (0.9995) | 60,955.30 | Sachidanand | 2026-11-21 17:29 | Apache-2.0 | G 37q SUaC layout |
| `68eb8c13ebc7` | 39 | 1,339.87 | 33 | 29.31 | 61,696.22 | 33.6613 | PASS rung 2 `20261203-000749-8801` (0.9998) | 61,696.23 | Areeb Ali | 2026-11-21 00:12 | Apache-2.0 | F family C 39q |
| `0110f36e39fa` | 39 | 1,377.87 | 33 | 28.69 | 62,976.93 | 32.9767 | PASS rung 1 (0.9996) | 62,977.06 | jeff emerson | 2026-11-20 22:06 | Apache-2.0 | F family C 39q |
| `b4ba2126a1ac` | 39 | 1,376.38 | 33 | 28.92 | 62,993.65 | 32.9680 | PASS rung 1 (0.9997) | 62,993.55 | Diana | 2026-11-20 21:07 | Apache-2.0 | F family C 39q |
| `0612d0791f05` | 39 | 1,378.87 | 33 | 28.69 | 63,016.04 | 32.9563 | PASS rung 1 (0.9996) | 63,016.05 | Almond Labs | 2026-11-20 23:19 | Apache-2.0 | F family C 39q |
| `be4ce1be07bd` | 39 | 1,378.87 | 33 | 28.69 | 63,035.41 | 32.9462 | PASS rung 1 (0.9996) | 63,035.55 | Almond Labs | 2026-11-20 19:50 | Apache-2.0 | F family C 39q |
| `50f0140e0b6f` | 39 | 1,378.87 | 33 | 28.69 | 63,035.42 | 32.9461 | PASS rung 1 (0.9996) | 63,035.53 | Matt Liston | 2026-11-20 23:53 | Apache-2.0 | F family C 39q |
| `7604ddb0363b` | 39 | 1,379.37 | 33 | 28.69 | 63,054.89 | 32.9360 | PASS rung 1 (0.9996) | 63,055.01 | cosmorin | 2026-11-21 01:45 | Apache-2.0 | F family C 39q |
| `c639a045edc8` | 39 | 1,379.37 | 33 | 28.69 | 63,055.06 | 32.9359 | PASS rung 2 `20261203-000804-f602` (0.9996) | 63,055.04 | Danish Ali (team ThemBones) | 2026-11-20 14:05 | Apache-2.0 | F family C 39q |
| `e2787831e1d4` | 39 | 1,379.88 | 33 | 28.69 | 63,074.59 | 32.9257 | PASS rung 1 (0.9996) | 63,074.55 | Leo Tang | 2026-11-23 09:51 | Apache-2.0 | F family C 39q |
| `70fe5f79d56b` | 43 | 1,436.10 | 34 | 29.19 | 72,440.35 | 28.6687 | PASS rung 2 `20261203-000820-900b` (0.9969) | 72,440.35 | Syed Asad Ali | 2026-11-20 22:34 | Apache-2.0 | E Syed 44q |
| `89fb0a721df8` | 44 | 1,449.93 | 33 | 28.88 | 74,324.19 | 27.9421 | PASS rung 1 (0.9989) | 74,324.47 | maoxin123 | 2026-11-20 14:02 | Apache-2.0 | E Syed 44q |
| `fb9870a7caba` | 44 | 1,449.95 | 33 | 28.88 | 74,324.87 | 27.9418 | PASS rung 1 (0.9989) | 74,324.45 | Ertuğrul Özer | 2026-11-20 14:46 | Apache-2.0 | E Syed 44q |
| `d0a9a694fe04` | 44 | 1,449.93 | 33 | 28.92 | 74,339.47 | 27.9364 | PASS rung 1 (0.9995) | 74,339.71 | maoxin123 | 2026-11-20 05:33 | Apache-2.0 | E Syed 44q |
| `cbffcec0f3fb` | 44 | 1,450.43 | 33 | 28.88 | 74,346.01 | 27.9339 | PASS rung 1 (0.9989) | 74,346.38 | varianceofx | 2026-11-20 07:46 | Apache-2.0 | E Syed 44q |
| `acc7b9c86b4f` | 44 | 1,450.44 | 33 | 28.92 | 74,362.04 | 27.9279 | PASS rung 1 (0.9995) | 74,361.67 | maoxin123 | 2026-11-19 13:04 | Apache-2.0 | E Syed 44q |
| `ecf908fec987` | 44 | 1,450.93 | 33 | 28.92 | 74,383.56 | 27.9198 | PASS rung 1 (0.9995) | 74,383.70 | maoxin123 | 2026-11-19 03:57 | Apache-2.0 | E Syed 44q |
| `d0227f3c548a` | 44 | 1,451.43 | 33 | 28.92 | 74,405.50 | 27.9116 | PASS rung 1 (0.9995) | 74,405.67 | maoxin123 | 2026-11-18 13:02 | Apache-2.0 | E Syed 44q |
| `f7841eb487f8` | 44 | 1,451.44 | 33 | 28.92 | 74,405.78 | 27.9115 | PASS rung 1 (0.9995) | 74,405.66 | Manvender Singh | 2026-11-19 01:25 | Apache-2.0 | E Syed 44q |
| `485da0158f0e` | 44 | 1,453.38 | 33 | 28.92 | 74,491.04 | 27.8795 | PASS rung 1 (0.9834) | 74,490.97 | ADITYA RAVI | 2026-11-18 07:44 | Apache-2.0 | E Syed 44q |
| `864f81cd2048` | 44 | 1,453.38 | 33 | 28.92 | 74,491.29 | 27.8794 | PASS rung 1 (0.9995) | 74,490.95 | maoxin123 | 2026-11-18 02:56 | Apache-2.0 | E Syed 44q |
| `563d0583f736` | 44 | 1,454.01 | 33 | 29.08 | 74,561.29 | 27.8532 | PASS rung 1 (0.9996) | 74,560.91 | maoxin123 | 2026-11-17 12:16 | Apache-2.0 | E Syed 44q |
| `0af21cb82332` | 44 | 1,459.38 | 33 | 29.08 | 74,797.72 | 27.7652 | PASS rung 1 (0.9996) | 74,797.37 | maoxin123 | 2026-11-16 14:51 | Apache-2.0 | E Syed 44q |
| `f2cdab0b7afc` | 44 | 1,464.13 | 33 | 29.08 | 75,006.43 | 27.6879 | PASS rung 1 (0.9996) | 75,006.38 | Koushik Rudra | 2026-11-16 03:35 | Apache-2.0 | E Syed 44q |
| `5eeea23bd561` | 44 | 1,464.13 | 33 | 29.08 | 75,006.50 | 27.6879 | PASS rung 1 (0.9865) | 75,006.40 | ADITYA RAVI | 2026-11-16 12:20 | Apache-2.0 | E Syed 44q |
| `8b410e7708d6` | 44 | 1,455.25 | 34 | 29.40 | 75,038.12 | 27.6763 | PASS rung 1 (0.9998) | 75,038.13 | Ertuğrul Özer | 2026-11-16 01:43 | Apache-2.0 | E Syed 44q |
| `a0015c5b3a0c` | 44 | 1,455.25 | 34 | 29.40 | 75,038.49 | 27.6761 | PASS rung 1 (0.9912) | 75,038.57 | Hayato Hikawa | 2026-11-16 01:32 | Apache-2.0 | E Syed 44q |
| `2c125b395e67` | 44 | 1,456.25 | 34 | 29.40 | 75,082.27 | 27.6600 | PASS rung 1 (0.9912) | 75,082.09 | Atakan Aldemir | 2026-11-15 20:42 | Apache-2.0 | E Syed 44q |
| `9339eeccc3b2` | 44 | 1,456.25 | 34 | 29.40 | 75,082.82 | 27.6598 | PASS rung 1 (0.9912) | 75,082.59 | Jeff Emerson | 2026-11-15 19:34 | Apache-2.0 | E Syed 44q |
| `090009609ee6` | 44 | 1,458.25 | 34 | 29.40 | 75,170.09 | 27.6277 | PASS rung 1 (0.9912) | 75,170.13 | Hayato Hikawa | 2026-11-15 18:48 | Apache-2.0 | E Syed 44q |
| `47b318383a03` | 44 | 1,458.25 | 34 | 29.40 | 75,170.76 | 27.6274 | PASS rung 1 (0.9912) | 75,170.62 | Syed Asad Ali | 2026-11-15 12:58 | Apache-2.0 | E Syed 44q |
| `1ba197b02771` | 46 | 1,478.75 | 33 | 28.04 | 78,673.39 | 26.3974 | PASS rung 1 (0.9987) | 78,673.57 | Inevitable | 2026-11-14 22:07 | CC0-1.0 | E Syed 46q |
| `a4d46b173ade` | 46 | 1,478.75 | 33 | 28.04 | 78,673.43 | 26.3974 | PASS rung 1 (0.9987) | 78,673.54 | maoxin123 | 2026-11-15 00:25 | Apache-2.0 | E Syed 46q |
| `e46d90c36d1b` | 46 | 1,479.74 | 33 | 28.04 | 78,719.30 | 26.3820 | PASS rung 1 (0.9987) | 78,719.53 | Asterios Panoras | 2026-11-14 11:59 | Apache-2.0 | E Syed 46q |
| `330fdd0ca5f5` | 46 | 1,479.75 | 33 | 28.04 | 78,719.67 | 26.3819 | PASS rung 1 (0.9987) | 78,719.53 | Leo Tang | 2026-11-14 12:21 | Apache-2.0 | E Syed 46q |
| `64cf52084c73` | 46 | 1,479.76 | 33 | 28.04 | 78,719.91 | 26.3818 | PASS rung 1 (0.9494) | 78,719.56 | Pablo Diego Pereira | 2026-11-14 15:58 | Apache-2.0 | E Syed 46q |
| `dcde70780434` | 46 | 1,480.75 | 33 | 28.04 | 78,765.35 | 26.3666 | PASS rung 1 (0.9987) | 78,765.51 | Atakan Aldemir | 2026-11-13 14:15 | Apache-2.0 | E Syed 46q |
| `e0db1ac70e25` | 46 | 1,480.75 | 33 | 28.04 | 78,765.61 | 26.3665 | PASS rung 1 (0.9987) | 78,765.55 | Ertuğrul Özer | 2026-11-13 22:42 | Apache-2.0 | E Syed 46q |
| `4560ac0c017b` | 46 | 1,480.75 | 33 | 28.04 | 78,765.65 | 26.3665 | PASS rung 1 (0.9494) | 78,765.64 | Ali Haydar Özdağ | 2026-11-13 11:25 | Apache-2.0 | E Syed 46q |
| `b03c65e4db26` | 46 | 1,491.74 | 33 | 28.04 | 79,305.86 | 26.1869 | PASS rung 1 (0.9494) | 79,306.17 | Ali Haydar Özdağ | 2026-11-19 01:55 | Apache-2.0 | E Syed 46q |
| `b6f7d70510e8` | 46 | 1,511.57 | 33 | 27.98 | 80,162.49 | 25.9071 | PASS rung 1 (0.9982) | 80,162.68 | ThomasG | 2026-11-13 01:47 | Apache-2.0 | E Syed 46q |
| `6530283ef666` | 46 | 1,511.57 | 33 | 27.98 | 80,162.68 | 25.9070 | PASS rung 1 (0.9986) | 80,162.69 | PhilipLinHan | 2026-11-14 04:35 | Apache-2.0 | E Syed 46q |
| `321aff836362` | 46 | 1,511.57 | 33 | 27.98 | 80,162.79 | 25.9070 | PASS rung 2 `20261203-000901-cda9` (0.9736) | 80,162.73 | Syed Asad Ali | 2026-11-12 20:42 | Apache-2.0 | E Syed 46q |
| `9c708f7b9abc` | 62 | 1,213.87 | 41 | 28.77 | 93,555.28 | 22.1984 | PASS rung 2 `20261203-000921-1e31` (0.9993) | 93,555.26 | Asterios Panoras | 2026-11-11 22:44 | Apache-2.0 | D 62q table+Horner |
| `94b29cc52689` | 62 | 1,216.84 | 41 | 28.77 | 93,739.42 | 22.1548 | PASS rung 1 (0.9993) | 93,739.35 | WCao24 | 2026-11-11 20:31 | Apache-2.0 | D 62q table+Horner |
| `5ec4f516164c` | 62 | 1,216.86 | 41 | 28.77 | 93,741.17 | 22.1543 | PASS rung 1 (0.9993) | 93,741.28 | ThomasG | 2026-11-11 20:49 | Apache-2.0 | D 62q table+Horner |
| `6c6a734dbcb6` | 62 | 1,218.83 | 41 | 28.77 | 93,863.38 | 22.1255 | PASS rung 1 (0.9993) | 93,863.36 | manwithacat (Hedge Wizardry HW-25) | 2026-11-11 01:50 | Apache-2.0 | D 62q table+Horner |
| `a15b0d73f720` | 62 | 1,219.83 | 41 | 28.77 | 93,925.32 | 22.1109 | PASS rung 1 (0.9993) | 93,925.35 | maoxin123 | 2026-11-10 12:56 | Apache-2.0 | D 62q table+Horner |
| `26ebf39df3b1` | 62 | 1,229.71 | 41 | 28.77 | 94,537.37 | 21.9678 | PASS rung 1 (0.9993) | 94,537.59 | Gengsr | 2026-11-09 19:01 | Apache-2.0 | D 62q table+Horner |
| `27977c5501ac` | 62 | 1,229.71 | 41 | 28.77 | 94,537.51 | 21.9677 | PASS rung 1 (0.9993) | - | nursrijan (Kaggle handle, per the Atlas) | 2026-11-12 (Atlas scan) | Apache-2.0 | D 62q table+Horner |
| `c6519219f598` | 62 | 1,230.71 | 41 | 28.77 | 94,599.53 | 21.9533 | PASS rung 1 (0.9993) | 94,599.61 | maoxin123 | 2026-11-09 14:23 | Apache-2.0 | D 62q table+Horner |
| `46743f7f8f9b` | 62 | 1,242.73 | 41 | 28.77 | 95,345.01 | 21.7817 | PASS rung 1 (0.9993) | 95,345.51 | yoyobar | 2026-11-09 04:52 | Apache-2.0 | D 62q table+Horner |
| `034c7c2a54d5` | 62 | 1,242.74 | 41 | 28.77 | 95,345.67 | 21.7815 | PASS rung 1 (0.9993) | 95,345.54 | Guru Prasaath S | 2026-11-09 05:36 | Apache-2.0 | D 62q table+Horner |
| `1c5b1ee28290` | 62 | 1,243.12 | 41 | 28.77 | 95,369.05 | 21.7762 | PASS rung 1 (0.9993) | 95,368.95 | maoxin123 | 2026-11-08 11:17 | Apache-2.0 | D 62q table+Horner |
| `7c10edbac583` | 62 | 1,244.12 | 41 | 28.77 | 95,431.03 | 21.7620 | PASS rung 1 (0.9993) | 95,430.98 | Md. Hamid Hosen | 2026-11-08 08:05 | Apache-2.0 | D 62q table+Horner |
| `13b5bf7a18bc` | 62 | 1,245.12 | 41 | 28.77 | 95,493.05 | 21.7479 | PASS rung 1 (0.9993) | 95,492.96 | Isabe11aM00re | 2026-11-08 01:34 | Apache-2.0 | D 62q table+Horner |
| `3d28bec65de3` | 62 | 1,250.86 | 41 | 28.77 | 95,849.14 | 21.6671 | PASS rung 1 (0.9993) | 95,849.42 | i want to run gemma 9b | 2026-11-10 17:57 | Apache-2.0 | D 62q table+Horner |
| `971b3973a3c3` | 62 | 1,251.87 | 41 | 28.77 | 95,911.38 | 21.6531 | PASS rung 1 (0.9993) | 95,911.43 | i want to run gemma 9b | 2026-11-10 17:57 | Apache-2.0 | D 62q table+Horner |
| `bbfa9675880e` | 62 | 1,252.61 | 41 | 28.77 | 95,957.68 | 21.6426 | PASS rung 1 (0.9993) | 95,957.89 | Atakan Aldemir | 2026-11-07 20:43 | Apache-2.0 | D 62q table+Horner |
| `95621d7ee3e1` | 62 | 1,253.62 | 41 | 28.77 | 96,020.37 | 21.6285 | PASS rung 1 (0.9993) | 96,019.94 | maoxin123 | 2026-11-07 14:11 | Apache-2.0 | D 62q table+Horner |
| `829b2b88d3b1` | 62 | 1,257.62 | 41 | 28.77 | 96,267.84 | 21.5729 | PASS rung 1 (0.9993) | 96,267.97 | Syed Asad Ali | 2026-11-07 13:15 | Apache-2.0 | D 62q table+Horner |
| `9eecd2fb17b3` | 62 | 1,264.75 | 41 | 28.77 | 96,709.98 | 21.4742 | PASS rung 1 (0.9993) | 96,709.89 | i want to run gemma 9b | 2026-11-10 17:57 | Apache-2.0 | D 62q table+Horner |
| `af846e54422c` | 62 | 1,268.75 | 41 | 28.77 | 96,958.13 | 21.4193 | PASS rung 1 (0.9993) | 96,957.87 | Syed Asad Ali | 2026-11-07 06:40 | Apache-2.0 | D 62q table+Horner |
| `ac540b8eff24` | 62 | 1,269.97 | 41 | 28.77 | 97,033.82 | 21.4026 | PASS rung 1 (0.9993) | 97,033.88 | Md. Hamid Hosen | 2026-11-07 11:23 | Apache-2.0 | D 62q table+Horner |
| `87cb9aa974f6` | 62 | 1,281.45 | 41 | 28.77 | 97,745.27 | 21.2468 | PASS rung 1 (0.9993) | 97,744.88 | Ahmed Berat Özer | 2026-11-06 20:13 | Apache-2.0 | D 62q table+Horner |
| `c17971aff984` | 62 | 1,281.47 | 41 | 28.77 | 97,746.68 | 21.2465 | PASS rung 1 (0.9993) | 97,746.90 | maoxin123 | 2026-11-06 05:43 | Apache-2.0 | D 62q table+Horner |
| `c27e83acb576` | 62 | 1,281.47 | 41 | 28.77 | 97,746.83 | 21.2465 | PASS rung 1 (0.9993) | 97,747.22 | Andrew Oscar | 2026-11-05 22:43 | Apache-2.0 | D 62q table+Horner |
| `19a0386ae02f` | 62 | 1,282.48 | 41 | 28.77 | 97,809.32 | 21.2329 | PASS rung 1 (0.9993) | 97,809.27 | Syed Asad Ali | 2026-11-05 16:25 | Apache-2.0 | D 62q table+Horner |
| `89c3340959c7` | 62 | 1,280.91 | 41 | 28.77 | 97,874.95 | 21.2186 | PASS rung 1 (0.9993) | 97,875.13 | malachi w moody | 2026-11-05 09:15 | Apache-2.0 | D 62q table+Horner |
| `56c25f97aa18` | 62 | 1,281.66 | 41 | 28.77 | 97,921.39 | 21.2086 | PASS rung 1 (0.9993) | 97,921.23 | yoyobar | 2026-11-05 09:52 | Apache-2.0 | D 62q table+Horner |
| `0104d1b44d73` | 62 | 1,281.66 | 41 | 28.77 | 97,921.50 | 21.2086 | PASS rung 1 (0.9993) | 97,921.68 | Kirill Tymchishin | 2026-11-04 12:34 | Apache-2.0 | D 62q table+Horner |
| `af4698478fba` | 62 | 1,281.66 | 41 | 28.77 | 97,921.54 | 21.2086 | PASS rung 1 (0.9993) | 97,921.58 | Agniv Banerjee | 2026-11-04 14:04 | Apache-2.0 | D 62q table+Horner |
| `4278d4d130d0` | 62 | 1,282.67 | 41 | 28.77 | 97,983.77 | 21.1951 | PASS rung 1 (0.9993) | 97,983.58 | Leo Tang | 2026-11-04 13:38 | Apache-2.0 | D 62q table+Horner |
| `80ac3d48088b` | 62 | 1,282.16 | 41 | 28.77 | 97,998.55 | 21.1919 | PASS rung 1 (0.9993) | 97,999.12 | Agniv Banerjee | 2026-11-04 11:41 | Apache-2.0 | D 62q table+Horner |
| `4ccef421a4eb` | 62 | 1,282.17 | 41 | 28.77 | 97,999.37 | 21.1917 | PASS rung 1 (0.9993) | 97,999.08 | Isabe11aM00re | 2026-11-04 11:58 | Apache-2.0 | D 62q table+Horner |
| `c2735d8eeb8b` | 62 | 1,283.66 | 41 | 28.77 | 98,045.50 | 21.1817 | PASS rung 1 (0.9993) | 98,045.64 | Kirill Tymchishin | 2026-11-04 12:08 | Apache-2.0 | D 62q table+Horner |
| `53000387a86b` | 62 | 1,283.17 | 41 | 28.77 | 98,061.27 | 21.1783 | PASS rung 1 (0.9993) | 98,061.19 | Leo Tang | 2026-11-04 07:39 | Apache-2.0 | D 62q table+Horner |
| `abd508c76b9b` | 62 | 1,284.17 | 41 | 28.77 | 98,123.39 | 21.1649 | PASS rung 1 (0.9993) | 98,123.13 | Kirill Tymchishin | 2026-11-04 05:04 | Apache-2.0 | D 62q table+Horner |
| `15118bfa94a4` | 62 | 1,285.16 | 41 | 28.77 | 98,185.05 | 21.1516 | PASS rung 1 (0.9993) | 98,185.15 | Agniv Banerjee | 2026-11-04 01:00 | Apache-2.0 | D 62q table+Horner |
| `0871426e2093` | 62 | 1,285.17 | 41 | 28.77 | 98,185.21 | 21.1516 | PASS rung 1 (0.9993) | 98,185.07 | Leo Tang | 2026-11-04 01:37 | Apache-2.0 | D 62q table+Horner |
| `a70ab36a3cc3` | 62 | 1,285.29 | 41 | 28.77 | 98,192.92 | 21.1499 | PASS rung 1 (0.9993) | 98,192.90 | matousakura | 2026-11-04 02:50 | Apache-2.0 | D 62q table+Horner |
| `556ee4c852f5` | 62 | 1,285.54 | 41 | 28.77 | 98,208.43 | 21.1466 | PASS rung 1 (0.9993) | 98,208.31 | Syed Asad Ali | 2026-11-04 21:27 | Apache-2.0 | D 62q table+Horner |
| `6eea5d218bd0` | 62 | 1,286.29 | 41 | 28.77 | 98,254.56 | 21.1367 | PASS rung 1 (0.9993) | 98,254.87 | Syed Asad Ali | 2026-11-04 03:16 | Apache-2.0 | D 62q table+Horner |
| `ed77292a0e4a` | 62 | 1,287.16 | 41 | 28.77 | 98,308.64 | 21.1250 | PASS rung 1 (0.9993) | 98,309.08 | Kirill Tymchishin | 2026-11-03 22:42 | Apache-2.0 | D 62q table+Horner |
| `3827b5f0a772` | 62 | 1,287.17 | 41 | 28.77 | 98,309.32 | 21.1249 | PASS rung 1 (0.9993) | 98,309.13 | Agniv Banerjee | 2026-11-03 21:49 | Apache-2.0 | D 62q table+Horner |
| `6707557ed7b2` | 62 | 1,287.29 | 41 | 28.77 | 98,317.09 | 21.1232 | PASS rung 1 (0.9993) | 98,316.89 | Syed Asad Ali | 2026-11-04 00:02 | Apache-2.0 | D 62q table+Horner |
| `6b929acdcb55` | 62 | 1,287.29 | 41 | 28.77 | 98,409.97 | 21.1033 | PASS rung 1 (0.9993) | 98,409.91 | Syed Asad Ali | 2026-11-03 17:34 | Apache-2.0 | D 62q table+Horner |
| `0ddf5dce9edc` | 62 | 1,289.16 | 41 | 28.77 | 98,432.76 | 21.0984 | PASS rung 1 (0.9993) | 98,433.07 | Kirill Tymchishin | 2026-11-03 17:29 | Apache-2.0 | D 62q table+Horner |
| `e4ed188b6163` | 62 | 1,289.29 | 41 | 28.77 | 98,533.75 | 21.0768 | PASS rung 1 (0.9993) | 98,533.87 | Kirill Tymchishin | 2026-11-03 14:53 | Apache-2.0 | D 62q table+Horner |
| `0074663dfadb` | 62 | 1,294.16 | 41 | 28.77 | 98,743.00 | 21.0321 | PASS rung 1 (0.9993) | 98,743.11 | Agniv Banerjee | 2026-11-03 15:50 | Apache-2.0 | D 62q table+Horner |
| `04900d11e231` | 62 | 1,294.29 | 41 | 28.77 | 98,843.96 | 21.0106 | PASS rung 1 (0.9993) | 98,843.84 | Syed Asad Ali | 2026-11-03 12:32 | Apache-2.0 | D 62q table+Horner |
| `bce2948ff24e` | 62 | 1,325.48 | 41 | 28.77 | 100,568.32 | 20.6504 | PASS rung 1 (0.9993) | 100,568.50 | Ehan Mallick | 2026-10-31 07:12 | Apache-2.0 | D 62q table+Horner |
| `67482db6c538` | 62 | 1,327.48 | 41 | 28.77 | 100,692.51 | 20.6249 | PASS rung 1 (0.9993) | 100,692.58 | yoyobar | 2026-10-30 18:10 | Apache-2.0 | D 62q table+Horner |
| `2366b67cf072` | 62 | 1,327.49 | 41 | 28.77 | 100,692.99 | 20.6248 | PASS rung 1 (0.9993) | 100,692.56 | Leo Tang | 2026-10-30 23:34 | Apache-2.0 | D 62q table+Horner |
| `32d3e7d26c49` | 62 | 1,331.48 | 41 | 28.77 | 100,940.52 | 20.5742 | PASS rung 1 (0.9993) | 100,940.53 | Dmitrii Gluzdov | 2026-10-30 16:04 | Apache-2.0 | D 62q table+Horner |
| `6dbb98b34c3b` | 62 | 1,331.48 | 41 | 28.77 | 100,940.52 | 20.5742 | PASS rung 1 (0.9993) | 100,940.56 | Ahmed Berat Özer | 2026-10-30 11:12 | Apache-2.0 | D 62q table+Horner |
| `a568bc793481` | 62 | 1,332.48 | 41 | 28.77 | 101,002.48 | 20.5616 | PASS rung 1 (0.9993) | 101,002.48 | yoyobar | 2026-10-30 04:41 | Apache-2.0 | D 62q table+Horner |
| `35bfb6b5a202` | 63 | 1,328.50 | 41 | 28.77 | 102,286.00 | 20.3036 | PASS rung 1 (0.9993) | 102,286.22 | manwithacat | 2026-10-30 00:47 | Apache-2.0 | D 62q table+Horner |
| `9a8627c81283` | 63 | 1,329.50 | 41 | 28.77 | 102,348.92 | 20.2911 | PASS rung 1 (0.9993) | 102,349.24 | Akmal Xodarev (Busya PRIME) | 2026-10-29 00:36 | Apache-2.0 | D 62q table+Horner |
| `07314803a092` | 63 | 1,334.50 | 41 | 28.77 | 102,664.09 | 20.2288 | PASS rung 1 (0.9993) | 102,664.24 | Akmal Xodarev (busyaprime) | 2026-10-28 | Apache-2.0 | D 62q table+Horner |
| `0766a111a76f` | 63 | 1,348.50 | 41 | 28.77 | 103,545.93 | 20.0566 | PASS rung 1 (0.9993) | 103,546.17 | mrmeows | 2026-10-27 | Apache-2.0 | D 62q table+Horner |
| `3ed5f7fb321d` | 63 | 1,350.51 | 41 | 28.77 | 103,672.71 | 20.0320 | PASS rung 1 (0.9993) | 103,672.22 | mrmeows | 2026-10-27 02:12 | Apache-2.0 | D 62q table+Horner |
| `b4b88cc44a61` | 63 | 1,356.00 | 41 | 28.93 | 104,124.03 | 19.9452 | PASS rung 1 (0.9994) | 104,124.05 | mrmeows | 2026-10-27 02:12 | Apache-2.0 | D 62q table+Horner |
| `823398994367` | 63 | 1,367.99 | 41 | 28.93 | 104,879.65 | 19.8015 | PASS rung 1 (0.9994) | 104,880.04 | mrmeows | 2026-10-27 02:12 | Apache-2.0 | D 62q table+Horner |
| `a5c447ef6fd3` | 64 | 1,360.99 | 41 | 28.93 | 106,096.47 | 19.5744 | PASS rung 1 (0.9994) | 106,096.84 | mrmeows | 2026-10-27 02:12 | Apache-2.0 | D 62q table+Horner |
| `30b3cf3c9c4c` | 63 | 1,389.09 | 44 | 28.99 | 107,615.38 | 19.2981 | PASS rung 1 (0.9997) | 107,615.29 | mrmeows | 2026-10-27 02:12 | Apache-2.0 | D 62q table+Horner |
| `23cb5292a6be` | 63 | 1,395.10 | 44 | 28.99 | 107,993.44 | 19.2306 | PASS rung 1 (0.9997) | 107,993.38 | mrmeows | 2026-10-27 02:12 | Apache-2.0 | D 62q table+Horner |
| `9ac50386192a` | 63 | 1,404.10 | 44 | 28.99 | 108,560.72 | 19.1301 | PASS rung 1 (0.9997) | 108,560.36 | Zongao Bian | 2026-10-27 | Apache-2.0 | D 62q table+Horner |
| `908ba689a0b5` | 66 | 1,413.09 | 44 | 28.99 | 114,323.42 | 18.1658 | PASS rung 1 (0.9997) | 114,323.93 | Magmucot | 2026-10-26 | Apache-2.0 | D 62q table+Horner |
| `7bde83f48462` | 68 | 1,448.10 | 44 | 28.99 | 120,219.45 | 17.2749 | PASS rung 1 (0.9997) | 120,219.23 | Dmitrii Gluzdov | 2026-10-31 15:48 | Apache-2.0 | D 62q table+Horner |
| `85ead04e2462` | 76 | 1,388.50 | 44 | 28.99 | 129,833.28 | 15.9957 | PASS rung 1 (0.9997) | 129,833.62 | Magmucot | 2026-10-26 | Apache-2.0 | C early table |
| `5482422b1c0f` | 82 | 1,347.00 | 44 | 29.11 | 136,796.35 | 15.1815 | PASS rung 1 (0.9998) | 136,796.29 | DePie | 2026-10-25 19:13 | Apache-2.0 | C early table |
| `0f84f5bab3a0` | 82 | 1,364.99 | 44 | 28.99 | 138,094.50 | 15.0388 | PASS rung 1 (0.9997) | - | anazemcev (Kaggle handle, per the Atlas) | 2026-11-12 (Atlas scan) | Apache-2.0 | C early table |
| `58c7ccb60f61` | 82 | 1,397.00 | 44 | 28.99 | 140,719.28 | 14.7583 | PASS rung 1 (0.9997) | - | kozykappa (Kaggle handle, per the Atlas) | 2026-11-12 (Atlas scan) | Apache-2.0 | C early table |
| `ce04c9d54dc4` | 89 | 1,455.50 | 44 | 28.64 | 157,600.96 | 13.1774 | PASS rung 1 (0.9996) | 157,601.12 | Samuel | 2026-11-02 22:38 | Apache-2.0 | C early table |
| `b57242a67ed2` | 90 | 1,437.50 | 44 | 28.64 | 157,751.81 | 13.1648 | PASS rung 1 (0.9996) | - | mizeroluckygall (Kaggle handle, per the Atla | 2026-11-12 (Atlas scan) | Apache-2.0 | C early table |
| `97f12b109eb1` | 90 | 1,438.50 | 44 | 28.64 | 157,842.22 | 13.1573 | PASS rung 1 (0.9996) | - | anazemcev (Kaggle handle, per the Atlas) | 2026-11-12 (Atlas scan) | Apache-2.0 | C early table |
| `da4fbc102219` | 90 | 1,464.00 | 45 | 29.14 | 161,291.64 | 12.8759 | PASS rung 1 (0.9628) | 161,291.64 | hypery11 | 2026-11-12 17:29 | Apache-2.0 | C early table |
| `63b39b03614c` | 93 | 1,435.01 | 44 | 28.66 | 162,795.08 | 12.7570 | PASS rung 1 (0.8961) | - | soukeaizenz (Kaggle handle, per the Atlas) | 2026-11-12 (Atlas scan) | Apache-2.0 | C early table |
| `17d388939db3` | 92 | 1,461.50 | 44 | 28.64 | 163,465.53 | 12.7047 | PASS rung 1 (0.9996) | - | mizeroluckygall (Kaggle handle, per the Atla | 2026-11-12 (Atlas scan) | Apache-2.0 | C early table |
| `63f70e623dd9` | 92 | 1,461.50 | 45 | 29.14 | 164,645.57 | 12.6136 | PASS rung 1 (0.9628) | - | anazemcev (Kaggle handle, per the Atlas) | 2026-11-12 (Atlas scan) | Apache-2.0 | C early table |
| `3132ecabb304` | 93 | 1,459.00 | 44 | 28.66 | 165,025.75 | 12.5845 | PASS rung 1 (0.9100) | 165,026.06 | alex chilton | 2026-10-28 | Apache-2.0 | C early table |
| `497b161bc468` | 95 | 1,461.00 | 44 | 28.42 | 168,521.00 | 12.3235 | PASS rung 1 (0.9100) | 168,521.13 | alex chilton | 2026-10-28 | Apache-2.0 | C early table |
| `c1c411a41c4b` | 95 | 1,487.00 | 44 | 28.42 | 170,991.15 | 12.1455 | PASS rung 1 (0.9100) | - | rudrabhaskar (Kaggle handle, per the Atlas) | 2026-11-12 (Atlas scan) | Apache-2.0 | C early table |
| `85611d22c524` | 93 | 1,571.00 | 44 | 28.42 | 175,203.19 | 11.8535 | PASS rung 1 (0.9100) | - | seyitkaangunes (Kaggle handle, per the Atlas | 2026-11-12 (Atlas scan) | Apache-2.0 | C early table |
| `12729d9fd6bf` | 105 | 1,610.00 | 35 | 28.05 | 194,843.25 | 10.6587 | PASS rung 1 (0.8689) | 194,843.25 | Farhana Zahra | 2026-11-13 18:43 | Apache-2.0 | B early own |
| `1c2d33974741` | 115 | 3,284.00 | 33 | 27.67 | 403,938.09 | 5.1413 | PASS rung 1 (0.8017) | - | kozykappa (Kaggle handle, per the Atlas) | 2026-11-12 (Atlas scan) | Apache-2.0 | B early own |
| `3d344c25919b` | 115 | 3,292.00 | 33 | 27.67 | 404,858.09 | 5.1296 | PASS rung 1 (0.8017) | - | kozykappa (Kaggle handle, per the Atlas) | 2026-11-12 (Atlas scan) | Apache-2.0 | B early own |
| `4521b1d6567f` | 140 | 2,959.00 | 33 | 28.40 | 447,100.82 | 4.6450 | PASS rung 1 (0.8815) | 447,100.82 | Leo Tang | 2026-10-30 15:41 | Apache-2.0 | B early own |
| `c57ba2328586` | 145 | 3,045.00 | 33 | 28.40 | 475,538.71 | 4.3672 | PASS rung 1 (0.8815) | 475,538.71 | Leo Tang | 2026-10-30 02:14 | Apache-2.0 | B early own |
| `3b7ced4802ee` | 159 | 3,176.00 | 35 | 28.87 | 545,191.33 | 3.8093 | PASS rung 1 (0.9526) | 545,191.33 | Hassan Alghamoudi | 2026-11-24 10:13 | Apache-2.0 | B early own |
| `edc041711864` | 172 | 3,924.00 | 36 | 27.15 | 716,991.60 | 2.8965 | PASS rung 1 (0.4614) | 716,991.60 | Okan Ozel | 2026-11-20 08:51 | Apache-2.0 | B early own |
| `dff755aad74f` | 194 | 5,636.00 | 36 | 29.05 | 1,144,148.49 | 1.8151 | PASS rung 1 (0.9654) | - | seyitkaangunes (Kaggle handle, per the Atlas | 2026-11-12 (Atlas scan) | Apache-2.0 | A baseline NR |
| `e118a80c0b66` | 208 | 5,806.00 | 36 | 30.21 | 1,264,260.47 | 1.6427 | PASS rung 1 (0.9925) | 1,264,260.47 | Clare Laurent | 2026-10-30 11:36 | Apache-2.0 | A baseline NR |
| `e40b78f4f8db` | 233 | 6,935.00 | 36 | 28.43 | 1,675,532.63 | 1.2395 | PASS rung 1 (0.9251) | 1,675,532.63 | Jacobo Tlacaelel Mina Rodriguez (jako) | 2026-11-12 19:54 | Apache-2.0 | A baseline NR |
| `360daecb2d69` | 239 | 7,327.00 | 36 | 28.43 | 1,812,367.40 | 1.1459 | PASS rung 1 (0.9251) | 1,812,367.40 | Jacobo Tlacaelel Mina Rodriguez (jako) | 2026-11-12 19:54 | Apache-2.0 | A baseline NR |
| `60b72e79470a` | 239 | 7,461.00 | 36 | 27.70 | 1,842,816.49 | 1.1270 | PASS rung 1 (0.7888) | 1,842,816.49 | Yunus Imanov | 2026-11-22 06:52 | Apache-2.0 | A baseline NR |
| `53479d65b192` | 256 | 7,327.00 | 36 | 28.43 | 1,941,280.56 | 1.0698 | PASS rung 1 (0.9251) | 1,941,280.56 | Vu Minh Dang | 2026-11-19 15:29 | Apache-2.0 | A baseline NR |
| `ed464cedc1f2` | 254 | 7,405.00 | 35 | 29.20 | 1,945,828.11 | 1.0673 | PASS rung 1 (0.9529) | 1,945,828.11 | HERMES R M TUPINAMBA | 2026-11-26 20:13 | Apache-2.0 | A baseline NR |
| `9816fbfb5544` | 256 | 7,447.00 | 36 | 28.21 | 1,971,483.44 | 1.0534 | PASS rung 1 (0.8469) | 1,971,483.44 | Farhana Zahra | 2026-11-13 18:43 | Apache-2.0 | A baseline NR |
| `29fcf8a1692f` | 258 | 7,461.00 | 34 | 27.93 | 1,986,243.57 | 1.0456 | PASS rung 1 (0.7834) | 1,986,243.57 | Chaitanya Jamble | 2026-10-28 | Apache-2.0 | A baseline NR |
| `5253cea4f8e0` | 249 | 7,735.00 | 37 | 27.28 | 1,988,910.71 | 1.0442 | PASS rung 1 (0.4769) | 1,988,910.71 | Abidemi Ibrahim  | 2026-11-21 00:45 | Apache-2.0 | A baseline NR |
| `9a6823643991` | 260 | 7,569.00 | 37 | 27.28 | 2,033,614.23 | 1.0212 | PASS rung 1 (0.4769) | 2,033,614.23 | HIROKI KANO (TMC) | 2026-11-13 00:22 | Apache-2.0 | A baseline NR |
| `d82701757392` | 259 | 7,647.00 | 36 | 27.60 | 2,044,963.57 | 1.0156 | PASS rung 1 (0.6557) | - | dedquoc (Kaggle handle, per the Atlas) | 2026-11-12 (Atlas scan) | Apache-2.0 | A baseline NR |
| `31a11528312c` | 273 | 7,295.00 | 36 | 27.92 | 2,060,210.29 | 1.0080 | PASS rung 1 (0.8292) | 2,060,210.29 | hypery11 | 2026-11-11 19:26 | Apache-2.0 | A baseline NR |
| `a8ac252ecb7a` | 260 | 7,735.00 | 32 | 27.80 | 2,068,994.27 | 1.0038 | PASS rung 1 (0.9963) | 2,068,994.27 | Kozykorpesh | 2026-11-25 04:06 | Apache-2.0 | A baseline NR |
| `244b6ec5a349` | 260 | 7,735.00 | 37 | 27.28 | 2,076,774.23 | 1.0000 | PASS rung 1 (0.4769) | 2,076,774.23 | Jacobo Tlacaelel Mina Rodriguez (jako) | 2026-11-12 19:54 | Apache-2.0 | A baseline NR |
| `c56be5aea2d9` | 260 | 7,735.00 | 37 | 27.28 | 2,076,774.23 | 1.0000 | PASS rung 1 (0.4769) | 2,076,774.23 | KOUSHIK KUMAR DINDA | 2026-11-07 13:07 | Apache-2.0 | A baseline NR |
| `e2bf8eb64350` | 260 | 7,735.00 | 37 | 27.28 | 2,076,774.23 | 1.0000 | PASS rung 1 (0.4769) | - | adilshamim8 (Kaggle handle, per the Atlas) | 2026-11-12 (Atlas scan) | Apache-2.0 | A baseline NR |
<!-- candidates:end -->

Families (section 6): A the organizers' Newton-Raphson baseline and edits of it; B early
own designs at 105 to 172 qubits; C early table designs at 76 to 95; D the 62 to 68
qubit table + Horner line; E Syed Asad Ali's root + table + divider at 46, 44 and 43; F
team ThemBones' family C at 39; G team Shut up and Calculate's 37-qubit layout; H
maoxin123's 37- and 36-qubit line, which holds the record.

## 4. The frontier over time

The running best by first-seen time, costs as we measured them (highest rung reached).
Every file that lowered the public best is a row.

<!-- frontier:begin -->
| first seen (UTC) | sha12 | Q | Toffoli/shot | rot. | cost | ratio | step | author (first publisher) | family |
|---|---|---:|---:|---:|---:|---:|---:|---|---|
| 2026-10-25 19:13 | `5482422b1c0f` | 82 | 1,347.00 | 44 | 136,796.35 | 15.1815 |  | DePie | C early table |
| 2026-10-26 | `908ba689a0b5` | 66 | 1,413.09 | 44 | 114,323.42 | 18.1658 | -16.428% | Magmucot | D 62q table+Horner |
| 2026-10-27 | `0766a111a76f` | 63 | 1,348.50 | 41 | 103,545.93 | 20.0566 | -9.427% | mrmeows | D 62q table+Horner |
| 2026-10-28 | `07314803a092` | 63 | 1,334.50 | 41 | 102,664.09 | 20.2288 | -0.852% | Akmal Xodarev (busyaprime) | D 62q table+Horner |
| 2026-10-29 00:36 | `9a8627c81283` | 63 | 1,329.50 | 41 | 102,348.92 | 20.2911 | -0.307% | Akmal Xodarev (Busya PRIME) | D 62q table+Horner |
| 2026-10-30 00:47 | `35bfb6b5a202` | 63 | 1,328.50 | 41 | 102,286.00 | 20.3036 | -0.061% | manwithacat | D 62q table+Horner |
| 2026-10-30 04:41 | `a568bc793481` | 62 | 1,332.48 | 41 | 101,002.48 | 20.5616 | -1.255% | yoyobar | D 62q table+Horner |
| 2026-10-30 11:12 | `6dbb98b34c3b` | 62 | 1,331.48 | 41 | 100,940.52 | 20.5742 | -0.061% | Ahmed Berat Özer | D 62q table+Horner |
| 2026-10-30 18:10 | `67482db6c538` | 62 | 1,327.48 | 41 | 100,692.51 | 20.6249 | -0.246% | yoyobar | D 62q table+Horner |
| 2026-10-31 07:12 | `bce2948ff24e` | 62 | 1,325.48 | 41 | 100,568.32 | 20.6504 | -0.123% | Ehan Mallick | D 62q table+Horner |
| 2026-11-03 12:32 | `04900d11e231` | 62 | 1,294.29 | 41 | 98,843.96 | 21.0106 | -1.715% | Syed Asad Ali | D 62q table+Horner |
| 2026-11-03 14:53 | `e4ed188b6163` | 62 | 1,289.29 | 41 | 98,533.75 | 21.0768 | -0.314% | Kirill Tymchishin | D 62q table+Horner |
| 2026-11-03 17:29 | `0ddf5dce9edc` | 62 | 1,289.16 | 41 | 98,432.76 | 21.0984 | -0.102% | Kirill Tymchishin | D 62q table+Horner |
| 2026-11-03 17:34 | `6b929acdcb55` | 62 | 1,287.29 | 41 | 98,409.97 | 21.1033 | -0.023% | Syed Asad Ali | D 62q table+Horner |
| 2026-11-03 21:49 | `3827b5f0a772` | 62 | 1,287.17 | 41 | 98,309.32 | 21.1249 | -0.102% | Agniv Banerjee | D 62q table+Horner |
| 2026-11-04 01:00 | `15118bfa94a4` | 62 | 1,285.16 | 41 | 98,185.05 | 21.1516 | -0.126% | Agniv Banerjee | D 62q table+Horner |
| 2026-11-04 05:04 | `abd508c76b9b` | 62 | 1,284.17 | 41 | 98,123.39 | 21.1649 | -0.063% | Kirill Tymchishin | D 62q table+Horner |
| 2026-11-04 07:39 | `53000387a86b` | 62 | 1,283.17 | 41 | 98,061.27 | 21.1783 | -0.063% | Leo Tang | D 62q table+Horner |
| 2026-11-04 11:41 | `80ac3d48088b` | 62 | 1,282.16 | 41 | 97,998.55 | 21.1919 | -0.064% | Agniv Banerjee | D 62q table+Horner |
| 2026-11-04 12:34 | `0104d1b44d73` | 62 | 1,281.66 | 41 | 97,921.50 | 21.2086 | -0.079% | Kirill Tymchishin | D 62q table+Horner |
| 2026-11-05 09:15 | `89c3340959c7` | 62 | 1,280.91 | 41 | 97,874.95 | 21.2186 | -0.048% | malachi w moody | D 62q table+Horner |
| 2026-11-05 16:25 | `19a0386ae02f` | 62 | 1,282.48 | 41 | 97,809.32 | 21.2329 | -0.067% | Syed Asad Ali | D 62q table+Horner |
| 2026-11-05 22:43 | `c27e83acb576` | 62 | 1,281.47 | 41 | 97,746.83 | 21.2465 | -0.064% | Andrew Oscar | D 62q table+Horner |
| 2026-11-06 20:13 | `87cb9aa974f6` | 62 | 1,281.45 | 41 | 97,745.27 | 21.2468 | -0.002% | Ahmed Berat Özer | D 62q table+Horner |
| 2026-11-07 06:40 | `af846e54422c` | 62 | 1,268.75 | 41 | 96,958.13 | 21.4193 | -0.805% | Syed Asad Ali | D 62q table+Horner |
| 2026-11-07 13:15 | `829b2b88d3b1` | 62 | 1,257.62 | 41 | 96,267.84 | 21.5729 | -0.712% | Syed Asad Ali | D 62q table+Horner |
| 2026-11-07 14:11 | `95621d7ee3e1` | 62 | 1,253.62 | 41 | 96,020.37 | 21.6285 | -0.257% | maoxin123 | D 62q table+Horner |
| 2026-11-07 20:43 | `bbfa9675880e` | 62 | 1,252.61 | 41 | 95,957.68 | 21.6426 | -0.065% | Atakan Aldemir | D 62q table+Horner |
| 2026-11-08 01:34 | `13b5bf7a18bc` | 62 | 1,245.12 | 41 | 95,493.05 | 21.7479 | -0.484% | Isabe11aM00re | D 62q table+Horner |
| 2026-11-08 08:05 | `7c10edbac583` | 62 | 1,244.12 | 41 | 95,431.03 | 21.7620 | -0.065% | Md. Hamid Hosen | D 62q table+Horner |
| 2026-11-08 11:17 | `1c5b1ee28290` | 62 | 1,243.12 | 41 | 95,369.05 | 21.7762 | -0.065% | maoxin123 | D 62q table+Horner |
| 2026-11-09 04:52 | `46743f7f8f9b` | 62 | 1,242.73 | 41 | 95,345.01 | 21.7817 | -0.025% | yoyobar | D 62q table+Horner |
| 2026-11-09 14:23 | `c6519219f598` | 62 | 1,230.71 | 41 | 94,599.53 | 21.9533 | -0.782% | maoxin123 | D 62q table+Horner |
| 2026-11-09 19:01 | `26ebf39df3b1` | 62 | 1,229.71 | 41 | 94,537.37 | 21.9678 | -0.066% | Gengsr | D 62q table+Horner |
| 2026-11-10 12:56 | `a15b0d73f720` | 62 | 1,219.83 | 41 | 93,925.32 | 22.1109 | -0.647% | maoxin123 | D 62q table+Horner |
| 2026-11-11 01:50 | `6c6a734dbcb6` | 62 | 1,218.83 | 41 | 93,863.38 | 22.1255 | -0.066% | manwithacat (Hedge Wizardry HW-25) | D 62q table+Horner |
| 2026-11-11 20:31 | `94b29cc52689` | 62 | 1,216.84 | 41 | 93,739.42 | 22.1548 | -0.132% | WCao24 | D 62q table+Horner |
| 2026-11-11 22:44 | `9c708f7b9abc` | 62 | 1,213.87 | 41 | 93,555.28 | 22.1984 | -0.196% | Asterios Panoras | D 62q table+Horner |
| 2026-11-12 20:42 | `321aff836362` | 46 | 1,511.57 | 33 | 80,162.79 | 25.9070 | -14.315% | Syed Asad Ali | E Syed 46q |
| 2026-11-13 11:25 | `4560ac0c017b` | 46 | 1,480.75 | 33 | 78,765.65 | 26.3665 | -1.743% | Ali Haydar Özdağ | E Syed 46q |
| 2026-11-14 11:59 | `e46d90c36d1b` | 46 | 1,479.74 | 33 | 78,719.30 | 26.3820 | -0.059% | Asterios Panoras | E Syed 46q |
| 2026-11-14 22:07 | `1ba197b02771` | 46 | 1,478.75 | 33 | 78,673.39 | 26.3974 | -0.058% | Inevitable | E Syed 46q |
| 2026-11-15 12:58 | `47b318383a03` | 44 | 1,458.25 | 34 | 75,170.76 | 27.6274 | -4.452% | Syed Asad Ali | E Syed 44q |
| 2026-11-15 19:34 | `9339eeccc3b2` | 44 | 1,456.25 | 34 | 75,082.82 | 27.6598 | -0.117% | Jeff Emerson | E Syed 44q |
| 2026-11-16 01:32 | `a0015c5b3a0c` | 44 | 1,455.25 | 34 | 75,038.49 | 27.6761 | -0.059% | Hayato Hikawa | E Syed 44q |
| 2026-11-16 03:35 | `f2cdab0b7afc` | 44 | 1,464.13 | 33 | 75,006.43 | 27.6879 | -0.043% | Koushik Rudra | E Syed 44q |
| 2026-11-16 14:51 | `0af21cb82332` | 44 | 1,459.38 | 33 | 74,797.72 | 27.7652 | -0.278% | maoxin123 | E Syed 44q |
| 2026-11-17 12:16 | `563d0583f736` | 44 | 1,454.01 | 33 | 74,561.29 | 27.8532 | -0.316% | maoxin123 | E Syed 44q |
| 2026-11-18 02:56 | `864f81cd2048` | 44 | 1,453.38 | 33 | 74,491.29 | 27.8794 | -0.094% | maoxin123 | E Syed 44q |
| 2026-11-18 13:02 | `d0227f3c548a` | 44 | 1,451.43 | 33 | 74,405.50 | 27.9116 | -0.115% | maoxin123 | E Syed 44q |
| 2026-11-19 03:57 | `ecf908fec987` | 44 | 1,450.93 | 33 | 74,383.56 | 27.9198 | -0.029% | maoxin123 | E Syed 44q |
| 2026-11-19 13:04 | `acc7b9c86b4f` | 44 | 1,450.44 | 33 | 74,362.04 | 27.9279 | -0.029% | maoxin123 | E Syed 44q |
| 2026-11-20 05:33 | `d0a9a694fe04` | 44 | 1,449.93 | 33 | 74,339.47 | 27.9364 | -0.030% | maoxin123 | E Syed 44q |
| 2026-11-20 14:02 | `89fb0a721df8` | 44 | 1,449.93 | 33 | 74,324.19 | 27.9421 | -0.021% | maoxin123 | E Syed 44q |
| 2026-11-20 14:05 | `c639a045edc8` | 39 | 1,379.37 | 33 | 63,055.06 | 32.9359 | -15.162% | Danish Ali (team ThemBones) | F family C 39q |
| 2026-11-20 19:50 | `be4ce1be07bd` | 39 | 1,378.87 | 33 | 63,035.41 | 32.9462 | -0.031% | Almond Labs | F family C 39q |
| 2026-11-20 21:07 | `b4ba2126a1ac` | 39 | 1,376.38 | 33 | 62,993.65 | 32.9680 | -0.066% | Diana | F family C 39q |
| 2026-11-20 22:06 | `0110f36e39fa` | 39 | 1,377.87 | 33 | 62,976.93 | 32.9767 | -0.027% | jeff emerson | F family C 39q |
| 2026-11-20 23:57 | `d2148a7cd7a4` | 37 | 1,406.32 | 33 | 60,955.36 | 34.0704 | -3.210% | Rithvik Redrouthu (team Shut up and Calc | G 37q SUaC layout |
| 2026-11-22 06:45 | `bb676b95f94c` | 37 | 1,406.31 | 33 | 60,927.40 | 34.0860 | -0.046% | varianceofx | G 37q SUaC layout |
| 2026-11-27 03:30 | `75e43352b4cd` | 37 | 1,405.38 | 33 | 60,774.06 | 34.1721 | -0.252% | maoxin123 | H family C 37q |
| 2026-11-27 14:24 | `b08370f271ba` | 37 | 1,405.37 | 33 | 60,769.30 | 34.1747 | -0.008% | YALICKJ | H family C 37q |
| 2026-11-28 13:32 | `6709af702c0d` | 37 | 1,402.38 | 33 | 60,658.54 | 34.2371 | -0.182% | maoxin123 | H family C 37q |
| 2026-11-29 13:35 | `fb9f8e5aa5ce` | 37 | 1,401.88 | 33 | 60,639.94 | 34.2476 | -0.031% | maoxin123 | H family C 37q |
| 2026-11-30 03:14 | `c52e0b946cdd` | 36 | 1,446.31 | 33 | 60,566.55 | 34.2891 | -0.121% | maoxin123 | H family C 36q |
| 2026-12-01 04:18 | `c04bf1d09ff7` | 36 | 1,434.99 | 33 | 60,159.25 | 34.5213 | -0.672% | Elias T.-H. Shieh | H family C 36q |
| 2026-12-01 18:01 | `4c903fac9442` | 36 | 1,433.75 | 33 | 60,145.80 | 34.5290 | -0.022% | Elias T.-H. Shieh (second pass; bytes fi | H family C 36q |
| 2026-12-02 17:24 | `19ac00a3612d` | 36 | 1,433.24 | 33 | 60,127.78 | 34.5393 | -0.030% | Aaron Flouro (team; built on Elias T.-H. | H family C 36q |
<!-- frontier:end -->

What changed at the steps that were not single-gate edits (from the notebooks, the
catalogue's notes and `frontier_steps.csv`; the structure columns of section 6 are ours):

| Date | File | Q | What changed |
|---|---|---:|---|
| Oct 25 to 28 | `5482422b` DePie, `908ba689` Magmucot, `0766a111` mrmeows | 82, 66, 63 | the first table designs: a lookup of polynomial coefficients on the top bits of the normalized x, Horner evaluation, the phase applied bit-serially on a few wires (44, then 41 rotations) |
| Oct 30 | `a568bc79` yoyobar | 62 | one wire fewer for +4.5 Toffoli-equivalents |
| Nov 3 to 11 | `04900d11` Syed Asad Ali, then maoxin123, Kirill Tymchishin, Agniv Banerjee, WCao24, Asterios Panoras | 62 | same design, 1,332 down to 1,214 Toffolis: measured carry clean-up, lookup and controlled-swap networks re-synthesised, splices of two public files at clean cuts |
| Nov 12 | `321aff83` Syed Asad Ali | 46 | a new design: in-place square root, a 128-row table, a product and a divider; 33 rotations on 27 wires. 16 wires fewer at +298 Toffolis: -14.3% |
| Nov 15 | `47b31838` Syed Asad Ali | 44 | two wires fewer and 1,458 Toffolis (the 46-qubit best ran 1,479): -4.5% |
| Nov 20 | `c639a045` team ThemBones | 39 | family C: the table is replaced by two correction divisions and a higher-order stage; generator published. -15.2% against the 44-qubit best |
| Nov 20 | `d2148a7c` team Shut up and Calculate | 37 | a 37-qubit layout released as a compiled circuit only (60,767 instructions): -3.2% |
| Nov 27 to 29 | `75e43352`, `6709af70`, `fb9f8e5a` maoxin123 | 37 | a different 37-qubit netlist (36,500 instructions, the rotations on 4 wires), then edits: -0.5% in all |
| Nov 30 | `c52e0b94` maoxin123 | 36 | one wire fewer for +44.4 Toffolis (1,401.88 to 1,446.31), and one zero-Toffoli CX pair that raises the rotation margin: -0.12% |
| Dec 1 | `c04bf1d0` Elias T.-H. Shieh | 36 | deferred phase repair: three measurement kicks repaid later by Z and CZ on values the circuit holds anyway. -11.3 Toffolis a shot: -0.67% |
| Dec 1 | `4c903fac` Elias T.-H. Shieh (second pass; first carried by goodpjw2008's notebook) | 36 | one measurement written to a fresh bit so that its repair block never runs; the phase is paid by nine conditional T, S gates. -1.25 Toffolis, +3.5 T: -0.02% |
| Dec 2 | `19ac00a3` Aaron Flouro's team | 36 | Shieh's passes re-implemented, plus one more fold ("H1-return pre-block CCZ fold"): -0.5 Toffoli: -0.03% |

The public best fell 0.85% in the three days to Dec 2 and has not moved since 17:24 UTC
on Dec 2.

## 5. The best circuit taken apart (`19ac00a3612d`)

The file has no region marks: `vqk profile` gives one row (1,433.35 Toffolis on its
2,048 inputs, live-qubit peak 36 of 36 at instruction 319). The phases below are our own
cut of the instruction stream **[scan]**, made with `gen/invsqrt/pubscan.cc` (the state of
every qubit after every instruction for 2,048 inputs, liveness and executed counts over
65,536) and `docs/invsqrt/tools/phases.py`. The cut points are in
`docs/invsqrt/tools/cuts_19ac00a3612d.json`.

How the cuts were found, and how sure each is:

- **By value** (certain): the normalized `n = x·4^k` is on the wires from instruction 804
  to 34,720 and the four `k` flags from 140/698/711/851; the root bits appear one per row
  from 962; `δ = n − (8Q+4)²` exists from 1,794 and again at 33,754 to 33,937 in the undo
  (`phases.py values`, matching wire columns against `scanlib.chain_series`, whose
  definitions follow the reference functions in ThemBones' public generator). So NORM,
  ROOT and CENTRE and their inverses are exact to within a row.
- **By rows** (structural): each adder row is a cluster of Toffolis followed by its
  measured clean-up (`phases.py rows`). The row width and the wire each row works on
  separate DIV1 (rows of 10 to 12 Toffolis), DIV2 (rows of 8), HO and MAIN (rows of 8), in
  the order the family-C stage list gives; the undo runs the same sweeps backwards.
- **By mirror** (approximate): for each forward cut, the undo instruction whose set of wire
  values shares most with it. Strong for NORM/ROOT/CENTRE (25, 18 and 12 shared values),
  weak for the middle (6 to 9).
- **By repayment** (settles the middle): the measurement outcomes of a forward stage
  are used as conditions in the undo of the same stage (section 5.5). MAIN's 145 outcome
  bits are used in the undo between instructions 12,532 and 23,056, HO's between 23,479
  and 26,134 (the middle 90% of their uses), DIV2's between 26,202 and 29,450, DIV1's
  between 30,144 and 33,604. With the cuts as placed, 186 of 186 uses of MAIN's outcomes
  fall in MAIN's undo, 81 of 90 of HO's in HO's, 120 of 122 of DIV2's in DIV2's and 134 of
  134 of DIV1's in DIV1's. The same test placed the forward HO/MAIN cut: the two rows at
  6,660 and 6,770 already add the fixed divisor and are repaid in MAIN's undo. **The cuts
  are good to about one row**, a few Toffolis between neighbours.

### 5.1 Toffolis by phase

Toffolis executed per shot, mean over 65,536 inputs with every bit length of x equally
often **[scan]**; the total on this sample is 1,433.28, against 1,433.24 over every x.
"Conditional instr." counts the `_IF` forms and every instruction inside a
`PUSH_CONDITION` block; "never run" counts Toffolis executed in none of the shots.

| Phase | Instructions | Toffolis/shot | Share | As written | Never run | HMR | Conditional instr. | Live qubits min / mean / max | Instr. at 36 live |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|
| NORM: x → n = x·4^k, k on 4 flags | 0 to 859 | 46.00 | 3.2% | 46 (14 CSWAP) | 0 | 19 | 145 | 22 / 32.0 / 36 | 59 |
| ROOT: 7 rows of 2 to 8 Toffolis | 860 to 1,569 | 35.00 | 2.4% | 35 | 0 | 36 | 35 | 27 / 29.9 / 36 | 6 |
| CENTRE: δ in one add | 1,570 to 1,809 | 9.00 | 0.6% | 9 | 0 | 10 | 10 | 27 / 29.5 / 36 | 6 |
| DIV1: 17 rows, 12 down to 2 | 1,810 to 3,929 | 150.00 | 10.5% | 150 | 0 | 136 | 10 | 27 / 32.5 / 35 | 0 |
| DIV2: 10 rows of 8, then tail rows | 3,930 to 5,919 | 139.00 | 9.7% | 139 | 0 | 119 | 9 | 29 / 31.6 / 34 | 0 |
| HO: higher-order stage and merge | 5,920 to 6,649 | 57.00 | 4.0% | 57 | 0 | 54 | 14 | 30 / 33.9 / 36 | 111 |
| MAIN: 17 full rows (10, 8, 15 of 8), tail rows 7, 7, 6, 5, 4 | 6,650 to 9,019 | 171.00 | 11.9% | 171 | 0 | 145 | 10 | 34 / 35.0 / 36 | 764 |
| **forward, in all** | 0 to 9,019 | **607.00** | **42.4%** | 607 | 0 | 519 | 233 | | 946 |
| END: final sign, router in | 9,020 to 10,559 | 25.50 | 1.8% | 26 | 0 | 16 | 664 | 33 / 35.1 / 36 | 272 |
| END: the 33 rotations | 10,560 to 11,629 | 77.00 | 5.4% | 79 (6 CSWAP) | 1 | 34 | 213 | 34 / 35.0 / 36 | 404 |
| END: router out | 11,630 to 12,119 | 30.50 | 2.1% | 31 (6 CSWAP) | 0 | 9 | 104 | 33 / 35.0 / 36 | 200 |
| **END, in all** | 9,020 to 12,119 | **133.00** | **9.3%** | 136 | 1 | 59 | 981 | | 876 |
| MAIN undo: 14 rows at 10.25, tail and head rows | 12,120 to 23,289 | 213.38 | 14.9% | 460 | 1 | 524 | 3,233 | 33 / 35.0 / 36 | 4,095 |
| HO undo | 23,290 to 25,999 | 76.90 | 5.4% | 123 | 30 | 124 | 902 | 29 / 32.6 / 36 | 254 |
| DIV2 undo | 26,000 to 29,499 | 137.00 | 9.6% | 153 | 16 | 134 | 470 | 28 / 31.7 / 36 | 323 |
| DIV1 undo | 29,500 to 33,719 | 182.50 | 12.7% | 195 | 0 | 181 | 411 | 26 / 32.2 / 36 | 403 |
| CENTRE undo | 33,720 to 33,959 | 9.00 | 0.6% | 9 | 0 | 10 | 10 | 26 / 28.6 / 35 | 0 |
| ROOT undo | 33,960 to 34,711 | 41.00 | 2.9% | 41 | 0 | 35 | 35 | 26 / 28.8 / 35 | 0 |
| NORM undo | 34,712 to 35,425 | 33.49 | 2.3% | 38 (28 CSWAP) | 0 | 20 | 35 | 22 / 32.1 / 35 | 0 |
| **undo, in all** | 12,120 to 35,425 | **693.27** | **48.4%** | 1,019 | 47 | 1,028 | 5,096 | | 5,075 |
| **total** | 35,426 | **1,433.28** | | 1,762 | 48 | 1,606 | 6,310 | | 6,897 |

Reading:

- **The undo costs more than the forward pass: 693 against 607.** Measurement does not
  make it cheap here. MAIN is 171 forward and 213.4 back; DIV1 150 and 182.5; HO 57 and
  76.9; only DIV2 (139, 137) and NORM (46, 33.5) come back at or under their forward cost.
  The forward rows measure every carry away and leave the repair to the undo (section
  5.5), so the undo pays for its own rows and for the forward rows' phase debts.
- **MAIN's undo is where conditional pricing is used hardest.** Each of its 14 full rows
  is 24 Toffolis as written, 26 measurements and about 123 `_IF` instructions, and runs
  10.25 Toffolis a shot (8 on the forward side). 460 Toffolis are written for 213 run.
- **The four division-like stages are 79% of the Toffolis**: MAIN 384.4, DIV1 332.5,
  DIV2 276.0, HO 133.9 (forward plus undo), 1,126.8 of 1,433.3. END is 133.0 (9.3%);
  NORM, ROOT and CENTRE with their inverses are 173.5 (12.1%).
- **Conditional Toffolis as written** (65,536 inputs): 1,207 CCX and 54 CSWAP always
  run; of the 493 CCX_IF, 200 run in half the shots, 43 in a quarter, 164 in an eighth
  or a sixteenth, 4 in three quarters or more, 35 always, and 47 never; of the 8 CCZ_IF,
  7 run in half the shots and 1 never.

### 5.2 Live qubits over time, and what sets Q

A qubit is live after an instruction if it is nonzero in any of the 65,536 sampled
shots **[scan]**. Minimum / mean / maximum per 1,000 instructions:

```
     0  22/31.5/36   27/29.8/36   27/32.3/35   29/33.3/35   30/30.9/32   30/32.5/35
 6,000  30/34.3/36   34/34.9/36   34/34.9/36   33/35.0/36   34/35.2/36   33/34.9/36
12,000  33/34.4/36   33/35.2/36   33/35.0/36   33/35.0/36   33/35.1/36   33/35.1/36
18,000  33/35.0/36   33/35.0/36   33/35.2/36   33/34.9/36   33/34.8/36   30/34.2/36
24,000  29/32.4/36   29/31.7/36   29/31.7/36   29/32.4/36   29/31.3/36   28/31.5/36
30,000  31/34.0/36   31/33.6/36   26/31.2/36   26/29.2/36   26/30.2/35   22/31.4/34
```

- All 36 wires are live in **6,897 of 35,426 instructions (19.5%)**, 35 in another 8,360
  (23.6%), 34 in 5,422. There is no idle wire at the peak (`vqk profile`:
  `idle_at_peak` 0), and the peak is not one place: full width is reached in 12 of the 17
  phases. Only DIV1 (35), DIV2 (34) and the inverses of CENTRE, ROOT and NORM (35) stay
  under it.
- **The plateau is MAIN.** From the start of MAIN (instruction 6,650) to the end of its
  undo (23,290) the circuit never holds fewer than 33 wires, and never fewer than 34
  during MAIN forward. A row of MAIN works with **at most 2 free wires**: its
  adder's carries are what touch 36. This is the stage that fixes Q = 36; DIV1 and DIV2
  forward have one and two wires to spare.
- **Seven wires are the work space**: q34 is zero in 19,936 instructions, q27 in 15,440,
  q35 in 14,385, q22 in 10,732, q24 in 8,539, q30 in 8,349, q23 in 7,592. Every other
  wire is zero in fewer than 1,700 of the 35,426. By occupancy the circuit is 29 data
  wires and 7 of scratch.
- NORM already shows all 36 wires live at instruction 319 (its prefix-AND chain and the
  flags; each wire live in some sampled shot, as everywhere in this section), so NORM is
  one of the places a 35-qubit version has to change, not only the divisions.

### 5.3 Where the rotations are spent

All 33 priced rotations are unconditional and sit between instructions 10,577 and
11,619, in three groups (8, 17, 8), on **four wires only**: q19 (18 rotations), q18 (11),
q25 (2), q31 (2). The word's bits are brought to these slots in turn (12 CSWAPs, SWAPs
and CXs of the router), not held on 33 wires at once.

There is exactly **one rotation per binary weight from 2^-4 to 2^-36** **[scan: the 128-bit
angles in `19ac00a3612d.ops.tsv`]**. No weight has two rotations, so
nothing in the file is a separate feature rotation. The weights 2^-1 to 2^-3 are not
priced: they are Clifford and T gates (`Z_POW` of 3/4 and 1/4 turn at instructions 10,151
and 10,342, one T at 11,435, and Z and CZ gates). The angles are the LP solution, not
powers of two: within 4e-8 of 2^-j for j ≤ 17, within 1.6e-5 for j ≤ 28, then off by
-0.011% (2^-29), +0.11% (2^-30), -0.16% (2^-31), +0.25% (2^-32), +2.4% (2^-33), +0.17%
(2^-34), -3.2% (2^-35) and -9.7% (2^-36). Each rotated bit is 1 on 44% to 57% of the
sampled inputs, except the four heaviest (2^-4: 73%, 2^-5: 74%, 2^-6: 67%, 2^-7: 63%).
The other families keep the same form: one rotation per weight 2^-4 to 2^-36 in
`321aff83` (46 q) and `68eb8c13` (39 q); 2^-3 to 2^-36 without 2^-28 in `c639a045`; the
62-qubit files have 41 because the weights 2^-11 to 2^-18 are rotated twice (two phase
streams).

Rotations cost 33 × 28.5868 / 4 = **235.84 Toffoli-equivalents, 14.1% of C**; with the
4.50 T-like gates, the non-Toffoli part is 236.97. The T-like gates are 1 unconditional T
(instruction 11,435) and 7 conditional T under one measurement bit (`b2124`, run in half
the shots: 3.5 a shot), the price of the block that never runs (section 5.5).

### 5.4 The margin

- Worst error over tolerance **0.998823 at x = 484**; the smallest margin is 58,803,256
  units of 2^-64 turn = 3.188e-12 turn, giving ε = π·m/33 = 3.0347e-13 and 28.5868 T per
  rotation **[rung 1]**. The margin and worst x are the same on every salt at rungs 2 and
  3: the phase does not depend on the measurement outcomes.
- All nine 36-qubit files have this same margin and worst x to the last digit: none of
  the Dec 1 and Dec 2 edits touched the phase word.
- Doubling the margin would save 33 × 0.56 / 4 = 4.62 Toffoli-equivalents (166 cost
  units, 0.28%); halving it costs the same.
- jinusun's audit (notebook text, not re-run by us) finds 28 inputs within 1 ppm of the
  minimum margin, which is what an LP optimum looks like: the angles are balanced, and a
  larger margin needs a different word, not different angles.

### 5.5 The tricks visible in the file

- **A two-wire adder whose carries are measured away at once, and repaid a mirror
  later** (read from the instructions of one MAIN row, 7,396 to 7,469, in
  `19ac00a3612d.ops.tsv`). The row adds the divisor, the seven root wires q15 to q21,
  into the remainder window q6 to q13 under the previous sign (q26, CX framing before
  and after). Its carries alternate between two wires, q22 and q27. One step is
  `CX c a; CX c b; CCX a b c'; CX c b; CX c a; CX c c'; CX a b; CX c b; HMR c`: one
  Toffoli makes the next carry c' = MAJ(a, b, c), the sum bit is written in place, and the
  old carry is measured away immediately. A row is 8 Toffolis and 7 measurements, and
  nothing repairs the measurements there: MAIN has 10 conditional instructions in 2,370.
  The 145 outcome bits MAIN's forward rows produce are used as a condition 7 times inside
  MAIN, 314 times in END (classical `BIT_INVERT_IF` bookkeeping on the outcomes) and 186
  times in MAIN's undo, as `Z_IF` where the wire that holds the needed carry value is
  live again, or as `PUSH_CONDITION` around a re-computation. DIV1, DIV2 and HO do the
  same (their outcomes are used 10, 9 and 14 times in their own stage, and 134, 120 and
  81 times in their own undo). **This is what sets the width**: a row needs 2 scratch
  wires on top of the data it works on, where the 39-qubit file's division rows keep 7
  carry wires and erase each with a measurement and a conditional CZ on the spot (section
  5.7); and it is why the undo is the dear half (section 5.1).
- **A two-branch block made one-branch** **[scan]**: 48 Toffolis as written (47 CCX_IF,
  1 CCZ_IF) are executed in none of 65,536 shots; 30 sit in HO's undo, 16 in DIV2's, one
  each in MAIN's undo and END. 35 of them are conditioned on bit `b1408`. In `c04bf1d0`
  that bit was the outcome of `HMR q24`: the 35 ran 17.36 times a shot, and 35 others under its complement
  (bits `b1409`, `b1451`, `b1493`, `b1535`, `b1567`, 7 Toffolis each) ran 17.64. In
  `4c903fac` and `19ac00a3` the measurement goes to a new bit `b2124`, `b1408` stays 0,
  the first 35 never run and the second 35 always run, and the phase is paid by nine
  `Z_POW_IF` under `b2124` (instructions 24,540 to 26,833: T on q34 five times, T and S
  pairs on q3 and q4). By our scan the region runs 1.22 fewer Toffolis a shot; goodpjw2008's
  notes on Shieh's second pass say 1.25, for 3.5 T. The dead instructions are still in
  the file (kozykappa's all-input audit of the parent file counts the same 48, per
  jinusun's notebook); they cost nothing.
- **Deferred phase repair** (Shieh's first pass, from goodpjw2008's notes): three
  measurement kicks that `c52e0b94` repaid at once by re-computing the measured value
  with Toffolis are repaid later by Z and CZ gates on wires that hold the needed values
  anyway (25 Z gates for the first of the three blocks, per the notes): 1,446.31 →
  1,435.00 Toffolis **[rungs 1 to 3 of both files]**.
- **A zero-Toffoli CX pair for margin** (maoxin123's notebook): `CX q26 q24` after the
  stage it calls `P4_FWD` and its inverse before `P4_UNDO` flip a sub-LSB carry of the
  higher-order stage on the sign bit; the author reports the LP margin up 65%
  (1.93e-12 → 3.19e-12 turn), -3.34 Toffoli-equivalents. Our measured margin for
  `c52e0b94` is 3.188e-12 turn, which agrees with the second figure.
- **The parameters** maoxin123 gives for the 36-qubit file: `m = 7`, `R = 0`, `MR = 0`,
  `H = 0` (37 qubits was `m = 8`). No generator is public. By the row operands, `m` is the
  number of root wires the fixed divisor of DIV2 and MAIN reads: q14 to q21 in the
  37-qubit `fb9f8e5a` (8 wires, rows of 9 Toffolis), q15 to q21 in the 36-qubit files (7
  wires, rows of 8). The step from 37 to 36 qubits is a divisor one bit shorter. What `R`,
  `MR` and `H` name is not known to us.

### 5.6 What the wires hold: a longer root than the 39-qubit design

Matching wire values against the exact root of n **[scan, `scanlib.py`]**:

| File | Root bits of √n found on single wires |
|---|---|
| `c639a045` (ThemBones, 39 q), `68eb8c13` (39 q) | weights 2^9 to 2^2 only: the 8-bit Q of the generator's `ref_root` and the sign of δ |
| `19ac00a3`, `c52e0b94` (36 q), `fb9f8e5a` (37 q, maoxin123), `d2148a7c` (37 q, Shut up and Calculate) | weights 2^9 to **2^-3**: 13 bits below the leading one |
| `321aff83`, `47b31838`, `70fe5f79` (Syed Asad Ali, 46, 44, 43 q) | weights 2^9 to 2^-3, held for most of the circuit |
| `9c708f7b` (62 q) | none: no square root in the table + Horner design |

In `19ac00a3` the five bits 2^1 to 2^-3 of √n are on single wires, exact on all 2,048
sampled inputs, from instruction 29,538 to 33,556 (DIV1's undo retires them one row at a
time, the least significant first), and XORs of neighbouring root bits are found down to
2^-7. In the forward pass the same bits show only as XOR pairs for a few hundred
instructions (2^0 ⊕ 2^1 at 2,069, 2^-1 ⊕ 2^0 at 2,214), in the first rows of DIV1.

Where the named values sit in `19ac00a3` at four instructions **[scan, the 2,048 inputs of
step 0]**; a wire is "unnamed" if it is neither zero nor equal (or complementary) to one
of the values we tested (bits of x, n, k and simple functions of k, Q, δ, root bits):

| Instruction | Phase | Named wires | Unnamed | Zero |
|---|---|---|---:|---:|
| 900 | after NORM | n1 to n17 on q1 to q17, the complement of n18 on q18. The exponent is not in binary: k3 on q26, k2 ⊕ k3 on q28, [k = 9] on q30 | 7 | 8 |
| 8,000 | MAIN | root digits Q1, Q2, Q3, Q5 on q16, q17, q18, q20; k2 ⊕ k3 on q28 | 31 | 0 |
| 16,000 | MAIN undo | Q0 to Q6 on q15 to q21; k0, k1, k2 on q32, q33, q28 | 25 | 1 |
| 31,000 | DIV1 undo | **one 13-bit root register on q9 to q21**: the complements of root bits 2^-3 to 2^1 on q9 to q13, the sign of δ (root bit 2^2) on q14, Q0 to Q6 on q15 to q21; k0, k1, k2, k3 on q32, q33, q28, q29 | 15 | 4 |

The root lives in the top wires of `x` and grows downward one wire per row; the divisor of
the later stages is read from q15 to q21. The flags of k are re-coded between the
forward and the undo half.

Reading the rows settles what that stage is. Each row's Toffolis pair one operand wire
with one window wire (the CCX operands in `19ac00a3612d.ops.tsv`):

| Stage | Operand wires a row adds | Where the row's last Toffoli writes |
|---|---|---|
| DIV1, row 1 | q14 to q21 (8) | q13 |
| DIV1, rows 2 to 4 | q13 to q21 (9) | q12, q11, q10 |
| DIV1, rows 5 and 6 | q12 to q21 (10) | q9, q8 |
| DIV1, row 7 | q11 to q21 (11) | q7 |
| DIV1, rows 8, 9 and the tail | q12 to q21, q13 to q21, then shorter from below | q6, q5, ... |
| DIV2, every full row | q15 to q21 (7) | q14 down to q5 |
| MAIN, every full row | q15 to q21 (7) | q24, q34, q35, q30, q23, q26, then q14 down to q0 |
| 39-qubit `68eb8c13`, DIV1, every full row | the same fixed wires (7 Toffolis a row) | |

In DIV2 and MAIN the operand is the fixed divisor d = 2Q + 1 of the docstring. In DIV1
the operand is the root register itself and **it grows with the digits the stage
produces**: each row writes its digit on the wire below the previous one (q13, q12, q11,
q10, q9: the wires that hold root bits 2^1 to 2^-3 in the snapshot above), and later
rows add those wires too. That is a square-root recurrence, truncated from below in its
last rows, not a division by a fixed divisor. So in the 36-qubit record (and in
maoxin123's 37-qubit `fb9f8e5a`, whose DIV1 rows read a register that grows from 9 to 11
wires in the same way) the stage the family-C list calls the first
correction division is the continuation of the root: √n exact to at least 2^-3 (13 bits
below the leading one), truncated below, followed by **one** fixed-divisor correction
division (DIV2), where the 39-qubit design has an 8-bit root and two divisions.

The ThemBones docstring's DIV1 (`θ = (δ << 5) / d` with a fixed `d`) does not produce
exact root digits, and the 39-qubit file shows none; the plain quotient `⌊32δ/d⌋` is on
no wire of `19ac00a3` at any time. **This is the main structural fact the public
notebooks do not state**, and it is what an exact model of the 36-qubit file must
reproduce first. research.md's idea 4.1 (run the root's own recurrence in place of the
first correction) is therefore what the record line already does; the open variants are
how deep the root goes and whether DIV2 can go the same way.

### 5.7 Side by side with the 39-qubit runner-up (`68eb8c13ebc7`)

The structurally different runner-up is Areeb Ali's 39-qubit family-C file: 1,339.87
Toffolis a shot, 93 fewer than the record, on 3 more wires (61,696.22 **[rung 2, ledger
`20261203-000749-8801`]**). The
same scan and the same kind of cut (`docs/invsqrt/tools/cuts_68eb8c13ebc7.json`; NORM,
ROOT and CENTRE by value, the forward stages by rows, the undo by repayment) give, in
Toffolis per shot **[scan, 65,536 inputs]**:

| Stage | 36 q `19ac00a3`: forward | undo | 39 q `68eb8c13`: forward | undo |
|---|---:|---:|---:|---:|
| NORM | 46.0 | 33.5 | 51.0 | 45.3 |
| ROOT | 35.0 | 41.0 | 35.0 | 33.0 |
| CENTRE | 9.0 | 9.0 | 9.0 | 9.0 |
| DIV1 | 150.0 | 182.5 | 113.0 | 108.0 |
| DIV2 | 139.0 | 137.0 | 112.0 | 112.0 |
| HO | 57.0 | 76.9 | 93.0 | 102.5 |
| MAIN | 171.0 | 213.4 | 174.0 | 218.1 |
| END (router, rotations, its own undo) | 133.0 | | 125.0 | |
| Total | 1,433.3 | | 1,339.9 | |
| Live wires during MAIN forward, min to max | 34 to 36 | | 37 to 39 | |

- **In the 39-qubit file DIV1 and DIV2 are the docstring's divisions with an ordinary
  adder.** DIV1 is 14 rows of exactly 7 Toffolis and a tail (5, 4, 3, 3), DIV2 13 rows of
  7 and a tail (6, 5, 4, 3, 3). A row computes its 7 carries onto 7 wires (q25 to q31,
  sliding up to q30 to q38) and erases each with a measurement and a conditional CZ on
  the spot: all 114 and 112 outcome bits of the two stages are used inside their own
  stage and none in the undo, and the undo is the mirror at the same price.
- **Its MAIN already has the two-wire adder of section 5.5**: 22 rows whose carries
  alternate on q36 and q37; of MAIN's 151 outcome bits 4 are used in MAIN and 180 in
  MAIN's undo, which costs 218.1 against 174 forward. The deferred repair is not the
  36-qubit line's invention; using it in every stage is.
- **What the 36-qubit line changed**: (1) DIV1 and DIV2 also use the two-wire adder, so
  the 7-wire carry bank is gone (the 39-qubit file's q36, q37 and q38 are zero in 15,570
  to 17,597 of its 24,387 instructions); (2) the first correction stage has wider rows (10
  to 12 Toffolis against 7; section 5.6); (3) the higher-order stage is much smaller (57
  forward against 93); (4) MAIN is the same 22 rows, a few Toffolis cheaper, and **works
  on 34 data wires where the 39-qubit MAIN works on 37**. Both files then need
  exactly 2 more wires for a row's carries: 36 and 39. The three wires were taken out of
  what MAIN holds, not out of its adder.
- **The bill**: DIV1 +37.0 forward and +74.5 back, DIV2 +27.0 and +25.0; HO -36.0 and
  -25.6, MAIN -3.0 and -4.7, NORM -5.0 and -11.8, ROOT +8.0 back, END +8.0. Net +93.4
  Toffolis for 3 wires. Three wires are worth 3 × 1,670 / 36 = 139 Toffoli-equivalents at
  this cost, so the trade pays 46.

## 6. The other design families

One line of structure per family, measured on its best file **[scan with `--steps 8`,
16,384 inputs; `docs/invsqrt/tools/structure_all.sh`, all 171 files in
`docs/invsqrt/public_structure.jsonl`]**: Toffolis per shot before the first priced
rotation / from the first to the last / after the last; the number of distinct wires that
get a rotation; instructions at full width.

| Family | Best file | Q | Cost | Toffolis before / during / after the rotations | Rotations: count, wires | Instr. at full width |
|---|---|---:|---:|---|---|---:|
| H family C, 36 q (maoxin123 → Shieh → Flouro) | `19ac00a3` | 36 | 60,127.8 | 645.5 / 64.0 / 723.8 | 33 on 4 | 6,897 of 35,426 |
| H family C, 37 q (maoxin123) | `fb9f8e5a` | 37 | 60,639.9 | 641.5 / 64.7 / 695.6 | 33 on 4 | 12,265 of 36,521 |
| G 37 q (Shut up and Calculate) | `bb676b95` | 37 | 60,927.4 | 638.5 / 67.5 / 700.3 | 33 on 8 | 10,264 of 60,766 |
| F family C, 39 q (ThemBones line) | `68eb8c13` | 39 | 61,696.2 | 611.0 / 71.0 / 657.8 | 33 on 27 | 3,524 of 24,387 |
| E Syed Asad Ali, 43 q | `70fe5f79` | 43 | 72,440.4 | 608.0 / 92.0 / 736.0 | 34 on 28 | 6,262 of 38,744 |
| E Syed Asad Ali, 44 q line | `89fb0a72` | 44 | 74,324.2 | 641.0 / 39.0 / 769.9 | 33 on 28 | 3,695 of 18,588 |
| E Syed Asad Ali, 46 q line | `1ba197b0` | 46 | 78,673.4 | 650.0 / 38.0 / 790.8 | 33 on 27 | 3,736 of 23,894 |
| D 62 q table + Horner | `9c708f7b` | 62 | 93,555.3 | 240.0 / 497.0 / 476.8 | 41 on 4 | 8,058 of 36,965 |
| C early table, 76 to 95 q | `85ead04e` | 76 | 129,833.3 | 362.0 / 507.5 / 518.9 | 44 on 2 | 606 of 25,391 |
| B early own, 105 q | `12729d9f` | 105 | 194,843.2 | 927.0 / 0 / 683.0 | 35 on 35 | 54 of 27,400 |
| A baseline (the organizers' reference) | `e2bf8eb6` | 260 | 2,076,774.2 | 3,874.0 / 0 / 3,861.0 | 37 on 37 | 0 of 62,160 |

**A. The baseline and edits of it (Q 194 to 273, 17 files).** The organizers'
Newton-Raphson circuit: 3,874 Toffolis to compute a 37-bit result register, 37 rotations
on its 37 wires in one burst, 3,861 to uncompute. The public edits remove Toffolis that
never fire (`9a682364`, 7,569), relabel wires (`5253cea4`, 249 qubits), or refit angles
(`a8ac252e`, 32 rotations). None is below 1.14 M.

**B. Early own designs (105 to 172 qubits, 7 files).** Compute a result register, rotate
it, uncompute. `12729d9f` (Farhana Zahra, 105 qubits, 1,610 Toffolis, 35 rotations) is
the best. Closed: they hold several wide registers at once.

**C. Early table designs (76 to 95 qubits, 15 files).** A coefficient lookup on the top
bits of the normalized x and a polynomial, 44 rotations. The better ones (`5482422b`
DePie, `85ead04e` Magmucot) already apply the phase on 2 wires while the arithmetic runs.

**D. The 62-qubit line (62 to 68 qubits, 67 files, Oct 26 to Nov 11).** Table + Horner
with the phase streamed: only 240 Toffolis happen before the first rotation, 497 between
the first and the last, 477 after. 41 rotations on 1 to 7 wires (two phase streams).
1,214 Toffolis at best, the fewest of any family, but 62 wires. research.md section 3.9
gives why it is closed (the table words are held for 14,000 instructions).

**E. Syed Asad Ali's root + table + divider (46, 44, 43 qubits, 33 files, Nov 12 to
20).** Normalize, a square root in place (13 bits below the leading one are on the wires
for most of the circuit, section 5.6), a 128-row table and a product for the correction,
one divider, and a 27- or 28-wire word that is rotated in place: 33 or 34 rotations on
27 or 28 distinct wires, with 38 to 92 Toffolis between them. The uncompute is the
expensive half (736 to 807 after the rotations against 608 to 667 before). Generator
public (`syed3000/vqcc-own-circuit-portfolio`, Apache-2.0; the catalogue marks the 43-qubit
`70fe5f79` as rebuilt byte for byte from it); not fetched tonight.

**F. Family C at 39 qubits (team ThemBones, 9 files, Nov 20 to 23).** The table is
replaced by arithmetic: an 8-bit root Q, δ = n − (8Q+4)², two correction divisions by
d = 2Q+1, a higher-order stage, a main division, and a 27-slot word routed by k into
shared rotation slots. 1,379.4 Toffolis, 33 rotations still on 27 wires. Generator and
exact integer model public and Apache-2.0 (section 2). The cheapest file in Toffolis
below 62 qubits is in this family: Areeb Ali's `68eb8c13` runs **1,339.87 Toffolis** on
39 qubits (61,696.2), 93 fewer than the 36-qubit record, with a tighter margin (29.31 T
per rotation against 28.59). It was published as outputs only.

**G. The 37-qubit layout of team Shut up and Calculate (7 files, Nov 20 to 26).**
Released as a compiled circuit: 60,767 instructions (8,601 CZ, 7,334 conditional Z and
CZ, 2,271 condition blocks), 1,553 Toffolis as written, 264 of them conditional (inside
the blocks; 117.3 of those run), 1,406.3 run in all; 33 rotations on 8 wires. Its forward
rows write their carries to two alternating wires (q35 and q36, 92 Toffolis each), the
two-wire adder of section 5.5. It holds the long root (section
5.6). varianceofx's `bb676b95` replaces three T by two S (5.5 T-like instead of 8.5).

**H. maoxin123's 37- and 36-qubit line (16 files, Nov 27 to Dec 2).** A different
netlist from G with the same root depth: 36,500 instructions, 2,023 to 2,035 Toffolis as
written at 37 qubits of which 785 are conditional (1,401.9 run), the rotations on 4
wires. The 36-qubit step drops to 1,789 as written and 1,446.3 run; Shieh and Flouro
bring it to 1,762 and 1,433.2 (section 5). No generator is public for G or H.

What separates the families, in one sentence each: A to C compute 1/√x into a register
and rotate the register; D streams the phase out of a Horner evaluation; E replaces the
polynomial by a root and one division; F removes the table and already measures MAIN's
carries away on two wires; G and H narrow F by routing the word through a few rotation
slots, by a longer root, and (H, section 5.7) by using the two-wire adder in every stage,
and pay for width with conditional Toffolis in the undo.

## 7. research.md's claims against these measurements

| research.md says | Measured here | Verdict |
|---|---|---|
| The public best is `19ac00a3612d` (Ertuğrul Özer), 36 qubits, 60,127.79, 34.54× [catalogue] | 60,127.746 / 60,127.783 / 60,127.762 on 3 official salts, 34.5393× **[rung 3]** | cost and ratio confirmed. **Author corrected**: Aaron Flouro's team published it 11 minutes before ozertuu's notebook, under an Apache-2.0 NOTICE that names Shieh, goodpjw2008 and maoxin123 |
| C = 1,670.2 | 1,670.204 **[rung 1]**, 1,670.217 **[rung 2]** | confirmed |
| "Q 36 × (≈1,434 Toffolis + 33 rotations at ≈7.15 each + 1 T)" | 1,433.24 Toffolis, 33 rotations at 7.1467 Toffoli-equivalents, **4.50 T-like gates**, not 1 | Toffolis and rotations confirmed; the T count is stale: `c52e0b94` and `c04bf1d0` have 1.0, Shieh's second pass and Flouro's fold trade Toffolis for conditional T |
| "about half of its Toffolis are uncompute" | forward 607.0 (42.4%), END 133.0 (9.3%), undo 693.3 (48.4%) **[scan]** | confirmed, and sharper: the undo is 14% dearer than the forward pass |
| "≈14% of C is rotations"; rotation charge ≈ 236; ε ≈ 3e-13 | 235.84 of 1,670.20 = 14.1%; ε = 3.0347e-13 | confirmed |
| worst error / tolerance 0.9988 | 0.998823 at x = 484 | confirmed |
| "its 36 qubits are 22 for x + 4 for the exponent k + 10 of work space" | by occupancy 29 wires hold data nearly always and 7 are scratch; `k3` is on a wire for only 10,205 of 35,426 instructions, the other three flags for about 24,000 | not contradicted, but the split by role is not the split by use: three of the "work" wires are full-time data. During MAIN, the stage that sets Q, 34 wires hold data and 2 are the row's carries |
| "12 of 24 stages touch the peak" (46-qubit ancestor) | 12 of our 17 phases reach 36 live wires; 19.5% of instructions are at full width | the peak is still spread over most of the circuit; MAIN and its undo hold it longest |
| ROOT is "8 digits after the leading 1" in place | 7 rows (2 to 8 Toffolis); the 8-bit Q of ThemBones' `ref_root` (7 steps after the leading one) is on the wires | **off by one**: 8 digits including the leading one |
| DIV1 is θ = (δ ≪ 5)/d, a division, in every file of the family | in the 36-qubit record DIV1's rows add a root register that grows with the digits they produce (8 to 11 wires), and the wires hold exact digits of √n down to 2^-3; DIV2 and MAIN add the fixed q15 to q21; the 39-qubit file's DIV1 is a fixed-divisor division (section 5.6) | **contradicted for the 37/36-qubit line**: its first correction stage is the root continued. research.md idea 4.1 ("use the root's own recurrence for the first correction") is what the record already does |
| END is "a 27-slot word routed by k", "slot rotations + 10 wrap features" (ThemBones docstring, 39 qubits) | 33 rotations, exactly one per weight 2^-4 to 2^-36, on 4 wires, 12 router CSWAPs; the 39-qubit `c639a045` has one per weight 2^-3 to 2^-36 without 2^-28, on 27 wires | the priced rotations are purely positional in every family-C file: no weight is rotated twice. Whatever the wrap features are, they are bits routed into the 33 slots, not extra rotations. The window is 36 bits (3 free Clifford/T weights + 33 priced), against research.md's best case of L = 35 with 32 rotations |
| Lineage table: `c639a045` 39 q 1,379.375 / 63,055.04; `fb9f8e5a` 37 q 1,401.875 / 60,639.93; `c52e0b94` 36 q 1,446.31 / 60,566.49; `c04bf1d0` 60,159.25; `4c903fac` 1,433.75 / 60,145.77; `321aff83` 46 q 1,511.57 / 80,162.73; Syed v14 44 q 1,458.25 / 75,170.62 | 1,379.37 / 63,054.92; 1,401.88 / 60,640.01; 1,446.31 / 60,566.39; 60,159.05; 1,433.75 / 60,145.74; 1,511.57 / 80,162.67; 1,458.25 / 75,170.76 **[rung 1]** (rungs 2 and 3 in section 3) | all confirmed to within the shot noise of the Toffoli mean. Two details: `4c903fac` is Shieh's file, not goodpjw2008's (goodpjw2008's own notes say so); Syed's 44-qubit files have **34** rotations, not 33 |
| 62-qubit line: 1,214 to 1,327 Toffolis, 41 rotations, 93,555 to 100,693 | 1,213.87 to 1,332.48 Toffolis, 41 rotations, 93,555.3 to 101,002.5 | confirmed |
| "37 → 36 cost +44 Toffolis and still won" | 1,401.88 → 1,446.31 (+44.43), 60,640.0 → 60,566.4 | confirmed |
| "The 36- and 37-qubit files have no public generator" | none in the catalogue (`source_kind` unclassified), the bundle, the notebooks or the five repositories | confirmed as of tonight |
| "0 of 1,493 / 1,550 Toffolis redundant" (39- and 46-qubit files) | 48 Toffolis of `19ac00a3` never run in 65,536 shots; they are free already (only executed gates are priced) | consistent: nothing to gain by deleting them |
| Break-even for Q 35 is C ≤ 1,717.9 (+47.7) | from C = 1,670.20: 1,717.92 | confirmed (arithmetic) |

## 8. What we did not get to

- **Rung 2 and 3 for every file.** Rung 3 (the official verifier, 3 salts) was run for six
  files: the five steps of the record line (`19ac00a3`, `4c903fac`, `c04bf1d0`,
  `c52e0b94`, `fb9f8e5a`) and the other 37-qubit netlist (`d2148a7c`). Rung 2 (ours, 64
  shots per x, 3 salts) for five family heads (`68eb8c13`, `c639a045`, `70fe5f79`,
  `321aff83`, `9c708f7b`). All eleven pass with no failed shot. The other 160 files stand
  on rung 1 (every x once).
- **An exact model of the 36-qubit file.** The phases of section 5 are cut by value
  (NORM, ROOT, CENTRE), by rows and by repayment; what each stage does is read from wire
  values and operands (sections 5.5 and 5.6). Not done: an integer model that reproduces
  every wire (DIV1's tail schedule, DIV2, HO and MAIN digit by digit), the encoding of
  the digits on the forward side, and the same reading for the 37-qubit files.
- **What is live at the peak, by name.** We know the 7 scratch wires, the root register
  (q9 to q21) and where the k flags sit; the other data wires during MAIN (the remainder
  window, the quotient digits, what HO left) are 25 to 31 unnamed wires.
- **Elias T.-H. Shieh's notebook** (403 from the API) and its edits as he wrote them.
- **Syed Asad Ali's generator dataset** and the `any-context` 37-qubit stage builders:
  not read. The file lists of `syed3000/vqcc-own-circuit-portfolio`,
  `ozertuu/quantum-sim-linalg-cache`, `manwithacat/vqcc-hedge-wizardry` (542 MB) and
  `rithvikredrouthu/qcc-milestone-set` were not read to the end (the listing was stopped
  to stay under the API's rate limit), so a file that exists only there would be missing
  from section 3. None of them is newer than the catalogue except hedge-wizardry (updated
  Dec 3 01:07), whose author is the catalogue's.
- **The runner-ups in depth.** `68eb8c13` (39 qubits) has a phase table (section 5.7)
  and no wire map; `d2148a7c` (37 qubits, the other netlist with the long root) has only
  the one-line profile of section 6.
- **The ThemBones generator was not run** (downloaded code is untrusted data), so its
  39-qubit output was not rebuilt here; the catalogue says it rebuilds byte for byte.

## 9. Kit requests

1. **`vqk profile --per-op <file>`** (or `vqk scan`): what `gen/invsqrt/pubscan.cc` does.
   One line per instruction with its executed count and the live count and mask, and the
   delta-encoded state for one step. Every public file needs it, in all three tasks.
2. **Cut points for `vqk profile`**: `--cuts name@op,...` or a sidecar, so a file without
   region marks gets rows. `docs/invsqrt/tools/phases.py` does this from the scan.
3. **`vqk profile` on all x for invsqrt** (`--inputs invsqrt-all`): exact Toffolis per
   region and exact liveness; the sampled version is good to about 0.05 Toffoli here.
4. **A circuit diff** (`vqk diff a.kmb b.kmb`): aligned instruction streams, the changed
   components, executed-Toffoli delta per component. The public line moves by small
   edits; PLAN.md already lists the diff as a dev tool.
5. **`vqk verify invsqrt --margin-out`**: the phase error and tolerance of every x (or
   the worst N), so the margin's shape can be studied without a second simulator.
6. **`./ev run --public` should record the source** (URL, author, license) in the ledger
   entry; tonight it is only in the hypothesis text.
7. **`tools/kfetch`**: the output file pattern is matched against the path inside the
   output (`submission/invsqrt.kmb`), not the name `kaggle kernels files` prints, so an
   anchored pattern fetches nothing but the notebook's log and is recorded as fetched.
   (Main's `3a2ca1a`, landed while this ran, fails on an empty answer; this case still
   passes because the log always comes.) It should fail when no file matched the pattern.
   It should also unpack zip files stored under another name (`submission_zip.bin`), and
   back off on HTTP 429 (three agents fetching at once were rate-limited within two
   minutes).
8. `vqk cost` could print the executed-fraction classes of conditional Toffolis (always,
   1/2, 1/4, never): it is the first thing one asks of a patched public file.
9. **A thread count for queued `./ev` runs.** An invsqrt rung-3 run is 185 s of work and
   takes the whole budget; tonight one waited 11 minutes behind DQI jobs of 14 GB. (Main's
   `0ee4ccf`, landed while this ran, shares turns between sessions and gives a job half
   the machine; this worktree ran the older queue, so we did not test it.)
10. **Outcome-bit accounting in the profiler**: for each region, where the bits it
    measures are used as conditions (own region, which later region). It is what located
    the undo stages here (section 5), and it is the number that shows a deferred repair.
