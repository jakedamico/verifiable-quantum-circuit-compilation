# B3 dfthcsos: the public submission set, measured

Written the night of Dec 2 2026 (Dec 3 UTC) by the dfthcsos public-circuit agent. `research.md` is the
literature and the field as read; this file is what is on disk and what our own tools measured on it.
Nothing here was submitted. Every public file is reference material (CLAUDE.md).

How to read the numbers:
- **rung 0/1** = `./ev run dfthcsos <dir> --public --rung 1`: our C++ verifier on every address once (T_tot,
  Q_tot), then the official numerics (`data/verifiers/dfthcsos`, unchanged) on the words it recovers (λ_eff,
  Λ, E_gap, ε₁, ε₂). **rung 3** = the official verifier, unchanged, on Kaggle's `kickmix.so`, 3 random salts.
  The ledger id is the run in `experiments.jsonl`; run files are in `runs/dfthcsos/<id>/` of this worktree.
- **(catalogue)** = a number copied from `manifest.csv` of the public catalogue (its own local run of the
  official verifier, default salt). All 22 catalogue numbers we re-measured agree to 1e-12 relative.
- **(anatomy)** = `docs/dfthcsos/tools/loader_anatomy.py`: the loader as text (`kickmix kmb2kmx` of our own
  build) run on all addresses at once from the chain value z = batch_{k−1}(a), every HMR outcome 0. It
  reproduces the words `vqk verify` recovers, leaves scratch clean and the selection unchanged on every
  loader it is quoted for.
- **(official model)** = `docs/dfthcsos/tools/shape_cost.py`: the verifier's own `SpinFreeData_V1`, imported
  unchanged.

**Naming decision.** `vqk verify dfthcsos` prints `family_sha256` over the loader circuits only, so four
candidates below that share loaders and differ in `submission.npz` have the same value (`e0fba87a…`). A
candidate here is therefore named by the SHA-256 of the lines `<file name>\t<file SHA-256>\n` over all its
files, sorted by name. That covers the factorization, and it is the catalogue's own family hash, so our ids
equal its `sha12` column. The table gives both (`id`, `loader set`) and the first 8 hex of `submission.npz`.
Candidates are in `data/public/dfthcsos/<id12>/`; `data/public/dfthcsos/index.tsv` has every hash in full,
bytes, sources and all measured columns (built by `docs/dfthcsos/tools/build_index.py`).

## 1. The public best tonight

**Since Dec 3 the public best is `2b50c5450c6a`, 244,297,118.60 at rung 3: the same table and loaders with
new weights. §10 has the sweep of Dec 3; this section describes `7961b0d6d9ae`, the best of the night
before.**

| | |
|---|---|
| id | `7961b0d6d9ae970762d2690a10d9ed908644b0167357419aac395ad4b6e322c1` |
| loader set (`vqk` `family_sha256`) | `e0fba87a5f5fa098f51d793883efa12c522c0a92b86d6751bcfaad7a1969a564` |
| `submission.npz` | `a15f8e887e366f83c5af9d6d2a7ec899d36886a1013111887354b9a43e03309a` |
| authors | table and 15 loaders: Aaron Flouro's team (bundle dataset, Dec 2 17:24 UTC). Weights: a refit at fixed words; the catalogue names manwithacat (Hedge Wizardry HW-32) and Areeb Ali's notebook v48 (Dec 3 02:16 UTC), jindata's notebook names Ertuğrul Özer (dataset `ozertuu/quantum-sim-linalg-cache`). Not resolved here |
| shape | N 76, (R,B,C) = (9,127,45), 1,219 addresses, 7-bit words, J = 5, 15 loaders of 128 qubits |
| λ_eff | 46.862715 (Λ 282.43838, E_gap 3.914908 = floor + 1.0e-5, ε₁ 19.99900 mHa, ε₂ 19.99900 mHa) |
| T_tot | 12,872 = loaders 6,450 (2 × 3,225) + inner 4,137 + Givens 1,950 + outer 335 |
| Q_tot | 405 = 118 persistent (outer 40, inner 43, words 35) + 287 temporary (the inner preparation) |
| cost | **244,302,831.70**, ratio **13.7354** to the baseline |
| rung | **3**: 244,302,831.7019293 on all three salts (ledger `20261202-232800-d93b`) |

The runner-up, same loaders with goodpjw2008's weights (`2464e562c0c9`), is 244,309,440.86 at rung 3
(ledger `20261202-233132-9fcc`).

**A cheaper one is claimed and we do not have it.** jindata's notebook
(`jinusun/vqcc-lb-33-62317-slack-tightened-chem-audit`, run Dec 3 00:20 UTC, board 33.62317) says it moved
the same weights up to the gates: λ_eff 46.862628693, cost 244,302,381.40 (−1.84 ppm), same 15 loaders.
`kaggle kernels output` returned no files for it (exit 0, four tries; `kernels files` lists
`submission.zip`), so it is not measured. It would change λ_eff only.

## 2. Sources

| source | URL | licence, and where it is stated | date (UTC) | what it holds |
|---|---|---|---|---|
| VQCC public circuits (catalogue) | kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits | Apache-2.0: Kaggle API licence field (`apache-2.0`) and its NOTICE; per entry, `licence_evidence` in `manifest.csv` quotes the source notebook's page footer. We did not open those pages | files dated Dec 3 03:37 | `manifest.csv`: 523 chemistry families from 250 notebooks by 117 authors, 433 distinct factorizations, 80 word tables, 1,641 distinct loaders; every family as `circuits/chemistry/<sha12>/`; `parts/` (loaders, tables, compatibility of every factorization with every table, events). We fetched the tables and 22 families, one file per call |
| VQCC 33.62172 bundle | kaggle.com/datasets/aaronflouro/vqcc-33-62172-bundle | Apache-2.0: Kaggle licence field and `NOTICE.txt` | Dec 2 17:24 | `submission_zip.bin` (a zip, SHA-256 `8ad8ecbd…`, the value its NOTICE states): all three tasks; `dfthcsos/` is `a6f864cf6dea`, the origin of the best table and loaders. Netlists only |
| jindata, "Slack-Tightened Chem + Audit" | kaggle.com/code/jinusun/vqcc-lb-33-62317-slack-tightened-chem-audit | Apache-2.0 per its own text | Dec 3 00:20 | notebook source read (the history of Dec 2–3, five audits); output not downloadable |
| ozertuu/quantum-sim-linalg-cache | kaggle.com/datasets/ozertuu/quantum-sim-linalg-cache | not read | files dated Dec 3 02:20 | a `dfthcsos/` with the same 16 file sizes as `7961b0d6d9ae`; listed only, not downloaded or hashed |
| notebook sources fetched by the other agents | `data/public/_src/kernel/` | — | — | not read by this agent |

