# Phase 2 brief 1 (role `dqi`): the 900-qubit public best as our own generator, counted, then descended

You are a Phase 2 lane of Jake's entry in Google Quantum AI – Verifiable Quantum Circuit
Compilation (Kaggle), task B2 dqi: a Reed–Solomon syndrome decoder over GF(2¹²),
(m, n, b, r) = (4095, 70, 12, 2016), up to 35 errors. Given the 70 syndrome registers
`S0..S69` (840 qubits) and the classical record `E0..E4094`, the circuit applies the phase
`(−1)^(Σ_j popcount(e_j & E_j))`, restores every S bit and leaves every other qubit at zero.
Cost `R(ε+) × Q² × T` over 102,400 shots; one failed shot costs 0.46%. Your worktree is
`~/code/vqcc-dqi`, branch `dqi`. Work by the `vqcc-lane` skill. Read `CLAUDE.md`, `PLAN.md`
sections 2 to 5, `kit/README.md`, then `docs/dqi/headroom.md` (the map this brief comes from)
and `docs/dqi/public.md` (the public set, measured). A second session, role `dqi2`, works
`docs/dqi/brief-2-kernels.md` at the same time; the split is in "Out of scope".

## The family, and why it was chosen

Family P of headroom.md (sections 3.1, 3.2 and 4). The public best is `3fb3bafb43fe`: Q 900,
316,112 Toffolis a shot, 305.02e9 on a clean draw (80.12 times the reference), about 306.0e9
expected, because it fails 0.5 to 0.9 shots per draw (rung 3, ledger `20261202-231823-f6b9`).
It is Konrad's rewrite of Tony Li's decoder `4b5721411adc`. Both are **netlists**: 132M
instructions, no region marks, permuted qubit numbers, and the optimizer that produced the
decoder was never published.

headroom.md's finding is that this architecture is near its floor (two triangles of field
products each way, section 2.1) and that every design outside it loses (section 3.3). So the
task is won or lost inside this circuit, and we do not have it: our only DQI circuit is the
reference, 80 times worse. This lane gets it, as a generator, in two days, and then makes it
ours region by region. Everything else in the map (the kernel lane's results, the reverse
premium, the convert, the width, an exact variant) needs a generator of this circuit to act on.

## Hypothesis and predicted cost

1. A C++ generator re-emits `3fb3bafb43fe` with the same SHA-256. **Predicted: 305.0e9 to
   307.7e9 by draw at rung 3** (0, 1 or 2 failed shots; T 316,109 to 316,115), 79.4× to 80.1×.
   Chance 0.9 within 2 days.
