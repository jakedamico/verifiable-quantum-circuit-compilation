"""Write credits/dfthcsos/<id12>.md for every candidate in data/public/dfthcsos/index.tsv, in the
format of credits/README.md. Source, author, version and licence evidence come from the catalogue
manifest (manwithacat/vqcc-apache-public-circuits) and from _sources.tsv; measurements from index.tsv.
Run: .venv/bin/python -I docs/dfthcsos/tools/write_credits.py [<id12> ...] [--all]
With ids it writes those entries; without, only entries that have no file yet (an entry may have been
edited since); --all rewrites every entry. A rewrite keeps the Use line of the entry on disk: that line
belongs to the lane that builds on the file."""
import csv, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
DEST = ROOT / 'data/public/dfthcsos'
CAT = ROOT / 'data/public/_src/dataset/manwithacat/vqcc-apache-public-circuits'
OUT = ROOT / 'credits/dfthcsos'
man = {r['sha12']: r for r in csv.DictReader(open(CAT / 'manifest.csv', newline='', encoding='utf-8')) if r['task'] == 'chemistry'}
lines = [l for l in (DEST / 'index.tsv').read_text(encoding='utf-8').splitlines() if not l.startswith('#')]
rows = list(csv.DictReader(lines, delimiter='\t'))

# What we built on a candidate (credits/README.md, "Use"). Anything not listed is reference only.
USE = {
 'a6f864cf6dea': "built on by `gen/dfthcsos/base.cc`. Its 15 loaders are the generator's input, pinned by SHA-256, and are emitted again instruction by instruction (`gen/dfthcsos/replay.h`); every later change to our dfthcsos loaders replaces a range of these instructions. Its table, tree and words are the base's. The whole directory was the first base (ledger id 20261203-104834-8bba: parity, rung 2) and is still emitted by `--base a6f864cf6dea`; since the re-base of 2026-12-03 the weights come from `2b50c5450c6a`",
 '2b50c5450c6a': "built on by `gen/dfthcsos/base.cc`: the task's base since 2026-12-03 (the re-base after the sweep). Its `submission.npz` (goodpjw2008's version-3 `W` and `H2_I` on Aaron Flouro's `U`, tree and words) is the generator's factorization input, pinned by SHA-256 and copied as data; its 15 loaders are Flouro's (`a6f864cf6dea.md`), replayed instruction by instruction (ledger id 20261203-105053-4550: parity, rung 2)",
}

