# Lane notes: invsqrt2 (the integer model and the joint search)

Brief: `docs/invsqrt/brief-2-intmodel.md` (family D). Its DRY of Dec 3 12:43 was accepted:
the joint search of the arithmetic's settings has no gain to give with the record's
higher-order block; the levers are blocks. **New family from Dec 3 13:3x (the
integrator):** the hot regions of the base the `invsqrt` lane is not on, down the descent
ladder: END (133 Toffolis; its digit pairs paid twice), then NORM (85.5), then the carry
rules of DIV1 and DIV2 that, with the `invsqrt` lane's new HO block, let the 2^-36
rotation or DIV2's last row go. Built in a generator of this lane's own on `kit/replay.h`
(`gen/invsqrt/v2.cc`), never in `base.cc`; a patch that passes rung 2 with a gain goes to
the inbox and the `invsqrt` lane takes it into `base.cc`. Scoring the `invsqrt` lane's HO
tables with `hoscore.py` comes first when they ask. `docs/invsqrt/model.md` is the
model's write-up.

## The task is this lane's from Dec 3 evening

The integrator put the `invsqrt` lane in maintenance and gave this lane the task: the base
(`gen/invsqrt/base.cc` emits `19ac00a3612d` byte for byte; it is in today's submission) and
the daily public sweep (`tools/pubnew --task invsqrt`; re-base if a file with an open
license beats us). The DIV1 carry rule is to be finished (a rule that passes on every x in
the model goes into `base.cc` as a patch, built and proved, to rung 2); with that and no
other priced gain under the base, DRY, and the lane closes at the Dec 5 review.

**Sweep log**

| When (UTC) | What | Result |
|---|---|---|
| Dec 3 19:05 | `tools/pubnew --task invsqrt`: 0 new catalogue rows (manifest of 12:38); 7 notebooks run since 15:36. The four at 33.62341 / 33.62172 fetched (`tools/kfetch output ... invsqrt`) and hashed | all carry `19ac00a3612d` or its re-draw `648b715b4653` (known, not new). Nothing to re-base on. Not marked (`--mark` is shared with the other tasks' sweeps) |

## The carry rules, finished (Dec 3, evening): no gain at the record's price

The integrator's third piece. Against the record's own block (the only one that exists),
model.md sections 9 and 10:

- **DIV1**: the record's one-AND rule is the best of its 3,152-rule family, row by row
  (rows 7 to 16 keep it) and as one rule for the whole stage (it ranks first). The one
  change that lowers DIV1's own error (row 17 given an AND, +2 Toffolis) lowers the margin
  to ×0.835. Dropping the ANDs, which would save up to 29 Toffolis, fails on every split
  tried (all ten rows, 12 to 16, 7 to 11). The tracked ceiling (×1.69) needs a carry that
  knows the exact remainder.
- **MAIN's tail**: no row can drop its AND (fails, or ×0.085 = +16.5 for row −4).
- **DIV2**: its tail cannot change under the record's block (new patterns land where the
  block is unbuilt), and its last row cannot go with any free stand-in for z19.
- Tools left for whoever comes back: `div1rules.py` (search, uniform, check), `mainrules.py`
  (search with the worst error capped, check); both reproduce the record exactly first.
  Lesson recorded in their docstrings: a stage's own error is not the margin (the record's
  stage errors partly cancel at the binding inputs), so score a rule with the LP on every
  x, not by the stage's error.

## Where the lane stands (Dec 3, 19:45 UTC): DRY for END, NORM and the carry rules

| Piece | Result |
|---|---|
| END (133) | priced: 36 of it is stage 1 paid twice for want of wires; paying once needs 5 wires; tokens at 0 to 3 ANDs with no class slack to spend. No change priced |
| NORM (85.5) | read: a fused thermometer-and-shift at its floor; the undo is the forward mirrored. No change priced |
| DIV1 carry rules | the record's rule is the family's optimum at its price; nothing cheaper passes |
| MAIN tail, DIV2 tail and last row | nothing passes against the record's block |
| HO (the `invsqrt` lane, closed 13:56) | every buildable better table costs more than it returns |
| The base | `gen/invsqrt/base.cc` emits `19ac00a3612d` byte for byte; no patch |
| The sweep | Dec 3 19:05: nothing new (log above) |

What would reopen the task: a new public file that beats the base (the daily sweep), or an
idea that changes the arithmetic's structure rather than a setting, a rule or a block.

## END, priced (Dec 3, afternoon)

Read from the base's instructions and named on every x by the model
(`runs/invsqrt/end/rec.state.<i>.bin` from `gen_invsqrt_wordscan scan ... --state-at`, a
naming script per class k against MAIN's signs y3..y27, their pair XORs, Q0..Q6, the
remainder bits and the k flags). Toffolis a shot, all unconditional except one half:

| Section | Instructions | Toffolis | What it does |
|---|---|---:|---|
| re-code | 9,015 to 9,113 | 8.0 | erases Q3..Q6 (q18..q21) and rebuilds MAIN's unheld signs y3, y4, y5 onto q21, q27, q22 (MAIN's carry wires); every sign wire complemented (free) |
| k and the top bits | 9,114 to 10,544 | 12.5 | k to binary on q32, q33, q28 with every k ≥ 8 lumped as [k ≥ 8] on q20; pair XORs within groups of four signs (CX, free); the Clifford and T part |
| stage 1 | 10,545 to 10,574 | 18.0 | in each group of four signs (y4..7, y8..11, ..., y24..27; y3 alone): two wires muxed under k1 against their XOR differences (12 CCX), then swapped under k0 (6 CSWAP). Each group then shows y_(G + k mod 4) and y_(G + (k+1) mod 4) on two wires and y_G ⊕ y_(G+2), y_(G+1) ⊕ y_(G+3) on the other two |
| rotations | 10,575 to 11,641 | 64.0 | 33 rotations; each token is built on q19 or q18 by 0 to 3 ANDs under k2 and the thresholds of k (1.4 a rotation on average, q18's value reused inside q19's next token), rotated, measured away for nothing |
| stage 1 undone | 11,642 to 11,671 | 18.0 | the same 18 gates |
| re-coding undone | 11,672 to 12,119 | 12.5 | |
| | | **133.0** | |

