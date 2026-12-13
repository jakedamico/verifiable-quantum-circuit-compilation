# Lane notes: dfthcsos2, the loader engine

Phase 2 lane, task dfthcsos (B3), role `dfthcsos2`, worktree `~/code/vqcc-dfthcsos2`. Brief:
`docs/dfthcsos/brief-2-loader-engine.md`. This lane holds the task's base (the `vqcc-lane` skill,
"Parity first") and owns the loader circuits. Started Dec 3 2026.

## DRY: brief 4 step 2, the loader wall (Dec 4 07:03, the integrator's DECISION)

The shape bet is DRY at today's engine: at B 63 the vector count decides the error (dfthcsos: 1,134 vectors 27.0 to
28.0 mHa, 1,512 16.8, 1,764 14.9, the control 17.2 at 1,143 from random; dfthcsos3: lambda_eff within +0.08 % of the
control on every fit, so lambda never decided it), and the loaders decide where the vectors can be bought. My curve:
the price of a loader against the address count A = 76 + R B (the only way a shape reaches the loaders), our
compiler's best engine, measured on proxy tables (`docs/dfthcsos/tools/shape_proxy.py`: random 7-bit words with the
wire property; calibrated: the port's real table re-gauged compiles at 3,800 a pass, the proxy 3,799).

| R (B 63) | vectors | A | a loader | engine | a pass | T Q against the base (lambda equal) |
|---|---|---|---|---|---|---|
| 18 | 1,134 | 1,210 | 253 | 3\|8 (4\|7 268) | 3,794 | 0.912 (C 23) to 0.988 (C 34) |
| 20 | 1,260 | 1,336 | 271 | 3\|8 (4\|7 292, cache 82 exactly) | about 4,072 | 0.975 (C 23) to 1.052 (C 34) |
| 22 | 1,386 | 1,462 | 420 | 5\|6 (3\|8 515) | about 6,307 | 1.33 to 1.41 |
| 24 | 1,512 | 1,588 | 439 | 5\|6 (3\|8 fails: junk budget) | about 6,592 | 1.39 to 1.47 |
| 26 | 1,638 | 1,714 | 473 | 5\|6 | about 7,102 | 1.48 to 1.57 |
| 28 | 1,764 | 1,840 | 507 | 5\|6 | about 7,612 | 1.57 to 1.68 |

