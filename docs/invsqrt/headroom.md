# B1 invsqrt: the headroom map

Written Dec 3 2026 (the night of Dec 2), by the invsqrt task agent, Phase 1. It stands on
`docs/invsqrt/public.md` (the public set, measured) and `docs/invsqrt/research.md` (the
literature pass, which ran nothing). Where the two disagree the measurement wins; section
7 lists what changed. Nothing here is submitted and no generator was built.

How a number is tagged:

| Tag | What it is |
|---|---|
| **[rung 1]** | `build/clang-release/vqk verify invsqrt data/public/invsqrt/19ac00a3612d.kmb --shots-per-x 1`, run tonight: every x once, 0.27 s |
| **[rung 3]** | the official verifier on Kaggle's `kickmix.so`, 3 salts, ledger id given (public.md) |
| **[scan]** | `gen_invsqrt_pubscan` output in `runs/invsqrt/pubscan/19ac00a3612d.*` (65,536 inputs, executed counts and live wires per instruction; every wire after every instruction for 2,048 inputs), cut into phases by `docs/invsqrt/tools/cuts_19ac00a3612d.json` |
| **[peak.py]** | `.venv/bin/python -I docs/invsqrt/tools/peak.py roles\|rank\|word runs/invsqrt/pubscan/19ac00a3612d ...`, written tonight, on that scan |
| **[floors.py]** | `.venv/bin/python -I docs/invsqrt/tools/floors.py`, written tonight: every x, the verifier's own integers, 9 s |
| **[statescan]** | `build/clang-release/gen_invsqrt_statescan data/public/invsqrt/19ac00a3612d.kmb <instruction> runs/invsqrt/statescan/19ac00a3612d.<instruction>.bin` (written tonight: every wire after one instruction for **every x**, 0.8 s), then `.venv/bin/python -I docs/invsqrt/tools/depend.py redundant\|support\|anf <that file> ...` |
| **[computed]** | arithmetic, formula given |
| **prediction** | not backed by a run |

## 0. The short version

- The public best costs **60,127.78** (Q 36 × C 1,670.2; 34.54× the reference)
  **[rung 3, `20261202-232454-4298`]**. Toffolis are 85.8% of C, the 33 rotations 14.1%.
- **Q = 36 is 7 + 3 + 24 + 2** in the main division: the 7-wire divisor, 3 wires of the
  exponent k, a 24-wire division field, 2 carry wires **[peak.py]**. The undo half is not
  a mirror of it: END re-codes the state onto **33 data wires**, and the undo's rows
  spend the three wires left as scratch. So the forward main division and END (5,470
  instructions) are what hold Q at 36. The three k wires are touched only in NORM, END
  and NORM's undo: they sit idle for 31,250 of the 35,426 instructions.
- The undo costs 693 Toffolis against 607 forward. **86 Toffolis (5.2% of C) are the
  premium** the design pays for erasing carries on 2 or 3 wires instead of a full bank.
- One qubit is worth 46.4 Toffolis. The public line is flat in Q: 36, 37 and 39 qubits
  cost 60,128, 60,640 and 61,696. The field has traded wires for Toffolis to within 1%
  of break-even; a gain now needs something that is not a trade.
- **Every design outside the family prices above the record** (section 3.3): five of the
  six I priced come to 91,000 or more, the sixth to 63,850 on assumptions I do not
  believe. One reason covers them all: the cost is Q × C, and anything that is not an
  in-place digit recurrence holds a second wide register.
- The headroom I can argue for is **inside the family, at the level of the row**: the undo
  premium (up to 5.2%), one wire off the plateau (2.8% each; the three idle exponent wires are the obvious
  target and I found no route to them, section 3.2 C), the
  arithmetic's settings (1 to 3%), the rotation margin (1.1% at most). A realistic
  Phase 2 target is **57,500 to 59,000 (2 to 4% under the public best)**; the conjectured
  in-family floor is 54,800 at 35 qubits.
- Measured on every x tonight: from row 4 of the main division on, **two field wires
  (early quotient digits) are exact functions of the divisor and one more digit**
  (section 1.6). Nothing in the forward pass uses it. As a route to 35 qubits it prices
  at about break-even until the two 8-input functions are synthesised.
- None of it can be done by patching a netlist. The 36-qubit design has no public
  generator; an instruction-level generator of it with an exact integer model is the
  asset nobody has published, and it is what both briefs build.

## 1. Where the cost is

### 1.1 The factors

| | Value | Source |
|---|---:|---|
| Q | 36 | `vqk cost` |
| Toffolis per shot | 1,433.237 (1,762 as written) | **[rung 1]** |
| Rotations per shot | 33, all unconditional, 28.5868 T each | **[rung 1]** |
| T-like gates per shot | 4.503 | **[rung 1]** |
| C = Toffoli + T/4 | 1,670.204 = 1,433.237 + 235.841 + 1.126 | **[rung 1]**, **[computed]** |
| Cost | 60,127.34 at one shot per x; **60,127.78** worst of 3 official salts | **[rung 1]**; **[rung 3]** |
| Ratio to the reference (2,076,774.23) | 34.5393 | **[rung 3]** |
| Margin | 58,803,256 units of 2^-64 turn = 3.1877e-12 turn; worst error 0.998823 of the tolerance at x = 484 | **[rung 1]** |

Shares of C: Toffolis 85.81%, rotations 14.12%, T gates 0.07% **[computed]**.

### 1.2 Q, wire by wire

