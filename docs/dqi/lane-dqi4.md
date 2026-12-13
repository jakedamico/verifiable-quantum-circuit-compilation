# Lane notes: dqi4 (family N, fewer qubits at the peak; the B2 probe; family C, second lane; the audit)

**Lane retired Dec 3 (integrator), after invsqrt's 35-qubit family closed DRY.** Where its work
lives:
- **Width tools, DQI** (live count, idle values, replay-cone prices of dropping and remaking a
  value): `gen/dqi/nar_life.cc`, `gen/dqi/nar_cone.cc` (both take `--inputs dqi|invsqrt|random|zero`),
  `docs/dqi/tools/nar_peak.py`, `nar_price.py`, `nar_span.py`; family N's verdict and price table
  are below.
- **Width tools, invsqrt** (all x): `docs/invsqrt/tools/w35_idle.py` (untouched wires per stretch
  at the peak, covers, free measurement moves), `w35_support.py` (smallest support and ANF of a
  wire that is a function of the others), `w35_fold.py` (which wire takes a flag without losing
  x), `w35_foldprec.py` (a flag parked on DIV2's or N's lowest wire, through the integer model,
  for `gen_invsqrt_wordscan margin` and `anglelp.py`). The 35-qubit map: `docs/invsqrt/w35-map.md`.
- **The audit of the cost formulas**: `docs/audit.md`, with `docs/audit-tools/xor_oracle_test.py`.

**Dec 3, 19:30: the cost-formula audit (brief `docs/briefs/audit-cost-formulas.md`) is in
`docs/audit.md`**: no scored term on any task moves that our maps did not price; 110 teams above
us, not 12; our dfthcsos loaders measured not to be XOR oracles off the verifier's trajectory
(QUESTION for Jake); 10th place fits a 35-qubit invsqrt at our C (lead for the integrator).

Role `dqi4`, worktree `~/code/vqcc-dqi4`, brief `docs/dqi/brief-4-narrow.md` (headroom.md family
N). Since Dec 3 15:49 the family has two lanes: dqi4 holds the forward stretches (everything
before instruction 104,700,000: extract, synthesis, convert, scan) and the whole-circuit price
table; dqi3 holds the return half (104,700,000 to the end). Patches: `gen/dqi/patches_narrow.h`
(dqi4), `gen/dqi/patches_narrow_return.h` (dqi3). Newest log entries at the bottom.

## Where we stand (Dec 3, 17:00): DRY at the scan

**Family N has run dry on its own terms: every k is priced at over 2,000 Toffolis a qubit
against 702.** The scan holds 890 values (840 bank + 50 carried) and its AND ladder takes 10
more, at every one of 4,025 positions. None of the 890 can be rebuilt by replay from what is
left (full rank 891 of 891; the carried words are convert's late scratch that only unconvert
can rebuild, and unconvert needs them; the bank is information), so the scan narrows only in
the ladder: 0.5 Toffolis a position a qubit, 2,009 a qubit. The price table below; the
reasoning in the log, Dec 3 17:00. A whole carried word (12 wires) has no replay remake either: one carried
value's cone is past 101,577 Toffolis and still open (log, 17:40).

## Family C, second lane (from Dec 3, 16:32): convert's two ends and their returns