- **Why stage 1 is paid twice.** It permutes the signs in place, and MAIN's undo needs
  each sign back on its own wire, so it has to be undone gate for gate. Paying it once
  means computing its outputs into fresh wires instead and erasing them by measurement
  (a mux t = a ⊕ k·(a ⊕ b) is erased by an HMR and Z, CZ repairs: no Toffoli). The
  rotations then need the routed values of three neighbouring groups at a time (a slot
  of weight 2^-w reads y_(w-9+k), which reaches up to two groups ahead): 6 routed wires
  and a token wire, 7 fresh wires. END has two (q18, q19; every other wire holds data
  the undo needs).
- **The wires that could be found.** At the rotation point 9 live wires are each a
  function of the others on every x, and 7 can go together (`depend.py redundant` on
  `runs/invsqrt/end/rec.state.10576.bin`): Q0..Q2, the remainder bits v0, v1, two pair
  XORs. All of them are functions through the division itself (Y·d + R = N); none is a
  short function.
- **Price of paying once: 18 Toffolis saved against 5 more wires** (5 × 46.39 = 232 at
  the plateau, or the same 18 paid elsewhere to rebuild the wires). **Not built**; no
  ledger entry, since nothing runs.
- **No slack to spend on cheaper tokens.** Per class k the record's error uses 94 to
  99.9% of the tolerance in every class k = 0 to 6, each with 0.22 word LSBs of room
  left (the LP balances them); k = 7 has 72 LSBs, k = 8 to 10 more, and the router
  already spends that on junk bits (a token that is wrong where its weight is below the
  class's 2^-(36-k)). So no token can be simplified by letting a class be wrong.
- **What is left in END**, as far as measured: the 18 + 18 for want of wires; the
  token ANDs, already at 0 to 3 each (a solver on each token's function with the
  stage-1 wires as inputs would settle whether any 2 or 3 can be 1 or 2; worth at most
  a few Toffolis); the k recode (12.5 + 12.5), which exists because NORM's flags code
  k ≥ 8 as k = 7 and END needs it apart.

## NORM, read (Dec 3, afternoon)

Named per class k on every x (`runs/invsqrt/end/norm.state.<i>.bin`, against x's bits,
n's bits and the thermometer bits z_m = [k ≥ m]). Toffolis a shot:

| Piece | Forward | Undo |
|---|---:|---:|
| the thermometer of k: a prefix-AND chain over x's bit pairs from the top, 2 ANDs a level (z1..z10 end on q23..q31) | 18 (0 to 200) | 4.5: nine pair ANDs recomputed under an outcome, ½ each (35,324 to 35,412) |
| the shift x → n = x·4^k | 14 CCX + 14 CSWAP (201 to 760) | 7 to rebuild one-hot controls from the binary flags (34,699 to 34,715) + 28 CSWAP |
| the thermometer to binary flags, the rest measured away | 0 | |
| | **46** | **39.5** |

- **The chain does part of the shift for nothing.** Its work wires carry data down as the
  levels go: after it (instruction 243) q2 already holds x_(21−2k), n's top bit, in every
  class, and the other wires hold partly shifted bits beside XOR differences of
  neighbours (~x18⊕x19, ~x16⊕x17, ...). The 14 CCX finish into positions known to be zero
  in their class, the 14 CSWAPs do the rest. A plain barrel shifter of the same job is
  6 + 14 + 18 + 20 = 58 CSWAPs a direction; the record pays 28 forward.
- **The thermometer is at its floor**: z_m is an AND of 2m literals, and a prefix-AND
  chain over 10 levels needs 2 ANDs a level after the first.
- **What NORM must deliver is all of n, exactly**: an error of one unit in n is a
  relative error of 2^-21 to 2^-23 in 1/√n against a tolerance of 2^-24, in every class.
  So no low bit of n can be left approximate, and the shift cannot be cut short for
  small x.
- **The undo is the forward mirrored with its controls rebuilt** (the thermometer is gone
  by then; the 7 rebuild one-hot controls from the binary flags), so the two directions
  cost the same apart from those 7 and the thermometer's cheap erasure.
- **Verdict: no change found to price.** Like END, NORM is a fused design at its wire
  budget. The one structural lever I see is the k-flag coding: NORM leaves k ≥ 8 coded
  as k = 7 (k0 = k1 = k2 = 1) and folds [k ≥ 8] into DIV2's dividend, and END spends
  about 5 ANDs each way to separate it again. Keeping [k ≥ 8] on a wire of its own would
  save those 10 and cost a wire (46): no.

## Tools, and the numbers for an HO block (written as a handover, Dec 3 13:00)

With `P=.venv/bin/python -I`, `B=build/clang-release`, `S=runs/invsqrt/wordscan/19ac00a3612d`,
`T=runs/invsqrt/model/ho_19ac00a3612d.npy`. `runs/` is not in git: the first two lines
below remake everything the others read (2 s).

    $B/gen_invsqrt_wordscan scan data/public/invsqrt/19ac00a3612d.kmb $S --state-at 1802,3939,5618,6453,9014
    $B/gen_invsqrt_pubscan data/public/invsqrt/19ac00a3612d.kmb runs/invsqrt/pubscan/19ac00a3612d --steps 32 \
      && $P docs/invsqrt/tools/hotable.py runs/invsqrt/pubscan/19ac00a3612d $T

### Which tool answers which question

| Question | Tool |
|---|---|
| What does every stage hold for this x? | `$B/gen_invsqrt_imodel model --x <x> --ho data/public/invsqrt/19ac00a3612d.kmb`: k, Q, δ, DIV1's signs, DIV2's dividend and signs, P, C, N_reg, MAIN's signs, the word, as name=value lines (`gen/invsqrt/imodel.h`, header only, for a generator's `model --x`) |
| The same on every x, or with a stage changed | `docs/invsqrt/tools/imodel.py`: `record_word(x, table)` is the record (4 s for every x); `variant_word`, `record_word(exact=...)`, `n_reg`, `main_div(tail=, top=)`, `ho_pairs`, `ho_ideal` are the knobs; `tracked.py` has DIV1 and DIV2 with their truncation as a setting and the best possible carry |
| Does a circuit still hold the model's stage values and word? | `$P docs/invsqrt/tools/modelcheck.py stages\|word $S $T` on a scan of that circuit (a patched circuit keeps the base's instruction numbers only up to its first patch: scan the cuts that still exist), or `$B/gen_invsqrt_imodel check` |
| Which wire bit does each rotation see, for every x; what is on the wires after instruction i? | `$B/gen_invsqrt_wordscan scan <kmb> <prefix> --state-at i,j,...` (0.9 s) |
| What is the margin of these bits with these angles, by the verifier's own integers? | `$B/gen_invsqrt_wordscan margin <prefix> [--angles f] [--drop j,...]` |
| What are the best angles for a circuit's word, and its margin? | `$P docs/invsqrt/tools/anglelp.py solve <prefix> [--drop j,...] --out f` (5 to 9 s); `wordlib.solve_angles(Word.from_model(scan, W))` for a model word; `Word.add_feature` for an extra rotation |
| How do I put angles into a circuit, or take a rotation out? | `$B/gen_invsqrt_variant_angles emit <out.kmb> --angles f --drop j,...` on the base, or on a circuit of ours with `--base <kmb> --base-sha256 <hex>`. Rotation j is in file order (as `wordscan` numbers them): the 2^-36 rotation is j = 16, instruction 10,960 of the base |
| What is the record's higher-order block as a function? | `hotable.py` (above): C for all 2^19 patterns of DIV2's signs, by running instructions 5,619 to 6,453 |
| How good is a higher-order table, and what would it unlock? | `$P docs/invsqrt/tools/hoscore.py $S <C.npy> [--offsets a,b,..] [--quick]`; `--patterns out.npy $T` writes the patterns that occur. About 5 GB and 2 minutes for a table: `./q -n 2 -m 6`, one at a time |
| What does each forward row cost, and its undo? | `$P docs/invsqrt/tools/rowprice.py runs/invsqrt/pubscan/19ac00a3612d` (by repayment; model.md section 5). Your mirror-point cuts are the better figure for HO's undo (84.63 against my 86.63) |
| Which of MAIN's signs need not be held? | `$P docs/invsqrt/tools/earlydigits.py $T out.tsv`: y3..y7 are each a function of (Q0..Q6, y8) on every x ≥ 16, 191 of 256 patterns occur; the truth tables with their free entries go to `out.tsv` (y6 is q34, y7 is q35, y8 is q30) |

