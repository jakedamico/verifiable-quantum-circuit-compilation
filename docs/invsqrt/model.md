# B1 invsqrt: the exact integer model of the 36-qubit record

Written Dec 3 2026 by the `invsqrt2` lane (brief `brief-2-intmodel.md`, milestone M4). The
subject is the public best `19ac00a3612d` (Aaron Flouro's team on maoxin123's 36-qubit
design, Apache-2.0, `credits/invsqrt/19ac00a3612d.md`). No generator or description of its
arithmetic is public; what follows was read out of its instruction stream and checked
against its own wires on every x. The model is our code: `docs/invsqrt/tools/imodel.py`
(numpy, every x in 4 s) and `gen/invsqrt/imodel.h` (C++, header only; `gen_invsqrt_imodel
model --x <x> --ho <record.kmb>` prints the stage values of one x, `check` compares the
word on every x in 1.6 s). Sections 5 to 7 are the price table, the one-step table and the
higher-order term (milestones M5 and M6).

How each number here was measured, with `P=.venv/bin/python -I`, `B=build/clang-release`,
`S=runs/invsqrt/wordscan/19ac00a3612d`, `M=runs/invsqrt/model`:

| Tag | Command |
|---|---|
| **[scan]** | `$B/gen_invsqrt_wordscan scan data/public/invsqrt/19ac00a3612d.kmb $S --state-at 1802,3939,5618,6453,9014` (every x: the word, and every wire after those instructions) |
| **[table]** | `$B/gen_invsqrt_pubscan data/public/invsqrt/19ac00a3612d.kmb runs/invsqrt/pubscan/19ac00a3612d --steps 32`, then `$P docs/invsqrt/tools/hotable.py runs/invsqrt/pubscan/19ac00a3612d $M/ho_19ac00a3612d.npy` |
| **[word]** | `$P docs/invsqrt/tools/modelcheck.py word $S $M/ho_19ac00a3612d.npy` |
| **[stages]** | `$P docs/invsqrt/tools/modelcheck.py stages $S $M/ho_19ac00a3612d.npy` |
| **[margin]** | `$P docs/invsqrt/tools/modelcheck.py export $S $M/ho_19ac00a3612d.npy $M/record`, then `$B/gen_invsqrt_wordscan margin $M/record` |

## 0. The result

- **The model's 36-bit word equals the record's on every x ≥ 16: 0 mismatches of
  3,133,437** **[word]**. Each stage value equals the record's wires at its cut on every
  x, the 15 small ones included: Q, δ, the 18-bit register after the continued root,
  DIV2's quotient, MAIN's dividend, MAIN's 22 held signs **[stages]**.
- With the file's angles the model's phase has the verifier's margin to the unit:
  58,803,256 units of 2^-64 turn at x = 1,395, worst error 0.998823 of the tolerance at
  x = 484; ledger `20261203-113722-8316` **[margin]**.
- **Not modelled: the 15 inputs x ≤ 15.** For k = 10 (x = 1, 2, 3) the record's NORM does
  not produce x·4^k (section 1), and for k = 9 (x = 4 to 15) the router leaves other
  copies in the word's low bits; 12 of the 15 words differ in low bits. Their tolerance is
  at least 1,057 word LSBs and the model's stage values are right for them too; the tools
  take their words from the scan.
- **One stage is a table, not a formula.** The higher-order block (HO) is a synthesized
  block of 57 Toffolis; the model runs the record's own 835 instructions on all 2^19
  patterns of its 19 input bits once and keeps the result (section 3.4). Its meaning is
  known (a square and a cube term); its exact rounding is not written as arithmetic yet.
- **First finding: HO's rounding is what limits the margin.** With HO replaced by the
  correctly rounded integer (C = round(P²/2^25 + P³/2^51)) and nothing else changed, the
  LP margin is 164,134,671 units, **2.79 times the record's** (3.02 with N re-centred by
  −1): 7.4 Toffoli-equivalents of rotation charge, or room to pay for a cut elsewhere
  (sections 6 and 7).

## 1. The chain