Credits: one `credits/dfthcsos/<id12>.md` per candidate, and `src-catalogue.md`, `src-flouro-bundle.md`,
`src-jindata-notebook.md` for the three sources that are not candidates.

The catalogue takes circuits only from Apache-2.0 notebooks, so it has no row for datasets: it credits
Aaron Flouro's files to Ertuğrul Özer's notebook, which republished them 11 minutes later. The dataset
sources `research.md` lists (ThemBones generators, Syed's portfolio, Ahmed's v8, anazemcev's THC-like
tables, the starter kit) and the GitHub repos were not opened tonight (§8).

## 3. The candidates we hold (22)

All 22 pass the accuracy gates and every loader check. Gates: ε₁, ε₂ ≤ 20 mHa; Λ > 49; E_gap > 3.914898.
"loaders" is both passes. The rung column says how far each was taken; the four at rung 3 gave the same
cost on all three salts.

| id | loader set | npz | (R,B,C) | brot | J | K | λ_eff | Λ | E_gap − floor | ε₁ mHa | ε₂ mHa | T_tot | loaders | inner | Givens | outer | Q_tot | pers. | temp | cost | ratio | rung | ledger id | first public (catalogue) | published by |
|---|---|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|---|---|---|
| `7961b0d6d9ae` | `e0fba87a` | `a15f8e88` | (9,127,45) | 7 | 5 | 15 | 46.862715 | 282.4384 | 9.99e-06 | 19.999000 | 19.999000 | 12,872 | 6,450 | 4,137 | 1,950 | 335 | 405 | 118 | 287 | 244,302,831.70 | 13.7354 | 3 | 20261202-232800-d93b | 2026-12-03 02:16 | see §1 |
| `2464e562c0c9` | `e0fba87a` | `91b65cdf` | (9,127,45) | 7 | 5 | 15 | 46.863983 | 282.4543 | 1.73e-11 | 20.000000 | 20.000000 | 12,872 | 6,450 | 4,137 | 1,950 | 335 | 405 | 118 | 287 | 244,309,440.86 | 13.7350 | 3 | 20261202-233132-9fcc | 2026-12-02 20:33 | goodpjw2008 |
| `5d914c6b6ba5` | `e0fba87a` | `3f0fc154` | (9,127,45) | 7 | 5 | 15 | 46.865351 | 282.4707 | 2.09e-11 | 20.000000 | 20.000000 | 12,872 | 6,450 | 4,137 | 1,950 | 335 | 405 | 118 | 287 | 244,316,574.14 | 13.7346 | 1 | 20261202-233156-5e96 | 2026-12-02 18:55 | Ertuğrul Özer |
| `a6f864cf6dea` | `e0fba87a` | `9868aa69` | (9,127,45) | 7 | 5 | 15 | 46.865644 | 282.4741 | 1.00e-06 | 19.999950 | 19.999762 | 12,872 | 6,450 | 4,137 | 1,950 | 335 | 405 | 118 | 287 | 244,318,102.78 | 13.7346 | 3 | 20261202-233946-dfa7 | 2026-12-02 17:24 (dataset) | Aaron Flouro |
| `a4db36c3dbf7` | `df378663` | `8a40735e` | (9,127,46) | 7 | 5 | 15 | 46.910272 | 283.0087 | 2.09e-11 | 20.000000 | 20.000000 | 13,108 | 6,608 | 4,213 | 1,950 | 337 | 405 | 118 | 287 | 249,034,435.52 | 13.4744 | 3 | 20261202-235440-3c49 | 2026-12-02 17:51 | jindata |
| `4f6de86b7d57` | `5127dbb7` | `c3a73309` | (9,127,46) | 7 | 5 | 15 | 46.911574 | 283.0243 | 2.00e-09 | 19.999990 | 19.999990 | 13,108 | 6,608 | 4,213 | 1,950 | 337 | 405 | 118 | 287 | 249,041,351.40 | 13.4741 | 1 | 20261202-233119-2a92 | 2026-11-18 11:42 (wrong, §4) | Atakan Aldemir |
| `20a8ba69aae2` | `528e289f` | `6ef06081` | (8,143,44) | 8 | 5 | 15 | 46.921563 | 283.1440 | 1.36e-11 | 20.000000 | 20.000000 | 14,706 | 8,044 | 4,095 | 2,250 | 317 | 427 | 124 | 303 | 294,642,169.51 | 11.3887 | 1 | 20261202-232646-cdf2 | 2026-11-19 01:25 | Manvender Singh |
| `9706e2c7ecff` | `2a123f5f` | `2d53f957` | (8,143,45) | 8 | 5 | 15 | 46.874651 | 282.5819 | 7.01e-07 | 19.999861 | 20.000000 | 15,181 | 8,440 | 4,171 | 2,250 | 320 | 427 | 124 | 303 | 303,854,940.78 | 11.0434 | 1 | 20261202-232657-251c | 2026-11-05 17:54 | milos |
| `2b0173a2f320` | `fa9cb99e` | `8a358a25` | (9,143,39) | 8 | 5 | 15 | 47.017494 | 284.2948 | 1.00e-06 | 10.626413 | 19.999998 | 15,525 | 8,872 | 4,086 | 2,250 | 317 | 428 | 125 | 303 | 312,417,142.68 | 10.7408 | 1 | 20261202-232707-3ab2 | 2026-11-04 11:41 | Agniv Banerjee |
| `5c0321ddeaa8` | `f08aae69` | `afc8652e` | (9,143,40) | 8 | 5 | 15 | 47.043134 | 284.6029 | 5.47e-08 | 18.908187 | 19.999940 | 15,759 | 9,018 | 4,171 | 2,250 | 320 | 428 | 125 | 303 | 317,298,974.73 | 10.5755 | 1 | 20261202-232718-153c | 2026-11-04 12:08 | Dmitrii Gluzdov |
| `b5a922d802c9` | `1c0a6797` | `39e42c42` | (9,130,46) | 8 | 5 | 15 | 46.929657 | 283.0982 | 2.00e-03 | 10.246879 | 19.717252 | 15,997 | 8,752 | 4,658 | 2,250 | 337 | 428 | 125 | 303 | 321,314,032.16 | 10.4434 | 1 | 20261202-233130-6aac | 2026-11-25 01:51 | Leo Tang |
| `818c555adf4f` | `e5918d64` | `7f531c92` | (8,143,60) | 8 | 5 | 15 | 48.256116 | 299.3665 | 7.04e-07 | 19.999997 | 20.000000 | 16,266 | 8,336 | 5,311 | 2,250 | 369 | 430 | 126 | 304 | 337,521,609.32 | 9.9419 | 1 | 20261202-232729-9906 | 2026-10-31 10:20 | Heliosli |
| `5a56143079ef` | `1921c677` | `5d014b2e` | (10,129,46) | 8 | 5 | 15 | 47.494022 | 290.0463 | 9.81e-06 | 19.999000 | 19.998929 | 17,066 | 9,360 | 5,093 | 2,250 | 363 | 431 | 127 | 304 | 349,339,717.33 | 9.6055 | 1 | 20261202-232740-9de6 | 2026-10-28 | alex chilton |
| `1bac5943549b` | `fa9fc7f5` | `317418b6` | (10,129,46) | 8 | 4 | 19 | 47.976688 | 294.9781 | 1.28e-02 | 19.081394 | 19.995519 | 18,126 | 10,420 | 5,093 | 2,250 | 363 | 423 | 119 | 304 | 367,851,562.85 | 9.1222 | 1 | 20261202-232843-7462 | 2026-10-28 | Nilanjan_Saha123 |
| `78781f920240` | `becc2592` | `a5eabd76` | (4,255,128) | 8 | 5 | 15 | 47.482318 | 289.8906 | 1.97e-04 | 18.911235 | 19.997185 | 20,823 | 8,772 | 9,423 | 2,250 | 378 | 429 | 125 | 304 | 424,162,731.17 | 7.9111 | 1 | 20261202-232904-12e0 | 2026-10-28 | Nilanjan_Saha123 |
| `0a6b6c09a024` | `0d05d452` | `a5eabd76` | (4,255,128) | 8 | 5 | 15 | 47.482318 | 289.8906 | 1.97e-04 | 18.911235 | 19.997185 | 20,961 | 8,910 | 9,423 | 2,250 | 378 | 429 | 125 | 304 | 426,973,779.38 | 7.8590 | 1 | 20261202-232915-8e08 | 2026-10-26 | Vladislav Lavrentev |
| `bf84b1bb012a` | `c7376b52` | `00e50244` | (10,129,60) | 8 | 3 | 25 | 48.031141 | 294.4751 | 2.86e-02 | 18.995916 | 19.654314 | 21,922 | 12,850 | 6,423 | 2,250 | 399 | 415 | 111 | 304 | 436,969,552.20 | 7.6793 | 1 | 20261202-232854-a628 | 2026-10-28 | alex chilton |
| `4af60d870d82` | `bfd56310` | `6bdaa939` | (4,333,128) | 8 | 5 | 15 | 47.938348 | 292.2539 | 4.36e-02 | 19.903002 | 19.939906 | 25,394 | 10,680 | 12,086 | 2,250 | 378 | 448 | 127 | 321 | 545,371,186.43 | 6.1529 | 1 | 20261202-233106-9d36 | 2026-10-26 | Magmucot |
| `8a0061ae3cac` | `39eea8cd` | `d437a0ed` | (10,120,54) | 10 | 3 | 25 | 48.171813 | 298.1710 | 2.09e-03 | 14.658461 | 19.684425 | 25,434 | 18,800 | 3,398 | 2,850 | 386 | 690 | 115 | 575 | 845,389,302.49 | 3.9693 | 1 | 20261202-232926-a3b5 | 2026-10-29 13:47 | Lera |
| `dd817fe697bf` | `d50dc14d` | `c5b4165e` | (65,60,30) | 10 | 5 | 15 | 47.558542 | 290.7542 | 1.04e-03 | 13.911732 | 19.980680 | 72,408 | 63,614 | 5,317 | 2,850 | 627 | 681 | 138 | 543 | 2,345,104,493.65 | 1.4309 | 1 | 20261202-233137-71ef | 2026-10-28 | alex chilton |
| `2993d8960313` | `1b80c043` | `20df9bd4` | (65,60,60) | 12 | 9 | 9 | 47.613713 | 287.8330 | 5.06e-02 | 3.185198 | 18.639570 | 87,269 | 73,512 | 9,461 | 3,450 | 846 | 742 | 198 | 544 | 3,083,159,220.70 | 1.0884 | 1 | 20261202-233053-658d | 2026-10-30 15:41 | Leo Tang |
| `763e45073f57` | `ebda3a61` | `75445c72` | (65,60,60) | 12 | 8 | 10 | 49.294095 | 308.4342 | 4.97e-02 | 6.818271 | 18.639571 | 93,237 | 79,480 | 9,461 | 3,450 | 846 | 730 | 186 | 544 | 3,355,104,458.89 | 1.0001 | 1 | 20261202-233143-544f | 2026-11-24 10:13 | Hassan Alghamoudi |

