# Lane notes: dfthcsos3 (6-bit words)

Role `dfthcsos3`, worktree `~/code/vqcc-dfthcsos3`. Brief: `brief-3-six-bit.md` (with its 14:06 correction:
round in the signed range). Started Dec 3 2026, 14:00 EST, on `claude-opus-5-5` at effort xhigh. This lane
owns the word width of the table: a 6-bit table (brot 6, J = 6, 13 loaders) that meets the four gates. The
table lane `dfthcsos` owns the shape at 7 bits, the loader lane `dfthcsos2` the circuits.

## Where this lane stands (Dec 3, 21:00)

- **6-bit words: DRY** (accepted by the integrator at 16:31; evidence below).
- **Now: the co-design family's rounding side**, with `dfthcsos` (relations planted while rounding; the integrator's
  (a) at 20:30: port Team ThemBones' rounding faithfully before inventing more). Mine: the one-body rows and the
  gauge. **The rows are done**: `tb_onebody.py` (the port) then `six_rows.py --start-rows ... --any-range` (my
  annealer) give 13.729 mHa uncoded and **18.849 under the coset code on batches 3-14** at the λ-optimal offsets.
  `tb_gauge.py` (their exact re-gauge) is landed for the two-body port. The two-body side (`dfthcsos`'s port) is
  the open number: ours pays about 276 mHa² of rounding uncoded at the public shape, theirs about 249 WITH codes,
  with roughly 40 times our refit iterations.

## 6-bit words: DRY (Dec 3, 16:45)

**6-bit words do not meet the gates at the public shape, and the one-body side cannot at any shape.** Both
gates are missed by about 2.3 times with the best methods this lane has (and the 7-bit versions of the same
methods match or beat the public at 7 bits, so the methods are not the weak point):

| gate | 6 bits, best | method | 7 bits, same method | the public at 7 bits |
|---|--:|---|--:|--:|
| ε₂ (two-body, 1,143 vectors) | **45.53 mHa** | zeroed remainders, staged rounding, exact word descent | 21.12 (any range; the zeroed run `r7z_b1000` is queued) | 19.999 |
| ε₁ (one-body, 76 rows), λ-optimal offsets | **47 to 50** (12 seeds) | `gen_dfthcsos_six_onebody_sa` | **19.667** | 20.000 |
| ε₁ with the offsets free | 42.78 at λ_eff +0.15%; 41.89 at +0.99%; 41.48 at +2.56% | annealer and offsets refit in 5 cycles | 16.19 at +0.11% (staged) | |

The one-body rows are always 76 (no capacity to add), the tree is not a lever (Flouro's is the best of six
tried for the rows), and the offsets buy 1.3 mHa for 2.4% of λ_eff: the curve is flat 21 mHa above the gate.
(Rechecked the same evening with the annealer on the whole circle, which takes the 7-bit rows from 17.3 to
16.4: the 6-bit rows reach 37.74 at the λ-optimal offsets, 20,000 sweeps. Still 1.9 times the gate. And
ThemBones' one-body rounding, ported as `tb_onebody.py`, which beats ours at 7 bits (14.68 against 16.39),
gives 41.19 at 6 bits: no method we hold brings the 6-bit rows near 20.)
Even if both gates could be met, today's compiler prices a 6-bit table at the public shape at 241.9M (−1.0%);
the 8.8% of the brief needs loaders at the public engine's quality. Evidence below; inbox DRY 16:45.

## Level table (the table's regions; the circuits' level table is `dfthcsos2`'s)

| Region | Public best `2b50c5450c6a` (7 bits) | 6 bits, best reached | Level | What was tried |
|---|---|---|---|---|
| Givens (formula) | 1,950 (2·75·13) | 1,650 (2·75·11) | L0: the word width | — |
| loaders | 6,450 (15 × 215, both passes) | 6,594 at today's compiler (261 + 12 × 253 a pass), 5,590 at the public engine's | `dfthcsos2`'s | — |
| word registers | 35 qubits (5 × 7) | 36 (6 × 6) | L0 | — |
| two-body words (1,143 vectors × 75) | error_2 19.9999 mHa | 45.53 mHa | L2 (our rounding) | signed range, zeroed remainders, stage sizes, descent (single, ±2, flips, pairs), LNS, heat bath |
| one-body words (76 rows × 75) | error_1 19.9999 mHa | 47 at λ-opt, 41.5 at +2.6% | L2 (our annealer) | staged rounding, descent, heat bath, C++ annealer, offsets free, six trees |

## Decisions

- **Dec 3, the start.** The continuous control is the table lane's `ctrlL` (13.031 mHa, (9,127,45), the
  public best's vectors and weights refit by 40,000 Adam and 33,000 L-BFGS steps), copied to
  `runs/dfthcsos/fits/ctrlL.npz` (SHA-256 `14a492ce…`). It *is* "the base's own table refit as a
  continuous start" of the brief: it descends from `2b50c5450c6a`'s words and weights with nothing else
  added. Tools are the table lane's, used unchanged from main (`55e3136`: signed range and the hold).
- **Dec 3, two stage sizes.** The brief asks for "the budgeted settings that gave 21.1 mHa at 7 bits"
  (`--order sens --budget 1000 --iters 500`). At 6 bits every angle's nearest-word damage is 4 times
  larger (the step doubles), so 1,000 mHa² a stage is a quarter of the 7-bit stage in grid units and
  takes about 4 times the stages (an hour on the card). Run A uses `--budget 4000`, the same stages in
  grid units; run B the literal 1,000. `--seconds` is raised to 100,000: past it `round_gpu.py` freezes
  everything still free at once, which at 6 bits would end the run in one stage.

- **Dec 3, the loaders of a 6-bit table** (loader lane, 14:21): `gen_dfthcsos_compile <words.npy> <out_dir>
  --J 6 --brot 6` (without `--brot 6` the registers are 7 qubits and the decode reads 7-bit words: a wrong
  candidate), then `gen_dfthcsos_prove <out_dir> --addresses <A> --words <words.npy>`. Signed-range 6-bit
  words have bit 4 = bit 5: the zero wire, free. Today's compiler: about 253 Toffolis a loader of 30
  outputs (225 to 231 with planted relations), so 13 × 253 = 3,289 a pass against the public's 3,225 at 7
  bits; T 2·3,289 + 4,137 + 1,650 + 335 = 12,700, Q 406, **241.6M (−1.1%) at today's compiler price**,
  222.8M at the public engine's.
- **Dec 3, landing** goes through `scripts/session/land.sh` (integrator, 14:10); never push the mirror by hand.
- **Dec 3, a word descent of my own** (`tools/six_words.py`): the table lane wrote `descent_gpu.py` the
  same afternoon from the same exact formula (not landed when I wrote mine). Mine applies the best move
  of each vector one at a time, each priced again in float64; theirs takes a batch and checks it. Both
  stay; whichever descends further is used.

## The signed range's end, and how to remove it (Dec 3)

The compiler needs each slot's wire (bit b−2 ⊕ bit b−1) to be one function of the address; the table
lane rounds with every wire 0 (the signed range, angles in [−π/2, π/2)). Its cost is at the top end: the
word +π/2 is not legal, so an angle in (π/2 − h/2, π/2] can only take the word π/2 − h, up to a whole step
away. Measured on `ctrlL` with the first-order model (nearest-word damage Σ s_bi o², mHa²;
`tools/six_gauge.py`):

| bits | signed range | best wire pattern per vector (2^J) | **remainders zeroed** | any range (not compilable) |
|---|--:|--:|--:|--:|
| 7 | 139,413 | 127,217 | **94,571** | 96,552 |
| 6 | 729,263 | 635,152 | **455,086** | 492,142 |

- The angles past the end are not pass-throughs of the whole vector (2,251 of 2,374 have over 10% of the
  vector outside the child's subtree): they are edges that take all of what is left at the parent. The
  parent's remainder (its own component and its later children's subtrees) is then under sin²(h/2) of the
  mass entering the edge.
- **Zeroing that remainder** makes the angle exactly −π/2, a legal word, and the vector is the one the
  illegal word +π/2 would have given (the edge into the parent and the parent's earlier children take the
  sign; `encode_signed` does that by itself when the parent's value is 0). Edges are taken last to first,
  so every decision sees the final values below it. Wires stay 0: the compiler takes the result as it is.
  Price: the zeroing moves the continuous table (13.03 → 58.3 mHa at 7 bits, → 226.8 at 6 bits, same
  weights) by much less than it saves (44,842 and 274,177 mHa² of nearest-word damage), and the refits of
  the staged rounding repair it like any frozen angle. `six_gauge.py prep <ckpt> <out> --bits b`, then
  `round_gpu.py` unchanged. Inbox note to the table lane, 14:22.
- Wire patterns per vector and slot (each cosine sign of a slot flipped together, the sines following)
  recover only 40% of the excess: the constraints of a vector's end angles fall in the same slots.

## Predictions and measurements

**Milestone 1, staged rounding of `ctrlL` to 6 bits, signed range** (predicted Dec 3, 14:20, before the
runs). The first-order model of the table lane (rise of error_2² = step²/12 × S) says the rounding damage
at 6 bits is 4 times the 7-bit damage, before and after repair, if the repair absorbs the same share. At 7
bits the any-range rounding paid 276 mHa² (13.03 → 21.12); the signed range costs more (nearest-word damage
139,413 against 96,552 mHa², 1.44×) and its held result is not in yet, so 7-bit signed ≈ 330 to 400 mHa².
At 6 bits: 4 × that = 1,300 to 1,600 mHa², **error_2 ≈ √(170 + 1,450) ≈ 40 mHa (34 to 50)**. That is the
brief's go/no-go line itself. What would change the plan: under 30 says the repair absorbs more at a
coarser grid (unlikely by the model); over 60 says the signed range bites harder at 6 bits (the +π/2 edge
holds a quarter of a step's worth of angles more).

| run | start | how | error_2 on the integer words | |
|---|---|---|--:|---|
| `r6s_b4000` (run A) | `ctrlL`, signed range | `round_gpu.py --bits 6 --order sens --budget 4000 --iters 500` (hold on) | **59.97 mHa** | 114 stages, 1,375 s |
| `r6z_b4000` (run A') | `ctrlL_z6`: `ctrlL` with 2,401 remainders zeroed (`six_gauge.py prep --bits 6`) | the same | **45.87 mHa** | 112 stages, 1,386 s |
| `w6z` | `r6z_b4000` | `six_words.py --flips --moves 1,2`, 40 rounds, weights refit (300 it) after each | 45.53 mHa | 197 s; −11.8 mHa² in round 1, −0.02 by round 30: flat |
| `r6z_m20` | `ctrlL_z6` | `six_round.py --min-count 20 --budget 2000 --iters 300` (stages of 20 angles at the heavy end) | 46.87 mHa | 239 stages, 1,582 s: no better than run A' |

Run A against the prediction: 59.97, above the range I gave. The prediction's error was the 7-bit yardstick,
not the scaling: the table lane's held signed-range run `r7s_hold` reached 31.6 mHa (stopped at stage 59 of
the same recipe at 7 bits, 835 mHa² of rounding against my guess of 330 to 400), and 6 bits paid
59.97² − 13.03² = 3,427 mHa², **4.1 times the 7-bit rounding: the step² scaling holds after repair.** The
curve: the hold alone took the continuous table from 13.03 to 22.95 mHa (the 2,374 angles past the end pulled
inside); stage 1 froze the 172 heaviest angles (predicted 111,701 mHa², the 0.2% floor of a stage) and the
refit left 31.96; then 35 by stage 10, 39 by stage 30 (6,000 of the heaviest angles frozen), 50 by stage 50
and 58 by stage 60, where the middle of the sensitivity range froze in stages of 600 to 2,500 angles. Flat
from stage 70 (the light half of the angles costs 2 mHa in all). So the damage is paid in the first 60
stages, and a third of it in the middle ones, not only in the heaviest angles.

Run A' (zeroed remainders): the first edge refit took the zeroed table from 226.8 back to 13.14 mHa, and the
hold then cost nothing (13.05 against run A's 22.95): the zeroing is free once refitted. The curve: 24.1
after stage 1, 25.8 at stage 10, 29.4 at 30, 32.2 at 40, 37.4 at 50, 44.3 at 60, flat from 70 at 45.9. The
rounding paid 1,934 mHa² against run A's 3,427: **the zeroing saves 44% of the 6-bit rounding.** It is still
7 times what the 7-bit any-range rounding paid (276), not 4, and above the brief's 40 mHa line; the descent
(`w6z`) decides whether it is still falling.

The descent says no: 40 rounds of every ±1 and ±2 move and every remainder flip took 45.87 to 45.53 (−31 mHa²
of 2,104), 539 moves in round 1 and 61 in round 40. A staged rounding ends at a point where no single word
helps; what is left has to come from moves of many words at once, or from the rounding itself.

**The one-body side, first measurements** (Dec 3, `tools/six_onebody.py`, the base's two-body table and its
own offsets W held fixed; the rows only):

| run | rows | staged rounding (budget 10 mHa², 200 it a stage) | then word descent | note |
|---|---|--:|--:|---|
| `ob7_pub` | 7 bits | 49.66 mHa | 31.17 after 30 rounds of single moves, still falling 8 mHa² a round | the public's own rows: 20.00 |
| `ob6_pub` | 6 bits | 125.33 | 83.12 after 30 rounds | |

My staged rounding of the rows is poor (the table lane's `onebody.py`, with the offsets free at κ = 1e-4,
reached 14.90 at 7 bits for λ_eff +0.11%, `ob_public`): with W fixed the rows have no continuous freedom
that keeps the fit exact (the exact solutions are the eigenvectors, up to sign), so a frozen row can only be
compensated at first order, pair by pair (E_jk = λ_j δ_jk + λ_k δ_kj). The offsets add 405 directions.
At 6 bits the one-body rows are a second gate as hard as the first: `ob6_wfree` runs the table lane's
stage B (offsets free) at 6 bits, then the descent.

| run | rows | method | error_1 | λ_eff |
|---|---|---|--:|--:|
| `ob6_wfree` | 6 bits | table lane's stage B, offsets free (κ = 1e-4), then 100 rounds of descent | 35.79 | 48.469 (+3.4%: E_gap left its floor, 4.173) |
| `ob7_cyc` | 7 bits | the same at 7 bits, then 4 cycles of pair descent and an offsets refit | 16.19 | 46.913 (+0.11%) |
| `ob7_sa`, `ob6_sa` | 7 / 6 | the base's offsets; a Python heat bath over the rows (2,000 sweeps), then descent | 24.64 / 66.02 | 46.8616 |
| **SA, 7 bits** | 7 | the base's offsets; **`gen_dfthcsos_six_onebody_sa`**, 2,000 sweeps (11 million moves, 72 s) from the staged rounding (48.0) | **19.667** (official) | 46.8616 |
| SA, 6 bits, 12 seeds on the Dell | 6 | the same, 20,000 sweeps (109 million moves, 9 min each) | 46.94 to 50.12 (fixed assignment) | 46.8616 |

**The annealer** (`gen/dfthcsos/six_onebody_sa.cc`, C++, about 150,000 exact moves a second on one core)
is the first tool here that beats a public table on its own terms: at the base's own offsets, the
λ-optimal ones, its 7-bit rows give error_1 19.667 mHa against the public rows' 20.000. That 0.33 mHa is
slack the refit can spend on λ_eff (`refit.py`, the table lane's). It matters for every new table of
either lane, whose one-body rows are new anyway; on the base itself new rows would mean new loaders.
A first version kept row j on eigenvalue j and reached 19.28, which the verifier scored 21.19: five rows
of nearly equal eigenvalues had moved closer to a neighbour's eigenvector and the one-to-one assignment
swapped them. Now a row may not lose its own eigenvector as its largest overlap (with that, the identity is
the verifier's assignment), and a row that starts without it may only move towards it.

At 6 bits the same search stops at 47 to 50 mHa (12 seeds): **the one-body gate is missed by 2.4 times
at the λ-optimal offsets**, and the offsets bought only 35.8 for 3.4% of λ_eff with the staged method. This
side has no capacity to add: it is always 76 rows.

## What the 6-bit rounding pays, taken apart (Dec 3, evening)

Two widths of the same recipe on the same control give two numbers: the rounding damage (error_2² on the
words minus the continuous 13.03²) is 276 mHa² at 7 bits (any range, `r7_budget_b`) and 1,934 at 6 bits
(zeroed remainders, `r6z_b4000`; nearest-word damage of the two starts within 2%). With h the step, D = a h² +
b h⁴ fits both: a = 0.086 Ha²/rad², b = 11.9 Ha²/rad⁴. At 7 bits that is 207 + 69; **at 6 bits 830 + 1,104**.

- The h² part is what a staged rounding is as a lattice method: freezing the heaviest angles first with the
  others free is Babai's nearest plane in an order that gives the heavy angles their smallest Schur
  complement, and its expected damage is Σ r_ii² h²/12 in that order. a/(S/12) = 0.18%: the repair removes
  99.8% of nearest-word damage. The public's rounding (ThemBones: 148 → 400 mHa², 251) is at the same level.
- The h⁴ part is what the refits cannot repair because a kick is not small: the residue of a repair is second
  order in the kick, and a 6-bit kick is twice a 7-bit one. It is half the 6-bit damage and a quarter of the
  7-bit. **Smaller stages do not reach it** (`r6z_m20`: stages of 20 angles where run A' froze 172, 46.87
  against 45.87), so the h⁴ part is not the size of a stage's kick but the grid itself: a 6-bit angle sits
  up to twice as far from its word after any number of refits.
- With the h⁴ part gone the control would round to √(170 + 830) = 31.6 mHa at 6 bits: still not 20. The h² part
  has to fall too, by 3.6 times for the control's 13.03, which takes a better lattice method than nearest plane
  or a table whose Schur complements are smaller (more weights per vector: `c48`; twins: `six_twin.py`).
- The word descent cannot do it: single and ±2 moves and flips took 0.7% of the damage (`w6z`).

**Other trees for the rows** (6 bits, the base's offsets, staged rounding only; `six_onebody.py --row-tree`,
a feasibility test, since a submission has one tree for all rows): Flouro's tree 254 mHa at nearest words
and 142 after the staged rounding; a star 470 / 204; a binary heap 344 / 220; a random recursive tree 295 /
188; a chain 1,161 / 1,258. The public tree is the best of these for the rows too: no lever there.

## DRY: the evidence in one place (Dec 3)

1. **The two-body curve at 6 bits** (control `ctrlL`, 13.03 mHa continuous, public shape): signed range
   59.97; zeroed remainders 45.87; then exact descent 45.53 (flat: 61 moves in its last round); smaller
   stages 46.87. The 6-bit rounding pays 1,934 mHa² against 276 at 7 bits by the same recipe (7×): more
   than the gate's whole 400 before any continuous error, so added capacity would have to cut the rounding
   itself by 5 times, which nothing measured suggests. C = 48 lowers the continuous error from 13.03 to
   12.20 only (`c48`).
2. **The one-body curve at 6 bits**: staged 142, annealed 47 to 50 at the λ-optimal offsets (the annealer
   beats the public at 7 bits, so this is the grid, not the search), 41.5 with 2.56% of λ_eff spent on the
   offsets. The rows cannot be added to, and the tree is the best available.
3. **The price if it passed**: 241.9M at today's compiler (−1.0%); 222.8M at the public engine's (−8.8%).
4. **Ideas that died, with their cost**: the per-slot wire gauge (40% of the end-of-range damage; the
   zeroing takes all of it, kept); smaller stages (no gain); single-word, ±2 and flip descent (0.7% of the
   damage); other trees for the rows (all worse); offsets as a lever for the one-body side (1.3 mHa for 2.4%
   of λ_eff). Not finished, and worth having for 7-bit tables whatever happens to 6 bits: the GPU heat bath
   (`a6z`), pair moves (`w6zp`), the 7-bit zeroed rounding (`r7z_b1000`), a slow anneal (`r7z_anneal`).

**What stays useful** (all on main): `six_gauge.py prep` (the signed range at any-range quality, used by
the table lane), `gen_dfthcsos_six_onebody_sa` (one-body rows at 19.667 mHa where the public has 20.000, at
the same offsets), `six_words.py` (exact word moves, pairs, flips, heat bath), `six_round.py`, `six_lns.py`,
`six_twin.py`.

## The co-design family, rounding side (from Dec 3, 16:31)

Integrator's decision (16:31): 6 bits DRY; this lane joins `dfthcsos` on loader-table co-design (relations
planted in the words while rounding, priced by `dfthcsos2`'s compiler at about 5 Toffolis a relation a
loader). The test of the family: the public table re-rounded with relations planted, at the same λ_eff and
gates, compiled under 3,225 a pass. Split (inbox 16:42): `dfthcsos` owns `plant_codes.py` (which codes),
`round_gpu.py --residues` (the two-body rows under them), `refit.py`, `onebody.py`, `relations.py`; this lane
owns the one-body rows under codes and the rounding refinements (`six_*`, `gen/dfthcsos/six_*`).

**Residues everywhere in my tools** (landed `b8c0323` and after): `six_rows.py` (the one-body rows for a
planted table: offsets, eigenvectors given to row positions by a linear assignment on residue-aware damage,
staged rounding and the annealer under the residues, refit.py's npz out), the annealer (a planted word moves
by ±mod), `six_onebody.Rows/Descent`, `six_words.py --residues` (single, ±2, pair and heat-bath moves step
by ±mod on a planted word; a flip is kept only if every residue survives it), `six_lns.py --residues`,
`six_round.py`'s descents between stages.

| one-body rows, base's two-body table and offsets (λ_eff 46.861619) | error_1 official |
|---|--:|
| public rows | 20.000 |
| `six_rows.py`, no codes (zeroed end of range, staged, annealer 4,000 sweeps) | **17.306** |
| the same under `pub10_z7dp`'s one-body residues (5,320 of 5,700 words, mod 2) | 33.938 |

The codes as planted cost the rows 16.6 mHa: the planter chose them for the two-body words only. First
order, the rows' nearest-word damage is 22,037 mHa² free, 67,391 under those codes, 99,470 at random:
`six_rows.py --costs-out` now writes the rows' residue costs (c1, 76 × 75 × mod) for the planter.

**The rows under the table lane's code sets** (`six_rows.py`, 4,000 annealer sweeps, base's two-body table and
offsets; error_1 official):

| codes | relations | one-body words planted | error_1 |
|---|--:|--:|--:|
| none | 0 | 0 | 17.306 |
| `pub10_z7dp` (chosen without the rows) | 50 bit-0 | 5,320 mod 2 | 33.938 |
| `obL0w6` (rows in the planter's objective, weight 6) | 50 bit-0 | 5,320 mod 2 | 33.524 |
| `oba_w6` | 90 (+40 bit-1) | 5,320 mod 4 | 95.99 |
| the public rows' own parities, all 5,700 words, **from the public rows** | (the public's) | 5,700 mod 2 | **18.135** |
| the same parities, from the eigenvectors (staged, annealed) | | 5,700 mod 2 | 36.156 |
| the same, offsets free in the staged rounding (κ 1e-4) | | 5,700 mod 2 | 28.658 at λ_eff +1.0% |
| `obL0w6`, from the public rows (2,666 words moved to their parity first) | 50 bit-0 | 5,320 mod 2 | 58.89 |

The parity pattern of the public's rows admits 18.1 mHa (under the public's 20.0) but our pipeline from the
eigenvectors finds 36.2 under it: under that many constraints the search fails before the codes do. The
public's rows are not near the eigenvectors (the table lane: worst overlap 0.29), so the start matters.

**Any range, then convert** (`six_gauge.py convert`, Dec 3 evening). An any-range table converts exactly
into a signed-range one: the same vectors (8e-16), every wire 0, parities kept. `r7_budget_b` (21.115 mHa,
any range) is therefore a compilable 21.115 table, and the zeroed signed-range rounding of the same control
with the hold (`r7z_b1000`, 23.423) is worse; the 7-bit yardstick is 21.115, and it was all along. The hold
and the zeroing solve a problem the final words do not have; rounding in any range keeps the refits free
across ±π/2. Mod-4 residues do not survive the conversion (w → −w), so bit-1 and bit-2 codes still round in
the signed range. The same holds at 6 bits, where no any-range rounding was run: the DRY verdict rests on
the one-body side (47 mHa against 20), which no gauge changes.

**Rows on the whole circle, chain moves** (Dec 3, late). The annealer now runs in any range (`six_rows.py
--any-range`: moves wrap around the circle; the rows convert back to the signed range exactly at the end)
and can flip a whole chain of bit-0 relations of one row (`--segments`: every word of the chain by ±1, so its
parities move together and every relation inside it holds; the codes move with the rows):

| rows (base's two-body table and offsets, 4,000 sweeps) | signed, codes fixed | any range | any range + chain moves |
|---|--:|--:|--:|
| no codes | 17.306 | **16.393** | — |
| `pub10_z7dp` (the public's 50 bit-0 relations) | 33.938 | — | **24.719** |
| `obL0w6` (the same with the rows in the planter's objective) | 33.524 | 26.941 | (needs `pairs`) |
| the public rows' parities, from the eigenvectors | 36.156 | 28.515 (26.005 with the public's assignment) | (no chains) |

Long runs (40,000 sweeps, 12 seeds, signed, the public parities): 32.6 to 38.4. On the two-body side the
descent cannot repair a coded staged rounding: `w7_pub10` (±2 on planted words, flips) took
`r7z_pub10` from 30.865 to 30.762; with chain moves (`six_words.py --segments`) it is queued.

**What a relation may cost** (Dec 3, evening; inbox 18:4x). A bit-0 relation saves about 5 Toffolis in one
loader, 10 in a table (both passes): 0.078% of the cost. Error budget trades at about 0.029% a mHa² of
error_2² at the public shape (`c44`: one square fewer a group is 0.63% for 22 mHa²). So a relation pays only
if it costs the two-body side under about **2.7 mHa²**. Measured on the public pattern's 50 relations
(control `ctrlL`, same recipe): static codes, signed range 8.1 a relation; replanted, signed 5.2; replanted,
any range 4.9 (`r7a_L0rp`, 26.28 against 21.115 uncoded). Post-hoc moves do not change that: on `r7z_pub10`
30 rounds with planted steps, flips and whole-chain flips: 30.865 → 30.714. Rows: long any-range anneals
(40,000 sweeps, T0 1e-6) 23.81 under `obL0w6`, 25.94 under the public rows' parities (a cooler start wins:
3e-6 gives 26.9 and 28.4). A second rounding pass on the uncoded control (continuous refit from the integer
table, round again): 21.115 → 20.979.

**Placing the vectors for the codes** (`six_place.py`, Dec 3, 19:05). Team ThemBones planted their relations
with 'rows of a group placed on addresses by an assignment' (toolchains.md §3). The vectors of a group may
sit at its 127 addresses in any order; a relation is a function of the address, so each vector can go
where the address's pattern is what its own parities want. Per group, a linear assignment on the cost of
vector b at address a (the best parities along each slot under the codes, a dynamic program), alternated
with g and h refitted by weighted majority. On `ctrlL` with `pub10_z7dp`'s 50 relations, first order (any
range): **the coded two-body damage falls from 1.120 to 1.006 times the uncoded** (1,124 of 1,143 vectors
moved; the factorization is unchanged, error_2 13.031). The rounding of the placed control under the new
codes (`r7a_place`, round_gpu --any-range --residues) is on the card.

`r7a_place` (the placed control under the placed codes, any range, codes static): **27.84 mHa**, against
26.28 for the table lane's undealt replanted run and 21.115 uncoded. The first-order ×1.006 did not
survive the rounding: 14.4 after stage 1, 17.7 at 20, 20.6 at 40, 25.2 at 60, 27.8 at 80. The codes are
cheap where the continuous table starts; they bind as the refits move the light angles, which then freeze
on legal words a step away (the table lane's reading too). In a chain every word's parity follows the first
frozen word of the chain, and the heavy words freeze first.

**Codes after rounding** (queued as `r7b_code_p2`): deal and code the ROUNDED uncoded table instead
(`six_place.py` on `r7_budget_b`: the flips its codes need cost 1,779 mHa² first-order, pre-repair), then a
second pass: a continuous refit from the dealt integer table and a coded rounding under codes that its own
words already nearly satisfy. (`six_place.py` wraps angles into [−π, π) now: the first version clipped θ = π
to the last word and counted 22,706 mHa² of damage that is not there.)

**Uncoded rounding: what has not moved it** (Dec 3, 20:xx; the number both lanes need is the uncoded 7-bit
rounding of `ctrlL` below 21.115). LNS (`six_lns.py --any-range`, 5% of the angles by regret freed, refit,
re-rounded; 6 rounds, 1,180 s) on the second-pass table: 20.979 → 20.976. Freeing 4,286 angles only takes the
continuous error to 20.36: the damage is spread, not in a few angles. Exact descents: nothing. Smaller
stages, a slow anneal: worse. A second pass: 21.115 → 20.979 (the only gain). Queued: 1,500 L-BFGS
iterations a stage instead of 500 (are the refits converged?), dealing while rounding
(`six_round.py --redeal-every 10 --codes`), codes chosen after rounding.

## The port of ThemBones' rounding, one-body side (Dec 3, 20:30 on; integrator's (a))

`tb_onebody.py`: their one-body rounding under the bit-0 coset code (`chem_cd7_obcoset.py` and what it rests on),
function for function. On the base's two-body table and its own offsets, 7 bits, ~50 s on one core:

| rows | staged | polished (their exact descent) | coset violations |
|---|--:|--:|--:|
| uncoded | 14.989 | **14.680** official | — |
| coset code on columns 15-74 (batches 3-14), rows 76-79 left out | 20.318 | **20.210** official | 0 |
| the same with rows 76-79 pinned to the base's own bits | 20.117 | 19.929 | 54 (the base's rows 76-79 do not follow this code) |

Theirs beats ours outright on the rows: 14.68 uncoded against my annealer's best 16.39, and their staged
rounding alone 14.99 against my staged 36.65. The differences that matter, by elimination: their stages
freeze the largest IMPACT first (λ² × mass × offset², the angles far from a word and heavy), on cumulative
shares of 0.5%, 1%, 2%, ...; mine froze the most sensitive first whatever their offset, with a 1% floor; and
their refit is scipy L-BFGS-B in float64 with 300 iterations a stage. Their code (one RM(1,4) coset per block
and slot, so each column keeps five free bits per block) is also far looser than the separable relations
we planted (one free parity per chain): 20.2 against 24.7 for 50 separable relations by my pipeline.

**The port and my annealer together** (Dec 3, 20:50; `six_rows.py --start-rows <tb_onebody npz> --any-range`,
4,000 sweeps from T0 1e-7):

| rows, base's two-body table and offsets | port alone | port, then the annealer |
|---|--:|--:|
| uncoded | 14.680 | **13.729** |
| coset code on columns 15-74 (the port's parities held, so the coset structure is kept) | 20.210 | **18.849** |

The one-body side of a coset-coded 7-bit table is therefore under its gate at the λ-optimal offsets with
1.15 mHa to spare (the public rows: 20.000 uncoded-equivalent). What is left is the two-body side.

**What the rows' slack is worth in λ_eff** (`refit.py`, the table lane's final refit, on the base's two-body words
with the 13.729-mHa rows, Dec 3, 21:00): the refit spends the error_1 slack and reaches λ_eff 46.86013 at
error_1 20.018 (just over the gate, no point passing every gate in 12 outer rounds), against 46.86162 with the
public rows: about 32 ppm. The base's λ_eff is held by the positive eigenvalues of h1′, which the two-body
vectors set, not by error_1. So better rows buy almost nothing in λ; their value is meeting the gate under codes.

**How many coded batches the rows carry** (port, then the annealer with the parities held; base's two-body
table and offsets, λ_eff 46.86162): batches 3-14 (60 columns) 20.210 → **18.849**; all 14 batches 1-14 (70 columns)
21.361 → **20.949**, about 1 mHa over the gate, which the offsets buy for roughly 0.05% of λ_eff (the
`ob7_cyc` trade: 2 mHa for 0.11%) or a longer search may. Bit-1 codes on the rows are not ported (their
chem_cd7_oblay.py handles bit-1 coset chains; say if the co-design needs them).

**Codes chosen after rounding** (`r7b_code_p2`, run when the card came back, Dec 3, 21:50): the uncoded any-range
rounding of `ctrlL` (`r7_budget_b`, 21.115) dealt and coded from its own words by `six_place.py` (the public
pattern's 50 bit-0 relations, separable form; first-order flip cost 1,779 mHa²), then a second pass: a
continuous refit from the dealt integer table (13.308 mHa) and a coded any-range rounding under those codes,
`r7_budget_b`'s recipe. **23.035 mHa, every relation held on all 1,143 two-body addresses** (checked against g
and h). Against the uncoded second pass (20.979, same structure) the 50 relations cost 90 mHa² of error_2², **1.8
mHa² a relation, under the 2.7 at which a relation pays**; every coded-before-rounding run was dearer (dealt
25.95, undealt 26.28, my placement 27.84: 4.9 to 8.1 a relation). The table is still over the gate because the
uncoded rounding is (20.98); the two-body port is what has to lower that, and codes chosen after its rounding
should then cost about this much.

**How many relations: the menu** (`six_menu.py`, Dec 3, 22:40; `r7_budget_b`, ctrlL's uncoded any-range
rounding, 20.98 after its second pass): bit-0 relations batch by batch (5 slots each), codes chosen after
rounding by `six_place.py` (vectors dealt within their groups, g and h fitted to the words' own parities), greedy:

| batches | relations | first order (mHa²) | batch added | its step |
|---:|---:|---:|---:|---:|
| 1 | 5 | 2 | 8 | 2 |
| 2 | 10 | 13 | 13 | 11 |
| 3 | 15 | 34 | 10 | 21 |
| 4 | 20 | 61 | 14 | 27 |
| 5 | 25 | 107 | 3 | 46 |
| 6 | 30 | 178 | 6 | 71 |
| 7 | 35 | 268 | 11 | 90 |
| 8 | 40 | 458 | 4 | 190 |
| 9 | 45 | 802 | 7 | 344 |
| 10 | 50 | 1,398 | 12 | 596 |
| 11 | 55 | 2,304 | 2 | 906 |
| 12 | 60 | 3,837 | 9 | 1,533 |
| 13 | 65 | 8,346 | 5 | 4,509 |
| 14 | 70 | 23,208 | 1 | 14,862 |

Each batch ALONE costs 2 to 18 (batch 1: 94); the singles of the public pattern's 10 sum to 42, the 10 together
cost 1,458 (greedy's 10: 1,398). So dealing absorbs a few asked bits per vector free (127 vectors a group to
place on 127 addresses), and every bit past that costs; the step doubles about every 5 relations past 35. At
the one measured conversion (first order 1,779 realized as 90 mHa² by the second pass: ×0.051) the 2.7 mHa² a
relation at which a relation pays is a step of about 265 first order a batch: **between 40 and 45 relations on
this table**, before the public pattern's 50. The conversion at 40 (`r7b_g08`) is queued to check that.
Batch 1 (columns 5-9, next to the root) and batch 5 are the dear ones; the public pattern leaves out 1, 5, 7, 11.

**The menu on value** (dfthcsos2's price, inbox 22:32: a loader is priced by r, the rank of its written bits
modulo separable functions; P(30..25) = 252, 247, 242, 237, 231, 226, then about 0 to 23, 7 to 8 a relation in
the 4|7 engine below 22; a relation is free in the 3|8 engine (r ≥ 23) only as g(bits 0-2) + h(bits 3-10), half
a product otherwise). With bit-0 relations only, a batch has at most 5 (one a slot): r goes 30 → 25, about 5
Toffolis a relation in every batch, 26 a batch. So on value the greedy is the greedy on cost, with codes in the
3|8 form (`six_menu.py --low 3`):

| relations | 3\|8 form (mHa², first order) | its step | 4\|7 form (above) |
|---:|---:|---:|---:|
| 5 | 1 | 1 | 2 |
| 10 | 10 | 9 | 13 |
| 15 | 31 | 21 | 34 |
| 20 | 64 | 33 | 61 |
| 25 | 125 | 61 | 107 |
| 30 | 214 | 89 | 178 |
| 35 | 372 | 158 | 268 |
| 40 | 618 | 246 | 458 |
| 45 | 973 | 355 | 802 |
| 50 | 1,651 | 678 | 1,398 |
| 55 | 2,327 | 676 | 2,304 |
| 60 | 4,509 | 2,182 | 3,837 |
| 70 | 28,628 | | 23,208 |

Order (3|8): 9, 13, 3, 14, 7, 11, 5, 10, 2, 12, 6, 8, 4, 1. The 3|8 form costs about a third more from 35 on
(h has 153 values and g 8, against 77 and 16), but a 4|7 relation is worth 4.5 in the 3|8 engine against 5: on
net value the two forms are even at 40 (200 − 31.5 × 1.85 against 180 − 23.4 × 1.85 Toffolis, at 1.85 Toffolis
a mHa² from the 2.7 break-even and the ×0.051 conversion). At that conversion the break-even step (5 Toffolis a
relation = 2.7 mHa² realized = 265 first order a batch) falls at **40 relations** (step 246; 45: 355). 40
relations are 200 Toffolis a pass, about 3% of the score at 0.015% a Toffoli. The conversion at 40 in the 3|8
form is `r7b_m3g08` (queued, #697). Going under r = 25 needs bit-1 relations (r → 20, 45 a batch instead of
26, the 6th and 7th worth about 0, the whole batch then in the 4|7 form), each a two-step move of a word: not
priced yet.

**The rows under the relations** (Dec 3, 23:00). The relations hold on every address a loader writes, the 76
row addresses included, and in the 3|8 form g (8 values) is shared by all of them: the rows own only h on their
10 blocks of 8. Pipeline: `six_place.py --onebody-costs <six_rows --costs-out> --deal-rows` (the rows dealt to
their addresses like a group's vectors, since the verifier pairs rows with eigenvectors itself; `row_perm` in
the codes file), then the port's staged rounding under the fixed parities (`tb_onebody.py --residues <codes>
--row-perm <codes>`: ±2 on the fixed words), then my annealer with chain moves (`six_rows.py --residues
--start-rows --any-range --segments`). Base's two-body table and offsets; codes chosen on `r7_budget_b`:

| relations (greedy, 3\|8) | row words fixed | port under the parities | + annealer | two-body first order |
|---:|---:|---:|---:|---:|
| 0 | 0 | 14.68 | 13.73 | 0 |
| 20 (batches 3, 9, 13, 14) | 2,660 | 21.28 | **19.39** | 39 |
| 30 (+ 7, 11) | 4,180 | 23.95 | 21.65 | 136 |
| 40 (+ 5, 10) | 4,940 | 27.13 | 24.05 | 423 |

Routes that lost at 40: the port's rows repaired to the parities then annealed, 38.17 (codes with the rows in
the planter's objective) and 43.47 (without); the rows undealt, 24.56. A fixed parity is a grid of twice the
step, so the rows go the way of the 6-bit rows as more words are fixed. **The refit cannot buy the excess
back**: `refit.py` on the 40-relation rows (24.05) pushed λ_eff from 46.86 to 49.67 (+6%) and still failed both
gates (moving w to lower error_1 breaks error_2). The excess has to be paid in the rows' own rounding with the
offsets free (`--kappa-round`; earlier 7.5 mHa for 1% of λ_eff), or not incurred: **at about 20 relations both
sides pass nearly free** (rows 19.39 at fixed offsets, two-body 39 first order), 100 Toffolis a pass, about 1.5%
of the score.

**The conversion at 40, and the menu priced against the base** (Dec 3, 23:50). `r7b_m3g08` (40 bit-0 relations
in the 3|8 form, batches 3, 5, 7, 9, 10, 11, 13, 14, codes chosen after rounding, `r7b_code_p2`'s recipe):
**22.825 mHa**, every relation held; 81 mHa² over the uncoded second pass (20.979), 2.0 a relation, from a first
order of 618 (×0.13). The 50 of `r7b_code_p2` cost 90.5 from 1,779 (×0.051). So the realized two-body cost
follows the NUMBER of relations (about 2 mHa² each), not the first-order sum, as the rows follow the number of
fixed words: the second pass repairs most of what the first order counts, and a fixed parity removes the odd
steps it repairs with. Priced against the base (the kit's 23:13 note; `shape_cost.py`, dfthcsos2's P(r), base
λ_eff; the base's loaders are Flouro's own plans at 3,225 a pass), against 244,297,118.60:

| table at our compiler | loaders a pass | cost | | two-body | rows |
|---|--:|--:|--:|--:|--:|
| uncoded | 3,789 | 265,705,381 | +8.76% | 20.98 | 13.73 |
| 20 bit-0 relations | 3,685 | 261,757,758 | +7.15% | (≈ 21.9) | 19.39 |
| 30 | 3,633 | 259,783,947 | +6.34% | | 21.65 |
| 40 | 3,581 | 257,810,135 | +5.53% | 22.83 | 24.05 |
| 50 | 3,529 | 255,836,324 | +4.72% | 23.04 (4\|7) | 25.84 (public pattern) |
| 70 (r = 25 everywhere) | 3,425 | 251,888,701 | +3.11% | | |

My earlier "100 and 200 Toffolis a pass, 1.5% and 3%" were savings against an uncoded table at our compiler,
not against the base: **no bit-0-only table beats the base at today's engine** (the kit). One that would (about
r = 21 in every batch) is bound by the rows first.

**The public's rows** (`2b50c5450c6a`): its 50 bit-0 relations (4|7, batches 2, 3, 4, 6, 8, 9, 10, 12, 13, 14)
hold exactly on all 1,219 addresses, rows included, and its rows carry them at 20.000. By the port and my
annealer from the eigenvectors (public assignment, each row's chains free), the same relations and parities give
**25.84**. Both sets of rows look alike (the tiny-|λ| rows roam, the error sits in the same blocks), ours is worse
everywhere (668 against 400 mHa²): a better search, not a trick. Flouro's NOTICE: "own table (69 relations,
ThemBones-lineage parent)".

**The rows' basin** (Dec 4, 00:30). Under the public's 50 relations (`pub50_rows.npz`: its g, h, its rows' parities,
its assignment), from the eigenvectors: port 28.08, annealer 25.84; 20,000 sweeps at T0 1e-6 or 3e-7: 24.49,
24.62. From the PUBLIC's rows, 4,000 sweeps: **17.79**. Swapping one |λ| class of rows between the two sets costs
42 to 200 mHa either way: neither set is eigenvectors plus small errors (40 rows sit at overlap 0.9-0.99 and
their deviations cancel jointly), so the basin decides, 6.7 mHa of it. A search over clusters of rows
(`six_rowlns.py`: k = 2-6 rows neighbouring in λ rotated jointly by σ, refit continuously against the rest,
staged back onto the grid under their parities, coordinate descent; kept if the official error_1 drops), 300
moves at σ 0.05 and 0.15: 24.4932 → 24.4876 and 24.4878. **Dead**: re-rounding a heavy cluster against fixed
rows lands at 40-73 mHa even at σ 0.05, so no move is kept but on the light rows. (Checked on the way: the
annealer's chain moves change residues by design, every relation holds on all 76 row addresses in every rows
file above.)

**The offsets bend H** (Dec 4, 01:00). On the base's own two-body table the public's rows anneal to 17.79 under
the base's offsets and to **34.82 under stage A's** (the λ-optimal offsets of `onebody.OneBody.offsets`), at
λ_eff 46.8616 against 46.8748: the offsets W move H, and its eigenvectors, toward a set of rows at no cost in λ.
Every public version (`a6f864cf6dea`, `1a517055de45`, `bc6b54db965d`, `2b50c5450c6a`: the same words) shows
error_1 20.000 because each refit spends the slack. Our rows from the eigenvectors were rounded against an H bent
toward someone else's rows. `six_offsets.py` refits W alone at fixed words (error_2 does not depend on W):
minimize λ_eff with error_1 ≤ 19.9 and E_gap on its floor held by penalties, the rows paired afresh each outer
round. Sanity: the public's raw rows from stage A's W, 87.97 → 19.90 at λ_eff 46.8621 (the base's point).

**The public's rows carried to a re-rounded table** (`runs/dfthcsos/rows/transport.sh`: offsets bent to the
rows, rows annealed under them with chain moves, alternated). On `r7b_code_p2` (ctrlL re-rounded with 50 bit-0
relations; its own stage-A λ_eff 47.8905), the public's 50 relations on the rows:

| rows | error_1 | λ_eff |
|---|--:|--:|
| public's rows, offsets bent to them (from stage A) | 26.79 | 48.866 |
| annealed under those offsets | **19.65** | 48.866 |
| offsets refit to the annealed rows, round 1 | 19.90 | 48.655 |
| rounds 2, 3, …, 8 | 19.90 | 48.559, 48.471, 48.417, 48.368, 48.327, 48.302, 48.282, **48.269** |
| control: rows from the eigenvectors (port + annealer), stage A | 23.11 | 47.891 |
| control: offsets refit to them | 21.76 (fails) | 47.974 |

So the public's rows pass on a table they were not made for, at +0.79% of λ_eff on ctrlL (still falling about
0.02 a round). **Correction (01:45)**: rows from the eigenvectors, alternated the same way (`transport.sh` from
the control's state), pass too and cheaper: 21.27 → 20.51 → 20.09 → 19.93 annealed, offsets refit each round,
λ_eff 47.974 → 48.085 → 48.171 → 48.124 → 48.060 → **48.022** at error_1 19.91 (+0.27%). The lever is the
alternation (W bent to the rows, rows annealed under the bent H), not the public's basin; far from the base the
eigenvectors are the better start. ctrlL is far from the base; the integrator's test (rows
under 20 with the public's 50 relations on a re-rounded BASE) waits for `rb50` (#721: the base refit
continuously, then rounded holding its own parities on the 50 related columns).

**The integrator's test, passed on the rows** (Dec 4, 03:50). `rb50`: the base refit continuously (`fit_gpu
--init 2b50c5450c6a`, 3,000 iterations, 13.58 mHa) and rounded in any range holding its own parities on the 50
related columns (`round_gpu --residues pub50_rows.npz`, `r7b_code_p2`'s recipe): error_2 **22.36** (our rounding
is worse than the base's own 20.0), stage-A λ_eff 47.902 (the continuous refit moved w). The public's rows carried
to it (`transport.sh`, 6 rounds, T0 1e-7 with the old repair kick): offsets bent to them 26.21 at 48.867, then
annealed and refit in turn, λ_eff 48.658, 48.559, 48.475, 48.404, 48.344, **48.290** at error_1 **19.993
official**, all 50 public relations holding on all 1,219 addresses (rows 0 of 3,800 broken, two-body 0 of
57,150). +0.81% over the table's stage A, still falling about 0.05 a round. Rows from the eigenvectors alternated
the same way stalled at 20.49 (cold anneals from an exact start make no move: `six_rows --start-rows` no longer
repairs a start that holds every relation, so `transport.sh` now anneals at T0 1e-6 by default; T0 1e-6 and 3e-6
are being compared on `r7b_code_p2`). On the base itself the public's rows cost nothing (its offsets are already
bent to them); the 0.81% is what the re-rounding's change of H costs the rows.

**What a re-rounded table's λ_eff comes back to** (Dec 4, 04:10; the integrator's 03:50 request). `rb50` has no
passing point: `refit.py` keeps its error_2 at 22.3617 through all 12 outer rounds (a property of the words).
`floors.py` splits λ_eff² = E_gap (−C0 + 2 pos + 2 excess): base E_gap on its floor, pos 0.902 → 46.8616; `rb50`
at its stage A E_gap +0.165, pos 1.597 → 47.902; with the carried rows E_gap +0.237, pos 1.195, excess 0.073 →
48.290. Most of `rb50`'s excess is its two-body weights (`fit_gpu` fits error_2 alone; the base's were refit for
λ by goodpjw2008), which a refit can undo only with error_2 slack. The port's ctrlL (`r7p_f4_sdiag`, uncoded,
19.6626) has that slack: stage A 47.892; rows by the port (uncoded 12.70) and the annealer (**11.64**); `refit.py`
to its end → **λ_eff 46.903756** with every gate held (error_1 19.994, error_2 19.99999, E_gap on its floor),
**+0.090% over the base**, +0.251% over the universal floor (pos + excess 1.4069 against the base's 0.9023).
Priced against 244,297,118.60: 265,944,296 (+8.86%) uncoded at our compiler; 244,516,784 (+0.090%) at the base's
loaders. Chain: `runs/dfthcsos/rows/finish.sh <rounded two-body npz> <name>` (stage A, port rows, annealer,
refit.py); candidate `runs/dfthcsos/rows/fin_port_refit.npz`.

**The rows freed by the address split** (Dec 4, 04:40). A relation's separable function g(part A of the address)
⊕ h(part B) costs a row a parity bit only because the 76 rows share h values: with g on the LOW bits (today's
engines: g(bits 0-3) + h(bits 4-10), or 0-2 / 3-10) the rows sit in 5 (or 10) h-blocks. With g on the TOP bits
(g(bits 7-10) + h(bits 0-6), `six_place.py --split high`) every row address (< 128) has its own h value, shared
only with the two-body addresses x + 128k. Then round the rows FIRST, uncoded, and fit the codes around them:
public's 10 batches (50 bit-0 relations), codes chosen after rounding on `r7_budget_b`, rows fixed to the uncoded
rows' own words (`c1_fixed_uncoded.npz`, every other parity priced 1 Ha²):

| split | rows | two-body first order |
|---|---|--:|
| low (today) | 1,096 parities would have to break: infeasible | 1,476 |
| **high** | **every parity kept: the rows stay at 13.73 (uncoded)** | **1,484** |
| high, rows free in the objective (weight 6, dealt) | (excess 204 mHa² first order) | 1,511 |
| low, rows free in the objective (weight 6, dealt) | (excess ~1,700) | 1,516 |

Verified: 0 of 3,800 relations broken on the rows, 0 of 57,150 on the two-body residues. Fixing the rows'
parities in ADVANCE costs the same whatever the values (the rows' own nearest parities, first-order excess 15:
still 25.86 mHa), so the order matters: rows first, codes after. Under the high split the rows carry no
constraint at any depth (any bit, any number of relations), and the two-body side alone sets how many relations a
table carries. Open: whether the loader engine prices a split on the top bits the same (inbox QUESTION, 04:20).

**Both ways of freeing the rows are closed at today's engine** (Dec 4, 05:00). (1) The swapped split is not a
free relabelling (dfthcsos2, 04:18): the 4|7 cache must be complete on the values the high part takes; bits 4-10
take 77 values below address 1219 (69 ANDs), bits 0-6 all 128 (about 120 ANDs, over the 128 qubits with the
selection and word registers); any 4 low bits other than 0-3 leave 128 high values. (2) Rows in separate banks
(row i at address 16 i) would do it at today's price, but the address layout is the verifier's:
`recover_words_from_circuits` simulates every address a with selection = a, and `split_u_vectors` takes the
first N = 76 rows as the one-body rows; a permutation of the selection qubits is only a relabelling of address
bits, which is (1); the same holds for any free (CNOT) relabelling of the address by linear forms (dfthcsos
04:20 (3)): the rows lie in {0..1023}, the span of bits 0-9, whose image under a linear map is a subspace, so
76 distinct high values for the rows mean at least 128 high values occurring, the cache dfthcsos2 says does not
fit; an affine map only translates. So the rows carry every relation, one parity bit each, and with the offsets bent to them
(`transport.sh`) they hold 50 bit-0 relations at 19.99 for +0.81% of λ_eff on `rb50`. A random chain kick for the
alternation (`six_rows --kick-chains`) is dead too: P 0.05 and 0.1 left the rows at 24.3-35.4 after the anneal
(the useful kick is the structured one, every chain back to the codes file's residues).

## Shape brief, day 1 (brief-4-shape.md, the integrator's 04:21): the 6-bit grid with the port

**The rows: FAIL** (Dec 4, 05:30). One-body rows at 6 bits on the port's ctrlL table (`port_ctrlL.npz`, 7-bit
two-body, a stand-in until the 6-bit two-body lands; its λ-optimal offsets, stage A, λ_eff 47.892): the port's
staged rounding (`tb_onebody.py --row-bits 6`) 32.90, then my annealer (`six_rows.py --bits 6 --any-range`,
4,000 sweeps) **32.22 mHa against the brief's 25**. With the offsets bent to the rows and the two alternated
(`runs/dfthcsos/rows/r6alt.sh`, `six_offsets.py --row-bits 6`): 30.38 at 48.062, then 29.66, 28.66, 28.21,
27.93, 27.76, 27.67 annealed, and 27.52 at λ_eff **48.759 (+1.8%)** after the sixth refit: a plateau near 27.5,
never 25, let alone the gate's 20. At 7 bits the same tools give 11.64 at the λ-optimal offsets. Earlier at 6
bits (base table): 37.74 by my older annealer, 41.19 by the port; five times the sweeps bought about 1 mHa. The
grid decides, not the search. By the brief's order the 6-bit half stops here. The two-body rounding
(`r6p_f4_sdiag`, ctrlL at 6 bits with the port's recipe, #786) was dropped before it started (the integrator,
04:43: five hours of the card for a branch the rows already closed); brief 4's weekend lane, if it starts,
begins at day 2 (7 bits, the capacity scan).

## DRY: the co-design family, rounding side (Dec 4, 05:10; the integrator's 05:04 decision)

Parked with the loader engine line behind it. The evidence, in one place (details in the sections above):

| what | measured |
|---|---|
| two-body cost of a relation, codes chosen after rounding | about 2 mHa² of error_2² each, whatever the first order says: 40 in 3\|8 22.825, 50 in 4\|7 23.035, against 20.979 uncoded (old rounding); the port's coded run #741 at 22.76 at 50% frozen and rising (dfthcsos) |
| rows under bit-0 relations, base table and offsets | 20: 19.39, 30: 21.65, 40: 24.05, the public's 50 from the eigenvectors 25.84 (uncoded 13.73); a fixed parity costs the same whatever its value |
| rows with the offsets bent to them (`six_offsets.py`, `transport.sh`) | the public's 50 relations at 19.99 for +0.81% of λ_eff on the base re-rounded (`rb50`), +0.27% on a ctrlL re-rounding (rows from the eigenvectors, alternated) |
| λ_eff of a re-rounded table | 46.903756 with every gate held (the port's ctrlL, uncoded, my rows, `refit.py`): +0.090% over the base |
| the relation menu against the base (shape_cost.py, P(r) of Dec 3 22:32) | 20 relations +7.15%, 40 +5.53%, 70 (r = 25 everywhere) +3.11%: no bit-0-only table beats the base at today's engine; break-even needs about r = 18, 12 relations a batch |
| the rows' parity wall | the address layout is the verifier's (rows at 0-75); g on the top bits frees the rows exactly (rows first, 0 of 3,800 broken, two-body 1,484 first order) but its cache does not fit (dfthcsos2 04:18), and no linear relabelling separates the rows without the 128-value cache (proof, 04:3x) |
| dead | 6-bit words (twice: Dec 3 and day 1 of brief 4, rows 32.2 at the λ-optimal offsets), the cluster search over rows, random chain kicks, uncoded LNS and descents after the staged rounding, the heat bath |

What stays on main for whoever reopens it: `six_menu.py` (`--low`, `--split`, `--place-args`), `six_place.py`
(`--refit-from natural`, `--deal-rows`, `--onebody-costs`, `--split`), `tb_onebody.py` (`--residues`,
`--row-perm`, `--row-bits`), `six_offsets.py` (W only, `--row-bits`, `--cand-out`), `six_rows.py` (start rows
keep their own residues, `--kick-chains`), `tb_gauge.py`, `six_gauge.py convert`, and the chains
`runs/dfthcsos/rows/{transport,finish,eigctl,chain,r6alt}.sh` (git-ignored; their commands are in this file).

**Finished tables reach the loaders wired** (Dec 4, 06:05). `runs/dfthcsos/rows/finish.sh <rounded two-body npz>
<name>` (stage A, the port's rows uncoded, the annealer, `refit.py`) now ends with dfthcsos's `gauge_table.py
--first-address 0 --metrics` (the carrier gauge, Flouro's low products on the five wires): my `six_gauge.py
convert` sets every carrier to 0 and so undid it, which cost about 54 Toffolis a loader (dfthcsos2, 05:54). On
the port's ctrlL candidate: carriers right in 0 of 75 columns before, all after, official metrics equal to 5.7e-14,
words identical to dfthcsos's re-gauged table (`port_f4_sdiag_rg.npz`). Output: `fin_<name>_rg.npz`.

## Shape brief, step 2 (7 bits, the capacity scan at B = 63): my part, λ_eff of the shapes

The split (integrator 05:04): dfthcsos the fits (100,000 L-BFGS from random, identical treatment), dfthcsos2
the loader price at our compiler, me the rows, offsets and λ_eff. Each continuous fit priced at its λ-optimal
offsets as it landed (`runs/dfthcsos/rows/stageA_fit.sh`: vectors encoded at 16 bits, `six_offsets.py` stage
A, `floors.py` split; log `runs/dfthcsos/rows/stageA_scan.log`):

| fit | vectors | error_2 (dfthcsos) | stage-A λ_eff | against the control | E_gap − floor | pos | sign excess |
|---|--:|--:|--:|--:|--:|--:|--:|
| control (9,127,45) | 1,143 | 17.153 | 47.887 | — | +0.163 | 1.588 | 0.054 |
| (24,63,20) | 1,512 | 16.779 | 47.927 | +0.08% | +0.168 | 1.592 | 0.111 |
| (28,63,17) | 1,764 | 14.856 | 47.913 | +0.05% | +0.165 | 1.592 | 0.148 |
| (18,63,23) | 1,134 | 27.877 | 47.900 | +0.03% | +0.165 | 1.595 | 0.005 |
| (18,63,26) | 1,134 | 27.001 | 47.915 | +0.06% | +0.166 | 1.593 | 0.120 |
| (18,63,24) | 1,134 | 27.954 | 47.917 | +0.06% | +0.168 | 1.587 | 0.000 |

Small groups cost no λ (at most +0.08%, all of it sign excess); a refit to the gates brings a table of this
kind to about 46.90 (the port's ctrlL). So λ is not what decided the bet: the vector count is (1,134 vectors
27-28 mHa, 1,512 16.8, 1,764 14.9, against 17.15 for the control), and the shapes with the vectors are past the
loaders' 128-qubit wall at our compiler (dfthcsos2 05:47). The floor rules out (18,63,30), (18,63,34) and
(20,63,23) whatever their fit (best −3.76%, −1.36%, −2.66% at λ = 46.786). Step 2 fails at today's engine
(dfthcsos 07:02); no table reached my rows-and-refit step. `finish.sh` (stage A, the port's rows, the annealer,
`refit.py`, `gauge_table.py`) stays ready for any rounded table of a new shape.

## DRY: brief 4, the shape bet, my part (Dec 4, 07:10; the integrator's 07:03 decision)

DRY at today's engine. My curves, both halves:

- **6-bit rows (day 1, closed the 6-bit half).** On the port's ctrlL table at its λ-optimal offsets: port 32.90,
  annealer **32.22 mHa** against the brief's 25 (7 bits, same tools: 11.64). Offsets bent to the rows and
  alternated: error_1 30.38, 29.66, 28.66, 28.21, 27.93, 27.76, 27.67, 27.52 at λ_eff 48.062 → 48.759 (+0.36% →
  +1.8%): a plateau near 27.5. Dec 3 on the base table: 37.74 (older annealer), 41.19 (the port).
- **λ_eff against the shape (step 2).** Stage A of every 100,000-iteration fit from random, within +0.08% of the
  control (47.887): (24,63,20) 47.927, (28,63,17) 47.913, (18,63,23) 47.900, (18,63,26) 47.915, (18,63,24)
  47.917 (table above). The difference is sign excess only; pos and E_gap do not move with the shape. A refit to
  the gates brings such a table to about 46.90 (+0.09% over the base, the port's ctrlL). So λ is shape-neutral and
  the bet was decided by the vector count against the loader wall (dfthcsos's fit curve, dfthcsos2's wall).
- **The floor's cut.** For a 5% gain at our compiler, (18,63,30), (18,63,34) and (20,63,23) would need λ_eff under
  the proved floor 46.786 (best −3.76%, −1.36%, −2.66% at the floor), so they were never fitted; only (18,63,23)
  and (18,63,26) could pass on λ (bars 48.81 and 47.51), and both fail on error_2 (27.9, 27.0 against 17.15).

Ready for a reopening: `finish.sh` (a rounded table of any shape to a refit, wired candidate), `stageA_fit.sh`
(the λ price of a continuous fit in 20 s), `r6alt.sh` (rows at another width with the offsets bent to them).
