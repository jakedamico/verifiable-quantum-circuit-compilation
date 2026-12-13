# DQI (task B2): the public circuit set, measured

Written in the night of Dec 2 to 3 2026 (UTC times) by the DQI public-circuit agent. Companion to
[research.md](research.md), which read the literature and the notebooks and ran nothing. This file is the
other half: the public files on this machine, scored by our own verifier, the best one taken apart.
Nothing here was submitted. Downloaded notebooks and generators were read, never run.

How numbers were measured, used throughout:

| Tag | Command | What it is |
|---|---|---|
| **rung 1** | `vqk verify dqi <file>` (via `docs/dqi/tools/score.sh`, in the CPU queue) | our verifier, 102,400 shots of our draw, default salt; result in `runs/dqi/public/<sha12>/verify.json`; not in the ledger |
| **rung 3** | `./ev run dqi <file> --public --rung 3` | the official verifier, unchanged, on Kaggle's `kickmix.so`, 3 random salts, after our rungs 0 to 2 on the same salts; in the ledger under the id given |
| **2M** | `vqk verify dqi <file> --shots 2048000 --salt rate1` | our verifier on 20 draws' worth of shots, for failure rates; `runs/dqi/public/<sha12>/verify_2048000_rate1.json` |
| **profile** | `vqk profile <file> --inputs dqi --depth 2 to 4` | Toffolis per tagged region, 2,048 shots of our draw; `runs/dqi/public/<sha12>/profile_d*.json` |
| **phases** | `gen_dqi_phases <file> <dir>` (ours, `gen/dqi/phases.cc`) | every Toffoli and measurement, a 10,000-instruction timeline, live qubits; 2,048 shots of our draw; `runs/dqi/public/<sha12>/phases/` |
| **catalogue** | `manifest.csv` of `manwithacat/vqcc-apache-public-circuits` | its curator's numbers (official verifier on a macOS kickmix build); not ours |