Every model job keeps 60 or more arrays over all x: say `-m 6` to the queue and run one
at a time (four at once at the default 2 GB took the machine down to its last memory on
Dec 3).

### The numbers to design a higher-order block against

- **The interface.** N_reg = 2P + C(z) on the 20 wires q24, q29, q25, q31, q0..q14, q26
  (positions 0 to 19, two's complement), where P = −2^18·z1 + Σ_(j=2..19) (1 − z_j)·2^(19−j)
  is DIV2's quotient: before the block the wires q14..q0, q31, q25, q29 hold 1 − z2 .. 1 − z19
  and q26 holds z1. A table is C over the 2^19 patterns, z_j at bit j − 1.
- **What C should be**: P²/2^25 + P³/2^51, in [−2, 2,041]. In signed digits the square is
  2,048 − Σ_(i<j) (z_i ⊕ z_j)·2^(13−i−j): 36 pairs have i + j ≤ 13 (one N-LSB or more),
  and **all six pairs of weight one are needed** (`pairs:12:c` fails at every offset).
  The cube is at most ±8: the rounded cube of the top 4 to 6 signed digits is enough;
  3 digits is not (×0.31).
- **Freedom.** Only 447,324 of the 524,288 patterns occur (`hoscore.py --patterns`); the
  rest are free. A constant can be added to C (the scores scan −2..+1). **N_reg is full
  at the top**: the record reaches 524,286 of 524,287 at the inputs x = 4^j, so the
  table must not exceed the record's value by 2 there (`imodel.n_reg` clips; a circuit
  does not).