2. The netlist can be cut into kernel instances that cover at least 80% of its Toffolis:
   about 3,200 products of GF(2¹²) at 42, about 900 products of GF(2²⁴) at 99 or their fused
   pairs, about 100 divisions and inverses (headroom.md 1.2; estimates, which this lane
   measures. For comparison, Matt Liston's 889-qubit file has 3,430, 486 and 380 fused pairs
   by any-context's census of his generator). Chance 0.5: the only public estimate of this job,
   by a team that looked at the same file, is "blob decode 1-2 weeks, re-emit 2-4 weeks"
   (any-context's log, Dec 1).
3. With stages or kernels replaced by ours: **T 306k to 314k at Q 900, 295.3e9 to 303.0e9
   clean (80.7× to 82.8×)**. The arithmetic: synthesis at its list price 663 × 42 = 27,846
   for 33,094 (−5,248), unsynthesis at Rithvik Redrouthu's 37,058 for 39,997 (−2,939),
   unextract at ThemBones' 61,286 for 62,845 (−1,559), and the reverse premium of headroom.md
   1.3 cut by a quarter (−4.5k). The four sum to −14.2k; they come from three different
   lines and will not all fit this decoder, so I predict −2k to −10k. Chance 0.4 for 1% or
   more, 0.15 for 3%.

The lane's target is 300e9 or better, expected, on 20 draws' worth of shots.

## Starting point

| What | Where | License |
|---|---|---|
| The public best | `data/public/dqi/3fb3bafb43fe.kmb` (1.01 GB); source dataset `konradbhopenottaken/qcc-light-mu-selector-dqi` | Apache-2.0 (`credits/dqi/3fb3bafb43fe.md`) |
| Its base decoder and build sources: stages as KMX text, the selector and the four fused-product sites as readable Python with their formula tables | `data/public/dqi/4b5721411adc.kmb`; `data/public/_src/dataset/tonylica/quantum-ai-32-85306-task-generators/quantum-ai-32-85306-task-generators.zip.d/dqi/` (`stages.json`, `decoder/*.kmx.xz`, `selector.py`, `arithmetic.py`, `d16/`). Read as text; never run | Apache-2.0 (`credits/dqi/4b5721411adc.md`, `src-tonylica-generators.md`) |
| The parent design with 8,921 region marks, the file to learn the stages from | `data/public/dqi/2c043a9afc55.kmb` (team ThemBones, Q 901, 343,998); its kit: `data/public/_src/dataset/danishlynxthembones/vqcc-thembones-milestone-generators/vqcc-thembones-milestone-generators.zip.d/dqi/` (`kit/kv_unfused5/playbook/kit/decoder/`, `tools/`). Read as text; never run | Apache-2.0 (`credits/dqi/2c043a9afc55.md`, `src-thembones-notebook.md`); its NOTICE carries Syed Asad Ali's, who is named first in our credits |
| The cheapest public synthesis and unsynthesis (27,846 and 37,058), with generator source | `data/public/dqi/175a61e31f5a.kmb` (Rithvik Redrouthu, Q 890); `data/public/_src/dataset/rithvikredrouthu/qcc-milestone-generators/` (only the README is on disk: fetch `dqi/` with `tools/kfetch dataset rithvikredrouthu/qcc-milestone-generators`) | Apache-2.0 (`credits/dqi/175a61e31f5a.md`) |
| The safest public line (no failed shot in 7 draws), 889 qubits, 333,238, **with readable generator source**: the fallback base | `data/public/dqi/3c03fa53dd86.kmb` (Matt Liston); `data/public/_src/dataset/mliston/vqcc-milestone-generators-32-30740/` (READMEs on disk; fetch the generator with `tools/kfetch dataset mliston/vqcc-milestone-generators-32-30740`) | Apache-2.0 (`credits/dqi/3c03fa53dd86.md`, `src-mliston-generators.md`) |
| What another team already measured on these files: the stage table of the frontier lineage, the census of Liston's generator, where the frontier's lead comes from ("a re-emitted conversion (474 / 406 field products against 724 / 722) and a synthesis with one inversion per node"), which local levers are closed | `data/public/_src/github/any-context/kaggle-google-quantum-ai/notes/EVO_LOG.md`, runs 20, 32 to 35, 47, 50 and 51. Read it before M3 | Apache-2.0 (`credits/dqi/src-any-context-notes.md`); their results, not ours |
| The phase cut of the public best, its per-instruction tables | public.md §5.1; `runs/dqi/public/3fb3bafb43fe/phases/` (redo: `build/clang-release/gen_dqi_phases data/public/dqi/3fb3bafb43fe.kmb <dir>`); `docs/dqi/tools/stage_texture.py`, `steps.py` | ours |
| Failing inputs already found | `runs/dqi/20261202-231823-f6b9/repro_*.json` (four), `runs/dqi/20261202-234653-4033/` (one, base decoder) | ours |
| The architecture on field elements, exact at every weight | `docs/dqi/tools/cf_model.py` | ours |
| Reading and writing circuits | `kit/circ.h` (`load_circuit`, `Cursor`, `OpRef`, `save_kmb`), used by `gen/dqi/dump.cc` and `gen/dqi/phases.cc` | ours |

What "our own generator" means here (question 1 of headroom.md section 5, open to Jake; go
with this until he says otherwise): `gen/dqi/replay.cc` reads the licensed public file,
re-emits it instruction by instruction, and replaces named instruction ranges with code of
ours. With no replacement it emits the public bytes exactly. The public file is an input by
SHA-256, credited; every replacement is instruction-level code of ours with a proof.

## Plan

Each milestone ends in a measurement. Write the prediction in the ledger first (`./ev run`
needs `-H` and `-p`). A full verify of this circuit is 12 s at rung 1 and about 3 minutes a
salt at rung 3 with 16 GB; queue it, one circuit per job.

**M1 (day 1). Replay.** `gen_dqi_replay emit out.kmb --from data/public/dqi/3fb3bafb43fe.kmb`
with no replacement. Measure: SHA-256 equal to the source's; `./ev run dqi out.kmb --rung 1
-p 3.0502e11`. Then the same for `4b5721411adc`. If byte equality fails on an encoding
detail, find it; equal instruction sequences are the fallback, said so in the lane notes.

**M2 (day 2). Rung 3 and the rate.** `./ev run dqi out.kmb --rung 3 -p 3.064e11` (the worst of
three salts will most likely have one failed shot). Then 2,048,000 shots of our verifier on
two salts. Measure: failed shots per 102,400; it should be 0.5 to 1.1. This is the lane's
yardstick: every later variant is ranked by cost at zero failures times the expected R at its
measured rate (`docs/dqi/tools/floors.py` has the formula), never by one draw.

**M3 (days 3 to 4). The region map.** Cut the stream into the 15 phases of public.md §5.1 and
then into kernel instances. A kernel instance in this netlist is a run of CX that gathers two
parities, one CCX, the mirrored CX, repeated 42, 99, 70 or 84 times with a shared pair of
operand words, closed by HMR and CZ fix-ups, or run inside the bank with no measurement
(Tony Li's `arithmetic.py`, `product_term`, is the exact shape of his four fused sites; the
other stages show it in their KMX text). Recognize by shape, confirm each recognized
instance by simulation (the instance's ANDs span the product of two 12- or 24-bit words under
some pair of GF(2)-linear maps). Measure: the census, by phase: products of K, products of L,
fused blocks, inverses, divisions, zero tests, and the Toffolis left unexplained. Target: at
least 80% explained. Publish it as a table in the lane notes and correct headroom.md 1.2
with the measured counts.

**M4 (day 5). Where a failure happens.** For each failing input in hand and each new one from
M2: compare the bank at mirror points of the forward and reverse passes. The first mirror
point, going outward from the scan, where the two disagree brackets the fault. Phase 1 tried
this with `gen/dqi/seams.cc` (it prints every qubit before chosen instructions; 7 s a run)
and found that it cannot be done bit by bit at window boundaries: even on passing inputs the
return trip does not reproduce the forward trip's states in the same layout (headroom.md
1.5). So it needs M3 first: the exact mirror instructions of each stage and which qubit
holds which word there. Measure: a table
of failing inputs by weight, stage and kernel. Expected: zero divisors of GF(2²⁴) in
inverses and divisions (Konrad's notebook says 10 of his 11), weights ≤ 17 apart. This
decides whether an exact variant is a few guards or a redesign, and it prices question 2 of
headroom.md section 5 for Jake.

**M5 (days 6 to 7). The first replacement.** Replace one class of kernel instance, all its
occurrences, by code of ours that computes the same map on the same wires: start with the
plain 42-AND product re-synthesized from our own table (no gain expected: this proves the
replacement machinery). Measure: equal cost at rung 1, equal failure count on the M2 shots.
Then take the first kernel `dqi2` delivers (brief 2, M5) and substitute it everywhere;
predicted gain is that kernel's saving times its census count.

**M6 (week 2). The synthesis stage.** The frontier's synthesis costs 33,094 against the list
price 27,846, which Rithvik Redrouthu's file reaches exactly. Read his generator and the
kit's `exp/decoder/synthesis.py` for how; find what the frontier's 4,621-Toffoli head and
1,173-Toffoli tail (public.md §5.6) do that the plain triangle does not, and whether the
plain triangle fits this decoder's layout. Predicted: −3k to −5k forward, and up to −2.9k in
unsynthesis. Each step is an `./ev run` to rung 2 with its predicted cost.

**M7 (week 2 to 3). The reverse premium** (family R, headroom.md 1.3 and 3.2): the 35 head
recoveries in unsynthesis and the scale chains in unextract. Candidates, each priced before it
is built: a division over K where one head coordinate is known from a leading coefficient;
corrections of degree 3 run under the measured bit; the carried scale. Predicted −2k to −8k.

**M8, standing.** Families C (convert), N (width: an ILP over keep-or-recompute, possible once
M3 names the values) and E (an exact variant for the safety pick, if Jake wants one). Take them
in the order the level table of your lane notes gives.

Rung 3 on at least 8 salts before anything is offered to the integrator: a DQI candidate is
judged by its rate.

## Kill criteria

- M1 not byte-exact and not instruction-exact by day 2: stop, write why, ask the kit owner
  (the format is the kit's).
- M3 explains under 60% of the Toffolis by day 5: the netlist is not readable enough to
  descend into. Keep the replay as the circuit we submit, say so in the inbox, and switch to
  family G of headroom.md: an instruction-level generator of our own from Matt Liston's
  readable 889-qubit source (313.7e9, 2.8% behind; rebuilt by two outside parties), with the frontier's conversion as the thing to re-derive on it (worth 1.5% past
  the frontier if it fits in 889 qubits). ThemBones' own chain cannot be rebuilt from its
  dataset (7 inputs missing, per any-context) and Rithvik Redrouthu's build needs about 40 GB
  of memory; this machine has 22.
- After M5 to M7, no variant better than the replay by 0.5% in expected cost by the end of
  week 3: hold the replay as our DQI circuit, write `DRY` in the inbox with the level table.
- A variant whose rate on 2,048,000 shots is above 1.5 failed shots per 102,400: drop it,
  whatever its Toffoli count.

## Out of scope (the other session owns it)

- Searching for multiplier, fused-kernel, inverse or division formulas: `dqi2`
  (brief 2). You consume its kernels (M5) and you give it the census (M3) and the exact
  shapes of the netlist's fused blocks; do not run solver searches yourself.
- Any decoder outside this architecture (headroom.md 3.3 closes them; B2 is a probe Jake
  may assign to a third lane).
- Submissions: the integrator.

## What to land, and when

- Day 1: `gen/dqi/replay.cc`, lane notes `docs/dqi/lane-dqi.md` with the level table.
- Day 2: the rate table. Day 4: the census, and the correction to headroom.md 1.2.
- Day 5: the failure table. After that: every replacement that passes rung 2, at once, with
  its proof; credits for any public source a replacement is built on (`credits/dqi/`).
- Tools you build (the recognizer, the seam comparison) as files of your own under `kit/` or
  `gen/dqi/`, landed the day they work, so `dqi2` and the integrator have them.