WHAT = {
 '7961b0d6d9ae': ("the public best we measured: Aaron Flouro's table and 15 loaders with the weights refit `a15f8e88`",
                  "Aaron Flouro's (9,127,45) 7-bit table and loaders (loader set `e0fba87a`, byte-identical to `a6f864cf6dea`) with `W`/`H2_I` refit at fixed words; "
                  "the refit stops 1e-6 Ha short of the error gates and 1e-5 Ha above the gap floor. Sources disagree on who made the refit: the catalogue names manwithacat "
                  "(Hedge Wizardry HW-32) and Areeb Ali's notebook v48; jindata's notebook names Ertuğrul Özer (dataset `ozertuu/quantum-sim-linalg-cache`)."),
 '2464e562c0c9': ("Aaron Flouro's table and loaders with goodpjw2008's weight refit (v50/v53)",
                  "Same loaders as `a6f864cf6dea`; weights refit by channel-gauge Givens rotations, SQP and Newton-CG (the notebook's words), sitting 4e-11 Ha under both error gates and 2e-11 Ha above the gap floor."),
 '5d914c6b6ba5': ("Aaron Flouro's table and loaders with Ertuğrul Özer's first weight refit", "Same loaders as `a6f864cf6dea`; weights only."),
 'a6f864cf6dea': ("Aaron Flouro's 33.62172 bundle: the (9,127,45) table and the 3,225-Toffoli loaders",
                  "Own 7-bit table (R,B,C) = (9,127,45), 1,219 addresses, J = 5, 15 loaders of 128 qubits. Bilinear GF(2) loaders: an address-feature cache (1,543 Toffolis a pass, erased by HMR) "
                  "and 1,682 output products; five loaders split the address 3|8 with a measured-and-recomputed cache, ten split it 4|7 with exactly 82 cache products; 5 wire bits per batch. "
                  "The NOTICE says: own table (69 relations, ThemBones-lineage parent) and own re-implementation of goodpjw2008's dead-word block synthesis. Netlists only, no generator."),
 'a4db36c3dbf7': ("the best (9,127,46) family: goodpjw2008's 3,304-Toffoli loaders with the last weight refit before the bundle",
                  "ThemBones-lineage (9,127,46) 7-bit table; loaders 3,304 a pass (same cache as the bundle, 79 more output products in the ten 4|7 loaders)."),
 '4f6de86b7d57': ("a (9,127,46) family at 3,304 Toffolis a pass (Atakan Aldemir's notebook)",
                  "Same loader structure and counts as `a4db36c3dbf7` on a neighbouring word table. The catalogue dates it 2026-11-18, before its own first sighting (2026-11-29) and before 3,304 was reached elsewhere (2026-11-27): treat the date as wrong."),
 '20a8ba69aae2': ("the best 8-bit family: (8,143,44), loaders 4,022 a pass",
                  "Syed Asad Ali's (8,143,44) 8-bit table with the 3|8 loader engine of maoxin123's line: about 75 cache and 190 to 212 output products per loader, 5 wire bits, far fewer CX (214,814) than the 7-bit loaders."),
 '9706e2c7ecff': ("best (8,143,45) 8-bit family", "8-bit table, loaders 4,220 a pass, cache about 76 and output about 201 to 220 per loader."),
 '2b0173a2f320': ("best (9,143,39) 8-bit family", "Syed Asad Ali's (9,143,39) table; loaders 4,436 a pass; uses PUSH_CONDITION blocks for the fix-ups."),
 '5c0321ddeaa8': ("best (9,143,40) 8-bit family", "Lera's compact-group table (9,143,40), loaders 4,509 a pass."),
 'b5a922d802c9': ("(9,130,46) at 8 bits (Leo Tang)", "A B = 130 table at 8 bits (B >= 129 keeps the inner QROAM at k = 4); loaders 4,376 a pass, 4 low address bits."),
 '818c555adf4f': ("best (8,143,60) 8-bit family", "The late-October compact-group shape (8,143,60); loaders 4,168 a pass; lambda_eff 48.26."),
 '5a56143079ef': ("best (10,129,46) J = 5 family", "saddamaditya-lineage (10,129,46) 8-bit table; 312 Toffolis per loader (84 cache + 228 output)."),
 '1bac5943549b': ("(10,129,46) with J = 4: 19 loaders", "Four words per batch: Q 423 instead of 431, but 19 loaders at about 274 Toffolis; costlier than J = 5 on the same table."),
 '78781f920240': ("(4,255,128) 8-bit family, cheapest loaders on that table", "The Oct 26 table (weights `a5eabd76`) with loaders 4,386 a pass."),
 '0a6b6c09a024': ("the first bilinear family: (4,255,128), 8 bits, J = 5 (Vladislav Lavrentev, Oct 26)",
                  "\"Bezout-Schur + 5-word QROM\": 297 Toffolis per loader (72 cache + 225 output products), 123 qubits, no wire bits. The design every later public loader descends from."),
 'bf84b1bb012a': ("(10,129,60) with J = 3: 25 loaders", "Three words per batch: Q 415, 25 loaders at 257 Toffolis; T 21,922."),
 '4af60d870d82': ("(4,333,128) 8-bit family (Magmucot, Oct 26)", "Largest B published; inner state preparation 12,159 Toffolis."),
 '8a0061ae3cac': ("(10,120,54) at 10 bits, J = 3 (Lera, Oct 29)", "10-bit words let the inner QROAM take k = 5: 575 temporary qubits, Q 690. Loaders 9,400 a pass with CCZ and classical-bit bookkeeping (BIT_INVERT under PUSH_CONDITION)."),
 'dd817fe697bf': ("(65,60,30) at 10 bits, J = 5: kickmix-library lookups", "Baseline vectors with C cut to 30; loaders built from kickmix's library (regions `unlookup`, `binary_to_unary`, SWAP networks), 31,807 Toffolis a pass."),
 '2993d8960313': ("(65,60,60) baseline shape with J = 9 (Leo Tang)", "Unary-iteration loaders, 9 circuits of 4,084 Toffolis at 128 qubits; Q 742."),
 '763e45073f57': ("the organizers' loaders with refit weights (Hassan Alghamoudi)", "Baseline shape (65,60,60), 12 bits, J = 8: 10 unary-iteration loaders of A - 2 = 3,974 Toffolis; only lambda_eff differs from the reference (49.2941 against 49.3013)."),
 '2b50c5450c6a': ("the public best of Dec 3: Aaron Flouro's table and loaders with goodpjw2008's version-3 weights",
                  "Same words and loaders as `a6f864cf6dea` (only `W` and `H2_I` of `submission.npz` differ). The notebook's refit replaces |w| in Lambda_2 by a smoothed absolute value and lets the "
                  "smoothing go to zero (so weights can cross zero), restores the three gates after every step, holds one eigenvalue of h1' at exactly zero as a fourth constraint (version 2) and "
                  "alternates with Givens rotations among the copies of one rank (version 3). By its own text versions 2 and 3 start from Aaron Flouro's own weights, not from `a15f8e88`. "
                  "Measured: no square carries both signs, the sign excess of Lambda is 0, 2,199 weights are exactly zero; all that is left above the lambda_eff floor (1,612 ppm) is the positive "
                  "eigenvalues of h1' (0.9023 Ha)."),
 'bc6b54db965d': ("Aaron Flouro's table and loaders with goodpjw2008's version-2 weights",
                  "Same words and loaders as `a6f864cf6dea`; weights only. Version 2 of the 'Past the One-Norm Kink' refit (one eigenvalue of h1' held at zero); 0.98 ppm above `2b50c5450c6a`."),
 '1a517055de45': ("Aaron Flouro's table and loaders with goodpjw2008's version-1 weights",
                  "Same words and loaders as `a6f864cf6dea`; weights only. Version 1 of the 'Past the One-Norm Kink' refit (smoothed one-norm continuation). By the notebook's own text it started "
                  "from the HW-32 weights `a15f8e88`, whose author two sources dispute; versions 2 and 3 (`bc6b54db965d`, `2b50c5450c6a`) do not."),
 '1c3550fe83cd': ("Aaron Flouro's table and loaders with jindata's slack-tightened weights",
                  "Same words and loaders as `a6f864cf6dea`; weights only: the HW-32 weights `a15f8e88` moved onto the gates (the slack of 1e-6 Ha on the errors and 1e-5 Ha on the gap spent). "
                  "The same 5,188 exact zeros as `a15f8e88`. The claim we could not download on Dec 2."),
 'bca4e3aba705': ("Aaron Flouro's table and loaders with a slack-tightened refit of the HW-32 weights (dennis6886's notebook)",
                  "Same words and loaders as `a6f864cf6dea`; weights only, 5,175 exact zeros against 5,188 in `a15f8e88`: a small refit of those weights, 0.02 ppm above `1c3550fe83cd`."),
}