The circuit is at 33 to 36 live wires from instruction 6,650 (the start of MAIN, the main
division) to 23,290 (the end of MAIN's undo): 47% of the file. What the 36 wires hold
in MAIN forward, read from the 2,048-input state of the scan **[peak.py roles ... 6650
7800 9019 10560]**: a wire is classed by when the value on it was born and when it dies.

| Wires | Count | What they hold | How it was identified |
|---|---:|---|---|
| q15 to q21 | 7 | the divisor: the root digits Q0 to Q6 (d = 2Q + 1). Read by every row of DIV2 and MAIN | values born in ROOT (instructions 885 to 1,602), alive to ROOT's undo (34,000 on); Q1, Q2, Q3, Q5 match the model by name |
| q28, q32, q33 | 3 | the exponent k (three flags; the fourth, k3, is folded elsewhere while the divisions run) | born in NORM (52, 301, 539). **Touched by no instruction from 872 to 9,110 and from 11,689 to 34,699**: only NORM, END's router and NORM's undo use them **[scan: every instruction naming q28, q32 or q33]** |
| the field | 24 | the division's own state. At MAIN's start: the 8 wires the first row rewrites (the remainder window: q11 to q14, q23, q26, q30, q35) and 16 values waiting beside it, which I read as the dividend bits the rows feed in one at a time (q0 to q10, q24, q25, q29, q31, q34). In the middle (instruction 7,800): 8 finished quotient digits, a 10-wire window being rewritten, 6 dividend bits still waiting. At the end: 24 digit and remainder values | at 6,650 all 24 hold values born in HO (6,178 to 6,650), which leave the wires about one per row (last seen at 6,665, 6,758, 6,919, ...); at 9,019 all 24 hold values born in MAIN. The split into window, digits and fed bits is by birth and last sighting of each value, not yet by an integer model |
| q22, q27 | 2 | the row's two carry wires, alternating | zero at row boundaries; touched 744 and 580 times in MAIN forward |
| | **36** | | |

- **The field stays at 24 because each row eats one dividend bit and makes one quotient
  digit.** It is 24 from the first forward row to the last; END then re-codes the state
  (below).
- The 34 data wires hold log2(3,133,452) = 21.58 bits **[floors.py]**: 12.4 wires of
  redundancy. But it is not cheap redundancy: on the 2,048 scanned inputs, at 19 points
  across MAIN, no live wire is an XOR of the others, and **no data wire is a quadratic
  function of the others**; the only wires that are, are the two carries **[peak.py rank
  ... 6650 9019 131]**. A wire of MAIN cannot be parked and rebuilt by a degree-2
  program. (2,048 inputs can only refute a dependency, and they do. Section 1.6 has the
  all-x test: wires that are functions of the others exist, of degree up to 7.)
- **The undo half holds one wire less, and is not a mirror.** At the start of END the
  record measures three of the divisor's wires away (`HMR` q18, q20, q19 at instructions
  9,104 to 9,109) and rebuilds what it needs; q18 and q19 become two of the four
  rotation wires. When END hands over to MAIN's undo (instruction 12,119) the state is
  on **33 wires**, and q22, q27 and q34 are empty at every row boundary of MAIN's undo
  (14,108, 14,695, ... 20,565) **[scan: live masks]**. The values there are a
  re-coding: at 12,119 only 9 of the 34 values of instruction 9,019 are still on a wire,
  and neither state is in the linear span of the other, the divisor and the k flags
  included **[scan, 2,048 inputs]**. What the 34th wire of the forward pass holds that
  the undo does without is the first thing a decode has to answer: if the forward rows
  could do without it too, that is the 35th-qubit question settled.
- Row for row: a forward row of MAIN writes its carries on two wires (q22, q27); a row
  of MAIN's undo uses three (q22, q27, q34; 13, 8 and 8 measurements a row).
- Full width is not one place (public.md 5.2: 6,897 instructions at 36, in 12 of 17
  phases), but only MAIN forward (764 instructions at 36) and END (876) *need* it by the
  count above; MAIN's undo (4,095 at 36) chooses to spend the wire on scratch. NORM
  reaches 36 at instruction 319, HO in 111 instructions; those are layout, not
  arithmetic.

### 1.3 Toffolis by phase

From public.md 5.1 **[scan]**, with the split of each phase into unconditional and
conditional Toffolis added tonight (same scan; a conditional Toffoli is a `_IF` form or
sits in a `PUSH_CONDITION` block, and is listed by how often it fires):

| Phase | Forward | Undo | Undo: unconditional as written | Undo: conditional as written → run | Fires |
|---|---:|---:|---:|---|---|
| NORM | 46.00 | 33.49 | 29 | 9 → 4.49 | 1/2 |
| ROOT (7 rows) | 35.00 | 41.00 | 41 | 0 | |
| CENTRE | 9.00 | 9.00 | 9 | 0 | |
| DIV1 (the root continued, 17 rows) | 150.00 | 182.50 | 170 | 25 → 12.50 | 1/2 |
| DIV2 (one correction division) | 139.00 | 137.00 | 123 | 30 → 14.00 | 14 always, 16 never |
| HO (higher-order terms, merge) | 57.00 | 76.90 | 40 | 83 → 36.90 | 21 always, 24 at 1/2, 30 never |
| MAIN (22 rows) | 171.00 | 213.38 | 111 | 349 → 102.38 | 145 at 1/2, 41 at 1/4, 152 at 1/8, 10 at 1/16 |
| **sum** | **607.00** | **693.27** | | | |
| END (router in, 33 rotations, router out) | 133.00 | | | 5 → 2.0 | |
| **total** | **1,433.28** on the scan's 65,536 inputs; 1,433.24 over every x **[rung 1]** | | | | |

- **The four division-like stages are 1,126.8 of 1,433.3 Toffolis (79%)**: MAIN 384.4,
  DIV1 332.5, DIV2 276.0, HO 133.9. END is 133.0 (9.3%); NORM, ROOT, CENTRE and their
  inverses 173.5 (12.1%).
- **A full row of MAIN is 8 Toffolis forward and 10.25 back.** The forward row is 8
  unconditional Toffolis and 6 or 7 measurements; nothing is repaired there. A row of
  the undo is 24 Toffolis as written in six clusters that run 6.88, 0.63, 2.00, 0.25,
  0.25 and 0.25 **[scan: `phases.py rows`, rows at 14,115 to 14,595 and the 13 like
  it]**. Read from its instructions: the first five carries are computed
  unconditionally on three wires, each forward debt is repaid by a `Z_IF` as its carry
  appears, a carry is erased by `HMR` and a `CZ_IF` while the one below it is live; then
  one carry is measured without a repair, and the rest of the row, and the
  re-computation of the short chains that repair needs, run under that outcome and the
  outcomes nested in it (1/2, 1/4, 1/8, 1/16). One
  more quotient digit therefore costs 18.25 Toffolis and one rotation (7.15): 25.4
  Toffoli-equivalents, 914 cost units, 1.52% **[computed]**.
