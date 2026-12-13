# B3 dfthcsos: the loaders, family by family

Kept by the `dfthcsos2` lane (the loader engine). One section per family of loaders our generators
emit: the table, J, the split per loader, what each loader is made of, Toffolis a pass, the ledger id.
`gen/dfthcsos/plan.h` says what a plan is and which instructions each kind of step stands for;
`gen_dfthcsos_bilinear info <plan>` prints the counts below.

## 1. Flouro's table, J = 5, his own plans (loader set `e0fba87a`)

Table: (R,B,C) = (9,127,45), 1,219 addresses, 75 words of 7 bits, 15 batches of 5 words. Loaders: Aaron
Flouro's team's (`credits/dfthcsos/a6f864cf6dea.md`). **3,225 Toffolis a pass.** Base `2b50c5450c6a`:
244,297,118.599, rung 2: ledger `20261203-105053-4550` (every loader replayed), `20261203-110408-17ef`
(the ten 4|7 loaders from plans) and `20261203-111842-23f3` (all 15 from plans); the same bytes each
time. `gen_dfthcsos_prove` passes on it: 1,219 addresses, both directions, 3,086 measurements, 83,658
fix-ups.

Every loader's instructions come from its plan (`gen/dfthcsos/plans/e0fba87a/`, Dec 3):

| k | split | from | Toffoli | cache | output | copy steps (CX) | linear steps (CX) | fan-out targets | negated forms | addends | largest form | pivots sel / cache / wire | CX | X | instructions |
|--:|---|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|---|--:|--:|--:|
| 0 | 3\|8 | plan | 245 | 147 | 98 | 138 (3,905) | 63 (1,437) | 1,358 | 54 | 13,339 | 60 | 467 / 23 / 0 | 44,478 | 229 | 52,695 |
| 1 | 3\|8 | plan | 240 | 144 | 96 | 138 (3,852) | 60 (1,422) | 1,213 | 36 | 13,539 | 64 | 455 / 20 / 5 | 44,682 | 161 | 52,668 |
| 2 | 4\|7 | plan | 205 | 82 | 123 | 8 (107) | 30 (1,314) | 1,035 | 161 | 14,128 | 61 | 384 / 22 / 4 | 36,743 | 413 | 37,525 |
| 3 | 4\|7 | plan | 200 | 82 | 118 | 8 (87) | 30 (1,297) | 1,052 | 34 | 13,719 | 63 | 368 / 16 / 16 | 36,126 | 144 | 36,634 |
| 4 | 4\|7 | plan | 205 | 82 | 123 | 8 (94) | 30 (1,286) | 1,023 | 149 | 13,963 | 61 | 386 / 19 / 5 | 36,328 | 393 | 37,090 |
| 5 | 3\|8 | plan | 240 | 144 | 96 | 138 (3,789) | 58 (1,406) | 1,290 | 46 | 13,628 | 63 | 459 / 18 / 3 | 44,871 | 198 | 53,576 |
| 6 | 4\|7 | plan | 205 | 82 | 123 | 8 (92) | 30 (1,264) | 1,056 | 163 | 14,186 | 61 | 386 / 13 / 11 | 37,116 | 422 | 37,907 |
| 7 | 3\|8 | plan | 240 | 144 | 96 | 138 (3,829) | 60 (1,486) | 1,231 | 48 | 13,282 | 62 | 453 / 25 / 2 | 43,945 | 206 | 53,543 |
| 8 | 4\|7 | plan | 205 | 82 | 123 | 8 (106) | 30 (1,232) | 966 | 173 | 14,200 | 63 | 381 / 19 / 10 | 36,842 | 442 | 37,653 |
| 9 | 4\|7 | plan | 199 | 82 | 117 | 8 (104) | 30 (1,288) | 1,079 | 38 | 13,697 | 61 | 373 / 15 / 10 | 36,104 | 160 | 36,627 |
| 10 | 4\|7 | plan | 199 | 82 | 117 | 8 (111) | 30 (1,270) | 978 | 162 | 13,624 | 62 | 375 / 13 / 10 | 35,559 | 432 | 36,354 |
| 11 | 3\|8 | plan | 239 | 144 | 95 | 136 (4,327) | 60 (1,408) | 1,177 | 50 | 13,533 | 61 | 455 / 20 / 3 | 45,201 | 216 | 54,641 |
| 12 | 4\|7 | plan | 205 | 82 | 123 | 8 (89) | 30 (1,274) | 1,049 | 150 | 14,241 | 63 | 384 / 14 / 12 | 37,173 | 397 | 37,939 |
| 13 | 4\|7 | plan | 199 | 82 | 117 | 8 (93) | 30 (1,335) | 946 | 31 | 13,652 | 64 | 375 / 16 / 7 | 35,674 | 129 | 36,166 |
| 14 | 4\|7 | plan | 199 | 82 | 117 | 8 (100) | 30 (1,302) | 971 | 26 | 13,633 | 62 | 371 / 13 / 14 | 35,666 | 113 | 36,142 |