What they share:
- `7961b0d6d9ae`, `2464e562c0c9`, `5d914c6b6ba5`, `a6f864cf6dea`: the same 15 loaders byte for byte (loader
  set `e0fba87a`), four different `submission.npz`. Only λ_eff differs (46.8627 to 46.8656, 63 ppm).
- `78781f920240` and `0a6b6c09a024`: the same `submission.npz` (`a5eabd76`), different loaders (4,386 against
  4,455 Toffolis a pass).
- `a4db36c3dbf7` and `4f6de86b7d57`: different files, the same per-loader Toffoli counts (§6).
- `763e45073f57` has the organizers' loader counts (10 × 3,974) and a refit λ_eff (49.2941 against 49.3013).

Of the catalogue's 523 families, 149 are (9,127,45/46) at 7 bits, 337 are (8–9, 130–143, 39–62) at 8 bits,
and 37 are older shapes; it has 28 distinct (R,B,C,brot,J). We hold the cheapest family of 17 of them
(catalogue map: `docs/dfthcsos/tools/catalogue_map.py <catalogue dir> shapes`).

## 4. The frontier over time

Public best chemistry cost when it changed design, not every refit. Rows marked (catalogue) are the
catalogue's numbers for families we did not download; the others are our rung 1 or 3.

| date (UTC) | id | cost | λ_eff | T_tot | loaders/pass | Q_tot | (R,B,C), brot, J | who | what changed |
|---|---|--:|--:|--:|--:|--:|---|---|---|
| Oct 22 | organizers' sample | 3,355,599,588.32 | 49.3013 | 93,237 | 39,740 | 730 | (65,60,60), 12, 8 | organizers | unary-iteration loaders (rung 3, ledger `20261202-223705-8e86`) |
| Oct 26 | `0a6b6c09a024` | 426,973,779.38 | 47.4823 | 20,961 | 4,455 | 429 | (4,255,128), 8, 5 | Vladislav Lavrentev | a new factorization (1,096 addresses instead of 3,976), 8-bit words, J = 5, bilinear loaders at 297 Toffolis each. 7.86× in one step |
| Oct 27 | `3425c15d0d53` (catalogue) | 355,065,066.08 | 47.5370 | 17,330 | 4,812 | 431 | (10,129,46), 8, 5 | AlekseiProvorov | C 128 → 46: inner preparation 9,423 → 5,093 |
| Oct 28–31 | `818c555adf4f` | 337,521,609.32 | 48.2561 | 16,266 | 4,168 | 430 | (8,143,60), 8, 5 | Heliosli and many | 8 groups; wire bits appear (5 CX at the start of every loader); refits take λ_eff from 48.77 to 48.26 |
| Oct 31–Nov 4 | `2b0173a2f320` | 312,417,142.68 | 47.0175 | 15,525 | 4,436 | 428 | (9,143,39), 8, 5 | Lera (compact groups), Syed Asad Ali (the C = 39 table), Agniv Banerjee | C 60 → 39–43 with λ_eff 47.0–47.1: "compact groups from the Hamiltonian" |
| Nov 4–5 | `9706e2c7ecff` | 303,854,940.78 | 46.8747 | 15,181 | 4,220 | 427 | (8,143,45), 8, 5 | Syed Asad Ali, maoxin123, Heliosli, milos | R 9 → 8; λ_eff reaches 46.87 |
| Nov 5–19 | `20a8ba69aae2` | 294,642,169.51 | 46.9216 | 14,706 | 4,022 | 427 | (8,143,44), 8, 5 | Syed Asad Ali (table), maoxin123 and others (loaders) | C 44; loaders 4,229 → 4,022 over two weeks |
| Nov 20 | `ec61af680c00` (catalogue) | 255,384,620.96 | 46.9321 | 13,436 | 3,468 | 405 | (9,127,46), 7, 5 | Danish Ali (ThemBones) | **7-bit words** and B = 127: Givens 2,250 → 1,950, words 40 → 35 qubits, inner scratch 303 → 287 (Q 427 → 405), loaders 4,022 → 3,468. −13.3% in one step |
| Nov 21–28 | `4f6de86b7d57` | 249,041,351.40 | 46.9116 | 13,108 | 3,304 | 405 | (9,127,46), 7, 5 | goodpjw2008, maoxin123, Ertuğrul Özer, Atakan Aldemir | loaders 3,468 → 3,304, a few Toffolis a day (3,414, 3,396, 3,375, 3,357, 3,346, 3,334, 3,315, 3,306, 3,304: catalogue) |
| Dec 2 17:51 | `a4db36c3dbf7` | 249,034,435.52 | 46.9103 | 13,108 | 3,304 | 405 | same | goodpjw2008, Ertuğrul Özer, jindata | weights only: −28 ppm in five days (rung 3, ledger `20261202-235440-3c49`) |
| Dec 2 17:24 | `a6f864cf6dea` | 244,318,102.78 | 46.8656 | 12,872 | 3,225 | 405 | (9,127,45), 7, 5 | Aaron Flouro's team | own table with C = 45 (inner −76, outer −2) and loaders 3,304 → 3,225 (−158 over two passes). −1.9% (rung 3, ledger `20261202-233946-dfa7`) |
| Dec 2 20:33 | `2464e562c0c9` | 244,309,440.86 | 46.8640 | 12,872 | 3,225 | 405 | same | goodpjw2008 | weights (rung 3) |
| Dec 3 02:16 | `7961b0d6d9ae` | 244,302,831.70 | 46.8627 | 12,872 | 3,225 | 405 | same | see §1 | weights (rung 3) |
| Dec 3 00:20 | not held | 244,302,381.40 (claimed) | 46.8626 | 12,872 | 3,225 | 405 | same | jindata | weights moved to the gates; not measured |