- **What is in the table and what is not.** `hotable.py`'s range ends with the margin
  pair's `CX q26 q24` (6,453), so the record's table includes it. `CX q30 q24; HMR q30`
  at 6,448 (the flag k = 9 parked on N's lowest wire) is inside the range too, but the
  table is made with q30 = 0 and the model applies the flag after the lookup: a new
  block has to keep that fold or park the flag elsewhere.
- **Scores** (every other stage the record's, angles re-solved on every x, best offset;
  the charge is the rotations' Toffoli-equivalents, 235.84 for the record):

  | Table | C − ideal | × margin (charge) | 2^-36 rotation dropped | DIV2 with 17 rows (10 Toffolis) |
  |---|---|---|---|---|
  | the record's block | [−4.55, +4.31], rms 0.92 | 1.000; 1.033 at offset −1 | fails by 39.0M units | not defined off its patterns |
  > **Rows `pairs:13:c` cannot be built** (Dec 3 13:52, the `invsqrt` lane, confirmed by `hoscore.py`'s new
  > injectivity check: 73 shared N_reg values on reachable patterns). They are bounds, not targets.

  | `pairs:13:3` (not injective) | [−4.99, +6.12], 0.91 | 0.310 (+7.80) | fails | fails |
  | `pairs:13:4` (not injective) | [−3.60, +4.13], 0.83 | **1.586** (−3.07) | fails by 6.0M | fails |
  | `pairs:13:5` (not injective) | [−2.99, +4.12], 0.80 | **1.752** (−3.74) | 0.098 (+7.70) | fails by 7.3M |
  | `pairs:13:6` (not injective) | [−2.87, +3.87], 0.84 | 1.316 (−1.83) | fails by 4.4M | 0.051 (+19.82) |
  | `pairs:14:4` | [−3.07, +2.99], 0.57 | 2.065 (−4.83) | 0.409 (−1.57) | 0.420 (−4.22 net) |
  | `pairs:14:6` | [−2.17, +2.42], 0.54 | 2.267 (−5.45) | 0.725 (**−5.27**) | 0.841 (**−8.84** net) |
  | `pairs:15:6` | [−1.58, +1.73], 0.45 | 2.660 (−6.52) | 1.039 (**−7.59**) | 1.240 (**−11.43** net) |
  | `ideal` | ±0.5 | 3.021 (−7.37) | 1.355 (**−9.31**) | 1.478 (**−12.60** net) |

  The two removals never pass together. The cube's digit count is not monotone (5 beats
  6 at S = 13): score the table you mean to build, do not interpolate.
- **Exchange rates.** A doubling of the margin is 4.62 Toffoli-equivalents at 33
  rotations; a rotation is 7.15; the block today is 57 forward and 84.6 back. So a new
  block of the same price that sums the 36 pairs exactly is worth 3 to 4 by itself, and
  one that also holds the six or seven half-weight pairs (S = 14) is worth 5 to 9 with
  what it unlocks, less what those pairs cost.
- **After a new block is in**: scan the new circuit (`wordscan scan`), solve its angles
  (`anglelp.py solve`, with `--drop 16` to try it without the 2^-36 rotation), check with
  `wordscan margin --angles`, then `variant_angles --base <ours> --base-sha256 <hex>
  --angles f [--drop 16]` and `./ev run`. The path was run end to end on the base: margin
  to the unit at rung 2 (ledger `20261203-123314-21e3`).

### The carry-rule search I had in mind for DIV1, and what it is worth

- **What is there.** Rows 7 to 16 of the root (model.md 3.2) cut the operand at 2^-5 and
  take one carry from one AND: carry = digit(−7) if s_j = s_6, else digit(−6). The AND
  gadgets are single Toffolis onto q22 at base instructions 2,703, 2,885, 3,052, 3,204,
  3,341, 3,464, 3,576, 3,670, 3,751, 3,819 (each erased by a measurement before the next
  row; each recomputed once in DIV1's undo). Row 6 takes s_6 on a window that stops at
  2^-3, and row 17 takes digit(−6) with no AND.
- **The ceiling** (`tracked.py`, the pair-sum HO `pairs:13:4`, **which cannot be built**: see model.md section 9 for the same against the record's block): with the best possible
  carry in every truncated row DIV1 gives ×2.163 against ×1.586 with the record's rules:
  **×1.36, 2.1 Toffoli-equivalents**. Of that, ×1.19 (1.1) comes from rows 6 and 17 alone
  (the record's rule kept in rows 7 to 16: ×1.880), and ×1.15 from rows 7 to 16. DIV2's
  tail rules have ×1.07 more (0.5), and both stages together ×1.69 (3.5). What makes it
  worth more than its own 2 to 3.5: with the pair-sum HO and both stages tracked, the
  2^-36 rotation can go (−8.39 in all) or DIV2's last row (−10.18), neither of which
  passes with the record's rules.
- **The search.** For one row at a time, from row 7, the others as they are: candidates
  are the one-AND functions a ⊕ (b ∧ c) with a, b, c XORs of (s_j, s_6, s_(j−1),
  digit(−6), digit(−7), digit(−8)) and a constant; score each by the LP margin on every x
  (5 to 9 s), after a cheap filter: track the exact remainder beside the register
  (`tracked.div1_tracked` shows how) and drop a candidate that leaves the register more
  than one unit from it on any x. **Score by the worst case, never by agreement with the
  tracked carry**: tables fitted by majority came out at ×1.10 where the record's own
  rule gives ×1.88, and with more inputs they failed outright.
- **What I would look at first**: rows 6 and 17, because they hold more than half the
  ceiling and are two rows, not ten. Row 6 on the full window (the wires at −4 and −5
  joining one row early, about 4.5 Toffolis) and row 17 by the rows' general rule (one
  AND, 2 Toffolis) were queued separately when the memory ran out: **not measured**, so
  which of the two carries the ×1.19 is open. The script's logic is `div1_var` as
  described in model.md section 8; it is 60 lines on `imodel.div1`.
- **What is closed there**: the root on 4 fractional wires with the record's rule fails
  (−4.2e9 units); with tracked carries it passes (×1.88 with `pairs:13:4`), as it does
  on 3 with the ideal HO. A rule's AND costs what a register position costs (2 against
  2.25 a row), so a narrower root pays only with a rule of the same size that is better.

How to redo any number here, with `P=.venv/bin/python -I` and `B=build/clang-release`:

```
$B/gen_invsqrt_wordscan scan data/public/invsqrt/19ac00a3612d.kmb runs/invsqrt/wordscan/19ac00a3612d \
    --state-at 1802,3939,5618,6453,9014           # 0.9 s, 16 threads; the model's stage cuts
$B/gen_invsqrt_wordscan margin runs/invsqrt/wordscan/19ac00a3612d [--angles f] [--drop j,...]
$P docs/invsqrt/tools/anglelp.py show  runs/invsqrt/wordscan/19ac00a3612d
$P docs/invsqrt/tools/anglelp.py solve runs/invsqrt/wordscan/19ac00a3612d [--drop j,...] [--out f]
$B/gen_invsqrt_pubscan data/public/invsqrt/19ac00a3612d.kmb runs/invsqrt/pubscan/19ac00a3612d --steps 32
$P docs/invsqrt/tools/hotable.py runs/invsqrt/pubscan/19ac00a3612d runs/invsqrt/model/ho_19ac00a3612d.npy
$P docs/invsqrt/tools/modelcheck.py word|stages runs/invsqrt/wordscan/19ac00a3612d runs/invsqrt/model/ho_19ac00a3612d.npy
```

## Status

| | What | Predicted | Measured | Ledger |
|---|---|---|---|---|
| M1 | the word scan on `19ac00a3612d` | margin 58,803,256 units, cost 60,127.34 | margin 58,803,256 units; cost 60,127.337140948825, equal to rung 1 in every digit; 0 of 3,133,452 x where the phase rebuilt from the bits differs from the simulator's | `20261203-104641-42a1` |
| M2 | the LP on the record's own bits | LP margin / file margin 1.00 | 58,803,292 / 58,803,256 = 1.0000006 (exact check with our angles: 58,803,292) | none: no circuit of ours to run |
| M3 | the model at 39 qubits (`c639a045edc8`) | 0 mismatches | not done: skipped for M4 (see Decisions) | |
| M4 | the model at 36 qubits | 0 mismatches of 3,133,452 | **0 of 3,133,437 for x ≥ 16**; 12 of the 15 inputs x ≤ 15 differ in low word bits (not modelled). Every stage value equals the wires on every x. Margin from the model's word and the file's angles: 58,803,256 units | `20261203-113722-8316` |
| M5 | the price table and the one-step table | one step passes and saves ≥ 15 Toffoli-eq; the 15-fed-bit step passes (chance 0.4) | **no step passes with the record's higher-order block**: the brief's kill criterion is met. The 23-wire field passes only with carries that need the tail's whole history. model.md sections 5, 6 | |
| M6 | the joint search | best at 36 qubits ≤ 59,530 (−1%) | not reached by settings: the best pairs are a better HO table with the 2^-36 rotation (−5.3 to −9.3 Toffoli-eq) or with DIV2's last row (−8.8 to −12.6), each less than the table costs at the block's own price. model.md section 7 | |
| M7 | the best variant built | under 60,127.78 | nothing to build: no variant with a predicted gain exists without a new HO block, which is the `invsqrt` lane's next piece; `hoscore.py` scores its designs | |

## M1: the word scan (Dec 3)

`gen/invsqrt/wordscan.cc` (`gen_invsqrt_wordscan`). `scan` steps every x through the
circuit one instruction at a time, in the verifier's order and on the verifier's outcome
stream, and records for each priced rotation the bit of its wire when it fires; what is
left of the simulator's phase after the rotations are taken off is the Clifford + T part
(`rest`, always a multiple of 1/8 turn). `margin` rebuilds every phase from the bits and
any set of angles in 128-bit integers and runs the verifier's check. Files and formats
are in the header of `wordscan.cc`; `docs/invsqrt/tools/wordlib.py` reads them.

What it showed on the record:

- **The scan is the verifier's run.** Same Toffoli mean (1,433.2372281432745), same cost,
  same margin as `vqk verify --shots-per-x 1`; the phase rebuilt from 33 bits, the rest
  and the file's angles equals the simulator's phase on every x.
- **The word does not depend on the outcomes**: `word.bin` and the wires at instruction
  6,650 are byte-identical under a second salt; the state at 6,650 equals
  `gen_invsqrt_statescan`'s.
- **Two different worst points.** The smallest margin (58,803,256 units, what prices the
  rotations) is at **x = 1,395**; the worst error over tolerance (0.998823) is at x = 484,
  whose margin is 58,803,288. The brief and headroom.md 1.4 name x = 484 for both.
  34 x have margins from 58,803,256 to 58,803,323, then the next is 59,031,894: a vertex
  of the LP (33 angles and the margin make 34 unknowns).
- **The word is 1/8 − 1/√x.** Every rotation angle is negative (−2^-4 to −2^-36, one per
  weight) and `rest` is exactly 1/8 turn for every x ≥ 64 (for x ≤ 63 it carries the
  weights 2^-1 to 2^-3: 0, 6, 5, 4, ... eighths). So phase = rest − W with
  W ≈ 1/8 − 1/√x: the bit of weight 2^-4 is 1 for every x ≥ 256, 2^-5 for x ≥ 1,024,
  2^-6 for x ≥ 4,096 (99.993%, 99.973% and 99.892% of all x).
- So the angles of the top weights act as a **constant phase that costs nothing**: the
  file's 2^-4 angle is off its power of two by −9,995,636,480 units (37 word LSBs), 2^-5
  by +5,839,797,632, 2^-6 by +3,105,503,840. The LP is degenerate along those
  directions; `anglelp.py solve --constant` gains nothing (58,803,292).

## M2: the LP (Dec 3)

`docs/invsqrt/tools/anglelp.py solve`, `wordlib.solve_angles`: maximize m subject to
|e0(x) + Σ_j bit_j(x)·d_j| ≤ tol(x) − m for every x, with e0 the error at power-of-two
angles (exact integers, units of 2^-64 turn) and d_j the deviation of angle j. Cutting
planes: the 4,000 tightest x on each side, solve (HiGHS through scipy), add what the new
angles violate, until none. On the record it stops after one round (8,000 constraints,
1.0 s). The result is written as 128-bit angles and checked exactly by
`wordscan margin --angles`.

- **The record's angles are the LP optimum of its own bits**: ours 58,803,292 units, the
  file's 58,803,256 (36 units, 6e-7, the file's rounding). For the weights 2^-12 to
  2^-36 our deviations equal the file's to within 5 units; the top weights differ along
  the degenerate directions. Plain powers of two fail on 154 x.
- **The first one-step result, for M5**: the record's word without its last bit (the
  2^-36 rotation dropped, angles re-solved) has **no feasible angles**: LP value
  −38,987,482 units (−2.1e-12 turn), 88 x fail at the LP's optimum. Without the last two
  bits: −288,110,492. So "window 35" is not a truncation of this word; headroom.md 2.2's
  216.91 is for an ideally *rounded* 35-bit word, which needs a change in the
  arithmetic (a rounding term, or one of M6's feature bits), priced in M5.

## M4: the model at 36 qubits (Dec 3)

`docs/invsqrt/model.md` is the write-up: the chain, every row's window, operand cut and
carry rule, the wires, the cuts, the checks. `docs/invsqrt/tools/imodel.py` is the model
(numpy, every x in 4.2 s), `hotable.py` makes the higher-order block's table from the
record's own instructions, `modelcheck.py word|stages|export` checks it against a scan.

`gen/invsqrt/imodel.h` is the same model in C++, header only, one x at a time, for the
generator lane: `gen_invsqrt_imodel model --x <x> --ho <record.kmb>` prints every stage
value as name=value lines; `check <record.kmb> <scan-prefix>` compares the word on every x
in 1.6 s (12 mismatches, all x ≤ 15; 0 for x ≥ 16); `word` writes the model's word in the
scan's format (byte-identical to the scan's with x ≤ 15 taken from it).