The baseline is 24,439,463,583,672.93 (Q 1,893, T 5,725,108, PLAN.md). "Ratio" is baseline over cost.
`runs/` (the `dqi` worktree's own, `~/code/vqcc-dqi/runs/`) and `data/` (shared by every worktree) are
git-ignored: the result files named here are on this machine only.

## 1. The public best tonight

**`3fb3bafb43fe`** (SHA-256 `3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f`,
1,014,609,960 bytes), by Konrad (Kaggle `konradbhopenottaken`, "The Loose Goose"), published Nov 30
in the dataset `konradbhopenottaken/qcc-light-mu-selector-dqi`, Apache-2.0. It is Tony Li's 900-qubit
decoder `4b5721411adc` with ten public gate rewrites and a rewritten classical selector. The frontier
notebook of tonight (ozertuu, "33.62315 SOTA Apex", run Dec 3 02:21 UTC) still ships it: its log prints
`dqi.kmb: 3fb3bafb`. No public DQI file has beaten it since Nov 30; the move from 33.31 to 33.62 came
from invsqrt and chemistry.

| | Q | T per shot | failed shots | cost | ratio | how |
|---|---:|---:|---:|---:|---:|---|
| official verifier, salt `acf9018f` | 900 | 316,110.98 | 0 | 305,022,113,185 | 80.124 | rung 3, ledger `20261202-231823-f6b9` |
| official verifier, salt `7bbed86e` | 900 | 316,112.89 | 1 value | 306,424,821,381 | 79.757 | same run |
| official verifier, salt `3c8127ae` | 900 | 316,109.02 | 1 value | 306,421,073,594 | 79.758 | same run |
| our verifier, default salt | 900 | 316,114.50 | 1 value | 306,426,387,577 | 79.756 | rung 1 |
| our verifier, the same three salts | 900 | 316,110.3 to 316,112.2 | 1, 2, 1 value | 306.42e9, 307.61e9, 306.42e9 | 79.76, 79.45, 79.76 | rung 2 of the same ledger run |
| our verifier, 2,048,000 shots | 900 | 316,112.31 | 17 value | | | 2M |
| the author's claim | 900 | about 316,111 | "none on the public board" | about 305.02e9 "at 0 errors" | 80.12 | his notebook text |

**It is not a zero-failure circuit.** Static Toffolis 318,962; 132,046,043 instructions; 691,866 classical
bits; every one of the 900 qubits is live at the peak (profile, phases).

- Our verifier: 22 failed shots in 2,457,600 (rung 1, rung 2 and 2M together), 8.9e-6 a shot, **0.92 ± 0.20
  failed shots per 102,400-shot draw**. The official verifier: 2 in 307,200 (rung 3), consistent.
- Every failure is a value error ("a syndrome register was not restored"); no phase error was seen.
- One failed shot costs +0.459% (R 1.196731 against 1.191260), two +0.850%. At our rate a draw is clean
  with probability 0.4 and the expected cost is about **306.2e9, 79.8×**, not 80.12×.
- Two kinds of failing input. (a) Ordinary weights: 35 of the 37 failures of the two 2M runs are at
  weights 27 to 34, in proportion to how often the draw produces each weight: about 8e-6 a shot whatever
  the weight. (b) Very low weights: the three shots of weight 16 or 17 we saw all failed (one of each in
  the base decoder's 2M run, one of weight 16 in a rung-2 draw of `3fb3bafb43fe`), and none of the 11
  weight-18 shots of the two 2M runs did. Weights of 17 and below are under 1e-6 of shots, so (b) is
  a tenth of the problem at most.
- The base decoder `4b5721411adc`, before any of the ten rewrites, fails at the same rate: 20 value errors
  in 2,048,000 shots (2M), 0 in our rung 1, and 1 on each of three official salts (rung 3, ledger `20261202-234653-4033`). The zero-test cuts are not the main cause.
  Both files and both verifiers together: 48 failed shots in 5,529,600, **0.89 ± 0.13 a draw**.
- Two public samples of the official verifier exist. adisak's audit (48 salts a file): `3fb3bafb` 35 failed
  shots in 48 draws (0.73 a draw, 26 draws clean, at most 3 in one draw), `4b572141` 32 (0.67), the five
  files of this decoder it covers 170 in 240 draws (**0.71 ± 0.05**). The catalogue's sweeps: about 0.54
  (expected cost 305.78e9 against 305.03e9 at zero failures, 96 draws). Ours is the highest of the three;
  pooled, the three give **0.69 a draw** (270 failed shots in 390 draws), a clean draw half the time and
  an expected cost of 305.9e9 (79.9×). The spread between the samples is not explained; see section 8.
- The field picks its "best" among near-identical files by the public draw: `3bfc0146d522` is
  `6f292c66cf0b` with two commuting CX gates swapped to get a new hash and so a new draw (alexchilton's
  salt notebook; team ThemBones publish "re-roll tickets" that append one `INFO_TAG`). The private board
  is another draw. For us this means a decoder is ranked by its failure rate, not by one board score.
- **Where it goes wrong: always the same place.** `vqk trace` on the first failing input of each of our four draws (rung 1 and the three rung-2 salts; the same input on 2,048 measurement-outcome streams; `runs/dqi/public/3fb3bafb43fe/trace_*.json`): three depart at instruction 82,294,459 (`HMR q830 b55996`) and one at 82,294,869 (`HMR q870 b55675`), 410 instructions apart. From there to the end the phase differs between outcome streams: a measured-away value whose fix-up is wrong for that input. Both instructions are in block B of section 5, the first 1,340 Toffolis of the quantum decoder, before the key-equation passes. The weight-16 input departs at the same instruction as the weight-31 and weight-33 ones.

## 2. Sources

All retrieved Dec 3 2026, 04:10 to 04:50 UTC, through `tools/kfetch` (Kaggle) or `git clone` (GitHub).
Licence as the source states it; "API" means the licence field of `kaggle datasets metadata`, read by us.

| Source | Licence, stated where | Date | What it holds, what we took |
|---|---|---|---|
| Kaggle dataset `manwithacat/vqcc-apache-public-circuits` ("the catalogue"), https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits | Apache-2.0 (API; title; NOTICE reproduces Syed Asad Ali's notice) | updated Dec 3 03:35 UTC | Every distinct circuit found in public Apache-2.0 notebooks, unchanged, with `manifest.csv` (SHA-256, source notebook, licence evidence, cost at the default salt, expected cost over 48 or 96 salts, lineage notes). 166 DQI rows, last one Nov 30. We took the manifest, the structure cards of two files and 29 DQI circuits. Its `regions/` sidecars exist for tagged files only: none for the frontier decoder. |
| Kaggle dataset `konradbhopenottaken/qcc-light-mu-selector-dqi`, https://www.kaggle.com/datasets/konradbhopenottaken/qcc-light-mu-selector-dqi | Apache-2.0 (API; subtitle), carries Syed Asad Ali's NOTICE | files dated Dec 2 15:03 UTC | `dqi_3fb3bafb.kmb.xz` (45 MB) and `dqi_6f292c66.kmb.xz` (37 MB): the public best and its predecessor. Both taken; hashes match their names. |
| Kaggle notebook `konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051` | Apache-2.0 (stated in the notebook's own text; SPDX line in its code) | run Dec 2 15:04 UTC | The description of the selector rewrite, the credits of the decoder line, a list of what did not work. Text read. |
| Kaggle dataset `tonylica/quantum-ai-32-85306-task-generators`, https://www.kaggle.com/datasets/tonylica/quantum-ai-32-85306-task-generators | Apache-2.0 (API); `notices/RELEASE_NOTICES.txt` credits team ThemBones, Syed Asad Ali, Atakan Aldemir, James Day | Nov 21 00:24 UTC | `dqi/build.py` rebuilds `4b5721411adc` from recovered KMX stages (`decoder/*.kmx.xz`, 77 MB), `selector.py` (the classical selector, 6.6 kB of readable Python), `arithmetic.py` and the D16 product tables. No `.kmb`. Read; not run. Stage instruction and Toffoli counts taken with `xz -dc | wc -l`. |
| Kaggle notebook outputs of the frontier: `ozertuu/google-quantum-ai-vqcc-33-62315-sota-apex` (run Dec 3 02:21 UTC) | Apache-2.0 per Kaggle's notebook footer (not checked by us) | Dec 3 | Only its log was read (fetched by the invsqrt agent): `dqi.kmb` is `3fb3bafb`. The 144 MB `submission.zip` was not downloaded: the DQI bytes are already here. |
| Kaggle dataset `hengck23/hengck23-dqi-59-57` | Apache-2.0 (API) | Oct 29 | `dqi_iter014.kmb` (same SHA-256 as the catalogue's `7a378f475560`, by its `build.json`; not downloaded twice), `HANDOFF_DQI.md`, the author's stage table. |
| Kaggle dataset `mliston/vqcc-milestone-generators-32-30740` | Apache-2.0 (API; LICENSE and NOTICE files in the dataset) | Nov 20 | Matt Liston's DQI compiler (generator of `3c03fa53dd86`). README and CREDITS read; not run. |
| Kaggle notebook `danishlynxthembones/gift-from-thembones-vqcc-31-67924` | Apache-2.0 (stated in its text) | Nov 20 | Team ThemBones' description of their 901-qubit decoder and of "re-roll tickets". Text read (fetched by another agent). |
| Kaggle dataset `adisak/vqcc-dqi-failed-shot-audit-48-salts` | CC0-1.0 (API) | Dec 2 06:38 UTC | Counts only: failed shots of five files of the 900-qubit decoder on 48 salts each with the organizers' verifier (`dqi_file_summary.csv`, `dqi_salt_audit.csv`). Read; used in section 1. |
| Kaggle dataset `codrin18/vqcc-private-circuits` | CC0-1.0 (API) | Dec 1 17:12 UTC | One author's own three circuits; its `dqi.kmb` (`c8d6272154ac`, 512 MB) is **not in the catalogue**. Taken and scored (section 3.1). The description calls it "dqi C16" at 4.273e11. |
| Kaggle dataset `rithvikredrouthu/qcc-milestone-generators` | Apache-2.0 (API; LICENSE file) | Nov 26 | Generators of team Shut up and Calculate's milestone circuits, `dqi/` among them: the 890-qubit decoder `175a61e31f5a` has public source. Only the top README was read. |
| Kaggle dataset `jackvd/dqi-dual-moment-decoder` | **"other"** (API): reference only | updated Dec 3 04:19 UTC | A separate decoder line ("dual moments", BM and mask variants). Source archives only, no `.kmb`; its README claims a "Q897 certified best at 647,834,521,097.69" (37.7×). README read; nothing measured. |
| GitHub `andigu/uncompute` (commit `64b5a13`, Oct 15) | Apache-2.0 (LICENSE file) | Oct 15 | Gu et al.'s BM decoder. No kickmix file: `circuit.ops.xz` is their own format. Cloned to `data/public/_src/github/andigu/uncompute`; not run, nothing to measure. |
| GitHub `jday96314/QuantumAI-archive` (commit `07fabf6`, Nov 9) | Apache-2.0 (LICENSE file) | Nov 9 | James Day's raw continued-fraction decoder as generator source and reports. No `.kmb`. Cloned; not run. |
| Kaggle notebooks, DQI passages read: `alexchilton/33-62-lb-which-circuits-survive-private-salt`, `asteriospanoras/qcc-lb-33-62285-and-how-we-reached-here`, `kadirov0/vqcc-33-40-anatomy-what-each-qubit-is-worth`, `hengck23/dqi-kmb-at-59-56854`, `tonylica/quantum-ai-32-85306-ready` | Apache-2.0 per Kaggle's notebook footer (not checked by us) | Oct 29 to Dec 3 | Board costs per file, salt studies. Asterios Panoras: of the 18 files of the frontier set only the DQI is unchanged since Nov 30, and a failed shot costs "more than a hundred times what the best DQI rewrite saved". hengck23 prices his own file at 0.32 failed shots a draw from its low-weight approximations. |

`data/public/dqi/index.tsv` lists, per kept file: SHA-256 (recomputed here), bytes, author, licence, first
seen, and every source that carried the bytes. 32 files, 20.9 GB, all read-only: 29 are hard links to the
shared-cache copies from the catalogue, one to codrin18's file, two are decompressed from Konrad's `.xz`
files. One credit entry per
file is in `credits/dqi/`, and one per source that is not a circuit (`credits/dqi/src-*.md`).

## 3. All distinct candidates

### 3.1 Downloaded and measured (32 files)

Rung 1 for every row (our verifier, 102,400 shots, default salt). "Cost at 0 failures" is R(0)·Q²·T with
this draw's T: the number a clean draw would give. Sorted by it. The catalogue columns are its curator's
numbers for comparison: every one of our zero-failure costs agrees with the catalogue's to within 1.1 parts
in 100,000 (the Toffoli mean moves with the draw). `c8d6272154ac` is the one file here that the catalogue
does not list (codrin18's dataset, CC0); for it the "catalogue" column holds its author's own figure.

| sha12 | Q | T mean/shot | T static | failed shots (value+phase) | cost e9, this draw | ratio | cost e9 at 0 failures | ratio | catalogue: cost e9 at 0 failures | catalogue: expected cost e9 | author (catalogue) | first seen |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|
| `3fb3bafb43fe` | 900 | 316,114.5 | 318,962 | 1+0 | 306.426 | 79.756 | 305.026 | 80.123 | 305.022 |  | The Loose Goose | 2026-11-30 |
| `6f292c66cf0b` | 900 | 316,116.0 | 318,962 | 0+0 | 305.027 | 80.122 | 305.027 | 80.122 | 305.024 | 305.779 | The Loose Goose | 2026-11-29 |
| `6f78ecdd6360` | 900 | 316,121.0 | 318,962 | 1+0 | 306.433 | 79.755 | 305.032 | 80.121 | 305.034 | 305.786 | goodpjw2008 | 2026-11-23 |
| `dbb2ada3a4da` | 900 | 316,122.1 | 318,961 | 2+0 | 307.626 | 79.445 | 305.033 | 80.121 | 305.030 | 305.785 | Atakan Aldemir | 2026-11-24 |
| `4b5721411adc` | 900 | 316,129.8 | 318,972 | 0+0 | 305.040 | 80.119 | 305.040 | 80.119 | 305.042 | 305.794 | Tony Li (Entangled Team) | 2026-11-21 |
| `47480efbb7b9` | 890 | 327,802.9 | 332,499 | 1+0 | 310.734 | 78.651 | 309.314 | 79.012 | 309.314 | 309.665 | Ertuğrul Özer | 2026-11-21 |
| `175a61e31f5a` | 890 | 327,945.8 | 332,642 | 0+0 | 309.449 | 78.977 | 309.449 | 78.977 | 309.449 | 309.800 | Rithvik Redrouthu | 2026-11-20 |
| `3c03fa53dd86` | 889 | 333,238.1 | 333,684 | 0+0 | 313.736 | 77.898 | 313.736 | 77.898 | 313.736 | 314.037 | Matt Liston | 2026-11-20 |
| `c4cbeafd7b5c` | 901 | 343,806.3 | 373,287 | 0+0 | 332.484 | 73.506 | 332.484 | 73.506 | 332.484 | 332.802 | Almond Labs | 2026-11-20 |
| `2c043a9afc55` | 901 | 343,998.0 | 371,577 | 0+0 | 332.669 | 73.465 | 332.669 | 73.465 | 332.669 | 333.019 | Danish Ali (team ThemBones) | 2026-11-20 |
| `a31716fa3d89` | 890 | 356,981.4 | 359,597 | 0+0 | 336.847 | 72.554 | 336.847 | 72.554 | 336.847 | 337.578 | Syed Asad Ali | 2026-11-20 |
| `db0a845f71b8` | 890 | 365,739.1 | 366,065 | 0+0 | 345.110 | 70.816 | 345.110 | 70.816 | 345.110 | 345.861 | Leo Tang | 2026-11-20 |
| `46446af11865` | 890 | 368,699.7 | 369,570 | 0+0 | 347.904 | 70.248 | 347.904 | 70.248 | 347.904 | 348.660 | Syed Asad Ali | 2026-11-15 |
| `6668c3913104` | 904 | 362,702.2 | 399,518 | 0+0 | 353.097 | 69.215 | 353.097 | 69.215 | 353.097 | 353.299 | デワンシュ | 2026-11-20 |
| `7cbe8ecf6f6e` | 889 | 383,156.3 | 384,003 | 0+0 | 360.733 | 67.749 | 360.733 | 67.749 | 360.733 | 361.448 | Syed Asad Ali | 2026-11-12 |
| `a05922adc1d5` | 892 | 392,014.1 | 392,344 | 0+0 | 371.568 | 65.774 | 371.568 | 65.774 | 371.568 | 371.887 | Areeb Ali | 2026-11-12 |
| `fc3ba81614e1` | 891 | 396,921.5 | 397,194 | 0+0 | 375.376 | 65.107 | 375.376 | 65.107 | 375.376 | 375.699 | Syed Asad Ali | 2026-11-03 |
| `b7ca9bce749d` | 892 | 402,771.9 | 457,906 | 0+0 | 381.765 | 64.017 | 381.765 | 64.017 | 381.765 | 382.020 | Agniv Banerjee | 2026-11-01 |
| `38f0ac173b0f` | 900 | 408,266.2 | 484,418 | 0+0 | 393.945 | 62.038 | 393.945 | 62.038 | 393.945 | 394.397 | Agniv Banerjee | 2026-10-31 |
| `fe98677c61ef` | 888 | 423,978.4 | 486,281 | 0+0 | 398.269 | 61.364 | 398.269 | 61.364 | 398.269 | 398.726 | Ahmed Berat Özer | 2026-10-31 |
| `7a378f475560` | 889 | 433,785.0 | 434,512 | 0+1 | 410.275 | 59.569 | 408.399 | 59.842 | 408.399 |  | Kirill Tymchishin | 2026-10-29 |
| `53d8b2edf251` | 897 | 430,823.0 | 444,667 | 0+2 | 416.454 | 58.685 | 412.943 | 59.184 | 412.943 |  | Agniv Banerjee | 2026-10-29 |
| `c8d6272154ac` | 927 | 417,411.1 | 417,896 | 0+0 | 427.297 | 57.195 | 427.297 | 57.195 | 427.300 |  | codrin18 | 2026-12-01 |
| `ef334fee63f3` | 883 | 467,789.7 | 485,301 | 0+0 | 434.489 | 56.249 | 434.489 | 56.249 | 434.489 |  | Agniv Banerjee | 2026-10-28 |
| `f3d335c3f693` | 877 | 482,542.6 | 500,054 | 0+0 | 442.121 | 55.278 | 442.121 | 55.278 | 442.121 |  | Ahmed Berat Özer | 2026-10-27 |
| `545189b999f4` | 882 | 519,152.2 | 519,157 | 3+2 | 489.926 | 49.884 | 481.104 | 50.799 | 481.104 |  | alex chilton | 2026-10-28 |
| `569863ae0faf` | 883 | 519,152.3 | 519,157 | 2+0 | 486.295 | 50.256 | 482.195 | 50.684 | 482.195 |  | Vladislav Lavrentev | 2026-10-26 |
| `e8083195cec2` | 880 | 905,912.2 | 906,693 | 0+0 | 835.715 | 29.244 | 835.715 | 29.244 | 835.715 |  | Magmucot | 2026-10-26 |
| `05453a3aec72` | 1818 | 583,425.1 | 583,505 | 0+0 | 2,297.098 | 10.639 | 2,297.098 | 10.639 | 2,297.096 |  | alex chilton | 2026-10-28 |
| `76a31222b2a5` | 1797 | 615,160.0 | 615,160 | 0+1 | 2,377.283 | 10.280 | 2,366.415 | 10.328 | 2,366.415 |  | Leo Tang | 2026-10-30 |
| `cb47e4908286` | 3299 | 1,524,173.0 | 1,524,173 | 94+11 | 23,147.277 | 1.056 | 19,760.850 | 1.237 | 19,760.850 | 22,854.465 | hypery11 | 2026-11-13 |
| `23c18fc7bdee` | 1869 | 5,097,377.0 | 5,097,603 | 0+0 | 21,211.534 | 1.152 | 21,211.534 | 1.152 | 21,211.541 |  | Hassan Alghamoudi | 2026-11-24 |

Verdicts:

- **One decoder, five hashes, holds the top.** `3fb3bafb43fe`, `6f292c66cf0b`, `6f78ecdd6360`,
  `dbb2ada3a4da` and `4b5721411adc` are the same 900-qubit decoder: 318,961 to 318,972 static Toffolis,
  316,110 to 316,130 a shot. They differ by at most 20 Toffolis a shot (0.006%) and by which shots
  their hash draws. Rung 3 on two of them: section 1 and below.
- **Second line: the 890-qubit decoder** `175a61e31f5a` (Rithvik Redrouthu) and its edit `47480efbb7b9`:
  10 qubits fewer, 11,800 Toffolis more, 1.4% costlier.
- **Third: `3c03fa53dd86`** (Matt Liston, 889 qubits), 2.9% costlier than the best, with full generator
  source, and the only one of the three with no failed shot in any of our seven draws.
- Then team ThemBones' 901-qubit file and its rewrites (9.0% costlier), Syed Asad Ali's D70 (10.4%), and
  the older lines.
- Files that failed shots on our default draw: `3fb3bafb43fe` 1, `6f78ecdd6360` 1, `dbb2ada3a4da` 2,
  `47480efbb7b9` 1, `7a378f475560` 1 (phase), `53d8b2edf251` 2 (phase), `545189b999f4` 5,
  `569863ae0faf` 2, `76a31222b2a5` 1 (phase), `cb47e4908286` 105. A zero on one draw proves little:
  `4b5721411adc` shows 0 here and 20 in 2,048,000.

Rung 3 on the leading lines (the 900-qubit decoder twice: the public best and its base):

| sha12 | ledger id | salt | official: failed shots | official: T per shot | official: cost | ratio | our verifier, same salt: failed |
|---|---|---|---:|---:|---:|---:|---:|
| `3fb3bafb43fe` | `20261202-231823-f6b9` | `acf9018f` | 0 value, 0 phase | 316,110.98 | 305,022,113,185 | 80.124 | 1 |
| `3fb3bafb43fe` | `20261202-231823-f6b9` | `7bbed86e` | 1 value, 0 phase | 316,112.89 | 306,424,821,381 | 79.757 | 2 |
| `3fb3bafb43fe` | `20261202-231823-f6b9` | `3c8127ae` | 1 value, 0 phase | 316,109.02 | 306,421,073,594 | 79.758 | 1 |
| `4b5721411adc` | `20261202-234653-4033` | `6e3c12b5` | 1 value, 0 phase | 316,134.39 | 306,445,669,797 | 79.751 | 1 |
| `4b5721411adc` | `20261202-234653-4033` | `9232c1b9` | 1 value, 0 phase | 316,129.60 | 306,441,026,078 | 79.753 | 0 |
| `4b5721411adc` | `20261202-234653-4033` | `bb905f3d` | 1 value, 0 phase | 316,130.43 | 306,441,831,417 | 79.752 | 0 |
| `175a61e31f5a` | `20261202-235029-12b2` | `3b3cf69f` | 1 value, 0 phase | 327,945.77 | 310,869,972,967 | 78.616 | 0 |
| `175a61e31f5a` | `20261202-235029-12b2` | `c39b815f` | 0 value, 0 phase | 327,945.81 | 309,448,820,380 | 78.977 | 0 |
| `175a61e31f5a` | `20261202-235029-12b2` | `588a1a9d` | 0 value, 0 phase | 327,945.76 | 309,448,771,716 | 78.977 | 1 |
| `3c03fa53dd86` | `20261202-235627-fe58` | `1f6a0956` | 0 value, 0 phase | 333,237.88 | 313,736,185,715 | 77.898 | 0 |
| `3c03fa53dd86` | `20261202-235627-fe58` | `23bb4454` | 0 value, 0 phase | 333,238.03 | 313,736,331,120 | 77.898 | 0 |
| `3c03fa53dd86` | `20261202-235627-fe58` | `a0c3009b` | 0 value, 0 phase | 333,238.12 | 313,736,411,182 | 77.898 | 0 |

What a draw is expected to cost, per line (failed shots per 102,400-shot draw from every draw we have, both
verifiers; expected cost = cost at zero failures × the mean of R(k)/R(0) over a Poisson number of failures):

| Line | Cost at 0 failures | Failed shots per draw | Expected cost | Expected ratio |
|---|---:|---|---:|---:|
| 900 qubits, `3fb3bafb43fe` / `4b5721411adc` | 305.02e9 | 0.89 ± 0.13 (48 failed shots in 54 draws' worth of shots); 0.69 with the two public samples | 305.9e9 to 306.2e9 | 79.8 to 79.9 |
| 890 qubits, `175a61e31f5a` | 309.45e9 | 0.29 ± 0.20 (2 failed shots in 7 draws; the catalogue's sweep implies 0.25) | 309.8e9 | 78.9 |
| 889 qubits, `3c03fa53dd86` | 313.74e9 | 0 in 7 draws (the catalogue's sweep implies 0.2) | 313.7e9 to 314.0e9 | 77.8 to 77.9 |

The order does not change, but the 900-qubit line's lead over the 890-qubit line is 1.2% to 1.3% in
expectation, not the 1.45% of the zero-failure costs.

### 3.2 Not downloaded: catalogue numbers only (135 files)

Near-duplicates of the rows above (single-gate edits, re-rolls, republications) and older points. From the
manifest alone; T is derived as cost / (R(0)·Q²). Not measured by us.

| sha12 | Q | T (cost / R(0) Q^2) | cost e9 at 0 failures | ratio | expected cost e9 | author | first seen |
|---|---:|---:|---:|---:|---:|---|---|
| `bdf9ad29dc76` | 900 | 316,114 | 305.02 | 80.12 |  | 奶龙 | 2026-11-30 |
| `3bfc0146d522` | 900 | 316,117 | 305.03 | 80.12 |  | goodpjw2008 | 2026-11-30 |
| `6faebf1cc1f0` | 900 | 316,122 | 305.03 | 80.12 | 305.78 | Arsen Zakaryan | 2026-11-24 |
| `bb9223cf385f` | 900 | 316,122 | 305.03 | 80.12 | 305.79 | Ruijie Zhao666 | 2026-11-25 |
| `862ae48ffffb` | 900 | 316,123 | 305.03 | 80.12 | 305.79 | Ertuğrul Özer | 2026-11-23 |
| `b183c793b6b7` | 900 | 316,124 | 305.03 | 80.12 | 305.82 | LogicLab | 2026-11-25 |
| `ab262a18e845` | 900 | 316,126 | 305.04 | 80.12 | 305.79 | ThomasG | 2026-11-24 |
| `141f02ac6963` | 900 | 316,129 | 305.04 | 80.12 | 305.79 | Ertuğrul Özer | 2026-11-22 |
| `1e6787a01440` | 900 | 316,131 | 305.04 | 80.12 | 305.79 | Дворкин Евгений Владимирович | 2026-11-22 |
| `5291b30cf5a5` | 890 | 327,946 | 309.45 | 78.98 | 309.80 | Leo Tang | 2026-11-21 |
| `0f3c9eb9c091` | 901 | 343,847 | 332.52 | 73.50 | 332.87 | Ertuğrul Özer | 2026-11-20 |
| `f0dd99b6dec4` | 901 | 343,924 | 332.60 | 73.48 | 332.95 | Almond Labs | 2026-11-20 |
| `8e0837e5705f` | 901 | 343,965 | 332.64 | 73.47 | 332.99 | Almond Labs | 2026-11-20 |
| `b522dd0374bb` | 901 | 343,990 | 332.66 | 73.47 | 333.01 | SUDHA | 2026-11-20 |
| `a2eac7210e7f` | 901 | 343,991 | 332.66 | 73.47 | 333.01 | cosmorin | 2026-11-21 |
| `3379bc6e1f24` | 901 | 343,991 | 332.66 | 73.47 | 333.01 | SUDHA | 2026-11-20 |
| `7056dfd8b813` | 901 | 343,996 | 332.67 | 73.47 |  | Hassan Alghamoudi | 2026-11-22 |
| `2300f86c2455` | 901 | 343,998 | 332.67 | 73.46 | 333.02 | Danish Ali | 2026-11-20 |
| `859ff092df1a` | 901 | 343,998 | 332.67 | 73.46 | 333.02 | Danish Ali | 2026-11-20 |
| `24b8f30322e6` | 901 | 343,998 | 332.67 | 73.46 | 333.02 | Danish Ali | 2026-11-20 |
| `d5fa33525e4f` | 901 | 343,998 | 332.67 | 73.46 | 333.02 | Oleg Sher | 2026-11-20 |
| `fc2564c61931` | 890 | 356,677 | 336.56 | 72.62 | 337.29 | Leo Tang | 2026-11-21 |
| `3b7b45090f7d` | 890 | 356,678 | 336.56 | 72.62 |  | Leo Tang | 2026-11-23 |
| `1abd01dedaea` | 890 | 359,302 | 339.04 | 72.09 | 339.57 | Diana | 2026-11-20 |
| `4426ca10776f` | 890 | 360,290 | 339.97 | 71.89 | 340.51 | Diana | 2026-11-20 |
| `8a675efa5b06` | 890 | 365,739 | 345.11 | 70.82 | 345.86 | ThomasG | 2026-11-20 |
| `f21864fada62` | 890 | 365,743 | 345.11 | 70.82 | 345.86 | Leo Tang | 2026-11-20 |
| `edcf0e622ae1` | 890 | 365,745 | 345.12 | 70.82 | 345.87 | ThomasG | 2026-11-20 |
| `f6b555a64f59` | 890 | 365,748 | 345.12 | 70.81 | 345.87 | manwithacat | 2026-11-19 |
| `f56b04c71389` | 890 | 365,848 | 345.21 | 70.80 | 345.96 | goodpjw2008 | 2026-11-19 |
| `4471b4933c18` | 890 | 365,872 | 345.24 | 70.79 | 345.99 | Leo Tang | 2026-11-19 |
| `08db3cb2c19f` | 890 | 365,876 | 345.24 | 70.79 | 345.99 | techtech69 | 2026-11-20 |
| `e208d3507475` | 890 | 365,890 | 345.25 | 70.79 | 346.00 | Ertuğrul Özer | 2026-11-18 |
| `e39b1396fbdf` | 890 | 365,893 | 345.26 | 70.79 | 346.01 | 暗黑AGI | 2026-11-19 |
| `84829f517516` | 890 | 365,893 | 345.26 | 70.79 | 346.01 | 暗黑AGI | 2026-11-19 |
| `15a4b7403356` | 890 | 365,894 | 345.26 | 70.79 | 346.01 | Ertuğrul Özer | 2026-11-18 |
| `40294f00f1f3` | 890 | 366,725 | 346.04 | 70.63 | 346.79 | Balram Srinivasan | 2026-11-18 |
| `35fa5ef9a2bf` | 890 | 367,005 | 346.31 | 70.57 | 347.06 | manwithacat (Hedge Wizardry HW-30) | 2026-11-18 |
| `8a1bda6467ea` | 890 | 367,106 | 346.40 | 70.55 | 347.15 | Atakan Aldemir | 2026-11-18 |
| `5f901c556caf` | 890 | 367,110 | 346.40 | 70.55 | 347.16 | tiraJoon | 2026-11-17 |
| `bb9bf415cbdd` | 890 | 367,113 | 346.41 | 70.55 | 347.16 | Дворкин Евгений Владимирович | 2026-11-17 |
| `575b043f4fee` | 890 | 367,116 | 346.41 | 70.55 | 347.16 | GrantPrater | 2026-11-17 |
| `61c8348d6e85` | 890 | 367,120 | 346.41 | 70.55 | 347.17 | GrantPrater | 2026-11-17 |
| `2683225b3de4` | 890 | 367,194 | 346.48 | 70.54 | 347.24 | VUMANIAcom | 2026-11-17 |
| `957d67334541` | 890 | 367,376 | 346.65 | 70.50 | 347.41 | manwithacat (Hedge Wizardry HW-29) | 2026-11-17 |
| `26dc32adcbf4` | 890 | 367,466 | 346.74 | 70.48 | 347.49 | ThomasG | 2026-11-19 |
| `f0e646c7d2ea` | 890 | 367,478 | 346.75 | 70.48 | 347.50 | ThomasG | 2026-11-17 |
| `66b4f18b8527` | 890 | 367,878 | 347.13 | 70.40 | 347.88 | Balram Srinivasan | 2026-11-16 |
| `00ac37d4ae4e` | 890 | 368,121 | 347.36 | 70.36 | 348.11 | alex chilton | 2026-11-16 |
| `ccc2ab84ed71` | 890 | 368,139 | 347.38 | 70.35 | 348.13 | Hayato Hikawa | 2026-11-16 |
| `4b350932b039` | 890 | 368,548 | 347.76 | 70.28 | 348.52 | Hayato Hikawa | 2026-11-15 |
| `9a48dbf4aa79` | 905 | 362,794 | 353.97 | 69.04 | 354.17 | デワンシュ | 2026-11-20 |
| `821bf8d157c0` | 889 | 382,600 | 360.21 | 67.85 | 360.95 | Areeb Ali | 2026-11-13 |
| `cc0d7d25db72` | 889 | 382,946 | 360.54 | 67.79 | 361.24 | Ali Haydar Özdağ | 2026-11-13 |
| `64d0c2f9e0d6` | 892 | 392,014 | 371.57 | 65.77 |  | Pablo Diego Pereira | 2026-11-14 |
| `4c81b7263c0b` | 892 | 392,016 | 371.57 | 65.77 | 371.89 | maoxin123 | 2026-11-12 |
| `8eccde65e8b7` | 892 | 393,957 | 373.41 | 65.45 | 373.73 | Areeb Ali | 2026-11-12 |
| `eae396baf0fa` | 892 | 394,089 | 373.53 | 65.43 | 373.86 | Atakan Aldemir | 2026-11-11 |
| `245527f68413` | 892 | 394,117 | 373.56 | 65.42 | 373.88 | Asterios Panoras | 2026-11-11 |
| `bb4287e77eb6` | 892 | 394,165 | 373.61 | 65.41 | 373.93 | Atakan Aldemir | 2026-11-11 |
| `cd71c4822aa0` | 892 | 394,416 | 373.84 | 65.37 | 374.17 | team i want to run gemma 9b | 2026-11-10 |
| `9fcda0c1aeb3` | 892 | 395,303 | 374.69 | 65.23 | 375.51 | Kirill Tymchishin | 2026-11-10 |
| `368d2d1cd0c5` | 892 | 395,304 | 374.69 | 65.23 | 375.51 | Mizero Lucky Gall | 2026-11-10 |
| `e9f54be304cb` | 892 | 395,305 | 374.69 | 65.23 | 375.10 | Atakan Aldemir | 2026-11-09 |
| `4e9b50b1ee34` | 892 | 395,308 | 374.69 | 65.23 | 375.01 | Rishabh Bafna | 2026-11-09 |
| `2c94a1d57125` | 892 | 395,332 | 374.71 | 65.22 | 375.04 | Syed Asad Ali | 2026-11-07 |
| `d3dfc181bedd` | 892 | 395,345 | 374.73 | 65.22 | 375.05 | Henri Tonnang | 2026-11-20 |
| `b71b21ca52e9` | 892 | 395,354 | 374.73 | 65.22 | 375.06 | Isabe11aM00re | 2026-11-08 |
| `f277b054af21` | 892 | 395,355 | 374.73 | 65.22 | 375.06 | Дворкин Евгений Владимирович | 2026-11-08 |
| `4432ec5fd63d` | 892 | 395,356 | 374.74 | 65.22 | 375.06 | prvsiyan | 2026-11-07 |
| `337cb0497b4d` | 892 | 395,359 | 374.74 | 65.22 | 375.06 | Kirill Tymchishin | 2026-11-07 |
| `2e4edf89e972` | 892 | 395,371 | 374.75 | 65.22 | 375.07 | yoyobar | 2026-11-07 |
| `77bace9de69c` | 892 | 395,373 | 374.75 | 65.22 | 375.07 | Ahmed Berat Özer | 2026-11-06 |
| `8b2ae981ca47` | 892 | 395,373 | 374.75 | 65.22 | 375.07 | Apih Pih | 2026-11-08 |
| `8c0a9fd35228` | 892 | 395,375 | 374.75 | 65.21 | 375.08 | AI OKAJIMA | 2026-11-07 |
| `7b6cbb92a797` | 892 | 395,377 | 374.76 | 65.21 | 375.08 | Atakan Aldemir | 2026-11-06 |
| `df65bd5bcf3e` | 892 | 395,389 | 374.77 | 65.21 | 375.09 | prvsiyan | 2026-11-06 |
| `b4bbf86d504e` | 892 | 395,390 | 374.77 | 65.21 | 375.09 | MAIDANG | 2026-11-06 |
| `768495b4ce0f` | 892 | 395,393 | 374.77 | 65.21 | 375.09 | yoyobar | 2026-11-06 |
| `1ab3ac53d442` | 892 | 395,394 | 374.77 | 65.21 | 375.09 | Andrew Oscar | 2026-11-05 |
| `3ec03d5d3ae3` | 892 | 395,507 | 374.88 | 65.19 | 375.17 | Syed Asad Ali | 2026-11-07 |
| `b99bf23306f6` | 891 | 396,862 | 375.32 | 65.12 | 375.64 | milos | 2026-11-05 |
| `1c43b7ff2fcf` | 891 | 396,877 | 375.33 | 65.11 | 375.66 | Leo Tang | 2026-11-05 |
| `fd0ef09efd45` | 891 | 396,905 | 375.36 | 65.11 | 375.68 | Akmal Xodarev (Busya PRIME) | 2026-11-04 |
| `e87b2de64313` | 891 | 396,917 | 375.37 | 65.11 | 375.70 | yoyobar | 2026-11-05 |
| `993c70386a3d` | 891 | 396,918 | 375.37 | 65.11 | 375.70 | yoyobar | 2026-11-04 |
| `2e7207b0fab0` | 891 | 396,919 | 375.37 | 65.11 | 375.70 | yoyobar | 2026-11-04 |
| `748b01a7a076` | 891 | 396,919 | 375.37 | 65.11 | 375.70 | alex chilton | 2026-11-04 |
| `06aa8ca20509` | 891 | 396,920 | 375.38 | 65.11 | 375.70 | yoyobar | 2026-11-03 |
| `e01b8f31af20` | 892 | 398,135 | 377.37 | 64.76 | 377.62 | yoyobar | 2026-11-03 |
| `3f7de9dd74dc` | 892 | 398,136 | 377.37 | 64.76 | 377.62 | yoyobar | 2026-11-03 |
| `148bc9bcc77d` | 892 | 398,137 | 377.37 | 64.76 | 377.62 | yoyobar | 2026-11-02 |
| `e3928244a1c1` | 892 | 398,139 | 377.37 | 64.76 | 377.63 | yoyobar | 2026-11-02 |
| `039ee66076c8` | 892 | 399,921 | 379.06 | 64.47 | 379.32 | Dmitrii Gluzdov | 2026-11-05 |
| `632b82b49ef7` | 892 | 399,933 | 379.07 | 64.47 | 379.33 | Dmitrii Gluzdov | 2026-11-04 |
| `7dad5edefdb3` | 892 | 399,954 | 379.09 | 64.47 | 379.35 | Dmitrii Gluzdov | 2026-11-03 |
| `8f09eca78433` | 892 | 399,969 | 379.11 | 64.47 | 379.36 | yoyobar | 2026-11-02 |
| `92750bd64525` | 892 | 399,970 | 379.11 | 64.47 | 379.36 | Akmal Xodarev (Busya PRIME) | 2026-11-02 |
| `47b0a12663a6` | 892 | 399,970 | 379.11 | 64.47 | 379.36 | Dmitrii Gluzdov | 2026-11-02 |
| `54d512bfcdac` | 892 | 399,976 | 379.11 | 64.46 | 379.37 | Emmanuel Mireku Mensah | 2026-11-02 |
| `3779a3431e9c` | 892 | 400,147 | 379.28 | 64.44 | 379.53 | Akmal Xodarev (Busya PRIME) | 2026-11-01 |
| `0cb57ff233f1` | 892 | 400,423 | 379.54 | 64.39 | 379.79 | Atakan Aldemir | 2026-11-05 |
| `c3824a84884b` | 892 | 402,057 | 381.09 | 64.13 | 381.34 | Dmitrii Gluzdov | 2026-11-01 |
| `bc1c1fea7233` | 892 | 403,169 | 382.14 | 63.95 |  | Ahmed Berat Özer | 2026-11-01 |
| `6d58bd6d0232` | 892 | 403,630 | 382.58 | 63.88 | 382.83 | yoyobar | 2026-11-01 |
| `a198cfde896d` | 892 | 404,613 | 383.51 | 63.73 |  | Dmitrii Gluzdov | 2026-11-01 |
| `bdee18489fac` | 892 | 404,655 | 383.55 | 63.72 | 383.81 | Agniv Banerjee | 2026-11-01 |
| `fb2da4f299c4` | 893 | 407,444 | 387.06 | 63.14 | 387.32 | Ali Haydar Özdağ | 2026-10-31 |
| `7dcb493e9de4` | 898 | 405,412 | 389.45 | 62.75 |  | Agniv Banerjee | 2026-11-01 |
| `909410f50a54` | 900 | 407,690 | 393.39 | 62.13 | 393.84 | Ahmed Berat Özer | 2026-10-31 |
| `e20e6abea7e2` | 888 | 424,108 | 398.39 | 61.35 | 398.85 | yoyobar | 2026-10-31 |
| `25db915d86ab` | 888 | 424,165 | 398.44 | 61.34 | 398.90 | yoyobar | 2026-10-31 |
| `32e30c088759` | 888 | 424,694 | 398.94 | 61.26 |  | Dmitrii Gluzdov | 2026-10-31 |
| `af180f734f78` | 889 | 424,128 | 399.31 | 61.20 | 399.77 | Agniv Banerjee | 2026-10-30 |
| `5faba4591853` | 888 | 427,936 | 401.99 | 60.80 | 402.29 | manwithacat | 2026-10-30 |
| `73e1b187b288` | 889 | 427,475 | 402.46 | 60.73 | 402.73 | yoyobar | 2026-10-30 |
| `a7bb40527a31` | 888 | 428,861 | 402.86 | 60.67 |  | Dmitrii Gluzdov | 2026-10-30 |
| `3d0aecffedb1` | 891 | 426,106 | 402.98 | 60.65 |  | Atakan Aldemir | 2026-10-31 |
| `b0f2c0e84672` | 891 | 426,176 | 403.04 | 60.64 |  | Atakan Aldemir | 2026-10-31 |
| `2ed7ccf189f1` | 888 | 429,377 | 403.34 | 60.59 |  | manwithacat | 2026-10-30 |
| `40fa4ebf25b2` | 888 | 430,837 | 404.71 | 60.39 |  | manwithacat | 2026-10-30 |
| `7f3d64c1b4aa` | 889 | 430,413 | 405.22 | 60.31 |  | manwithacat | 2026-10-30 |
| `6349d2bc82eb` | 889 | 437,948 | 412.32 | 59.27 |  | Agniv Banerjee | 2026-10-29 |
| `736f30558507` | 888 | 438,992 | 412.37 | 59.27 |  | Atakan Aldemir | 2026-10-29 |
| `de2d17dc7760` | 895 | 432,439 | 412.65 | 59.23 |  | Mudit Chaturvedi | 2026-10-29 |
| `0ff3257b1f11` | 896 | 431,868 | 413.02 | 59.17 |  | Atakan Aldemir | 2026-10-29 |
| `e697b81835b7` | 889 | 439,739 | 414.00 | 59.03 |  | Atakan Aldemir | 2026-10-28 |
| `4ee7a17b4cbc` | 889 | 440,564 | 414.78 | 58.92 |  | Heliosli | 2026-10-28 |
| `b3354f60e459` | 897 | 440,633 | 422.35 | 57.87 |  | Agniv Banerjee | 2026-10-28 |
| `80897db7042f` | 883 | 468,082 | 434.76 | 56.21 |  | Zongao Bian | 2026-10-28 |
| `7beea291a5de` | 889 | 474,308 | 446.55 | 54.73 |  | Kozykorpesh | 2026-10-27 |
| `3e85ec180d0f` | 889 | 478,367 | 450.37 | 54.27 |  | Zongao Bian | 2026-10-27 |
| `0161fd2a6e50` | 889 | 480,214 | 452.11 | 54.06 |  | Michael Rustad | 2026-10-27 |
| `26369ae8dfaa` | 883 | 536,798 | 498.58 | 49.02 |  | Or4k2! | 2026-10-27 |
| `835414f51eff` | 881 | 964,394 | 891.69 | 27.41 |  | Magmucot | 2026-10-26 |

Also not downloaded: jackvd's Q897 / Q899 / Q902 / Q907 circuits (no `.kmb` published, licence "other",
author's cost 647.8e9); Gu et al.'s and James Day's original circuits (no kickmix file in their
repositories).

## 4. The frontier over time

Cost at zero failures, from the catalogue manifest (`docs/dqi/tools/manifest_frontier.py` prints every
record-setting row). **m** marks the points we downloaded and re-measured at rung 1: all agree.

| Date (UTC) | sha12 | Q | T | cost e9 | ratio | Author | What changed |
|---|---|---:|---:|---:|---:|---|---|
| Oct 22 | (reference) | 1,893 | 5,725,108 | 24,439 | 1.00 | organizers | synchronized EEA, per-position Forney inverse |
| Oct 26 | `569863ae0faf` **m** | 883 | 519,152 | 482.2 | 50.7 | Vladislav Lavrentev | first catalogue point, "Bezout-Schur", in place in the syndrome bank |
| Oct 27 | `f3d335c3f693` **m** | 877 | 482,543 | 442.1 | 55.3 | Ahmed Berat Özer | the narrowest public decoder |
| Oct 28 | `4ee7a17b4cbc` | 889 | 440,563 | 414.8 | 58.9 | Heliosli | SomeJoint's 897-qubit fused decoder narrowed to 889 |
| Oct 29 | `53d8b2edf251` **m** | 897 | 430,823 | 412.9 | 59.2 | SomeJoint (Agniv Banerjee) | convert and unconvert rebuilt with aligned routing |
| Oct 29 | `7a378f475560` **m** | 889 | 433,785 | 408.4 | 59.8 | hengck23 (shipped by Kirill Tymchishin) | projective extraction, rolling continuants |
| Oct 30 | `2ed7ccf189f1` | 888 | 429,376 | 403.3 | 60.6 | manwithacat | 888 qubits, dropped pole guards priced |
| Oct 31 | `fe98677c61ef` **m** | 888 | 423,978 | 398.3 | 61.4 | Ahmed Berat Özer on yoyobar | 130 exact history caches |
| Oct 31 | `38f0ac173b0f` **m** | 900 | 408,266 | 393.9 | 62.0 | SomeJoint | first trade of qubits for Toffolis: +11 Q, −15.9k T ("narrow return") |
| Oct 31 | `fb2da4f299c4` | 893 | 407,443 | 387.1 | 63.1 | Ali Haydar Özdağ | the same at 893 qubits |
| Nov 1 | `b7ca9bce749d` **m** | 892 | 402,772 | 381.8 | 64.0 | SomeJoint | q26: coefficient return in the reverse extraction, flag carry |
| Nov 2 | `e3928244a1c1` | 892 | 398,138 | 377.4 | 64.8 | yoyobar | rewrites, approximate rare branches |
| Nov 3 | `fc3ba81614e1` **m** | 891 | 396,921 | 375.4 | 65.1 | Syed Asad Ali | retained-head chain, block-Wronskian prefix jump, measured pole flags |
| Nov 5 to 12 | fourteen record-setting files | 892 | 395,400 to 393,956 | 374.8 to 373.4 | 65.2 to 65.5 | many | product reuse, retained products, readout replacements: 0.4% in a week |
| Nov 12 | `a05922adc1d5` **m** | 892 | 392,014 | 371.6 | 65.8 | maoxin123, Areeb Ali | the 392k decoder |
| Nov 12 | `7cbe8ecf6f6e` **m** | 889 | 383,156 | 360.7 | 67.7 | Syed Asad Ali | his own from-scratch fixed-schedule decoder (v12), with generator source |
| Nov 15 | `46446af11865` **m** | 890 | 368,700 | 347.9 | 70.2 | Syed Asad Ali | v13: one qubit more, 3.6% fewer Toffolis |
| Nov 15 to 20 | eighteen record-setting files | 890 | 367,877 to 365,738 | 347.1 to 345.1 | 70.4 to 70.8 | Balram Srinivasan, GrantPrater, boristown, Ertuğrul Özer, Koushik Rudra, goodpjw2008, manwithacat, Leo Tang | patches on v13: GF(2²⁴) closings, converter, measure-outs, a 19-Toffoli GF(2⁶) inverse; last is `db0a845f71b8` **m** |
| Nov 20 14:05 | `2c043a9afc55` **m** | 901 | 343,998 | 332.7 | 73.5 | team ThemBones (Danish Ali) | a rebuilt decoder: cached inverses, direct-product kernels, CRT closing; +11 Q |
| Nov 20 22:34 | `a31716fa3d89` **m** | 890 | 356,981 | 336.8 | 72.6 | Syed Asad Ali | D70 lane B (not a record: the best with complete generator source) |
| Nov 20 23:53 | `3c03fa53dd86` **m** | 889 | 333,238 | 313.7 | 77.9 | Matt Liston | his own compiler on Syed's v12 source |
| Nov 20 23:59 | `175a61e31f5a` **m** | 890 | 327,946 | 309.4 | 79.0 | Rithvik Redrouthu | the 890-qubit decoder with "outer" and "finish" stages |
| Nov 21 00:00 | `4b5721411adc` **m** | 900 | 316,130 | 305.04 | 80.12 | Tony Li (Entangled Team) | the compact 900-qubit decoder: the milestone-prize night |
| Nov 23 | `6f78ecdd6360` **m** | 900 | 316,121 | 305.03 | 80.12 | goodpjw2008 | zero-test cuts, −10 static Toffolis |
| Nov 24 | `dbb2ada3a4da` **m** | 900 | 316,122 | 305.03 | 80.12 | Atakan Aldemir | −1 static Toffoli |
| Nov 29 | `6f292c66cf0b` **m** | 900 | 316,116 | 305.03 | 80.12 | Konrad | selector by additive FFT, three more anchors |
| Nov 30 | `3fb3bafb43fe` **m** | 900 | 316,111 | 305.02 | 80.12 | Konrad | six anchors: −3 Toffolis a shot |
| Dec 1 to 3 | none | | | | | | no new DQI file; frontier notebooks ship `3fb3bafb43fe` |

Reading: from 482.2e9 on Oct 26 to 345.1e9 on Nov 20 05:02 (−28% in 25 days, most of it by new decoders
from SomeJoint and Syed Asad Ali, the rest by patches); then to 305.04e9 in the next 19 hours (−11.6%:
ThemBones, Liston, Redrouthu and Tony Li published around the milestone deadline); and **0.006% in the
twelve days since** (305.042e9 to 305.022e9 at zero failures, one seventieth of the cost of one failed
shot). Every step since Nov 21 is a patch on Tony Li's netlist.

## 5. The best circuit taken apart

`3fb3bafb43fe`. The file carries no region marks, the catalogue has no stage labels for it ("no-reference"),
and no public stage table exists. So the cut below is ours, from the **phases** tables
(`runs/dqi/public/3fb3bafb43fe/phases/`, 2,048 shots of our draw, Toffoli total checked against kickmix's
counters: 316,111.81 a shot). Boundaries sit at seams where all workspace is back at zero or the texture
changes. Phase names for B to G and K to O are **our reading**, by the order of the stages, by their mirror
symmetry and by their Toffoli totals against the tagged ThemBones file `2c043a9afc55` this decoder
descends from (section 6). They are not the author's labels. The three top-level blocks (forward, scan,
reverse) are certain.

### 5.1 Phases

| | Phase | Instructions (from, to) | Toffolis as written | Toffolis per shot | Share | Peak live | What it does |
|---|---|---|---:|---:|---:|---:|---|
| A | classical selector | 0 to 82.24M | 0 | 0 | | 840 | 60.7M classical bit operations on the record: reads the E bits (229,573 conditions on them), computes 4,025 residual masks, picks gauges (5.4) |
| B | entry block | 82.24M to 82.44M | 1,340 | 1,339.5 | 0.4% | 900 | products of syndrome-wide parities: each Toffoli follows tens to hundreds of CX that fan syndrome qubits into two wires, and the results are measured away by HMR; 496 conditions on record bits; ends with all workspace at zero. What it computes: not identified. **Every traced failure starts here** (section 1) |
| C | initial linear map | 82.44M to 82.72M | 0 | 0 | | 840 | 279,254 CX on the syndrome bank, no workspace (ThemBones' "initial": 249,422 CX) |
| D | extract, prefix | 82.72M to 83.93M | 2,058 | 2,058.0 | 0.7% | 900 | a CX-dominated stretch at 50 Toffolis per 40,000 instructions with all 900 qubits live (ThemBones' "dqb_prefix5": 2,728) |
| E | extract, body | 83.93M to 91.97M | 51,186 | 51,108.0 | 16.2% | 900 | syndromes to continued-fraction terms, in the quadratic extension |
| F | synthesis | 91.97M to 93.45M | 33,094 | 33,093.5 | 10.5% | 900 | the densest block: 8,000 Toffolis per 250,000 instructions, almost no CZ and few measurements |
| G | convert | 93.45M to 98.47M | 39,188 | 39,176.5 | 12.4% | 900 | to the form the scan needs (locator and amplitude polynomial); holds two of the four "D16" product sites (5.5) |
| H | classical, scan setup | 98.47M to 99.67M | 0 | 0 | | 890 | 1.2M classical bit operations |
| I | **scan** | 99.67M to 104.70M | 44,275 | 44,187.5 | 14.0% | 900 | 4,025 positions, 11 Toffolis each (5.2) |
| K | unconvert | 104.70M to 113.19M | 42,349 | 42,306.8 | 13.4% | 900 | reverse of G. Begins with one more scan-type position (10 CCX + 1 CCZ at 104.715M, run in 80.9% of shots): the special root that carries the gauge, "root 1330" in Tony Li's stage list. Holds the other two D16 sites |
| L | unsynthesis | 113.19M to 115.70M | 41,242 | 39,997.1 | 12.7% | 900 | reverse of F; 1,245 Toffolis a shot skipped under classical conditions |
| M | unextract, body | 115.70M to 130.05M | 59,920 | 58,540.0 | 18.5% | 900 | reverse of E; 1,380 a shot skipped under classical conditions |
| N | unextract, prefix | 130.05M to 131.31M | 2,058 | 2,058.0 | 0.7% | 900 | mirror of D, the same 2,058 |
| O | exit block | 131.31M to 131.89M | 2,252 | 2,247.0 | 0.7% | 900 | mirror of B |
| P | final linear map | 131.89M to 132.05M | 0 | 0 | | 840 | 155,456 CX, mirror of C |
| | **forward (B to G)** | | 126,866 | 126,775.5 | **40.1%** | | |
| | **scan (I)** | | 44,275 | 44,187.5 | **14.0%** | | |
| | **reverse (K to O)** | | 147,821 | 145,148.8 | **45.9%** | | |
| | total | 132,046,043 | 318,962 | 316,111.8 | | 900 | |

(`docs/dqi/tools/stage_texture.py` with the ranges above; the same table with gate and measurement counts
per phase is its output.)

Checks on the cut:

- Tony Li's own stage list (`dqi/stages.json`, counted from his KMX stage files) has 171,141 static
  Toffolis up to the end of his stage `field_2_to_root_1330_phase`. Our B to I is 126,866 + 44,275 =
  171,141: his "root-1330 phase" boundary is exactly the end of our scan. All ten gate rewrites of
  `3fb3bafb43fe` therefore sit in the reverse pass (318,972 − 318,962).
- The seams are real: live qubits fall to 840 at the ends of B, C, D, F, K, L and at the very end.
- D and N are the same 2,058 Toffolis; B and O differ (1,340 against 2,252).

What the instruction mix says:

- 68% of the instructions are classical (bit stores, bit inverts, condition pushes and pops), 29% are CX,
  0.24% are Toffoli-like (311,850 CCX, 396 CCX_IF, 5,127 CCZ, 1,589 CCZ_IF; **no CSWAP**: every swap in
  this file is a free `SWAP` or a classically controlled `SWAP_IF`). 80,632 HMR and 40,741 R.
- 51,028 Toffolis sit under a classical condition (44,275 of them the scan's) and run 48,177.8 times a
  shot: the as-written count overstates the cost by 2,850.
- Whole stretches run **inside the 840 syndrome qubits with no workspace at all**: 9,037 Toffolis in E
  (84.50M to 85.32M) and 8,931 in M (128.57M to 129.38M) with live qubits at exactly 840. Products are
  accumulated straight into bank qubits (a CX-conjugated CCX per rank-one term, as in Tony Li's
  `arithmetic.py`), so they need no ancilla and no uncompute.
- The public files permute qubit numbers: register `S0` is q214, q150, q50, ... and data moves by free
  swaps, so "word i" has no fixed place. Any reading by qubit number is meaningless; ours goes by
  texture and counts.

### 5.2 The scan, per position (certain: read off the instructions)

`gen_dqi_dump data/public/dqi/3fb3bafb43fe.kmb 100200000 600 --quantum` shows one position:

1. Classical: twelve mask bits for this position are assembled from the position's record word and the
   gauge bits (72 conditions on record bits per position, 290,199 in all), and a pivot bit is chosen.
2. Under those bits, a conditional swap brings one qubit of a 12-qubit amplitude word to a pivot wire and
   `CX_IF`s add the other masked qubits: the pivot now holds the bit mask · C(x_j). No Toffoli.
3. A second 12-qubit word holds the locator value Λ(x_j). An X-conjugated chain of **10 CCX** computes
   "all twelve bits are zero" on 10 fresh qubits, and **1 CCZ** between the chain's end, the last bit and
   the pivot applies the phase (−1)^([Λ(x_j) = 0] · mask·C(x_j)).
4. The chain is erased by 10 `HMR`, each with a `CZ_IF` fix-up, and 7 `R`; the conditional CXs are undone.
5. About 100 CX step both words to the next position (the Chien step: multiplication by constants is
   linear). A position is 432 instructions (median). Positions come in batches of about 31: between
   batches a block of about 24,600 instructions (classical bit operations and CX, no Toffoli) prepares
   the next batch (127 such blocks).

Counts (phases): 4,025 positions in phase I (the mask projection removes 70 of the 4,095), 40,250 CCX +
4,025 CCZ = **44,275 as written, 11 per position**; 40,250 HMR, 28,168 R. The whole position sits under
one classical condition and is skipped when its residual mask is zero: **44,187.5 Toffolis a shot**, 7.96
positions skipped per shot. Making those zeros is what the classical selector is for (5.4). One more
position of the same shape follows the scan, at the start of K: the special root whose mask is the gauge
itself, run in 80.9% of shots (8.9 Toffolis a shot). With it: 4,026 positions, 44,286 written, 44,196.4 run.
Team ThemBones' file has the same 44,286.

### 5.3 What holds the Q peak

- `live_qubits.peak` is 900 of 900: no idle qubit at the peak (profile). The peak is reached in every
  phase except the pure CX maps (table above). Of all Toffolis, 13% run with at least 899 qubits live
  just before them, 30% with at least 890; the median is 877 (phases, `tof.tsv`).
- **Across the whole scan 890 qubits stay live between positions**: 50 more than the 840 of the syndrome
  bank, left set by the forward pass. The scan's AND chain takes the last 10. So the scan alone pins Q
  at 900.
- The 889-qubit line does it differently: in hengck23's `7a378f475560` the scan peaks at 851 live qubits
  (profile), chain included, and the peak of 889 is in unsynthesis and unextract. In Rithvik Redrouthu's
  890-qubit file the scan peaks at 887. Team ThemBones' 901-qubit file: 900 in the scan, like this one.
- At the frontier one qubit is worth 702 Toffolis (research.md). The 50 qubits held across the scan are
  worth about 35,000 Toffolis of cost; what they buy in convert and unconvert is the number to find out
  before copying this layout.

### 5.4 The classical selector (certain: Tony Li's `selector.py` is readable source; Konrad's is described in his notebook)

Classical bit operations cost nothing, and the phase the scan applies does not change if the mask is
shifted by anything the syndromes already determine. The selector spends that freedom, in 82.2M
instructions (62% of the file):

- **Mask projection**: 70 positions ("anchors", every 41st root and neighbours) get mask zero; each of the
  other 4,025 masks becomes its record word plus 12×12 binary maps of the 70 anchor words
  (`residual_maps.tsv`, 289,728 rows). Those 70 positions leave the scan.
- **A gauge that makes zeros**: Tony Li's version sorts the 4,024 normalized residuals with an odd-even
  merge network (classically), finds the most frequent value ("lambda", with zero given a one-count
  advantage) and adds it to the record word of one special root (number 1330), which shifts every
  normalized residual by lambda. Positions whose residual is now zero are skipped by the scan's
  condition, and one extra position after the scan repays root 1330 (5.2). Konrad's version computes the
  residuals with an additive FFT (Lin, Chung, Han 2014) and uses six anchors' worth of such freedom.
- What it is worth, measured: 7.96 positions skipped a shot, 87.5 Toffolis, 0.03% of the cost. Konrad's
  rewrite gains 3 Toffolis a shot over his previous one for 34.6M more instructions (1.5 on our draw).
  The selector is finished business.

### 5.5 Multipliers and inversions

No full count for `3fb3bafb43fe` itself: no tags, permuted qubits, values moved by free swaps. What can
be said (section 5.6 adds the synthesis count, 650 products):

- Tony Li's sources name four "D16" sites, two in G and two in K. Each is a **70-term formula for a
  product with 36 input wires and 24 output wires** (a GF(2²⁴) element times a GF(2¹²) element in 70
  Toffolis, against 84 for two 42-Toffoli products) and an 84-term companion block whose outputs fan out
  over many wires. His four sites cost 196, 250, 208 and 196 Toffolis, 14 fewer each than in the parent
  ("PA001", 319,028 static).
- The tagged ancestor `2c043a9afc55` (profile at depth 4) gives the kernel prices of the line: GF(2¹²)
  inverse **58** Toffolis (norm 15 + scalar 18 + products 25; research.md says 66), GF(2²⁴) inverse
  **172** (norm 42 + a GF(2¹²) inverse about 60 + products 70), GF(2²⁴) multiply **99**, GF(2²⁴) norm
  **42**. Its inversion counts: 37 GF(2²⁴) inverses in extract and 6 in unextract; 48 GF(2¹²) inverses in
  convert, 43 in unconvert, 31 in unextract. Inverses are 4.2% of its Toffolis (14,449 of 343,997): the
  rest is products, routing and zero tests.

### 5.6 Per iteration

Two ways in. First a plainer relative that marks single iterations, then the frontier file itself, cut at
its measurement bursts.

One public file tags every iteration: codrin18's `c8d6272154ac` (927 qubits, CC0, same architecture;
phases, `tags.tsv`, counts as written):

| Stage of `c8d6272154ac` | Steps | Toffolis per step | Total |
|---|---:|---|---:|
| start (forward) | 1 | | 4,423 |
| extraction (`rec_fwd`) | 34 | 489, then +99 a step (one more GF(2²⁴) product each), to 3,728 | 73,533 |
| synthesis (`synth_fwd`) | 35 | 141, 225, then +42 a step (one more GF(2¹²) product each), to 1,611 | 31,353 |
| convert (`prep_fwd`, `conv_fwd`) | 1 | | 61,361 |
| scan | 4,095 | 11 (no mask projection) | 45,045 |
| unconvert (`conv_rev`, `prep_rev`) | 1 | | 66,130 |
| unsynthesis (`synth_rev`) | 35 | 1,932, then −42 a step, to 462 | 42,588 |
| start (reverse) | 1 | | 8,590 |
| unextraction (`rec_rev`) | 34 | 4,064 at most, then about −99 a step, to 825 | 84,873 |

- The triangles are the polynomials growing by one coefficient a step: synthesis is 664 scalar-times-
  coefficient GF(2¹²) products at 42 plus 35 products at 99 (27,888 + 3,465 = 31,353 exactly), and
  extraction adds exactly one 99-Toffoli GF(2²⁴) product a step.
- Where the frontier is ahead of this file is extraction (54,506 against 77,956 with the start block) and
  convert (39,177 against 61,361). Synthesis is level: 33,094 against 31,353, and 27,846 to 32,343 in
  every tagged line (section 6).
- In this file a reverse step costs a fixed amount more than the forward step of the same size:
  extraction 4,064 against 3,728 at the top and 825 against 489 at the bottom (+336 a step), synthesis
  1,932 against 1,611 and 462 against 141 (+321 a step). The reverse premium here is a constant charge
  per step, not a larger multiplier count.

**The frontier file itself** has no tags, but a step ends in a burst of measurements, so the Toffolis
written between the starts of successive bursts of HMR and R give the steps
(`docs/dqi/tools/steps.py <phases dir> <from> <to>`, bursts separated by 3,000 instructions or more):

- **Synthesis (F) is the same triangle, measured**: a head of 4,621 Toffolis for the first steps, then
  31 steps of exactly 42·k Toffolis, k = 6, 7, ..., 35, 35 (252, 294, ..., 1,470, 1,470), each closed by 62
  measurements, then 1,173 Toffolis run inside the bank. 4,621 + 27,300 + 1,173 = 33,094. The 27,300 are
  **650 GF(2¹²) products at 42 with no other Toffoli in a step**: one product per coefficient per step.
- **Unsynthesis (L)** runs its steps in pairs: a pair costs 126 + a + b, with a and b each falling by 84
  a pair. The top pair is 126 + 1,593 + 1,410 = 3,129 against 1,470 + 1,428 = 2,898 forward: 231 more a
  pair. Of its 41,242 Toffolis as written, 5,098 come before the first clean pair, 31,483 are in the
  pairs and 4,661 come after (a block of 1,454 and short kernels).
- **Convert (G)** ends in a growing recurrence: six iterations of four blocks, 1,506, 1,854, 2,202, 2,538,
  2,874 and 3,210 Toffolis (+336 to +348 an iteration), after a first part whose large block shrinks
  (1,505, 1,357, 1,105, 853).
- **Extract (E) and unextract (M)** show no single progression at this cut, but their commonest burst-to-
  burst counts are the kernel sizes of ThemBones' tags: 99 (54 times in E, 56 in M: the GF(2²⁴)
  product), 198, 168, 267, 70 (the 24-by-12 product) and 69, and in E the pair 65 then 107 (12 times;
  together 172, the cost of ThemBones' GF(2²⁴) inverse).

So the kernels in use are the 42-Toffoli GF(2¹²) product, the 99-Toffoli GF(2²⁴) product and the
70-Toffoli 24-by-12 product, as research.md says of the first two, and the synthesis triangle is paid in
full: 650 products forward. That triangle (27,300 Toffolis forward, about
31,500 in reverse: 8.6% and 10% of the circuit) is there in every line: nobody public has shortened it.

## 6. The other decoder lines

Every public decoder near the frontier has one architecture, first published by James Day: an in-place
continued-fraction decoder in the quadratic extension (extract, synthesis, convert, an 11-Toffoli scan, and
the three reverses), reworked by SomeJoint, hengck23, Syed Asad Ali, team ThemBones and others. The lines differ in how the stages are
built and in the Q against T trade. Stage tables are ours (profile), from each file's own tags.

| Stage, Toffolis per shot | hengck23 `7a378f475560` Q 889 | ThemBones `2c043a9afc55` Q 901 | デワンシュ `6668c3913104` Q 904 | Rithvik `175a61e31f5a` Q 890 | Tony Li line `3fb3bafb43fe` Q 900 (our cut) |
|---|---:|---:|---:|---:|---:|
| extract | 63,991 | 57,807 | 60,085 | 61,541 | 54,506 (B, D, E) |
| synthesis | 32,337 | 31,674 | 32,343 | 27,846 | 33,094 |
| convert ("outer" + "finish" in Rithvik's) | 63,446 | 52,667 | 58,470 | 43,205 | 39,177 |
| scan | 44,275 | 44,218 | 44,264 | 44,212 | 44,188 |
| unconvert ("unfinish" + "unouter") | 65,803 | 56,385 | 62,359 | 47,103 | 42,307 |
| unsynthesis | 41,094 | 39,962 | 41,007 | 37,058 | 39,997 |
| unextract | 122,838 | 61,286 | 64,175 | 66,980 | 62,845 (M, N, O) |
| total | 433,783 | 343,997 | 362,703 | 327,945 | 316,112 |
| forward : scan : reverse | 36.8 : 10.2 : 53.0 | 41.3 : 12.9 : 45.8 | 41.6 : 12.2 : 46.2 | 40.4 : 13.5 : 46.1 | 40.1 : 14.0 : 45.9 |
| peak live qubits in the scan | 851 | 900 | 890 | 887 | 900 |

- **Tony Li, 900 qubits** (`4b5721411adc` and its four edits). Team ThemBones' decoder made compact:
  against their file A it saves 3,300 in extract, 13,500 in convert and 14,100 in unconvert, and spends
  1,400 more in synthesis and 1,600 more in unextract (by our cut). Published as a netlist; the optimizer that produced it is not public.
  Fails about 0.9 shots a draw.
- **Rithvik Redrouthu, 890 qubits** (`175a61e31f5a`; `47480efbb7b9` is Ertuğrul Özer's edit, −143 Toffolis).
  Stage names of Syed Asad Ali's decoder (projective "finish"). The cheapest synthesis (27,846) of any line;
  convert as cheap as Tony Li's within 10%. Loses to the 900-qubit line on extract and unextract. Not
  failure-free either: one failed shot on one of three official salts and on one of our four draws
  (rung 3, ledger `20261202-235029-12b2`), in line with the catalogue's expected cost (309.80e9 against
  309.45e9: about 0.25 failed shots a draw). About a third of the frontier decoder's rate. Its generator
  is public under Apache-2.0 (`rithvikredrouthu/qcc-milestone-generators`, `dqi/`; not read).
- **Matt Liston, 889 qubits** (`3c03fa53dd86`). His own compiler on Syed Asad Ali's v12 source, with a
  "hoisted block" after ThemBones. No tags. Static and executed Toffolis nearly equal (333,684 against
  333,238): almost nothing is classically conditioned. Zero failed shots on three official salts and
  four draws of ours (rung 3, ledger `20261202-235627-fe58`). Generator public and rebuilt byte for byte
  by the catalogue's curator: **the best fully reproducible decoder**, 2.9% behind.
- **Team ThemBones, 901 qubits** (`2c043a9afc55`; `c4cbeafd7b5c` is Almond Labs' rewrite, −192). Their
  notebook: projective finish with CRT closing, cached 12-bit inverses at the converter's pivots,
  converter steps where one field product serves two terms, direct-product kernels found by flip-graph
  search (schemes over GF(8) lifted through its projective line), measured quotient heads, wires
  re-assigned through proved-zero intervals. 371,577 Toffolis written, 343,998 run: 27,579 a shot are
  skipped under classical conditions. The richest tags of any file (8,921 regions): the file to
  read to learn the line.
- **Syed Asad Ali, 889 to 890 qubits** (`7cbe8ecf6f6e` v12, `46446af11865` v13, `a31716fa3d89` D70). His own
  fixed-schedule decoder with complete generator source (`syed3000/vqcc-own-circuit-portfolio`, not
  run by us); D70 at 356,981 is 13% above the frontier in Toffolis at 10 qubits fewer.
- **hengck23, 889 qubits** (`7a378f475560`). Projective extraction. Our profile reproduces his published stage
  table (as-written counts) exactly. Its unextract (122,838) is twice anyone else's: this is the cost every later
  line removed. The scan peaks at 851 live qubits.
- **Narrow decoders**: 877 qubits at 482,543 (`f3d335c3f693`), 880 at 905,912 (`e8083195cec2`), 882 and
  883 at 519,152. None competitive: below about 888 qubits the public pays far more than 702 Toffolis a
  qubit.
- **Two-bank decoders**: `05453a3aec72` (1,818 qubits, 583,425) and `76a31222b2a5` (1,797, 615,160), 10.6×
  and 10.3×. Q² rules them out, as research.md computed for Gu et al.'s original.
- **codrin18's "C16", 927 qubits** (`c8d6272154ac`, CC0, published Dec 1, not in the catalogue): 417,411
  Toffolis a shot, 427.3e9, 57.2×, zero failures on our default draw; its author's figure (4.273e11) is
  confirmed. The same architecture written plainly: no mask projection (4,095 scan positions), a scan that
  peaks at 901 live qubits, and tags on every iteration (section 5.6). Not competitive, but the clearest file to
  read the iteration structure from. Its notebook (`codrin18/vqcc-private-submission`) was not read.
- **jackvd's "dual moment" line** (BM and mask variants, Q 897 to 907): source archives under licence
  "other", author's best 647.8e9 (37.7×). Not measured.

## 7. research.md's claims against these measurements

| research.md says | Measured | Verdict |
|---|---|---|
| Public best Q 900, T ≈ 316.1k, cost ≈ 3.05e11, 80.1× (Konrad's `3fb3bafb` on Tony Li's `4b572141`) | Q 900; T 316,109.0 to 316,114.5 by draw; 305.022e9 and 80.124× on the one clean salt of three, 306.42e9 and 79.76× on the other two (rung 3) | Q and T confirmed. **The cost holds only on a clean draw**: expected about 306.2e9, 79.8×, at our failure rate |
| "cost 305.02e9 at zero failures" | 0.92 ± 0.20 failed shots per draw (ours); failed shots on 2 of 3 official draws; 0.73 in adisak's 48 official draws | the qualifier matters: a draw is clean 40% to 55% of the time |
| The scan costs 11 Toffolis a position, 45k in all | 10 CCX + 1 CCZ per position, 4,025 positions, 44,275 written, 44,187.5 run | confirmed |
| 70 positions removed by mask projection | 4,025 positions in the file; 7.96 more skipped per shot by the gauge | confirmed; the gauge skip is not in research.md and is worth 0.03% |
| About 85% of the Toffolis are in the forward and reverse passes | 86.0%: forward 40.1%, reverse 45.9% | confirmed |
| The reverse costs as much as the forward or more | reverse / forward = 1.145 (145,149 against 126,776); 1.11 to 1.14 in the tagged 890 to 904-qubit files; 1.44 in hengck23's | confirmed. The gap is in extract against unextract (54.5k against 62.8k) and synthesis against unsynthesis (33.1k against 40.0k); convert and unconvert are nearly level |
| Stage table for hengck23 (iter 010: 63,991 / 32,932 / 68,808 / 44,275 / 69,930 / 41,874 / 123,602) | `7a378f475560` is iter 014: 63,991 / 32,337 / 63,446 / 44,275 / 65,803 / 41,094 / 122,838 (profile) | the file on disk is the later iteration; its own table is reproduced exactly |
| "No current stage table is public for `3fb3bafb`" | none in the catalogue either; ours is section 5.1 | now measured |
| Tony Li: 318,972 static, 316,133 mean | 318,972; 316,129.8 (rung 1), 316,131.5 (2M) | confirmed |
| Syed's D70: 890 / 356,677 mean | 356,981.4 (rung 1) | 0.09% higher than quoted |
| ThemBones 901 / ≈344k | 343,998.0 | confirmed |
| maoxin123 892 / 392,016 | `a05922adc1d5` (the same decoder with two retained products): 392,014.1 | consistent |
| GF(2¹²) inverse: 66 to compute | 58 in ThemBones' tagged file (15 + 18 + 25) | **lower than research.md's figure** |
| GF(2²⁴) multiply 99, no public multiplier below 99 or 42 | 99 per "multiply v" in ThemBones' tags | confirmed for whole products. But the line multiplies GF(2²⁴) by GF(2¹²) in **70**, not 84: a kernel research.md does not list |
| Public DQI circuits are 480 to 830 MB, 70 to 100M operations | 422 MB to 1.46 GB, 44M to 152M instructions; the best is 1.01 GB and 132M, 62% of it classical selector | wider range; tools must stream 1 GB files (ours do: 12 s a verify) |
| One failed shot costs +0.46% | R(1)/R(0) = 1.004593 from the verifier's formula and from rung 3 | confirmed |
| Low-weight guards dropped; w ≤ 18 is free to drop | all three shots of weight 16 or 17 we saw fail, none of 11 at weight 18; such shots are under 1e-6 of the draw | consistent, and not the main failure source: 35 of 37 failures in the 2M runs are at weights 27 to 34 |
| "Nobody has published a design whose reverse is systematically cheaper than its forward" | true of every file profiled here | confirmed; still the open lever |
| Gu et al. BM at Q 1,837 would cost 1.78e12 | not measurable (no kickmix file); the two public two-bank decoders are at 2.30e12 and 2.38e12 | same conclusion |

## 8. What I did not get to

- **Inside the forward and reverse passes of the frontier decoder.** Phases yes; the steps of synthesis
  yes (section 5.6); the steps of extract, convert and their reverses, a full multiplier count and what
  each word holds, no. The netlist has no tags and permutes its qubits. The way in is to
  carry team ThemBones' 8,921 tags over by aligning Toffoli sequences (the catalogue does this for close
  relatives; these two are not close: its containment score is 0), or to rebuild from ThemBones'
  public kit.
- **What block B computes and why it fails.** All four traced failures depart at one of two HMRs inside block B (instructions 82,294,459 and 82,294,869). B forms products of syndrome-wide parities and measures them away; I did not find what it computes, nor which property of an input makes the fix-up wrong. This is the first thing to find out about this decoder: a fix there would remove about 0.9 failed shots a draw (0.4% of expected cost).
- **The failure-rate spread**: ours 0.89 ± 0.13 a draw (our rung 3 alone: 5 failed shots in 6 official
  draws), adisak's audit 0.71 ± 0.05, the catalogue's sweeps 0.54 ± 0.08. The two public samples differ
  from each other by 1.9 standard errors, ours from adisak's by 1.3. Not resolved; I did not check
  whether our draw and the official one weight inputs alike beyond the kit's test on the reference.
- **135 files not downloaded** (section 3.2), jackvd's circuits, Gu's and Day's originals.
- **Sizes were not checked before the catalogue downloads.** The catalogue's file listing was cut off by
  the rate limit (section 9, item 8) before it reached the DQI files, so I downloaded on the evidence of
  the first file (617 MB in 11 s). The 29 files are 422 MB to 1.46 GB each, 18 GB together; disk had
  950 GB free. Sizes of every other source were listed first.
- **Rung 3 for four files only** (`3fb3bafb43fe`, `4b5721411adc`, `175a61e31f5a`, `3c03fa53dd86`). The other 28
  are at rung 1, outside the ledger.
- **Sources not read**: the notebooks of Rithvik Redrouthu, goodpjw2008 (zero-test cuts) and Ertuğrul
  Özer (milestone), and Syed Asad Ali's generator README: the fetches failed (Kaggle rate limit or a
  renamed notebook). Kaggle discussion threads.
- **Licences of notebooks** were not opened page by page: the Kaggle API returns none. Dataset licences
  were read through the API. The catalogue records its curator's reading of each notebook footer.

## 9. Kit requests

1. **A profile for files without marks.** `vqk profile` gives one row for a public DQI file. Wanted: the
   windowed timeline that `gen/dqi/phases.cc` writes (Toffolis as written and run, measurements, record
   reads, live qubits per window), and `--regions <file>` naming instruction ranges from outside, so a cut
   made once (ours, or the catalogue's `regions/<sha12>.json`) labels every later profile.
2. **`vqk dump <circuit> --from K --count N [--quantum]`**: instructions as text. Ours is `gen/dqi/dump.cc`.
3. **All failing shots, not the first.** `vqk verify dqi` reports `first_failure` and one repro file.
   Wanted: every failing shot with its weight and a repro each, so each can be traced.
4. **Failure rate as a first-class result**: `vqk verify dqi --shots 2048000` works (199 s on the
   132M-instruction file) but its `score` is computed at N = 2,048,000 and means nothing. Wanted: failed
   shots per 102,400 with an interval, and the expected cost.
5. **`./ev run` on a file that fails shots** traces every failing salt (about a minute each here) and
   records no memory peak. Wanted: `--no-trace`, the official verifier's peak RSS in the result, and the
   rung-3 slot sized from the instruction count (I reserved 16 GB for 132M instructions; the default is 10).
6. **Register names in tool output.** Public files permute qubit numbers; a qubit should print as `S12[3]`.
7. **`./q` and short jobs.** A 12-second verify waits behind three-minute all-thread jobs; 31 files queued
   one by one would have taken hours. I batched them into single slots. Say so in the README, or give
   short jobs a lane.
8. **`tools/kfetch` and the Kaggle rate limit.** Three agents share one account. My paging through the
   catalogue's file list (7,600 chemistry files come before the DQI ones) drew HTTP 429 after about 38
   calls at 04:15 UTC; listing and metadata calls were refused for about a minute, and a `kfetch` of mine
   failed on it. The other agents' fetches paused in the same minute. Wanted: back-off and retry inside
   `kfetch`, and a cached `kfetch list <dataset> [prefix]`.
9. **A scratch directory per role.** The session scratchpad is shared by all three research agents; two of
   us wrote `fetch1.log`.
10. **`./q` and nested jobs.** My slot ran a script that called `./ev run` three times (nested, as the
    README allows). After the first `./ev` returned, `./q status` showed my job as running with "0 threads",
    and the queue started other agents' all-thread jobs beside it (04:53 to 05:01 UTC, jobs #28, #29, #32,
    #33). Nothing failed, but two official verifiers shared the cores and the memory budget was no longer
    enforced.
11. **Label transfer between relatives**: align an untagged netlist to a tagged one (Toffoli-anchored
    sequences) and carry the tags over. It is the missing tool for section 8's first item.