1/√x = 2^k/√n with n = x·4^k in [2^20, 2^22). Write √n = 4d + t with d = 2Q + 1 the
9-bit divisor (Q the root's top 8 bits) and t the rest of the root, |t| ≤ 4. Then

    2^k/√n = 2^k / (4d) · 1/(1 + u),   u = t/(4d),  |u| < 2^-8
           = 2^(k-29) · N/d,           N = 2^27 (1 − u + u² − u³)

and the phase word is the quotient N/d shifted by k. The record computes t by continuing
the square root (not by a division of δ, as the 39-qubit design does), u by one division
of t's digits by d, the square and cube terms by a small block, and N/d by the main
division. Everything is in place: each stage's signs overwrite its input.

| Stage | Instructions | Forward Toffolis | What it computes | Model |
|---|---|---:|---|---|
| NORM, ROOT, CENTRE | 0 to 1,802 | 90 | k; Q; δ = n − (8Q + 4)², 15-bit signed | `norm_root` (the family's reference recurrences) |
| DIV1 | 1,803 to 3,939 | 150 | the root continued 17 rows: signs s1..s18 | `div1` |
| DIV2 | 3,940 to 5,618 | 122 | the register of those signs divided by d, 18 rows: signs z1..z19, quotient P | `div2` |
| HO | 5,619 to 6,453 | 57 | N_reg = 2P + C(z), C ≈ P²/2^25 + P³/2^51 | the table of `hotable.py` |
| MAIN | 6,454 to 9,014 | 188 | N = 2^27 + N_reg divided by d, 26 rows: signs y1..y27 | `main_div` |
| END | 9,015 to 12,119 | 133 | the word routed by k onto 4 rotation wires, 33 rotations, the router's undo | `end_word` |

Forward Toffolis are per shot on the scan's 65,536 inputs, cut at the model's own
instruction cuts (they differ from public.md 5.1's cuts by a row or two; the total is the
same 607 + 133). The undo half is the `invsqrt` lane's.

**The exponent.** After NORM the flags are q26 = [k ≥ 8], q28 = [k ≥ 4], q30 = [k = 9],
and q32, q33 = k's two low bits for k < 8 (both 1 for k ≥ 8). Two of them are parked on
data wires while the divisions run: `CX q26 q29; HMR q26` at 3,920 puts [k ≥ 8] on the
lowest wire of DIV2's dividend, and `CX q30 q24; HMR q30` at 6,448 puts [k = 9] on the
lowest wire of N. Both wrong the arithmetic by one LSB for x ≤ 63, where the tolerance is
large. So the three "idle exponent wires" of headroom.md 1.2 are q28, q32, q33.

**x = 1, 2, 3.** For k = 10 the wires after CENTRE hold (Q, δ) = (128, −8,207),
(165, −16,271), (156, 5,361) with the flags of k = 8: not x·4^10. The model takes these
three pairs as given; from there the three inputs run the same arithmetic as all others
(their stage values match the wires).

## 2. Notation for a row

Every row of DIV1, DIV2 and MAIN is one framed add on two scratch wires (public.md 5.5),
checked here on every x as a plain binary add inside its frame:

    U ← U − σ·(T + c·2^p),   σ = +1 if the register is ≥ 0, −1 if it is negative

U is the register as a two's complement integer on fixed wire positions, T the operand
restricted to positions ≥ p (the window's lowest wire), and c one carry-in bit that
stands for everything of the operand below p. The sign that chooses σ is the register's
top wire; after the row that wire is a result digit and the top moves down one wire. A
"sign" below is 1 for negative. Where the window grows downward the new wire comes
loaded with a value (given per stage).

## 3. The stages

### 3.1 NORM, ROOT, CENTRE

As in the family's reference (`scanlib.py`, from the ThemBones generator's `ref_norm`,
`ref_root`, `st_centre`): n = x·4^k; Q the 8-digit non-restoring root of n >> 6; δ =
n − (8Q + 4)². After instruction 1,802: δ on q0..q14, Q's low seven bits on q15..q21.
c₀ = 8Q + 4 = 4d is the centre of the root's interval.

### 3.2 DIV1: the root continued

The remainder R = n − c² is kept in absolute fixed point, q0 = 2^0 up to q14 = 2^14, with
five wires below: q31, q25, q29, q23, q27 = 2^-1 .. 2^-5. Row j (1 to 17) moves the
centre by ±w, w = 2^(2−j): c ← c + σw, R ← R − σ·T_j with

    T_j = w·2B_j + w²·(1 + 2s_j)

where B_j is the root in binary so far: the leading 1 at position 13 − j, Q's bit i at
6 + i − j, and the digit b_i = 1 − s_i of row i ≤ j at 6 − i − j. The sign s_j is on
q(15 − j) for j ≤ 15, then q31, q25; the last sign s18 is on q29.

| Row | Window (positions) | Operand kept | Carry-in c | New wires and their load |
|---|---|---|---|---|
| 1 | 2..13 | all of T_1 | none | |
| 2 | 0..12 | all of T_2 | none | |
| 3 | 1..11 | ≥ 1 | b_3 (the digit at 0) | |
| 4 | 0..10 | ≥ 0 | b_3 (the digit at −1) | |
| 5 | −2..9 | ≥ −2 | b_4 (the digit at −3) | −1: 1 ⊕ s4 ⊕ s3; −2: 1 |
| 6 | −3..8 | ≥ −3 | s_6 | −3: 1 ⊕ s5 ⊕ s4 |
| 7 | −5..7 | ≥ −5 | digit(−7) if s_7 = s_6, else digit(−6) | −4: s6 ⊕ s4; −5: s6 ⊕ s5 |
| 8 to 16 | −5..(14 − j) | ≥ −5 | digit(−7) if s_j = s_6, else digit(−6) | |
| 17 | −5..−3 | ≥ −5 | digit(−6) | |

- **Rows 1 to 5 are the exact square root**: their signs are the signs of n − c² on
  every x, and the wires hold floor of the exact remainder (the fractional bits a row does
  not hold are constants or functions of the signs; rows 5, 6, 7 load them as the wires
  join). From row 6 the operand is cut at 2^-5 and the carry is a rule, so signs 7 to 18
  are the record's own: against the exact root's signs s7 agrees on 99.991% of x, s12 on
  99.76%, s16 on 95.8%, s17 on 91.5%, s18 on 81.9%.
- Toffolis forward: 10, 11, 10, 10, 11, 11, then 13, 12, 11, 10, 9, 8, 7, 6, 5, 4 (each
  with one AND for the carry rule), 2: 150.
- After the stage q27 and q23 are measured away. What is left of the root is the 18
  signs.

### 3.3 DIV2: one division by d

The dividend is the 18-bit two's complement register on q29, q25, q31, q0..q14
(positions 0 to 17): top bit 1 − s1, then s2 .. s17, lowest s18 ⊕ [k ≥ 8]. That is the
bitwise complement of the signed-digit value of the root's tail, so the quotient comes
out as −2^26·u to within 3 units. A copy of its sign on q26 frames row 1. Row j (1 to 18) uses
T = d·2^(9−j): the divisor's bits 1, Q0..Q6, 1 at positions (9 − j) .. (17 − j).

| Row | Window | Operand kept | Carry-in c | New wire |
|---|---|---|---|---|
| 1 to 9 | (9 − j)..(18 − j) (row 1: 8..17) | all | none | |
| 10 | 0..8 | ≥ 0 | z_10 | |
| 11 | 0..7 | ≥ 0 | Q0 (the digit at −1) | |
| 12 to 18 | −1..(18 − j) | ≥ −1 | digit(−2) if z_j = 1, else digit(−3) | q27 at −1, loaded z11 ⊕ Q0, from row 12 |

- z_j is the sign before row j; z1 is the dividend's sign. After the stage the wires hold
  1 − z2 .. 1 − z19 on q14..q0, q31, q25, q29 and z1 on q26: the quotient
  **P = −2^18·z1 + Σ_(j=2..19) (1 − z_j)·2^(19−j)**, 19 bits signed, |P| ≤ 261,123.
- Toffolis forward: 9 rows of 8, then 8, 7, then 8, 7, 6, 5, 4 (with their carry AND), 3,
  2: 122.

### 3.4 HO: the square and the cube

N_reg = 2P + C on the 20 wires q24, q29, q25, q31, q0..q14, q26 (positions 0 to 19,
two's complement; q26, the sign, on top). Ideally C = P²/2^25 + P³/2^51, which is
2^27·(u² − u³); it lies in [−2, 2,041].

- The block reads only the 18 quotient wires and q26 (checked: no other wire is a control
  in instructions 5,619 to 6,453). `hotable.py` therefore runs those instructions on all
  2^19 patterns of (z1..z19) and stores C; the model looks it up. On the patterns the
  record's inputs reach, **C − (P²/2^25 + P³/2^51) lies in [−4.55, +4.31] with standard
  deviation 0.91** N-LSBs. One N-LSB is 2^-27 of the phase, so the block alone spends up
  to 2^-24.8 of the 2^-24 tolerance.
- What is inside, as far as read: the top ten quotient wires are XORed with the sign and
  with each other (`CX` conjugations), so that a wire holds z_i ⊕ z_j, and strings of
  those are added into the low wires: the square in signed digits is
  2,048 − Σ_(i<j) (z_i ⊕ z_j)·2^(13−i−j), linear in the XORs. A least-squares fit
  recovers exactly those coefficients for i + j ≤ 13; the terms below one LSB, the cube
  and the carries are in synthesized ANDs. C minus that sum lies in [−12, +5].
- The last instruction of the block is the margin pair's `CX q26 q24` (public.md 5.5),
  so the table includes it. `CX q30 q24` (the k = 9 flag, section 1) is applied by the
  model after the lookup.

### 3.5 MAIN: the division that makes the word

N = 2^27 + N_reg, divided by d in non-restoring rows t = 18, 17, .., −7: row t uses
T = d·2^t. The register is 24 wires: q24, q29, q25, q31, q0..q14, q26, q23, q30, q35, q34
(positions 0 to 23).

- **Rows t = 18 to 0 are exact** (19 rows). The first two always subtract (N < 2d·2^18)
  and are folded into constants; rows 16, 15, 14 take their signs from ANDs on the
  divisor's wires and the register's top wire (their signs y3, y4, y5 are never on a
  wire of their own: these are the "functions of the divisor and one digit" of
  headroom.md 1.6); rows 13 to 0 are fourteen rows of 8 Toffolis.
- **Seven tail rows**, not five: public.md counted Toffoli clusters. The window is
  positions 0..(9 + t); the last row works on 1..2.

| Tail row t | Toffolis | Carry-in c |
|---|---:|---|
| −1 | 8 | y (the row's own sign) |
| −2 | 7 | 1 − y |
| −3 | 7 | digit(−2) if y = y_ref, else digit(−1); y_ref is the sign of row −2 |
| −4 | 6 | the same |
| −5 | 5 | digit(−1) OR (y ⊕ y_ref ⊕ digit(−2)) |
| −6 | 3 | digit(−1) |
| −7 | 1 | digit(0), into position 1 |

- The signs: y1 = y2 = 0; y6..y27 end on q34, q35, q30, q23, q26, q14..q0, q31, q25; the
  remainder's two low bits stay on q24 and q29. That is the 24-wire field: 22 signs and 2
  remainder bits. Its 20 low wires are N_reg at the start: **the field is not 8 + 16 fed
  bits but a 20-bit N_reg under 4 wires of sign extension**, which the constant-folded
  rows fill.
- Toffolis forward: 39 for rows 18 to 14 with their sign logic, 112 for rows 13 to 0, 37
  for the tail: 188.

### 3.6 END: the word

With Y_w = Σ_(j=2..27) y_j·2^(27−j) (26 bits),

    W = 2^36 − 2^(26+k) + 2^k·Y_w    (mod 2^36),   phase = −W/2^36 turn

Bit 36 − w of W is the wire the rotation of weight 2^-w acts on (w = 4 to 36); the top
three bits are the Clifford + T part. So in class k the rotations of weight above
2^-(11−k) see constant 1, y3..y27 sit at weights 2^-(12−k) .. 2^-(36−k), and the lowest k
weights are not zero: **the record's 4-lane router leaves copies of low signs there**:
weight 2^-w gets y[24 + (w − 33 + k) mod 4] for w = 33..36 and y[20 + (w − 29 + k) mod 4]
for w = 29..32 (whichever of them lie below 2^-(36−k)). The tolerance grows as 2^(k+1)
LSBs, faster than the junk (under 2^k).

## 4. What the model says, in one paragraph

The record is locally tight: no setting that removes a row, a rotation or a wire passes
on every x with the record's higher-order block (section 6). That block is what limits
the margin; the exact pair sums that would beat it are either unbuildable (pairs to 13, not
injective) or dearer than the record's 57 (pairs to 14), and better tables would let the 2^-36 rotation or DIV2's
last row go (section 7). The field can be 23 wires only by rebuilding early signs from
the divisor (no arithmetic change) or with carries that need the tail's whole history.
Prices are in section 5.

## 5. The price table

`$P docs/invsqrt/tools/rowprice.py runs/invsqrt/pubscan/19ac00a3612d` **[rowprice]**:
Toffolis per shot on the scan's 65,536 inputs, forward by the model's rows, and in the
undo by repayment: a Toffoli of the undo half belongs to the forward row whose measurement
outcomes are used as conditions nearest to it. The stage sums come out at public.md 5.1's
where the cuts agree (NORM to CENTRE 90 / 83.49, DIV1 150 / 182.50), and the total is the
file's 1,433.28.

| Stage | Forward | Undo | Both | Rows |
|---|---:|---:|---:|---|
| NORM, ROOT, CENTRE | 90.00 | 83.49 | 173.49 | |
| DIV1 | 150.00 | 182.50 | 332.50 | 17 |
| DIV2 | 122.00 | 121.00 | 243.00 | 18 |
| HO | 57.00 | 86.63 | 143.63 | a block |
| MAIN | 188.00 | 219.65 | 407.65 | 26 (two folded into constants) |
| END | 133.00 | | 133.00 | router in, 33 rotations, router out |
| | 607.00 + 133.00 | 693.27 | 1,433.28 | |

One row, forward + undo = both:

| Row | Price | What a step of the search saves or pays |
|---|---|---|
| MAIN, exact row (t = 12..0) and tail row t = −1 | 8 + 10.25 = **18.25** | one exact row: N one bit shorter, or one digit less |
| MAIN tail t = −2, −3, −4, −5 | 7 + 8.25, 7 + 8.5, 6 + 6.0, 5 + 4.5 = 15.25, 15.5, 12.0, 9.5 | |
| MAIN tail t = −6 and −7 together | 4 + 3.0 = **7.0** (3 and 1 forward) | the last digit costs about 1.75; its rotation costs 7.15 |
| MAIN rows t = 18..14 (constants and sign logic) | 39 + 29.8 = 68.8 | |
| MAIN row t = 13 (the first regular row) | 8 + 15.9 = 23.9 | |
| DIV2, exact row | 8 + 8 = **16** | |
| DIV2 tail rows 11..17 | 14, 15, 13, 11, 9, 7, 5 | |
| DIV2 row 18 | 2 + 8 = 10 | the wire at −1 is measured after it and rebuilt in the undo |
| DIV1 rows 1..6 (exact root, 10 or 11 wide) | 20 to 22 | |
| DIV1 rows 7..12 (full window −5 up, with the carry AND) | 25.0, 27.0, 24.5, 22.0, 19.5, 17.0 | |
| DIV1 rows 13..15 | 13, 11, 9 | |
| DIV1 rows 16, 17 | 4 + 20, 2 + 14 by repayment: **an attribution error** | the two wires at −4 and −5 measured after row 17 (outcome bits b142, b143) are repaid by Z_IF and NEG_IF only (instructions 30,141 to 30,150: no Toffoli); the Toffolis the repayment rule gave these rows belong to DIV2's undo tail, which runs past the cut at 29,500. Use the `invsqrt` lane's mirror-point cuts for these rows |
| HO | 57 + 86.63 = **143.6** | the whole block; a better-rounded one is priced against this |
| one rotation | 7.147 Toffoli-equivalents at today's margin | |
| the margin | 4.62 per doubling (33 rotations) | |
| one qubit | 46.39 | |

Two things the table shows that the maps did not have:

- **The undo premium is not spread evenly.** MAIN pays 2.25 a row (10.25 against 8); DIV2
  pays nothing (121 against 122); DIV1 pays +32.5 (the `invsqrt` lane's pebbling game puts
  that between the optimum for 3 and for 4 scratch wires); HO pays +29.6. (An earlier
  version of this paragraph put 28 of DIV1's premium on its last two rows: an artefact of
  the repayment rule, corrected above.)
- **The last digits of MAIN are nearly free** (7 Toffolis for two digits): what a digit of
  the word costs at the low end is its rotation, 7.15, not its row.

## 6. The one-step sensitivity table

Each row changes one thing in the model, computes the word on every x and re-solves the
angles (the LP of `wordlib.solve_angles`, 33 rotations unless said). "×" is the LP margin
against the record's 58,803,292 units; the charge is the rotations' Toffoli-equivalents
(the record: 235.84). A variant may shift N_reg by a small integer (`offset`): the
record's stages carry rounding biases that cancel each other (its DIV2 quotient is 1 to 3
units above the exact one), so a changed stage has to be re-centred, and a constant rides
on the higher-order block's adds for nothing. The 15 inputs x ≤ 15 keep the scan's bits.
Scripts: `runs/` is not kept, so the experiments are functions of `imodel.py`
(`variant_word`, `record_word(exact=...)`) called as in lane-invsqrt2.md.

**The error budget** (what each approximation of the record costs in margin):

| Stage made exact, the rest the record's | Best offset | × margin | Charge |
|---|---:|---:|---:|
| nothing (the record) | 0 | 1.000 | 235.84 |
| nothing, N_reg − 1 | −1 | 1.033 | 235.63 (−0.21) |
| DIV1: the exact root's signs | 0 | 1.780 | 232.00 (−3.84) |
| MAIN: all 26 rows exact | 0 | 1.344 | 233.87 (−1.97) |
| HO: the correctly rounded integer | −1 | 3.021 | 228.47 (−7.37) |
| HO ideal and DIV2 exact | +2 | 3.779 | 226.98 (−8.86) |
| everything exact, HO ideal | +1 | 5.324 | 224.70 (−11.14) |
| the router's junk bits zero | 0 | 1.000 | 235.84 |

- All the record's approximations together cost 11.1 Toffoli-equivalents of rotation
  charge (0.67% of C); two thirds of it is the higher-order block.
- **Precision is cheap to give up and dear to buy**: a doubling of the margin is worth
  4.62, less than one Toffoli a row in any stage. So no step that adds precision pays by
  itself; a step pays only if it removes rows, a rotation or a wire.
- The record's DIV2 alone cannot be swapped for the exact division: its higher-order
  block is only defined on the 447,324 sign patterns its own DIV2 produces (of 524,288).

**The steps that remove something:**

| Step | Removes | Passes on every x? | × margin | Verdict |
|---|---|---|---:|---|
| the 2^-36 rotation dropped, word unchanged | 7.15 | no: LP −38,987,482 | | dead with the record's HO |
| the same **with the ideal HO** | 7.15 | **yes** (32 rotations, offset −1) | 1.355 | charge 226.53, **−9.31**: a better HO buys the rotation |
| MAIN with 6 tail rows (25 digits) and window 35 | 7.15 + 1.75 | no, with the record's HO (−3.6e9), the ideal one, or every stage exact | | dead as modelled: the last digit is needed by the classes k ≥ 1, whose words sit k places up; only class 0 can lose its last bit |
| N one bit shorter: 19 bits, **the 23-wire field**; 18 exact rows, 8 tail rows, 26 digits | one qubit, 46.39 | no with the record's carry rules moved up a row (−4.8e8; with the ideal HO −1.8e8); **yes with carries that track the truncated fraction** (offset −1) | 0.782 | charge +1.64; the rules are the open cost (see below) |
| the 23-wire field with 25 digits and window 35 | 46.39 + 7.15 | no (−5.8e9; ideal HO −4.5e9) | | dead |
| the root one row shallower (DIV1 16 rows) | 16 (row 17: 2 + 14) | no, even with the ideal HO: LP −3.1e10 | | dead: the root's last digit is worth half the tolerance |
| DIV2 one row fewer (17 rows) | 10 (row 18: 2 + 8) | yes **with the ideal HO** | 1.478 | needs a better HO first |
| a rotation on a remainder wire (a feature) | adds 7.15 | yes | 1.183 (one), 1.652 (both) | a loss: +6.20, +11.16 |
| rotations on the 7 divisor wires | adds 50 | yes | 1.081 | a loss |

**The 23-wire field in detail.** N_reg loses its lowest wire (C rounded to even), so
MAIN's last exact row becomes the first tail row and every tail row is cut one place
higher against its digit: a wrong carry costs up to one word LSB, twice what it costs in
the record, against a tolerance of 2 to 4 LSBs.

| Tail carries (N 19 bits, offset −1) | LP |
|---|---|
| tracked: each row's carry is the one that leaves the register nearest the exact remainder (ties: register above) | margin 45,967,190, ×0.782 |
| the record's rules moved up one row, the last row digit(−1) | −855,289,605 |
| rows −1 to −3 by the record's rules, the rest tracked | ×0.782 (the record's rules are the tracked carry there) |
| rows −1 to −4 by a 4-input table (y, y_ref, digit(−1), digit(−2)), the rest tracked | −8.4e9 |
| all eight rows by 4-input tables fitted to the tracked carry | −70,064,574 |
| only row −8 by a 4-input table | margin ×0.026 |

| every row by a table over its own sign, the n signs before it and n divisor bits under the window, fitted to the tracked carry: n = 2, 3, 4, 5, 6 | −3.9e9, −2.1e10, −4.3e9, −1.5e8, −7.5e7: all fail |

The tracked carry of row −4 is a function of (y−2, y−3, y−4, Q0, Q1, Q2), and each later
row adds a sign and a divisor bit: 14 inputs at row −8. With six earlier signs and six
divisor bits the table is the tracked carry exactly for rows −1 to −7 and wrong on 17% of
x in row −8 alone, and the word still fails. **So this road needs the whole history in
every row, which is the fraction wire it set out to remove: closed**, unless a solver
finds the 14-input carry in a handful of ANDs (break-even 46.39 − 1.64 = 44.7 Toffolis,
forward and undo, over five rows).

**The other road to 23 wires needs no arithmetic.** `earlydigits.py`: on every x ≥ 16
each of MAIN's signs y3..y7 is a function of the seven divisor wires and y8 (191 of the
256 patterns occur); y8 and later are not functions of the divisor and one later sign.
The record holds y6 and y7 on wires through 23 more rows and the whole undo of MAIN.

## 7. The higher-order term against the steps it would unlock (M6, first part)

> **Not buildable (Dec 3, 13:52, the `invsqrt` lane; confirmed here with `hoscore.py`, which now checks it):** every pairs-to-13 table (`pairs:13:c`) is not injective on the 447,323 sign patterns that occur: 73 values of N_reg = 2P + C are shared, so no in-place block can compute it and be undone. Every row below that uses `pairs:13:c` is a bound on a table that cannot exist, not a design. Pairs to 14 and 15, the ideal table and the record's are injective; the first buildable exact table (pairs to 14) costs about 62 + the cube forward against the record's 57 (the `invsqrt` lane's count).

`imodel.ho_pairs(S, cube_digits)` is a specified table: the square in signed digits with
every pair i + j ≤ S summed exactly and floored, plus the rounded cube of the top digits.
S = 13 keeps the 36 pairs worth one N-LSB or more; each step adds the 6, 7, 7 pairs of
half the weight and a guard position. Offsets scanned over −2..+1.

| Higher-order term | C − ideal over all patterns | × margin (charge) | 2^-36 rotation dropped (32 rotations) | DIV2 with 17 rows (−10 Toffolis) |
|---|---|---|---|---|
| the record's block | [−4.55, +4.31], rms 0.91 | 1.000 (235.84) | fails by 39.0M units | not defined off its own patterns |
| pairs to S = 13, cube of 6 digits (**not injective**) | [−2.87, +3.87], 0.84 | 1.316 (−1.83) | fails by 4.4M | 0.051 (+19.82) |
| pairs to S = 13, cube of 4 digits (**not injective**) | [−3.60, +4.13], 0.83 | **1.586** (−3.07) | see lane notes | |
| S = 14 | [−2.17, +2.42], 0.54 | 2.267 (−5.45) | 0.725: 230.57 (**−5.27**) | 0.841: +1.16, so **−8.84** with the row |
| S = 15 | [−1.58, +1.73], 0.45 | 2.660 (−6.52) | 1.039: 228.25 (**−7.59**) | 1.240: −1.43, **−11.43** |
| S = 16, cube of 7 digits | [−1.51, +1.30], 0.40 | 2.616 (−6.41) | 0.979: 228.63 (−7.21) | 1.186: −1.14, −11.14 |
| the correctly rounded integer | ±0.5 | 3.021 (−7.37) | 1.355: 226.53 (**−9.31**) | 1.478: −2.60, **−12.60** |

- Both removals together fail for every pair table tried (S ≤ 16).
- ~~A plain exact pair sum to S = 13 already beats the record's block by 32 to 59% of
  margin.~~ It cannot be built (not injective, above). Struck, kept for the record. The record's 57 Toffolis hold 31 pair bits in its five adds and approximate
  the rest with ANDs; against the exact rule its table is off by −4 to +3.
- `docs/invsqrt/tools/hoscore.py <scan-prefix> <table.npy>` scores any table this way
  (the interface for a redesigned block: a .npy of C over the 2^19 sign patterns).
- What a better term returns is 5 to 12 Toffoli-equivalents; what it costs is 6 to 13
  more pair bits and a guard wire. At the record's own ratio (57 forward, 87 back for the
  block) that is 15 to 33 Toffolis: **no gain unless a solver finds the better table at
  the record's price.** That is the one arithmetic question left open, and it is a
  synthesis job on a 19-input, 11-bit function with an error bound, not a setting.

## 8. Carry rules: the ceiling (M6, second part)

> **Not buildable (Dec 3, 13:52, the `invsqrt` lane; confirmed here with `hoscore.py`, which now checks it):** every pairs-to-13 table (`pairs:13:c`) is not injective on the 447,323 sign patterns that occur: 73 values of N_reg = 2P + C are shared, so no in-place block can compute it and be undone. Every row of this section's table uses `pairs:13:c` is a bound on a table that cannot exist, not a design. Pairs to 14 and 15, the ideal table and the record's are injective; the first buildable exact table (pairs to 14) costs about 62 + the cube forward against the record's 57 (the `invsqrt` lane's count).
> Section 9 re-measures the carry ceilings against the record's own block.