(`gen_dfthcsos_bilinear info <plan>`. The CX column counts every CX the plan stands for; the five 3|8
loaders have 34,351 to 35,165 unconditional CX and 7,438 to 9,005 conditioned Z and CZ, which the
instruction column includes.)

### What a 4|7 loader is, as its plan shows it

Read out of the ten netlists by `gen_dfthcsos_bilinear extract` (strict: it fails at the first
instruction that does not fit) and emitted again instruction for instruction (SHA-256 equal), so this
is a complete description, not a summary:

1. **Wires**: 5 CX, bit 5 → bit 6 of each word, and the same 5 again, reversed, as the loader's last
   instructions. Between the two, bit 6 holds bit 5 ⊕ bit 6 of the previous batch, which is a fixed
   function of the address; the closing CX folds the new bit 5 back in. The wire qubits are read as
   inputs (586 to 622 addends a loader) and never written.
2. **82 cache products** (q46 to q127, in that order), each the AND of two linear forms into a fresh
   workspace qubit. A form is built in place on a pivot qubit by CX from its other terms, in ascending
   qubit order, then X if it has a constant term; the second form's gates follow the first's; after
   the CCX the same gates run in reverse. Of a loader's 398 to 410 form pivots, 368 to 386 are
   selection qubits, 13 to 22 cache qubits and 4 to 16 wire qubits. By what their forms read: the first
   6 products (q46 to q51) read only the 4 low address bits and the wires; the next 44 (47 in loaders
   9, 10, 13, 14) read only the 7 high bits and earlier high products; the last 32 (29) read both sides.
3. **Output products**, 115 to 120 here and 1 to 3 more after step 4: both forms mix selection qubits,
   wires and cache products (up to 64 terms a form); the product lands on one word qubit and is spread
   to 7.9 to 9.2 others on average by the fan-out conjugation (CX t f before and after).
4. **8 copy steps**: the last 8 cache products (q120 to q127) go straight into 87 to 111 word qubits
   by CX, and are then **erased first** (q127 down to q120), before the last 1 to 3 output products.
5. **30 linear steps**, one per free word bit: X for the constant, then CX from low-part sources
   (ascending), then from high-part sources (ascending): 1,232 to 1,335 CX.
6. **74 erasures**, q119 down to q46 (last product first): the product's own form gates around
   `HMR t b0; CZ a b if b0`. One fix-up per cache product, determined by construction.

The step order is the same in all ten: 82 cache products, 115 to 120 output products, 8 copies,
8 erasures, 1 to 3 output products, 30 linear steps, 74 erasures.

No gate between two steps is cancelled against its neighbour: the netlists hold adjacent equal CX
pairs where one step's last gate is the next step's first (17 such pairs in loader 2, the first at
instructions 6,040 and 6,041, both `CX q2 q0`). CX and X cost nothing in the score.

### What a 3|8 loader is, as its plan shows it

Loaders 0, 1, 5, 7, 11. The same product steps, but the cache is larger than the workspace (144 to 147
products through 82 qubits), so cache qubits are measured out and refilled as the loader goes:

| k | products before the first measurement | qubits refilled (most uses of one) | copy CX into word qubits / into cache qubits | erase steps | measure steps | fix-ups (Z and CZ) | fix-ups per measure: min / median / max |
|--:|--:|---|--:|--:|--:|--:|---|
| 0 | 110 | 6: q48 to q53 (29) | 994 / 2,911 | 6 | 141 | 7,590 | 2 / 47 / 94 |
| 1 | 113 | 5: q47 to q51 (39) | 951 / 2,901 | 3 | 141 | 7,438 | 2 / 48 / 94 |
| 5 | 113 | 5: q47 to q51 (39) | 912 / 2,877 | 3 | 141 | 8,120 | 2 / 68 / 88 |
| 7 | 110 | 6: q47 to q52 (45) | 920 / 2,909 | 3 | 141 | 9,005 | 2 / 73 / 98 |
| 11 | 111 | 7: q47, q48, q49, q51, q54, q55, q56 (34) | 921 / 3,406 | 3 | 141 | 8,838 | 2 / 72 / 92 |

The step order (loader 0; the others differ by a step or two):

1. Wires, then **82 cache products** that fill the workspace, then 27 or 28 output products.
2. **The rotation**, 62 to 65 times: one cache qubit is copied into the word qubits that need its value
   and into the other cache qubits whose later use needs it (a copy step), then measured out (a
   measure step: HMR and a list of Z and CZ on the qubits as they stand), then **refilled** with a new
   cache product; every second turn is followed by one output product. Only 5 to 7 qubits take part,
   each refilled up to 45 times.