- **The undo premium is 86.3 Toffolis** (693.27 − 607.00): MAIN +42.4, DIV1 +32.5, HO
  +19.9, ROOT +6.0, against NORM −12.5 and DIV2 −2.0. It is the price of rows on two or
  three scratch wires (public.md 5.5): a forward row measures each carry away while the
  next is computed, and the debt is paid when the undo's row holds the carry again; the
  undo's own carries have no later row to pay in, so it pays with conditional Toffolis. A carry
  is erased for free (a measurement and CZs) only while the carry below it is still
  live, so erasing every carry for free runs from the top of the row down and needs each
  carry of the row on its own wire (three wires free about every second carry, which is
  how the undo's rows start): the full bank is what the 39-qubit file's DIV1 and DIV2
  have, 7 wires, and their undo costs the same as their forward pass (public.md 5.7). Seven
  wires for at most 86 Toffolis is at most 12 a wire against a price of 46.4: the bank does not pay at
  the plateau, only where wires are idle anyway.
- NORM's undo (33.5) is cheaper than NORM (46): where a stage ends in values that are
  cheap functions of what is still live, the undo beats the forward pass. The premium is
  not a law.

### 1.4 The rotations

- 33 rotations, one per binary weight 2^-4 to 2^-36, all negative angles, on four wires
  (q19: 18, q18: 11, q25: 2, q31: 2) between instructions 10,577 and 11,619 **[peak.py
  word]**. The weights 2^-1 to 2^-3 are Clifford and T gates and are not priced.
- Each costs 0.56·log2(1/ε) + 5.3 = 28.5868 T = 7.147 Toffoli-equivalents, with
  ε = π·m/33 = 3.0347e-13 and m = 3.1877e-12 turn the smallest (tolerance − |error|)
  over all x **[rung 1]**. In all: 235.84, 14.12% of C.
- **What sets m**: the phase word's arithmetic error. The worst point is x = 484, where
  the error is 99.88% of tol(484) = 2^-24/22 turn. The largest m any circuit can have is
  tol(max_x) = 3.3672e-11 turn **[floors.py]**; the record keeps 9.5% of it. The phase
  does not depend on measurement outcomes (same margin on every salt, public.md 5.4), so
  the margin is a property of the arithmetic, exact over all x, with no draw in it.
- Prices **[computed]**: doubling m saves 33 × 0.56/4 = 4.62 Toffoli-equivalents (166
  cost units, 0.28%). One rotation fewer at the same m saves 7.35. With zero arithmetic
  error and 33 rotations the charge would be 220.1: 15.7 below today, and not reachable,
  because precision is bought with rows at 25.4 a digit.

### 1.5 The value of one qubit

| | | |
|---|---:|---|
| One qubit | C/Q = 46.39 Toffoli-equivalents = 2.78% of the cost | **[floors.py]** |
| One Toffoli | 36 cost units = 0.060% | |
| One rotation | 7.147 Toffoli-equivalents = 257 cost units = 0.43% | |
| Break-even for Q 35 | C ≤ 1,717.9 (+47.7) | |
| Break-even for Q 34 | C ≤ 1,768.5 (+98.2) | |
| Break-even for Q 33 | C ≤ 1,822.0 (+151.8) | |

What the public line paid for wires **[public.md sections 3 and 5.7]**: 39 → 36 qubits
cost +93.4 Toffolis (31 a wire, a gain of 46 Toffoli-equivalents in all); 37 → 36 cost
+44.4 for one wire (break-even at 37 qubits was 45.2). The last wire the field removed
was bought at 98% of its value. That is what a flat frontier looks like:

| Q | Best public file | Toffolis | Cost | Against the best |
|---:|---|---:|---:|---:|
| 36 | `19ac00a3` | 1,433.24 | 60,127.78 | |
| 37 | `fb9f8e5a` | 1,401.88 | 60,639.94 | +0.85% |
| 39 | `68eb8c13` | 1,339.87 | 61,696.22 | +2.61% |
| 43 | `70fe5f79` | 1,436.10 | 72,440.35 | +20.5% |
| 62 | `9c708f7b` | 1,213.87 | 93,555.28 | +55.6% |

### 1.6 Redundancy on the whole domain

The 34 data wires of MAIN hold 21.58 bits. The 2,048-input scan can only refute a
dependency between wires; the all-x dump settles it **[statescan]**. "Redundant" below
means: the other live wires still tell all 3,133,452 x apart, so the wire is a function
of them on every x, of whatever degree and cost.

| Instruction | Live | Wires that are each a function of the other live wires | A set that can go together (greedy, in wire order) |
|---|---:|---|---|
| 6,650, MAIN starts | 34 | q0, q16, q17, q18, q23, q30, q31, q35 | q0, q16, q17: 31 wires left |
| 7,800, row 10 of MAIN | 35 | q0, q16, q17, q30, q31, q34, q35, and the carry q22 | q0, q16, q17, q22: 31 left |
| 9,019, MAIN ends | 34 | q0, q15, q16, q17, q30, q34, q35 | q0, q15, q16, q17: 30 left |

- Divisor bits are in the list (q15 to q18 are Q0 to Q3): the field can tell part of
  the divisor, which is presumably what END uses when it measures three divisor wires
  away. At MAIN's end four wires can go together; END's re-coding takes one (34 → 33).
  The greedy set is a lower bound on how many can go, in one order of trying.
- **Two of them are cheap in support.** From row 4 of MAIN to its end, **q34 and q35 are
  each a function of the seven divisor wires and q30 alone, on every x** (0 of 3,133,452
  undetermined; 191 of the 256 patterns occur; checked at 7,800 and 9,019). They are the
  quotient digits that rows 2 and 3 made (values born at instructions 6,836 and 7,041);
  q30 holds the digit of row 4. All seven divisor bits are needed: without Q0, 31,537 x
  are undetermined; q30 is itself undetermined on 6,979 x given the divisor and two more
  wires. The reason is the dividend: it is 2^35 to within 2^-7, so MAIN's first digits
  are the top of 2^35/d and feel the rest of the dividend only through a carry.
- The cost of those two functions is not measured. Written out with the unused patterns
  at 0 they are 121 and 125 monomials of degree up to 7 **[depend.py anf]**. Along
  the divisor read as a number, q34 keeps its value for runs of 4 to 6 divisor values
  and q35 for runs of 2 to 5: two neighbouring bits of a reciprocal staircase, with q30
  choosing between two neighbouring steps (for 65 of the 128 divisor values the three
  digits take one value, for 63 two). So not a few comparisons: my estimate is 10 to 25
  ANDs each, less if the two share. A solver job of minutes on 8-input functions with
  65 free patterns.
- **What it is worth** is priced in section 3.2 (C): about break-even for a 35th qubit,
  which fits the flat frontier. It is the first exact, small dependency on the plateau
  that I know of in public or here, and nothing in the forward pass uses it.

## 2. The floors

Status: **proved** (an argument that holds for the stated class of circuits),
**computed** (an exhaustive calculation over all x under a stated model), **argued**,
**conjectured**. "Any circuit" means any kickmix circuit the verifier accepts.

### 2.1 Qubits

| Floor | Holds for | Argument | Status |
|---|---|---|---|
| Q ≥ 22 | any circuit | the register `x` is 22 distinct qubits | proved, and useless: 22 is reachable only by synthesising a 22-bit diagonal directly, at a cost exponential in 22 |
| ≥ 21.58 bits of state, so ≥ 22 live wires at every instruction | any circuit | x has to be restored from the live wires alone: the classical bits are measurement outcomes, coins that carry nothing about x. So the live state is an injective function of x at every instruction | proved **[floors.py: log2(3,133,452)]** |
| Q ≥ 22 + 26 + work = 48 + work | circuits that keep x (or n) and compute the phase word beside it | the word needs 26 significant bits (weights 2^-11 to 2^-36 for the largest octave) | proved for that class. So everything under 48 consumes x in place, which is what every design since Nov 12 does |
| Q ≥ m + 3 + F + 2 = **36** for m = 7, F = 24 | the family's forward main division: a held m-bit divisor, the exponent, a division field of F wires, a row that ripples carries | the count of section 1.2 | measured; each term has its own floor below. The undo is on 33 data wires and is not what binds |
| carries ≥ 2 | a ripple row at one Toffoli per bit | the step (c, a, b) → (MAJ(a,b,c), a, a⊕b⊕c) is not injective (a = 0: (c,b) = (0,1) and (1,0) both give (0,1)), so the new carry cannot overwrite the old one; one wire means the 2n-Toffoli in-place adder | proved for rows of that form |
| F ≥ word length − implied bits; 24 for the record's 26-bit word | a division that holds its whole quotient until the rotations | every digit is information until the undo takes it back; the rotation point needs them all | argued. One fed dividend bit fewer (a dividend of lower precision), with or without a shorter word, is the way down inside the family |
| k ≥ 3 wires | the family | 11 values of k need 3.46 bits; the record holds 3 wires by folding k3 into the data | measured. Below 3 needs k folded into wires whose value the arithmetic then has to ignore |
| m ≥ 7 | the family at this precision | m sets the series parameter, at most 2^-(m+1); at m = 6 the cubic term needs 6 bits instead of 3 and the square 13 instead of 11 | argued from the 37 → 36 step (m 8 → 7: MAIN's rows got cheaper by about 50 Toffolis, by the row prices of section 1.3, and the circuit still rose by 44); priced in section 3 |

**The family floor is the place to look.** 36 = 7 + 3 + 24 + 2 says where a wire can
come from: the field (one fed bit fewer), the exponent (3 wires idle for 31,250
instructions), the divisor (m = 6), the carries (no). Section 3 prices each.

research.md's "29 to 31 wires at the moment the phase is applied" (the routed word plus
k is injective) is true as a count. The record is already on that road: it measures
three divisor wires away at the start of END and runs its undo on 33 data wires
(section 1.2). How much further END could go I did not decode; the binding stretch for
Q is MAIN forward, where the divisor is in use and the field is 24.

### 2.2 Rotations

| Floor | Holds for | Argument | Status |
|---|---|---|---|
| ≥ 19 rotations per shot | any circuit | the 3,133,452 tolerance intervals are pairwise disjoint mod 1 (smallest gap 2.28e-11 turn), so that many distinct phases are needed; a shot with m rotations and any number of Clifford and T phases reaches at most 8·2^m values; 8·2^18 = 2,097,152 is too few. A conditional rotation does not help: the bound is per shot, the price is the mean | proved **[floors.py]** |
| rotation charge ≥ 124.62 Toffoli-equivalents | any circuit | 19 rotations at the largest margin there is, tol(max_x) = 3.3672e-11 turn | proved, given the verifier's price **[floors.py]** |
| **cost ≥ 22 × 124.62 = 2,742** (757× the reference) | any circuit | the two above | proved; the only proved floor on the cost, and useless |
| word length L ≥ 34, so ≥ 31 rotations | a positional word: bit j gets 2^-j turn, 2^-1 to 2^-3 free | at L = 33 no rounding of the target fits the tolerance (first failure x = 3,133,069) | computed **[floors.py]** |
| charge ≥ 216.91 (L = 35, 32 rotations) | positional, power-of-two angles, an ideally rounded word | best margin per L over all x: L = 34: 4.59e-12 turn, 218.87; L = 35: 1.91e-11, **216.91**; L = 36: 2.64e-11, 221.75; L = 37: 227.79 | computed **[floors.py]**. For any scheme with 31 or more rotations the bound is 206.4 (31 rotations at the full margin) |
| the record: 235.84 | | 33 rotations, m = 3.19e-12 | measured |

The record is 14.1 above the ideal 36-bit word and **18.9 above the positional floor:
1.13% of C is all the rotation side holds**. research.md's 216.9 is confirmed to the
digit. Fewer than 31 rotations means bits that are not digits of the phase; each such bit
has to be computed, and an AND plus a rotation (8.15 before its undo) buys less than a
division row does (25.4 for a full digit).

### 2.3 Toffolis

| Floor | Holds for | Argument | Status |
|---|---|---|---|
| none above zero | any circuit | a circuit of CX and rotations alone computes any phase; it needs of the order of 2^22 rotations | proved that no Toffoli bound exists without a rotation bound beside it. research.md quotes ≥ 110,416 for Toffoli-free circuits from a public note; I did not check it and nothing here relies on it |
| ≥ n − 1 Toffolis for an n-bit add | any row that adds a held n-bit operand into a window | the carries of an n-bit addition have multiplicative complexity n − 1 (Boyar and Peralta; from memory, not re-read tonight) | proved for one add in isolation |
| MAIN forward ≥ 22 digits × 7 = 154 | the family at m = 7 | one add of the 7-bit divisor per quotient digit | argued; the record's 171 is 17 full rows of 8 and five tail rows on a shrinking window (29) |
| forward pass ≥ about 600 | the family | sum of rows × width per stage; the record's stages are at or within a Toffoli a row of n per add | argued, not a bound: the arithmetic's settings (digits, guard bits, m) move it, section 3 |
| undo ≥ forward | in-place designs with enough carry wires | the undo of an in-place add is an add; its carries are new values and cost an AND each | **conjectured**, and I would not lean on it: NORM's undo already beats NORM by 12.5, because conditional gates are priced by how often they fire |
| **in-family floor at 36 qubits: 36 × (607 + 133 + 607 + 216.9 + 1.1) = 56,340** (−6.3%) | the family, an undo at the forward price, rotations at the positional floor | the rows above | conjectured. At 35 qubits the same C gives 54,775 (−8.9%), at 34: 53,210 (−11.5%) |

What the floors say together: the proved floors are far away and say nothing; the
argued in-family floors leave **6% at this width and about 3% per wire below it**. A
result outside that range needs a design that does not hold a divisor, an exponent and a
whole quotient at once, and section 3.3 finds none that prices.


## 3. The algorithm families

Costs are Q × C with C = Toffolis + 235.84 (rotations) + 1.13 (T) unless a line says
otherwise; "gain" is against 60,127.78; the reference is 2,076,774.23. Every cost below is
a **prediction**. Session-days are days of one Phase 2 session.

| | Family | Starts from | Predicted cost | × reference | Gain | Chance | Days | First experiment and the number it should show |
|---|---|---|---:|---:|---:|---:|---:|---|
| **A** | The record's design as our own generator | our own instruction-level generator; the design read from `19ac00a3` (Apache-2.0 bundle) and the ThemBones generator (Apache-2.0) | 60,130 to 60,560 at parity; 61,300 with our own plainer undo | 33.9 to 34.5 | 0 to +2% (the base for B, C, D) | 0.6 for parity in 8 days, 0.85 within 2% | 6 to 8 | one division stage as a toy generator: 8.00 Toffolis a full row forward on 2 scratch wires, ≤ 10.25 back on 3 |
| **B** | The undo at the forward price (on A) | A, and a solver on the undo's row | 57,020 to 59,590 | 34.9 to 36.4 | −0.9% to −5.2% | 0.4 for ≥ 1.8% | 4 to 5 | minimal expected Toffolis of a row of MAIN's undo on 3 scratch wires: < 10.25, or a proof that it is 10.25 |
| **C** | 35 qubits (on A): a 23-wire field, or m = 6 | A, and D's model for the arithmetic | 57,650 to 60,030 | 34.6 to 36.0 | −0.2% to −4.1% | 0.4 | 5 to 7 | synthesise the two 8-input functions that give two early quotient digits from the divisor and a third digit (section 1.6): ≤ 12 ANDs each. And in the model: 15 fed dividend bits instead of 16, angles re-solved: worst error ≤ 1.0 of tolerance on every x |
| **D** | Joint search of the family's arithmetic on an exact integer model | our own integer model; the specification is ThemBones' `invsqrt_sw_model.py` and generator docstrings (Apache-2.0) and the record's own word bits | 58,320 to 59,530 at 36 qubits | 34.9 to 35.6 | −1% to −3%, and it decides C | 0.45 for ≥ 1% | 6 to 9 | the model gives the record's margin, 58,803,256 units at x = 484, on every x; then a one-step sensitivity table with at least one step that passes and saves ≥ 15 Toffoli-equivalents |
| **E** | The wide, cheap branch at 37 or 38 qubits | the ThemBones generator (Apache-2.0) rebuilt as ours, with the record line's repairs | 59,830 to 61,640 | 33.7 to 34.7 | −0.5% to +2.5% | 0.25 to beat the record | 6 to 8 | `68eb8c13`'s stages with deferred repair in MAIN's undo: ≤ 1,330 Toffolis at 39 qubits |
| F | One carry wire per row | A + solver | 70,360 with the known adder | 29.5 | +17% | 0.05 | 1 (inside B) | a MAIN row pair on 1 scratch wire at ≤ 20.4 Toffolis (today 18.25 on 2) |
| G | m = 6: a 6-wire divisor | D's model, then A | 59,510 to 61,610 | 33.7 to 34.9 | −1.0% to +2.5% | 0.2 | inside C and D | model: the cubic term at 6 bits; HO forward ≤ 85 |
| H | Rotation charge to the positional floor; non-positional features | D's model and LP | 59,450 to 59,950 | 34.6 to 34.9 | −0.3% to −1.1% | 0.3 | inside D | LP on a 35-bit window: margin ≥ 1e-12 turn |
| I | A small table for the correction (in place of DIV2 or HO) | D's model | unknown sign, ±3% | | | 0.1 | 1, inside D | model count: table rows needed for HO's 11-bit square |
| J | Outside the family: Newton, table + Horner, a direct 1/√ recurrence, the full root as divisor, an out-of-place word | | 63,850 to 117,500 | 17.7 to 32.5 | +6% to +95% | < 0.01 | none | priced in 3.3 |

### 3.1 What the family is, in terms that price it

Every circuit since Nov 12 is a chain of **in-place digit recurrences**: normalize x to
n = x·4^k; take a short square root in the wires of n (the divisor d); turn what is left
of n into a correction factor (the record continues the root to 13 bits below its leading
one, divides once by d, and adds second- and third-order terms); divide by d, 22 digits;
route the digits by k onto rotation wires; undo. Three facts price everything:

1. **A digit costs the width of the divisor.** A row adds the divisor into a window:
   n + 1 Toffolis for n divisor bits forward, about 1.28 times that back. So the long
   division is done by the *shortest* divisor that works (7 bits), and all precision
   beyond it is pushed into the dividend through a series in a parameter of size
   2^-(m+1).
2. **Nothing is held twice.** The quotient replaces the dividend bit by bit; the root
   replaces the top of n. Any algorithm with a multiplication, a table word or a second
   iterate holds an extra register of 13 to 26 wires, and a wire costs 46.4 Toffolis.
3. **The undo is paid, not free.** In-place rows destroy their operands, so erasing by
   measurement has nothing to check against; the undo's row recomputes.

### 3.2 The families worth a session

**A. The record's design as our own generator.**
The idea: write the 36-qubit design instruction by instruction on kickmix's builder, with
an exact integer model beside it (`model --x`), each stage checked against the public
file's own wire values at its 17 cuts. No public generator exists for the 36- and
37-qubit files (public.md section 7), so this is not a transcription: NORM, ROOT, CENTRE
and the family's arithmetic are specified by the ThemBones generator; the two-wire row,
the long root, the short higher-order stage, the 4-wire router and the conditional undo
have to be read out of the scan (`runs/invsqrt/pubscan/19ac00a3612d.ops.tsv`). The
undo half is its own design on re-coded data (section 1.2), not the forward pass run
backwards, so it is read separately or replaced by our own.
Starts from: our own code. Sources: `19ac00a3612d` (Aaron Flouro's bundle, Apache-2.0
NOTICE; credits in `credits/invsqrt/19ac00a3612d.md`), `danishlynxthembones/
vqcc-thembones-milestone-generators` (Apache-2.0 LICENSE and NOTICE,
`credits/invsqrt/src-thembones-generators.md`).
Predicted cost: parity. 36 × (1,433 to 1,445 + 237.0) = 60,130 to 60,560, ratio 34.3 to
34.5, chance 0.6 within 8 days. With the record's forward pass and an undo of our own
that has not found all of the record's conditional tricks (+30 Toffolis):
36 × 1,703 = 61,300 (+2%), chance 0.85. On the way, a first whole circuit with plain
rows: 41 × (1,480 + 237) = 70,400 (range 65,500 to 76,400).
First experiment: a toy generator of one division stage (7-wire divisor, 24-wire field,
17 full rows) under `vqk profile`: 8.00 Toffolis a row forward on 2 scratch wires,
≤ 10.25 back on 3. If our forward row needs a third wire, or the row back more than 11,
the row has not been understood yet.
Effort: 6 to 8 days to parity. Risks: the undo half is the long pole: it runs on a
re-coding of the state that END produces (33 data wires), its rows are 24 Toffolis as
written in six conditional clusters, and reading it and HO may take longer than the
rest together; a
row that passes 64 shots per x and is wrong on a rare outcome pattern (conditional
clusters fire as rarely as 1/16, and nest); the margin trick (one CX pair, public.md 5.5)
must be reproduced or the rotations cost 3.3 more.

**B. The undo at the forward price.**
The idea: the premium of section 1.3 (86.3 Toffolis) is the cost of erasing the undo's
carries on three wires. Three routes. (1) A solver on the undo's row: the row is a
fixed function on 8 + 7 + 3 wires plus the forward row's 7 outcome bits, small enough
for a search under conditional pricing (it is a pebbling of a chain of 8 carries with 3
pebbles, where a measured pebble costs a re-computation with probability 1/2); the
public rows look hand-made. (2) Where a stage's
data is under the plateau there is room for more carry wires inside 36, and every carry
that can stay live to the top of its row is erased for free: DIV1 forward runs at 27 to
35 live wires (mean 32.5) and DIV2 at 29 to 34 (mean 31.6) (public.md 5.1). Their undos
reach 36 (for 403 and 323 instructions) and DIV1's still pays +32.5; whether it already
spends the spare wires on this is the first thing the decode has to say. (3) Deferred and
guarded repair as a pass over the whole generator instead of three hand edits (the edits
of Dec 1 were worth 12.6 Toffolis).
Predicted cost: half the premium, 36 × (1,670.2 − 46) = 58,470 (−2.75%); range from
−15 Toffolis (59,590, −0.9%) to the whole premium (57,020, −5.2%).
First experiment: the solver on one row of MAIN's undo. It should show < 10.25 expected
Toffolis on three scratch wires; each Toffoli off that row is 14 Toffolis over MAIN's
full rows (0.84%). A proof that 10.25 is minimal for three scratch wires kills route 1
and leaves routes 2 and 3 (about 1%). The same search on two scratch wires prices what
35 qubits would cost the undo.
Effort: 4 to 5 days after A. Risks: zero failures on the private draw: every conditional
repair must be proved over all outcome patterns of its block, not sampled.

**C. 35 qubits.**
The idea: 36 = 7 + 3 + 24 + 2 in MAIN forward (section 1.2), while the undo already runs
on 33 data wires. So one data wire fewer in the forward pass gives 35 qubits with the
undo either keeping its three scratch wires (if its data shrinks too) or going down to
two (priced by B's solver). **The first lead is measured** (section 1.6): from row 4 on, two
field wires (the digits of rows 2 and 3) are functions of the divisor and the digit of
row 4 on every x. One of them measured away after row 4 and rebuilt at END makes the
forward field 23 for rows 5 to 22. Priced: the function once at END (10 to 25 Toffolis,
unsynthesised); rows 1 to 4 still need the wire (0 to +32: at worst those four rows on
the one-scratch adder); END at 35 wires (+10, a guess); and the undo, which at 35
qubits either drops to two scratch wires (B's solver prices it; I guess +25 to +40) or
drops a second wire by the other function (+10 to +25). In all +35 to +100 against a
break-even of 47.7: **about break-even**, like every trade on this frontier, unless the
functions synthesise small. Also to read: what END's re-coding does (section 1.2) and
whether it can happen before MAIN instead of after it. Then, term by term:
- *The field, 24 → 23.* The field is 8 remainder wires and 16 fed dividend bits; one fed
  bit fewer makes it 23 in every forward row, and the undo's 23 can follow to 22. It costs precision in
  the dividend (2^-29 relative instead of 2^-30) at a design that already uses 99.88% of
  its tolerance, so it needs the angles and the rounding re-solved, perhaps one feature
  bit. If it passes, a row and perhaps a rotation go with it: C falls.
- *The divisor, 7 → 6 (m = 6).* MAIN's and DIV2's rows get one Toffoli cheaper (about
  −50 and −20 over both directions) and the series gets longer: the square of the
  parameter to 13 bits and the cube to 6. The 37 → 36 step did the same thing one bit up
  (rows about −70, total +44, so the series cost about +114); I expect +30 to +90 net.
  Break-even is +47.7.
- *The exponent, 3 → 2.* Three wires idle for 31,250 of 35,426 instructions are the
  obvious target and I found no route. They are not dirty ancillae a carry can use: a carry
  written onto a busy wire cannot be measured away, and uncomputing it is the 2n adder.
  They cannot be measured and rebuilt: k is not a function of anything else on the
  wires. Folding k into the zero low bits of n fails on a count (a wire that is data
  when k = 0 and storage when k ≥ 1 needs a controlled operation per wire to keep the
  arithmetic from consuming it). A session should not start here.
- *The carries, 2 → 1.* Family F: priced out.
- The other phases that touch 36 (NORM at instruction 319, HO, END with its four
  rotation wires) are layout; I allow +10 to +30 Toffolis for them.
Predicted cost: 35 × (1,647 to 1,715) = 57,650 to 60,030 (−4.1% to −0.2%); the middle,
35 × 1,685 = 58,980 (−1.9%).
First experiments: (1) synthesise the two 8-input functions of section 1.6 with their
65 free patterns: ≤ 12 ANDs each puts this route at +35 to +60, worth building; over 25
kills it. (2) In D's model,
feed 15 bits and re-solve: the worst error must stay ≤ 1.0 of the tolerance on every x
with a margin of at least 1e-12 turn. If neither comes through, C is m = 6 alone and its
chance drops to 0.2.
Effort: 5 to 7 days after A. Risks: the margin (it prices all the rotations: a tenth of
today's margin costs 15.3 Toffoli-equivalents); a 35-wire END.

**D. Joint search of the arithmetic on an exact integer model.**
The idea: the family's settings were reached one hand step at a time (m 8 → 7, the root
8 → 13 bits, the tail schedule, one CX pair for margin). With an integer model that
reproduces the circuit's phase word on every x, an LP for the angles and a row-price
table measured from the record (section 1.3), each variant is a seconds-long experiment:
digits and guard bits per stage, the tail schedule, m, the root's depth, the window
(35 or 36 bits), the dividend's fed bits (this is C's experiment), feature bits (an AND
and a rotation, 8.15 before its undo, against 25.4 for a digit), a small table for the
higher-order term.
Starts from: our own model code. The specification is public and licensed: ThemBones'
exact model and generator docstrings (Apache-2.0) for the 39-qubit chain, and the record's
own word bits (the wire a rotation acts on, read for every x by a scan tool) for the
36-qubit chain.
Predicted cost: −1% to −3% at 36 qubits (58,320 to 59,530), from: one digit row is
1.52%, one DIV2 row about 1%, the margin 0.28% per doubling, the rotation floor 1.13%.
First experiment: the model reproduces the record's margin (58,803,256 units, worst
x = 484) and cost on every x. Then the one-step sensitivity table. It should show at
least one step that passes on every x and saves ≥ 15 Toffoli-equivalents (0.9%). If
every one-step saving fails, the record is locally tight and only m, the root's depth
and the table are left: two more days, then stop.
Effort: 3 to 4 days for the model, 3 to 5 for the search and the first variant built on
A's generator. Risks: the decode of the 36-qubit arithmetic (DIV1 as the continued root,
what DIV2 divides, the higher-order merge) is the same unknown A has; a variant that
wins in the model and loses in rows the price table got wrong.