How it was decoded, for whoever does the next file:

1. `chains` of Toffolis linked by their carry wire are adder rows. Each was checked on
   every x as a plain binary add between the wires before and after it
   (`wordscan --state-at`): window' = window + operand + carry-in. All 17 rows of DIV1,
   18 of DIV2 and 26 of MAIN pass. That gives each row's window, operand wires and
   carry-in wire without reading the X/CX framing around it.
2. Each operand and carry-in wire was then named by comparing its column over all x with
   the model's own signs so far, and each small AND gadget by its truth table over the
   wires it reads. A stage was accepted when its signs matched the wires on every x.
3. The dividend of MAIN (2^27 + N_reg) was found from the remainder after its first
   regular row: the multiple of d·2^14 between the two is constant only for 2^13.
4. The router was read from the data: per class k, each rotation's bit column against
   the model's signs.

What it corrected in the maps:

- **MAIN has 26 rows, not 22**: 19 exact (two folded into constants, three signed by
  logic on the divisor's wires) and 7 tail rows (public.md and headroom.md count 5: the
  last two are 3 and 1 Toffolis). 26 rows give the 26 significant bits of the word.
- **The 24-wire field is a 20-bit N_reg plus 4 wires of sign extension**, not 8 remainder
  wires and 16 fed bits (headroom.md 1.2). "One fed dividend bit fewer" (family C) means
  N_reg at 19 bits: HO's output one bit shorter.