3. **The tail**: every cache qubit still full is copied into word qubits and remaining cache qubits and
   measured, one after the other (76 copy-and-measure pairs in loader 0), the last 6 to 8 without a
   copy; then the wires.
4. Loader 0 only: 3 linear steps and two last output products straight from selection qubits
   (x0·x3 and x1·x3) into bit 6 of words 3 and 4. They set up the wire value for the 14 loaders after it.

What differs from the 4|7 kind:

- **The linear part of the outputs is carried by copy steps**, not by a linear layer: a cache qubit's
  value goes to its word bits by CX just before it is measured. There are 58 to 63 linear steps, but
  they are short (1,406 to 1,486 CX in all).
- **A measurement's fix-up is not determined by construction.** In an erase step the product's two
  forms are rebuilt around the HMR and one CZ fixes the phase. In a measure step the qubit holds a sum
  of products (copies have been XORed into it), and the fix-up is that value written out as a quadratic
  polynomial in the qubits as they stand: 2 to 98 Z and CZ. Only 3 to 6 erasures per loader are of the
  first kind. `gen_dfthcsos_prove` checks each of the 141 on every address, in both directions.
- `gen_dfthcsos_bilinear`'s `check_plan` draws the line: an erase step is refused once its target or
  anything its forms read has been written again; a measure step is accepted on structure alone and
  left to the prover.

### The all-outcome check

`gen_dfthcsos_prove <dir> --addresses 1219` runs every loader forward (from batch k−1) and in reverse
(from batch k, which must give batch k−1 back: the verifier does both) on all addresses at once, with
measurement outcomes as symbols. Since no gate on a qubit is conditional, values do not depend on
outcomes; the phase is linear in each outcome, so the loader is right for every record exactly when
each measured value equals the sum of its fix-ups on every address. PASS is that statement for all
2^(number of HMR) records, which rungs 2 and 3 sample at 64 records per address. 0.04 s for the family.
Planted faults it located by instruction: a dropped CZ, a dropped Z, a dropped CX (72 measurements
then unfixed), a fix-up wrong on 32 addresses; a fix-up wrong only on addresses above 1,218 passes, as
it should. One remark on the risk the brief names ("a fix-up wrong on a rare record"): for this
instruction set there is no rare record. A wrong fix-up flips the phase whenever its one outcome is
1, half of all records, on every affected address, so 64 shots miss it with probability 2^−64 per
address. What sampling cannot give is the location and the certainty; the prover gives both.

## 2. Flouro's table, J = 5, our own compiler (`gen_dfthcsos_compile`)

The same words (read back from the circuits, `gen_dfthcsos_prove --words-out`), no public plan. The
compiler's stages, each proven by `gen_dfthcsos_prove` with the words equal to the table:

| version | what changed | cache a loader | output products a loader | Toffolis a pass | ledger |
|---|---|--:|---|--:|---|
| `dfa672f` | complete 4\|7 cache (11 low monomials + 69 high basis products); one output bit per product, two low monomials per product | 80 | 211 to 245 | 4,588 | `20261203-113328-dc5d`, rung 2 PASS, 296,033,752.01 as predicted |
| `4299558` | relations among output bits found by solving (23 or 24 independent bits in ten loaders, 30 in five); every low monomial in r products whose masks span the outputs | 80 | 173 to 225 = 15r/2 | 4,090 | prover only |
| `d5aebbc` | wires as low basis functions (6 low products instead of 11, except loader 0); the mixed tensor covered in groups of 6 output bits, 39 products a group (ThemBones' group step, ported) | 75 (80) | 154 to 156, and 195 | **3,657** | `20261203-115046-0d89`, rung 2 PASS, 260,694,936.38 as predicted |

Per loader at `d5aebbc` (the ledger entry names it by its hash before a rebase, f7fa6a3): loader 0: 275 (30 independent outputs; it also writes the five wire values);
loaders 1, 5, 7, 11: 270 (30); loaders 2, 4, 6, 8, 10, 12: 231 (24, 23 in loader 10); loaders 3, 9, 13,
14: 229 (23). The public plans for the same batches: 239 to 245 and 199 to 205.

What the compiler found in the table by itself: the five wires are functions of the 4 low bits
(so they stand in for five low monomials); the ten batches Flouro loads 4|7 have 5 to 7 output bits
that are sums of the others plus something linear in the cache (the "69 relations" of his NOTICE),
the five he loads 3|8 have none; in every loader the mixed tensor's row space has dimension 76, the
whole high basis.

Where the remaining 432 a pass are, by what the public toolchains document (`toolchains.md`):
sharing between output groups ("kills", exact pairing: 156 → 147 to 151 for 24 outputs in ThemBones);
a 3|8 window engine for the five loaders without relations (270 → 240 to 249); dead-word bits as
unknowns (2 to 3 a loader); and Flouro's cache of 50 instead of 75, whose output products are not of
the bilinear kind at all: the part of each product that a bilinear model must get for free (the
product of the two forms' non-low parts) lies in the cache's span for 2 of his 123 products in
loader 2 and 1 of 117 in loader 9 (a value-level check on his plans). His 123 products against a
cache span of dimension 99 and 24 independent outputs are 2 above what counting unknowns against
equations allows (24·(1219 − 99)/(2·99 + 24) = 121).

## 3. Flouro's table, J = 5, our compiler with two engines

`gen_dfthcsos_compile` now compiles every loader twice and keeps the cheaper plan:

- **4|7**, as in §2: complete cache, relations found by solving, the group step.
- **3|8** (`engine38.h`, any-context's design written again, `credits/dfthcsos/src-any-context.md`):
  3 low bits, a greedy cover of the mixed tensor by planes, the bank functions brought through a
  sliding window of the workspace (one AND per needed direction, released by measurement with a
  quadratic-form fix-up), the first window steered to hold the bank functions of an early block of
  products. Tried with early blocks of 30, 26 and 22, each with and without the cheap-piece peel
  (`lane-dfthcsos2.md`, "The 3|8 window engine, built").

Every directory below passed `gen_dfthcsos_prove` with the words equal to the table before it went to
the ladder.

Two runs on the ladder:

| run | what | Toffolis a pass | ledger |
|---|---|--:|---|
| first | early block 30 only; the five relation batches it won at 225 to 229, 4|7 kept on four | 3,569 | `20261203-141001-16db`, rung 2 PASS, 257,354,640.17 as predicted |
| second | six settings per loader, the cheapest kept: 3\|8 on all 15 | **3,530** | `20261203-152412-ffae`, rung 2 PASS, 255,874,281.62 as predicted |

Per loader in the second run (Toffolis; the 3|8 engine's counts for the plan it kept):

| k | engine | Toffoli | 4\|7 | 3\|8 best (early, peel) | independent outputs (3\|8) | products | creations | cuts / junk / temps |
|--:|---|--:|--:|---|--:|--:|--:|---|
| 0 | 38 | 261 | 275 | 261 (30, yes) | 30 | 99 | 158 | 58 / 4 / 0 |
| 1 | 38 | 253 | 270 | 253 (30, yes) | 30 | 97 | 155 | 58 / 4 / 0 |
| 2 | 38 | 225 | 231 | 225 (22, yes) | 24 | 82 | 144 | 44 / 10 / 0 |
| 3 | 38 | 225 | 229 | 225 (30, no) | 27 | 87 | 144 | 36 / 15 / 0 |
| 4 | 38 | 227 | 231 | 227 (30, no) | 29 | 92 | 144 | 30 / 18 / 0 |
| 5 | 38 | 253 | 270 | 253 (30, yes) | 30 | 97 | 155 | 58 / 4 / 0 |
| 6 | 38 | 227 | 231 | 227 (30, no) | 30 | 96 | 144 | 22 / 22 / 0 |
| 7 | 38 | 252 | 270 | 252 (30, yes) | 30 | 97 | 154 | 58 / 3 / 0 |
| 8 | 38 | 227 | 231 | 227 (30, no) | 30 | 95 | 144 | 24 / 22 / 0 |
| 9 | 38 | 225 | 229 | 225 (30, no) | 28 | 87 | 144 | 36 / 14 / 0 |
| 10 | 38 | 225 | 231 | 225 (30, no) | 29 | 91 | 144 | 28 / 18 / 0 |
| 11 | 38 | 253 | 270 | 253 (30, yes) | 30 | 97 | 155 | 58 / 4 / 0 |
| 12 | 38 | 227 | 231 | 227 (30, no) | 30 | 95 | 144 | 24 / 20 / 0 |
| 13 | 38 | 225 | 229 | 225 (30, no) | 28 | 90 | 144 | 30 / 18 / 0 |
| 14 | 38 | 225 | 229 | 225 (30, no) | 27 | 86 | 144 | 38 / 14 / 0 |

Against Flouro's plans for the same batches: loader 0 261 (his 245), the four without relations 252 to
253 (his 239 to 240), the ten relation batches 225 to 227 (his 199 to 205). The relation batches sit
on the 3|8 creation floor (144: the products' bank needs span the whole bank space), so their only
lever there is the product count; below that floor is a 4|7 matter (`lane-dfthcsos2.md`, the lead on
Flouro's steered 4|7 cache).