The catalogue dates `4f6de86b7d57` Nov 18 11:42, two days before the first 7-bit family and nine days before
anyone else reached 3,304 Toffolis; its own `first_seen` for it is Nov 29. We take the Nov 18 date as wrong.

Reading: three steps made the frontier (a small factorization with bilinear loaders, Oct 26; compact groups,
Oct 31 to Nov 5; 7-bit words, Nov 20). Since Nov 20 the shape has moved once (C 46 → 45) and Q_tot not at
all; everything else is loader Toffolis (3,468 → 3,225, 3.6% of T_tot) and weight refits (0.1% of λ_eff).

## 5. The best one taken apart (`7961b0d6d9ae`; its loaders are `a6f864cf6dea`'s)

### 5.1 Where the cost is

| | Toffolis | share | | qubits | share |
|---|--:|--:|---|--:|--:|
| loaders, 2 passes (simulated) | 6,450 | 50.1% | inner preparation scratch (formula) | 287 | 70.9% |
| inner state preparation (formula) | 4,137 | 32.1% | inner persistent | 43 | 10.6% |
| Givens rotations (formula) | 1,950 | 15.1% | outer persistent | 40 | 9.9% |
| outer state preparation (formula) | 335 | 2.6% | word registers J·brot | 35 | 8.6% |
| **T_tot** | **12,872** | | **Q_tot** | **405** | |

