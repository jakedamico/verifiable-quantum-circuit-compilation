# B1 invsqrt: research report

Written Dec 2 2026 (research only: no circuits written, nothing built or run in
this repo). Evidence tags used below:

- **[read]** the source itself was read (section named);
- **[catalogue]** taken from the public circuit catalogue `manwithacat/vqcc-apache-public-circuits`, `manifest.csv` (downloaded Dec 2 2026), which records each public file's SHA-256, author and the official-verifier cost its maintainer measured;
- **[own arithmetic]** computed here (small Python, formulas given);
- **[unread: abstract]** / **[unread: secondary]** only the abstract, or another document's summary, was read.

## 0. What this changes in the plan

1. **The public frontier is 60,127.79 at 36 qubits, not 60,640 at 44.** The best
   public file on Dec 2 17:35 UTC is `19ac00a3612d` (Ertuğrul Özer), 36 qubits,
   60,127.79 **[catalogue]**, i.e. 34.54× the reference and C = 1,670.2
   **[own arithmetic]**. 44 qubits was Syed Asad Ali's line in mid-November
   (75,170.62) and 60,639.93 was a 37-qubit file (Nov 29). The frontier fell
   0.85% in the last three days by polishing alone. PLAN §2's B1 numbers should
   be replaced.
2. **The whole frontier is one design family ("family C"), and its generator
   source is public.** Team ThemBones' Apache-2.0 dataset
   `danishlynxthembones/vqcc-thembones-milestone-generators` holds the family-C
   generator (a fork of Syed Asad Ali's), including an exact integer model of the
   whole chain and the angle LP (`invsqrt/src_dq18c/invsqrt_sw_model.py`) **[read]**.
   The GitHub repo `any-context/kaggle-google-quantum-ai` drives that generator,
   has a full-domain liveness toolkit, own 37-qubit stage builders and a long
   floors analysis **[read]**. Whether we build on any of it is Jake's call
   (CLAUDE.md: public circuits are reference material); as a specification it
   saves the Phase 1 decode.
3. **PLAN §5's B1 note ("normalization, the initial guess, Newton, phase precision
   allocation") points at closed families.** Newton, Horner polynomials, wide
   tables, CORDIC and digit-recurrence 1/√ all lose on this cost function because
   they hold two or three ~26-bit registers at once (≥ 62 qubits). Every public
   circuit since Nov 12 is "normalize, short in-place square root, divide"
   (section 5).
4. **There is no phase-gradient trick in kickmix.** The gate set has no H and no
   Z-basis measurement, so no superposition and no catalyst state can exist; every
   fine phase is a priced `Z_POW`. Rotations are 236 of the frontier's 1,670
   Toffoli-equivalents (14%).
5. **The exchange rate:** at the frontier one qubit is worth C/Q = 46.4
   Toffoli-equivalents; one Toffoli is 0.06% of the cost; one qubit is 2.78%
   **[own arithmetic]**. A 1% gain on invsqrt moves the overall score by 1/3%,
   and the $10k single-task prize goes to the best *selected* invsqrt.

## 1. The task in one paragraph

Build a kickmix circuit with exactly one named register `x` of 22 distinct
qubits (little-endian) that, for every integer x in [1, 3,133,452], maps
|x⟩|0…0⟩ to e^{2πi/√x}|x⟩|0…0⟩: x restored, every other qubit back to 0, and the
tracked phase θ (in turns, mod 1) within tol(x) = 2^-24/√x turns of 1/√x. The
verifier (`verify_submission_invsqrt.py`) runs **every** x, 64 shots each
(200,540,928 shots, measurement outcomes seeded by SHA-256 of the `.kmb` plus a
salt) and allows **zero** failures; it compares phases in units of 2^-64 turn
(target = round(2^64/√x), tol = ⌊2^40/√x⌋ units) **[read]**. The tolerance is
relative: 2^-24 turn at x = 1 (where the target is 0 mod 1) down to 3.37e-11 turn
(2^-34.79) at x = 3,133,452 **[own arithmetic]**. Cost = Q × C with Q =
`circuit.num_qubits` (every allocated index counts, so labels must be compact) and
C = mean Toffoli-like gates per shot (CCX, CCZ, CSWAP, each counted only in shots
where its classical condition holds) + T/4, where T includes the rotations: each
`Z_POW` whose angle is not a multiple of 1/8 turn costs 0.56·log2(1/ε) + 5.3 T with
ε = π·m/n_rot, m the smallest (tol − |error|) over all 200M shots in absolute turns
and n_rot the mean rotation count per shot **[read]**. So rotations get cheaper
only by having fewer of them or a larger absolute margin, and the margin is a single
worst point over the whole domain. The baseline (Newton–Raphson,
`nr_reference_circuit.py`) spends Q 260 × (7,735 Toffolis + 37 rotations at 6.82 each
+ 1 T) = 2,076,774; its Toffolis split 3,874 compute / 3,861 uncompute, the compute
side being Horner 1,071, ×M 1,043, ×y0 867, square 442, denormalize 300, normalize
120 **[read: `runs/invsqrt/20261202-222628-57a8/result.json`; any-context
`notes/E3_INVSQRT.md` §2]**. The public best spends Q 36 × (≈1,434 Toffolis +
33 rotations at ≈7.15 each + 1 T) ≈ 60,128 **[catalogue; own arithmetic]**: about
half of its Toffolis are uncompute, ≈14% of C is rotations, and its 36 qubits are
22 for x (reused in place) + 4 for the exponent k + 10 of work space.

Verifier facts that shape designs **[read: verifier and kickmix `op_type.h`]**:

| Fact | Consequence |
|---|---|
| `Z_POW` acts on one qubit; there is no controlled rotation | a fine phase on a product of bits costs an AND (1 Toffoli) or three rotations (ab = (a + b − a⊕b)/2) |
| no H, no Z-basis measurement | no phase-gradient state, no classical copy of data; HMR is the only way to discard a value, and it leaves (−1)^{m·value} to repay |
| a gate behind a classical condition counts only when it fires | a Toffoli inside a measurement fix-up costs 1/2 on average; a fix-up made Clifford costs 0 |
| the phase must be exact per shot, including outcome-dependent global phases | stricter than physics: a phase that depends only on the measurement record still fails |
| ε uses the absolute minimum margin over all x | large x (smallest tol) and every x whose arithmetic error sits near tol set the price of all 33 rotations; doubling m saves 33 × 0.56/4 = 4.62 Toffoli-eq **[own arithmetic]** |
| all x in [1, max_x] are tested, not only sums of three squares | the physics never produces x = 4^a(8b+7) (Legendre), but the verifier tests them, so this cannot be exploited |

## 2. Lower bounds and floors

| Quantity | Floor | Status / source |
|---|---|---|
| Q, any circuit | 22, and Q = 22 is reachable in principle (Walsh decomposition into parity rotations, or Toffoli-only even permutations), at exponential cost | theorem in any-context `docs/LOWQ_FEASIBILITY.md` §2.1 **[read]** |
| Q, at the moment the phase is applied | 29–31 wires: the window of the routed word (27 bits) plus k (4 bits) is injective on the domain (30 for a 35-bit window) | full-domain count, same doc §2.2 **[read]**; not reproduced by us |
| Q, "Bennett style" (keep x, compute y beside it) | ≥ 44 + work space | narrow theorem, same doc §2.2 **[read]**. So everything below 44 must consume x in place |
| Q, exponent | log2(11) = 3.46 bits of k must live somewhere once x is normalized in place | information argument, jeffemerson X-ray §6 row 13 **[read]** |
| Rotations, any circuit | ≥ 19: the 3,133,452 tolerance intervals are disjoint mod 1, and m rotations plus 1/8-turn Clifford+T phases give at most 8·2^m values; 8·2^18 = 2,097,152 < 3,133,452 | any-context §2.1 **[read]**; bound re-derived **[own arithmetic]** |
| Rotation charge, any circuit | ≥ 124.6 Toffoli-eq (19 rotations at the largest conceivable margin, m = tol(max x)) | **[own arithmetic]**, matches any-context |
| Rotations, positional phase (bit j of a word gets angle 2^-j) | window L ≥ 34 bits, so ≥ 31 rotations; best charge 216.9 Toffoli-eq at L = 35 | any-context §2.2, full-domain count **[read]**, not reproduced |
| Rotation charge today | ≈ 236 (33 rotations at ≈ 7.15) | **[read: maoxin123 notebook]**, **[catalogue]** |
| Toffolis | no useful lower bound is known. Circuits with no Toffoli at all cost ≥ 110,416 (≥ 689 rotations) | any-context §2.1 **[read]**; their general bound is a trivial 2,742 |
| Toffolis per significant digit in the frontier design | ≈ 1,434 / 27 ≈ 53 per output digit, of which the main division is ≈ 10–11 per digit per direction | **[own arithmetic]** from section 5 numbers |

Break-even for fewer qubits against the 60,127.79 frontier **[own arithmetic]**:

| Q | C allowed | ΔC allowed |
|---:|---:|---:|
| 35 | 1,717.9 | +47.7 |
| 34 | 1,768.5 | +98.2 |
| 33 | 1,822.1 | +151.9 |
| 32 | 1,879.0 | +208.8 |
| 30 | 2,004.3 | +334.0 |

Reading: within the positional model the rotation side has at most ≈ 19
Toffoli-eq (1.1%) left; the Toffoli side has no known floor; the qubit side has a
floor 5–7 wires below today's 36 at the phase point, but every stage of the
circuit must fit, and today 12 of 24 stages touch the peak (46-qubit ancestor,
manwithacat *Fortysix* §5.1 **[read]**).

## 3. Techniques, ranked by expected gain on Q × C

Gains are against the public 60,127.79 unless stated. "Public" says whether the
best public files already use it.

| Rank | Technique | Expected gain | Confidence | Public |
|---:|---|---|---|---|
| 1 | Own parameterized family-C generator + exact integer model (the base) | 1.0× → ≈34.5× (parity) | high | yes (the design itself) |
| 2 | Width 36 → 35 (34): conditionally clean ancillae, dirty carries, HMR-stash-and-rebuild, wire parking, exact scheduling | −1% to −3% | medium-low | partly (parking, rebuild programs by hand) |
| 3 | Joint search of the family's knobs with exact-integer coefficient fitting and nonlinear phase features | −1% to −3% | medium | partly (sweeps, angle LP) |
| 4 | Systematic deferred/guarded phase repair (conditional-gate economics) | −0.3% to −1% | medium-high | yes, by hand, since Dec 1 |
| 5 | Rotation charge down to the positional floor | −0.5% to −1.1% | medium | partly (LP is at optimum for the current word) |
| 6 | Exact superoptimization of small blocks (router, NORM prefix chain, root decoder, rebuild programs) | −0.2% to −1% | medium | partly (SAT-minimal programs, affine pass) |
| 7 | Hybrid families: small framed table with MBU/reload to shorten the correction divisions; deeper or shallower root | −5% to +5% | low | no (46q had tables, 39q+ dropped them) |
| 8 | Non-positional rotation codes (19–31 rotations) | ceiling −6.6%, likely negative | very low | no |

### 3.1 Own parameterized family-C generator (prerequisite)

- **What.** The frontier algorithm (section 5.1): normalize x → n = x·4^k with k in 4
  binary flags; a short consuming square root of n in the same wires; δ = n − (8Q+4)²;
  two correction divisions by d (DIV1 θ = (δ≪5)/d, DIV2 P = θ/d, ≈ 20 digits each);
  a higher-order stage giving a dividend N ≈ 2^35(1+ε)^(-1/2); a main non-restoring
  division N/d (27 digits); a k-dependent router into 33 rotation slots; mirror
  uncompute paid by measurement wherever exact.
- **Source.** ThemBones `invsqrt_fc_gen.py` docstring and `invsqrt_sw_model.py`
  **[read]**; any-context `src/gen_invsqrt/q37/README.md` **[read]**.
- **Gain.** Parity with the frontier, ≈ 34.5× the reference (overall-score factor
  34.5^(1/3) ≈ 3.26 from this task alone) **[own arithmetic]**. Every other row
  needs this base.
- **kickmix mapping.** NORM: multi-AND of inverted top bits into a flag (`init_and`
  chains, MBU erase), then `cswap` shifts by 16/8/4/2 positions; ROOT: per digit a
  framed (CNOT-conjugated) `gen_iadd` of the operand 4Q+1+2σ into a window, digits
  stored as remainder signs; divisions: one sign-controlled add/sub of d per row
  (a subtraction is `gen_iadd` conjugated by X on the target, kickmix `gen_isub`);
  router: `cswap` stages controlled by affine functions of the flags; phase:
  `z_pow` per slot; uncompute: mirror with `hmr` + `cz_if`/`ccz_if` repayments.
  kickmix has adders, comparators, increment, lookups, unary iteration, cyclic
  `cswap` rotation and classical-modulus modular doubling, but **no multiplier,
  divider or square root**: those rows are new code built from `gen_iadd` calls.
  One clean carry qubit saves one Toffoli per adder call (`gen_iadd` uses clean
  workspace for measurement-uncomputed carries, else ccx twice) **[read:
  `gen/adders/gen_iadd.cc`]**: this is the elementary qubit-for-Toffoli knob.
- **Tools.** Exact integer model (the public one evaluates a variant over all x in
  seconds), full-domain equivalence in four outcome modes (all 0, all 1, two seeds)
  as the public provers do, angle LP.
- **Risks.** The 36- and 37-qubit files have no public generator (they are patched
  netlists on the 39-qubit generator line); reaching 36 needs re-deriving the
  late patches. Credit and licence: Apache-2.0, NOTICE files required.

### 3.2 Width 36 → 35 (or 34)

- **What.** Remove one wire from every full-width run. Generic tools, none of them
  visible in the public invsqrt files:
  1. *Conditionally clean ancillae* (Khattar & Gidney, arXiv 2407.17966): borrow a
     busy wire as a clean one inside a block where its value is fixed by a control;
     constructions given for n-controlled NOT (2n Toffolis), incrementers (2n),
     comparators (3n) and unary iteration (2.5N) with O(log* n) clean ancillae
     **[unread: abstract]**. Target: the top carry of each "carry staircase", which
     is what reaches the peak (46-qubit X-ray: every one of 450 peak windows is a
     staircase top, jeffemerson §2 **[read]**).
  2. *Dirty borrowed carries* (Gidney arXiv 1706.07884; Häner, Roetteler, Svore
     arXiv 1611.07995, dirty-ancilla constant adder) **[unread: abstract]**.
  3. *HMR-stash-and-rebuild, paid once*: erase a long-lived value by HMR, rebuild it
     when the reverse pass needs it, and repay the sign with `z_if` right after the
     rebuild; the evaluation is paid once, not twice (any-context R-T5 **[read]**;
     Gidney's spooky pebbling, algassert.com/post/1905 **[unread: secondary]**;
     Kornerup, Sadun, Soloveichik arXiv 2110.08973 **[unread: abstract]**).
  4. *Wire parking with cubic rebuild programs*: the 46-qubit X-ray found quadratic
     parking covers 361 of 450 peaks and stopped there; cubic formulas or a change
     of basis are its open question 1 **[read]**.
  5. *Exact scheduling*: CP-SAT over a liveness model with keep/erase/rebuild
     choices per value (Meuli et al. arXiv 1904.02121 do SAT reversible pebbling
     **[unread: abstract]**).
- **Gain.** Q 35 is worth −2.78% at ΔC = 0 and breaks even at ΔC = +47.7. At
  ΔC = +20: 35 × 1,690.2 = 59,158 (−1.6%). Q 34 at ΔC = +60: 34 × 1,730.2 = 58,828
  (−2.2%) **[own arithmetic]**.
- **Evidence it is possible.** 37 → 36 cost +44 Toffolis and still won (maoxin123,
  1,401.9 → 1,446.3 Toffolis, 60,639.9 → 60,566.5) **[read; catalogue]**; 48 → 46 came
  from thirteen small patches (*Fortysix* §6 **[read]**). Against it: the ThemBones
  39-qubit file's 39th wire was the adders' second carry, worth 449 extra Toffolis
  to remove (asteriospanoras ablation, Part 8 **[read]**), and any-context's row
  model prices Q−1 at ≥ +25 Toffolis on the 44-qubit line **[read]**.
- **Tools.** Our profiler's live-qubit trace per instruction; an all-x "is this wire
  a low-degree function of the others" test (the X-ray method); CP-SAT; SAT for the
  rebuild programs (the public uses "SAT-minimal AND programs").
- **Risks.** Rebuild programs that are exact on the reachable states only: must be
  proved on all x and all outcome modes; dirty-qubit constructions roughly double the
  local Toffolis.

### 3.3 Joint knob search with exact-integer fitting

- **What.** Treat the family as a parameter space and search it end to end against
  the exact integer chain: root digits m, DIV1/DIV2 digit counts and their
  "line tail" truncation, higher-order fraction bits, MAIN exact rows versus
  rounded-divisor tail (`kk` schedule, precision p), product rounding masks, seed
  offsets, the 35/36-bit window, and a few nonlinear phase features (one AND + one
  rotation each) that cancel systematic tail error. The public 37-qubit file already
  uses such features ("word error −3..+8 units fixed by nonlinear functions of
  (Y≫2, k)", any-context q37 notes **[read]**). Fit constants Gu-style: accept a
  coefficient only if every input it serves lands inside its tolerance after the
  exact rounding, working backward from the output band (andigu/uncompute
  coulomb-potential README **[read]**; Gu et al. arXiv 2610.22367 SI III **[read]**).
- **Gain.** One digit row of a 10-bit division is ≈ 10 Toffolis forward + ≈ 11 back
  ≈ 21 Toffoli-eq = 756 cost units = 1.26%; one nonlinear feature costs ≈ 8.2
  Toffoli-eq (1 AND + 7.15) **[own arithmetic]**. Trading rows for features at the
  precision edge, plus narrower words, is plausibly 1–3%.
- **Public status.** The ThemBones S1 sweep varies the table D, the product mask, the
  `kk` schedule and the seed offset with an LP per variant **[read]**; nothing
  public searches root depth, digit counts and features jointly.
- **Tools.** The exact model (seconds), HiGHS LP inside the loop, CMA-ES / annealing
  over discrete knobs, then the full-domain circuit check.
- **Risks.** The precision budget is spent (worst error/tol 0.9988); every knob moves
  the margin, and with it the price of all 33 rotations.

### 3.4 Systematic deferred and guarded phase repair

- **What.** Measurement fix-ups are where the conditional pricing pays: a CCZ inside an
  `if m` block costs 1/2; a fix-up moved to a point where the needed product is live
  becomes CZ (0). Elias T.-H. Shieh's "deferred phase repair" replaced immediate
  repairs by later Clifford repayment (−25 static Toffolis, −0.672%), and goodpjw2008
  found a record whose 279 guarded operations never run and repaid their phase with 9
  Clifford `Z_POW`s (−0.022%) **[catalogue]**. Also "measure-first" (a wire only
  written then measured: its Toffolis become CZs, manwithacat HW-27) and "split
  fix-ups" (a degree-3 debt paid by CZ while partial products live, any-context
  appendix A **[read]**).
- **Gain.** −0.3% to −1% on our own build, as a pass rather than hand edits.
- **Tools.** Static dataflow of every `hmr` debt to its earliest Clifford-repayable
  point; full-domain proof in four outcome modes.
- **Risks.** Edits that pass on one seed and fail on the board's: public deletions of
  "never-firing" gates did exactly that (sheroleg §9 **[read]**).

### 3.5 Rotation charge to the positional floor

- **What.** 33 rotations at ε ≈ 3e-13 cost ≈ 236. The positional floor is 216.9 at
  L = 35 (any-context §2.2 **[read]**). Levers: a 35-bit window with the correction
  rounded once (any-context: passes at 0.970 tol, 32 rotations, charge 235.7, i.e.
  −3.9 against their 44-qubit base **[read]**), margin bought back cheaply where the
  worst points are (the 36-qubit file's +65% margin came from one zero-Toffoli CX that
  decorrelated a carry from the sign, worth −3.34 Toffoli-eq **[read: maoxin123
  notebook]**), angle LP last.
- **Gain.** At most ≈ 19 Toffoli-eq = −1.1%; realistically −0.5% to −1%.
- **Public status.** The angle LP is at its optimum for the current word (sajid0559
  certificate; asteriospanoras Part 8; sheroleg §9 **[read]**); dropping a rotation is
  feasible but loses because the margin collapses 32-fold (sheroleg **[read]**).
- **Risks.** Low; the LP is exact on all x.

### 3.6 Exact superoptimization of small blocks

- **What.** Exact synthesis / SAT on blocks with small supports: the 26-slot router
  (5 controlled-reflection stages, "model cost 99" in the ThemBones log **[read]**),
  the NORM prefix-AND chain, the root's digit decoder, the history-sign rebuild
  programs, the 10 wrap features, MBU repayment blocks. Kinds of rewrites that already
  found nothing on the 39-qubit file: constant/implied control, affine product,
  same-target merge, measurement uncompute, zero-operand CSWAP (asteriospanoras
  Part 8: 0 of 1,493 **[read]**); 0 of 1,550 Toffolis redundant on the 46-qubit file
  (jeffemerson §4 **[read]**). What has not been tried publicly: multiplicative-
  complexity minimization of whole stages under don't-cares from the reachable state
  set (ABC/mockturtle), and measurement-aware equivalence (an AND whose result is only
  ever phased can become a CCZ under the right coin).
- **Gain.** −0.2% to −1%.
- **Risks.** Don't-cares must be computed over all x and all outcome modes.

### 3.7 Hybrid families at 34–38 qubits (exploratory)

- **What.** The 46-qubit ancestor (Syed) used a 128-row table (13-bit coefficient +
  3 metadata bits, loaded by a 56-Toffoli SAT-certified loader, measured away and
  reloaded with 70) and a 10×13 signed product instead of two correction divisions
  **[read: Fortysix §4.3, §6]**. Family C dropped the table to save wires. The trade
  is unexplored in between: a 16–64-row framed table to cut DIV1/DIV2 digits
  (its measured-away words can be repaid in d/k + k Toffolis: Berry et al. arXiv
  1902.02134 App. C **[read]** use Hadamards, but a one-hot register built by
  `cswap`s plus CZs gives the same count with diagonal gates only **[own
  reasoning, unchecked]**; with the address live, the public line repays them with
  Clifford gates for ≈ 6 Toffolis, *Fortysix* §4.7); or a deeper root (12 digits, ε ≈ 2^-11) so
  one correction division suffices. Rough prices: a 128-row lookup ≈ 56–70 Toffolis
  with exact synthesis against 127 for unary iteration (Babbush et al. arXiv
  1805.03662 **[unread: abstract]**); a 12-bit root ≈ 96 per direction against ≈ 54
  for 9 digits **[read: Fortysix; any-context q37]**.
- **Gain.** Unknown sign, ±5%. Worth one model session because the exact model makes
  each variant a seconds-long experiment.
- **Public status.** jeffemerson priced radix-4, reciprocal-by-multiply,
  2Q/(Q²+N), smaller tables (32 rows fail precision) on the 46-qubit design: all lose
  **[read]**. Nobody has priced tables inside the 36-qubit family.

### 3.8 Non-positional rotation codes (speculative, see 4.4)

Ceiling: 236 → 124.6 Toffoli-eq is −6.6%; any code that is not a binary word of the
phase needs its bits computed, which likely costs more than it saves.

### 3.9 Directions the evidence closes (do not spend a session on them)

| Direction | Why it is closed | Source |
|---|---|---|
| Phase-gradient addition | impossible in kickmix (no H); an exact emulation with an HMR-randomized register needs 1.5–2× the rotations | verifier gate set **[read]**; any-context appendix A **[read]** |
| Newton–Raphson (baseline, HRS 2018), Goldschmidt, digit-recurrence 1/√, hyperbolic CORDIC | hold 2–3 registers of ~26 bits: ≥ 74–108 qubits before any gate; priced at 98,700–473,000 | jeffemerson §6 rows 5, 14; any-context §3 table **[read]**; HRS arXiv 1805.12445 App. C **[read]** |
| Wide table + Horner (the 62-qubit line) | best ≈ 93,555 at 62 qubits; its 36 table words are held 14,000 ops | *Tangfastic* §4–8; *Fortysix* §3 **[read]** |
| Bipartite / multipartite tables | need ~2^13 entries for 25-bit accuracy; multipartite is best only up to ~16 bits | public null (sheroleg §9, citing alexchilton) **[read]**; de Dinechin & Tisserand 2005 **[unread: secondary]** |
| Radix-4 / SRT division | same Toffolis per digit (mux + add), more width | jeffemerson §6 row 5 **[read]** |
| Restoring division by odd d to drop quotient history ("K1": the digit equals the LSB of the next remainder, so no history is needed) | the history already replaces consumed dividend bits in place, so it costs no width; restoring rows cost 2 adds instead of 1 | any-context §3–4 (priced ≈ 6% above break-even at 44 qubits) **[read]**; own check of the width argument |
| Dropping a rotation, re-tuning angles | LP-infeasible except the smallest, which loses by margin collapse | sheroleg §9, sajid0559, asteriospanoras **[read]** |
| Single-gate deletion, PyZX/TODD T-optimization | exhausted; kickmix has no H/T to merge | asteriospanoras Part 8; jeffemerson §6 row 1 **[read]** |
| Hiding the exponent in the zero low bits of n | the divider consumes h | jeffemerson §6 row 8 **[read]** |
| LCU tricks (1/r as a Bernstein polynomial sampled by branch) | block-encoding constructions, not kickmix phases | Shirobokov et al. arXiv 2611.09822 §2.3, Fig. 4f **[read]** |

## 4. First-principles ideas (speculative, not written up anywhere we found)

**4.1 Use the root's own recurrence for the first correction.** In a digit-by-digit
square root, continuing the recurrence past the root's last digit is a division of
the remainder by 2Q; DIV1 (θ = δ/d) is that continuation. A root run for 9 + j
digits in the same wires, with the extra digits kept as the first j digits of θ,
might share the remainder window and drop DIV1's setup and its first rows. Needs a
model of the remainder width per digit. Speculative gain: the DIV1 setup plus a few
rows, perhaps 20–40 Toffolis (−1% to −2%).

**4.2 Pay the correction divisions only once.** DIV1 and DIV2 feed only the dividend N
of MAIN. If their digits are retired by HMR as soon as the higher-order stage has
consumed them, and rebuilt during the reverse pass from (δ, d) by re-running the
rows (paid once, section 3.2 item 3), the MAIN peak loses their storage. This is a
width idea (section 3.2) specialized to the stage that sits at the peak during
MAIN; it only pays if MAIN is the binding stage, which our liveness trace of a
rebuilt family-C circuit will show.

**4.3 Constant-dividend split of the main division.** Write 2^k/√n =
2^k·c/d + 2^k·(N − c)/d. The first term has a constant dividend: with d odd, a
restoring chain r ← 2r mod d starting from r₀ = 2^k·c (one-hot-k constants, Clifford
from the flags) emits the k-shifted digits of c/d with no dividend register, no
history (digit = LSB of the next remainder) and no router, since the shift lives in
r₀. The second term is ≈ 2^-8 relative, so ≈ 17 significant digits. Own estimate:
restoring rows cost ≈ 2 adds, so the constant chain alone is ≈ 36 rows × 2 × 10 ×
2 directions ≈ 1,440 Toffolis, far above MAIN plus the router **[own arithmetic]**.
Dead on Toffolis; listed because it removes MAIN's 24-bit dividend register, so it
becomes interesting only if width at MAIN is what blocks Q = 34.

**4.4 Fewer than 31 rotations.** The counting bound is 19; the positional model needs
31. A rotation applied to a wire holding a nonlinear feature of the word (the public
"wrap features") is already a step outside the positional model. A systematic
version: choose angles α_r and Boolean features b_r(Y, k) by a mixed-integer program
over all x so that Σα_r b_r(x) fits the target, with feature cost (ANDs) priced in.
Ceiling −6.6%; the features cost ANDs and every dropped positional slot needs
several features, so the realistic outcome is probably a loss. One cheap test: the
public LP shows which slots are nearly droppable (sheroleg: the 2^-35 slot misses by
6.5e-12 turn on the 62-qubit file); try replacing the bottom 2–3 slots by 1–2
features of the top bits.

**4.5 Out-of-place adders where width is slack.** Gidney's adder building block can be
uncomputed with no T gates when its inputs and carries are still live
(arXiv 1709.06648, the paragraph after the adder construction **[read]**). In the
75% of operations below full width (*Fortysix* §5.1 **[read]**), an in-place
add/sub whose reverse costs n Toffolis could instead be done out of place, keeping
its carries until its own uncompute, making that uncompute free. This conflicts with
the phase point (everything forward must survive it), so it applies only to adds that
are created and destroyed on the same side of the phase, e.g. inside the root's or a
division's own row structure. Gain unknown, likely small.

**4.6 Why "put work behind a coin" cannot pay by itself.** Erasing a value w = f(x) by
HMR costs half of a phase oracle for f; if the oracle is "compute f, Z, erase f",
then E = ½(C + E), so E = C: no gain over reversing **[own arithmetic]**. Coins pay
only when the oracle is cheaper than recomputation (an AND whose inputs are live,
a degree-3 debt split while partial products live). So conditional economics is a
pass (3.4), not a family.

## 5. What the public field does

### 5.1 The frontier design (family C) and its numbers

Stages, forward (the inverse half mirrors them), from the ThemBones generator
docstring **[read]**:

| Stage | Work |
|---|---|
| NORM | x → n = x·4^k in [2^20, 2^22), k in binary on 4 flags (multi-AND detection of zero bit groups, `cswap` shifts by 16, 8, 4, 2) |
| ROOT | non-restoring root of n≫6, 8 digits after the leading 1, in place; root bits stored as remainder signs (37q/36q line: "ROOT9", divisor d9 of 8–9 bits; any-context q37 **[read]**) |
| CENTRE | δ = n − (8Q+4)² in one framed add |
| DIV1 | θ = (δ≪5)/d: exact rows t = 10..0, line-tail rows, final sign (20 digits) |
| DIV2 | P = θ/d, same shape (20 digits) |
| HO | per-digit non-restoring higher-order stage, merged to a binary word U8 |
| MAIN | N = 2^35 + 2^5·U8, non-restoring rows b = 26..5 fed by N, tail rows with a rounded divisor, final sign |
| END | 27-slot word routed by k (cyclic ring of 26 slots, 5 controlled reflections whose controls are affine in the flag bits), slot rotations + 10 "wrap features" |

The undo is paid by measurement wherever exact: temporary ANDs and digits erased by
HMR, phases repaid by CZ/CCZ under the outcome "inside a later block that computes
the needed product anyway"; main-divider digits are re-made in the undo by short
exact programs that borrow no wire; an exact affine pass and a rewrite chain remove
redundant Toffolis; angles by LP (ThemBones method notes §8.1 **[read]**).

Lineage and numbers:

| File | Date | Q | Mean Toffolis | Rot. | Cost | Source |
|---|---|---:|---:|---:|---:|---|
| baseline (NR, 4 cubics) | Oct 22 | 260 | 7,735 | 37 | 2,076,774 | verifier run **[read]** |
| 62q line (yoyobar et al., table + Horner, two phase streams) | Nov 9–17 | 62 | 1,214–1,327 | 41 | 93,555–100,693 | *Fortysix* §3 **[read]** |
| Syed Asad Ali `321aff83` (root + 128-row table + product + divider) | Nov 12 | 46 | 1,511.57 | 33 | 80,162.73 | *Fortysix* **[read]** |
| Syed v14 | Nov 15 | 44 | 1,458.25 | 33 | 75,170.62 | jeffemerson 28.059 **[read]** |
| ThemBones family C `c639a045` | Nov 20 | 39 | 1,379.375 | 33 | 63,055.04 | ThemBones notebook §8.1 **[read]** |
| maoxin123 `fb9f8e5a` | Nov 29 | 37 | 1,401.875 | 33 | 60,639.93 | notebook **[read]** |
| maoxin123 `c52e0b94` | Nov 30 | 36 | 1,446.31 | 33 | 60,566.49 | notebook **[read]** |
| Elias T.-H. Shieh `c04bf1d0` (deferred repair) | Dec 1 | 36 | — | 33 | 60,159.25 | **[catalogue]** |
| goodpjw2008 `4c903fac` (guarded block) | Dec 1 | 36 | 1,433.75 | — | 60,145.77 | **[catalogue]** |
| Ertuğrul Özer `19ac00a3` | Dec 2 | 36 | — | — | 60,127.79 | **[catalogue]**, no description |

Where the Toffolis go, measured on the 46-qubit ancestor (the only stage-tagged
public breakdown) **[read: *Fortysix* §4.9]**: NORM 51 + NORM_INV 43, ROOT 96 ×2,
table loads 56 + 71, coefficient/seed/product 389 in total, divider forward 270,
phase endpoint 105 (63 of them router `cswap`s), divider clean-up 323, everything
after the phase 775.57 of 1,511.57 (51%). No public breakdown exists for the
36-qubit file.

How 46 became 36: thirteen patches of four kinds (measure away, rebuild, reuse,
release early) took 48 → 46 (*Fortysix* §5.3–6); ThemBones replaced the table by two
correction divisions and a router with held pairs (39); Rithvik Redrouthu's layout
gave 37; maoxin123 m = 7, R = 0 gave 36 at +44 Toffolis (section 3.2).

### 5.2 Generic tricks the field uses (all in public invsqrt files)

Temporary-AND with MBU carries (Gidney 1709.06648); measure-first; framed (XOR-
recombined) table words; SAT-certified table loaders (56 and 70 Toffolis for 128
rows); lookup measured away and reloaded rather than held ("spooky" trade, Gidney's
post 1905); digits retired and rebuilt from SAT-minimal AND programs; sign-digit
(±1) quotient phased directly; cyclic routing into shared rotation slots
(Gu et al.'s "conditional routing": a cheap data-dependent rearrangement around one
shared kernel, arXiv 2610.22367 main text **[read]**); angle LP for the largest
worst-case margin; T phases folded into Cliffords (three T → S and S†,
varianceofx **[read]**); exact affine pass; interval-colouring relabel of wires;
deferred and guarded phase repair.

### 5.3 What the field does not do (the openings)

1. No public generator for the 36/37-qubit files: they are netlists patched on the
   39-qubit generator line, so a clean parameterized rebuild (3.1) is itself new.
2. No conditionally clean or dirty-borrowed ancillae in invsqrt (3.2 items 1–2).
3. No global exact width scheduler; widths are reached by hand patches and
   colouring (3.2 item 5).
4. No joint search over root depth, division digit counts, truncation schedules and
   nonlinear phase features (3.3).
5. No hybrid of family C with a small table (3.7).
6. No non-positional rotation code beyond the 10 wrap features (4.4).
7. No published stage breakdown of the 36-qubit file.

### 5.4 Literature results that fix the reference points

- **Rubin et al., PNAS 2024 (arXiv 2308.12352)**, the physics source: QROM
  interpolation (variable-spacing QROM, 4n + 2 Toffolis), cubic on two intervals per
  octave, one Newton step with a tuned constant; ≈ 2,395 Toffolis forward at n_p = 6
  (2,137 + 4n² + 19n), uncompute by retaining qubits **[read: the product-formula
  potential-energy costing, Eqs. 36–50]**. This is the baseline's ancestor.
- **Gu, Kemeny, Yelin, Lukin (arXiv 2610.22367)**, an easier Coulomb task (absolute
  error 2e-6 on 1/r, 8-bit coordinates): 128 lines on (parity of exponent, 6 mantissa
  bits), 6-bit local coordinate, MBU of the lookup for 17 Toffolis instead of 126,
  coefficients fitted to the exact integer pipeline; 1,140 Toffolis at 142 qubits vs
  HRS 6,355 at 252 **[read: SI III.2, Table 1]**. Its techniques are already in the
  public invsqrt line; its error model is far looser than ours.
- **Häner, Roetteler, Svore (arXiv 1805.12445)**: Newton 1/√ with a
  magic-number-style initial guess, 5 multiplications + 2 additions per iteration,
  n(m+4) qubits **[read: §V, App. C]**.
- **Shirobokov et al. (arXiv 2611.09822)**, DeepMind/Lean: a kickmix arcsin at 25 bits
  in 4,152 Toffolis on 100 qubits (coefficient bits as shared-product XORs, 440
  quadratic intervals); its stopping-power gains are LCU-level, outside this task
  **[read: §2.2, §2.3, App. F.4]**.
- **Babbush et al. (arXiv 2603.28846)** introduced kickmix and ZK-verified ECDLP
  circuits; **Long et al. (arXiv 2609.28882)**, the ecdsa.fail results:
  record-and-replay GCD arithmetic with decisions compressed (base-5 encoding of
  grouped binary-GCD steps), fixed register alternation to avoid comparisons and
  swaps, measurement-based lookup cleanup **[unread: abstract]**. The decision-
  compression idea does not transfer to division (each non-restoring decision is a
  full bit of information).

## 6. Bibliography

Competition and verifier
- Khattar, Rubin, Gidney, Broughton, Low, Babbush, arXiv 2610.23832, https://arxiv.org/abs/2610.23832 (`data/verifiable_circuit_compilation.pdf`): kickmix gate set, Fiat–Shamir fuzzing, Benchmark I spec and baseline (§III.A, App. B) **[read]**.
- `data/verifiers/invsqrt/verify_submission_invsqrt.py`, `nr_reference_circuit.py`: exact checks and pricing **[read]**.
- Qualtran kickmix source, `vendor/qualtran/kickmix/src/kickmix/` (`circuit/op_type.h`, `build/circuit_builder.h`, `gen/**`): instruction set, library subroutines and their workspace trade-offs **[read]**.

Public field (Kaggle, read through the Kaggle API, Dec 2 2026)
- maoxin123, "QCC 33.328 | 36-qubit invsqrt at 60,566", https://www.kaggle.com/code/maoxin123/qcc-33-328-36-qubit-invsqrt-at-60-566: the 36-qubit file and its numbers **[read]**.
- maoxin123, "QCC 33.314 | 37-qubit invsqrt", https://www.kaggle.com/code/maoxin123/qcc-33-314-37-qubit-invsqrt-at-60-639: the 37-qubit file, stage list **[read]**.
- danishlynxthembones (ThemBones), "Gift from ThemBones VQCC 31.67924", https://www.kaggle.com/code/danishlynxthembones/gift-from-thembones-vqcc-31-67924, §8.1 method; dataset https://www.kaggle.com/datasets/danishlynxthembones/vqcc-thembones-milestone-generators: family-C generator, exact model, router model, build log **[read: `invsqrt_sw_model.py`, `invsqrt_fc_gen.py` header, `invsqrt_fk_router.py` header, `record/stack_dq18c.log`]**.
- manwithacat (James Barlow), "Fortysix", https://www.kaggle.com/code/manwithacat/fortysix-where-the-16-qubits-went: stage-by-stage anatomy of the 46-qubit circuit, qubit accounting, patch ladder **[read]**.
- manwithacat, "Tangfastic", https://www.kaggle.com/code/manwithacat/tangfastic-learning-the-62-qubit-invsqrroot: anatomy of the 62-qubit table + Horner circuit **[read]**.
- manwithacat, circuit catalogue https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits (`manifest.csv`): every public file, cost, lineage **[read]**.
- jeffemerson, "invsqrt X-ray: 46-qubit dead ends and ideas", https://www.kaggle.com/code/jeffemerson/invsqrt-x-ray-46-qubit-dead-ends-and-ideas: full-domain parking/redundancy census, 14 priced dead ends, open questions **[read]**.
- sheroleg, "Quantum circuits from zero: 1/sqrt(x) explained", https://www.kaggle.com/code/sheroleg/quantum-circuits-from-zero-1-sqrt-x-explained: rotation LP experiments, stream merge, public nulls **[read]**.
- sajid0559, "invsqrt rotation angles: exact optimality proof", https://www.kaggle.com/code/sajid0559/invsqrt-rotation-angles-exact-optimality-proof: cutting-plane angle LP **[read]**.
- asteriospanoras, "QCC 33.1933 | Ablation, Floors, Human vs AI", https://www.kaggle.com/code/asteriospanoras/qcc-33-1933-ablation-floors-human-vs-ai-next: exhaustive local rewrite scans on the 39-qubit file **[read]**.
- varianceofx, "VQCC Three T Phase Compiler", https://www.kaggle.com/code/varianceofx/vqcc-three-t-phase-compiler: three T replaced by two S **[read]**.
- b05204047elias, "When Fewer Qubits Cost Less", https://www.kaggle.com/code/b05204047elias/when-fewer-qubits-cost-less: the 37 → 36 trade **[read]**; "VQCC 33.40 SOTA | Deferred Phase-Repair" (403 to the API; known from the catalogue only).
- any-context, https://github.com/any-context/kaggle-google-quantum-ai: `docs/LOWQ_FEASIBILITY.md` (floors, theorems, K1; Japanese), `src/gen_invsqrt/` (drives the ThemBones generator, q37 stage builders and width law), `notes/E3_INVSQRT.md` **[read]**.
- andigu/uncompute, https://github.com/andigu/uncompute, `tasks/coulomb-potential`: Gu et al.'s Coulomb circuit and fitting method **[read]**.
- AsteriosPanoras/kaggle-portfolio, afei8732-hub/kickmix-compiler, zikuanqi/google-verifiable-quantum-circuit-compilation: GitHub, listed; no invsqrt idea beyond the notebooks above (file trees only).

Papers
- Gu, Kemeny, Yelin, Lukin, arXiv 2610.22367: conditional routing, branch recovery without history, exact-integer coefficient fitting, Coulomb circuit **[read: main text excerpts, Methods, SI III]**.
- Rubin et al., arXiv 2308.12352: the stopping-power algorithm and its 1/√ cost **[read: inverse-square-root section]**.
- Häner, Roetteler, Svore, arXiv 1805.12445: piecewise polynomials, Newton 1/√ **[read: §V, App. C]**.
- Gidney, arXiv 1709.06648: temporary logical-AND; Hamming-weight phasing (n same-angle rotations via a Hamming-weight register, useful only where rotation streams overlap); free uncompute of a + b with inputs live **[read: abstract and the passage on Hamming-weight phasing and phase gradients]**.
- Berry, Gidney, Motta, McClean, Babbush, arXiv 1902.02134, App. C: lookup uncomputation by measurement, d/k + k Toffolis **[read]**; its construction uses Hadamards, so kickmix needs a diagonal variant (section 3.7).
- Babbush et al., arXiv 1805.03662: unary iteration, lookup in N − 1 Toffolis **[unread: abstract]**.
- Low, Kliuchnikov, Schaeffer, arXiv 1812.00954: QROAM / SELECT-SWAP and dirty qubits; trades qubits for Toffolis, the wrong direction here **[unread: abstract]**.
- Sanders et al., arXiv 2007.07391: variable-spacing QROM, function interpolation **[unread: abstract; cited via Rubin et al.]**.
- Gidney, arXiv 1905.07682: windowed arithmetic (lookups replace controlled additions); relevant only to table × register products **[unread: abstract]**.
- Kliuchnikov, Lauter, Minko, Paetznick, Petit, arXiv 2203.10064: the 0.56 log2(1/ε) + 5.3 rotation price **[unread: abstract]**.
- Khattar, Gidney, arXiv 2407.17966: conditionally clean ancillae **[unread: abstract]**.
- Gidney, arXiv 1706.07884: arithmetic with dirty ancillae **[unread: abstract]**.
- Häner, Roetteler, Svore, arXiv 1611.07995: dirty-ancilla constant adder **[unread: abstract]**.
- Kornerup, Sadun, Soloveichik, arXiv 2110.08973: spooky pebble game bounds **[unread: abstract]**; Gidney, "Spooky pebble games and irreversible uncomputation", https://algassert.com/post/1905 **[unread: secondary, cited by Fortysix and Tangfastic]**.
- Meuli et al., arXiv 1904.02121: SAT reversible pebbling **[unread: abstract]**.
- Muñoz-Coreas, Thapliyal, arXiv 1712.08254: non-restoring square root, 2n + 1 qubits, no garbage **[unread: abstract]**.
- Thapliyal et al., arXiv 1809.09732: reversible integer division **[unread: abstract]**.
- Bhaskar, Hadfield, Papageorgiou, Petras, arXiv 1511.08253: square root, log, fractional powers by Newton-type iterations **[unread: abstract]**.
- Su, Berry, Wiebe, Rubin, Babbush, arXiv 2105.12767: first-quantized chemistry; Lemma 8 squared distance 3n² − n − 1 **[unread: abstract; lemma via 2610.23832]**.
- Babbush, Berry, McClean, Neven, arXiv 1807.09802: first-quantized interaction picture, block encodings, no phase arithmetic **[unread: abstract]**.
- Babbush et al., arXiv 2603.28846: kickmix ECDLP **[unread: abstract]**.
- Long et al., arXiv 2609.28882: ecdsa.fail record-and-replay **[unread: abstract]**.
- Gidney, arXiv 2505.15917: approximate residue arithmetic for RSA; no modular structure to exploit here **[unread: abstract]**.
- Shirobokov et al., arXiv 2611.09822: Lean-verified discovery, kickmix arcsin **[read: excerpts]**.
- Crichigno, Flammia, arXiv 2610.31352; Sharma, Lau, arXiv 2611.04431; Li et al., arXiv 2611.31158; Halpenny, Sireesh, Wallden, arXiv 2611.26605 (ancilla-free in-place multiplication, asymptotic): forward citations since Oct 22, none on 1/√ **[unread: abstract]**.
- Lang, Antelo, "Radix-4 reciprocal square-root and its combination with division and square root", IEEE Trans. Computers 52(9):1100–1114, 2003 (DOI 10.1109/TC.2003.1228508): digit recurrence for 1/√, the classical form of the closed family **[unread: secondary, dblp]**.
- de Dinechin, Tisserand, "Multipartite table methods", IEEE Trans. Computers 54(3):319–330, 2005: table methods are best up to ~16 bits **[unread: secondary]**.

Forward-citation search (Semantic Scholar API, Dec 2 2026) for 2610.23832,
2610.22367 and 2308.12352 found no new 1/√ construction after Oct 22.
