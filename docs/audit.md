# Audit: what the three verifiers charge, term by term, against what our maps took as fixed

Lane `dqi4`, brief `docs/briefs/audit-cost-formulas.md` (Dec 3). The question: twelve teams sit
above our 33.62341 (35.27 is ×1.049 on the geometric mean, about 15% of cost across the three
tasks), while our six maps say every family closed near its floor. Either the leaders found a
design our maps did not consider, or our maps treat as fixed a term the verifiers do not fix.
This file checks the second, line by line, for every term that enters a score.

Sources, read as text: `data/verifiers/{invsqrt,dqi,dfthcsos}/` (the competition's own files,
which the board's metric imports unchanged), kickmix's operation counting
(`vendor/qualtran/kickmix/src/kickmix/sim/sim.h:505-509`,
`py/operation_statistics.pybind.cc:118-122`), and the board's metric as a public team extracted
it (`data/public/_src/github/any-context/kaggle-google-quantum-ai/notes/metric_kernel_extracted.py`,
Apache-2.0, read only). Base numbers are our ledger's (rung 3) and the task maps'.

## Summary

- **No scored term moves for a legitimate change of the submission that our maps did not
  already price.** Every term of the three costs is reproduced below with its code line; the
  only steps (ceilings, thresholds, discrete counts) are DQI's failed-shot steps in R, and
  dfthcsos's ⌈·⌉ steps in the state-preparation formulas, which the dfthcsos maps already
  price shape by shape (`docs/dfthcsos/tools/shape_cost.py`, headroom.md §1.3-1.4). Nothing in
  invsqrt has a step: its rotation price is continuous in the margin and the rotation count.
- **The board runs exactly the files we verify with**: the metric imports `data/verifiers` and
  the competition's `kickmix.so`, with the default shot counts (`verification_shot_divisor` must
  stay 1), one verification per split with that split's secret salt, and divides by the
  reference's cost under the same salt. Our rung 3 is the same computation on our salts.
