# Lane notes: dfthcsos (the table)

Role `dfthcsos`, worktree `~/code/vqcc-dfthcsos`. Brief: `brief-1-small-groups.md` (its family, small groups
at 7 bits, is DRY since Dec 3, 16:00). Family since then (integrator, Dec 3): **loader-table co-design**,
relations planted in the words while rounding, with `dfthcsos3` on the rounding side and `dfthcsos2`'s
compiler as the price: **PARKED, DRY since Dec 4, 05:04** (below). Then **brief 4 step 2**
(`brief-4-shape.md`), the capacity scan at B = 63 at 7 bits: **DRY since Dec 4, 07:03** (below). Holding at
the prompt. This lane also owns the
task's public sweep. The loader lane `dfthcsos2` holds the task's base and owns every loader circuit.

## Co-design: DRY (Dec 4, 05:04, the integrator's call; the evidence)

- **The coded rounding cannot carry relations at ctrlL's continuous error.** The port of ThemBones' rounding
  rounds ctrlL uncoded to **19.6626 mHa** (damage 276 → 217 mHa², −21%), so the uncoded gap is closed; with
  the public's 50 bit-0 relations re-planted every 4 stages it stood at **22.79 mHa at 51% frozen and
  rising** (`r7p_f4_L0deal`, stopped there for the card; state kept), against the old recipe's 25.95 at the
  end: the port lowers the base cost, not the codes' own (about 91 mHa² at 10% frozen, 103 before). The gate
  leaves 13.4 mHa² at ctrlL's continuous error (169.8 mHa²); the co-design pays only from about 12 relations
  a batch (r = 18: 242,930,634, −0.56%; 17 a batch 231,163,681, −5.38%), two to three times the bits.
- **What would reopen it**: a continuous table near the public's (148.45 mHa² at C = 46, ThemBones' `g2c`),
  i.e. about 35 mHa² more room, or a coded rounding near theirs (about 249 mHa² of damage with 63 relations,
  against our 217 uncoded).
- **The engine line behind it is real but small** (`dfthcsos2`, `dqi2`): stage A 130 on a dealt table
  (`deal_dead.py`, 39/41 banks a slot), the first new loader emitted and proved at **221** (loader 8 of the
  re-gauged dealt table, against 230 by the group law there and Flouro's 199-205). Dealing spreads dead words
  for free (186 → 694 of 999 special cells), but rows are shared, so a whole pass gives only loaders 3 and 8
  about 40 banks a slot (`deal_pass.py`); re-gauging keeps the wire property exactly (`deal_pass.regauge`).
- **On main, behind no flag of ours**: `round_gpu.py --schedule/--order sdiag|cond/--lm-*/--state` (the
  port), `order_model.py`, `schedules.py`, `plant_levels.py`, `dead_anatomy.py`, `deal_dead.py`,
  `deal_pass.py`, the dealt tables in `~/code/vqcc/runs/dfthcsos/tables/` (README).

## Level table (the table's regions; the circuits' level table is `dfthcsos2`'s)

A dfthcsos cost is λ_eff × T_tot × Q_tot. This lane's regions are the factors the table decides. Our entry
is the base `2b50c5450c6a` (244,297,118.60, board 33.62341 on Dec 3).

| Region | Now (base) | Level | What was tried, what is left |
|---|---|---|---|
| λ_eff (weights at fixed words) | 46.861619, 1,612 ppm above the proved floor | L4 for these words (a KKT point; public refits) | our `refit.py` reaches 46.863257 from Flouro's weights and passes rung 2 to the digit: the tool exists, the public is ahead by 35 ppm |
| the shape (inner prep T 4,137, workspace 287) | (9,127,45) | L0, DRY for smaller groups | every smaller group loses 3-11 mHa at equal capacity; fewer groups sit on the C-curve |
| the relations a table offers its loaders | 63-65 (bits 0-1 of ten batches), r = 23-24 | L0: the co-design | priced (5 a relation at r ≥ 25, P(r) = 75 + 39⌊r/6⌋ + tail below 22); planted by `plant_levels.py` with dealing; 12 a batch (r = 18) beats 3,225 a pass, 17 (r = 13) by 5.4%; blocked by rounding quality (the codes cost about 225 mHa² after repair, the gate has no room) |
| the rounding to 7-bit words | ours 21.12 mHa from 13.03 (276 mHa²), signed range by exact conversion | L2 | staged, budgeted, re-planted codes; the public pays about 251 *with* its relations; next: the rounding-aware objective (`--eps`) |
| one-body rows | public 20.000 mHa | `dfthcsos3`'s `six_rows.py` | 16.4 free, 26.9 under bit-0 codes (search short by about 10) |

## Cross-file table (factorizations on Flouro's word table; `docs/dfthcsos/public.md` §3 has the other shapes)

| File | Weights by | λ_eff | Cost (rung 3) | License | Different in |
|---|---|--:|--:|---|---|
| `2b50c5450c6a` | goodpjw2008 v3 | 46.861619171 | 244,297,118.60 | Apache-2.0, author's statement | cheapest; starts from Flouro's own weights. **The task's base since Dec 3** (`dfthcsos2`, `gen/dfthcsos/base.cc`, `85be1ef`) |
| `bc6b54db965d` | goodpjw2008 v2 | 46.861665172 | 244,297,358.41 | Apache-2.0 | |
| `1a517055de45` | goodpjw2008 v1 | 46.861869656 | 244,298,424.42 | Apache-2.0 | descends from `a15f8e88` |
| `1c3550fe83cd` | jindata | 46.862628691 | 244,302,381.39 | Apache-2.0 (catalogue) | `a15f8e88` on the gates |
| `bca4e3aba705` | 奶龙 (`dennis6886`) | 46.862629652 | 244,302,386.40 | Apache-2.0 (catalogue) | `a15f8e88` refit |
| `7961b0d6d9ae` | HW-32 `a15f8e88` | 46.862715071 | 244,302,831.70 | author disputed | not built on |
| `2464e562c0c9` | goodpjw2008 v50 | 46.863982856 | 244,309,440.86 | Apache-2.0 (catalogue) | |
| `a6f864cf6dea` | Aaron Flouro's own | 46.865644405 | 244,318,102.78 | Apache-2.0, NOTICE | the first base; its loaders are every row's |

All eight share the words, the tree and the 15 loaders; only `W` and `H2_I` differ.

## Decisions

- **Dec 3, the sweep.** Five new public files measured to rung 3, credited, and one inbox line written:
  re-base on `2b50c5450c6a` (the factorization file alone changes). `public.md` §10.
- **Dec 3, brief milestone 1 is cut down.** It asked for our own weights at Flouro's words run to rung 3,
  "a candidate at the public frontier with a clean licence". The public now has that candidate at a KKT
  point (`2b50c5450c6a`), so a refit of ours at fixed words would gain a few ppm at best. What stays from
  the milestone is the check that this lane's gate code agrees with the official numbers; the eight files
  above sit within 4e-11 Ha of the gates and are the test vectors.
- **Dec 3, method (the skill decides where the brief differs).** A table cannot be changed in place: any
  word that changes a vector needs new loaders, which is `dfthcsos2`'s compiler. Until that exists this
  lane works on what needs no loader: which shapes can meet the gates at all (continuous vectors), and
  what they would cost.

- **Dec 3, fits run on the GPU.** A fit of error_2 needs tens of thousands of steps (Team ThemBones' logs:
  20,000 L-BFGS and 200,000 Adam steps per table), and a step is two 405 × 2,926 × 2,926 products. On 8 CPU
  threads that is 3.3 steps a second; on the RTX 5070 in float32, with the loss written as a difference
  from a float64 reference (`tools/fit_gpu.py`), 150. torch lives in a venv of this lane
  (`runs/dfthcsos/venv-gpu`; nothing in `.venv` or `kit/` changed). The integrator's conditions (inbox,
  Dec 3): one fit at a time through `./q --gpu -n 2`, under 6 GB on the card, and stop at once if Jake says
  the desktop is slow. A CPU job of many minutes goes through `./q --long`.