- **The wall is the 128-qubit cap a loader** (the verifier's QUBIT_CAP): a complete 4|7 bank cache is about A/16 - 8
  ANDs and fits the 82-qubit workspace only to A about 1,340; past it 5|6 doubles the low coordinates and the products
  (the preparation's 267 to 287 temporary qubits lend the loaders nothing).
- **The build that would move it** (a 4|7 cache sliding through its bank features, as goodpjw2008's group-start
  loaders do 143 features in 82 ancillas at 240) prices at best about 279 a loader at A 1,399 and 291 at 1,588 (every
  feature once beside the generic 193 output products): (21,63,20) would then need lambda 2.3 % and (24,63,20) 7.5 %
  under the base for a 5 % gain, against fits that come within +0.08 %. Not built (the integrator, 05:49).
- **A condition on every fitted table found on the way:** the carrier gauge (bit 6 xor bit 5 of each slot equal to its
  low-address carrier). The port's output lacks it (0 of 75 columns): 307 a loader instead of 253 (+800 a pass); dfthcsos's
  `deal_pass.regauge` restores it with the decoded vectors unchanged.
- **What would reopen it:** a loader engine at about 260 a loader past A 1,340 (the output layer about 20 cheaper on a
  generic table, which only relations have given), or a rounding that lets a table carry relations again.

## DRY: the loader engine line (parked Dec 4 05:04, the integrator's family call)

Parked with the co-design family it serves: our coded tables cannot carry the relations that would make it pay (the
port with the public's 50 bit-0 relations at 22.76 mHa against the gate's 20, #741), so the engine's gain is small
on the tables we can make. Every piece is on main behind its flags; the numbers, all measured:

- **The first loader of the new engine, emitted and proved:** loader 8 of `flouro_dealt_k8l7_s34_rg_rel.npy`
  (re-gauged dealt table), **221 Toffolis** (cache 75 + 7 mixed features, stage A 46 + 42 + 42 = 130, 9 tails),
  128 qubits, `gen_dfthcsos_prove` PASS on the whole family, 108 dead words changed (batch 8 only). The same
  loader by our 4|7 group law: 230 (**-9**); the base's relation loaders: 225; Flouro's 199 to 205; goodpjw2008's
  205 to 213. `docs/dfthcsos/tools/point_emit.sh` reproduces it (`runs/dfthcsos/emit8rg/`).
- **The point stage** (`gen/dfthcsos/point_stage.cc`, our own after goodpjw2008's description): their loader 3
  column 7 recovered with their globals hidden (76 of 76, 26 min on 8 threads); their columns' ledgers 110 to 251
  bits (loader 14 at their own 192). On our covers a column needs about 9 tails (dqi2's covers have no singles,
  our tables few easy banks), then solves in seconds; with 7 mixed features (4 + 3: the 82-ancilla budget) both
  points of loader 8 solve (the third group as a coset group). Price per relation loader: 221 with 7 features,
  about 217 with the eighth (needs ThemBones' C-4 closure on the plan side).
- **Conditions found on the way:** the wire property (bit 5 xor bit 6 of each slot a low product: 5 free low
  cache products; lost by dealing, restored by dfthcsos's re-gauge without losing a dealt cell); the class rank,
  not the global ledger, decides a point column on a structured cover (past 9 tails a tail removes as much rank
  as rows); the 4|7 split must keep address bits 0-3 low (the top bits are the only sparse ones: 77 banks).
- **Closed earlier tonight** (sections below): the piggyback (Flouro's design needs his particular factors; a
  one-point basin), the 3|8 floors, kills (0 on Flouro's table), dead cells at 3|8 (about 0), C-4 on our covers.
- **Where it would pay again:** a table that carries about 12 relations a batch (break-even about r 18): stage A
  priced 186 to 195 there, so the engine's -9 a loader adds to what the relations buy; and a table that keeps the
  wire property and puts dead words in the special columns' banks (each easy bank saves the point stage tails).

## The engine line's price (for the integrator's call, Dec 4 04:40)

Per relation loader, against today's 225 (4|7 group law, our cache 75). Each number measured; its condition beside it.

| piece | measured | condition |
|---|---|---|
| stage A at 14 points (dqi2) | 130 products on loader 8 of `flouro_dealt_k8l7_s34_rel.npy` (46 + 42 + 42), 125 to 134 on the dealt pass; 134 on Flouro's words | a dealt table with about 40 banks of one slot dead together in one low column (block 2's zero column) |
| point stage, 8 mixed features (5 label classes) | about 5 tails a loader (classes of 15 at 9 to 16 bits of excess, the level of the column solved in 26 minutes); loader 74 + 8 + 130 + 5 = **about 217** (the 68-AND cache is 74 with the low products); **not demonstrated** | the 68-AND cache's ancilla (ThemBones' C-4; a plan-side closure, dfthcsos 03:24) |
| point stage, 7 mixed features (4 + 3) | **both columns of loader 8 solved** on dqi2's 130 cover with 9 tails (column 6, 4 features: seconds; column 11, 3 features: 54 s to 8 min), 76 of 76 banks each, checked from the table and the cover (`point_check_ours.py`); loader 75 + 7 + 130 + 9 = **221** | **the wire property** (bit 5 xor bit 6 of each slot equal to a low product, so the 5 wires are 5 free low cache products): Flouro's words have it (cache 75), the s34 dealing lost it (cache 80: only 2 ancillas left, so 221 cannot be emitted on s34; 04:34) |
| the compiler path | `--stage-a P1,P2 --stage-a-k K --points FILE`: `solve/points.h` loads the saved solution, checks the cover's hash, adds the mixed features, shifts every stage-A factor at the two points, appends the tails, writes the dead cells; the linear layer must close | **run end to end (Dec 4, 05:05):** loader 8 of `flouro_dealt_k8l7_s34_rg_rel.npy` (dfthcsos's re-gauged dealing: the wire property back, cache 75) by `docs/dfthcsos/tools/point_emit.sh`: **221 Toffolis** (cache 75 + 7 mixed, stage A 46 + 42 + 42, 9 tails), **128 qubits**, `gen_dfthcsos_prove` **PASS** on the whole family, words equal to words_written (108 words changed, all dead, all in batch 8); the same table's loader 8 by the group law: 230. Both points solved in seconds on the compiler's own cover |
| dead cells in the 4|7 exact kills | wired (8c473f3); byte-identical without `--dead`; proved by dqi2's whole-pass stage-A run, which uses the same rule | -- |
| search cost | 25 to 60 minutes a column on 8 threads at about 120 to 145 bits; seconds when the tails leave a class underdetermined | CPU; their GPU column searches of 188 to 251 bits are out of reach here |

So: **-4 a relation loader (221) with 7 features on a dealt table that keeps the wire property, -8 (217) with the eighth
feature (C-4)**, about 40 to 80 a pass, on top of what the co-design's relations buy at the table. The point stage's
cost in tails is set by the cover: dqi2's cover has no singles (no free corrections) and our dealt tables few easy
banks (11 or 12 a column against goodpjw2008's 30-odd dead words a bank), so a column needs 9 tails where theirs needed
2 or 3 rank-ones that their stage A pays for anyway.

## Where we stand

| | |
|---|---|
| base | `2b50c5450c6a`: Aaron Flouro's team's table, tree and 15 loaders (Apache-2.0, `credits/dfthcsos/a6f864cf6dea.md`) with goodpjw2008's version-3 weights (Apache-2.0, `credits/dfthcsos/2b50c5450c6a.md`), held by `gen/dfthcsos/base.cc` |
| our best | **244,297,118.599** = λ_eff 46.861619 × T 12,872 × Q 405, 13.7357× the reference; rung 2, ledger `20261203-105053-4550`. In the Dec 3 submission with the other two tasks' bases: **33.62341 on the board**, level with the public top; every later number is measured against it |
| public best measured | the same file: 244,297,118.599 at rung 3 (ledger `20261203-104720-3f06`, the `dfthcsos` lane's sweep) |
| our own compiler, same table | **255,874,281.62** = T 13,482 (3,530 a pass), rung 2, ledger `20261203-152412-ffae` (two engines, the cheaper per loader); 9.5% more loader Toffolis than the public plans; not a candidate, a measure of the engine. Before: 3,657 (`20261203-115046-0d89`), 3,569 (`20261203-141001-16db`) |

## Level table (our current best)

Regions are the 15 loaders (both passes cost 2 × the Toffolis below) and the formula terms. Levels are
the descent ladder's (L1 = taken as it is). "From its plan" means every instruction of the loader is
emitted by the bilinear engine from `gen/dfthcsos/plans/e0fba87a/angle_k_<k>.plan`; the bytes are the
base's. `docs/dfthcsos/loaders.md` has the per-loader anatomy.

| region | Toffolis | qubits | level | from | tried |
|---|--:|--:|---|---|---|
| loader 0 (3\|8, recomputed cache) | 245 | 128 | L1, from its plan | base, through `plan.h` | — |
| loader 1 (3\|8) | 240 | 128 | L1, from its plan | base, through `plan.h` | — |
| loader 2 (4\|7) | 205 | 128 | L1, from its plan | base, through `plan.h` | — |
| loader 3 (4\|7) | 200 | 128 | L1, from its plan | base, through `plan.h` | — |
| loader 4 (4\|7) | 205 | 128 | L1, from its plan | base, through `plan.h` | — |
| loader 5 (3\|8) | 240 | 128 | L1, from its plan | base, through `plan.h` | — |
| loader 6 (4\|7) | 205 | 128 | L1, from its plan | base, through `plan.h` | — |
| loader 7 (3\|8) | 240 | 128 | L1, from its plan | base, through `plan.h` | — |
| loader 8 (4\|7) | 205 | 128 | L1, from its plan | base, through `plan.h` | — |
| loader 9 (4\|7) | 199 | 128 | L1, from its plan | base, through `plan.h` | — |
| loader 10 (4\|7) | 199 | 128 | L1, from its plan | base, through `plan.h` | — |
| loader 11 (3\|8) | 239 | 128 | L1, from its plan | base, through `plan.h` | — |
| loader 12 (4\|7) | 205 | 128 | L1, from its plan | base, through `plan.h` | — |
| loader 13 (4\|7) | 199 | 128 | L1, from its plan | base, through `plan.h` | — |
| loader 14 (4\|7) | 199 | 128 | L1, from its plan | base, through `plan.h` | — |
| loaders, one pass | 3,225 | (82 scratch < 287, costs no Q) | | | |
| inner preparation (formula) | 4,137 | 287 temporary + 43 | — | the shape (9,127,45): session 1's | |
| Givens (formula) | 1,950 | — | — | brot 7 | |
| outer preparation (formula) | 335 | 40 | — | R·C + 76 | |
| word registers | — | 35 | — | J·brot | J is this lane's (milestone 4) |

## Cross-file table

A loader is tied to its word table: a loader from another file can replace ours only if that file's
table has the same words in that batch (or the same vectors, re-batched by us).

| region | ours | cheapest elsewhere in public | file, license | what it does differently |
|---|--:|--:|---|---|
| all 15 loaders, Flouro's table | 3,225 a pass | 3,225: the same bytes | `a6f864cf6dea`, `7961b0d6d9ae`, `2464e562c0c9`, `5d914c6b6ba5`, and the five of the Dec 3 sweep (`2b50c5450c6a`, `bc6b54db965d`, `1a517055de45`, `1c3550fe83cd`, `bca4e3aba705`): loader set `e0fba87a` in all | weights only |
| loaders on the (9,127,46) ThemBones-lineage table | — | 3,304 a pass | `a4db36c3dbf7` (Apache-2.0 per the catalogue) | another table; same cache counts, 79 more output products (`public.md` §5.3) |

Nothing public loads this table with fewer Toffolis than the base (Dec 3). The `dfthcsos` lane runs the
public sweep and names the cheapest open-licensed file; this lane re-bases onto it if it wins.

## Decisions

- **Dec 3, first base: `a6f864cf6dea`, not the cheaper weight refits of that morning.** The
  integrator's note and PLAN.md's Dec 3 entry: the refit `a15f8e88` has two claimed authors; Flouro's
  own directory is 63 ppm behind it and its license is read in his NOTICE.
- **Dec 3, re-based onto `2b50c5450c6a`** (the `dfthcsos` lane's sweep and the integrator's
  instruction, inbox 10:49): goodpjw2008's version-3 weights, Apache-2.0 stated in the notebook's last
  cell, started from Flouro's own weights by its text. Only `submission.npz` differs from the first
  base (arrays `W` and `H2_I`; `U`, `tree_edges`, `angle_words` and all 15 loaders are the same
  bytes, checked here with `cmp` and numpy). So the re-base is the factorization file alone: `base.cc`
  has a table of bases that share the pinned loaders and differ in the `.npz` hash; `--base
  a6f864cf6dea` still emits the first one. No loader replacement existed to carry over.
- **Margins of the new base, for the integrator**: error_1 and error_2 are 3.9e-11 Ha and 4.0e-11 Ha
  under the 20 mHa gates, E_gap 2.1e-11 Ha above its floor (the first base had 5e-8, 2.4e-7 and 1e-6).
  `headroom.md` §5 puts BLAS noise at about 1e-12 Ha, and the file scored on the board for its author
  (33.62341), so it passes on Kaggle's machine; it is still the thinnest margin we have held.
- **Dec 3. The replay is byte-exact and general.** `gen/dfthcsos/replay.h` emitted any circuit through
  kickmix's builder, one call per instruction, with a forward cursor (`emit_to`, `skip_to`). The kit
  owner lifted it into `kit/replay.h` the same morning (8bab6c2); `base.cc` uses that one now and the
  lane's header is deleted.
- **Dec 3. A plan is qubit-level and ordered.** A plan line names qubits, not values: the pivot of each
  form, its addends in emission order, the target, the fan-out. That is the level at which the public
  netlists are exactly reproducible, and it is what a compiler has to decide anyway (which qubit hosts
  a form is a choice). The value-level view (each form as a GF(2) combination of address functions)
  is derived from it by simulation, not stored.
- **Dec 3. Extraction is strict and proves itself.** `gen_dfthcsos_bilinear extract` reads a netlist
  into a plan with a fixed grammar and fails at the first instruction that does not fit; it then emits
  the plan and compares instruction for instruction and by SHA-256. No tolerance for reordered
  commuting CX was needed: the ten 4|7 netlists are exactly canonical (addends ascending, form A then
  form B, fan-out last, exact mirror).
- **Dec 3. Plan-emitted loaders go in as whole-range replacements of the base** (`Replay::add("plan",
  0, size)` with marks off), so `gen_dfthcsos_base` stays the one generator of the directory and its
  JSON says per loader whether the instructions came from a plan or from the replay.
- **Dec 3. Two kinds of erasure in the plan, and the prover behind the second.** An erase step (`e`)
  is safe by structure and `check_plan` enforces the structure; a measure step (`m`) carries its
  fix-up as data and is only as good as a value check. Rule for this lane: no plan with measure steps
  goes to the ladder before `gen_dfthcsos_prove` passes on its directory.
- **Dec 3. Milestone 2 stops at rung 2.** The brief asks for rung 3; the bytes are the base's, which
  already has rung 3 in the ledger, so a second run would only spend ten minutes of the queue.
- **Dec 3. The emitted directory holds the 16 submission files only**; sidecars are written with
  `--sym`. So the directory's candidate id (SHA-256 over its file names and hashes) is the base's.

## Design notes for the compiler (milestone 3 on)

Written Dec 3 from the 15 plans and the official decode; arithmetic, not yet runs, unless a ledger id
or a tool is named.

**What the public loaders are, as a decomposition.** Split the address into low bits l and high bits
h. With a complete cache (a basis of every function of h on the valid banks, and of every function of
l) an output bit is a bilinear form in (low basis) × (high basis), and one Toffoli of two mixed forms
(a + b)(a' + b') contributes a⊗b' + a'⊗b, a matrix of rank 2, to every output bit in its fan-out (its
low×low and high×high parts are functions of one side and go into the linear layer). So the output
stage is: cover the 30 slices of the (low × high × output) tensor by terms (rank-2 matrix) ⊗ (output
mask). Counts, against the plans:

| split | low basis | high basis (valid banks) | complete cache products | tensor | half its generic rank | public |
|---|--:|--:|--:|---|--:|---|
| 3\|8 | 8 | 153 | 4 + 144 = 148 | 8 × 153 × 30 | 97 | cache 144 to 147, output 95 to 98: this construction, through 82 qubits by refilling |
| 4\|7 | 16 | 77 | 11 + 69 = 80 | 16 × 77 × 30 | 153 | 6 low + 44 to 47 high cache, then 29 to 32 mixed cache + 117 to 123 output = 149 to 155 |

So the 3|8 loaders are the complete construction (240 to 245), and the 4|7 loaders pay the same 153
for the bilinear part and save about 30 on the cache: they load with a 52-dimensional subspace of the
77-dimensional high space and 11 of the 16 low functions (plus the 5 wires as extra low variables).
That saving is the table's doing (its NOTICE: "69 relations"), not a circuit trick.

**The wires are free functions.** The official decode (`dfthc_math.reconstruct_u_vectors`) applies one
Givens rotation per word: the parent keeps cos θ, the child gets sin θ, θ = π·word/64. For a word with
|angle| w0 in (0, 32) the four sign choices of (cos, sin) are the words w0, −w0, 64 − w0, 64 + w0
(mod 128), and bit 5 ⊕ bit 6 of the word is exactly [cos θ < 0]. Each final component's sign is the
product of the branch signs on its path, 76 conditions (75 up to u → −u) on 150 sign bits, and for any
choice of the 75 cos signs the sin signs are determined (each edge's sin branch followed by cos
branches ends in its own leaf). So **any 75 Boolean functions of the address can be the wire values
bit 5 ⊕ bit 6**, one per word; the price is that a word's low 6 bits become w0 or −w0 (mod 64)
according to an affine GF(2) function of the wire bits on its path and the data's signs. Re-batching
(J = 6, 7, ...) therefore needs a re-gauge tool (exact integer maps on the words, decode checked), and
the wire functions are a search variable of the table's loadability, 75 bits per address. Session 1
should know this (research.md T6 lists the gauge; the "any function" statement is new here).
A wire may also change between batches by any function that is linear in the cache (CX into the wire
qubit), so the per-slot wire need not be one function for all batches.

**What J trades.** A loader recomputes its cache: 15 loaders spend 1,543 of the 3,225 Toffolis a pass
on address functions that are the same every time. Fewer, wider loaders spend less on the cache; each
extra word in the batch costs 7 qubits of Q (1.7%), and the workspace shrinks by 7 (128-qubit cap).
The complete-construction model (3|8: 148 + 8·153·6J / (2(159 + 6J)) a loader, times ⌈75/J⌉), scaled
by the public's 0.877 at J = 5: J = 7 −5.6%, J = 8 −6.0%, J = 10 −8.4%, J = 11 −10.4%, J = 15 −12%.
Unverified: it assumes the refilling trick keeps working as the workspace shrinks (68, 61, 47, 40, 12
qubits), which is the first thing the compiler has to measure.

## Log

- **Dec 3, parity.** `gen_dfthcsos_base emit runs/dfthcsos/base-a6f864cf6dea`: 15 loaders (587,606
  instructions) through the builder in 0.04 s; all 16 files `cmp`-equal to the public ones; candidate id
  `a6f864cf6deaab76…`. `./ev run … --rung 2 -p 244318102.784`: PASS, cost 244,318,102.78399584 on 3
  salts, 0 failed shots, T 12,872, Q 405 (ledger `20261203-104834-8bba`). Prediction: the public file's
  own rung-3 cost (ledger `20261202-233946-dfa7`), since the bytes are the same. Landed `ef270dc`.
- **Dec 3, re-base.** `gen_dfthcsos_base emit runs/dfthcsos/base-2b50c5450c6a`: all 16 files
  `cmp`-equal to `data/public/dfthcsos/2b50c5450c6a/`, candidate id `2b50c5450c6a5b9a…`. `./ev run …
  --rung 2 -p 244297118.599`: PASS, 244,297,118.5991264 on 3 salts, 0 failed shots, T 12,872, Q 405,
  λ_eff 46.861619171 (ledger `20261203-105053-4550`). −86 ppm against the first base, all of it λ_eff.
  Landed `85be1ef`; it is in the Dec 3 submission (the integrator).
- **Dec 3, milestone 1, and nine loaders past it.** The grammar of the 4|7 loaders, found by
  segmenting loader 2 at its Toffolis and HMRs and extending the strict parser at each instruction it
  refused: product steps (two in-place linear forms, mirrored), copy steps (the 8 mixed cache
  products into word qubits), linear steps (X and CX into each of the 30 free word bits), erase steps
  (HMR + one CZ on the rebuilt forms), wires at both ends. Three refusals on the way: CX from a cache
  qubit into word qubits (copies, instruction 30,525 of loader 2), products after the first 8
  erasures (so erasures are steps in the order, not a tail), X and CX straight into word qubits (the
  linear layer, 31,601). All ten 4|7 loaders then extracted and re-emitted exactly: first difference
  none, SHA-256 equal. `gen_dfthcsos_base` emits them from the plans; the directory is still
  `cmp`-equal to the base. `./ev run … --rung 2 -p 244297118.599`: PASS, 244,297,118.5991264
  (ledger `20261203-110408-17ef`). Prediction arithmetic: the same bytes as ledger
  `20261203-105053-4550`.
- What the plans show that `public.md` §5.3 did not: by what their forms read, the 82 cache products
  are 6 low-part, 44 to 47 high-part and 29 to 32 that read both sides (so the cache is not "every
  function of the high part plus every function of the low part", `headroom.md` §2.4's reading); the
  last 8 are copied straight to outputs and erased before the last 1 to 3 output products; 30 linear
  steps carry 1,232 to 1,335 CX of affine terms; an output product is spread to 7.9 to 9.2 other word
  bits on average. The five 3|8 loaders refuse the grammar
  at an HMR in mid-stream (first at instruction 11,105 to 11,454): milestone 2.
- **Dec 3, the all-outcome check.** `gen/dfthcsos/prove.cc` (kit request 1 of `headroom.md` §6, built
  here because milestone 2 needs it): every address, both directions, outcomes as symbols. The base
  family passes: 3,086 measurements, 83,658 fix-ups, 0.04 s; its word table equals `vqk verify
  --words-out`'s. So the base is proven on every measurement record, not sampled. Six planted faults:
  five located by instruction, the sixth wrong only on unreachable addresses and passed (`loaders.md`).
  Learned on the way: the verifier runs each loader twice, forward and on its own result, so a loader
  must be right on two inputs per address; and with unconditional gates on qubits there is no rare
  record (a wrong fix-up fails half the records of each affected address).
- **Dec 3, milestone 2: all 15 loaders from plans.** The 3|8 loaders needed two more things in the
  grammar: copy steps whose destinations are other cache qubits (a change of basis before a qubit is
  measured out) and measure steps (HMR with an explicit list of Z and CZ, 2 to 98 terms). The
  extractor now finds each product's forms as the first position from which the gates fit and are
  mirrored after the CCX, and decides erase against measure by what `check_plan` would accept. All 15
  netlists extract and emit again instruction for instruction (SHA-256 equal); the ten 4|7 plan files
  did not change. `gen_dfthcsos_base` emits all 15 from plans; `cmp`-equal to the base; the prover
  passes. `./ev run … --rung 2 -p 244297118.599`: PASS, 244,297,118.5991264 (ledger
  `20261203-111842-23f3`). Landed `9d65593`. Rung 3 was not run again by this lane: these bytes
  passed it as the public file (ledger `20261203-104720-3f06`) and at the integrator's submission gate.
- What the 3|8 plans show: 82 products fill the workspace, then 5 to 7 qubits are measured out and
  refilled 62 to 65 times (one qubit up to 45 times), then a tail of copy-and-measure pairs. The
  outputs' linear part rides on the copies; only 3 to 6 erasures a loader are of the rebuilt-forms
  kind, the other 141 rest on a fix-up polynomial that only a value check can confirm.
- **Dec 3, the compiler (milestone 3 begun on day 1).** `gen/dfthcsos/compile.cc` + `gf2.h`: from the
  word table alone to plans, netlists, a proof. Three versions in one afternoon, 4,588 → 4,090 → 3,657
  Toffolis a pass on Flouro's table (`loaders.md` §2 has the table and the two ledger ids). What each
  step was worth: relations among outputs and a pairing design, −498; wires in the low basis, −70;
  the group step (39 products per 6 outputs instead of 45), −363. Predictions were exact both times
  (the cost is counted, not sampled).
- The public toolchains were read by a subagent of this lane (`toolchains.md`; credits
  `src-thembones-generators.md`, `src-any-context.md`). ThemBones' compiler is the bilinear cover
  model of the design notes, with the group law I was missing; its ladder for a 24-output loader goes
  225 → 221 by kills between groups, exact matroid-parity pairing, dead-word bits as unknowns and a
  cubic block; any-context has a 3|8 sliding-window engine (249 for 30 outputs, address-only).
- **An idea that died: "the non-low parts of Flouro's forms multiply into the cache".** If that held,
  his cache of 50 would be a bilinear scheme with a smaller closed high space. Checked at value level
  on his plans (`closure` script, scratch): true for 2 of 123 output products of loader 2, 1 of 117 of
  loader 9. His output stage is a general quadratic decomposition over the cache span, and sits 2
  products above the count of unknowns against equations. How his compilers reach that is not known
  to me; nothing public documents it. Cost of finding out: one script, ten minutes.
- **Corrections to the design notes above, from the same day's measurements:** the J model there
  (−5.6% at J = 7 and so on) scaled a 3|8 formula by the public's quality; with the bilinear count
  per split done properly, J = 7 at the public's 3|8 quality is no gain (about 3,053 a pass, Q 419)
  and the gains start near J = 10 to 13 (−2% to −6%), where the workspace is 47 to 26 qubits. So J
  waits for a window engine that is known to work in a small workspace.
- **An idea that died: more relations than n − 2 in a group, with the greedy pairing.** With 14 or 15
  relations a 6-group could cost 38 (ThemBones' "pool-free 38"). `solve_group(..., extra)` tried it on
  60 random relation spaces per group: still 39 everywhere, because pairs-then-singles is not an exact
  pairing. Their 38s come from pricing by linear matroid parity (a Lovász rank over GF(2^20)) and a
  search over all hyperplanes of W⊥. Worth about 1 product a group (65 a pass) if built.

## Where the loader Toffolis could still come from (Dec 3, counts only)

Counting unknowns against equations, for one loader of Flouro's table with r independent output bits
(A = 1,219 addresses). None of these is a construction; each says what a model cannot beat.

| model | what is free | r = 24 | r = 30 | who is where |
|---|---|--:|--:|---|
| bilinear, complete 4\|7 cache (75) | planes (a 2-space of low forms, a fan-out); high vectors by solving | 75 + 135 = 210 | 75 + 164 = 239 | group law 231 / 270 (ours); ThemBones 221 / 251 |
| bilinear, complete 3\|8 cache (148) | the same | 148 + 76 = 224 | 148 + 93 = 241 | Flouro and maoxin 240 to 245; any-context 249 |
| general products over a fixed cache span of dimension d = 99 | both forms of each output product, anywhere in the span | 82 + 121 = 203 | 82 + 147 = 229 | Flouro's 4\|7 loaders: 205 (r = 23, 24) |
| the same, the 82 cache products free as well | everything | about 161 | about 188 | nobody |
| any circuit of ANDs with free XOR (`headroom.md` §2.4: t² + (2n − 3.6 + m)t + m(n + 1) ≥ A·m, m = r) | everything, no workspace cap | 151 | 168 | nobody |

Reading: on a table with relations the public best sits on the bound of its own model, so a better
solver of that model gains 2 or 3 a loader at most. The room on a fixed table (20% by count) is in
making the cache products carry output content too, which no public tool does systematically
(ThemBones' cubic block and Flouro's 29 to 32 mixed cache products are the two instances). On the 30-
output batches the general model's count is 229 against 240 to 245 in public: 11 to 16 a loader, on
five loaders, if the general model can be solved there at all. And every relation planted in the
table is worth 6.5 Toffolis in our compiler (39 per 6 outputs), about 4 in ThemBones'.

A reformulation that may be the handle on the general model. Take the cache span S (dimension d), an
interpolation set I of d addresses and the Lagrange coordinates e(a) of every other address. A form is
its values φ on I. Modulo S, the product of two forms at an address a outside I is
Σ_{i<j} e_i(a) e_j(a) (φ_i γ_j + φ_j γ_i): linear in the rank-2 alternating matrix φ∧γ. So each output
bit has an affine space of alternating d × d matrices (1,120 linear conditions on 4,851 entries), and
a loader is a set of rank-2 alternating matrices whose fan-out sums land in those affine spaces. One
output alone needs half the least rank in its affine space (about 7 by count). This is a MinRank
problem with shared pieces; any-context's notes say the same thing from the other side ("lacking: a
MinRank-type bilinear solver").

## The window engine, designed (Dec 3; built the same day, see the next section)

How a cache larger than the workspace can go through it at no cost in products, worked out from the
bilinear model and checked against the shape of Flouro's five 3|8 plans (`loaders.md` §1). Write the
mixed tensor as T = Σ_q v_q ⊗ R_q over the high functions v_q that are live or still to be made, R_q
the row of v_q over the cells (low coordinate × output).

- A product whose high forms are A1 = Σ a1_q v_q and A2 = Σ a2_q v_q over **live** qubits, with
  features φ1 = y1⊗s and φ2 = y2⊗s, takes a1_q φ1 + a2_q φ2 off R_q.
- Copying qubit q into a set C of other live qubits (CX) replaces R_q by R_q + Σ_{q'∈C} R_q' and
  leaves the other rows where they are (now attached to v_q' + v_q). So **a live qubit can be
  released as soon as its row is a sum of other live rows**: copy it into those, then measure it.
  In words: the live space is cut down to the kernel of a functional μ whose row is already paid.
- The functionals whose rows lie in the span U of the features made so far form a space of dimension
  about dim W + dim U − (cells − relations used). At 3|8 with 30 outputs: 152 + u − 210 (+ e): none
  until 58 features (29 products), then one release per feature, two per product. Flouro's plans:
  27 or 28 output products before the first measurement, then a refill and a release twice per
  output product. The same count says the window costs nothing: 105 − e/2 products in all, as without
  a window.
- The release needs a fix-up: the measured qubit holds a sum of products P·x (parent function times
  a high bit, each folded in by an earlier copy), so the phase is Π CZ(x, the qubits whose sum is P)
  with Z for constants: a measure step, right only while every parent is still in the live span. That
  orders the releases (children before parents, or parents re-expressed), and it is what
  `gen_dfthcsos_prove` must check on every plan the engine writes.
- The refill is one product of two forms in the live span that is a new high function.

Expected at 3|8 on a table without relations: 4 + 144 + 103 = 251 a loader with the plain law
(e = 5), against 270 now and 240 to 245 in public; and the same engine is what a workspace of 68, 61
or 47 qubits (J = 7, 8, 10) needs.

Measured the same evening, the split alone without the window (`gen_dfthcsos_compile --low 3 --qubits
400 --group 12`, circuits of more than 128 qubits, counts only): 3,832 a pass; a 30-output loader is
145 or 148 cache + 120 = 265 to 271, no better than 4|7's 270. Two reasons, both in the group step
and not in the split: with 7 low coordinates a group needs 22 outputs before its cells outnumber the
152 high functions, and `solve_group` walks all 2^b fan-outs (b = 22 did not finish in 10 minutes;
it needs a sampled or structured set of fan-outs); and with no relation in a group the greedy
pairing leaves one coordinate of every output unpaired (48 products per 12 outputs where 42 would
do; the leftovers must sit on different coordinates so that two outputs can share a product, as the
`4299558` design did). So the order of work is: fan-outs by sample, pairing that staggers its
leftovers, then the window. Also seen: at 3|8 the ten relation batches have 27 independent outputs,
not 23 or 24, because their relations are modulo functions of four low bits.

## The 3|8 window engine, built (Dec 3, `gen/dfthcsos/engine38.h`)

any-context's design (`credits/dfthcsos/src-any-context.md`), written again in C++ on the plan grammar;
`gen_dfthcsos_compile --engine best` (the default) compiles every loader with both engines and keeps
the cheaper plan. Every circuit it wrote today passed `gen_dfthcsos_prove` with the words equal to the
table (measure steps with quadratic fix-ups included). What it is:

1. The cover: the greedy of the design notes above (waste-0 pieces exactly over all 2,667 low planes,
   waste-1 and waste-2 pieces by a potential), the bank functions of every product read off column by
   column. 97 products for a 30-output batch of Flouro's table (151 + 43 waste) / 2; Flouro has 96.
2. The low side: x0..x2, the wires that are functions of the 3 low bits (three of Flouro's five
   wires are: l0l1, l0l2, l1l2), and ANDs for the rest: 1 AND with wires, 4 without (loader 0).
3. The first window: the quadratic monomials of the 8 bank bits (26 independent, as scaffolding),
   then **cuts**: one AND u·v of two window forms landing in Z + window and not in the window, where
   Z is the span of the bank functions of the **early block** (the last E pieces of the cover). For
   u = u0 + a Gray-code walk over 40 window generators, v ↦ u·v mod (Z + W) is linear, so a kernel
   beyond the trivial one (v in ⟨u, 1⟩) is a candidate, checked exactly. Up to 2^20 values of u; a
   **junk** AND (any product outside Z + W) when none is found, which brings the next cut closer.
4. The early block runs inside that window: no creation.
5. The rest: each product's two bank functions brought in by **coset creation** (one AND u·v ≡ c
   mod W, u random, v solved linearly), the window kept under its cap by a **subspace-Belady
   release**: keep the window's meet with the longest prefix of future needs that is a proper
   subspace, cut a functional outside it, copy the measured qubit into the other qubits it hits, and
   measure it with a quadratic-form fix-up (`m` step: Z, CZ and, new in `plan.h`, NEG).
6. The end: the window released down a quadratic chain (free = L0 < L1 < … with L_{t+1} = W ∩
   span(L_t ∪ L_t·L_t)), the directions outside the chain first while the window is large (the
   "tower"), temporary ANDs where neither works.

What each step was worth, on loaders 0 and 1 of Flouro's table (counts per loader):

| version | loader 0 | loader 1 | creations (loader 1) | what was learned |
|---|--:|--:|--:|---|
| monomial first window (degree 2, 3: 77), no early block | 314 | 298 | 200 | the products' bank needs are generic: every block of 10 products brings 20 new directions until the bank space is full at product 72, so with an 81-qubit window each product outside a free stretch costs two creations; creations ≈ scaffolding + 2 × (products − the free tail of about 37) |
| + nearest-first order of the products | 314 | 298 | 199 | order alone does not help: the needs are generic |
| early block 16, 22 (search 2^18) | 292, 286 | 268, 262 | 170, 164 | the steered window replaces 50 of the 77 scaffolding ANDs with directions the early block needs |
| early block 30 (search 2^22) | 276 | 252 | 154 | junk 3, cuts 58, 67 late creations for 67 late products |
| early block 34, 38 (search 2^18) | 284, 285 | 255, 273 | 157, 175 | past 30 the final release needs temporary ANDs (9 to 11) |

Flouro's loader 1, measured the same way from his plan: 25 quadratic monomials, 56 dense cuts, 27
early products free, 27 products at two creations each, about 40 free at the end: 1 + 143 + 96 = 240.
So his compiler is this design too (the window is steered to the early block's needs); what is left
between his 240 and our 252: 3 junk ANDs (a longer cut search), 5 more late creations (a longer free
tail), 1 product, 2 cuts. Loader 0 (32 outputs, no wires, 4 low ANDs) stays at 276 against 4|7's 275
and his 245.

**The accounting that explains every row above**: creations ≈ scaffolding + junk + 2 × (products −
the free tail), where the free tail is the run of last products whose bank needs the window already
holds (at most 40: 80 directions in an 81-qubit window). The early block's cuts (2 per product) and
the late products' creations (2 per product outside the tail) add up the same way, so the block size
E barely matters; what moves the total is scaffolding, junk and the tail. Ours: 26 + 3 + 2 × (97 −
33) = 157; Flouro's: 25 + 0 + 2 × (96 − 40) = 137, plus a few. For a batch with relations at 3|8
the floor is different: the products' bank needs span the whole bank space (the map T has rank
151), so creations ≥ 143 and a loader ≥ 1 + 143 + its products ≈ 222; Flouro's 4|7 relation loaders
are at 199 to 205, below that floor, so relation batches belong to 4|7.

**The cheap-piece peel.** At 3|8 a relation of the 4|7 view (an output equal to a sum of others plus
a function of the four low bits) is a sum of others plus y ⊗ h0, since the fourth low bit is the
first bank bit. Independence is taken modulo the 56 pieces y ⊗ h_j (h_j a free bank bit); a
dependent output gets its pieces as products of its own, two per product ((y1 + h_j2)(y2 + h_j1) has
mixed part y1 ⊗ h_j1 + y2 ⊗ h_j2), paired within the output only (pairing across outputs gave the
other output a piece it did not want: the output solve failed, caught at once). It also covers loader
0's two mixed wire values (l0 l3, l1 l3), which is what Flouro's loader 0 ends with. Measured: loader 0
277 → 261 (4|7: 275), but loaders 2 and 6 233 and 236 against 229 and 227 without it: a smaller
cover moves the steering, and the creations, not the products, set the cost there. So the driver now
tries early blocks of 30, 26 and 22, each with and without the peel, and keeps the cheapest plan.

**A lead for the relation batches (Flouro's 4|7 loaders, 199 to 205).** His cache products 7 to 50 of
loader 2, read as bank polynomials: 3 quadratic, 1 cubic, 2 quartic, 38 of degree 5 or 6. So his 4|7
bank cache is 44 dense, steered functions, not the 69 monomials of a complete cache (6 low products
first, then these 44, then 32 mixed ones). The same shape as the 3|8 windows: the cache holds what
the products need, chosen with them. A 4|7 engine that steers its bank cache to the needs of a
decomposition whose high vectors span fewer than 76 dimensions (the mixed products carrying the rest)
is the next thing to understand; the bilinear complete-cache bound (210 for 24 outputs) is no floor
for it.

Measured the same evening, the rank of the mixed part (15 low × 76 bank coordinates) of every
product value in his loader 2 (`mixrank.py`, scratch): the cache is 50 products of rank 0 (6 low, 44
bank), 24 of rank 2 (bilinear, (l + h)(l' + h')) and 8 of rank 1; **the 123 output products have rank
5 (49 of them) or 6 (69)**, against at most 2 for any product of our engines. His output forms carry
the mixed cache values, so one Toffoli delivers a rank-5 or rank-6 piece of the target (products like
(l + h + m)(l' + h' + m') with m a stored rank-2 value give l·m', h·m' and m·m' terms on top of the
bilinear two). 24 outputs at rank 15 each are 360 units of rank: 123 products at about 5.5 cover them
with the relations' help, where a bilinear engine needs 135 or more. **This is the model to build for
the relation batches**: an engine whose forms read stored mixed values, with the decomposition done
in the 15 × 76 mixed space per output (MinRank-like: a target slice as a sum of pieces of the rank
the cache allows). Nothing public describes it; his NOTICE names "piggybacked-hi4 / d=3 three-point /
progressive loader compilers".

**The three points, taken apart (Dec 3, late; scratch `an/lowspan47.py`, `pp47.py`, `pfix47.py`,
`kern47.py`, `pdev47.py`, `trank.py`).** The mixed parts of all his mixed cache values have their low
side in a 3-dimensional space: the delta functions of three low points, P = {6, 7, 15} in loader 2
({3, 6, 13} spans it in loader 9). Off P (the other 13 low points) the picture is a plain 4|7 bilinear
loader with 12 low coordinates instead of 15:

| off P (13 low points) | measured |
|---|---|
| every cache value | rank 0 (low function + bank function): 82 of 82 |
| every output form | rank 0: 246 of 246 |
| every output product | mixed rank ≤ 2: 117 of rank 2, 3 of rank 1, 3 of rank 0 |

So the three points are piggybacked: the off-P cover pays for 12 coordinates ((12 b − e) / 2 a group,
about 5.1 an output, his 123 for 24), and the targets at P, which are generic (the table's mixed rank
is 15 on 16 points and 12 off P for all 30 live bits: nothing special in the words), come out right
through *deviations*: what a form's qubits add at a point of P beyond the form's off-P extension. The
cache that makes them: c1–c6 low (x2x3, x0x1x2, x0x1x3, x0x2x3, x1x2x3, x0x1x2x3), c7–c50 44 pure
bank, **c51–c74 24 merged products (δa + X)(δ15 + Y)** with a = 6 (11 of them) or 7 (13), X, Y pure
bank forms (their off-P value XY is a bank basis function, their deviation is Y at a and X at 15),
and c75–c82 8 products zero off P (δp times a form at p). The output forms' deviations span 12, 15
and 29 dimensions at points 6, 7 and 15, and they change every output bit at every point (37 of 77
bits on average).

The counting that says why it pays, and why it is hard: at a point p, a product is (A + f)(B + g)
with f, g the forms' deviations; if each form could take any deviation in a space V_p of dimension d,
the equations at p (outputs × 77) against the unknowns (d per product and per output) need
d ≥ 77 × 24 / (124 + 24) ≈ 13 for a relation batch: what his spans are. Bought as products that are
zero off P, 13 a point cost 39 Toffolis against the 32 that n = 12 saves; no gain. His deviations
come from the bank cache itself (the 24 merged products are bank basis functions that he needs
anyway), so they cost about 7 net. But a form's off-P part fixes its realization (the kernel of the
cache restricted off P is 10: 2 low deltas and the 8 zero-off-P products), so its deviation is fixed
too: the freedom is in how the cache is built (which X, Y each merged product takes), chosen together
with the cover, "steered". That is a joint nonlinear design; nothing of ours does it yet. One fact
that helps: at P everything is pointwise in the bank h (the deviations' values at bank h meet only
the values at bank h), so the P equations split into 77 small systems once the cover is fixed.

Also measured: the 4|7 column kills (`VQ_47_KILLS=1`) change nothing on loader 2 and save 1 on loader
1 (269); left off.

**The 30-output loaders at 3|8, why 252 and not 240 (Dec 3, late).** Loader 1 is 1 low AND + 155
creations + 97 products. Products = (dim R + waste) / 2 = (151 + 43) / 2. The waste is the same 43 in
every decomposition tried: six seeds, with and without choosing zero-waste pieces by the potential
(`VQ_E38_DECOMP`, `VQ_E38_ZWPOT`, tried and removed). It follows from the greedy's dynamics: R has
codimension 59 in the 210 cells; a waste-1 piece needs an output mask c in the kernel of the r = 30
reduced cells of one low function, which exists once the codimension q of S = R + V is below 30; a
zero-waste piece needs 2q < 30. So the cover pays about (59 − 30) + 15 = 44 whatever the seed. The
relation batches (168 cells, codimension 17) pay 3. Only a cover with structure (a relation space Phi
in R^⊥ larger than the 16 the greedy reaches, with enough planes) moves it: (151 + 59 − e) / 2
products for a Phi of dimension e. maoxin's 240 (toolchains.md §3) would be e ≈ 25 at the creation
floor. The creations (155, floor 144: the needs span the whole bank space, so only re-creations are
extra) did not move either: early blocks of 34 and 38 cost 254 and 273 (42 and 46 fail), and running
each setting again in the order it realized, so that the releases see the real future
(`VQ_E38_REORDER`, tried and removed), changed nothing on loaders 1 and 2. Two seeds per setting on
the Dell (`compile_table.sh`, 1,028 s for the table on 14 cores) gave 3,528 (loader 11 252, loader 14
224), not run on the ladder.

Why the waste is not the cover's fault: for a generic R, a plane (c, <y1, y2>) whose three tensors lie
in R + (a w-dimensional extension) occurs about 2^(30 + 11.4 − 2 (59 − w)) times, and a cover needs
about 170 of them, so w ≈ 42. The greedy's 43 is the expected optimum for words without structure;
fewer products on a 30-output batch need structure in the table (planted relations), not a better
cover. The creations were never re-ordered successfully either: the 11 re-creations of loader 1 come
at products 57 to 63 (7: the window holds the tail's needs while the middle products bring two new
directions each) and at products 95 and 96 (4), and neither the nearest order, the slack of the
first window (0 to 12) nor the realized order moves them (`VQ_E38_NEAREST`, `VQ_E38_SLACK`, tried and
removed).

**ThemBones' three-point stage, read (r58/r62/r66, `chem/tools/r66_chem_plan244_mask3.py`, SHA-256
7a517bc19eb4d882c3833ed9599c04a8d558ff09e0eb420eb3f2bd78b1f8acac, Apache-2.0).** Stage A is their block engine on 13 low points,
its forms free on D (3 points). The unknowns are linear: per form a *spill* (flip at p on every block)
and a *read* of each helper (helper j = one AND, a class of blocks C_j times δ_pj, kept on a spare
wire); the system of a point splits by class (per class: 2 nA + cells unknowns against |C| × cells
equations), so classes of about 11 blocks empty every cell of a point with about 6 helpers. The cache
leaves about 7 spare wires (82 − 75), which is why they stop at 8 helpers and 20 point products
(149 + 8 + 20 = 177 for 30 outputs, 251 a loader; 221 for 24). Priced with our group law instead of
their block engine (n = 12 gives no relations for groups of 6, since 72 cells < 77 bank functions; 129
for 24 outputs in groups of 8), a relation batch comes to about 75 + 129 + 7 + 19 = 230: no better than
the 3|8 engine. A port of the whole of it (block engine, 68-AND cache, three-point stage) is worth about
40 a pass on this table (221 / 251 against 225 / 252). Flouro's step beyond it is to put the helpers
on the bank cache products (no spare wire, so as many as wanted), at the price that a form's reads
are then fixed by its realization: only a cache steered with the cover makes them right. That is the
lead with the large gain (about 250 a pass), and it is a nonlinear co-design.

**Batches with many relations (Dec 3, for the co-design family).** Test tables: Flouro's words with
bits 0, 0–1 or 0–2 of every slot of delta_1 set to zero (5, 10, 15 relations; scratch
`words_r25/r20/r15.npy`). Loader 1 then costs 225 (25 outputs, 3|8), 208 (20, 4|7; 3|8 215) and 177
(15, 4|7). The 3|8 engine failed outright at 15 outputs, two bugs: (1) R is then the whole cell space
(105, odd), which pairs of independent features never span: the last product may now carry one
dependent feature (bank function 0 on that side, `Piece::single`); (2) the creations no longer fill the
bank space, so a written bit's bank part can lie outside the atoms: after the last product each such
part is solved as a bank function and brought in by one coset creation (`bank_parts`, 10 on that
batch). Proved on a two-batch table (both loaders 3|8, `gen_dfthcsos_prove` PASS, words equal);
Flouro's loader 7 still compiles byte for byte. At 15 outputs 3|8 costs 198 and 4|7 wins: the 3|8
window is bootstrapped from 26 quadratic monomials and cuts (88 creations before the first product)
whatever the needs, and those directions are wasted when the needs span only 105 of the 144
dimensions. A cut into the needs is possible once the window outgrows their codimension, so even a
leaner start lands near 185 there: below about 20 outputs the 4|7 engine is the one to improve.

**What a piggybacked point costs, counted (Dec 3, evening).** At a point b of P a merged product
(X_j + δb)·Y_j has deviation Y_j there; with the pure bank span S0 (dimension s0) fixed and the merged
directions as a basis of the quotient Q (dimension m = 77 − s0), the deviation map D_b: Q → S0 is free
(choose Y_j; X_j then solves a linear system), m × s0 unknowns, at most 38 × 39 = 1,482. The equations
at b are 24 × 77 = 1,848 for a relation batch; spills add about 272 unknowns and each helper about 148.
Linear (one side of each product kept in S0, so that the system is linear in D_b) a point needs about
30 merged products and 2 helpers and saves 12 products on 24 outputs: a 4|7 loader near 221 to 223,
2 to 4 below the 3|8 engine. Not worth building. Three points are about 5,544 equations; they are
reachable only when the pure span S0 (about 1,300 bits of choice), the merged basis of Q (about 576),
the factors (about 1,900), the spills (816) and the helpers are chosen together: about 5,800 unknowns,
entering nonlinearly (a form's deviation is its realization in a basis that the choices change). That
is what Flouro's "44 dense steered bank functions" are. The kill-line fallback (a ThemBones port) was
also priced: its block engine beats our group law only where a block's cells outnumber the 77 bank
rows (4 products on 24 outputs, none at 15), so it is worth about 4 a relation loader at 4|7, below
the 3|8 engine's 225 by nothing to 4.

**J = 6 and 7 (milestone 4, first look, Dec 3).** On Flouro's words in batches of 6 or 7 (7-bit words,
so the slots' wires do not line up and some slots load in full) the compile used to stop at once: the
complete 4|7 cache (75) does not fit beside 42 or 49 word qubits, and that error ended the run. Now the
4|7 failure is recorded and the 3|8 engine compiles the loader; the 3|8 cell vectors are 448 bits (64
outputs, was 36); and a loader no engine compiles is an error, not a count of 2^64 − 1. Loader 1: J = 6,
36 outputs, **335** (13 loaders: about 4,355 a pass, against 3,530 at J = 5); J = 7, 42 outputs, 5,091:
68 scratch qubits leave a 3|8 window of 67 and it thrashes (4,949 creations). So 7-bit words want J = 5;
J = 6 belongs to 6-bit words (dfthcsos3: 30 outputs a loader, 81 scratch, the same engines as today).
Flouro's loader 7 still compiles byte for byte (141 s, no slower).

**The price of r independent outputs (Dec 3, for the co-design family).** Below 22 outputs the 4|7
engine wins and its price is exact: P(r) = 75 + 39 floor(r / 6) + tail(r mod 6), tails 0, 8, 16, 24,
30, 38 (measured: 177 at r = 15, 208 at 20, 216 at 21). Groups of 6 are optimal: a group of b has
N = 15 b cells against 77 bank rows, so relations exist (e = 13) only from b = 6, and dqi2 proved 39
optimal for a full group (exact pairing, `gen/dfthcsos/solve/parity.h`; it takes 1 off tails of 2
and 3). From 22 to 30 the 3|8 engine wins: about 225 at 22 to 25 (its 144-creation floor) and 252 at
30. Which bits a relation involves never matters; only r does (the dfthcsos lane's cross-slot puzzle
was 9 relations against 10 and the engine switch). A relation is worth about 5 from 30 to 25, almost
nothing from 25 to 22, then 6.5 on average, lumpy by the tail.

**Two more that died (Dec 3 evening).** *Fewer anchors.* The first 12 creations are kept to the end,
which locks 12 slots through the late phase: 12 anchors + the tail's 68 directions = the 81-qubit
window, so the free tail stops at 34 products (trace of loader 1: the first window 88 creations,
products 30 to 62 at two creations each, 63 to 96 free). With 4 anchors loader 1 gained 3 (250), loader
0 lost 4 (7 temporary ANDs at the end); with none, every loader lost 6 to 8 (8 to 10 temporaries). The
anchors are what keeps the end quadratic: 12 quadratic monomials over the 8 bank bits make every bank
function a quadratic form over the window's floor. *A free bank bit as a factor of every creation*
(Flouro's refills are all x3 times a window form, which is how his end needs no anchors): with u = x3
the map v → x3 v mod W misses part of the quotient for our windows, so no coset was reached that
way and the numbers did not move. His windows must be built for it.

**Slots without a wire** are loaded in full since Dec 3 (an any-range table: the top bit is one more
output). Checked on three of Flouro's batches with slot 0's wire broken in the middle one: 4 wires in
the plans instead of 5, the prover passes with the words equal to the table, 0 to 3 Toffolis more a
loader.

Two ideas that died on the way: **a monomial first window of degree 3** (untargeted scaffolding: 77
ANDs, none of them a direction the first products need; −46 when replaced by steering); **ordering the
products nearest-first** (−1 or −2: with generic needs, the order cannot make them overlap).

## The steered piggyback, priced (Dec 3, night; `gen_dfthcsos_piggy_price`)

Go-ahead from the integrator (no redirect; price each step, prove every loader, dqi2 in the loop).
Loader 2 of Flouro's table (24 independent outputs), P = {6, 7, 15}.

**Step 1, stage A** (the cover on the 13 points outside P: 12 coordinates, 76 bank rows; dqi2's exact
group step): groups of 6 cost 36 each (72 cells < 76 rows: no relations), 7: 132 in all, **8: 127**,
12: 132; on all 16 points 153. Flouro's own stage A is 117 (his output products of rank <= 2 off P).

**Step 2, the point stage** (rank of the linearized system at each point, 24 x 76 equations a point;
unknowns: a spill per form and output, helper reads, and for each merged product a free deviation in
the pure span at its point; cells emptied greedily, the rest by point products, two cells each):

| design | emptied of 72 | point products | loader |
|---|--:|--:|--:|
| spills only | 0 | 36 | 245 |
| 7 helpers (3, 2, 2) | 30 | 21 | 230 |
| 36 merged (12 a point, pure span 40) | 24 | 24 | 226 |
| 36 merged + 7 helpers | 52 | 10 | **219** |

(loader = stage A 127 + cache 75 + helpers + point products.) So the design can pay: 219 against the
3|8 engine's 225, 209 with a stage A as good as Flouro's, less again once each merged product's second
attachment (its other factor, at a second point) is counted. **The open risk is the bilinear terms**:
both forms of a product carry merged deviations, and (U_F)(U_G) is dropped by the linearization. ThemBones'
helpers avoid it with class indicators (disjoint supports, so every cross term is a sum of helpers,
absorbed by their free fan-out); merged deviations are general functions, and a side split per point
is impossible (the G sides' bank parts alone span the bank space).

**Step 2b, the bilinear system solved for real (scratch `an/newton_point.py` on the instance
`~/code/vqcc/runs/dfthcsos/piggy/loader2_p6.json`, point 6: 127 products, 12 merged in a 40-function
pure span, 3 class-indicator helpers; 1,592 unknowns, 20 cells = 1,520 equations held by the
linearization).** Newton over GF(2) (solve the linearized system, re-evaluate, correct; the outputs'
own terms first, since they absorb any remainder made of helpers and constants): without merged
deviations it is exact in two steps (12 cells, the control); with them it never holds a single cell
in 8 steps, the residual staying at about half the equations. The merged deviations enter as dense
products D_F * D_G that no step absorbs. Flouro's own plans have the same: at points 6, 7, 15 the
products of his output forms' deviations span 56, 62 and 65 dimensions against 2, 3 and 6 functions
the loader can add there for nothing (`an/devprod.py`), so his loaders satisfy a genuinely bilinear
system, by a method we have not found. Without the merged freedom (spills and 7 helpers, ThemBones'
linear design) the point stage empties 30 of 72 cells: 127 + 75 + 7 + 21 = **230**, no gain over the
3|8 engine's 225. So the piggyback stands or falls on solving the bilinear point system (an MQ-type
system, about 1,600 unknowns against 1,500 equations a point; solutions should exist by counting,
2^70 or so, but neither Newton nor structure finds them). The instance is with dqi2 (inbox 19:14).

**How Flouro's output layer is built, as far as his plan shows (`an/formcomp.py`).** Every output form
reads 11 to 13 of the 24 merged products and 3 to 5 of the 8 zero-off-P ones, and every product fans
out to 9 to 16 of the 25 written bits: one global cover, not groups. Since every cache value is rank 0
off P, any form is right off P by construction and carries at P whatever deviation its bank part
implies (a fixed linear map D_p of the bank part, set by the cache). So the freedom his compiler uses
is the choice of the products themselves: among the many products that reduce the off-P residual by
rank 2 (any plane of an output's low columns, any fan-out the outputs' residuals share), take the one
whose values at P reduce the P residuals most ("progressive"). Our group step fixes the products by a
global solve and leaves no such choice. But that choice is small: within a fixed set of features a
product has three equivalent forms (a basis of its plane), about 1.6 bits, some 200 bits over 127
products against about 4,500 equations at the three points; re-choosing relation spaces and pairings
adds little more. So steering the cover cannot make the points right; the freedom has to be the cache's
(the merged factors, about 480 bits a point, entering bilinearly), which is the system Newton does not
solve. His factors show no shortcut either (`an/factors.py`): the 48 bank parts of his merged products'
forms are distinct, independent, and none is an output form's bank part.

**Where this leaves the piggyback (Dec 3, 19:30).** Everything rests on solving one point's bilinear
system (instance with dqi2). Without that, the best design found is the linear one, 230, and the
piggyback gives nothing over the 3|8 engine. The kill-line fallback (a ThemBones port: 221 a relation
batch, 251 for 30 outputs, 263 for loader 0 on their notes) would land near 3,486, at the line, not
under it.

**Flouro's structure, measured (Dec 3, 19:30 on; integrator: find how his factors relate to his cover;
dqi2 runs the exact routes on the instance).** On his loader 2, P = {6, 7, 15}:
- The point cells are genuinely bilinear: the quadratic part sum D_F D_G is dense in every cell (32 to 37
  of 76 banks), with no cancellation inside any output (`an/pcells.py`).
- His off-P cover is one group over all 24 basis outputs: its features span 237 of the 288 cells, a
  relation space e = 51 (ours: at most 10 a group of 8), 123 distinct fan-outs of 4 to 16 outputs
  (`an/stageA_flouro.py`). In the 3|8 cover's terms (dim W 75 + waste 162) / 2 = 118.
- The table is generic there: no fan-out c and low vector y with c (x) y inside W (0 of 4,095 low vectors,
  `an/rank1inW.py`), so the low waste is the build's doing, not the words'. The counting that put the 3|8
  cover's waste at its optimum gives about 193 here for a generic build; his 162 means a progressive
  build that steers its own span (rank-1 features make later pieces cheap), and many candidate pieces
  at each step: the freedom a fixed cover lacks.
- His merged factors are unrelated to his output forms (`an/factors.py`), and every form reads half
  the merged and a third of the zero-off-P products (`an/formcomp.py`).
- His 8 zero-off-P products are not class indicators (ThemBones'): each is delta_p (a 1- to 4-qubit low
  form, sometimes using a wire) times a dense form of 34 to 46 qubits that matches no output or merged
  form (about 30 qubits apart, `an/helpers47.py`): 8 freely chosen functions at the points, whose reads
  are bilinear too.
So the closure is most likely a joint search, cover and cache together, product by product.

**Dec 3, evening, after dqi2's answer (fixed cover: 12 cells a point by every method that runs, so
about 230, no gain).** Stage A toward Flouro's 118, first try: the 3|8 cover's greedy moved to the
4|7 geometry (`gen/dfthcsos/decomp_n.h`, any n, one group; `gen_dfthcsos_piggy_price --progressive`)
gives **137** on loader 2 off P (waste 199), worse than the group law's 127: for 87 pieces no feature
lands in S (its codimension stays above the 24 outputs) and the potential cannot tell candidates
apart, the generic dynamics. Flouro's cover (checked: his feature span V, 237, holds R) is tight: every
fan-out has exactly its own plane inside V and a random fan-out none; his fan-outs span all 24 outputs,
his 231 low vectors are all different. A 51-dimensional relation space with 117 planes is far outside
what random choices give (a random one of that size has a plane for about 2^-82 of the fan-outs), and
nothing in it is structured (no rank-1 relations are possible: every output's off-P matrix has full
rank). Dense random forms, all-distinct fan-outs and random planes are what an annealer over the whole
plan leaves behind; that is our reading of "progressive" now.

**The joint search, formulated (for dqi2 and the integrator).** Variables: the cover's products
(fan-out, plane; their bank parts solved exactly from the features, the off-P exactness kept as a
constraint: the features must span R), the merged factors (u at their points), the helpers' functions,
and the inner bits (spills, reads, fans). Objective: the cells held at the points (an exact inner solve
where it is linear: dqi2's `sat_piggy_lin`). Moves: swap one product for another that keeps the span
(a feature exchange: drop a product, solve which planes and fan-outs restore R inside V), change one
merged factor, change one helper. The cover is mine (the moves keep off-P exact; the emission of a
piggybacked loader from a solution), the inner exact steps dqi2's. First bounded experiment: loader 2,
the group-law cover of 127, anneal over its last 20 products plus u with the inner solve as the
objective; if the cells held rise from 12 toward 20 the search is worth building out, if they stay at
12 to 14 the piggyback is closed and the brief's fallback (ThemBones' plan search, ported) is next.

**The bounded run (Dec 3, 20:00; `docs/dfthcsos/tools/piggy_anneal.py`, scored by dqi2's exact
`evaluate_instance`).** Loader 2, point 6, the last group of the cover (43 products, exchanged inside
the group's feature space with off P kept exact) plus the 12 merged deviations: 3,000 steps from the
group-law cover (12 cells, residual 361): **12 cells throughout**, residual down to 306 (dqi2's u alone:
345). The joint moves lower the residual; no move ever holds a thirteenth output. By the agreed rule
the piggyback closes at 12. Confirmation: 8,000 steps, another seed, more exchanges: 12 cells,
residual 305. **The steered piggyback is closed (Dec 3, 20:20):** with our covers and our cache model
it holds 12 cells a point, about 230 a relation loader, no gain over the 3|8 engine's 225; how Flouro
closes his bilinear system remains unknown (his plan shows the result, not the method).

Also closed the same evening: the 30-output 3|8 loaders' 11 re-creations do not depend on the late
order at all (nearest on or off, the realized order, the first window's slack, and nine seeds of random
tie-breaking among the nearest products all give 155 creations on loader 1): they are set by the
97 products' 194 needs in 144 dimensions against an 80-slot window.

**The fallback, ThemBones' plan search, priced against this table (Dec 3, 20:10).** Their stages
(toolchains.md §2): a 68-AND cache (74 with the low side, against our 75: −1 a 4|7 loader), the group
step with kills between groups (their 24-output loaders 225 before the last refinements, against our
4|7's 231), then 221 after ties, kills and **dead cells as unknowns** (a bit of a dead word, one below a
zero-amplitude vertex, may take either value: a free rank-1 term in that output's tensor). The last
part rests on knowing which words are dead, which needs the decode (`dfthc_ref.py`); without it a port
lands near 225 on a relation batch, level with the 3|8 engine. So the fallback's value on Flouro's
table is 0 to 4 a relation loader (0 to 40 a pass) and depends on the dead-word map first. Order of
work: the dead-word map from the decode (which (address, word, bit) are free), then the kills between
groups and the 68-AND cache in our 4|7 engine, each priced on loaders 2 and 3 before it is built.

**The dead-word map, computed (`docs/dfthcsos/tools/dead_words.py`; map of Flouro's table in
`~/code/vqcc/runs/dfthcsos/tables/flouro_e0fba87a_dead.npy`).** The decode is a Givens tree: an edge's
angle does nothing when its parent's amplitude is exactly zero (zeros come only from words at exact
multiples of pi/2), so the map is exact: 2,329 dead words, as the brief says, in 719 of the 1,219 rows.
Per loader 1 to 341 dead cells (address x slot, 6 free bits each: the top bit follows the wire), up to
2,046 free target bits (loader 8), spread over 29 to 125 of the 153 banks of the 3|8 view: about 16
free bits a bank on the richest loader, where making a bank column dependent on the others takes
about 59. So dead cells cannot lower the tensor's rank; their worth is the small one ThemBones found
(2 to 3 a loader, through the waste and the kills), and they need the compiler to take don't-care
target bits, compile the loaders in order (each dead value chosen becomes the next loader's previous
word), and the prover to check against the words written, with the decode unchanged.

**Fallback piece 1, kills between groups, priced and in (Dec 3, 20:30).** With dqi2's exact pairing as
the default, the 4|7 kills (an earlier group's products re-fanned into a later group to pay its last low
coordinate) now take: loader 2 **230** (the fourth group 39 → 38), loader 3 **227** (39 → 35), loader 1
268, loader 0 273; the third group's pool never reaches (its span at the coordinate is 49 to 63 of 76).
A killed group of 6 still costs at least 38 (dim W / 2: the kill shrinks the cells, not the 76 bank
rows), so kills cannot take a 24-output batch much below 227 at 4|7, and the 3|8 engine's 225 still wins
on Flouro's table. Proved on four loaders (4|7 forced, `gen_dfthcsos_prove` PASS, words equal); kills are
now the default (`VQ_47_KILLS=0` turns them off): they help wherever 4|7 wins (the relation-heavy
tables). With the 68-AND cache (−1) and dead cells (−2 to −3, both engines) the fallback brings a
relation batch to about 223 to 225: 0 to 20 a pass on this table. The 3,480 line is out of reach of
every route we have found on Flouro's table; the gains left are on the co-design tables.

**Fallback piece, dead cells, priced the crude way (Dec 3, 21:00; tried and reverted).** Taken before
the 68-AND cache, since it is worth more (both engines) and the table lane asked for it. Dead cells
made the bank columns they fall in "partial" (covered on their care cells only, the mechanism the last
bank already uses), with the output layer solved on care addresses. Worse, much: loader 3 246 (225
without), loader 8 278 (227), loader 2 failed. With 77 to 125 partial banks a loader, the main cover
only sees the remaining columns (dim R 78 and 32 instead of 151) and the partial ones are then fixed
by random waste pieces (waste 110 and 178). The freedom has to enter the cover itself: a partial
column needs col_h in V + F_h (F_h its free cells), so the greedy's S and its waste must count the free
cells while pieces are chosen. That is a rework of the decomposer for 2 to 3 a loader (ThemBones' figure),
and it needs the loaders compiled in order (each chosen dead value is the next loader's previous word)
and a prover check against the words written with the decode unchanged.

**The dead-cell rework, designed (not built).** In the 3|8 decomposer, replace R by residual columns:
at each step a full column's residual is col_h reduced modulo V, a partial column's is col_h reduced
modulo V + F_h (F_h: the unit cells of its dead and past-the-table cells, a few dimensions), and
S_eff = V + span of the residuals. Pieces are chosen against S_eff exactly as against S now (waste =
what a piece adds to S_eff); the cover ends when every residual is zero. The read-off solves each
partial column over the features plus F_h; the F_h part used is the dead cells' chosen values, which
fix the written words at those addresses (relation outputs follow from their basis outputs). Then:
the output layer on care addresses only; the loaders compiled in order, each loader's chosen dead
values becoming the next loader's previous words; the prover run on the words actually written, and
`dead_words.py` plus the decode run to check that only dead words changed and the vectors did not.
The 4|7 group step takes the same idea as free cells in its rows. Cost: a day; worth 2 to 3 a loader
on any table with dead words (ThemBones' figure; ours to be priced on loaders 2 and 3 first, with the
residual-column greedy alone, before the chain and the prover work).

**Dec 3, 22:00: the integrator's go (work for the co-design tables: the dead-cell rework, then the
68-AND cache; dqi2 writes the kills adapter, interface proposed in the inbox 21:49).** dqi2 priced kills
plus free cells in the 4|7 group step (`solve/kills.h`): relation loaders 223 to 226 on Flouro's table,
about 12 a pass against the 3|8 engine. Those free cells need my side first. Free cells, measured
(`docs/dfthcsos/tools/free_cells.py`): a bit of a dead word is free only if it takes part in no
relation of this loader or the next (in either view; a bit takes part when removing it leaves the
batch's rank unchanged). On Flouro's table bits 0 and 1 of every slot carry the relations, so 4 of a
dead cell's 6 bits stay free: 160 to 1,364 free bits a loader. The work, in order, each step landed
and checked:
1. `--dead <A x N int64 npy>` in the compiler; the free cells per loader computed as above; a care mask
   per target. Engines solve their output layers on care addresses only (no other change yet, so the
   plans are identical; check that loader 7 compiles byte for byte).
2. The written words: each engine reports what it actually writes at the free cells; the driver
   compiles the loaders in order and carries each loader's written words as the next loader's previous
   words (with `--dead`, `--k` is refused); `<out_dir>/words_written.npy`.
3. The check: `gen_dfthcsos_prove --words words_written.npy`, then `dead_words.py` and the decode
   (`dfthc_ref.decode`) to show that only dead words moved and every vector is unchanged.
4. Free cells in the 3|8 decomposer (residual columns modulo V + F_h), priced on loaders 2 and 3 of a
   planted probe table (`~/code/vqcc-dfthcsos/runs/dfthcsos/plant2/`) before it is kept.
5. dqi2's adapter behind a flag in the 4|7 group loop, with the same free cells.
6. The 68-AND cache.

**The price of a loader by r, current (Dec 3, 22:30; sent to dfthcsos3 for its relation menu).**
Toffolis a pass, exact pairing and kills on: 30: 252 (loader 0: 261); ~5 less a relation down to 25
(~226); 24 and 23: 225 (the 3|8 creation floor); 22: ~221; 21: ~214; 20: 207; 19: 200; 18: 192; 17: 191;
16: 183; 15: 176; 14: 168; 13: 161; 12: 153. Below 23 the 4|7 engine: 75 + 39 per full group of 6 + a
tail of 0, 8, 15, 23, 30, 38, less 1 to 4 for kills from r = 19 on. The next relation in a batch is worth
P(r) − P(r − 1): about 5 above 25, 0 at 25 and 24, 4 at 23, 7 to 8 below, 1 at r = 6m.

**Dead cells in the 3|8 cover: worth about 0 (Dec 3, 23:00; both tries reverted).** Steps 1 to 3 are in
(`--dead`, care masks, written words, the prover on them). Step 4, two ways, on a three-batch table with
Flouro's dead map, every result proved on its written words: (a) the cover built against the columns'
residuals modulo V + F_h: 273, 279, 233 against 261, 253, 225 (the greedy, chasing a moving S, filled
the whole cell space); (b) the usual cover, then pieces dropped while every column stays in V + F_h:
260, 253, 225, no piece ever dropped (the covers are tight even with the freedom), 93 dead-word values
moved by the read-off for nothing. So on the 3|8 side dead cells pay nothing found; their worth is in
the 4|7 group step, where dqi2's kills use them as free cells (2 to 3 a relation loader by its replay).
The infrastructure for that (care masks, words carried loader to loader, `words_written.npy`) stays.

**The 68-AND cache (ThemBones' C-4, credited by them to Syed Asad Ali), priced (Dec 3, 23:10).** A set V of
banks, even, XOR of indices 0, holding the partial bank 76: then U = {f : sum over V of f = 0} holds the
constant and the 7 bank bits, and a basis of U needs 68 products instead of 69. The targets' mixed parts
must have their bank side in U: the 13 cells past the table (bank 76, low points 3 to 15) are set to
make every written bit's V-sum the same at every low point, and V must satisfy that at low points 0, 1, 2
(where bank 76 is real): two linear conditions a bit. `docs/dfthcsos/tools/c4_check.py`: V exists for
every loader of Flouro's table (solution spaces of 8 to 26 dimensions) and of a planted probe. Worth
exactly 1 Toffoli a 4|7 loader, so 10 a pass on a co-design table whose ten relation batches go 4|7.
Open before building: the output layer's corrections (a target's bank part minus its products' pure
parts) must lie in U too; ThemBones' text says their corrections do, to be read in their emitter
(`c4:688-766` in toolchains.md's map) before the cache is built. It takes the past-table cells, which
dqi2's kills also use (4 a pass there); the cache is worth more. Building it: the high cache as
products X Y with X, Y in the span so far and sum over V of X Y = 0 (a linear condition on Y given X),
until U is spanned.

**The open point, measured (Dec 3, 23:30; `docs/dfthcsos/tools/c4_price.py`).** ThemBones' closure has a
second condition (their `chem_ld2_c4.py` docstring): on every written bit, the XOR over the products
feeding it of each product's V-sum at low point 0 must equal the target's (their tau = kappa), so that
the output layer's correction lies in U. For a fixed plan that is one more linear condition on V a bit
(30 a loader). On our 4|7 plans no V satisfies all of them: loaders 2 and 3 of Flouro's table (V spaces of
20 and 22 dimensions) and loader 2 of the planted probe `k2_m4` (21 outputs, 213 at 4|7; V space 26).
So the cache needs the plan to vary: each decomposition (a new seed of the group step) gives the 30
conditions fresh right-hand sides, and one fits with probability about 2^-(30 - d), d the V space's
dimension: about 2^10 tries on loader 2, 2^8 on loader 3, 2^4 on the planted probe, a few seconds each.
**Price: 1 Toffoli a 4|7 loader, for 16 to 1,000 group-step retries** (cheapest on the planted tables,
where 4|7 wins). Build plan, in the 4|7 loader: the V space; then per try a seed for the group steps, the
products, the conditions solved for V inside the V space; on success the past-table cells set from V,
the high cache rebuilt as products X Y with sum over V of X Y = 0 (68 of them), the plan emitted and
proved; after a capped number of tries, the 69-product plan as today.

**How ThemBones meet tau = kappa (read in `chem_ld2_c4.py`, `closure`, `closure3`, `relation_closure`; the
conditions are indeed on all 30 written bits).** Not by retries alone: (1) sector moves, where two products with
the same low plane trade fan-out and high parts (s_y += s_x, X_x += X_y, Y_x += Y_y; features unchanged),
which toggles tau by the first one's fan-out (their engine prefers covers that repeat planes, for this);
(2) a relation line's high coefficient shifted by any g in U; (3) kappa toggles: flipping a table bit at
(low point 0, a bank in V), priced by the bit's weight (their rounding pays for it; on our side such a bit
is free where its word is dead). So the cache is a closure search on top of the V space and the 68-product
cache, and that search is most of the work. Proposed split: the V space, the padding, the 68-product cache
and the emission in the 4|7 loader are mine; the closure (moves, g shifts and dead-word kappa toggles until
every written bit holds, an exact GF(2) search) suits dqi2's tools. Worth 1 a 4|7 loader, about 10 a pass on
a co-design table.

**My side of the 68-AND cache, built (Dec 3, 23:50; behind `VQ_47_C4=<seeds>`, off by default; without it
every plan is byte-identical, checked on four 4|7 loaders and Flouro's loader 7).** In the 4|7 loader: V
solved (structure plus low points 1, 2 of the last bank), a random member of the solution space per seed;
the 13 past-table cells of every written bit padded so its V-sum agrees at every low point; the high cache
built inside U (a product whose V-sum is 1 takes a partner bit on its second form), 68 products; the
linear layer counts the written bits whose correction falls outside U and throws, and the driver keeps the
69-product loader. Measured with 20 seeds: fewest misses 11 of 30 (Flouro's loaders 2 and 3), 10 (planted
probe `k2_m4`, loader 2): random V meets about half. Still to do, in order: V solved against a finished
decomposition (the misses are linear in V; about 30 - d left, 4 to 10), then the closure (dead-word kappa
toggles, sector moves, relation-line shifts; dqi2's if it takes it) for the rest.

**The 68-AND cache, parked (Dec 4, 00:00; dqi2's measurement, inbox 03:55).** V cannot be solved after the
plan: the past-table padding depends on V and enters the tensor (on the probe, a V chosen after its plan
leaves all 30 targets V-inconsistent at low points 3 to 15 and 137 of 282 product factors outside U), so V
comes first, then the padding, then the plan, as ThemBones do; `c4_price.py`'s "16 to 1,000 retries" is
not the price. With V fixed, a plan's own freedom reaches rank 3 of the 30 conditions on Flouro's loaders
2 and 3 (g shifts on products with a pure-high factor) and 6 on the probe; sector moves need products
sharing a low plane, and our group step (relation spaces of 13 dimensions) gives every fan-out its own
plane; dead-cell kappa toggles move the tensor and so belong before the plan. A (V, plan) closes with
probability about 2^-(30 - r): hopeless on our covers. ThemBones' engine builds covers that repeat planes
for exactly this. Kept behind `VQ_47_C4` (off); reopened only with a cover that repeats planes.

**Item 0, cover or cache (Dec 4, 00:00; integrator: the binding question for dfthcsos tonight).** The
transplant (`docs/dfthcsos/tools/flouro_instance.py`): Flouro's loaders 2 and 9 as point systems in dqi2's
format, products his output products, merged directions his cache qubits that deviate at the point, plus
each output's own reads of them (beta); validated, with his own values all 30 written bits hold at all six
points. **E2** (`flouro_e2.py`): his cover with our cache model (our monomial basis, 40 pure, 12 merged at
the point, 3 class helpers), scored by dqi2's `sat_piggy_lin` on the Dell: **12 to 13 cells at u = 0 and
13 after 3,000 annealing steps, on all six points**, level with our own cover's 12. So his cover alone does
not close the system: the difference is in his cache, which qubits each form reads, his merged factors and
his free helper functions. E1 (dqi2: his cover with his cache's structure, u from zero) says whether that
structure is enough with values found afresh, or whether his particular values are the needle.

**E1 (dqi2, Dec 4 04:59) and the integrator's call.** On his cover with his cache's structure, u annealed from
zero holds 8 to 10 of 30; his solution is a one-point basin (one flipped bit of his u: 30 → 12). Both experiments
say his particular factors are the needle. Approved: dqi2's progressive construction on his cover (products in his
order, every step a linear solve; pass = rebuilds his 30 on loader 2 point 6, then loader 9; kill a day).

**goodpjw2008's notebook, read (Dec 4; `data/public/_src/kernel/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285/
source/*.ipynb`, SHA-256 f1352a6c..., Apache-2.0, read as text, nothing run; Flouro's NOTICE says his loaders
re-implement its "dead-word block synthesis" and extend it).**
- *The loader (cell 5, maoxin123's layout):* 99 linear features (1, 11 address bits, 5 low products the wires hold,
  82 cached ANDs: 68 bank, 6 low, 8 mixed), word products (u . features)(v . features) into output masks, a linear
  rest; cached features removed by HMR + CZ. Flouro's 82 is the same count (44 bank + 24 merged = their 68; 8 point-local).
- *Special columns (cell 1, versions 22 to 29):* each loader has two special low columns (chosen by dead-word count),
  fed by "tail" products and rank-one products that correct what the ~120 rank-two products leave there; every bank
  must satisfy 21 or 22 equations in a special column (13 where a dead word sits). Solved by a list search: the 76
  banks split into five groups of 15 and one odd bank; lists of solved groups; disjoint triples of groups that
  already satisfy an odd bank; then groups 4 and 5 on a GPU. Hours a loader (12 h for loader 4's column 3, 16 h for
  loader 14's two columns). Fewer tails make a column harder (22 equations instead of 21 per bank).
- *Dead words (since their version 18):* planted rank-1 and rank-2 elements in the space orthogonal to all banks; one
  low column of block 2's outputs zeroed by block 1's products and the dead words; special columns with the most
  dead words (4 equations fewer per bank).
- *Flouro's extension (cell 16):* "piggybacked hi4, d=3 three-point and progressive loader compilers, a D_pts-window
  search, a native-W re-solve at frozen words": three special points instead of two, mixed features piggybacked on
  the high cache (his 24 merged), progressive construction, a search over the point set.
**What it means for us:** their point systems are solved by a structured exhaustive search per loader, per-bank
equations combined across groups of banks with list merging, on a GPU for hours; not by local search, which is why
our Newton, annealing and dqi2's annealer find no slope (E1's one-point basin). E3 should be posed per bank: which
unknowns are local to a bank, which are global, and a list-merge over bank groups for the global ones.

**Cell 5's decoder, read (Dec 4, 00:05): the two halves of item 0 identified.** (a) *The point stage.* Their
mixed features are `compute(LOW == col, B_g[BANK])`: the special column's indicator times an arbitrary bank
function B_g (complete bank cache, so free bank by bank), 4 per column. Products and each output's linear rest
read them. So the special-column system splits by bank: global unknowns (which forms and rests read which mixed
feature, spills, tails) and local ones (B_g(h) for each bank). Given the globals, each bank's equations are
quadratic in 4 local bits and decided by brute force; their list search over bank groups searches the globals.
Our instances had no local freedom (class-indicator helpers, merged deviations confined to a pure span), which
fits our 12 cells. A better objective for any search: banks solvable out of 76, not cells held. (b) *Stage A.*
Their relation loaders take about 126 rank-two products for 24 outputs on 14 points (212 a loader with the 82
cache products); our group law gives about 150 there. Their notes credit "maoxin123's short note on the method
(matroid parity, FWHT)": like Flouro's (relation space 51), their covers come from a search for large relation
spaces with many fan-out planes, apparently with a Walsh-Hadamard transform over all fan-outs. Both halves are
needed: the point stage pays only on a stage A near theirs.

**Half (b), first prototype (Dec 4, 00:30; `docs/dfthcsos/tools/bank_anneal.py`, on the Dell).** K free helpers
at point 6 of loader 2, globals annealed (reads, fans, spills), each bank solved by brute force over 2^K. Banks
solvable as the objective: 0 or 1 of 76 for K = 4, 6, 8 (flat again). Per-bank violations (each bank's best local
assignment) as the objective: 929 at the start (about 12 a bank) down to 489, 401, 338 for K = 4, 6, 8 on
Flouro's cover and 477, 396, 335 on ours, with still at most 1 bank solvable. The objective is smooth but the
anneal stalls near 4.5 violations a bank, and the two covers behave the same. So the point stage is not reached
by local search on globals either; it is the list search the notebook describes (bank groups, lists of solved
groups merged, GPU hours a loader), on a stage A near theirs. Both are builds of days: (a) the large-relation-
space stage A (proposed to dqi2), (b) a k-list point solver over bank groups (mine), worth together about 13 to
20 a relation loader (goodpjw2008's 212, Flouro's 205, against our 225), 130 to 200 a pass.

**Item 0 funded (integrator, Dec 4 00:11): (a) dqi2, the large-relation-space stage A; (b) mine, the point solver, on
Flouro's cover with his globals unknown. Day-1 pass: one point of loader 2 at 30 of 30; day 2: every point; kill at
the end of day 2.**

**(b), day 1 (`docs/dfthcsos/tools/point_linear.py`).** With K free helpers (delta_p AND any bank function, one AND
each, so each helper's value is a free bit at every bank), fix the helpers' values (random) and the F sides' reads
(none): every equation is then linear in the G sides' reads and spills and each output's reads and spill. On
Flouro's loader 2 at point 6 (his 123 products as transplanted): **K = 12 solves, 30 of 30 written bits, checked by
direct evaluation** (equations 2,280 of rank about 1,900; unknowns 1,989); K = 11 and below fail (two seeds each, K =
4 to 11). So the day-1 pass holds, by one linear solve, no search. The economics say what it is worth: free helpers
cost one AND each, so three points at K = 12 is 36 Toffolis; a loader would be stage A + 75 + 3K = 238 on our stage A
(127), 228 on one like Flouro's (117), both worse than the 3|8 engine's 225. Free helpers pay only below about K = 10
a point and only with a stage A like his: dqi2's half (a) first, and on my side a solve below the linear threshold
(the F sides' reads as unknowns too, or the list search over each bank's helper values, which is what goodpjw2008's
4 helpers a column needed). Flouro's helpers cost nothing because they ride on bank-cache products (his 24 merged),
and that is where his reads stop being free: the problem we could not solve. Day-2 target proposed: every point of
loader 2 with K at most 9 a point. **And the qubits:** every product's forms carry their deviations
at all three points, so all the helpers must be live while the output products run; three points at K = 8 is 24
helpers against the 7 qubits the 4|7 cache leaves (82 − 75), and windows do not help when every product needs all
three points' helpers at once. So free helpers fit one point only (K ≤ 7, below the linear threshold; about −5 a
relation loader even if a bilinear solve gets there), and at three points they fit neither the Toffolis nor the
qubits. Flouro's piggybacking answers both at once (his helpers are bank-cache products that exist anyway), which is
why his design takes the hard route: reads fixed by realization, factors in the pure span.

**(b), day 2 target and its kill (Dec 4, 00:20).** The integrator replaced the day-2 target with the piggybacked case
on one point (helpers are bank-cache products, no paid helper; my linear solve as the inner step). Piggybacked, the
reads stop being variables: they are one linear map C (the coordinates on the merged directions; the pure span is
its kernel), alpha = C H for every form and beta = C lin for every output, and the deviations must lie in ker C.
Counted at one point (24 basis outputs x 76 banks, about 1,824 equations): C with the pure span fixed has K x 24 =
288 unknowns (plus about 276 spills); the deviations with C fixed have 12 x 52 = 624 (and the system is quadratic
in them); only everything together (C, the choice of pure span, the deviations, the spills: about 2,200) is enough,
and that is one nonlinear search. No block that a linear inner step could solve is anywhere near square, so the
design asked for cannot work as built; what remains is the joint search, where E1 found Flouro's solution a
one-point basin. dqi2's progressive construction (E3) attacks exactly that problem by another road. **(b) killed on
this count, ahead of the end of day 2,** with its tools kept (`point_linear.py`: the free-helper linear solve, 12 a
point on his cover; `bank_anneal.py`; the transplants). If E3 shows how products can be added with their equations
linear, the per-bank linear solve is ready as its inner step.

**goodpjw2008's own point-stage design, priced on paper (Dec 4, 00:25; integrator's request 00:19).** Two special low
columns, 4 paid mixed features each (`compute(LOW == col, B_g[BANK])`), tails and rank-one products, a list search
over the globals (76 banks in five groups of 15 plus one; 4 local bits a bank by brute force).
- *Qubits:* their cache is 68 bank + 6 low + 8 mixed = 82, exactly the 128 with 11 selection and 35 word qubits. Ours
  is 69 + 6 = 75, so 8 mixed features need one qubit more: the 68-AND cache (parked: its closure fails on our covers)
  or 7 mixed (4 + 3), a slightly weaker point stage.
- *Toffolis a relation loader:* cache 82 + stage A on 14 points + 3 rank-one + 1 tail (their loader 4: 82 + 126 + 3 +
  1 = 212). With our group law on 14 points (13 coordinates; groups of 7 or 8 at 40 or 46.5 products, about 140 to
  150 for 24 outputs): about 226 to 236, no gain over 225. With (a)'s target (about 126): about 212, −13 a relation
  loader, about 130 a pass. Break-even stage A: about 138.
- *Verdict:* worth it only with (a). A one-day test on a known answer (one of their special columns from cell 5's
  compact data, their globals hidden) would validate a list solver, at a cost of decoding their format (from the
  decoder's text, in our own code) and building the solver; it pays only once (a) has a stage A at 138 or under.
  So: after (a)'s day-2 pass (130 or under on loader 2), not before. The
instance dqi2 has keeps the cover fixed; if it does not solve, the next instance should let the last
products of the cover vary.

## Next, in order (for a restart)

*Re-ranked Dec 3, 17:00, after the measurements above.* The 3|8 engine is at its floors on Flouro's
table (relation batches 225 against about 222; 30-output batches 252 against about 242 for words
without structure), the cheap knobs are spent, and the linear piggyback and the ThemBones port are
each worth 40 a pass or less. What is left, by size:
- **The steered three-point piggyback** (about 250 a pass on Flouro's table, more on any table: it is
  the only route found to the public count). A nonlinear co-design; first step a search over the
  merged products' factors for one point with the cover fixed, measured by the residual's rank.
- **Serving the co-design family** (relations planted by dfthcsos/dfthcsos3): their batches with 15
  to 20 independent outputs are priced by the 4|7 engine; its group law is the cost there.
- The items below, as written before.

0. **An engine whose output forms read stored mixed values** (the rank-5/6 products of Flouro's 4|7
   loaders: "A lead for the relation batches" above). The relation batches are 10 of 15 loaders and
   22 to 28 Toffolis each above his (225 to 227 against 199 to 205): 220 to 280 a pass, the largest
   gap left. Start by taking one of his output products apart term by term (l·m', h·m', m·m' and the
   bank products h·h2 they reach), then a decomposition that chooses those terms.
1. **The 3|8 engine's free tail** (relation-free batches, 252 to 253 against Flouro's 240): the first
   12 creations are kept to the end as anchors, so 12 of the 81 window slots are locked through the
   late phase and the free tail stops near 34 products instead of 40 (≈ 12 creations a loader). Test
   `VQ_E38_ANCHORS=0, 4` now that the release goes down a chain with a tower first.
   Then the search budget (junk ANDs cost one each) and the scaffolding (26 quadratic monomials).
2. **Exact pairing** in the group step (matroid parity) and **kills between groups**: 231 → about 221.
   Column kills are written (`VQ_47_KILLS=1`, off by default until measured): −1 a group after the
   second, about −2 to −3 a relation loader by ThemBones' plans.
2a. **Flouro's steered 4|7 cache** (the lead in "The 3|8 window engine, built"): 44 dense bank
   functions and 32 mixed products instead of 69 monomials; the only route seen below the bilinear
   bound for the ten relation batches (199 to 205 against our 225 to 231).
3. **Dead-word bits and the 13 addresses past the table as unknowns** of the group solve: 2 to 3 a
   loader. Needs the decode to say which words are dead (`dfthc_ref.py`).
4. **A re-gauge tool** (exact integer maps on the words for a new wire assignment, decode checked):
   needed before any J other than 5 and before wires that are not low monomials. Note that
   re-batching alone destroys the planted relations (they are relations between the bits of one
   J = 5 batch), so J is a table question for session 1 as much as a loader question.
5. **The general model** on small instances (SAT or local search on the alternating-matrix form) to
   learn whether its count bound can be approached; this is the only route below the public count on
   a fixed table.

Kill criterion from the brief, restated with today's number: 3,480 a pass on Flouro's table after 10
session-days, else port ThemBones' search as it stands. Day 1 ends at 3,657.
- **Dec 3, the 3|8 window engine** (`gen/dfthcsos/engine38.h`; "The 3|8 window engine, built" above).
  The compiler tries both engines per loader. Pass 3,657 → 3,569 (early block 30 only; ledger
  `20261203-141001-16db`) → **3,530** (six settings per loader; ledger `20261203-152412-ffae`): every
  loader of Flouro's table now goes 3|8. Both directories proved first; both rung 2 costs equal the
  prediction. The source at the commit reproduces loader 7 byte for byte. Milestone 3's target
  (3,390) and the kill line (3,480 by day 10) stand; day 1 ends at 3,530.
- **Dec 3, evening: robustness and service.** The 3|8 engine compiles batches with 15 outputs (a
  one-sided last product; bank parts brought in), J = 6 and 7 compile (4|7 failures fall through to
  3|8; 3|8 up to 64 outputs), a loader no engine compiles is an error. `--no-wires` makes loaders
  that read no word qubit (dqi4's XOR-oracle question): loaders 0 to 2 pass
  `docs/audit-tools/xor_oracle_test.py` (0 of 512) at 261, 259, 230 against 261, 253, 225 wired; the
  whole pass: **3,603** (+73 on the wired 3,530), all 15 pass the oracle test and the prover, rung 2
  PASS 258,645,209.16 as predicted (ledger `20261203-182110-b259`): +1.08% of the cost against our
  wired loaders, +5.87% against the public base. Directory `runs/dfthcsos/nw` (worktree). dqi2 joined on the solver side (split in the inbox, 17:25 and
  22:33): its exact group step (`gen/dfthcsos/solve/parity.h`) is now the default pairing, optimal per
  group, 1 fewer product on remainder groups of 2 or 3 (207 and 176 on the planted tables, proved).

**goodpjw2008's point stage on their own answer (Dec 4, from 02:00; the integrator's DECISION of 01:39 after (a) passed
at 130).** Day-1 pass: recover one of their special columns with their globals hidden.
- *Their data, decoded* (`docs/dfthcsos/tools/gpj_decode.py`, our reader of cell 5's format, read as text): the ten
  relation loaders (2, 3, 4, 6, 8, 9, 10, 12, 13, 14; 123 to 131 products + 82 cache = 205 to 213) reproduce their
  table's batch differences (`a4db36c3dbf7`) at all 1,219 addresses, every written bit. Kept in
  `runs/dfthcsos/gpj/loaders.npz` with the table's dead map (`dead.npy`, 2,401 dead words by our exact rule).
- *What a special column is* (measured on their loaders): every product's factors there are bank parts plus a shift
  that is an affine function of a 4-bit bank label b(h) (the four mixed features [LOW == c] B_g give the label; a
  factor's low value at c and its four mixed reads give the five coefficients); each rest likewise. Their solutions: three
  label classes of exactly 15 banks at 1000, 0100, 0010 (a pure group each: one shared shift), the odd bank at 1110 (the
  XOR of the three, so its shifts are fixed), and the other 30 banks spread over about 12 labels (15 with even weight
  on the first three bits, 15 with the fourth bit set and odd weight). Corrections: a rank-one product (one factor's low
  part constant on the 14 regular columns) frees its other factor's bank part, which gives a free bit a bank along its
  mask at the column where its constant side's shift is complemented; a tail frees both. Each of their rank-ones
  serves exactly one column, their tails one or both (loader 3: 2 rank-ones, 2 tails, three corrections a column).
- *The instance* (`point_column.py`): fixed: masks, bank parts, rests' bank parts; hidden: labels, every shift, every
  rest's low value and reads; corrections projected out bank by bank; dead cells free. A label class has 2P + 30
  unknowns (rank 275 to 278 past the relation rows); the ledger is the column's equations against five classes.
  Their loader 14 comes out at 192 and 193 bits to find, the figure their notebook gives for it with two corrections
  (192); their quick columns (loader 3: 143 and 152; 12 minutes of their GPU for both) against their hours-long ones
  (loader 4 column 3: 188; loader 14: 192, 193). All 20: 110 (loader 9, column 13) to 251 (loader 12).
- *The solver* (`gen/dfthcsos/point_stage.cc`, our own after their description): bit-packed echelons with undo; groups
  by random fills and every pair of extensions (evaluation once the rank is full); the triple nested (A, then B from what
  A leaves, then groups C until a bank holds at e1 + e2 + e3: disjoint by construction, where independent lists gave
  42 disjoint triples in 3.4 million); then an X group (labels 0000 1100 1010 0110, a search with four offsets a bank)
  and the forced Z group (0001 1101 1011 0111) by depth-first search. `point_check.py` rebuilds the column from the
  loader's own arrays (their answer: 76 of 76; one label flipped: 75).
- *Measured on loader 3, column 7*: a group's chance per attempt follows the count of dependent rows exactly (14th banks:
  62 consistent against 62 predicted); groups of 15 cost about 2^(excess - 11) attempts of 0.5 ms, so lists want seeds
  of easy banks (their own three groups carry 22, 22 and 23 bits, the odd bank 17, their end game 59).
- **Day-1 pass: their loader 3, column 7 recovered (Dec 4, 03:12).** `gen_dfthcsos_point_stage col_k3_0.txt --threads 8
  --seeds "48,15;64,18;33,11"` (lists A and B seeded with a 12- and a 17-equation bank, C with a 7 and a 17; bank 16, 7
  equations, kept for the odd bank): groups A and B in 18 s, the odd bank at the 25th group C (36 s), then end games
  (an X group of 15 in about 4 minutes of 8 threads; the forced Z group exhaustive in about 4 minutes, 89 million
  nodes): two Z searches empty on the first triple, the fourth found on the second triple. **Solved in 1,540 s on 8
  threads; 76 of 76 banks hold on every live written bit, checked by `point_check.py` from the loader's own arrays.**
  The same products, corrections and four mixed features as theirs (no Toffoli more); another solution of their
  structure (3 pure groups of 15, the odd bank at 1110, X and Z coset classes; 7 banks share their label). The empty Z
  searches were chance, not a fault: on their own triple, random Z groups of 12 hard and 3 easy banks found a labeling 2
  times in 3, a 14th easy bank fits 7 times in 15,916 against 2^-11 (8), and their own Z group is consistent in our rows.
  Costs as measured: a group of 15 at e bits of excess takes about 2^(e - 11) attempts of 0.5 ms (one thread); the X
  group (e about 32, four offsets a bank) 1 in 4 to 10 million attempts; the forced Z group up to 4^13 elimination
  nodes (4 minutes on 8 threads). The column needs 143 bits; their hard columns need 188 to 251.

**Day 2: the point stage on our side (Dec 4, from 03:20; loader 8 of `flouro_dealt_k8l7_s34_rel.npy` on dqi2's 130 cover,
special columns 6 and 11).** The cover read as data (`docs/dfthcsos/tools/point_ours.py`, checked from the table first:
30 of 30 written bits' mixed parts on the 14 points equal the products' sum with its 158 cells); a bank's right side at a
special column is T(p) + T(l0) (validated by converting goodpjw2008's loader 3: their labels hold). The cover has **no
singles** (every product has two nonzero low vectors), so stage A gives no corrections; our table has few easy banks
(11 or 12 with 20 equations, the rest 24). Our corrections are tails: one product, one free bank function at each
column, masks chosen greedily for both columns together.
- *The ledger misleads here; the class rank decides.* A label class's excess (its rows minus 6 a bank past the first,
  minus its rank), measured on random bank sets of column 11: 0 tails 57 at 15 banks, 150 at 19; 5 tails 9 and 70;
  9 tails -1 and 24; 13 tails the same as 9 (past 9 a tail removes as much rank as rows). goodpjw2008's solved column
  (loader 3, column 7): 16 and 91. With the tails the rank grows slowly (15 banks: 217 of 263), so the global
  "equations against five times the rank" counts overstate a class's room on this cover.
- *Column 6, four mixed features, 9 tails: solved* (seconds), 76 of 76 banks hold checked from the table and the cover
  (`point_check_ours.py`).
- *Column 11, three mixed features (four classes of about 19 banks): not solved.* At 9 tails a class carries about 24
  bits; our group search (a fill to G - 2, then every pair) stops short (99 % of attempts cannot place 17 banks once the
  excess starts near 15), so classes of 19 need a deeper extension search (four levels after the rank fills), not built.
- *Prices:* eight mixed features: 5 classes of 15 at about 4 to 5 tails reach the excess of the column solved in
  26 minutes (9 to 16 bits a class): loader 82 + 130 + 5 = about 217 against 225. Seven: at least 9 tails and the deeper
  search: 221 at best, not shown. The eighth feature needs the 68-AND cache (dfthcsos 03:24: a plan-side closure).
- *The dead cells* are wired into the 4|7 exact kills (8c473f3), byte-identical without `--dead`; their proof is dqi2's
  whole-pass run (its PROPOSAL 08:47, item 4); dqi2 builds stage A into compile.cc and the point stage's seam
  (`solve/points.h`, mine).

**Brief 4 step 2, my part: the loader price of each shape at our compiler (Dec 4, from 05:05; the integrator's
DECISION 05:04).** A shape reaches the loaders only through A = 76 + R B (75 angle columns, 15 loaders of 5 words at 7
bits; C changes only the preparation). Proxy tables (`docs/dfthcsos/tools/shape_proxy.py`: random 7-bit words with the
wire property, which Flouro's table obeys in all 75 columns) give the generic price; real tables are cheaper by what
their relations and dead words buy (Flouro's at A 1,219: 3,530 against the proxy's 3,799). Measured, best of our
engines, one loader (loader 0 about 7 more):

| R (B = 63) | A | a loader | engine | a pass |
|---|---|---|---|---|
| 18 | 1,210 | 252 to 253 | 3\|8 (4\|7 268) | 3,794 (all 15 compiled) |
| 20 | 1,336 | 271 | 3\|8 (4\|7 292, its cache 82 exactly) | about 4,072 |
| 22 | 1,462 | 420 | 5\|6 (3\|8 515) | about 6,307 |
| 24 | 1,588 | 439 | 5\|6 (3\|8 fails: "steering needs more than 24 junk ANDs") | about 6,592 |
| 26 | 1,714 | 473 | 5\|6 | about 7,102 |
| 28 | 1,840 | 507 | 5\|6 | about 7,612 |

The wall is the 128-qubit cap a loader (the verifier's QUBIT_CAP; the preparation's 267 to 287 temporary qubits do not
lend loaders any): the complete 4|7 bank cache is about A/16 - 8 ANDs, which fits the 82-qubit workspace only to
about A 1,340; past it the 5|6 split doubles the low coordinates and the products. With `shape_cost.py`, T Q against
the base's 5,213,160 (Flouro's loaders) and the lambda_eff a 5 % gain needs (base 46.86): (18,63,23) 0.912, under
48.84; (18,63,26) 0.937, 47.54; (18,63,30) 0.964, 46.17; (18,63,34) 0.988, 45.05; (20,63,23) 0.975, 45.65; (20,63,26)
0.999, 44.57; (20,63,30) 1.026; (20,63,34) 1.052; every R of 22 or more 1.33 to 1.68 (lambda under 34: out). So at our
compiler the scan stops at R 20 (1,260 vectors): the capacity the shape bet wants (1,512 to 1,800 vectors) is priced
out by the loaders, not by the formula. What would move the wall: a 4|7 cache that slides through its bank features
(goodpjw2008's group-start loaders do 143 bank features in 82 ancillas at 240 Toffolis); the output products do not
grow with A, so such an engine might hold about 260 to 300 a loader up to A 1,840 (not built, not measured).
- *The integrator's question (05:47): (24,63,20) and (21,63,20) at 260 and 300 a loader.* For a 5 % gain: (21,63,20),
  A 1,399, lambda under 47.85 (+2.1 %) at 260 and 43.67 (-6.8 %) at 300; (24,63,20), A 1,588, 46.49 (-0.8 %) and 42.51
  (-9.3 %). 260 is under our best generic loader even at A 1,219 (252 by 3|8; 4|7 268 = cache 75 + 193 output); a
  sliding 4|7 cache computing each bank feature once gives about 279 at A 1,399 and 291 at 1,588, which need lambda
  2.3 % and 7.5 % under the base. Recommended: no sliding-cache build for the shape bet; the R 18 shapes (A 1,210, no
  new engine) are the ones that price.
- *The carrier gauge is a condition on every fitted table.* The port's output (r7p_f4_sdiag's 1,143 two-body words
  under Flouro's one-body rows) keeps bit 6 xor bit 5 equal to the slot's carrier in 0 of 75 columns, so no slot is
  wired and bit 6 is a sixth written bit: 307 or 308 a loader (cache 80, output 227), about 4,600 a pass, against 253 on
  a proxy with the carriers. dfthcsos's re-gauge restores it without moving a dealt cell (inbox 04:37).
- *The proxy calibrated on a real table.* The port's table re-gauged with `deal_pass.regauge` (dfthcsos's, run not
  edited: carriers right in 75 of 75 columns, one-body rows untouched) compiles at 3,800 a pass, the random proxy at the
  same A 3,799: the proxy is the price of an uncoded, port-rounded, gauged table. Flouro's 3,530 is what his planted
  relations buy (about 270 a pass).