**E. The wide, cheap branch.**
The idea: the 39-qubit file `68eb8c13` runs 93 Toffolis fewer than the record (1,339.87)
because its two correction divisions keep a carry bank and undo at the forward price. It
has a public generator (its ancestor `c639a045`), so it can be rebuilt exactly, quickly.
Take one or two wires off it with the record line's own means (the 4-wire router, the
two-wire row only in MAIN) and add deferred repair to MAIN's undo.
Predicted cost: 38 × (1,345 + 236.8) = 60,110 (parity) to 37 × (1,380 + 237) = 59,830
(−0.5%); if the wires cost what the public paid, 61,640 (+2.5%).
First experiment: the rebuilt 39-qubit stages with deferred repair in MAIN's undo:
≤ 1,330 Toffolis at 39 qubits (61,100).
Effort: 6 to 8 days. Risks: it is the trade the field already walked (39 → 37 → 36); the
frontier is flat there by construction.
Why it is on the list: it is the second generator line, with a licensed public generator
under it, if A's decode stalls.

### 3.3 Outside the family, priced from first principles

The brief asks for at least one redesign priced from nothing. Six, each at its most
generous:

| Design | Smallest Q I can argue | Toffolis at that Q | Cost | Against the record |
|---|---:|---:|---:|---:|
| Newton on a seed (the baseline's method) | 74: n (22), the iterate (26), one product (26) | two truncated 26 × 26 products an iteration, 338 each way: 1,352 | 74 × 1,588 = 117,500 | +95% |
| Table + Horner (the 62-qubit line) | 61: n, a 26-bit accumulator, a 13-bit coefficient; the public line is at 62 | measured: 1,213.87 | 93,555 (measured) | +56%. To tie at 62 it needs C ≤ 969.8, 675 Toffolis in all beside its 41 rotations |
| A direct digit recurrence for 1/√n | 65: n (22) cannot be consumed, the result (j), n·y (28 − j), a residual (10), k, carries | 26 rows adding a 26-bit operand, both ways: 1,404 | 65 × 1,640 = 106,600 | +77% |
| The root to full precision, then a division by it with rows truncated from below | 55: the field plus a 26-bit divisor in place of a 7-bit one | 26²/2 = 338 forward for the division, against DIV2 + HO + MAIN = 367: no saving | 55 × 1,670 = 91,860 | +53% |
| The long root (14 bits) as the divisor, first-order correction only | 36 | rows of 15: MAIN 390 and two 13-digit corrections 390 forward, against 367 | 36 × 2,553 = 91,900 | +53% |
| An out-of-place word with a measured undo | 50: x-derived state (22), the word (26), two carries | forward ≥ 607, END 133, and an erasure I price at 300 though free erasure needs every AND's operands live | 50 × 1,277 = 63,850 | +6%, on an erasure price I do not believe; honestly it is the 62-qubit line |

What is the smallest number of live qubits any correct circuit can get away with? 22, in
principle, at exponential cost (section 2.1). The cheapest circuit near a given width,
as far as anything known or priced here goes:

| Width | Cheapest known or priced | Cost |
|---:|---|---:|
| 22 to 33 | nothing that is not exponential; the family at Q < 34 needs two of the four terms of 7 + 3 + 24 + 2 to shrink | none priced |
| 34 | family C twice (a 23-wire field and m = 6): 34 × (1,730 to 1,790) | 58,800 to 60,900, a prediction |
| 35 | family C | 57,650 to 60,030, a prediction |
| 36 | the record | 60,127.78, measured |
| 37, 39 | public files | 60,639.94, 61,696.22, measured |
| 48 and up | designs that keep x | 63,850 at best, 93,555 measured at 62 |

research.md's claim that Newton, Horner, wide tables, CORDIC and digit-recurrence 1/√
are closed **stands**, and for a sharper reason than "they hold several 26-bit
registers": a second register of w wires has to save 46.4·w Toffolis, and the whole
forward pass of the record is 607.

### 3.4 Ideas inside the family that I looked at and dropped tonight

- **A table for the top quotient digits** (start MAIN at row 8 from a lookup on d): MAIN's
  22 rows are already the low 22 digits; the top of the word comes from the dividend's
  constant. Nothing to replace.
- **Pipelining DIV2 into MAIN digit by digit** to shrink the field: two remainders live at
  once, field 32 instead of 24.
- **Erasing the top quotient digits** (they are nearly functions of d): the rows that made
  them also made the remainder the later rows start from; nothing is freed while MAIN
  runs.
- **Rows out of place at the turn-around** (compute, rotate, erase at half price): a
  multi-bit value measured away is repaid with probability 1 − 2^-bits, so only single
  bits get the half price; the record's tail rows already use what there is.
- **Parking a MAIN wire by a quadratic rebuild**: none exists on the scanned inputs
  (section 1.2).

## 4. The ranking

Expected gain per week = chance × gain / effort, in percent of the invsqrt cost per
session-week (5 days). A is the base of B and C, so they are scored as chains.

| Rank | What | Chance × gain | Days | Per week |
|---:|---|---|---:|---:|
| 1 | **D**: the integer model and the joint search | 0.45 × 2.0% = 0.90% | 8 | 0.56% |
| 2 | **A, then B, then C**: the generator, the undo, 35 qubits | 0.6 to 0.85 × (0.4 × 2.75% + 0.4 × 2.0%) = 1.1% to 1.6% | 7 + 5 + 6 = 18 | 0.32% to 0.45%. A alone returns nothing and is the base of B, C and of every variant D finds |
| 3 | E: the wide branch | 0.25 × 0.5% = 0.13% | 7 | 0.09% |
| | F, G, H, I | single experiments inside B, C and D | | |
| | J | none | | |

**The two that go first: the A chain and D.** They are the two halves of one asset, an
own generator and an own exact model of the 36-qubit design, and they split cleanly: A
owns the instructions (rows, carries, the undo, the layout), D owns the integers (what
each stage computes, the margin, the settings). D's model is A's `model --x`; A's
generator is what D's winning variant is built on; C's kill experiment runs in D within
days. Once A exists, B is the best line on the list (1.1% a week), so brief 1 goes A,
then B's solver experiment, then C. Brief 1 is the A chain because it is the one I would
carry on with: tonight's context is the circuit's rows and wires. Brief 2 is D.

**Why the top of the ranking is not a redesign from outside the family** (PLAN.md section
2 asks for the reason). Three measurements:

1. Outside the family nothing prices within 50% on honest assumptions (section 3.3),
   and the reason is the cost function itself, not a lack of ideas: Q × C makes a second
   register cost more than the record's whole forward pass saves.
2. Inside the family the public frontier is flat (36, 37 and 39 qubits within 2.6%), so
   more trading of wires for Toffolis gives nothing. What moves a flat frontier is a
   change in the row or in what the plateau holds: the undo premium (5.2%), a 23-wire
   field or a 6-wire divisor (2.8% each less their price), the settings. Those are
   structural, at the level of the row, and they are where the field cannot follow by
   patching: twelve days of public work since Nov 20 moved the 36/37-qubit line by 1.4%
   (60,955 to 60,128).
3. Nobody has published a generator or a model of the 36-qubit design. The public files
   are netlists edited gate by gate; B, C and D are not expressible as edits. The
   redesign nobody has published is, for this task, the design itself in a form that can
   be changed.

The outlook this supports is PLAN.md's "a few percent": a target of 57,500 to 59,000
(−2% to −4%), 35.2 to 36.1 times the reference. On the board's geometric mean a 3% cut
here is +1.0%.

The briefs: `docs/invsqrt/brief-1-rebuild36.md` (role `invsqrt`: A, then B, then C) and
`docs/invsqrt/brief-2-intmodel.md` (role `invsqrt2`: D, with the kill experiments of C,
G, H and I).

**Not worth a session, and why:**
- J (anything that keeps a second register): priced at +6% to +95%.
- F (one carry wire): +17% with the known adder; the only open form of it is one solver
  question inside B (a row pair on one scratch wire at ≤ 20.4 Toffolis).
- H alone (rotations): the whole side holds 1.13%; it belongs to D's LP.
- The exponent's three idle wires: no route found (section 3.2, C). Worth an hour of a
  fresh mind, not a lane.
- More gate-level polish of the public netlist: the field does it daily and for free; our
  rules forbid submitting an edited netlist anyway.

## 5. For Jake

1. **How exact must the rebuild of the record be?** CLAUDE.md: "a public netlist we build
   on is first rebuilt as our own generator that emits it exactly." There is no generator
   for `19ac00a3`, and a byte-exact one means reproducing 35,426 instructions of hand
   edits, including 48 Toffolis that never run. Brief 1 instead writes our own generator
   of the same design, checked value for value against the public file at its 17 stage
   cuts on every x and held to its cost per stage; it emits a different netlist that we
   never derived by editing theirs. **Recommendation: accept value-exact at the cuts and
   cost parity as the rebuild; credit the four sources as now.** I took this decision for
   the briefs; say so if you want byte-exact (add about 3 days, and little is learned).
2. **The licence chain of the record.** `19ac00a3` is in Aaron Flouro's bundle under an
   Apache-2.0 NOTICE that credits Shieh, goodpjw2008 and maoxin123. maoxin123 states
   Apache-2.0 in the notebook text. Shieh's own notebook could not be read (403); his
   edits reach us through the bundle and through goodpjw2008's notes, and the catalogue's
   evidence for his notebook is the Kaggle default footer. **Recommendation: fine to
   build on the design** (we re-implement, credited); if you want one more check, open
   Shieh's notebook page in a browser and read its licence line.
3. **Score against safety on the margin.** The record uses 99.88% of the tolerance at its
   worst x, and C and D will push the same way. The phase is the same on every salt
   (measured), so the margin carries no private-draw risk: it is exact over all x. The
   private-draw risk in this task is elsewhere: a conditional repair that is wrong on an
   outcome pattern too rare for 64 shots per x (the record nests conditions to 1/16;
   public deletions of "never-firing" gates have failed on the board). **Recommendation:
   no margin reserve; instead a rule that every conditional block is proved over all its
   outcome patterns (kit request 2), and the safety pick of the two finals is the
   candidate with the fewest nested conditions, not the widest margin.**
4. **How many lanes for invsqrt.** The outlook is 2% to 4% here (+0.7% to +1.3% on the
   board) against 10% to 30% for DQI. **Recommendation: two sessions for the first week;
   review at A's parity milestone (day 6 to 8). If A is at parity, keep one session on
   B and C and release the other; if not, keep only the model session.** The single-task
   prize does not change this: the board leader's lead over the public frontier (35
   against 33.62, 4.1%) would be an 11% cut if it all sat in invsqrt, beyond the
   conjectured in-family floors at 36 and 35 qubits (6.3%, 8.9%), so I do not expect it
   to.