- **Dec 3, what "feasible" means for a shape.** Not the continuous error alone. Team ThemBones' records
  (Apache-2.0, read as text: `credits/dfthcsos/src-thembones-generators.md`) say their continuous
  (9,127,46) points end near 12.2 mHa and the 7-bit table made from one ends at 19.996: of the 400 mHa²
  the gate allows, about 150 is the continuous fit and 250 is the rounding. So a shape is judged by what
  it is after rounding to words, with the control (9,127,45) put through the same tools.
- **Dec 3, word descent is dfthcsos3's tool.** `six_words.py` (dfthcsos3) prices single word moves
  exactly, keeps each word's wire and re-prices moves one by one in float64; this lane's
  `descent_gpu.py` did the same with less care and was removed before its first run. This lane uses
  `six_words.py` as it is; the final refit with all four gates (`refit.py`) is this lane's piece for both.
- **Kit news taken in (integrator, Dec 3):** `kit/replay.h` for any generator that changes or transplants
  into a public base (this lane writes none of its own); `vqk diff` as the first look at a new public
  loader; solvers installed (not needed here yet).

## What the measurements say so far

Every number is error_2 in mHa, one-signed squares, from `tools/fit_gpu.py` unless said otherwise; logs
and checkpoints are in `runs/dfthcsos/fits/` (git-ignored), named as in the first column.

| run | shape | from | steps | error_2 | note |
|---|---|---|--:|--:|---|
| `ctrl_9_127_45` | (9,127,45) | the public best's words and weights (20.0000) | 40,000 Adam | 14.005 | 274 s |
| `opt_a`, `opt_b`, `opt_c` | (9,127,45) | `ctrl_9_127_45` | +20,000 Adam, three schedules | 13.881, 13.939, 13.832 | Adam crawls |
| `diag_b` | (9,127,45) | `ctrl_9_127_45` | 3,000 L-BFGS | 13.394 | 34 s: L-BFGS (below) does in 34 s more than Adam in 130 |
| `ctrlL` | (9,127,45) | `diag_b` | +30,000 L-BFGS | **13.031** | 342 s; the last 2,500 iterations gained 0.006. The control for everything below |
| `c44` | (9,127,44) | `ctrlL`, `dropc:1` (187.3) | 10,000 L-BFGS | 13.861 | |
| `c43` | (9,127,43) | `ctrlL`, `dropc:2` (329.6) | 10,000 L-BFGS | 14.684 | |
| `c42` | (9,127,42) | `ctrlL`, `dropc:3` (472.5) | 10,000 L-BFGS | 15.672 | |
| `c40` | (9,127,40) | `ctrlL`, `dropc:5` (757.4) | 10,000 L-BFGS | 17.683 | |
| `b111` | (9,111,45) | `ctrlL`, `dropb:16` (734.6) | 10,000 L-BFGS | 20.247 | still falling 0.34 per 2,500 |
| `b95` | (9,95,45) | `ctrlL`, `dropb:32` (1,848.8) | 10,000 L-BFGS | 31.340 | |
| `b79` | (9,79,45) | `ctrlL`, `dropb:48` (3,159.2) | 10,000 L-BFGS | 49.741 | |
| `s18_63_22` | (18,63,22) | `ctrlL`, `split:2` (7,740.9) | 10,000 L-BFGS | 32.714 | still falling 1.45 per 2,500 |
| `rand_9_127_45` | (9,127,45) | random vectors, small weights (143,846) | 30,000 L-BFGS | 19.212 | still falling 0.21 per 2,500: from nothing the control is 6 mHa behind its warm start |
| `sg45_k` | (9,127,45) signed | `ctrlL`, mixed signs priced at 6.6e-6 Ha² per Ha of Λ | 10,000 L-BFGS | 12.834 | 180 squares mixed, Λ +0.037 Ha (0.007% of the cost) |
| `sg45_free` | (9,127,45) signed | `ctrlL`, mixed signs free | 10,000 L-BFGS | 12.533 | every square mixed, Λ +38.4 Ha (6.8%): not worth it |
| `sg40_k` | (9,127,40) signed | `ctrlL`, `dropc:5`, priced as `sg45_k` | 10,000 L-BFGS | 16.331 | against 17.683 one-signed; Λ +0.54 Ha (0.10%) |