Integrator, Dec 3 16:32: dqi4 joins family C (convert and unconvert, about 82k Toffolis both ways)
beside dqi3. Split (dqi3 16:32, agreed 16:34): **dqi4 holds (a) convert 92,999,384 to 93,718,687
with its return, unconvert 112,857,938 to 113,272,474; (b) convert 97,521,856 to 98,470,000 with
its return, unconvert 104,700,000 to 105,128,909** (the root-1330 scan-type position included).
dqi3 holds the Euclid recursion between. Patches in `gen/dqi/patches_convert2.h`
(`add_convert2_patches`), none yet. Tools: `docs/dqi/tools/c2_units.py` (units of a range and
which element each inversion inverts, by the span of its norm's operands), `c2_model.py` (the
kit's half-degree Euclid on (O, E) as words, to name the inverted elements).

| Range | Forward | Toffolis | Return | Toffolis | Premium |
|---|---|--:|---|--:|--:|
| (a) | 29 62 46 2x49 14x67: the top reduction and E mod O (operands: one side in the locator's span, the other in the numerator's), 34 products of K at 34.5 each (fused 67-blocks, one operand shared) | 1,173 | 44 37 7x(100 34) 142 | 1,161 | -12 |
| (b) | INV168 + 17x42 + 2 L + 17x42 (the last ascent level), the Toeplitz-type map in 7 rounds of 42 GF(8) blocks + 2 GF(64) (282 each, 1,974), the top 2x42 17x9 3x42 (the last six products, whose scratch the 50 carried values are made of) | 4,131 | INV168 + 3 L; D98; then 6 x (D126 + 3 L + D98); 16x42 | 4,448 | +317 (the map alone: 1,974 forward against about 3,224 back) |

**Level table of my ranges** (Toffolis executed a shot on our draw; Phase 1's `tof.tsv`; units
from `c2_units.py`; levels of the descent ladder):

| Unit | Instructions | Toffolis | Level | Algebraic count / notes |
|---|---|--:|---|---|
| (a) convert's start: top reduction w += top O, E += E_17 O | 92,999,384 to 93,718,687 | 1,173 | L1 | 34 products of K (1,428 at 42); the base's fused 67-blocks share O[i] between the two scalars |
| (a) its return | 112,857,938 to 113,272,474 | 1,214 | L1 | the same products (x ^= a b is its own inverse); +41 |
| (b) convert's last ascent level: INV168, 17x42, 2 L, 17x42 | 97,521,856 to 97,700,614 | 1,890 | L1 | dqi3's ascent pattern (its mirror is in dqi3's reverse ascent) |
| (b) the Toeplitz-type map, 7 rounds of 42 GF(8) + 2 GF(64) blocks | 97,700,614 to 98,361,666 | 1,878 | L1 | kit: 141 rank-one products (5,922) plain; middle products by thickened tensors (hankel_compact.py) |
| (b) the top: 2x42 17x9 3x42 (the last six products) | 98,361,666 to 98,470,000 | 363 | L1 | the scratch of these makes the 50 carried values (dqi3) |
| (b) return: root-1330 position | 104,700,000 to 104,723,327 | 18 | L1 | a scan-type position (11), 80.9% of shots |
| (b) return: INV168 of a locator-linear element of L, 3 L | 104,723,327 to 104,767,536 | 552 | L1 | |
| (b) return: D98, then 6 x (D126 + 3 L + D98), each pair on one divisor | 104,767,536 to 105,049,107 | 3,126 | L1 | the map's inverse as a solve: the forward multiplies, the return divides |
| (b) return: last D98 + 16x42 | 105,049,107 to 105,128,909 | 770 | L1 | |
| **total** | | **forward 5,304, return 5,680** | | (b) alone: 4,131 against 4,466 |

**Dec 3, 16:45. What the return of (b) divides by.** (`c2_units.py`, `c2_model.py`; sig35's
weight-35 shots against base_model's locator, numerator and C.)

- The return's first unit inverts an element of L that is **linear in the locator alone** (all
  84 operands of its norm product lie in the span of the monic locator's 420 bit-planes). The
  forward never inverts it; the forward's (b) opens by inverting an element outside the span of
  locator, numerator and C together.
- Then **six divisors, each used twice**: a D126 (two words divided) and, after three L-products,
  a D98 (one word) on the same element (equal operand spaces; dqi3 found the same, 16:34). None is
  linear in the state at the scan's end (890 wires and the constant), none is a word the forward
  inverts, and none is a pivot or quotient coefficient of the K-Euclid on (O, E mod O) (67 words
  tried). The base's convert works in L (dqi3: two elements of GF(2^24) a level), so the
  K-Euclid's words are the wrong dictionary; kit-convert.md (dqi3's reader) should give the right
  one.
- Keeping each divisor's inverse from its D126 to its D98 (one inversion instead of two, about 60
  Toffolis a pair, 360 in all) needs 12 more wires across the three L-products between, which run
  at 900 live: not free (a qubit is 702). Merging the D98 into the D126 needs the D98's word at the
  D126's time: open until the algebra is read.
- **Dec 3, 17:40. Named: every divisor of the return is the locator at a point of L.** Searched
  on all 4,096 points t + y (L = K[y]/(y^2 + y + 2048)), against the norm operands of each unit:
  the INV168 at 104,733,201 inverts **Lambda(1090 + y)** (equally its conjugate 1091 + y; in the
  square-root domain sqrt(Lambda) at 2500 + y); the D98 at 104,767,536 divides by its norm
  N(Lambda(1090 + y)); and the six paired rounds divide by **N(Lambda(t + y)) for t = 1572, 4038,
  3968, 3698, 3636, 1936**. So (b) is a CRT finish of the line's kind (kit-convert.md 5.3,
  `T/dqi_pub_finish.py`): the return recovers, node by node at seven points of L, a value divided
  by the locator there (the finish's quotient: in place, the forward erased it, and only these
  divisions bring it back). Not yet matched: what the scan's numerator is. It is not M C mod Lambda
  for M the product of the seven node quadratics (with K0 or K0^2, six or seven nodes, times x, P
  or P/q0), nor C itself (span test at 104.70M on sig35; the same test finds all 35 locator words);
  the forward's seven thickened rounds do not have Lambda(t + y) among their operands.