AUTHOR = {
 'a6f864cf6dea': "Aaron Flouro and team (Kaggle `aaronflouro`): the bundle dataset (2026-12-02 17:24 UTC) is the first public copy. The catalogue credits Ertuğrul Özer's notebook (17:35 UTC), which republished the same bytes",
 '7961b0d6d9ae': "table and loaders: Aaron Flouro and team (Kaggle `aaronflouro`). Weights `a15f8e88`: disputed between sources, manwithacat (Hedge Wizardry HW-32, per the catalogue) or Ertuğrul Özer (Kaggle `ozertuu`, per jindata's notebook)",
 '2464e562c0c9': "table and loaders: Aaron Flouro and team (Kaggle `aaronflouro`). Weights: goodpjw2008 (Kaggle `goodpjw2008`)",
 '5d914c6b6ba5': "table and loaders: Aaron Flouro and team (Kaggle `aaronflouro`). Weights: Ertuğrul Özer (Kaggle `ozertuu`)",
 '2b50c5450c6a': "table and loaders: Aaron Flouro and team (Kaggle `aaronflouro`). Weights: goodpjw2008 (Kaggle `goodpjw2008`), version 3 of the notebook 'QCC | Past the One-Norm Kink'",
 'bc6b54db965d': "table and loaders: Aaron Flouro and team (Kaggle `aaronflouro`). Weights: goodpjw2008 (Kaggle `goodpjw2008`), version 2 of the notebook 'QCC | Past the One-Norm Kink' "
                 "(titled LB 33.62340 then). We hold the bytes from jindata's and Areeb Ali's notebooks, which republished them; jindata's receipt names the source archive "
                 "`/kaggle/input/qcc-past-the-one-norm-kink-lb-33-62340/submission.zip`, and goodpjw2008's version-3 text gives this lambda_eff and cost for version 2",
 '1a517055de45': "table and loaders: Aaron Flouro and team (Kaggle `aaronflouro`). Weights: goodpjw2008 (Kaggle `goodpjw2008`), version 1 of the notebook 'QCC | Past the One-Norm Kink', "
                 "started from the HW-32 weights `a15f8e88` (author disputed, see `7961b0d6d9ae`)",
 '1c3550fe83cd': "table and loaders: Aaron Flouro and team (Kaggle `aaronflouro`). Weights: jindata (Kaggle `jinusun`), from the HW-32 weights `a15f8e88` (author disputed, see `7961b0d6d9ae`)",
 'bca4e3aba705': "table and loaders: Aaron Flouro and team (Kaggle `aaronflouro`). Weights: 奶龙 (Kaggle `dennis6886`) per the catalogue, from the HW-32 weights `a15f8e88` "
                 "(author disputed, see `7961b0d6d9ae`)",
}
# Licence text where we read it ourselves (the default below quotes the catalogue).
GOODPJW = ("Apache-2.0, stated by the author: the last cell of the notebook (source read 2026-12-03, title 'QCC | Past the One-Norm Kink | LB 33.62341') says "
           "\"This notebook and its embedded weights are released under the Apache License, Version 2.0. The third-party components keep their notices and attributions above.\" "
           "The table and loaders come from Aaron Flouro's Apache-2.0 bundle (`src-flouro-bundle.md`)")