- So the leaders' 15% is a design, not a reading of the rules. Where our maps price an
  untried design that large: dfthcsos small groups (B ≤ 63 at 7 bits: −18% to −21% of that
  task's cost, −26% to −30% with 6-bit words, if the accuracy gates pass; headroom.md §1.4) is
  the only family on any task priced near the leaders' margin, and it alone would put a
  33.62 entry at 34.8 to 35.6. (Public evidence: section 5.)

## 1. The board's metric (what wraps the verifiers)

| What | Where | Value | Movable by the submission |
|---|---|---|---|
| score | `metric_kernel_extracted.py:253-278` | geometric mean over the three tasks of `baseline_cost / cost`, per split | no |
| baseline_cost | the solution file, per split | the reference submission's cost under that split's salt | no |
| salt | `:166-176`, `seed_salt` per split, ≥ 32 characters | merged with the circuit's SHA-256 into every seed | no (only through the bytes: a re-roll; never) |
| shots | `:180-181, 214-221` | dqi 400 batches of 256 = 102,400; dfthcsos 64 a address; invsqrt 64 a x; divisor fixed at 1 on Kaggle | no |
| instructions allowed | `:51-55` | X CX CCX Z CZ CCZ Z_POW NEG SWAP CSWAP R HMR BIT_* PUSH/POP_CONDITION INFO_TAG DEBUG_PRINT (and their `_IF` forms by kickmix's naming) | no |
| registers | `:200-206` | invsqrt 1 (x); dqi n + m = 4,165; each ANGLE_k at most 128 | no |
| ids | `:59` | qubit and bit ids below 2^30/1536 = 699,050 | no (dqi uses 49,140 bits) |
| verifier version | `kaggle competitions files` (Dec 3) | every file under `verifiers/` and `kickmix/kickmix.so` dated 2026-10-22 17:40 with the sizes of our `data/` copies (verify.py 31,752; verify_submission_dqi.py 20,959; verify_submission_invsqrt.py 17,210; costs_prepare.py 8,335; circuits.py 24,418; dfthc_math.py 17,608 bytes): **the board runs what we run**; the metric's comments on verifier commits c636a96 and 03027f8 are history from before launch | no |
| npz | `:62, 94-131` | at most 64 MiB of plain arrays, shapes U (R,B,76), W (R,B,C), H2_I (R,C), H1_I (), Hsym_lower (2,926,), tree_edges (75,2) | shape only |

## 2. DQI (`data/verifiers/dqi/verify_submission_dqi.py`)

Score `R(ε+) · Q² · T` (`:420`). Base: 305.02e9 at zero failed shots (Q 900, T 316,111.8,
R 1.191260), 305.97e9 expected at 0.68 failed shots a draw (dqi lane, pooled rate).

| Term | Code | Definition | Base pays | What moves it | Steps near the base | Our maps |
|---|---|---|---|---|---|---|
| Q | `:417` | `circuit.num_qubits`: highest qubit id + 1, syndrome qubits included | 900 | the layout | none: Q² is smooth; one qubit 0.22% | priced (702 Toffolis a qubit); family N DRY |
| T | `:383, 416` | mean over all 102,400 shots of executed CCX, CCX_IF, CCZ, CCZ_IF, CSWAP, CSWAP_IF; a gate under a false condition (its `_IF` bit or the PUSH_CONDITION stack) is not counted on that shot (`sim.h:505-509`) | 316,111.8 (318,962 written; 2,850 a shot skipped under conditions) | the circuit; conditions on classical bits only (the record E and measurement outcomes) | none | priced; conditional counting used (scan masks, CCZ_IF fix-ups) |
| R(ε+) | `:130-136, 139-171, 406-413` | `ln 2 / −ln(1/2 + 2√ε+)`, ε+ the one-sided Clopper-Pearson upper bound at δ = 2^−128 for k failed shots of N = 102,400 | 1.191260 at k = 0 | the failure rate | **k = 0: 1.191260; 1: +0.459%; 2: +0.850%; 3: +1.202%; 4: +1.528%** (computed with the verifier's own function); ε+ ≥ 1/16 rejects | priced: a failed shot a draw is 1,451 Toffolis; guards cost more (dqi lane, family E closed) |
| failed shot | `:389-390` | a shot fails if any syndrome bit or ancilla is wrong at the end (value), or the phase differs from (−1)^Σ popcount(e_j & M_j) on a shot with no value error (phase) | 0.68 a draw (pooled, 10.75M shots) | correctness | as R | priced |
| shot distribution | `:21-25, 226-246` | weight k with probability w_k² (DQI eigenvector, r = 2016), k uniform positions, uniform nonzero values, uniform M_j | fixed | nothing | — | taken as given |
| Z_POW | `:349-350` | rejected | — | — | — | — |
| registers | `:198-218` | exactly S0..S69 (12 qubits each) and E0..E4094 (12 bits each), disjoint | — | — | — | — |

Nothing here is a term our maps treated as fixed that is not. The R floor 1.19126 is set by N
and δ, which the metric fixes: no submission scores below it.

The one trade the formula offers is failures for Toffolis: a failed shot a draw costs 0.46%
(the first), so dropping work that only a rare input needs pays when the input is rarer than
about 1e-5 a shot and the work is worth more than 1,451 Toffolis. The test weights (the
verifier's own eigenvector) put weight 35 at 2.77% of shots, weight >= 34 at 12.0%, weight <= 25
at 0.51%, weight <= 20 at 1.0e-5 (mean 31.05): nothing the decoder does for a weight class is
rare enough except the very lowest weights, and the zero-guards of the inversions are already
dropped by the base (0.68 failed shots a draw). The dqi lane priced the rest (family E closed).

## 3. invsqrt (`data/verifiers/invsqrt/verify_submission_invsqrt.py`)

Score `Q · (Toffolis + T/4)` (`:321-327`). Base (`19ac00a3612d`): Q 36, Toffolis 1,433.237, T-like
4.503, 33 rotations at 28.5868 T, C 1,670.204, cost 60,127.78 worst of 3 salts (×34.539).

| Term | Code | Definition | Base pays | What moves it | Steps | Our maps |
|---|---|---|---|---|---|---|
| Q | `:327` | `circuit.num_qubits` | 36 | layout | none; one qubit 2.8% = 46 Toffolis | priced; 35 qubits closed (invsqrt lanes) |
| Toffolis | `:317, 322` | mean executed CCX/CCZ/CSWAP (+ `_IF`) over 64 shots of every x in [1, 3,133,452] | 1,433.237 | circuit | none | priced |
| T-like | `:318, 321` | mean executed Z_POW at Clifford level 3 (π/4 multiples), 1 T each | 4.503 | circuit | none | priced |
| rotations | `:319-321` | mean executed Z_POW at level ≥ 4; each `0.56·log₂(1/ε) + 5.3` T with ε = π·m/2^64/n_rot, m the smallest (tolerance − \|error\|) over every shot, split evenly | 33 × 28.5868 T = 235.84 Toffoli-eq | the margin m and the count | continuous; every level ≥ 4 costs the same (a π/8 rotation is priced like a 2^−36 one) | priced (headroom.md §1.4, §2.2) |
| tolerance | `:117-135` | 2^−24 · β/√x, floored, in 2^−64 turns | — | — | pass/fail per shot | the margin is spent to the unit by the lanes |
| registers | `:178-191` | one register `x`, 22 qubits, restored; all other qubits scratch | — | — | — | — |

No term moves. The one structural fact worth repeating: a rotation is priced by its count, not
its angle, from π/8 down; the lanes already stop the phase word where the tolerance allows.

## 4. dfthcsos (`data/verifiers/dfthcsos/verify.py`, `scoreinfra/`)

Score `λ_eff · T_total · Q_total` (`verify.py:546-555`). Base (goodpjw2008's weights on Aaron
Flouro's table, shape (9, 127, 45), brot 7, J 5): λ_eff 46.862715, T 12,872, Q 405,
244.30M (×13.735).

| Term | Code | Definition | Base pays | What moves it | Steps near the base | Our maps |
|---|---|---|---|---|---|---|
| λ_eff | `dfthc_math.py`; `verify.py:358-389` | √(E_gap(2Λ − E_gap)) of the loaded words with the submitted weights, the shift (S, β₁) fixed to the baseline's | 46.862715 | weights, words | none; proved floor 46.786180 (0.164% below) from E_gap > 3.914898 and the fixed shift | proved (headroom.md §2.1; I re-derived it from the code: E_gap = C0 + 2·neg + ½ΣW², Λ ≥ pos + neg + ¼ΣW²) |
| gates | `verify.py:120-131, 362-381` | error_1, error_2 ≤ 20 mHa; Λ > 49.0; E_gap > 3.914898 (strict); gap in (0, 2Λ) | error_2 19.999 mHa | the fit | reject, not price | the binding constraint on every shape change |
| loader Toffolis | `circuits.py:433-557` (count at :556) | mean executed Toffoli-like per shot over the forward and reverse pass, every address `a < N + R·B` 64 times, uniformly over addresses | 6,450 (3,225 a pass, 15 loaders) | circuits, table size | none | priced (§2.4: counting floor 168 a loader) |
| outer prep | `costs_prepare.py:103-113` | 8⌈log₂X⌉ + QR(X, b1)[1] + QI(X)[1] + 2·b1 + 1, X = N + R·C, b1 = ⌈log₂X⌉ + 10 | 335 | R·C | ⌈log₂(76 + RC)⌉ = 9 for RC in 181-436 | priced |
| inner prep | `costs_prepare.py:115-139` | RC·⌈(B+1)/2^k⌉ + 2^k·b2 + QR(RC, B+1)[1] + (B+1) + N + b2 + 8⌈log₂(B+1)⌉, b2 = ⌈log₂B⌉ + 11, k the largest QROAM size whose workspace stays under brot·(N−1) | 4,137 (k = 4) | R, B, C, brot | **⌈(B+1)/16⌉: B = 111 → 3,700 (−3.4% of T·Q); B = 128 → +3.7%; brot 8 lets k = 5 in: Q 697 (×1.58)** | priced (shape_cost.py; the k trap documented) |
| Givens | `costs_prepare.py:141-147` | 2·(N−1)·(2·brot − 1) | 1,950 | brot | linear | priced |
| Q persistent | `costs_prepare.py:151-193`; `verify.py:419-470` | outer 2⌈log₂X⌉ + 22 (40); inner b2 + 10 + ⌈log₂R⌉ + 2 + ⌈log₂(B+1)⌉ + 2 (43); words J·brot (35) | 118 | R, B, brot, J | **⌈log₂R⌉: R ≤ 8 saves 1 (0.25%)**; ⌈log₂(B+1)⌉, b2 | priced |
| Q temporary | `verify.py:386-417, 472-505` | max(outer 90, inner 287, loaders' scratch = widest ANGLE_k − selection − J·brot ≤ 128 − 11 − 35 = 82) | 287 | B (b2), k | the loaders' scratch is free below 287: the 128 cap binds them, not Q | priced |
| QUBIT_CAP | `verify.py:134, 553` | every ANGLE_k ≤ 128 qubits | 123 | — | reject | binds the loader design |
| KEEP_BITS | `verify.py:136-139` | χ = 10, fixed by the competition | — | nothing | — | taken as given, correctly |
| selection | `circuits.py:470-477` | exactly ⌈log₂(N + R·B)⌉ qubits (11) | — | R·B | — | — |
| words | `circuits.py:496-555` | every one of 64 shots of an address loads the same words; Z_POW rejected; reverse pass clears | — | — | reject | — |

Nothing the maps took as fixed moves. The steps that exist are shape choices, each of which
changes the fit and has to pass error_2 ≤ 20 mHa: that is the dfthcsos lanes' open question,
not a scoring rule.

## 5. What the board and the public say (Dec 3, 22:17 UTC)

**The board** (`kaggle competitions leaderboard --download`): 4,154 teams; **110 above 33.62341,
not twelve** (the brief counted the rows `--show` prints); 53 at 33.63 or more, 23 at 33.70 or
more, 6 at 34 or more, 2 above 35. We are 169th. Small private gains are common; large ones are
two teams:

| Rank | Team | Score | Members of note |
|--:|---|--:|---|
| 1 | Entangled Team | 35.26648 | tonylica (Tony Li: the 900-qubit DQI decoder our base is built on), jsday96 (James Day: the DQI architecture), jackvd |
| 2 | Cat with 2 Qubits | 35.03188 | syed3000 (Syed Asad Ali: the original public invsqrt, DQI and chemistry generator lines) |
| 3-6 | Z³C¹oherence, Md Boktiar Mahbub Murad, SuperPosition, David Pilný | 34.38 to 34.09 | |
| 14 | ThemBones | 33.79420 | the kit's authors |

**The public text** (a reader went through the 11 notebooks run since the last sweep, the public
catalogue's leaderboard files and the any-context notes; its notes are in the session's
scratchpad, not kept): **no public source gives a per-task cost or method for any team above us.**
Every per-task number in the new notebooks is our own file set or older. The leaders' former
checkpoint datasets (`tonylica/quantumai-latest`, `jackvd/quantum-ai-bests`,
`yeoyunsianggeremie/google-quantum-ai-checkpoints`, whose files were once named by score) are
private now (403 on Dec 3). What the evidence points at, all of it indirect:

- **DQI.** The two leading teams hold the authors of the public DQI lines, and the public DQI has
  moved 0.006% since Nov 21 while the leader's score climbed in steps of 0.1% to 2%. Consistent
  with private decoder work on their own lines; nothing says how.
- **invsqrt, one qubit.** If a team ran our DQI and dfthcsos files, 10th place (codebeforework,
  33.94019, last submission Dec 2) means an invsqrt costing 58,459.8: **at 35 qubits that is
  C = 1,670.28 against our 1,670.20 at 36**, a 35-qubit version of the base at our per-shot cost to
  within 0.08 Toffolis (35 × 1,670.204 would score 33.9407). Any Q·C with that product fits, and
  their other files are unknown, so this is a lead, not a fact; but the 35-qubit reading is
  uncannily exact, and our invsqrt lanes priced 35 qubits as a loss (about 37 Toffolis of rework
  in the other phases).
- **Chemistry small groups.** James Day's Nov 9 archive (Apache-2.0, a different framework) has
  R 11 / B 64 / C 32 at 174 mHa and R 4 / B 240 / C 88 at 132 to 174 mHa, far over the 20 mHa
  gate: a mark against the one large lever our maps price, not a proof.

**Two risks the reading turned up** (not levers):

1. **Our dfthcsos loaders are not XOR oracles.** The verifier's own contract
   (`scoreinfra/circuits.py:10-14`) and the paper's Eq. 72 define ANGLE_k as |a⟩|z⟩ → |a⟩|z ⊕
   f_k(a)⟩ for every z; the verifier tests only its own trajectory (z = the previous batch). I ran
   our base's loaders (`data/public/dfthcsos/2b50c5450c6a`, the public frontier's, goodpjw2008's
   weights on Aaron Flouro's table) on 512 random addresses with random incoming words: **the
   output differs from z ⊕ f_k(a) on 438 to 497 of 512 shots** (angle_k_1, 2, 7, 14; workspace
   clean, no phase), because they read the incoming word's bits (the bit-5 ⊕ bit-6 "wires") as a
   free copy of an address function. They are right on the trajectory, which is also the only way
   the block encoding applies them. any-context asked the hosts twice (discussions 760938, 762315;
   no reply since Nov 19) and prices compliant loaders at −0.87% of the score. The whole public
   frontier shares this; it is Jake's call (section 6).
2. **Our 33.62341 carries a lucky public DQI draw**: 0 failed shots on the board where the base
   averages 0.68 a draw; expect about −0.1% on the geometric mean on the private split.

## 6. Levers and questions handed over

- None from the formulas (sections 2 to 4): no term moves that our maps did not price.
- **invsqrt, 35 qubits** (to the integrator; invsqrt is in maintenance with invsqrt2): the 10th
  place's score fits our files with a 35-qubit invsqrt at our C to 0.08 Toffolis. Worth +0.94% on
  the geometric mean (33.62 → 33.94) if it exists. Our lanes' price of the 36th wire (about 37
  Toffolis of rework, headroom.md and lane-invsqrt.md) is the claim to re-check against it.
- **dfthcsos loaders, XOR compliance** (QUESTION for Jake, through the integrator; and a REQUEST to
  dfthcsos2 to price compliant loaders with its engine, so the switch is ready if the hosts rule).
- **Board count** (to the integrator): 110 above, not 12; the gap to 35.27 stands as computed.