`docs/invsqrt/tools/tracked.py`: DIV1 and DIV2 with their truncation as a setting, every
truncated row taking the *tracked* carry (the one that leaves the register nearest the
exact remainder under the circuit's own signs; ties: register above). No rule can do
better, so these are ceilings: a setting that fails here is dead, one that passes still
has to pay for its rules. The higher-order term is `pairs:13:4` unless said (the record's
block is not defined on other stages' sign patterns); offsets scanned −3..+2.

| DIV1 | DIV2 | HO | × margin | Charge |
|---|---|---|---:|---:|
| the record's rules | the record's rules | pairs:13:4 | 1.586 | 232.77 (−3.07) |
| the record's rule in rows 7..16, rows 6 and 17 tracked on the full register | record | pairs:13:4 | 1.880 | 231.63 (−4.21) |
| tracked, 5 fractional wires | record | pairs:13:4 | 2.163 | 230.70 (−5.14) |
| record | tracked, the wire at −1 from row 12 | pairs:13:4 | 1.702 | 232.30 (−3.54) |
| record | tracked, **no wire under the dividend** | pairs:13:4 | 2.098 | 230.90 (−4.94) |
| tracked | tracked | pairs:13:4 | 2.677 | 229.28 (−6.56) |
| tracked | tracked, the 2^-36 rotation dropped | pairs:13:4 | 1.176 (32 rotations) | 227.45 (**−8.39**) |
| tracked | tracked, 17 rows | pairs:13:4 | 1.027 | 235.66 (−0.18; **−10.18** with the row) |
| tracked, 5 / **4** / **3** fractional wires | record | ideal | 3.565 / 3.611 / 3.379 | 227.37 / 227.28 / 227.73 |
| tracked, 5 / 4 fractional wires | record | pairs:13:4 | 2.194 / 1.880 | 230.60 / 231.63 |
| **the record's rule** in rows 7..16 on **4** fractional wires | record | pairs:13:4 | fails (−4.2e9) | a narrower root needs a better rule first |
| record | tracked, the wire at −1 joining at row 14 / 16 | pairs:13:4 | 1.689 / 1.655 | 232.35 / 232.48 |
| record | no wire at −1, the record's rule one place up | pairs:13:4 | fails (−2.0e11) | one rule tried; the size of the miss looks like an overflow of my variant, not a loss of precision: **not settled** |
| 4-input tables fitted by majority to the tracked carry, rows 7..16 | record | pairs:13:4 | 1.098 | worse than the record's rule: the worst case decides, not the average |

- **With perfect carries the truncations cost nothing**: the root's remainder could run
  on 3 fractional wires instead of 5, and DIV2 without its wire under the dividend. The
  precision the record loses in DIV1 and DIV2 is lost in its one-AND carry rules, not in
  its register widths.
- That is a ceiling, not a design: a tracked carry is a function of the whole history of
  the truncated rows. An AND in a rule costs 1 forward and 1 in the undo, a register
  position 1 and about 1.25: the record's choice (5 positions, one AND a row) and "3
  positions, three ANDs a row" price the same. What would pay is a rule with the same
  ANDs that is nearer the tracked carry, or a narrower register with the record's rule;
  the first is a synthesis question per row (inputs: the row's sign, s6, the operand
  digits under the window); the second fails where it was measured (the root on 4
  fractional wires with the record's rule).
- Not measured: the runs that were to test DIV2 without its wire under two other
  one-AND rules, and the record's DIV1 with only its row 6 widened or only its last row's
  rule changed, were stopped when the machine ran out of memory (lane notes, Dec 3).
  The scripts' logic is in `tracked.py` and section 8's table; they take about 5 GB each
  and have to run one at a time with `./q -n 2 -m 6`.

## 9. Carry ceilings against the record's own block (Dec 3, afternoon)

Section 8 against the record's higher-order block instead of an unbuildable table. The
block's table (`hotable.py`) is defined on all 2^19 sign patterns, but it was designed
for the 447,323 that its own DIV2 reaches: a variant that reaches other patterns is
checked for their accuracy and for shared N_reg values (`hoscore.py`'s injectivity
check). Offsets scanned −1..+1; the charge is the rotations' Toffoli-equivalents (the
record: 235.84).

| DIV1 | DIV2 | Patterns new to the block (C − ideal there) | × margin, 33 rotations | 2^-36 rotation dropped |
|---|---|---|---|---|
| the record's rules | the record's rules | 0 | 1.033 at offset −1 (−0.21) | fails by 39.0M |
| **tracked** | the record's rules | 6,528 ([−3.6, +3.8]), none shared | **1.690 (−3.50)** | 0.238: 237.77 (+1.93: a loss) |
| the record's | tracked, 18 rows | 28,529 ([−4.5, **+8,190**]) | fails (−5.9e11) | fails |
| tracked | tracked, 18 rows | 28,687 (the same) | fails | fails |
| tracked | tracked, **17 rows** | 19,054 ([−3.9, +3.8]), none shared | 0.737: +2.03; **−7.97 with the row's 10 Toffolis** | fails |

- **DIV1's carries are worth up to 3.5 Toffoli-equivalents against the record's block**,
  as a ceiling (a tracked carry knows the exact remainder, which the circuit does not
  hold).
- **DIV2's tail cannot be changed under the record's block**: a tracked DIV2 reaches
  patterns where the block gives garbage (C off by up to 8,190: the block was only built
  for its own patterns). Only the 17-row variant stays inside its accurate region, and it
  is the one removal with a net ceiling: −7.97.
- How DIV1's error grows under the record's rule, on every x ≥ 16 (the register against
  the exact remainder for the circuit's own signs, in units of 2^-5): max |e| 0.47 after
  row 7, then +0.17 a row to 2.00 after row 16 and 2.35 after row 17; the mean grows only
  from 0.25 to 0.48. A tracked carry holds |e| ≤ 0.5. So the worst inputs collect the
  same rounding direction in every row: a rule at the same price that breaks that run
  is what the 3.5 is for.

## 10. DIV1's carry rule at the record's price: the search (Dec 3, evening)

`docs/invsqrt/tools/div1rules.py` (search, uniform, check) on every x ≥ 16, against the
record's own block. The family is every one-AND rule cin = A ⊕ (B ∧ C) with A, C affine in
the operand digits under the window (digit(−6), (−7), (−8)) and B affine in the row's sign,
s6 and the previous sign, plus the AND-free rules: 3,152 a row, all at the record's price or
less. The tool reproduces the record's DIV1 exactly before it searches.

| Search | Result |
|---|---|
| one row at a time, rows 7 to 17 (coordinate descent; objective: the mean of the worst 2,000 final register errors, then the worst, then rms) | **rows 7 to 16 keep the record's rule** (the best candidate in every row is the record's rule or its algebraic twin); row 17 improves only by adding an AND (the rows' rule instead of digit(−6)) |
| one rule for all of rows 7 to 16 | the record's rule ranks first (its two forms); plain rounding (digit(−6), no AND) ranks far down: worst 3.75 against 2.35 |

Scored with the angle LP on every x (`scorerules` in the lane's scratch; the same as
`imodel.record_word` with these DIV1 rules), against the record's 1.000:

| DIV1 variant | ANDs (Toffolis, forward and undo) | DIV1 error: worst, rms (units of 2^-5) | × margin |
|---|---|---|---|
| the record | 10 (about 29) | 2.35, 0.60 | 1.000 (1.033 at offset −1) |
| row 17 given the rows' rule | 11 (+2) | **2.17, 0.54** | **0.835**: smaller error, smaller margin |
| no AND in rows 7 to 16 | 0 (−29) | 3.75, 0.97 | fails (−2.2e8 units) |
| no AND in rows 12 to 16 | 5 (−14) | 3.19, 0.82 | fails (−8.0e7) |
| no AND in rows 7 to 11 | 5 (−15) | 3.48, 0.87 | fails (−1.1e8) |
| no AND in 7 to 16, row 17 given one | 1 | 4.07, 1.00 | fails |

- **No rule at the record's price beats it, and none cheaper passes.** The gadget ANDs
  cost about 29 Toffolis in all (each forward gadget is recomputed twice in the undo: once
  in a pass over all ten, once in its row), so an AND-free DIV1 would have been worth 1.7%;
  the margin cannot carry it.
- **DIV1's own error does not predict the margin.** The row-17 variant lowers DIV1's worst
  error from 2.35 to 2.17 and the margin falls to 0.835: the record's DIV1 error partly
  cancels its block's and MAIN's errors at the inputs that bind. The tracked ceiling
  (×1.69, section 9) is a carry that knows the exact remainder; a one-AND rule cannot get
  near it, and none tried gets above the record.

**MAIN's tail and DIV2's last row, against the record's block** (the same scoring):

| Variant | Saves | × margin |
|---|---|---|
| MAIN tail row −3 without its AND | 1 AND forward and its undo | fails (−1.5e10; the quotient's error reaches 16) |
| MAIN row −4 without its AND | the same | 0.085: +16.46 Toffoli-eq, a loss |
| MAIN row −5 without its AND | the same | fails (−6.1e6) |
| MAIN rows −3, −4, −5 without | 3 ANDs | fails (−1.7e7) |
| DIV2 without row 18, z19 := 0, 1, z18, ~z18, the register's wires or their XORs (all free) | row 18 (about 10) | all fail: −7.8e7 at best (z19 := 0); the others reach patterns where the block is unbuilt (−4e8 to −5.9e11) |