(rung 3, ledger `20261202-232800-d93b`; the split is `vqk verify`'s `resources`, identical to the official
verifier's.) The loaders' own scratch is 82 qubits, far under the 287 the inner preparation already
charges, so loader scratch costs no Q; what limits it is the 128-qubit cap per circuit.

### 5.2 The formula terms and what a shape change does (official model)

With N = 76, χ = 10, b2 = ⌈log₂B⌉ + 11, k = the inner QROAM's block exponent:

- inner T = [RC·⌈(B+1)/2^k⌉ + 2^k·b2] + [inverse: QR(RC, B+1) + (B+1) + 76 + b2] + 8⌈log₂(B+1)⌉
  = [405·8 + 16·18 = 3,528] + 553 + 56 = 4,137. **RC·⌈(B+1)/16⌉ = 3,240 is 78% of it.**
- inner scratch = ⌈log₂(RC·⌈(B+1)/2^k⌉)⌉ + (2^k − 1)·b2 + (⌈log₂(B+1)⌉ − 2) = 12 + 15·18 + 5 = 287.
  **(2^k − 1)·b2 = 270 is two thirds of Q_tot.**
- k is not free. Unconstrained, QROAM would take k = 6 here. The model lowers k until
  ⌈log₂(RC·⌈B/2^k⌉)⌉ + (2^k − 1)·b2 < brot·75. At brot 7 the bound is 525: k = 5 needs 569, so k = 4.
  At brot 8 the bound is 600 and k = 5 fits when b2 ≤ 18: T falls but Q becomes 697. This is why the 8-bit
  families all have B ≥ 129 (b2 = 19: k = 5 needs exactly 600, which is not < 600) and why every candidate
  in §3 with brot ≤ 8 has 287 to 321 temporary qubits while the 10- and 12-bit ones have 543 to 575.
- Givens = 2·75·(2·brot − 1). Outer ≈ 8⌈log₂(76 + RC)⌉ + two small QROAMs.

One change at a time around (9,127,45), brot 7, J 5, loaders held at 3,225 a pass (they would move too;
whether the accuracy gates still pass is not known for any row but the first):

| change | inner | Givens | T_tot | Q_tot | T·Q against the best |
|---|--:|--:|--:|--:|--:|
| none | 4,137 | 1,950 | 12,872 | 405 | 1.0000 |
| C 44 | 4,060 | 1,950 | 12,791 | 405 | 0.9937 |
| C 46 | 4,213 | 1,950 | 12,950 | 405 | 1.0061 |
| R 8 | 3,754 | 1,950 | 12,474 | 404 | 0.9667 |
| R 10 | 4,519 | 1,950 | 13,280 | 407 | 1.0368 |
| B 126 | 4,135 | 1,950 | 12,870 | 405 | 0.9998 |
| B 128 | 4,552 | 1,950 | 13,287 | 407 | 1.0373 |
| B 129 | 4,571 | 1,950 | 13,306 | 423 | 1.0797 |
| B 111 | 3,700 | 1,950 | 12,435 | 405 | 0.9661 |
| B 95 | 3,263 | 1,950 | 11,998 | 405 | 0.9321 |
| B 65 | 2,798 | 1,950 | 11,533 | 404 | 0.8938 |
| B 64 | 2,779 | 1,950 | 11,514 | 388 | 0.8570 |
| B 63 | 2,364 | 1,950 | 11,099 | 386 | 0.8218 |
| B 31 (brot 7) | 1,428 | 1,950 | 10,163 | 622 | 1.2126 |
| brot 6 | 4,137 | 1,650 | 12,572 | 400 | 0.9646 |
| brot 8 | 2,805 | 2,250 | 11,840 | 697 | 1.5830 |
| J 4 (19 loaders) | 4,137 | 1,950 | 12,872 | 398 | 0.9827 |
| J 6 (13 loaders) | 4,137 | 1,950 | 12,872 | 412 | 1.0173 |
| (18,63,23) | 2,404 | 1,950 | 11,141 | 387 | 0.8271 |
| (24,47,17) | 1,931 | 1,950 | 10,666 | 387 | 0.7918 |
| (36,31,11) at brot 6 | 1,407 | 1,650 | 9,838 | 364 | 0.6869 |

(`docs/dfthcsos/tools/shape_cost.py`; it reproduces 93,237 / 730 for the baseline and 12,872 / 405 here.)
T moves with C (81 per unit of C, 0.63%) and in steps of RC = 405 at every multiple of 16 in B + 1. Q moves
only when ⌈log₂B⌉ or k changes. One public data point on feasibility: jindata's notebook reports C = 44
on this table infeasible (best ε₂ 20.55 mHa) and C 46 → 45 infeasible on the older table (20.35 mHa).

### 5.3 The loaders (anatomy; all 15 reproduce the recovered words)

Every loader has 128 qubits: 11 selection, 5 words × 7 bits, 82 scratch, and one classical bit that every
HMR reuses. The 15 circuits hold 3,225 CCX, 537,422 CX, 3,587 X, 1,543 HMR, 41,829 classically controlled
Z and CZ, and nothing else: no Toffoli is conditional, so the count per shot is the written count
(`vqk profile`, loader 0: 245.0 per shot, 245 written). CX is 91.5% of the 587,606 instructions.

| k | Toffoli | cache products (→ scratch) | output products (→ word qubit) | Toffolis before the first HMR | HMR | CX | Z/CZ fix-ups | low address bits | nonzero Δ words | zero words in batch | GF(2) rank of the 35 Δ bits |
|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| 0 | 245 | 147 | 98 | 109 | 147 | 34,746 | 7,596 | 3 | 6,081 | 14 | 35 |
| 1 | 240 | 144 | 96 | 110 | 144 | 34,788 | 7,441 | 3 | 5,996 | 58 | 30 |
| 2 | 205 | 82 | 123 | 202 | 82 | 36,743 | 82 | 4 | 6,024 | 117 | 30 |
| 3 | 200 | 82 | 118 | 197 | 82 | 36,126 | 82 | 4 | 6,006 | 407 | 30 |
| 4 | 205 | 82 | 123 | 202 | 82 | 36,328 | 82 | 4 | 6,003 | 77 | 30 |
| 5 | 240 | 144 | 96 | 110 | 144 | 35,041 | 8,123 | 3 | 5,989 | 192 | 30 |
| 6 | 205 | 82 | 123 | 202 | 82 | 37,116 | 82 | 4 | 5,976 | 373 | 30 |
| 7 | 240 | 144 | 96 | 110 | 144 | 34,351 | 9,008 | 3 | 5,908 | 212 | 30 |
| 8 | 205 | 82 | 123 | 202 | 82 | 36,842 | 82 | 4 | 5,999 | 176 | 30 |
| 9 | 199 | 82 | 117 | 197 | 82 | 36,104 | 82 | 4 | 5,976 | 196 | 30 |
| 10 | 199 | 82 | 117 | 198 | 82 | 35,559 | 82 | 4 | 5,980 | 372 | 30 |
| 11 | 239 | 144 | 95 | 110 | 144 | 35,165 | 8,841 | 3 | 5,908 | 598 | 30 |
| 12 | 205 | 82 | 123 | 202 | 82 | 37,173 | 82 | 4 | 5,971 | 302 | 30 |
| 13 | 199 | 82 | 117 | 198 | 82 | 35,674 | 82 | 4 | 5,971 | 257 | 30 |
| 14 | 199 | 82 | 117 | 198 | 82 | 35,666 | 82 | 4 | 5,988 | 321 | 30 |
| sum | 3,225 | 1,543 | 1,682 | | 1,543 | 537,422 | 41,829 | | 89,776 | 3,672 | |

What each loader does, in instruction order:

1. **Wires.** Five CX, bit 5 → bit 6 inside each word register. On the chain, bit 5 ⊕ bit 6 of every word
   of the previous batch is a fixed function of the address, so after these CX five word qubits hold known
   address functions and the loader uses them as inputs. Measured two ways: the 35 Δ bits of loaders 1–14
   have GF(2) rank 30 as functions of the address, and loader 0 ends with two Toffolis straight from
   selection bits (x₀x₃, x₁x₃) into bit 6 of words 3 and 4. So a loader has 30 free output bits, not 35.
2. **Cache.** Toffolis whose target is a scratch qubit. They compute products of address functions: first
   monomials of single address bits (loader 0: 2 of the low bits, 24 of bits 3–7, x₈x₉), then products of
   two GF(2)-linear combinations of what is already cached. The linear combinations are formed in place on
   the selection qubits by CX and undone afterwards. Every cache qubit is erased by HMR, followed by Z and CZ
   conditioned on the outcome (for x₃x₄: `HMR q48 b0`, `CZ q3 q4 if b0`): HMR count = cache products = 1,543.
3. **Output products.** Toffolis whose target is a word qubit. Both controls are selection qubits holding a
   mixed linear form (cache entries plus low-bit functions); the product lands on one word qubit and CX
   spread it to the other output bits that need it. The median number of CX between two Toffolis is 130 to
   137 in the 3|8 loaders and 190 to 198 in the 4|7 loaders.

Two engines are mixed in one family:
- **Ten loaders split the address 4|7** (4 low bits; k = 2, 3, 4, 6, 8, 9, 10, 12, 13, 14): exactly 82 cache
  products, one per scratch qubit, computed once and measured out once at the end (82 fix-ups), then 117
  to 123 output products. 199 to 205 Toffolis.
- **Five loaders split it 3|8** (k = 0, 1, 5, 7, 11): 144 to 147 cache products on the same 82 scratch
  qubits. They do not fit at once, so cache qubits are measured out and reused as the loader goes (only about
  110 of the 240 Toffolis come before the first HMR; 7,400 to 9,000 fix-ups). 95 to 98 output products.
  239 to 245 Toffolis.

So **48% of the loader Toffolis (1,543 of 3,225 a pass) compute address-only features, not table data**, and
in the 4|7 loaders the cache size equals the scratch the 128-qubit cap leaves. Per unit of data: 215
Toffolis per loader, 43.0 per loaded word, 2.65 per address for all 75 words, 0.0050 per table bit
(1,219 × 525 bits). 3,672 of the 91,425 words are zero (4.0%); every Δ row is nonzero and distinct in every
loader, so no address is skipped.

Against the family it replaced (`a4db36c3dbf7`, 3,304 a pass, anatomy): the same cache counts loader by
loader (1,543); the whole gain is 79 fewer output products, 78 of them in the ten 4|7 loaders (123 to 131
each → 117 to 123) and one in loader 11. The new table was made for those loaders (its
NOTICE: "69 relations"), at the price of nothing in λ_eff (C fell at the same time).

An unverified numerical remark (arithmetic, not a measurement of how the loaders were built): half the
generic rank of a banks × columns × output-bits tensor over GF(2), n₁n₂n₃/(n₁+n₂+n₃−2), is 97 for the 3|8
loaders (153 × 8 × 30) against 95–98 measured, and 153 for the 4|7 loaders (77 × 16 × 30) against 117–123
measured. The older engines in §6 are nowhere near that figure.

## 6. The other design families (anatomy on the candidates in §3)

| family | example | Toffolis per loader | cache + output | notes |
|---|---|---|---|---|
| Unary iteration, the organizers' | `763e45073f57` (K 10, 119 qubits) | 3,974 = A − 2 | all into scratch; the words are written by CX | 3,974 HMR per loader. J = 9 variant `2993d8960313`: 9 loaders of 4,084 at 128 qubits, Q 742 |
| kickmix library lookups with SWAP networks | `dd817fe697bf` (65,60,30), 10 bits | ≈2,120 | — | the only candidate here with region marks, and they cover little: `vqk profile` on loader 0 gives 2,114 Toffolis, 88 of them inside `unlookup` (`binary_to_unary` 26, `lookup` 62), peak 102 live qubits of 112. Not analysed further (SWAP is not in the anatomy tool) |
| First bilinear engine (Oct 26) | `0a6b6c09a024` (4,255,128), 8 bits | 297, every loader | 72 + 225 | 123 qubits, 3 low bits, no wire bits, 1,080 HMR a pass, no recompute |
| Fewer words per batch | `1bac5943549b` J 4 (19 loaders), `bf84b1bb012a` J 3 (25 loaders) | 274; 257 | 89 + 185; 89 + 168 | saves 8 or 16 qubits of word register, costs 4 or 10 more loaders: worse than J 5 on the same table (§3) |
| 10-bit words, J 3 | `8a0061ae3cac` (10,120,54) | 376 (366 CCX + 10 CCZ) | 136 + 230 | fix-ups kept in classical bits (BIT_INVERT under PUSH_CONDITION); Q 690 because 10-bit words let the inner QROAM take k = 5 |
| 8-bit compact groups with wires | `818c555adf4f`, `5a56143079ef`, `2b0173a2f320`, `9706e2c7ecff`, `b5a922d802c9` | 258–312 | 75–84 + 183–228 | 5 wire bits (Δ rank 35 of 40); in four of the five the first four loaders cost 14 to 43 more than the rest |
| 8-bit 3\|8 engine | `20a8ba69aae2` (8,143,44) | 263–292 | 74–80 + 189–212 | 214,814 CX a pass, 40% of the 7-bit families' |
| 7-bit, mixed 3\|8 and 4\|7, recomputed cache | `a4db36c3dbf7`, `4f6de86b7d57`, the four `e0fba87a` candidates | 199–245 | 82 or 144–147 + 95–131 | §5.3 |

Every bilinear family erases its cache by HMR (HMR ≥ cache products everywhere), and in every family
analysed the written Toffoli count equals `vqk`'s count per shot: no conditional Toffolis. From Oct 26 to Dec 2 the output products per loader fell from 225 to about 112 while
the cache per loader rose from 72 to 82–147.

Factorization choices across the set (§3): λ_eff is 46.86 to 46.93 for every table since Nov 5 whatever the
shape, and 47.0 to 48.8 before; C is the knob that was turned (128 → 60 → 46 → 39–45); R stayed 8 to 10
and B 127 to 143 since Oct 28; nothing public is below B = 120 except the baseline's own B = 60.

## 7. `research.md`'s claims against these measurements

| claim in research.md | measured |
|---|---|
| §0, §1: public best = Flouro's bundle with goodpjw2008's v50 weights, λ_eff 46.863983, cost 244,309,440.86 | Confirmed to the cent at rung 3 (`2464e562c0c9`). It is no longer the best: `7961b0d6d9ae` is 244,302,831.70 (rung 3), and 244,302,381.40 is claimed (§1) |
| §1 table: (9,127,45): loaders 6,450, outer 335, inner 4,137, Givens 1,950, T 12,872; Q 83 + 35 + 287 = 405 | Confirmed, every term (rung 3) |
| §1 table: baseline 79,480 / 846 / 9,461 / 3,450; Q 90 + 96 + 544 | Confirmed (`763e45073f57` has the same shape and loaders; official model) |
| §2.1: λ_eff > 46.7862 for any accepted submission | Not contradicted: the lowest of 22 is 46.862715, 0.163% above. Not tested otherwise |
| §2.4, §3 "formula traps": B = 128 is +415 T; B = 65 is +16 Q over 64; B = 31 at brot 7 is +218 Q; brot 8 is +290 Q at B ≤ 128; 8-bit tables need B ≥ 129 | All confirmed with the official model (§5.2): +415 T (and +2 Q); 404 against 388; 622; 697; and all twelve 8-bit candidates in §3 have B ≥ 129 and 303–321 temporary qubits |
| §3 price list: (18,63,23) formula T 4,691, Q 387; (24,47,17) 4,216, 387; (36,31,11) at brot 6 3,388, 364 | Confirmed with the official model (2,404 + 337 + 1,950; 1,931 + 335 + 1,950; 1,407 + 331 + 1,650) |
| §0.5: public loaders ≈ 215 Toffolis per loader | 215.0 on average; in fact two kinds, 199–205 (ten) and 239–245 (five) |
| §0.5, T2: kickmix `gen_lookup` ≈ 1,217 per loader on the same table | Not built. Consistent with the unary rule measured on the baseline family: 3,974 = A − 2 at A = 3,976, so 1,217 at A = 1,219 |
| T2: split 7\|4 or 8\|3; cache of high-only and low-only functions; each Toffoli computes a product of two mixed forms into an output mask; cache erased by measurement | Confirmed by anatomy. Added detail: both splits occur inside the best family; the 3\|8 loaders overflow the 82 scratch qubits and recompute; the linear forms are built in place on the selection qubits |
| §2.3: "Measurement-based uncomputation of the feature cache is free …, so this is the whole cost" (the counting floor counts ANDs for table data) | The erasure is free (0 Toffolis after 1,543 HMR), but **computing** the cache is 1,543 of 3,225 Toffolis a pass (48%). A floor or a design that only counts output products misses half the bill |
| §2.4: "Loader scratch (82 qubits in public) never binds" | True for Q_tot (82 < 287). For T it shapes the loaders: the ten 4\|7 loaders use exactly 82 cache products, one per scratch qubit, and the five 3\|8 loaders push 144–147 cache products through the same 82 qubits by measuring them out and reusing them |
| T2 "wires": every public 7-bit family reads the previous batch through bit 5 ⊕ bit 6, 5 wires | Confirmed: 5 CX at the start of each of the 15 loaders, Δ rank 30 of 35. Also present in the 8-bit families since Oct 28–31 (`818c555adf4f`, `5a56143079ef`, `2b0173a2f320`, `20a8ba69aae2`: rank 35 of 40), absent in the Oct 26–28 ones |
| T6: "only 4% of words are exactly zero" | 3,672 of 91,425 = 4.0% |
| §5 milestones: Oct 26 (4,255,128) T 21,627, Q 421, λ 47.48, "J = 4→5" | The Oct 26 family we hold is T 20,961, Q 429, λ_eff 47.4823 at J = 5 (rung 1). 21,627 / 421 is not in the catalogue; it may be a J = 4 variant we do not hold |
| §5: Nov 13 maoxin123 T 14,706 (4,022 a pass) | The catalogue first shows 4,022 on Nov 17 (`37948c2d7bdf`); Nov 13 was 4,044–4,057. T 14,706 itself confirmed (`20a8ba69aae2`, rung 1) |
| §5: Nov 20 ThemBones (9,127,46) T 13,436, Q 405, 3,468 a pass; goodpjw2008 13,108, 3,304 a pass; Dec 2 Flouro 46.8656, 12,872, 405 | Catalogue agrees on the first; the other two confirmed (rung 1) |
| §5 "Usable starting points": the bundle's `submission.npz` holds `angle_words` 1219×75 | Not checked: we read only `U` and `W` shapes and the six official arrays. `index.tsv` column `npz_extra_arrays` lists any other array names per candidate |
| T7: J = 5 is optimal | Consistent with the two J = 4 / J = 3 families measured on the (10,129,46/60) tables (§6); not tested at 7 bits |

## 8. What we did not get to

- **jindata's weights** (the claimed best, 244,302,381.40): the notebook output would not download.
- **Rung 2** (our verifier, 64 shots per address, 3 salts) was run only on the way to rung 3, for
  `7961b0d6d9ae`, `2464e562c0c9`, `a6f864cf6dea` and the (9,127,46) runner-up `a4db36c3dbf7` (all four pass
  rungs 2 and 3). The other 18 candidates stop at rung 1 (every address once, one stream of outcomes).
  The four rung-3 runs took 35 minutes of wall time, nearly all of it waiting in the CPU queue.
- **501 of the catalogue's 523 families** were not downloaded; their numbers in §4 are the catalogue's.
- **Sources outside the catalogue**: the ThemBones generators dataset, Syed Asad Ali's portfolio, Ahmed
  Berat Özer's v8 components, anazemcev's (1,496,384) tables, Dmitrii Gluzdov's word tables, the starter kit
  and its JAX trainer, and the GitHub repos. None opened, so their licences are as `research.md` read them.
- **Notebook texts**: only jindata's was read. The design notes in §5 and §6 are from the instructions.
- **Licences per notebook**: taken from the catalogue's `licence_evidence`, not from the pages.
- **The loaders in more depth**: how the CX layers are scheduled, the "69 relations", which dead words were
  used, the reaction depth, and an all-outcome check (the anatomy uses outcome 0 everywhere; rung 3 samples
  64 shots per address).
- **The factorization itself**: sign structure of `W`, the tree, the gap to the λ_eff floor by term. The
  official metrics are all we computed.
- No generator was written and nothing was rebuilt.

## 9. Kit requests

1. **`vqk verify dfthcsos`: a hash that covers `submission.npz`.** `family_sha256` hashes the loaders only;
   `credits/README.md` names entries by it, and weight-only refits (most of the public set) collide. Print
   both a loader-set hash and a candidate hash (we used the catalogue's definition, top of this file).
2. **`tools/kfetch`: do not record a fetch that brought nothing, and do not let a pattern fetch satisfy a
   whole fetch.** Another agent's `kfetch output <notebook> '^receipt\.json$'` wrote `.fetched.json` into an
   empty directory; our later whole-output call returned that directory as cached. Also: `kaggle kernels
   output` exiting 0 with no files should be reported, and a nested archive that is not named `.zip`
   (`submission_zip.bin`) is not unpacked.
3. **A chain-aware loader profile.** `vqk profile angle_k_i.kmb --inputs zero --init "selection<A"` starts
   loader i > 0 from z = 0, which the verifier never does; with wire bits that is a different computation.
   Wanted: `vqk profile --family <dir> --k <i>` starting from batch_{i−1}(a).
4. **Per-Toffoli records for files without marks**: for each Toffoli its instruction index, controls,
   target, the target's register (or scratch), and whether the target was zero before, as JSON; and a `vqk`
   text dump, so the analysis does not need the kickmix command line. `loader_anatomy.py` is the prototype.
5. **`./ev run dfthcsos`**: put (N,R,B,C), brot, J, K and the T and Q splits at the top level of the result
   and in the ledger line (they are only inside `rungs.0.resources`); and a way to send several candidates
   through one queue slot (each rung ≥ 2 run waits on its own: four rung-3 runs waited about 9 minutes each).
6. **`vqk cost <dfthcsos dir>`**: the static per-loader table (Toffoli, HMR, CX, qubits) in one call.

Not kit, but it bit: the session scratchpad directory is shared by the three research agents, and two of
us wrote `fetch1.log` there.

## 10. The sweep of Dec 3 (the Phase 2 lane `dfthcsos`)

The public board moved from 33.62317 to 33.62341 during Dec 3. Five new dfthcsos files, all measured to
rung 3 with `./ev run dfthcsos data/public/dfthcsos/<id> --public --rung 3` on the claim as prediction; all
pass, and every claim holds to the last digit on all three salts.

| id | cost (rung 3) | × reference | λ_eff | weights by | where we got it | ledger id |
|---|--:|--:|--:|---|---|---|
| `2b50c5450c6a` | **244,297,118.60** | 13.7357 | 46.861619171 | goodpjw2008, "Past the One-Norm Kink" version 3 | his notebook (run Dec 3 15:11 UTC) and ozertuu's 33.62341 notebook | `20261203-104720-3f06` |
| `bc6b54db965d` | 244,297,358.41 | 13.7357 | 46.861665172 | goodpjw2008, version 2 | jinusun's and areebbb's 33.62340 notebooks | `20261203-104749-1c03` |
| `1a517055de45` | 244,298,424.42 | 13.7357 | 46.861869656 | goodpjw2008, version 1 | catalogue | `20261203-104353-e53f` |
| `1c3550fe83cd` | 244,302,381.39 | 13.7354 | 46.862628691 | jindata (the claim we could not download on Dec 2) | catalogue | `20261203-104435-8f8c` |
| `bca4e3aba705` | 244,302,386.40 | 13.7354 | 46.862629652 | 奶龙 (Kaggle `dennis6886`), per the catalogue | catalogue | `20261203-104507-9358` |

**What changed in them: the weights, nothing else.** All five carry Aaron Flouro's 15 loaders byte for byte
(the candidate id of each is reproduced from its `submission.npz` plus the loaders of `a6f864cf6dea`), and in
`submission.npz` only the arrays `W` and `H2_I` differ from his: the words, the tree and the shape are his.
T_tot 12,872 and Q_tot 405 are unchanged; only λ_eff moves. The invsqrt and dqi members of the four
33.62340 and 33.62341 submissions are `19ac00a3612d` and `3fb3bafb43fe`, which we hold.

**The one to build on is `2b50c5450c6a`.** Its author is clear (goodpjw2008; table and loaders Aaron
Flouro's team), and the license is stated by the author in the notebook's last cell: "This notebook and
its embedded weights are released under the Apache License, Version 2.0." By the notebook's own text,
versions 2 and 3 start from Aaron Flouro's own weights; only version 1 (`1a517055de45`) started from the
HW-32 weights `a15f8e88`, whose author two sources dispute, and `1c3550fe83cd` and `bca4e3aba705` are those
weights moved onto the gates. (goodpjw2008's text is a third source on that dispute: it names manwithacat
as the author of `a15f8e88` and ozertuu's dataset as a second place it was published. It is moot now.)
Against the base `a6f864cf6dea` it is −86 ppm; against `7961b0d6d9ae`, −23 ppm.

**Where the weights stand** (`docs/dfthcsos/tools/weights_diff.py`: our evaluation of the verifier's
formulas, which reproduces every official λ_eff below to 9 digits; the split of Λ is headroom.md §2.1):

| id | npz | exact zeros in `W` | squares with both signs | Λ − bound term = pos + sign excess | λ_eff above its floor (46.786180) |
|---|---|--:|--:|--:|--:|
| `a6f864cf6dea` (Flouro's own) | `9868aa69` | 0 | 29 of 405 | 0.940056 + 0.010347 | 1,698 ppm |
| `2464e562c0c9` (goodpjw2008 v50) | `91b65cdf` | 1,854 | 7 | 0.925233 + 0.005351 | 1,663 ppm |
| `7961b0d6d9ae` (HW-32) | `a15f8e88` | 5,188 | 1 | 0.914167 + 0.000525 | 1,636 ppm |
| `1c3550fe83cd` | `46cc05e7` | 5,188 | 1 | 0.913849 + 0.000525 | 1,634 ppm |
| `bca4e3aba705` | `aa79aabd` | 5,175 | 1 | 0.913861 + 0.000525 | 1,634 ppm |
| `1a517055de45` | `c3a2d3a4` | 56 | 1 | 0.905289 + 0.000000 | 1,618 ppm |
| `bc6b54db965d` | `6397f39e` | 2,214 | 0 | 0.902841 + 0.000000 | 1,613 ppm |
| `2b50c5450c6a` | `c2391a35` | 2,199 | 0 | 0.902290 + 0.000000 | 1,612 ppm |

- Seven refits in two days took 86 ppm. The sign excess is gone (every square is of one sign), E_gap is on
  its floor, both errors are within 4e-11 Ha of 20 mHa: what is left is `pos`, the positive eigenvalues of
  h₁′ (0.9023 Ha), and it has fallen by 0.038 Ha in all. One eigenvalue of h₁′ is now held at exactly zero
  (2.5e-14).
- jinusun's audit of version 2 found no feasible step from it (a KKT point of the fixed-word problem), and
  version 3 gained 0.98 ppm by moving along gauge rotations. **At these words λ_eff is finished to within a
  few ppm.** Lowering `pos` further means other vectors, which is the table lane's work.
- jinusun's receipt also gives the least error_2 over the weights at these words by number of copies: 19.584
  mHa at C = 45, 20.549 at C = 44, 21.965 at C = 43. So C = 44 misses the gate by 0.55 mHa at these words;
  one copy fewer would be worth 0.63% (81 Toffolis), more than all the refits together. Our own short
  probes agree with the C = 45 value (19.69 mHa with one-signed squares, 19.62 with free signs: headroom.md
  §3.1 and §3.4).
- The refit code is published in the notebook (its section 5, Apache-2.0): the model of λ_eff and the three
  gates on 1,143 × 1,143 Gram blocks, the smoothed continuation, the restoration onto the gates. Read, not
  run.

Not looked at in this sweep: the datasets (the catalogue has no row for them, and the best files have come
from datasets first), and the 21 other notebooks run on Dec 3 in `tools/pubnew`'s list.

## Tools written for this (all under `docs/dfthcsos/tools/`, none executes downloaded code)

`fetch_family.sh` (catalogue families through `kfetch`), `ingest.py` (hash, copy, record the source),
`score_catalogue.py` (prints the `./ev run … --public` commands with the catalogue's claim as hypothesis),
`build_index.py` (`index.tsv` and the table in §3), `write_credits.py` (`credits/dfthcsos/*.md`),
`catalogue_map.py` and `manifest_rows.py` (the catalogue's shapes and frontier), `shape_cost.py` (§5.2),
`loader_anatomy.py`, `family_anatomy.sh`, `anatomy_table.py` (§5.3, §6), `nbtext.py` (a notebook's cells as
text), `weights_diff.py` (§10: what differs between candidates on one word table).