- **DIV2 has 18 rows** (9 exact, 9 tail), DIV1 17 rows of which the first 5 are the exact
  root.
- Two exponent flags ride on data wires during the divisions ([k ≥ 8] on DIV2's lowest
  dividend bit, [k = 9] on N's lowest bit). The three idle exponent wires are q28, q32,
  q33.
- x = 1, 2, 3 are not normalized to x·4^10; they run the chain from other (Q, δ).
- The record's 4-lane router fills the low k bits of the word with copies of low signs.

**First finding.** HO's rounding error is [−4.55, +4.31] LSBs of N (σ 0.91), up to
2^-24.8 of the phase against a tolerance of 2^-24. With the correctly rounded integer in
its place (`imodel.ho_ideal(0)`) the LP margin is 164,134,671 units, 2.79 times the
record's, worth 6.84 Toffoli-equivalents of rotation charge by itself.

## M5: prices and one-step sensitivity (Dec 3)

`docs/invsqrt/model.md` sections 5 and 6 have the tables. Tools: `rowprice.py` (each
forward row and its undo, by repayment), `imodel.variant_word` and
`imodel.record_word(exact=...)` (the variants), `wordlib.solve_angles` on
`Word.from_model` (the LP on a model word, with `add_feature` for extra rotations),
`earlydigits.py`. Every experiment below is one call of those on every x; the LP takes 5
to 9 s, so a variant with its offsets scanned is under a minute. They ran through `./q -n 2`.

What M5 found, in the order it matters:

1. **The record is locally tight, as the brief's kill criterion feared**: no single step
   that removes something passes with the record's higher-order block. Window 35 fails
   (truncated, or with a 25-digit word, with any HO); the root one row shallower fails by
   50 tolerances; DIV2 one row shorter and the 23-wire field fail narrowly.
2. **The higher-order block is the lever.** It spends up to 4.5 of the 8 N-LSBs of
   tolerance (model.md 3.4). With an ideally rounded C: margin ×3.02; **the 2^-36
   rotation can be dropped** (32 rotations, margin ×1.355, −9.31 Toffoli-equivalents); or
   **DIV2's last row can go** (−10 Toffolis, margin ×1.478).
3. **Family C's question (the 23-wire field) has an answer: yes, but not with simple
   carries.** N one bit shorter (19 bits, 18 exact rows, 8 tail rows, the same 26 digits
   and 33 rotations) passes on every x with margin ×0.782 (+1.64 of rotation charge)
   when each tail row's carry tracks the truncated fraction exactly. With the record's
   rules moved up one row it fails (LP −4.8e8 units), with the ideal HO too (−1.8e8). The
   tracked carry equals the record's rule for rows −1 to −3; from row −4 it depends on
   the tail's history (6 inputs at row −4: three signs and Q0..Q2; two more per row).
   Four-input tables fitted to it miss by −7.0e7 units, and tables over six earlier signs
   and six divisor bits (exact for rows −1 to −7, 17% wrong in row −8) still fail. One
   wrong carry costs up to one word LSB (twice what it costs in the record's register)
   against a tolerance of 2 to 4 LSBs. **So this road needs the tail's whole history in
   every row: closed** short of a solver finding the 14-input carry in a few ANDs.
4. **The other road to 23 wires is confirmed and widened**: y3..y7 of MAIN are each a
   function of the seven divisor wires and y8 on every x ≥ 16 (191 of 256 patterns occur;
   `earlydigits.py`, tables in `runs/invsqrt/model/earlydigits.tsv`). The record holds
   y6 and y7 on wires (q34, q35) and rebuilds y3, y4, y5. That route needs no change of
   the arithmetic: same word, same margin.
5. Features do not pay: a rotation on a remainder wire gives ×1.18, both ×1.65, the seven
   divisor wires ×1.08; each rotation costs 7.15 and a doubling returns 4.62.
6. A constant on N: N_reg − 1 gives ×1.033 (−0.21 Toffoli-equivalents). Not worth an
   instruction.
7. **Better higher-order tables, priced against what they unlock** (model.md section 7):
   an exact pair sum to S = 13 gives ×1.32, S = 14 ×2.27, S = 15 ×2.66, the ideal ×3.02.
   S = 14 lets the 2^-36 rotation go (−5.27) or DIV2's last row (−8.84); S = 15: −7.59 or
   −11.43; never both. Against 6 to 13 more pair bits (15 to 33 Toffolis at the block's
   own price) nothing is gained by a setting. A cheaper table is a synthesis question.

8. **Scoring a new higher-order block** (`hoscore.py`, for the `invsqrt` lane's HO
   redesign; their notes of 12:30 name HO's undo as the one block paying over the
   optimum, 84.6 for a block of 57). A design is a table C(z) over the 2^19 patterns of
   DIV2's signs; `hoscore.py <scan> <table.npy>` gives its rounding error, the LP margin
   on every x with the offset scanned, and what it unlocks (the 2^-36 rotation, DIV2's
   last row). `--patterns` writes the 447,324 patterns that occur: a block need only be
   right there. Built-in tables: `ideal`, `pairs:S:c`.
9. **(Struck Dec 3 13:52: pairs to 13 is not injective, so not a block at all.)** ~~The record's block is not the best function of its size.~~ The plain rule "sum every
   pair i + j ≤ 13 exactly, add the rounded cube of the top c digits, floor" gives ×1.32
   (c = 6) and **×1.59 (c = 4)** against the record's ×1.00 (×1.03 at its best offset).
   Against that rule the record's table differs by −4 to +3 (rms 1.2): it takes the pair
   (6,8) at twice its weight, three pairs of i + j = 14 at theirs, and approximates the
   rest in ANDs. A redesign that sums the 36 pairs exactly gets 1.8 to 3.1
   Toffoli-equivalents of margin with whatever it saves in the undo.

10. **The LP reaches the verifier unchanged** (the plumbing of every later variant).
    `gen/invsqrt/variant_angles.cc` (`gen_invsqrt_variant_angles emit <out> --angles f
    --drop j,..`) replays the base on `kit/replay.h` and replaces only its 33 rotations;
    with no argument its output is the base byte for byte. With our own LP angles:
    predicted margin 58,803,292 units and worst error 0.991935 at x = 22,743; measured the
    same to the unit at rung 2 on three salts, ledger `20261203-123314-21e3` (cost
    60,127.82: the base's Toffolis on another draw; the angles are worth 0.0002).

11. **Carry rules are where DIV1 and DIV2 lose their precision** (model.md section 8,
    `tracked.py`). With the best possible carry in every truncated row and the pair-sum
    HO: both stages tracked give ×2.68 (the record's rules ×1.59); the 2^-36 rotation
    can then go (×1.18 at 32 rotations, −8.39) or DIV2's last row (−10.18). With perfect
    carries the root's remainder needs 3 fractional wires, not 5, and DIV2 no wire under
    its dividend. A ceiling: the tracked carry needs the truncated rows' whole history,
    and an AND in a rule costs what a register position costs (2 against 2.25 a row).
12. **A register artefact to know about**: N_reg is full at the inputs x = 4^j (524,286
    of 524,287, where the root's tail is exactly −4). A variant table or offset that adds
    2 there wraps and fails by tolerances; several early "fails" of mine were this. The
    variants now clip N at its register's ends (`imodel.n_reg`); a real table has to be
    written so that it does not overflow there.

13. **The root on 4 fractional wires with the record's rule fails** (−4.2e9 units, pair-sum
    HO); with tracked carries it passes at ×1.88. DIV2's wire at −1 can join two or four
    rows later at a small loss under tracked carries (×1.69, ×1.66 against ×1.70).

**A mistake to record (Dec 3, about 12:40).** I had four model jobs in the queue at once,
each declared at the default 2 GB. A job that keeps several sign dictionaries for every
x (18 + 19 + 27 arrays of 25 MB, several variants alive) holds about 5 GB. The machine
(21 GB, three other lanes working) ran critically low on memory and the harness stopped
my four jobs: the root-width run, the DIV2 runs, the two row tweaks. Nothing was lost
but those results (listed as not measured in model.md section 8), and I did not restart
them. The rule: a model job says `./q -n 2 -m 6`, one at a time, and an experiment
script frees a variant's arrays before the next.

Ideas that died here, so nobody tries them blind:

- **Fitting a small carry table by majority vote to the tracked carry** (DIV1 rows 7 to
  16, four inputs): ×1.10 against ×1.88 for the record's own rule on the same inputs. As
  with MAIN's tail: the worst x decides, and the record's authors chose their rule for
  it.

- **My own `mcsynth.py`**: the `invsqrt` lane had landed a tool of that name for the same
  job hours earlier; mine overwrote theirs on main for a few minutes (b74bbba, restored
  byte for byte in 0400724). The rule it leaves: after a rebase, list `docs/invsqrt/tools/`
  and `gen/invsqrt/` before naming a new file, and read the other lane's notes before
  starting a tool. Their result stands: y6 (q34) from the divisor and y8 needs at least 3
  ANDs; 3 to 6 unresolved.

- **Fitting carry rules by majority vote to the nearest-remainder carry** (a tool,
  `tailfit.py`, written and deleted): the worst case decides, not the average, and a
  tie-break that leaves the register on the wrong side of the exact remainder for one
  sign ruins every later row. The record's convention is: after a tail row the register
  is the exact remainder rounded, never below it by more than a half; rows −1 to −3 of
  its rules are that state machine exactly.
- **Swapping one stage for its exact form without re-centring**: every variant needs the
  offset scanned, and the record's HO table cannot be fed another DIV2's signs (its
  block is defined on its own 447,324 patterns only).
- **A 25-digit word in a 35-bit window with the router's junk left out**: classes k = 7
  and 8 have no always-one rotation bit, so nothing absorbs their half-LSB offset; the
  junk copies are what centres them in the record.

## Where the lane stands (Dec 3, 12:45): DRY for settings

The brief's hypothesis 2 ("the record's settings are a local point, not the optimum: −1%
to −3% by a joint search") is **not borne out**. On the exact model, on every x:

| | |
|---|---|
| Steps that remove a row, a rotation or a wire, with the record's higher-order block | none passes (model.md 6) |
| The lever | the higher-order block (up to 4.5 of the 8 N-LSBs of tolerance) and the one-AND carry rules of DIV1 and DIV2 (model.md 7, 8) |
| What better blocks would unlock, at most | (the pairs-to-13 numbers here rest on an unbuildable table, Dec 3 13:52) an exact pair-sum HO: ×1.59 margin (−3.1); with it and perfect carries: the 2^-36 rotation (−8.4), or DIV2's last row (−10.2), or DIV2's wire at −1 (about −22, a ceiling) |
| What they cost | not a setting: a new HO block and new carry logic at no more than the record's price. The HO block is the `invsqrt` lane's next piece (its undo pays 27.6 over the block); `hoscore.py` scores its tables |
| 35 qubits by the arithmetic | no: N one bit shorter needs the tail's whole history in every carry; m = 6 moves a wire from the divisor to the field |
| 35 qubits by logic | open, and not this lane's: y3..y7 from the divisor and y8 (`earlydigits.py`) |
| Built | `gen_invsqrt_variant_angles`: the LP's angles reach the verifier to the unit (ledger `20261203-123314-21e3`); no variant with a predicted gain exists yet |

What I would do next, in order, if the family stays: (1) score the `invsqrt` lane's HO
designs as they come; (2) the three stopped measurements, one at a time; (3) a search for
a one-AND carry rule nearer the tracked carry in DIV1's rows 7 to 16, by the worst case,
not by majority (each AND-neutral improvement there is worth up to ×1.36 of margin);
(4) nothing on m = 6 or the 39-qubit arithmetic: both are priced out above and in the
`invsqrt` lane's cross-file table.

## Decisions

- **M3 (the 39-qubit model) was skipped.** Its public specification is not what the brief
  assumed: `invsqrt_sw_model.py` models the 46-wire table design, and the 39-qubit file's
  higher-order stage is the 2,149-line patch `invsqrt_fc2_patch_h1c.py` with synthesized
  tables (`cfg_dq18c.json`: `sw.vals`, `cubtab`). Decoding the record from its own wires
  was the shorter road, and the record is what the search runs on. M3 comes back only if
  the lane turns to family E.
- **HO is a table in the model.** It is a synthesized block; a closed form of its
  rounding is not needed to search around it, because the search replaces it by specified
  functions and prices them. The table is made from the public file at run time
  (`hotable.py`), never stored in the repository.
- **x ≤ 15 are taken from the scan** in every margin computed from the model. They never
  bind (tolerance ≥ 1,057 LSBs), but a variant that changes MAIN's low signs changes their
  junk bits too: a built variant must be checked on them by rung 1, as on every x.

- The M2 result has no ledger entry: the ledger takes circuits, and the record with our
  angles is not a circuit until the `invsqrt` lane's generator exists. Its exact check is
  `wordscan margin --angles runs/invsqrt/lp/19ac00a3612d.own.angles.txt`.
- `wordscan scan` mirrors `kit/verify_invsqrt.cc`'s chunking and seed label so that its
  counts are rung 1's; if the kit changes that loop, the equality in M1 goes (the margin
  does not).