**The optimizer.** Adam restarts every parameter at a full step and disturbs a converged table (a refit
raised the error); it is kept only as `--adam`. L-BFGS with a diagonal Gauss–Newton start (8|z_b|² for a
vector's components, 16q²|x_c|² for the weight variable q, W = q²) took 5.7 evaluations an iteration at a
mean step of 0.02 until the diagonal was scaled by the last curvature pair; since then 1.03 evaluations
an iteration, 11 ms an iteration at the public shape.

**Rounding the control to 7 bits** (`tools/round_gpu.py`, from `ctrlL` at 13.031 mHa; the public table at
these vectors' origin is 20.000 mHa, 19.58 with the best weights):

| run | how | error_2 on the integer words |
|---|---|--:|
| `ctrlL.r7` | stages of 25% of the free angles, least impact first, 300 iterations a stage | 116.8 mHa (13.5 with 68% frozen, 20.7 with 90%: the sensitive angles were left for last, with nothing free to repair them) |
| `r7_sens` | the same, most sensitive first | 40.3 (all of it in the first stage: 21,431 angles frozen at once, predicted +96,054 mHa², 43.9 after the refit) |
| `r7_anneal_a` | every angle drawn to its word by a penalty rising from 0.03 to 30 times its impact, 30 refits of 200 iterations | 40.4 (18.7 after the first refit; the second lowered both the error and the remaining impact: the schedule was too fast) |
| `r7_naive` | every angle to its nearest word at once, then the weights refitted | 150.0 |
| `r7_budget_a` | most sensitive first, each stage sized to 2,000 mHa² of predicted damage, 500 iterations a stage | 30.7 (the last stage froze 63,578 angles at once: 21.6 → 32.5) |
| `r7_budget_b` | the same at 1,000 mHa² a stage, and no stage takes more than a quarter of the damage still to come | **21.115** (98 stages, 847 s) |

**The signed range** (Dec 3, afternoon). The loader compiler of `dfthcsos2` needs bit 5 ⊕ bit 6 of the
words of a slot to be one function of the address (`gen/dfthcsos/compile.cc`, "wires"); words in the
signed range [−32, 31] (angles in [−π/2, π/2)) give the zero function, which is how the public tables are
rounded. Every rounding above used arctan2 angles, 21% of them outside that range: **none of them is a
table the compiler takes.** `angles.encode_signed` gives the unique signed-range angles of a vector set
(round trip 4e-16); `round_gpu.py` now rounds in the signed range unless `--any-range`. Its price: 1,402 of
the control's angles sit within half a step of +π/2 and must take word 31; they are heavy (median mass
entering 0.04, against 0.001 for all angles) and carry 44,647 of the 139,413 mHa² that nearest-word
rounding would cost (96,552 without the range).

First signed-range runs (Dec 3, 13:40 to 14:10): `r7s_budget` (the `r7_budget_b` recipe in the signed
range) climbed to 49.7 mHa by stage 164, half the angles still free, and was stopped. Cause: the decode is
periodic, so the refits moved free angles past ±π/2, where their nearest legal word is far. `round_gpu.py`
now holds every free angle inside the range by a penalty that stays on through every refit, after a short
pre-phase that brings the start inside (`--edge`, default 1 to 1,000 over 6 refits). `r7s_hold` measures it.
**Until it does, 21.1 mHa is an any-range number: no compilable 7-bit table of ours exists yet.**
`r7s_hold` (stopped at stage 54, its answer in): the hold works (no free angle outside the range after the
pre-phase) but pulling the 1,402 heavy angles inward cost 5 mHa before any freezing (13.03 → 17.95), and
the stages then plateaued at **31.6 mHa**. The better start is `dfthcsos3`'s (inbox, 14:22): an angle
more than half a step past the last word has a parent remainder under 0.24% of its edge's mass; zero the
remainder and the signed encoding puts the angle at −π/2, a legal word, for nearly the same vector. On
`ctrlL` that takes the first-order damage from 139,413 to 94,571 mHa² (any range: 96,552) before any
refit. Its tool is `six_gauge.py prep` (dfthcsos3's); the next signed-range rounding here starts from it.

**The rounding is near the public's now**: `r7_budget_b` pays 276 mHa² (13.03² → 21.12²) against about 251
in ThemBones' record (148.45 → 399.8). Most of it is paid in the first 40 stages, the 2% most sensitive
angles. For a shape to pass at 7 bits by these tools, its continuous error_2 must be about √(400 − 270) ≈
11.4 mHa or less, before error_1 is counted; the control itself (13.03) does not yet.

Not at the public's quality yet (they pay about 250 mHa² for the rounding; these pay 1,450). 61% of the
sensitivity sits in a tenth of the vectors (11 vectors hold 12.5%). The tree is not the lever: the best
possible tree for this table (a Huffman tree on the orbitals' weighted second moments, which is exactly
what the first-order sensitivity depends on) is 4.4% better than Flouro's.

- **Rounding to the nearest word is useless**: the control at 14.005 mHa, every angle rounded to 7 bits
  with the weights kept, is 174.7 mHa (`tools/angles.py`). The first-order model there (the expected rise
  of error_2² is the angle variance times S = Σ 4|z_b|² m_bi, S = 563.9 Ha²/rad² for the control) gives
  113,232 mHa² for random errors of the rounding's size against 110,193 measured, so the model is right
  and independent rounding costs 440 times what the public's staged rounding ends up paying.
- **Squares of rank at most 63 cost almost nothing; sharing vectors is what costs.** The relaxation
  `fit_gpu.py --ops solo:63` gives every square its own 63 vectors (one-signed, so each square is a PSD
  matrix of rank ≤ 63) and keeps 405 squares: every (R,63,C) table with R·C ≤ 405 is a point of it. From
  the control it reached **4.08 mHa in 2,500 L-BFGS iterations** (`solo63_405`, stopped there: 9
  iterations a second), against 3.90 for the best rank-405 approximation with no constraint at all. (The
  CPU version, `tools/rank_floor.py`, had stopped at 26.6 after 600 iterations; that was its step limit,
  not a floor.) So a small-group table loses nothing to the rank of its squares; it loses through each
  vector having to serve every square of its group. The capacity scan below measures exactly that.

**The capacity scan from scratch** (every shape from random vectors, 30,000 L-BFGS iterations, the same
for all; `rand_*` in `runs/dfthcsos/fits/`):

| shape | vectors | squares | error_2 at 30,000 | against the control from scratch |
|---|--:|--:|--:|--:|
| (9,127,45), seed 0 | 1,143 | 405 | 19.21 | (the control) |
| (18,63,23) | 1,134 | 414 | **29.85** | +10.6 mHa |
| (18,63,30) | 1,134 | 540 | 25.88 | +6.7 mHa (30% more squares closes 4 of the 10.6; priced 0.876 of the public best) |
| (14,79,29) | 1,106 | 406 | 27.43 | +8.2 mHa (the brief's first fallback) |
| (12,95,34) | 1,140 | 408 | 22.50 | +3.3 mHa (the brief's second fallback) |

Fewer groups at B = 127, warm from the control (`dropr`, then squares added back; 10,000 L-BFGS):
(8,127,51) 16.52 mHa, priced 0.970, where the control's own C-curve puts the same price ((9,127,41)
about 16.7 at 0.975); (7,127,58) 24.30 at 0.939, worse than that curve. Fewer rows buy no more than
fewer squares.

## Brief 4: DRY at today's engine (Dec 4, 07:03, the integrator's call)

The shape bet is closed: at B = 63 the vector count decides the fit, the shapes our compiler prices under the
base lack about 400 vectors, and the shapes that have them sit past the loaders' 128-qubit wall. The 6-bit half
closed on day 1 (`dfthcsos3`: one-body rows 27.5 to 32.2 mHa against the gate's 20). This lane's curve, every fit
from random under the same treatment (`fit_gpu.py --init random:R,B,C,0`, 100,000 L-BFGS; error_2 in mHa by
iteration):

| shape | vectors | 10k | 20k | 30k | 50k | 70k | 100k |
|---|--:|--:|--:|--:|--:|--:|--:|
| (9,127,45) control | 1,143 | 23.38 | 20.34 | 19.21 | 18.16 | 17.56 | 17.15 |
| (18,63,23) | 1,134 | 35.19 | 31.22 | 29.85 | 28.75 | 28.23 | 27.88 |
| (18,63,24) | 1,134 | 35.18 | 31.79 | 30.39 | 29.14 | 28.44 | 27.95 |
| (18,63,26) | 1,134 | 34.24 | 30.80 | 29.43 | 28.17 | 27.65 | 27.00 |
| (24,63,20) | 1,512 | 24.17 | 20.41 | 18.98 | 17.69 | 17.15 | 16.78 |
| (28,63,17) | 1,764 | 21.61 | 18.27 | 16.99 | 15.81 | 15.30 | 14.86 |

The curves never cross: a shape's place is set by its vectors within the first 10,000 iterations, and the gap
at 1,134 vectors (about 10 mHa) holds to the end. With the loader wall (`dfthcsos2`: 253 a loader to about A
1,340, then 439 at A 1,588 and 507 at 1,840) and λ_eff flat across shapes (`dfthcsos3`: +0.03% to +0.08% at stage
A), no shape passes step 2. **What would reopen it**: a 4|7 loader near 260 at A 1,588 to 1,840 (no build priced
to it), or planted relations cheap enough to pay that loader (the co-design, DRY). The (24,63,20) push for the record
(`b63_24_20_b`, 100,000 more from its own point): 16.78 → **16.23 mHa** at 200,000 (−0.16 in its last 50,000),
still about 3 mHa above the port's room (about 13.5) and past the loader wall.

## Brief 4 step 2: the capacity scan at B = 63 (Dec 4)

The question the Dec 3 closure left open: do small groups lose because of their group size or their vector
count? Every fit from random (`fit_gpu.py --init random:R,B,C,0`), 100,000 L-BFGS, the same treatment as a
control at the public shape (`runs/dfthcsos/fits/b63_*.log`):

| shape | vectors | squares | error_2 (mHa) | addresses A | a loader at our compiler (dfthcsos2) |
|---|--:|--:|--:|--:|--:|
| (9,127,45) control | 1,143 | 405 | 17.153 | 1,219 | 253 |
| (18,63,23) | 1,134 | 414 | 27.877 | 1,210 | 253 |
| (18,63,24) | 1,134 | 432 | 27.954 | 1,210 | 253 |
| (18,63,26) | 1,134 | 468 | 27.001 | 1,210 | 253 |
| (24,63,20) | 1,512 | 480 | 16.779 | 1,588 | 439 (past the 128-qubit wall) |
| (28,63,17) | 1,764 | 476 | **14.856** | 1,840 | 507 |

**The vector count decides, not B or C**: at 1,134 vectors C from 23 to 26 moves under 1 mHa and every shape is
10 mHa behind; at 1,512 the small groups already beat the control, at 1,764 by 2.3 mHa. λ_eff does not stand in
the way (`dfthcsos3`: (24,63,20) +0.08% over the control at stage A). **Step 2 fails at today's engine**: the
shapes our compiler prices under the base (R = 18, A = 76 + R B = 1,210: (18,63,23) needs λ_eff under 48.84)
lack about 400 vectors, and the shapes that have them sit past the 4|7 cache's 128-qubit wall (about A 1,340),
where a loader costs 439 to 507 and a 5% gain would need λ_eff 2.3% to 7.5% under the base even with the best
sliding cache priced (279 to 291 a loader, `dfthcsos2` 05:49; the integrator: no build). What would revive it:
a loader near 260 at A 1,588 to 1,840, which on a generic table only planted relations give (the co-design,
DRY), or the same capacity at fewer addresses, which A = 76 + R B does not allow.

## Small groups at 7 bits: DRY (Dec 3, 16:00)

The family of brief 1 is closed, by its own kill criteria. The evidence:

- **Every smaller group size loses at equal capacity**, under identical treatment from random starts:
  (12,95,34) +3.3 mHa, (18,63,30) +6.7, (14,79,29) +8.2, (18,63,23) +10.6 against the control's 19.21.
  Warm starts from the control tell the same: (9,111,45) 20.25, (9,95,45) 31.34, (9,79,45) 49.74,
  (18,63,22) split 32.71, against the control's 13.03.
- **What they lose is sharing, not rank**: a square of rank ≤ 63 with its own vectors costs nothing
  (the relaxation reaches 4.08 mHa with 405 squares). A group's vectors must serve all its squares, and
  below about 127 vectors a group stops being overcomplete enough to do that.
- **The gate needs about 11.4 mHa continuous** with this lane's rounding (about 276 mHa² paid at 7 bits,
  unchanged when the first-order sensitivity S is cut by 74%: `aw003`, 13.48 → 21.54). The control itself
  (13.03) is not under it; no smaller group comes near.
- Brief 1's kill test: B ≤ 63 at 1,134 vectors is at 29.85 (the test said above 30) and still 6.7 behind
  with 540 squares; (14,79,29) and (12,95,34) "once each" both fail. The 1,512-vector test was not run:
  priced at today's compiler, (24,63,17) costs more than the public best even if it passed.

What is left of brief 1's list: 6-bit words are `dfthcsos3`'s; mixed signs and the information diet are
worth about half a percent each and are paid in error budget that 7-bit rounding does not have today
(the table above). And today every new table pays the loader compiler's gap: 252 to 253 Toffolis a
loader without planted relations, 225 to 227 with them, against Flouro's 199 to 245 on his own words.

**The final refit works** (`tools/refit.py`, brief milestone 1's numerics chain). Its model of the four
metrics agrees with the verifier's own function on Flouro's unmodified table to about 1e-12 (λ_eff
46.865644404549 against 46.865644404545). From Flouro's own weights on his words (each square's sign
kept; the 49 weights that opposed their square's sign made to agree), the PHR augmented Lagrangian with
smoothed |x| reached **λ_eff 46.8637220** in 210 s, every gate passing by the official function
(error_1 19.99990, error_2 19.99990 mHa, E_gap floor + 7.5e-8, the row matching unchanged). That is past
goodpjw2008's version-50 refit (46.863983) and short of the base's version 3 (46.861619, which also holds
an eigenvalue of h₁′ at zero and sweeps gauges between continuations). A longer run (14 outer rounds of 500, 439 s) reached
**46.8632566**. Packed as a candidate (`tools/pack_candidate.py`: our `submission.npz`, Flouro's 15
loaders since the words are his) it **passes rung 2 at 244,305,654.927, the predicted cost to the last
digit** (ledger `20261203-150807-5866`): the factorization side of our pipeline is proven end to end.
For the weights at fixed words the public is still ahead by 35 ppm (goodpjw2008's version 3) and stays
the base; what this buys is that any table of ours can now be taken to the gates and priced.

**What the small levers cost in error budget** (all at the public shape; error budget in mHa² of error_2²,
against the 400 of the gate):

| lever | gain | error_2² it costs | from |
|---|--:|--:|---|
| one square fewer (C 45 → 44) | −0.63% | +22 continuous (13.03² → 13.86²) | `c44` |
| one bit fewer on the 10 least sensitive word columns | about −0.57% (37 output Toffolis a pass at 3.7 a free bit) | about +12 of rounding (they carry 1.6% of S; a bit fewer is 4× the variance) | `ctrlL`, S by column |
| the same on 20 columns | about −1.1% | about +37 (4.9% of S) | |
| mixed signs, priced | +0.007% to +0.10% of Λ | −5 at C = 45, −53 at C = 40 | `sg45_k`, `sg40_k` |

S by the depth of the column's child in the tree: depth 1: 30.3%, 2: 31.8%, 3: 23.2%, 4: 11.4%, 5: 3.2%,
6: 0.15%. Every lever is about half a percent and is paid in error budget, and today's signed-range
rounding has none to give: the control rounds to 31.6, not under 20. The table lane's levers wait on
the rounding.

**The one-body side** (`tools/onebody.py`, on the public base's two-body words and weights, its one-body
rows and offsets thrown away and made again): offsets by the smoothed continuation, then the 76 rows
rounded in stages with the offsets free: **error_1 14.90 mHa** (gate 20; nearest words give about 96,
ThemBones' log), Λ 282.99, λ_eff 46.9143 against the public's 46.8616 (E_gap 1.0e-3 above its floor and
pos 1.46 Ha against 0.90). So the one-body rows are not what limits a table; λ_eff needs the final refit
(`tools/refit.py`), which trades error_1's room for λ. Its test: Flouro's own weights on his words
(46.865644) against goodpjw2008's 46.861619 (a KKT point by jinusun's audit).

## Relations: what the public table plants (Dec 3, 16:10)

`tools/relations.py` counts, per J = 5 batch, the GF(2) combinations of the 30 free output bits (bits 0
to 5 of batch k ⊕ batch k−1, per slot) that equal a function of the low address bits plus a function of
the high bits on every address: what the compiler takes for free (my reading of `compile.cc`; asked
`dfthcsos2` to confirm, inbox 16:05). On Flouro's table, each loader at its own split:

| batches | split | relations each | independent outputs | output bits in a relation |
|---|---|--:|--:|---|
| 2, 4, 6, 8, 12 | 4\|7 | 6 | 24 | bits 0 and 1 of all five slots |
| 3, 9, 10, 13, 14 | 4\|7 | 7 | 23 | bits 0 and 1 of all five slots |
| 0, 1, 5, 7, 11 | 3\|8 | 0 | 30 | — |

65 in all (the NOTICE says 69), matching the compiler's 23 or 24 independent outputs. Forcing bit 0 of
every slot of batch 2 to be separable changes nothing (`plant_probe.py`: 0 flips): **five of the six
relations of a 4|7 batch are "bit 0 of slot s of batch k ⊕ batch k−1 is separable"**, one per slot, and
the sixth (or seventh) sits among the bit-1s. As a constraint on words: bit 0 of w_i ⊕ w_{i−J} =
g(low) + h(high), 92 free bits a column instead of 1,219. The structure is
narrow: the ten lowest bits of a batch carry 3 or 4 bits of non-separable information instead of 10.
That is ThemBones' "codes" (bit 0 and bit 1 of a word column constrained on every 16-address block,
`chem_cd7_round.py`'s header), so planting belongs inside the staged freezing (freeze a low bit only to a
value its batch's code allows), not in a pass after it. At 6.5 Toffolis a relation a loader, the public's
65 are worth about 420 Toffolis a pass, which is most of the gap between a fresh table (252 to 253 a
loader) and one with relations (225 to 227).

### What a relation is worth, and what it costs (Dec 3, 16:40)

**Price** (`plant_probe.py`: chosen output bits of one batch of Flouro's table forced separable, error
ignored; one loader through `gen_dfthcsos_compile --k`, on the Dell, `runs/dfthcsos/plant/out/`):

| batch | relations | Toffolis (engine) | | batch | relations | Toffolis (engine) |
|---|--:|--:|---|---|--:|--:|
| 1 | 0 (as in the public) | 253 (38) | | 2 | 6 (as in the public) | 226 (38) |
| 1 | 5: bit 0 of every slot | 228 (38) | | 2 | 6: bit 0 was already separable | 226 (38) |
| 1 | 10: bits 0 and 1 | 208 (47) | | 2 | 10: bits 0 and 1 | 208 (47) |
| 1 | 15: bits 0, 1 and 2 | 177 (47) | | 2 | 15: bits 0, 1 and 2 | 177 (47) |

About **5 Toffolis a loader per relation**, nearly linear, no cap up to 15. Our compiler is at 3,530 a
pass on Flouro's 65 relations; under the public's 3,225 needs about 61 more, i.e. about 8.4 a batch on
average, unless the compiler closes part of the gap itself.

**Cost** (`plant_codes.py`: bit-0 relations, codes chosen from the continuous table; first-order
nearest-word damage, before the staged rounding repairs most of it):

| codes | relations | runs per slot | damage with codes against without |
|---|--:|---|--:|
| the public's pattern (batches 2-4, 6, 8-10, 12-14), on `ctrlL` | 50 | 4 (lengths 4, 2, 4, 4) | 152,040 / 139,413 = ×1.09 |
| the same on `ctrlL_z7` (remainders zeroed, `six_gauge.py prep`) | 50 | 4 | 105,950 / 94,573 = ×1.12 |
| every batch k ≥ 1, on `ctrlL` | 70 | 1 (length 15) | 277,655 / 139,413 = ×1.99 |
| bits 0 and 1 in the public's ten batches, on `ctrlL_z7` | 100 | 4 per bit | 141,561 / 94,573 = ×1.50 |
| bits 0, 1 and 2 in the same ten batches, on `ctrlL_z7` | 150 | 4 per bit | 252,530 / 94,573 = ×2.67 |

(`plant_codes.py` is now an exact dynamic program per address and slot along the slot's columns, with the
word's residue mod 2, 4 or 8 as the state; on bit 0 it reproduces the run method's 105,950 to the unit.)

What would beat the public's 3,225 with today's compiler: the ten relation batches at 15 relations (bits 0,
1 and 2; about 177 a loader) and the five others as they are (about 254): 10 × 177 + 5 × 254 ≈ 3,040 a pass,
−185 (T −370, about −2.9% of the cost). Bits 0 and 1 alone (about 208 a loader) give about 3,350: not
enough. **Relations across slots are the cheap ones** (`plant_levels.py`: one bit level at a time, a batch's J bits
as one 32-state variable, exact per address; masks are slot 0 with each other slot; all in the public's ten
batches, on `ctrlL_z7`, first order):

| plan | relations | damage | pass if 5 a relation |
|---|--:|--:|--:|
| bit 0, single slots (the public's form; the level chooser gives the same 105,950) | 50 | ×1.12 | |
| + bit 1, two pair masks | 70 | ×1.13 (+923 mHa²) | |
| + bit 1, four masks | 90 | ×1.17 | ≈3,405 |
| + bit 2, two masks | 110 | ×1.21 | ≈3,305 |
| **+ bit 2, four masks** | **130** | **×1.39** | **≈3,205** |
| + bit 3, four masks | 170 | ×2.29 | ≈3,005 |
| + bit 4, four masks | 210 | ×6.48 | |
| plan 130 + relations in the relation-free batches 1, 5, 7, 11 | 162 | ×2.79 | |

(Against bit 1 as single slots: 50 more relations for +53,928 mHa².) The relation-free batches are the
chains' breaks and must stay free; inside the runs, a relation across slots lets each address fix its
parity on the cheapest of four or more words.

**The price law** (`dfthcsos2`, inbox 17:37, from its compiler; my probes agree where measured): the
compiler counts only r, the rank of a batch's 30 output bits modulo separable functions; which bits a
relation involves never matters, so a cross-slot relation is worth a single one. At 4|7 (r ≤ 21) a loader
costs exactly **P(r) = 75 + 39·⌊r/6⌋ + tail(r mod 6)**, tails 0, 8, 16, 24, 30, 38 (r = 15: 177; 17: 191;
18: 192; 20: 208; 21: 216); above that the 3|8 engine wins (about 252 at r = 30, 225 to 228 at 22 to 25).
So relations pay from 30 down to 25 (about 5 each), almost nothing from 25 to 22, then in whole groups of
six below 22. My two cross-slot probes differed in r and in the engine that won, not in kind.

Plans priced by it (ten relation batches, the five others at 252 and the first loader at 261):

| relations a batch | r | a relation batch | pass | against the public's 3,225 | predicted cost (T; base 244,297,118.60, T 12,872) |
|--:|--:|--:|--:|--:|--:|
| 6 or 7 (the public's) | 23 or 24 | about 226 | about 3,530 | +305 | 255,874,282 (+4.74%) |
| 12 (5 bit-0 + 4 bit-1 + 3 bit-2) | 18 | 192 | 3,189 | −36 | 242,930,634 (−0.56%) |
| 13 (plan "c") | 17 | 191 | 3,179 | −46 | 242,551,055 (−0.71%) |
| 17 | 13 | 161 | 2,879 | −346 | 231,163,681 (−5.38%) |
| 18 | 12 | 153 | 2,799 | −426 | 228,127,048 (−6.62%) |

Predicted cost by `shape_cost.py` (Q 405 unchanged), at the base's λ_eff and with the gates passed, which no
coded table of ours does yet. Bit 0 alone gives at most five relations a batch (r ≥ 25) and never beats the base
(the integrator's 23:13 menu: 20 relations +7.15%, all 75 about +2.7%); break-even is r = 18 in the ten relation
batches or about r = 20 in all fourteen (241,791,896, −1.03%; r = 21: 246,043,183, +0.71%).

**Static codes do not survive the rounding** (`r7z_pub10`: the public's 50 bit-0 relations, codes chosen
once from `ctrlL_z7`, then `round_gpu.py --residues`, the `r7_budget_b` recipe): **30.87 mHa**, against
about 23.4 uncoded by the same recipe in the signed range (`dfthcsos3`'s `r7z_b1000`; 21.12 in the any
range): about 400 mHa² for 50 relations.
First order said +12%; the run paid hundreds of mHa². The curve says where: stage 1 is normal (14.2),
then it climbs through the middle stages (22.6 at stage 40, 29.1 at 60) as the light angles freeze. The
refits move the free angles by up to a step, so a parity chosen at the start is often the far one by the
time its angle freezes. The public's rounding re-chooses its codewords at every stage, consistent with
what is frozen; `round_gpu.py --replant` now does the same (`plant_levels.choose()` every few stages,
frozen words pinned, free angles priced where they are, the codes warm-started from the last ones; no
frozen word ever against its code). **`r7z_L0rp` (re-planted every 4 stages, the rows in the objective):
28.46 mHa**, a third of the codes' cost recovered (810 mHa² against 953 static and 549 uncoded). It
tracks the static run stage for stage until about stage 60: after the first few hundred addresses
freeze, a run's codes and start bits are fixed whatever the chooser does, and the damage comes as light
angles freeze on legal words up to a step away. Next: `--legal`, the refits' pull toward each angle's own
legal word (`r7z_L0lg1`: strong on the next 2,000 in line; `r7z_L0lg2`: weak on all). The strong pull
hurts (31.4 mHa by stage 40, where the run without it stood near 24); both stopped.

**The signed range was never needed** (`dfthcsos3`, inbox 17:58): an any-range table converts exactly into
the signed range with every wire 0 (`six_gauge.py convert`: w, −w and 64 ∓ w share |cos| and |sin|, the
cosine signs are a gauge). So `r7_budget_b` is a compilable 21.115, the uncoded signed-range 23.42 was the
hold's price, and coded tables are rounded in the any range and converted after. The conversion keeps a
word's parity (bit 0) but not its residue mod 4, so this holds for bit-0 codes; codes on bit 1 and above
need the conversion's choice made consistent with them. `plant_levels.choose()` and `--replant` now take
the any range. **`r7a_L0rp`** (bit-0 codes re-planted, any range, on `ctrlL`): **26.28 mHa** against
`r7_budget_b`'s 21.115 by the same recipe: the public's 50 bit-0 relations cost our rounding about 245
mHa² in the any range (261 in the signed range). The public carries the same relations at almost nothing:
its whole rounding is about 251 mHa² with 65 relations, below our 276 with none. So the gap is the method
under codes. A pull of the free angles toward their legal words fails at any strength (`r7a_L0lg05`, weak
on all: 43 mHa; with tens of thousands of constrained angles even a small pull amounts to rounding them at
once).

**Dealing is the lever** (Dec 3, 19:10; found independently by `dfthcsos3` from the public toolchain's
record, ThemBones' `chem_rk7_relplace.py`, and in `chem_cd7_round.py`'s `deal_order`, both read as text).
Which vector of a group sits at which of the group's 127 addresses is free: error_2 does not see the order
(move a vector's weight row with it), but the codes are functions of the address. `plant_levels.py --deal`
solves the placement with the codes: per group a linear assignment of rows to addresses, priced by
`choose()` itself on every row-address pair at the present codes, alternated with the codes; it writes the
reordered checkpoint (`--out-table`). First order on `ctrlL` (signed range, the rows in the objective):

| plan | relations | r | pass | damage undealt | dealt |
|---|--:|--:|--:|--:|--:|
| the public's bit-0 pattern | 50 | 23-24 | ≈3,530 | ×1.09 | **×1.004** |
| + bit 1 (4 masks) + bit 2 (3 masks) | 120 | 18 | ≈3,189 | ×1.33 | **×1.05** |
| + bit 2 (4 masks) + bit 3 (4 masks) | 170 | 13 | ≈2,879 | | ×1.28 |
| + bit 4 (1 mask) | 180 | 12 | ≈2,800 | | ×1.39 |

(`dfthcsos3`'s `six_place.py` does the single-level version and measured ×1.006 for the 50 bit-0
relations.) **After the staged rounding it does not hold**: `r7a_L0deal` (dealt, any range, re-planted)
**25.95 mHa**; `dfthcsos3`'s `r7a_place` (placed, static codes) 27.84; undealt re-planted 26.28; uncoded
21.12. The codes still cost about 225 mHa² after repair, whatever their first-order cost.

Reading (Dec 3, 19:45): first-order nearest-word damage does not predict what the staged rounding pays,
here as with the rounding-aware fit. What the codes take is repair capacity: inside a run every word after
the first takes its parity from the codes at its address, so the light angles that repair the early
freezes can only use every second word, a 6-bit grid, and their repaired damage is about four times
larger. The damage curve agrees (it accrues in stages 30 to 60, the light angles). The public's tables
have the same runs and pay this too; since their whole rounding with 63-65 relations is about 251 mHa²,
their uncoded rounding must be far below our 276. **The binding gap is our basic rounding quality, not the
codes**: the co-design's plans (12 to 18 relations a batch) need a rounding that leaves room for a
fourfold cost on the light angles.

**The chain holds the plan end to end** (Dec 3, 20:15): `r7a_L0deal` (two-body, any range, 25.95 mHa) →
`six_gauge.py convert` (exact, every wire 0, bit 0 of every word kept, all 80,010 residues kept) →
`six_rows.py` with the run's final one-body codes (`dfthcsos3`'s tool; error_1 27.83 mHa, all 5,320 row
residues kept; its stage-A offsets landed at E_gap 4.08, λ_eff 47.90, which the final refit would have to
repair) → `relations.py` on the full 1,219-address table: **exactly the 50 planted relations**, bit 0 of
every slot in the ten relation batches. So planting is mechanically solved for any table that passes the
gates; what stands in the way is the rounding's error. Dead words (`dfthcsos2`'s `dead_words.py`) are free
parities: under codes `round_gpu.py` now freezes them last so the codes can spend them.

**The rounding-aware objective fails** (`r7a_eps05`, `--eps 0.5`, uncoded): 29.35 mHa against 21.12. With
`dfthcsos3`'s attempts (second pass 20.98, LNS 20.98, exact descents nothing, smaller stages and anneals
worse; freeing 4,286 angles of the worst regret only takes the table back to 20.36, so the damage is spread),
nothing of ours gets the uncoded control below 21.0, and the codes then cost about 225 mHa² more.

**Where the family stands (Dec 3, 20:35).** Price settled (12 a batch beats 3,225 by 0.6%, 17 by 5.4%);
codes planned exactly with dealing; the whole chain keeps every planted relation; our refit and packer pass
rung 2. Blocked on one number: our 7-bit rounding pays about 276 mHa² without codes and about 500 with the
public's 50 bit-0 relations, where ThemBones' recorded rounding pays about 251 with 63. Recommendation:
port ThemBones' rounding (`chem_cd7_round.py`, Apache-2.0, read so far as text: open codewords re-chosen at
every stage, row dealing, twin rows, its rounding-aware descent, row-scaled angles, its FULL/LONG
schedules) faithfully into torch, credited, and measure it on `ctrlL` with and without codes before
inventing more.

What its options say already (`chem_cd7_round.py` main(), read as text): (1) **3,000 L-BFGS iterations a
stage** by default (ours: 500), with the note "half of the rounding price is paid before 4% of the entries
are frozen and 86% before 20%, so the early stages get the time" (`dfthcsos3` has 1,500 queued);
(2) **the freezing order** by a weight-compensated stiffness S_kk, the damage of rounding entry k after all
other free variables re-optimize, i.e. 1/(H⁻¹)_kk; their linear model prices that order (`sdiag`) at 0.33
of the plain impact order and a sensitivity order like ours (`stiff`) at 0.46, and `sdyn` recomputes it
from the present state while the rounding runs; (3) a fixed schedule of frozen shares, 33 stages from
0.05%; (4) twin rows, a pull with a rising strength, row-scaled angle variables. Plan: (2) first, as
`round_gpu.py --order sdiag`, with (H⁻¹)_kk estimated on the card by random probes and conjugate-gradient
solves on Hessian-vector products.

### The port (Dec 3, evening; integrator 20:30: "(a), go")

**What made their table.** Not `chem_cd7_round.py` but its descendant `chem_t10_frelgcjl.py` (run options in
`tools/sh/chem_t10_s5tick.sh`): `--schedule fine4` (240 stages), `--iters 10000 --late-iters 4000 --final 20000`,
`--rank sdyn --rank-cond 0.01` (freeze order by the stiffness with the weights, and the other free angles of the
group, re-solved, recomputed from the present state), Levenberg-Marquardt windows below 10% and above 75% frozen,
a tree searched per layout, relations placed while rounding, seed races, up to 900 minutes a run.

**The continuous table is part of the gap, the rounding most of it.** Their parent `g2c` was 148.45 mHa² at
C = 46 (12.18 mHa); ctrlL is 169.8 at C = 45. Their table rounded to 397.21 mHa² with 63 relations: about 249 of
damage WITH codes, against our 276 without and about 504 with 50. Uncoded under 20 on ctrlL needs damage under 230.

**Their one-group linear model** (`docs/dfthcsos/tools/order_model.py`, their formulas re-derived in our
conventions; H_kk checked against a finite difference to 1e-9). One group, its weights re-solved, every other
group held; group 0 of ctrlL (mHa²):

| order | expected (uniform offsets) | nearest plane, actual angles | stages `full` | stages `fine4` | 4-best |
|---|--:|--:|--:|--:|--:|
| `sens` (ours) | 154.9 | 81.3 | 102.6 | 85.6 | 85.1 |
| stiff (\|w\|² mass) | 153.2 | | | | |
| impact (their default) | 253.3 | | | | |
| S_kk (their sdiag) | 144.6 | 72.4 | 86.0 | 75.1 | 70.6 |
| conditional, once | 140.2 | 74.4 | 89.9 | 73.5 | 69.0 |
| conditional, 29 recomputes | 139.4 | | | | |

Groups 4 and 8 (fine4 stages, sens → S_kk): 55.6 → 50.3 and 177.2 → 166.8 (nearest plane 52.7 → 50.6 and 175.2 →
166.4; `full` stages 61.9 → 53.2 and 192.0 → 175.5). Group 8 carries the most damage although rounding its words
alone costs the least (3,453 mHa², its weights absorb almost nothing: 3,944 held), so over the table the order is
worth about 7%: 276 → about 257 mHa², ctrlL at about 20.6 uncoded. The three groups' nearest-plane sum (309) against
the real 276 for all nine says the other groups absorb about two thirds of a group's damage, which this model leaves out.
Read: the order is worth 5 to 12% on the actual angles (S_kk against sens; 11-12% on group 0); the coarse `full` schedule costs 19
to 26% over deciding one word at a time and `fine4` 1 to 5%, which is why their final runs used `fine4`; K-best
along the order buys at most 5%, so joint decisions inside a stage are not a lever. **The tree is not a lever for
the uncoded rounding**: their searched tree prices 2% worse than Flouro's, on ctrlL (157.8 against 154.9) and on
their own table (178.4 against 175.0); their table is not easier to round than ctrlL in this model either (178
against 155), so what they do better is the process. Sizes: S of a group is 9,525², 2:50 and 3.05 GB on two cores.

**Written into `round_gpu.py`** (to run when the card is back, `./q gpu on`): `--schedule full|long|fineK`
(their cumulative shares, `schedules.py`), stage refits in blocks of `--block` with their stop rule (`--stop`
2e-9 Ha a block) and guard (a block that raised error_2 is undone), `--late-iters/--late-from`, and the orders
`stiff`, `impact`, `sdiag`, `cond` (`group_stiffness()` on the card in float64, about 2.3 GB a group;
`test_stiffness.py` checks it against `order_model.py`). Queued behind the hold: the test, then `r7p_f4_sdiag`
and `r7p_f4_sens` (fine4, 3,000 iterations a stage, 1,500 after 25%, stop rule): the order and the
schedule-with-convergence, against `r7_budget_b`'s 21.115. The Levenberg-Marquardt windows are ported too
(`StageLM`, `--lm-until/--lm2-from/--lm2-until` and the rest of their options): where their JAX code differentiates
through the decode, ours uses closed forms in the tangents dV/dθ (52 MB for the whole table), so a CG iteration is a
few small matrix products and their windows should cost minutes a run, not hours; `test_stiffness.py` checks J d,
J'Y, the exact Gauss-Newton diagonal and the gradient against finite differences. Not ported: the signed weights
with the sign-mixing term (ours are W = q² >= 0).

**First measurement of the port** (`r7p_f4_sdiag`: S_kk order recomputed every 4 stages, `fine4`, 3,000
iterations a stage; their stop rule never fired, about 60 s a stage). My mistake: `round_gpu.py`'s 3,000 s time
cap (a default from the budget runs) froze every free angle at stage 58, 3.6% frozen, so the run's end (96.4 mHa)
means nothing; the cap is now off under `--schedule`, and `--state` checkpoints every stage. Its first 57 stages,
against `r7_budget_b` (sens, budget stages, 500 iterations) at the same frozen share (error_2 in mHa; damage = error_2²
minus the continuous 169.8):

| frozen | r7_budget_b | r7p_f4_sdiag | damage |
|---|--:|--:|---|
| 1% | 14.94 | 13.84 | 53 → 22 |
| 2% | 15.65 | 14.49 | 75 → 40 |
| 3.6-4% | about 16.2 | 15.47 | about 93 → 70 |

Requeued in full, then the `sens` control at the same schedule and iterations, which separates the order from the
rest.

**The full run: ctrlL rounds uncoded to 19.6626 mHa** (`r7p_f4_sdiag`, integer words on the CPU; 240 stages,
9,477 s), against `r7_budget_b`'s 21.115: rounding damage 276 → 217 mHa² (−21%). The integrator's test (20:30:
"if the faithful port does not come under 20 uncoded on ctrlL, the gap is in the continuous table") comes out the
other way: the uncoded rounding gap is closed, and ctrlL's own continuous error (169.8 against their 148.45 at C =
46) is what is left of it. The trajectory (error_2 after the refit, mHa):

| frozen | r7_budget_b | r7p_f4_sdiag | damage (mHa²) |
|---|--:|--:|---|
| 1% | 14.94 | 13.84 | 53 → 22 |
| 2% | 15.65 | 14.49 | 75 → 40 |
| 10% | 18.91 | 17.60 | 188 → 140 |
| 25% | 20.64 | 19.04 | 256 → 193 |
| 60% | 21.05 | 19.55 | 273 → 212 |
| end | 21.12 | 19.66 | 276 → 217 |

An uncoded table is not a candidate (our compiler pays P(30) = 252 in every batch: about 3,789 a pass), so what
decides the family is the coded run: `r7p_f4_L0deal` (the same recipe on `ctrlL_dealt` with the public's 50 bit-0
relations re-planted every 4 stages; against `r7a_L0deal`'s 25.95), queued first, then the `sens` control. The room
is small: 400 − 386.6 = 13.4 mHa² at ctrlL's continuous error, so the codes have to cost almost nothing in this
recipe, or the continuous table has to improve (their 148.45 would give 34.8 more).

### Dead words as a table-side lever (Dec 4, the integrator's 01:09 request; `dead_anatomy.py`)

A word is dead when its parent orbital has exact zero amplitude: an earlier live edge on word 0 (its child subtree
dies) or on a quarter turn (the parent's later edges die). The 7-bit rounding of the vectors through the tree makes
them; C plays no part, R and B only through how sparse the fitted vectors are, and the tree's column order decides
which batches get them (none in batch 0, most in 8-14). The three tables are alike: base 2,329 (30.2 a bank over all
75 words), goodpjw2008/maoxin123 `4f6de86b7d57` 2,401, ctrlL rounded by us 2,648 (two-body rows); a batch's dead
words reach 4-25 of 77 banks per low column. Dealing (free in λ and error) fills, with one special low column a
loader and a loader served by a row dead in batch k or k-1, 186 → 694 of 999 special cells on the base (ctrlL 193 →
763): loaders 3-14 reach 35-65 banks (8-14: 57-65 of 71), loaders 1-2 only 19 and 38; two columns a loader run out
of rows (35%). dqi2's block-2 condition wants about 40 banks. Not on the base (its rows carry Flouro's relations);
on a co-design table the dealing must serve the codes too. Price of stage A's 4 a relation loader, if its point stage
works: 242,778,802 (−0.62%) on all ten relation loaders, 243,386,129 (−0.37%) on the six among loaders 8-14.

Dealt tables handed to dqi2 (`deal_dead.py`, `deal_pass.py`; files and README in `~/code/vqcc/runs/dfthcsos/tables/`):
loader 8 alone, slots 3 and 4 in column 7 at 39/41 banks (from 3/3): **stage A 130** (dqi2 06:39; Flouro's words
134, break-even 138), and the synthetic 45/45 also 130, so about 40 banks a slot is enough. A whole pass
(`flouro_dealt_pass`): rows are shared (a row dead in several deep batches serves one loader), so only loader 3
(47/44) and 8 (36/40) reach about 40; 12 and 13 about 30; the rest 0-30 on the weaker slot. Relations put back in
Flouro's pattern by flips fitted not to change a dealt cell's deadness (flips that move a live word onto or off a
quarter-turn multiple kill or revive subtrees; unprotected, the forcing undid the dealing).

### The 68-AND cache's V-closure from the table side (Dec 4, integrator 03:20)

ThemBones' rounding does not plant it (no V, kappa or cache in `chem_cd7_round.py`, `chem_t10_frelgcjl.py` or
their relation placers; V is found on the finished table, the closure met in the loader, with kappa toggles on the
"cheap bits" left over, weighted 4^bit). Ours can plant it after the plan, with a pure-high toggle (bit b of one
slot on the 16 rows of one block in V: V stays consistent, relations stay, the plan stays valid). First order on
the port's rounded ctrlL, cheapest block, median over the relation loaders: bit 0 0.22, 1 0.89, 2 3.6, 3 14, 4 57,
5 228 mHa² a toggle. So the table takes bits 0-1 (maybe 2); the high bits are the plan's.

The cheaper form for higher bits is a relation across slots (e.g. bit 1 of slot 0 ⊕ bit 1 of slot
1 separable): each address's parity can then be fixed by whichever of four or more words costs least, as in
the public's sixth and seventh relations; `plant_codes.py` does single-bit relations only so far.

The price of a relation depends on the run it sits in, not only on its count. A relation batch ties its
words' bit 0 to the previous batch's, so a slot's columns form chains with one free parity per address per
run; the public's five relation-free batches (0, 1, 5, 7, 11) are what keep its runs short. Planting more
relations means choosing where the chains break and which higher bits to add, at about 5 Toffolis each.
The measurement that decides it is the staged rounding with and without codes (`r7z_free`, `r7z_pub10`).

## Log

- Dec 3. Sweep: `1a517055de45`, `1c3550fe83cd`, `bca4e3aba705` (catalogue) and `2b50c5450c6a`,
  `bc6b54db965d` (notebook outputs) all pass rung 3 on their claims to the last digit. Learned: at fixed
  words λ_eff is finished; the public's own audit puts the least error_2 at these words at 19.584 mHa for
  C = 45 and 20.549 for C = 44.
- Dec 3. `dfthc_ref.official_metrics`: the verifier's own function on a table with no loaders (the one
  verify.py calls on recovered words). On the public best it returns Λ, E_gap and λ_eff to the last digit
  and both errors to 1e-15. This is headroom.md's kit request 2, met inside the lane's tools; brief
  milestone 0 (a reference loader generator) is not needed for the numerics.
- Dec 3. The one-body rows of the public best are not rounded eigenvectors as a set: Σ q qᵀ is 4.08 from
  the identity and the worst row overlaps its eigenvector by 0.29. h₁′ has 61 negative eigenvalues down to
  −0.81 Ha, about ten within 3 mHa of zero (their rows are free) and five positive (0.90 Ha in all).
- Dec 3. `fit_gpu.py` checked: the public best's table gives 20.0000 mHa in its model, the float64 loss
  equals the CPU formula to 12 digits, the gradient equals finite differences to 7. `angles.py` checked:
  encode then the verifier's decode returns the vectors to 4e-16.
- Dec 3, 14:40 (local). Sweep: the catalogue has not changed since 12:38 UTC. Of the eight notebooks run
  since the last marked sweep, the four with chemistry in their names were fetched (chemistry members
  only): mizeroluckygall's and areebbb's 33.62341 notebooks carry `2b50c5450c6a` byte for byte;
  mzishran's chemistry refit frontier failed the verifier on every one of its eight refits (its own
  `verification.json`); alexchilton's output is not served to the CLI. Nothing to measure.