LICENSE = {
 '2b50c5450c6a': GOODPJW,
 'bc6b54db965d': GOODPJW + ". That statement was read in version 3 of the notebook; version 2's page was not read, and Kaggle's default for a public notebook is Apache-2.0",
}
CLAIM = {
 '2b50c5450c6a': "the notebook's receipt.json claims 244,297,118.60",
 'bc6b54db965d': "Areeb Ali's chemistry-verification.json and jindata's receipt.json claim 244,297,358.41",
}
RETRIEVED = {s: '2026-12-03' for s in ('2b50c5450c6a', 'bc6b54db965d', '1a517055de45', '1c3550fe83cd', 'bca4e3aba705')}
USE = {
 '1a517055de45': "studied and measured, reference only (its weights descend from `a15f8e88`; `2b50c5450c6a` is cheaper and does not)",
 '1c3550fe83cd': "studied and measured, reference only (its weights descend from `a15f8e88`)",
 'bca4e3aba705': "studied and measured, reference only (its weights descend from `a15f8e88`)",
}
OUT.mkdir(parents=True, exist_ok=True)
only = [a for a in sys.argv[1:] if not a.startswith('--')]
written = 0
for r in rows:
    cid = r['candidate_sha256']
    s = cid[:12]
    if only and s not in only:
        continue
    if not only and '--all' not in sys.argv and (OUT / f'{s}.md').exists():
        continue
    m = man.get(s, {})
    title, what = WHAT[s]
    srcs = [x.split(' | ') for x in r['sources'].split(' || ')]
    loaders = r['loader_sha256'].split(';')
    src_lines = []
    if m:
        src_lines.append(f"{m['source_notebook_url']} (notebook version {m['source_notebook_version']}, {m['public_since'] or m['release_date']}; "
                         f"output path `{m['output_path']}`), as recorded by the catalogue")
    for u, inner, ver, auth, date in srcs:
        src_lines.append(f"{u} (`{inner}`, {ver})")
    if s == 'a6f864cf6dea':
        src_lines = [x for x in src_lines if 'aaronflouro' in x] + [x for x in src_lines if 'aaronflouro' not in x]
    also = [a for a in (m.get('also_found_in') or '').split(';') if a]
    # The Use line belongs to whoever builds on the file: keep the one an existing entry has.
    use = USE.get(s, 'studied and measured, reference only')
    if (OUT / f'{s}.md').exists():
        kept = [l for l in (OUT / f'{s}.md').read_text(encoding='utf-8').splitlines() if l.startswith('- **Use**: ')]
        use = kept[0][len('- **Use**: '):] if kept else use
    lic = [LICENSE[s]] if s in LICENSE else []
    if s not in LICENSE and any('aaronflouro' in x[0] for x in srcs):
        lic.append("Apache-2.0, stated by the dataset aaronflouro/vqcc-33-62172-bundle (Kaggle licence field `apache-2.0`, and its NOTICE.txt)")
    if m and s not in LICENSE:
        lic.append(f"Apache-2.0 per the catalogue (dataset licence field `apache-2.0`; its evidence for this entry: \"{m['licence_evidence']}\"). We did not read the notebook page ourselves")
    text = f"""# {s} — {title}

- **File**: `data/public/dfthcsos/{s}/` ({len(loaders)} loaders `angle_k_0..{len(loaders) - 1}.kmb` and `submission.npz`), {int(r['bytes']):,} bytes
- **SHA-256**: candidate id `{cid}` (SHA-256 of the lines "<file name>\\t<file SHA-256>\\n", sorted by name; equals the catalogue's family hash).
  `vqk verify dfthcsos` prints `family_sha256` `{r['loaders_family_sha256']}` (the loader circuits only; shared by every candidate with these loaders).
  `submission.npz`: `{r['npz_sha256']}`
{chr(10).join(f"  `angle_k_{k}.kmb`: `{h}`" for k, h in enumerate(loaders))}
- **Author**: {AUTHOR.get(s) or (m.get('author') or srcs[0][3])}{('. Lineage per the catalogue: ' + m['core_author']) if m.get('core_author') else ''}
- **Source**: {src_lines[0]}, retrieved {RETRIEVED.get(s, '2026-12-02 (local; 2026-12-03 UTC)')}.
  Also in: {'; '.join(src_lines[1:] + also) or 'none recorded'}
- **License**: {'; '.join(lic)}
- **Use**: {use}
- **Measured**: Q {r['Q_tot']}, Toffoli {float(r['T_tot']):,.0f} per shot ({float(r['T_loaders']):,.0f} loaders, {r['T_inner']} inner, {r['T_givens']} Givens, {r['T_outer']} outer), lambda_eff {float(r['lambda_eff']):.6f},
  cost {float(r['cost']):,.2f}, {float(r['ratio']):.4f}x the reference (rung {r['rung']}, ledger id {r['best_ledger_id']}){('; the catalogue claims ' + format(float(m['local_task_score']), ',.2f')) if m else '; ' + CLAIM.get(s, 'the NOTICE claims 244,318,102.78')}
- **What it is**: {what} Shape (N,R,B,C) = ({r['N']},{r['R']},{r['B']},{r['C']}), {r['brot']}-bit words, J = {r['J']}, {r['K']} loaders of at most {r['loader_qubits']} qubits, {r['A']} addresses.
"""
    (OUT / f'{s}.md').write_text(text, encoding='utf-8')
    written += 1
print(written, 'credits written to', OUT)