5. **The Boyar–Peralta bound in section 2.3 is from memory.** It is not relied on for a
   decision; flagging it because the brief asks that every floor be checked.

## 6. Kit requests, in order of need

1. **The solvers.** None is installed: no `kissat`, `cadical`, `abc`, mockturtle, HiGHS
   binary or OR-Tools (checked tonight; scipy's `linprog` has HiGHS built in and is
   enough for the angle LP). B needs a SAT solver (CaDiCaL or kissat) and an exact
   synthesis driver for a reversible block with measurement and conditional pricing:
   inputs a truth table on ≤ 20 wires and a scratch budget, output the instruction list
   with the fewest expected Toffolis.
2. **Outcome control in `vqk verify` and `vqk trace`**: `--outcomes zero|one|seed`, and
   per-block enumeration (all 2^n outcome patterns of the measurements inside a marked
   region, n ≤ 16). The proof that a conditional repair is right on every pattern, which
   64 shots per x do not give.
3. **Per-x output from the invsqrt verifier**: `--margin-out` (error and tolerance of
   every x) and `--state-at <instruction> --wires ...` for every x (the 2,048-input scan
   cannot prove a dependency or check a model on the whole domain). D's first milestone
   needs the wire each rotation acts on for all 3,133,452 x; until then D writes it as
   `gen/invsqrt/wordscan.cc` on the kit.
