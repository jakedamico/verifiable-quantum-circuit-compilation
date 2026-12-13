# Lane notes: dqi2 on the dfthcsos loaders (the solver side)

Role `dqi2`, worktree `~/code/vqcc-dqi2`, second lane of the loader engine beside `dfthcsos2` (kit
DECISION 17:23, Dec 3). The split (inbox, dfthcsos2's PROPOSAL 17:25, accepted): dfthcsos2 keeps the
steered piggyback, `engine38.h` and `compile.cc`; this lane takes (1) exact pairing in the 4|7 group
step, (2) exact synthesis of output blocks on finished plans (SAT on windows of a `.plan`, accepted
only through `gen_dfthcsos_prove`), (3) small-instance bounds for the general model. Files:
`gen/dfthcsos/solve/` (headers), `gen/dfthcsos/sat_*.cc` (drivers), this file. Earlier work of the
lane (the DQI kernel probe): `docs/dqi/lane-dqi2.md`.

## The 5|6 engine at large A (Dec 4, 05:26 to 06:00): measured, then stopped by the integrator (05:49)

The integrator's 05:26 split gave this lane the 5|6 engine at large A (A = 76 + R·B, 1,400 to 1,840 addresses), with
dfthcsos2 on the proxies and the 4|7 / 3|8 prices. At 05:49 the shape bet moved to R 18 (A 1,210, today's 4|7
engine) and the 5|6 engine was no longer needed: "finish what is running, write it up". This is that write-up.

**Measured** (loader 2; dfthcsos2's generic proxies made with its `shape_proxy.py`: random 7-bit words, the wire
property imposed; `gen_dfthcsos_compile --engine 47 --low L --k 2 [--group b]`, the exact group step on, which is the
default; JSON in this worktree's `runs/dfthcsos/shape56/`):

| A | 4\|7 | 3\|8 | 5\|6, groups of 2 (the default law) |
|---|---|---|---|
| 1,219 | 268 (cache 75 + 193) | 252 | 412 (53 + 359) |
| 1,462 | the cache does not fit | 515 | 420 (60 + 360) |
| 1,840 | the cache does not fit | fails | 507 (72 + 435) |

5|6 at A 1,462 by group size (the exact group step: matroid parity on the relation space; output products):

| Group size | Output products | Loader |
|---|---|---|
| 2 (the law's choice) | 360 | 420 |
| 3 | 376 | 436 |
| 4 | 398 | 458 |
| 5 | 394 | 454 |
| 6 | 403 | 463 |
| 8 | 399 | 459 |

**Why 5|6 stays about twice 4|7's output layer** (n low coordinates, Hn high rows, b outputs a group):
- Each output is an Hn × n block. With n = 31 the rank is 31, against 15 at 4|7. A product adds two rank-1 mixed
  terms, so one output alone needs 16 products, against 8 at 4|7.
- The group step's construction (a relation space Φ of dimension e ≤ n − 2, each fan-out's plane a kernel) gives
  about (n·b − e)/2 products a group. That tends to n/2 = 15.5 an output as b grows.
- At b = 2 the group sits at the high side's floor instead (rank W = Hn = 45 at A 1,462: 22.5 a group, measured 24),
  which is why the law's b = 2 beats every larger group above.
- A dimension count over the whole loader (b = 30; rank-1 terms s ⊗ a ⊗ y, paired) puts the floor of the output
  layer near 200 products at 5|6, A 1,462, and near 150 at 4|7 (Hn 91, n 15). That floor is not reached by any
  search we have: the Φ construction cannot go below n/2 an output, and enumerating low vectors (stage A's fan-out
  search) is 2^31 at n = 31. Even at that floor, 60 + 200 = 260 at A 1,462 is no better than the sliding 4|7 cache
  dfthcsos2 priced (279 at A 1,399, 291 at 1,588), and the sliding cache keeps 4|7's lower floor.
- So a large-A loader is a 4|7 output layer with a cache that does not fit whole, not a 5|6 one. That matches the
  integrator's 05:49 reading, and the build was not approved there.

Nothing of this lane's code changed for it: the runs use main's compiler as it stands (`--low 5`, `--group b`).

## DRY (Dec 4, 05:04: the co-design family and the loader engine line are PARKED by the integrator)

Why parked (the integrator's call): our coded tables cannot carry even the public's 50 relations under
the error gate (#741 at 22.76 mHa against 20, rising), so the co-design's tables, where the engine pays,
do not exist yet; the engine itself is real but small (the first new loader emitted and proved at 221,
dfthcsos2). What this lane leaves, all on main behind flags, each proved: `--kills exact` (3,530 ->
3,525 a pass on Flouro's words), `--stage-a` with `--stage-a-points`, `--stage-a-max-outputs`,
`--stage-a-dump` (proved on the dealt pass and on the r 18 pass; byte-identical without them),
`kills.h` (`kills_for_group`, `plan_group`, `stagea_cover`, `stagea_best`), `stagea.h` (one-group
relation spaces priced by matroid parity), `parity.h` (exact pairing, the compiler's default), and the
pricing tools (`gen_dfthcsos_sat_kills`, `gen_dfthcsos_sat_stagea`, `stagea_dump.py`, `stagea_pass.py`,
`stagea_cover_check.py`). Their measured numbers and conditions are the table below. To revive: a
table that carries 12 or more relations a batch under the gates, dealt (two slots of a batch at 27 or
more banks in one low column), and the point stage at no more than about 82 - 75 + 9 a loader.
Not done: block 2 sized to the killable outputs at r 18 (101 instead of 104 on loaders 12 and 13).

## The engine line's price, this lane's pieces (Dec 4, for the integrator's call after #741)

Each piece with its measured number and the condition it holds under. Toffolis a loader unless said.

| Piece | Measured | Condition |
|---|---|---|
| Kills between groups, `--kills exact` (on main, proved) | Flouro's words: 3,530 -> 3,525 a pass (past-table cells: loaders 3, 9, 10, 13 at 224) | none; dead cells add about 12 a pass by pricing, through dfthcsos2's `--dead` wiring (8c473f3), not yet proved on a whole pass of his words |
| Stage A, 14 points (off-point cover), Flouro's words | 134 against the group law's 138 (24 outputs) | none; block 2's zero column needs dead cells his table lacks |
| Stage A, dealt pass (r 23-24), joint search | ten relation loaders 1,350 -> 1,299: 125 (3, 13), 130 (8, 12), 129 / 134 elsewhere | block 2's zero column where both dealt slots reach about 27 banks in one column; else the last block's (-3 / -4) |
| Stage A, r 18 probe (12 relations a batch) | 100 (3, 8: blocks 8, 8, 2), 101 (12, 13: blocks 8, 7, 3, block 2 the dealt slots' 7 single-slot outputs), 104 elsewhere; group law 105 on 13 coordinates, today's 4|7 117 on 15 | block 2's zero column as above; at r 18 a slot keeps fewer single-slot outputs, so block 2 should be the killable ones (7), which the compiler's fixed 8 does not do yet |
| Stage A in the compiler, `--stage-a P1,P2` (on main) | proved on the dealt pass and on the r 18 pass (words equal, only dead words changed); byte-identical without the flag; the dealt pass's price run (6 seeds, lookahead 4, each loader's points) gives stage A 1,299 over the ten relation loaders through the compiler, as priced, proved (403 dead words written) | the two points go to the point stage; until it is in, a placeholder (one product a basis output) |
| A loader with the point stage (dfthcsos2's numbers on this lane's cover) | r 24 dealt: 82 + 130 + 4 to 9 tails = 216 to 221 against 3|8's 225 to 227; r 18: 82 + 100 to 104 + 4 to 9 = 186 to 195 against 192 | the point stage closing (7 or 8 features within the qubits), dealing keeping the wire property (dfthcsos, on paper) |

Reading: the engine is worth about -4 to -11 a relation loader at r 24 on a dealt table and about +3 to -6
at r 18; most of it is stage A's (-8 to -17 against today's bilinear part), and all of it rests on the
point stage costing no more than about 82 - 75 + 9 a loader.

## Handover (Dec 4): what this lane built for the loaders, and where

(Written when the integrator meant to retire the lane; revised the same hour: the lane stays on the
relation batches' gap to Flouro's 4|7 loaders. The list stands as the state of its tools.)

- **Exact pairing of the 4|7 group step**: `gen/dfthcsos/solve/parity.h` (`sat_parity::exact_group`,
  matroid parity by Lovasz's rank; compile.cc's default `--pairing exact`), driver
  `gen_dfthcsos_sat_group`. Optimal per group: 39 on every full 6-group of Flouro's table (proved),
  1 fewer on tails of 2 or 3 outputs.
- **Kills between groups, exact, in the compiler**: `gen/dfthcsos/solve/kills.h`
  (`sat_kills::kills_for_group`, the seam agreed with dfthcsos2; `plan_group` underneath: column
  kills along any low direction and row kills as linear systems over the pool and the free cells,
  each choice priced by the exact group step with a relation-space search) and `--kills exact` in
  `gen_dfthcsos_compile` (default `column`, byte-identical to before). Free cells: the 13 past-table
  addresses always; dead words are dfthcsos2's to pass (their `--dead` rule) once wired. Proved with
  `gen_dfthcsos_prove` on Flouro's words (`--engine 47` and `best`) and planted tables. Worth: 0 a
  pass alone on Flouro's table, 4 with past cells, about 12 with dead cells in loader order; 2 to 3 a
  batch at r = 18, where 4|7 is the engine. About 6 minutes a loader.
- **Pricing replay**: `gen_dfthcsos_sat_kills` (the group loop on a dumped tensor, with
  `--free`, `--dead`, `--next`; the dump is a local hook in compile.cc, shown in this file's kills
  section, never committed). Results in `runs/dfthcsos/sat/kills/`.
- **Exact questions answered and closed**: the steered piggyback's point system (12 of 24 cells
  with the cover fixed; the objective `docs/dfthcsos/tools/sat_piggy_lin.py eval|serve`, the
  independent check `sat_piggy.py check`); SAT on windows of finished plans
  (`docs/dfthcsos/tools/sat_window.py`: no reducible window in 1,985); the 68-AND cache's closure
  (V must precede the plan; a fixed plan reaches rank 3 to 6 of 30; parked).
- **Open, not this lane's**: the dead-cell wiring into `--kills exact` (dfthcsos2), and any cover
  that repeats planes (it would revive the 68-AND cache, 1 a loader).

## Log
Second lane of the loader engine beside `dfthcsos2` (inbox, kit DECISION 17:23). Split proposed
in the inbox: dfthcsos2 keeps the steered piggyback, engine38 and the compiler; I take exact
pairing, the Phi search, kills as exact steps, then SAT on small output blocks.

- **Exact pairing of the 4|7 group step** (`gen/dfthcsos/solve/parity.h`, driver
  `gen/dfthcsos/sat_group.cc`, `gen_dfthcsos_sat_group`): the price of a relation space Phi is
  dim U - nu (U = Phi-perp, nu the linear matroid parity of the planes in the fan-out kernels),
  nu from Lovasz's rank over GF(2^16) with each fan-out entering as a random alternating form on
  its kernel (all its planes at once), the pairing extracted by self-reduction and checked; an
  exhaustive mode over all hyperplanes of W-perp (`VQ_SAT_HYPERPLANES=1`).
- **Measured on Flouro's table** (the compiler's 4|7 groups for loaders 2 and 3, dumped by a local
  hook not committed: compile.cc is dfthcsos2's): all 40 six-output groups have dim W = 76 and
  dim W-perp = 14; the exact price is **39 = the greedy's**, at every random Phi and at the best of
  all 16,383 hyperplanes (`runs/dfthcsos/sat/flouro_k2_group0.txt`). Proof that 39 is optimal
  there: 38 products would need 76 independent features spanning exactly W, i.e. 38 planes inside
  W, and nu(W) is 21 to 31 in every group. So the estimate "exact pairing, about 1 a group, 65 a
  pass" does not hold on this table.
- **Where it does pay**: with one row of W removed (dim W 75, W-perp 15), the best of all 32,767
  hyperplanes prices 38 where random Phi and the greedy give 39; at dim W 74 the hyperplanes are
  too large a Phi (the best is at codimension 2, out of exhaustive reach). So exact pairing is worth
  1 a group exactly where a row kill takes W to 75; column kills (dfthcsos2's VQ_47_KILLS) shrink
  the cells instead and already reach the floor ceil(dim W / 2) with the greedy.
- **The interface** for `compile.cc` (dfthcsos2 calls it behind `--pairing exact`):
  `sat_parity::exact_group(rows, n, b, seed[, tries, max_exhaustive]) -> GroupChoice {chosen (y, s)
  in order, prods (index pairs, -1 for a single)}`, the form solve_group's `chosen`/`prods` already
  have; the caller solves the rows over the chosen features for the high vectors. It prices relation
  spaces of every dimension from n - 2 (random, `tries` each), takes every hyperplane of W-perp
  when dim W-perp <= 16 unless a random one already meets the exact floor (ceil(dim W / 2), +1 when
  dim W is even and nu(W) < dim W / 2), and solves the cheapest. Checked by the driver
  (`VQ_SAT_EXACT=1`): independent features that span W; 0.3 s on a dim-76 group (floor met), 13 s
  on a dim-75 one (exhaustive, 38).
- **Planted relations, priced exactly** (Flouro's words with bits 0, 0-1, 0-2 of batch 1's slots
  set equal to batch 0's, so delta_1 loses 5, 10, 15 outputs: dfthcsos2's own test; groups dumped
  through the same local hook, reverted after): every full 6-group still has dim W 76 and exact 39
  = greedy; the relations shorten the last group, which has no relations of its own (dim W = N =
  15b): exact 8 / 15 / 23 against the compiler's 8 / 16 / 24 for b = 1 / 2 / 3. So exact pairing is
  worth 1 Toffoli on a loader whose last group has 2 or 3 outputs (about 15 a pass at most), and
  nothing on a full group: the group law, 39 per 6 outputs, is optimal there.
- Why 6-groups: products per output are (15b - 13) / 2b for b >= 6 (W-perp is fixed at n - 2
  relations' worth) and 7.5 for b <= 5 (W is the whole cell space); both are smallest at b = 6,
  6.5 an output. The 4|7 engine's room is across groups (kills, ties, dead cells), not inside one.
- **SAT on windows of finished plans** (`docs/dfthcsos/tools/sat_window.py`): a window of k
  consecutive output products whose forms read nothing the window writes adds, to each output it
  touches, the alternating matrix sum A ^ B over the span S of its forms (dim <= 2k); it is
  reducible when k - 1 products with forms in S and fan-outs over those outputs give the same
  matrices (linear and constant leftovers are free CX/X). CaDiCaL decides it. Calibrated on a toy
  plan (x0 x1 + x0 x2 found as one product; a rank-4 pair proved irreducible). First run, a
  compiled 3|8 plan (dfthcsos2's `c7/angle_k_2.plan`, 225 Toffolis): 83 windows of 2 and 3, **none
  reducible** (the 3|8 plan's output products are cut into short runs by the window creations).
  any-context found the same on the public loaders (177k windows, none). Hits, if any, would be
  rewritten into the plan and accepted only through `gen_dfthcsos_prove`.
- **All 15 plans of our compiler on Flouro's words** (compiled here, 3,530 a pass as on the ladder;
  `gen_dfthcsos_compile` default engines): 1,985 windows of 2 to 4 adjacent output products, **none
  reducible, none undecided** (10 s cap each, most decided in milliseconds). The compiler's output
  products are locally minimal in the span of their own forms.

**Where the solver side stands (Dec 3, late).** Exact pairing: the greedy's 39 is optimal on every
full group (dim W 76), and exact pays 1 on a 2- or 3-output tail. Windows: nothing to take at k <= 4.
The general model at loader size (11 inputs, about 1,219 rows, 20 to 30 outputs, 150 to 250 ANDs) is
far beyond exact SAT: the GF(64) inverse at 6 inputs and 19 ANDs was already out of reach (dqi
probe). So on a fixed table the loader room is structural (Flouro's steered cache, the piggyback
dfthcsos2 is building), not in local optimality of what the engines emit.

**Dec 4, early. The piggyback's point system (dfthcsos2's request, inbox 19:14), instance
`runs/dfthcsos/sat/loader2_p6.json` (loader 2, point 6, the cover fixed).**

- The system, for every output o and bank h: sum over products into o of hf D_G + hg D_F + D_F D_G,
  plus D_o, equals rhs_o; D_f = s_f + r_f . Y + sum alpha_f,q u_q; 12 deviations u_q free in a
  40-dimensional pure span (480 bits), 1,016 form bits, the outputs' own s_o, t_o. Only u makes it
  bilinear.
- **With u fixed it is linear, exactly** (`docs/dfthcsos/tools/sat_piggy_lin.py`): u x u products
  are known, u x (s, r) linear, and the s/r cross terms land in span{1, Y_j} (the helpers are
  disjoint), which each output's s_o, t_o absorb; so an output's 76 equations are taken modulo
  that span (72 left) and the most outputs that hold together is elimination. Calibrated: at u = 0
  it holds **12**, dfthcsos2's control; with u's bits as linear unknowns and D_F D_G dropped it
  holds **20** (all but outputs 15, 21, 22, 23), the linearization's number.
- **What the exact system holds**: 12 at u = 0; 11 to 12 at random u; **12 at the best of two
  6,000-step annealings over u** (maximizing outputs held); aimed at the linearization's 20-set,
  annealing over u (minimizing the equations left inconsistent after elimination) goes from 210 of
  1,440 to **179 and 189** (two seeds, 4,000 steps) and stalls. Nothing near 20, nothing above 12.
- **SAT cannot decide it** (`docs/dfthcsos/tools/sat_piggy.py`, exact: XOR definitions, an AND per
  product and bank, per-output selectors and a counter, or a fixed output set with native XORs for
  cryptominisat): even the calibration cases, known satisfiable (u = 0 at 12; the linearized system
  at 20, 4,448 variables), stay undecided at 170 s with cryptominisat and CaDiCaL. The 9,652 AND
  gates coupling u to everything defeat both solvers; linearization (XL) has about 700k monomials
  against 1,440 equations. So no exact "no" either; the Dell portfolio was cancelled unrun, as its
  encoding had failed its own calibrations.
- **Reading**: on the fixed cover the evidence says 12, as dfthcsos2's Newton solve (0 of 20) and
  control (12) did. dfthcsos2 found that Flouro's own off-point cover is one group built
  progressively over all 24 outputs (features span 237 of 288 cells, 123 fan-outs), not a group
  law: the bilinear point system is solvable there because the cover was chosen with it. So the
  piggyback needs the cover inside the search, a different and larger problem.
- **The callable objective for the joint search** (dfthcsos2's PROPOSAL 19:50: dfthcsos2 writes
  the cover moves and dumps each candidate as a loader2_p6-style JSON; this lane scores it):
  `sat_piggy_lin.py eval <instance.json> [--solution out.json]` prints `{cells_held, held,
  residual}` in 0.11 s; `sat_piggy_lin.py serve` takes one instance path a line on stdin (0.06 s
  each, no start-up). The instance may carry `u_coef` (merged x 40 bits; zero if absent), so u
  moves are the caller's. `residual` is a finer score for an annealer: the equations of all 24
  outputs left inconsistent after elimination in a fixed order (361 on loader2_p6 at u = 0, 345 at
  the best annealed u). The solution (form bits, so, to) is verified by direct evaluation inside the
  call and agrees with `sat_piggy.py`'s independent evaluator (the same 12 outputs on loader2_p6).

**Dec 4, early. Kills between groups, priced exactly (dfthcsos2's offer, 20:05: the first piece of
the ThemBones fallback).** `gen/dfthcsos/solve/kills.h`, driver `gen/dfthcsos/sat_kills.cc`
(`gen_dfthcsos_sat_kills`); results `runs/dfthcsos/sat/kills/price*.jsonl`, scripts `batch*.sh`
there.

- **What it is.** The 4|7 tensor is one block X_o (76 high rows x 15 low coordinates) per output; a
  product (L(y1) + H(a2))(L(y2) + H(a1)) adds a1 y1^T + a2 y2^T to every output it is fanned to.
  Re-fanning a product made for an earlier group into a later output is one CX (its pure parts go
  to the linear layer, whose caches are complete), so before a group each output may add any subset
  of the pool. A **column kill** along a low direction v (X'_o v = 0 on the whole group, 76
  equations an output) puts the group on 14 coordinates: cells and the relation budget n - 2 both
  drop. A **row kill** along a high combination z (z^T X'_o = 0, 15 equations an output) takes
  dim W down by one; it moves nothing on a group under 76 cells, where W is the whole cell space.
  Both are one linear system per output with the pool's matrix: feasibility is exact.
- **The replay.** The mixed tensor of each loader is dumped by a local hook in compile.cc (not
  committed; reverted after each use), and the group loop replayed: kills with k <= 2 column and
  d <= 9 row kills found against the pool, each feasible choice priced by the exact group step
  (parity.h, plus a local search over relation spaces while above ceil(dim W / 2)), the cheapest
  applied; at the end every output block must be zero, which checks the products, the kills and the
  free cells against the tensor. Without kills it gives the compiler's counts (156 on loader 2).
- **Kills alone** (refined: 4 row-kill choices a d, the relation-space search):

  | loaders of Flouro's table | 4|7 now | with kills | 4|7 + 75 | 3|8 now |
  |---|--:|--:|--:|--:|
  | 24 outputs (2, 4, 6, 8, 12) | 156 | 152 (39, 38, 38, 37) | 227 | 225 to 227 |
  | 23 outputs (3, 9, 10, 13, 14) | 154 | 150 (39, 38, 38, 35) | 225 | 224 to 225 |
  | 30 outputs (0, 1, 5, 7, 11) | 195 | 188 to 190 | 263 to 265 | 252 to 261 |
  | 18-output cuts of the ten relation loaders | 117 | 115 | 190 | (4|7 is the engine: P(18) = 192) |

  The kills: group 2 (pool 39) takes 2 row kills and reaches 38 only through the relation-space
  search; group 3 (pool 78) 2 row kills, 38; group 4 (pool 116) the first column kill and 2 row
  kills, 37 (ThemBones' 24-output plan, `6,6,6:1:0:0,6:1:2:1`, is 153). The pool caps them: a
  column kill needs about 100 pool products (each product's column part vanishes one time in
  four), so it comes at the fourth group; d row kills need 15 d independent pool rows. So kills
  alone are worth **0 a pass on Flouro's table** (they tie the 3|8 engine on 6 of the 10 relation
  loaders, never beat it) and **2 a batch at r = 18**. Plans other than groups of 6 lose (6-7-7 and
  6-6-8 at r = 20), except a remainder: r = 15 as 7-8 is 99 against 6-6-3's 100 to 101.
- **Free cells in the same systems.** A don't-care bit at address a = (bank h, low l) adds the
  rank-1 term alpha(h) beta(l)^T to its output's block (alpha, beta: the indicator's coordinates in
  the high and low bases; its pure parts are cheap), so it is one more unknown in that output's kill
  system. Two kinds: the 13 addresses past the table (free for every output in every loader), and
  the batch's dead words (dfthcsos2's exact map, 20:07) for an output whose every reached qubit is
  dead there. Measured (the same refinement, free cells added):
  past cells only: 24-output loaders 152 (no change), 23-output 149 (the 5-output tail takes 8 row
  kills, 34): **4 a pass** against 3|8; past and dead cells: 24-output 149 to 151, 23-output 148 to
  149, 18-output cuts 113 to 115: 4|7 + 75 at 223 to 226 against 3|8's 224 to 227, **16 a pass**
  over the ten relation loaders, before the 68-AND cache (another 1 a 4|7 loader).
- **Dead cells in loader order.** A dead bit set by loader k changes batch k's word, so loader
  k + 1's delta changes on the same qubits at that address: the toggle must keep loader k + 1's
  relations (its qubit set in the span of loader k + 1's reach sets; `--next`). With that
  constraint 2 to 9% of the dead cells go (loaders 2, 8, 12), and the ten relation loaders come to
  148 to 151: 4|7 + 75 at 223 to 226, **12 a pass** against the 3|8 engine as it stands (loaders 3,
  9, 13: -2; 10, 14: -1; 4, 6, 8, 12: -1; 2: +1, left on 3|8). Loader 14 is priced without a next
  loader. Two things this does not count: the 3|8 engine could take the same free cells (then the
  comparison moves with it), and ThemBones' 68-AND cache would take 1 more off every 4|7 loader
  (about 10 a pass). So the fallback's kills, free cells and cache are about 20 a pass on Flouro's
  table (3,530 -> about 3,510), short of the 3,480 line by themselves; at r = 18 the kills and free
  cells take 192 to 189 or 190 a batch.
- **Interface, if compile.cc takes it**: `sat_kills::solve_kills` / `solve_kills_free` (pool and
  free cells in, per-output toggles out), `low_basis` (the live coordinates after column kills),
  `group_rows`, `group_choice` (the exact group step with the relation-space search). The driver's
  loop over options is the reference for a call site.

**Dec 4. Kills inside the compiler (`--kills exact`; the integrator's request, the seam agreed with
dfthcsos2 in the inbox, 21:49 Dec 3).** `sat_kills::kills_for_group` (kills.h) takes compile.cc's
pool, rows, o0, b, n, Hn and free cells as (output, address) pairs with each address's coordinates
(`AddressCoords`: alpha per bank over the high basis, beta per low address, filled once per loader
from compile.cc's `high` and `lows`), and returns the re-fans per group output, the free cells set,
the group's sub-tensor in the live low coordinates (`n_eff`, `coord`) and the products its search
priced. compile.cc applies the re-fans as its column kill always did (rows, `toggle_outputs`,
`lacks`), flips the free cells into the rows, takes the fewer of the returned products and its own
group step on the sub-tensor (y mapped back through `coord`), checks that the group's rows equal its
products' sum, and emits as before. `--kills column` (the default) is the old path, byte-identical
to main on all 15 loaders of Flouro's table; `--kills none` turns kills off. With exact, the 13
addresses past the table are always free cells; dead cells inside the table are refused until
dfthcsos2's dead-cell rework passes them and records the written words. About 6 minutes a loader.

**Dec 4. The 68-AND cache's closure (tau = kappa), asked and closed the same hour (dfthcsos2 22:42,
the integrator; answered 03:55 / 23:06).** The padding of the 13 past-table cells depends on V and
enters the tensor, so V cannot be solved for after the plan: on the probe k2_m4 (loader 2, its 4|7
plan compiled with those cells at 0), a V from the low-point-0-1-2 space leaves all 30 targets
V-inconsistent at low points 3 to 15 and 137 of the plan's 282 product factors outside U. So V comes
first, then the padding, then the plan, and the closure has V fixed (as ThemBones do). A fixed plan
then keeps shifts (a product with a pure-high factor takes any g in U on its other factor: 3 products
on Flouro's loaders 2 and 3, 6 on the probe, fan-out ranks 3, 3, 6) and sector moves (products on one
low plane; for a sector, any basis change N gives the sector's V-sums G w(N), w(N) = sum_i Q(n_i) m_i,
so at most 2^k changes): none on full 6-groups, where Phi of dimension 13 gives every fan-out its own
plane. Dead-cell kappa toggles are not free on a fixed plan (one cell changes the tensor and breaks
V-consistency at low points 1 and 2). So a (V, plan) closes with probability about 2^-24 to 2^-27;
dfthcsos2 parked the cache (VQ_47_C4 stays off) and withdrew the retry price. It would pay only with
a cover that repeats planes, a different engine, for 1 a loader. Nothing built.
- **Proved (Dec 4, the build rebased on dfthcsos2's `--dead`):** with the flag absent, all 15
  loaders at `--engine 47` and loaders 2 and 3 at `best` are byte-identical to main's build;
  `gen_dfthcsos_prove` PASS on Flouro's words with `--kills exact` at `--engine 47` (every loader
  through the kills: 3,575 a pass, 4|7 alone) and at `best` (**3,525 a pass**, against 3,530:
  loaders 3, 9, 10 and 13 at 224 against 3|8's 225, the past-table cells making the 5-output tail
  34), words equal to the table; and on the planted table `flouro_batch1_rel10.npy` (its loader 1, r = 20: 207 -> 204). Runs:
  `runs/dfthcsos/sat/kills/px47m`, `pxbestm`, `prel10m` (and `pk2m4m`, dfthcsos's probe, after).

**Dec 4, early. Item 0: Flouro's point systems on his own cover (dfthcsos2's instances
`flouro_k2_p{6,7,15}`, `flouro_k9_p{3,6,13}`: his 123 / 117 output products, his merged directions,
`beta` for the outputs' own layers).** With his u every instance holds 30 of 30 (both evaluators).
- E1, u searched by single-bit annealing (3,000 steps, cells then residual), from zero, random, and
  his u with 20 or 100 flips: 8 to 10 of 30; one flipped bit of his u drops 30 to 12.
- **Exact block steps** (`docs/dfthcsos/tools/sat_piggy_block.py`): his shared bits are all 0 (no
  form or output reads a low delta at the point); with them fixed the system falls apart per bank
  (u any bank function, every term pointwise), M unknowns u_q(h) against the outputs' quadratic
  equations, solved by enumerating 2^M. From u = 0 one pass rebuilds his u exactly and holds 30 on
  loader 2 points 6, 7 and loader 9 points 3, 6 (M = 12, 15, 10, 15). From random u the alternation
  stalls at 8 to 12 (the shared bits wander).
- The structure: every product deviates at every point (both factors on 112 to 121 of them), 25
  of 30 outputs carry quadratic terms in all M directions, and per bank the equations have rank 23
  or 24, the loader's independent outputs, with no extra rank from the right-hand side. A random
  system of that size has no solution at any bank (about 2^(M - 24) a bank); his has one at all 76.
  So the cover's values at the point were made to fit his cache: cache first, cover chosen against
  it, which is the progressive construction to pose (the integrator's approval, 00:00).
- Source read for it: goodpjw2008's "QCC | Shorter Chemistry Loaders" (Apache-2.0, Kaggle; Flouro's
  NOTICE says his loaders re-implement and extend its dead-word block synthesis), cell 1: 4|7, a
  bilinear cover on 14 of 16 low columns (low planes from a 12 or 13-dimensional space), two special
  columns corrected by tail and rank-one products with per-bank equations solved by a search over
  groups of 15 banks; blocks of 8 outputs, planted low-rank relation elements from dead words, a zero
  low column of block 2 made from block 1's products and dead words.

**Dec 4. Item 0 (a), STAGE A: the off-point cover as one large-relation-space group, priced by
matroid parity (the integrator's DECISION 00:11; day 1 and day 2 passes, kill at the end of day 2).**
Tools: `docs/dfthcsos/tools/stagea_dump.py` (a loader's tensor off the special low points, its own
products' features, the kills format with `--kills`), `gen/dfthcsos/solve/stagea.h` (fan-outs of a
relation space found from the low side: for each low vector y, the fan-outs s with y in Y(s) are the
kernel of a c x 24 map), `parity.h` instances may now carry a fan-out list, `gen_dfthcsos_sat_stagea`
(prices a cover's own relation space exactly; `--groups B` the group law on the same tensor),
`gen_dfthcsos_sat_kills --order` (blocks with kills and dead cells in any output order),
`gen_dfthcsos_sat_flip` and `docs/dfthcsos/tools/stagea_search.py` (two searches tried and dropped).
- **Day 1, PASS.** Flouro's loader 2 off his three points (12 low coordinates, 24 basis outputs, 6
  relations; his 123 products' mixed parts sum to the tensor exactly; dim W 75; his 237 features
  independent, c = 51): priced exactly on his relation space, 120 = 117 planes + 3 singles, solved and
  checked. His 123 are 117 pairs, 3 singles and 3 products with no off-point mixed part. W-perp holds
  no rank-1 element x (x) z (generic table), nor does his Phi; Phi folds to rank 12 on every single
  output and on 2,000 random fan-outs, to 10 (a plane) on his 116 fan-outs.
- **The yardsticks.** At 12 coordinates our group law gives 128 (groups of 8), so the gap to him is
  8. At 14 points (goodpjw2008's two special columns, the route the integrator funds): group law 138
  (46 a block of 8; 140 at 7, 151 at 6), exactly the route's break-even.
- **On Flouro's words: 134 at 14 points**, on his loader 2 (columns 7, 15), on his loader 8 and on
  dfthcsos's dealt loader 8 (columns 6, 11; dead cells in 72 banks of column 7): the last block takes
  a zero column from the earlier blocks' products and dead cells (46, 46, 42). Block 2's zero column
  (goodpjw2008's) does not form: per output, 75 equations against a pool of 46 (column rank about
  35) plus dead cells that add one direction per distinct bank, and a dead cell is free only for the
  outputs of its own slot: the dealt cells give 16 to 34 distinct banks per output (about 40 needed).
  Block sizes and output order change nothing (all 134; 8,6,10: 136). A block's relation space stops
  at c = 13 on a generic table (no planes above it); goodpjw2008's c = 16 rests on planted low-rank
  relations, which need dead words in nearly every bank (theirs about 30 a bank; Flouro's batch 2
  about 2.7).
- **Day 2, PASS at 130 on a real table** (dfthcsos's dealing `flouro_dealt_k8l7_s34_rel.npy`: two
  slots of batch 8 with rows dead together in low column 7, slots 3 and 4 free in 39 and 41 distinct
  banks there): loader 8 at 14 points (point-stage columns 6 and 11), 130 = 46 + 42 + 42. Block 2 (the
  outputs of slots 3 and 4) takes its zero column from block 1's products and 158 dead cells; block 3
  takes its zero column from the earlier products alone; group law 138 on the same table; a synthetic
  45/45 map (not a table) also 130. Every replay checks that products, re-fans and dead-cell values
  give the tensor exactly. The dealing condition, measured: about 40 distinct banks of the output's own
  slot in the zero column, for each of block 2's eight outputs.
- **The whole pass dealt** (dfthcsos's `flouro_dealt_pass.npy`, one dealt column and two slots a
  relation loader; `docs/dfthcsos/tools/stagea_pass.py`, on the Dell): group law -> stage A per loader:
  2: 138 -> 134; 3: 132 -> 125 (block 2's dealt column at 47/44 banks and block 3's from the products,
  four seeds of six); 4, 6, 12: 138 -> 134; 8: 138 -> 134 (one of its two zero columns at a time here,
  both on the s34 table: 130); 9, 10, 13, 14: 132 -> 129. Ten relation loaders 1,350 -> 1,311. The last
  block's zero column from earlier products pays on every loader; block 2's dealt column only where both
  slots reach about 40 banks.
- **The joint search** (`gen_dfthcsos_sat_kills --lookahead M`: each block's plan chosen among M,
  scored with the next block's best plan; 2 to 6 seeds a loader, the best kept), same table, per
  loader group law / greedy / joint: 2: 138/134/134; 3: 132/125/125; 4, 6: 138/134/134; 8:
  138/134/130; 9, 10, 14: 132/129/129; 12: 138/134/130; 13: 132/129/125. Ten loaders 1,350 / 1,311 /
  1,299. Block 2's dealt column forms wherever both dealt slots reach about 27 banks (loaders 3, 8, 12,
  13), not at 22 or under on either slot; it hits on 1 to 4 seeds in 6.
- **The cover as data** for the point stage (dfthcsos2's request): `--save-cover`, checked and
  packaged by `docs/dfthcsos/tools/stagea_cover_check.py`; loader 8 of the s34 table (130) is in
  `~/code/vqcc/runs/dfthcsos/stagea/loader8_s34_cover130.json`.
- **Tried and dropped:** a flip graph on rank-1 decompositions (a, y, s terms, pairs by fan-out; no
  reductions in 2 million flips on a generic tensor: coincidences in a 75-bit factor do not happen);
  a deficit descent from the group law's cover (every product of a tight cover costs exactly 2 of W's
  dimensions when removed, so swaps are neutral and V = W + F never shrinks); re-solving a block
  against the others (a new plane for it would need an element of W whose block part has rank 1:
  about 0.004 expected).

**Dec 4. Stage A as a compiler path (the integrator's DECISION 03:46; the seam agreed with dfthcsos2,
03:52).** `gen_dfthcsos_compile --stage-a P1,P2 [--stage-a-seeds K] [--stage-a-lookahead M]
[--stage-a-anneal S] [--stage-a-dump DIR]`: the 4|7 loader changes its 15 low coordinates by a linear
map into the 13 off-point ones and the two point deltas; stage A (`kills.h stagea_best`: blocks of 8,
block 2 the outputs richest in one column, kills between blocks, dfthcsos2's dead-cell rule from
8c473f3 as the free cells, the joint search over K seeds in threads) covers the 13 coordinates and is
checked against them before emission; the cells it sets move the targets and are written into the
words by dfthcsos2's dead_moved; the two points go to a placeholder point stage (one product a basis
output with a residual) until dfthcsos2's solve/points.h, whose input is `--stage-a-dump` (the cover in
`stagea_cover_check.py`'s package format). Without the flag nothing changes: all 15 loaders of
Flouro's words at 4|7 and loaders 2 and 3 at best are byte-identical to main's build.
- **Proved on the dealt pass**: `flouro_dealt_pass.npy` with its dead map, every loader at 4|7
  through `--stage-a 3,11` (one seed), `gen_dfthcsos_prove` PASS against `words_written.npy` (words
  equal; 260 words changed, all of them dead). Stage A per loader as priced: 3 at 125 (46, 42, 37,
  152 dead cells), 8 at 130 (46, 42, 42, 199), the others 134 or 129. The pass, 3,778, carries the
  placeholder (23 to 35 products a loader) and an 80-product cache (this table's wires): it is the
  proof, not the price.