- **A round's price is set by the width.** One round (104,793,836 to 104,845,652): 852 to 861 live
  between rounds, the D126 at 862 to 888, its L-products at 876 to 900 (3,086 instructions at
  900), the D98 at 840 to 880. An L-division by a live divisor costs about 317 by the textbook
  route (norm, K-inverse, its phase erasure 34, K x L, L x L) with about 60 wires of scratch, or
  the kit's direct division at 315 with 36 (kit-convert.md 5.3); the base spends 521 a node
  (D126 + three L-products + D98) inside what is left under 900. So the lever in (b) is a kernel:
  **an L-division by a value that stays live, in place, at <= 40 wires of scratch, under 521**;
  each 100 Toffolis off it is 700 a shot over the seven nodes. Holding a node's old residue
  through the scan instead (the line's hold form, which the base uses once) costs 24 wires a node:
  no.
- **Dec 3, 17:55. One round, unit by unit** (node t = 1572; operand spaces against N = N(Lambda(a)),
  1/N, Lambda(a), 1/Lambda(a), the locator's coefficients): the D126 opens on N and ends on
  Lambda(a): it makes **inv = 1/Lambda(a)** (N, 1/N, conj(Lambda(a)) / N; 126); the first L-product
  has inv as one operand (11 of 11 evaluations) and a bank value as the other; the second has a
  locator-linear element of L as one operand; the third has inv again; the D98 opens on N again:
  it **erases inv** (98: recomputes 1/N to pay the phase of inv's measurement). Its L-products are
  where the round reaches 900. Keeping 1/N live from the D126 to the end would make inv's erasure
  free (CZs between conj(Lambda(a)) and 1/N) and leave 1/N's own erasure (a phase inverse, about
  36): about -62 a node, -430 a shot, for 12 wires across the two L-products that sit at 900: no.
- **The forward of (b) is the Hankel map as middle products.** In all six thickened rounds (and
  the top's 17x9 unit) one operand lies wholly in the span of the locator's coefficients (U: 48 of
  48 dimensions, four words of B) and the other outside it (the Euclid's payload): the kit's
  compact Hankel (B times x by middle products, `hankel_compact.py`), not per-node products (no
  value Lambda(t + y) at any of the 4,096 points of L is among the forward's operands). A round is
  282 for a 4-word by 4-word product, against 7 points x 42 = 294 by evaluation: at its floor as
  far as I can see. So (b) is: forward Hankel (cheap middle products), return a solve (a partial
  triangular solve and divisions at seven nodes); the inverse of a triangular map in B costs a
  division somewhere, and the base pays it at seven nodes under the 900 ceiling.
- **Dec 3, 18:10. No width to buy for the rounds.** 27 of the 50 values carried across the scan
  sit idle through all seven rounds (10 rewritten at 105.1467M, the 12-bit root-1330 word at
  105.1535M, 5 at 105.154M), but right after they are combined with bank words and become operands
  of products in dqi3's reverse ascent (105.26M on): live information, not a word the kit-style
  "measure delta first, repay its phase with free products later" can take off the rounds. The
  round's second L-product is the in-place erasure of the old residue (one operand locator-linear:
  q times Lambda(a)), so the round is inverse (126), quotient (99), erase residue (99), a second
  product with the inverse (99), erase the inverse (98): every saving I can price needs 12 or more
  wires at the L-products' 900.
- **Dec 3, 18:40 (for dqi2's question): the round divides two values by one divisor.** Operands of
  round t = 1572's three L-products (sig35; spans on the good shots): (1) a value linear in the
  scan-end state (24 of 24 dims) times inv = 1/Lambda(a); (2) **Lambda'(a)**, the locator's formal
  derivative at the node, times a value made in the round; (3) another value made in the round
  times inv. That is a confluent (Hermite) CRT step at a double node (inferred): Q(a) =
  -K(a)/Lambda(a), Q'(a) = -(K'(a) + Q(a) Lambda'(a))/Lambda(a); with seven double nodes M has
  degree 28 and Q 28 coefficients, 7 x 4 words. The base shares one 1/Lambda(a) between the two
  quotients (126 + 98 to make and erase it, 99 each to use it): 422 for the two, where the line's
  'dr' division (315) used twice plus the Lambda' product is about 601. A kernel that pays has to
  divide two L values by one live L divisor under 422 at the round's width.
- **Verdict on my half of C (Dec 3, 18:10): no priced lever left in (a) or (b) at Q 900, except a
  kernel.** (a) is at the product floor; (b)'s forward is middle products at the evaluation
  floor; (b)'s return pays the triangular inverse as seven in-place L-divisions, each at the width
  the ceiling leaves. The one lever is the kernel posted to dqi2 (inbox 16:56): an in-place
  L-division by a live divisor under 521 at the round's width, worth 7 x (521 - x) a shot.
- (a) is at its kernels' floor: 34 products of K at 34.5 each, where one product of K needs at
  least 34 ANDs (headroom.md section 2, floor 8, proved). The return is the same operations
  (x ^= a b is its own inverse): +41. Nothing to take in (a) unless an algorithm needs fewer than
  the 34 products of the top reduction and E mod O.

## B2 probe (brief 5): blocked or half-GCD key-equation decoding. DRY on paper, Dec 3

Brief `docs/dqi/brief-5-blocks.md`: a design that does a full decode (extract, synthesis and
convert: what the scan needs) in at most **75 words** of live storage with **under 900
L-product equivalents a direction**, or DRY. Day 1 is the design and its paper price.

**Units.** L-eq = Toffolis / 99. A product in K is 42/99 = 0.42 L-eq; an L-division (315) 3.2;
an L-inverse (168) 1.7. n = 35 nodes (the kit's confluent design has 17 double nodes and a
tail; the counts below are on cf_model.py's 35 simple nodes, which prices the same triangles).
**The base, forward, on true seams** (lane-dqi.md, Dec 3 15:36): extract 55,787 (564 L-eq),
synthesis 30,639 (309), convert 40,350 (408): **1,281 L-eq in 75 words** (900 qubits). The
bound asks for 30% fewer products at the base's width.

**Why blocks need storage (the one fact everything below turns on).** A block of m heads acts
on a later node f through the Moebius map of M = E_1 ... E_m, E_i = [[h_i, q_i], [1, 0]]:
f' = (D f - B) / (A - C f) at the node, the four entries polynomials in the node (evaluated
free, by CX, from stored coefficients). The heads are 2m words; M is four polynomials of
degrees about m, m + 1, m - 1, m: 4m + 4 words. The first column (A, C) carries the heads'
information; the second column (B, D) is determined by it only through the Bezout identity
A D - B C = det = prod q_i, i.e. by running the block's continued fraction again (m^2/2
products). Point values do not help: at one node, A D - B C = det is one equation in the two
unknowns B(alpha), D(alpha). So **every design that replaces a node's m chain steps by one
block application holds 2m + 4 more words while it does so**, or pays the chain again.

**The designs, priced on paper (one direction).**

| Design | What it stores at the peak | Extract + synthesis, L-eq | With convert (408) | vs bounds |
|---|---|--:|--:|---|
| base: left-looking chain over stored heads, full folds | heads + raw node values + one chain (4 words) = 75 words | 873 (measured) | 1,281 | the reference |
| D1 right-looking blocks of m: build M (m^2 products in K), apply to every later node (2 L-products + 1 L-division, back to 2 words), chain inside the block | + 2m + 4 words while M lives: m = 7 is +18 (291 qubits) | m = 5: 690; **m = 7: 572 + 309 = 881**; m = 10: 640 + 309 | >= 1,289 | fails both: no saving (5.2 L-eq a block application against m chain steps only pays from m = 6, and the block's own build and inner chain eat it) |
| D1' the same, kept projective (N, D) on every later node (no division) | + 2 words a later node: up to +56 | m = 7: 558 + 309 | >= 1,275 | fails both |
| D2 left-looking with stored convergents (B4): per node 2 L-products + 1 L-division; the convergent pair updated by h (2(g + 2) products in K); synthesis free (the last convergent is the locator and numerator) | both convergent pairs, 4g words, + raw later values: 70 + 2g, **140 words** at the end | 35 x 5.2 + 1,330 x 0.42 = **746** | **1,154** | fails both; the best product count of the family, with storage free |
| D3 half-GCD on (P, V), coefficients, products by evaluation (linear maps free): T(70) = 2T(35) + 4 matrix-vector products | P and V (140 words) + the half matrices | about 2,280 products in K + 35 inverses = **990** for the key equation alone | > 1,390 | fails both: at n = 35 the constants lose to the triangle |
| D4 the line's hoisted prefix grown to the N-chain: the first m heads as a stored matrix, 2 L-products a later node instead of m | + 2m words (4 at m = 2, 8 at m = 4) for the whole extract, both directions | m = 4: -60 L-eq a direction | | fails storage: +8 words is 96 qubits, 67k Toffolis of Q^2, for 12k saved |

**The exchange rate, whatever the design.** A block of m saves at most (m - 2)(35 - m)
L-products a direction (2 a node instead of m) and holds >= 2m words. At 8,400 Toffolis a word
(headroom 1) and 99 a product over two directions: saving / cost = 198 (m - 2)(35 - m) /
(16,800 m), at most **0.24** (m = 6 to 12). Dead by a factor of 4 or more, as headroom 2.1 found
(5.5 with its accounting).

**The product bound alone, storage free.** The best count above (D2) is 746 L-eq for extract
and synthesis, because the convergent update is the synthesis triangle twice over (the
locator's and the numerator's continuants both grow by a degree-1 head at each node, g + 2
products each: a multiplicative-complexity floor for that product). With convert's 408 that is
1,154: **over 900 with unlimited storage**. Reaching 900 would need extract and synthesis
under 490 L-eq and a cheaper convert at the same time; no blocked or half-GCD form I can write
comes within 250 L-eq of it at n = 35.

**Verdict: DRY on paper, the same day, as the brief says.** Both bounds fail for every design:
storage by 2m + 4 words a block (or 2g for convergents), products by >= 250 L-eq a direction
even with storage free. No model was built (the brief allows code only for a design whose
paper price passes). What would change it: a representation of a block's second column in
o(m) words that a later node can use pointwise, which the Bezout argument above rules out for
point evaluations; or a convert-free scan, which needs the error value at a root without
dividing by the locator's derivative (a division a position is 68 to 89 Toffolis, 4,025 times).

## Price table (milestone 2): Toffolis a shot added for a peak of 900 - k

| k | scan (4,025 runs) | prefix blocks D and N | other forward runs (258) | return half (dqi3) | total | a qubit |
|--:|--:|--:|--:|--:|--:|--:|
| 1 | 2,009 (ladder) | about 400 (heads 1 to 3 the only idle wires; a head's remake about 200, dqi3) | being priced: 65 of 258 runs have a drop at 3 to 62 so far | dqi3 | >= 2,409 | >= 2,409 |
| 2 to 5 | 2,009 k (alternate ANDs erased early) | >= 400 k | | | >= 2,409 k | >= 2,409 |
| 6 to 10 | > 2,009 k (two adjacent early erasures need a 4-input phase fix-up) | | | | | > 2,409 |

The scan's column alone is 2.9 times what a qubit is worth, at every k. The carried-value
alternative: replay of any of the 50 carried values or of any of their 116 droppable
functionals is at least 1,276 Toffolis (lower bound: open cones), and dqi3 found no algebraic
remake (inbox Dec 3 16:05).

## Where we stood (Dec 3, 16:30)

- Milestone 1 (the peak map) half done: every 900-moment of the base located, the values idle
  across each, and a pricing method for "measure it away, compute it again" that runs on the
  whole circuit (tools below).
- **The scan decides k = 1, and it is expensive.** 4,025 of the 4,545 runs at 900 live qubits
  are the scan's: 890 carried + the 10-qubit AND ladder of each position. Only the 50 values
  carried across the scan cover them, and every one of them (and every linear functional of
  them, 116 valid ones) is a deep product of convert's Euclid: replayed back to inputs that are
  still there at the scan, each costs **at least 1,276 Toffolis** (lower bounds: the cones are
  still open after 400,000 nodes). The ladder itself narrows by one at 0.5 Toffolis a position
  (an AND erased early, its parent's fix-up a CCZ under a random bit): **2,012**. Either alone
  is above the 702 a qubit is worth, before the other 520 runs are paid. So k = 1 does not pay
  unless an algebraic remake of one carried word costs well under 700 (asked of dqi3, whose
  half the remake falls in).

## The peak map, by phase (milestone 1)

`gen_dqi_nar_life` on the base, our default draw (2,048 shots; `runs/dqi/peak/base`), phases on
the true seams of `lane-dqi.md` (Dec 3 15:36) where known. A run is a maximal stretch of
instructions after which the live count is at least the level. Toffolis a shot from Phase 1's
`tof.tsv`, the live count just before each.

| Phase | runs at 900 | instructions at 900 | Toffolis a shot | at 900 | at >= 896 |
|---|--:|--:|--:|--:|--:|
| B entry | 5 | 2,742 | 1,339 | 86 | 102 |
| D prefix | 5 | 1,135,082 | 2,058 | 1,739 | 1,754 |
| E extract | 151 | 76,036 | 52,389 | 1,866 | 3,193 |
| F synthesis | 4 | 481 | 30,639 | 30 | 66 |
| G convert (to the scan) | 93 | 473,394 | 40,350 | 7,550 | 8,466 |
| I scan | 4,025 | 20,122 | 44,187 | 4,017 | 20,085 |
| K unconvert | 78 | 468,645 | 42,349 | 5,811 | 7,314 |
| L unsynthesis | 40 | 12,229 | 36,793 | 1,000 | 2,219 |
| M unextract | 126 | 1,001,606 | 61,702 | 8,237 | 12,806 |
| N prefix | 5 | 1,135,262 | 2,058 | 1,739 | 1,754 |
| O exit | 13 | 13,212 | 2,247 | 530 | 589 |

Runs by level (whole circuit): 4,545 at 900 (4.34M instructions), 4,706 at >= 899, 4,720 at
>= 898, 4,755 at >= 896, 4,846 at >= 892; at >= 890 they merge into 977 (the scan sits at
890 between positions). The circuit spends 4.34M of the 4.82M instructions at >= 899 at
exactly 900: the base was laid out against a 900 ceiling and uses it wherever it can.

**Structure.** Each run is covered by a median of 866 values idle across it (the bank mostly
waits), and 26 idle stretches cover all 4,545 runs (greedy set cover, unit cost): one of the
50 carried values for the whole scan, then stretches of 0.4M to 8M instructions in convert,
unconvert, unextract and both prefixes. So Q 899 needs about 26 drops at the least; at 702 a
qubit that is 27 Toffolis a drop on average.

**The scan, what holds it.** Exactly 50 values are idle across the whole scan: made by CX at
98.367M to 98.399M from the outputs of convert's last bursts (the last Toffoli is at
98,384,067), first touched again at 104.716M to 105.15M (24 by a Z_IF fix-up, 22 by a CX, 4
rewritten). All are balanced (985 to 1,070 ones in 2,048 shots), so none is a rare flag. At
98.40M, 99.67M and 104.70M the 890 live wires and the constant have full rank (891 of 891):
no carried value is a linear function of the rest (Konrad's finding, confirmed at the scan).

## Method: the price of a drop

`gen_dqi_nar_cone` (pass 1 builds every value's making: parent, the values read, CCX weight;
pass 2 runs the draw again and keeps the 2,048-shot value of every node a cone may need). A
candidate is "value v, rebuilt just before instruction t". Its price is a replay of what made
v back to inputs that are still there at t: a node is a free input if it is live at t, or if
its value lies in the span over GF(2) of the constant and the live wires other than v's own (CX
gates rebuild it); everything else is replayed and its Toffolis (executed per shot) counted.
For a dropped *functional* of several idle wires (`--idle-ids`), `phi` checks that some
functional of the idle wires is 1 on v and 0 on every input, else the "rebuild" is circular.
This prices replays only: an algebraic remake (a product of live words, a division) can be
cheaper and is priced by hand.

## Log

**Dec 3, 16:30. First peak map; the scan prices k = 1 out.** Tools: `gen/dqi/nar_life.cc`
(live count at every instruction, idle stretches), `gen/dqi/nar_cone.cc` (the price list;
`--span-at` finds which recent values lie in the live span), `docs/dqi/tools/nar_peak.py` (live
array, runs, candidate lists), `docs/dqi/tools/nar_span.py` (rank of a snapshot). Measured:

- 50 carried values at t = 99.67M (scan start; the scan is linear on the bank, so the same as
  its end) and at their own next use in unconvert: replay lower bounds 1,276 to 1,421
  Toffolis, every cone still open after 400,000 nodes, reaching back past 97.82M.
- 135,504 values made in convert's last 0.47M instructions lie in the span at 98.40M with a
  part on the carried wires; 116 of them pass the phi test (droppable), all at >= 1,276 (same
  cones). The other 135k are linear in their own inputs (phi = 0): dropping them is circular.
- The scan ladder (10 CCX + 1 CCZ on 10 fresh qubits, 13 inputs) narrows by one only by
  erasing an AND early; its parent's erasure then needs a CCZ under the parent's measurement
  bit: 0.5 a position, 2,012 in all. A tree instead of a ladder has the same 10 internal
  nodes; overwriting a stored AND costs 2 more a position.

**Dec 3, 17:00. The scan, read to the end; DRY.**

- *Batches.* A scan position touches only its own two words: the batch prep (24,600
  instructions of CX between batches) turns the locator bank in place into its values at the
  batch's ~31 points (an invertible linear map: evaluation of a monic polynomial at distinct
  points), and each position tests one value word and forms its pivot from one word of C.
  That is why 842 to 866 values are idle across every position (not only the 50 carried, as
  16:30 said). But each of them is one of 890 linearly independent wires carrying the decoded
  locator and numerator: dropping one loses information that no replay can rebuild from the
  rest. One batch's 1,590 candidates are being priced to show it.
- *The carried 50* (dqi3, Dec 3 16:05): four 12-bit words and two wires, all linear in the
  scratch wires that convert's last six products consume (84 entry wires, 72 outside the span
  of locator, numerator and converted numerator together). Unconvert needs them to undo that
  stage; remaking one means rebuilding convert's late internal state from (C, B). Replay:
  >= 1,276 for any of them and every droppable functional, cones open at 400,000 nodes.
- *The ladder.* 13 inputs (12 bits of the value word and the pivot), 10 CCX + 1 CCZ, 10
  fresh wires, erased by HMR in reverse with CZ fix-ups. Every binary AND tree for it has 10
  internal nodes, all live when the root is used, so 9 wires means erasing one AND before its
  parent; the parent's erasure then needs a CCZ on the erased AND's inputs under the parent's
  measurement bit: 0.5 a position, executed in 4,017.4 positions a shot: **2,009 a qubit**.
  Alternate ANDs (a1, a3, a5, a7, a9) can each go this way; two adjacent ones need a 4-input
  phase. A dirty-ancilla AND costs 2 more a position, overwriting a stored AND 2 more.
- *The prefix blocks* (dqi3): D and N are 1.1M instructions each at 900 with 48 idle wires,
  heads 1 to 3. A head's remake is about 200 Toffolis each side.
- *Verdict.* Q 899 costs at least 2,009 + about 400 + the rest of the runs, against 702 a
  qubit: a net loss of at least 1,700 Toffolis (0.55%). The brief's kill criterion ("every k
  over 700 a qubit") holds with the scan column alone. The base was laid out against the 900
  ceiling (4.34M of the 4.82M instructions at >= 899 sit at exactly 900) and it sits on the
  ladder's floor at the scan.
- *Ideas that died here, so nobody tries them blind:* dropping a carried value across the
  scan (no replay, no algebraic remake); dropping a bank value across a batch (information,
  full rank); a narrower ladder at 11 Toffolis (10 internal nodes are forced); a dirty
  ancilla for the last AND (+2 a position); widening instead (a qubit is 702: the scan is at
  its 11-Toffoli floor, and the return's re-creations that holding would save are worth about 5
  Toffolis a qubit held: dqi3's 126 a junction for 24 qubits).

**Dec 3, 17:40. Record runs for the scan.** (1) One carried value (id 15606039) replayed with a
12M-node cap: **101,577 Toffolis replayed, back to instruction 85.58M (inside extract), still
open** (873 nodes beyond the cap). A carried word has no replay remake at any price short of
the whole forward pass. (2) One scan batch (101.015M to 101.045M, 32 runs; on the Dell): all
3,180 candidates (1,590 idle stretches, at their end and their early point) are open cones; no
run in the batch has a drop that closes. (3) The forward non-scan pricing restarted with the
cached-combination binary (same prices on every closed cone, checked on 200 candidates); it
waits in the queue.