4. **`vqk profile --per-op` and `--cuts`** (public.md's requests 1 and 2):
   `gen/invsqrt/pubscan.cc` and `docs/invsqrt/tools/phases.py`, `peak.py` do this now;
   the three tasks all need it for files without marks.
5. **Conditional Toffolis by firing probability in `vqk profile`**, per region (the table
   of section 1.3), and where a region's outcome bits are used (public.md's request 10).
6. **A circuit diff** (`vqk diff`), for A's stage-by-stage comparison with the public
   file.
7. **`./ev run --threads`** passed through to the queue, so a rung-2 invsqrt run asks for
   4 threads and does not wait behind DQI's 14 GB jobs.

## 7. What changed against research.md and the Phase 1 brief

| Earlier statement | Tonight | Verdict |
|---|---|---|
| "36 qubits are 22 for x + 4 for k + 10 of work space" (research.md 1) | 7 divisor + 3 exponent + 24 field + 2 carries during the plateau **[peak.py]** | replaced |
| Width tools: conditionally clean ancillae, dirty borrowed carries, stash-and-rebuild, cubic parking (research.md 3.2) | the exponent's idle wires are not recomputable and cannot hold a measured carry; no MAIN wire is quadratic in the others; but two early quotient digits are exact functions (degree up to 7) of the divisor and one more digit on every x **[statescan]** | stash-and-rebuild applies to those two wires, at about break-even as priced; the rest of the list does not apply to the plateau |
| "Pay the correction divisions only once" (research.md 4.2) | no digit of DIV1 or DIV2 is held during MAIN: the field is the dividend alone | already so in the record |
| "Use the root's own recurrence for the first correction" (research.md 4.1) | the record's DIV1 is that (public.md 5.6) | already so |
| Rotations: positional floor 216.9 at L = 35, counting bound 19, charge 124.6 | 216.91, 19, 124.62 **[floors.py]** | confirmed by our own calculation |
| Q floor "29 to 31 at the phase point" | true as a count, does not bind: the divisor stays (section 2.1) | kept, with its limit |
| Outlook "a few percent", width is the lever (PLAN.md section 5) | 2% to 4%; the levers are the undo premium, one wire, the settings, in that order of size | confirmed, with the undo added |
| "Rank 2: width 36 → 35, −1% to −3%" | −0.2% to −4.1%, chance 0.4, by a 23-wire field or m = 6; the undo already runs on 33 data wires | kept, mechanism changed |
| "The inverse half mirrors the forward stages" (the 39-qubit generator's docstring, taken over by research.md 5.1 and by the phase names of public.md 5.1) | in the record the undo of MAIN works on a re-coding of the state made in END: 33 data wires, three scratch wires, values not in the linear span of the forward pass's **[scan]** | the stage names stand as a cut of the Toffolis; "mirror" does not describe the 36-qubit undo |
| Newton, Horner, tables, CORDIC, 1/√ recurrence closed | priced from first principles at +53% to +95% (section 3.3) | confirmed |
