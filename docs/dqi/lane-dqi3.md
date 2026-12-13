# Lane notes: dqi3 (the return trip, headroom family R)

**Handover (Dec 3, retired; families R, N's return half and C's recursion half closed DRY with evidence below).** The DQI base `3fb3bafb43fe` is held by the integrator (with the daily DQI sweep): `build/clang-release/gen_dqi_replay emit <out.kmb> --from data/public/dqi/3fb3bafb43fe.kmb [--ksub SITES] [--narrow] [--convert] [--convert2]` (each flag needs its header in `gen/dqi/`; recipe at the top of `docs/dqi/lane-dqi.md`).
The convert reader's output is `docs/dqi/kit-convert.md` (the kit's production converter and the line's finish; its section 5 is the line, not the base); its wire checks are `docs/dqi/tools/ret_invspan.py`, `ret_lpoint.py`, `ret_sym.py`, `ret_units.py`, the split with dqi4 is `docs/dqi/convert_cuts.tsv`, and the dumps they read are in `~/code/vqcc-dqi3/runs/dqi/ret/` (`sig35c`, `sig32`, `sig30`) and `~/code/vqcc-dqi/runs/dqi/map/`.

Times in this file are UTC (the inbox uses local time, UTC−5; the DRY line of 15:48 cites "21:25 and 22:00", which are 20:40 and 20:47 here). Role `dqi3`, worktree `~/code/vqcc-dqi3`, brief `docs/dqi/brief-3-return.md`. The base is held by
the `dqi` lane (`docs/dqi/lane-dqi.md`); this lane's patches go in `gen/dqi/patches_return.h`,
which `gen_dqi_replay --return` emits together with `dqi`'s product sites and `dqi4`'s width
patches (`gen/dqi/patches_narrow.h`). Newest log entries are at the bottom. Every number has its
source beside it: a command, a file, or a section.

## Where we stand

- No patch yet. Milestone 1 (the premium, unit by unit) in progress.
- Tools: `docs/dqi/tools/ret_timeline.py` (which model words sit whole on the wires at every
  burst boundary: heads, jets, moments, synthesis words; 70 s for the whole decoder),
  `docs/dqi/tools/ret_cost.py` (Toffolis as written and executed per shot between instruction
  indices, from a `tofsig` dump of our draw).
- Inputs read (git-ignored, the `dqi` worktree's `runs/dqi/map/`): `sig35` (gen_dqi_tofsig
  `--syndromes` on `w35`, 2,048 weight-35 inputs, bounds at every burst boundary) and `sig0`
  (our draw, 2,048 shots, execution masks); `bursts_g3.tsv` (regions.py).

## Level table (the return trip, by unit class)

Filled in by milestone 1 below; every region is the base's own (L1).

## Log

**Dec 3, 20:05. Start.** Read CLAUDE.md, PLAN Status, kit/README, the brief, headroom.md 1.3,
1.5, 3.2, lane-dqi.md, public.md 5, kit-algebra.md 3 and 6.

**Dec 3, 20:12. The stage seams, read from the heads themselves.** `ret_timeline.py` on `sig35`
(`runs/dqi/ret/tl35.npz`): a head h_i = (a_i, b_i) is "present" when 24 non-constant wires lie in
the span of its 24 bit-planes (any basis, any Frobenius power). Forward, the 34 heads appear in
order from 82.27M (h0) to 92.077M (h33), in batches: {4..7} at 84.10M to 84.21M, {8..11} 85.35M to
85.88M, {12..19} 88.99M to 89.66M, {20..22}, {23..25}, {26..29}, {30..33}; synthesis consumes them
from h33 (92.117M) to h0 (92.999M), one fold each. Return: unsynthesis gives them back in order,
h0 at 113,284,189 to h33 at 115,072,848, and unextract consumes them from h33 (115.14M) to h0
(131.87M), in the mirrored batches. The monic locator (Lambda) is on the wires from 92,999,4xx to
93.72M and again 98.38M to 112.86M, and briefly at 113.2725M; `P1/lead(P-1)` (34 words) from
113.377M. So the unconvert/unsynthesis seam is at about 113,272,000 and the unsynthesis/unextract
seam right after h33 comes back (115,072,848 plus the last fold). The `dqi` lane posts the exact
seams (seamscan.py); these are mine until then.

Toffolis between these seams (`ret_cost.py` on `sig0`, executed per shot):

| Stage | Forward | Return | Return minus forward |
|---|---:|---:|---:|
| extract (82.24M to 92,077,303) against unextract (115,072,848 to the end) | 55,787 | 67,616 | +11,829 |
| synthesis (to 92,999,384) against unsynthesis (113,272,000 to 115,072,848) | 30,639 | 35,184 | +4,545 |
| convert (to the scan, 99.67M) against unconvert (104.70M to 113,272,000) | 40,350 | 42,331 | +1,981 |
| all | 126,776 | 145,131 | +18,355 (scan and seams: 18,373) |

So by true seams the premium is mostly in **unextract (+11.8k)**, then unsynthesis (+4.5k), then
unconvert (+2.0k): not headroom 1.3's +8.3k / +6.9k / +3.1k (the Phase 1 texture cut).

**Dec 3, 20:18. Unsynthesis, head by head.** Between the appearance of h_i and of h_(i+1)
(`bursts_g3.tsv`), every unit is: the products that undo fold i (the same count of 42-Toffoli
products as the forward fold, over a pair), and the recovery of the next head. Per pair of heads
(heads 2g+1 and 2g+2, i = 2..33):

| | Toffolis | What (by burst shape) |
|---|---:|---|
| fold products | 67 x 42 per pair = the forward folds' own | 42-Toffoli products of GF(2^12) (four of them into 6 target wires) |
| a 10-Toffoli block per head (6 CCX, then 3 CCX + 1 CCZ, each followed by HMRs) | 2 x 10 | erasure of the previous division's scratch, with phase fix-ups |
| one 42 more per head | 2 x 42 | a norm into a 6-wire form (dims 12 x 12, 6 targets) |
| one product of GF(2^24) per pair | 99 | only before the first head of a node (2g); the second head (2g+1) of the same node has none |
| one 98-unit per head: 15 + 36 + 47 | 2 x 98 | the GF(64)-tower division of two words of GF(2^12) by the norm |
| **premium per pair** | **399** | **about 200 a head** |

So **the base already recovers a head for about 140 (head 2g+1) or 240 (head 2g) Toffolis**, plus
10 of erasure: not the 315 to 414 of an L-division that headroom 3.2 priced the idea "recover by a
K-division" against (−130 a head). That idea's saving is largely in the base already. Per-head
rows: `/tmp/.../heads.py` output in the next entry's table (moved to `runs/dqi/ret/`).

**Dec 3, 20:22. Census by unit class, forward against return** (burst shapes of
`bursts_g3.tsv`, executed Toffolis per shot; INV168 = 42 15 36 40 20 15, the inverse in GF(2^24);
DIV126 = 15 36 40 20 15, two words of K divided by a third; DIV98 = 15 36 47; DIV140 = 42 + DIV98;
INV210 = 42 15 36 35 37 45, in place; RLOC = 42 15 36 35 37, its return form; INV172 = 42 15 37 46
32; U184 = 42 15 36 48 43; 9blk = the GF(16) blocks of products of GF(2^24); cond = other bursts
under a classical condition):

| Kind | extract | unextract | synthesis | unsynthesis | convert | unconvert |
|---|---:|---:|---:|---:|---:|---:|
| 9blk (products of L) | 15,759 | 18,080 | 99 | 1,612 | 5,886 | 8,037 |
| K42 | 22,470 | 25,705 | 30,408 | 27,090 | 19,908 | 17,598 |
| INV168 | 8,400 (50) | 672 (4) | | | 2,688 | 2,520 |
| INV172 | 1,715 (10) | | | | 172 | |
| INV210 / RLOC | 2,940 / 330 | 0 / 1,485 (9) | | | | |
| DIV126 | 756 | 6,678 (53) | | | 504 | 756 |
| DIV98 | | 5,096 (52) | | 1,568 (16) | | 1,470 |
| DIV140 | | 840 | | 2,380 (17) | 140 | |
| U184 | | 2,392 (13) | | | | |
| U27, U33 | | 685 | | | | |
| cond | 299 | 2,171 | | 1,463 | 15 | 201 |
| other | 3,118 | 3,813 | 132 | 1,071 | 11,037 | 11,749 |
| total | 55,787 | 67,616 | 30,639 | 35,184 | 40,350 | 42,331 |

The jet, both ways (read off the unit streams of nodes 2 to 5): forward `INV168 L99` = 267 (the
inverse of u in GF(2^24), then v times its square); return `DIV126 L99 DIV98` = 323 (u back from
z = 1/u with no norm product of its own, then the product, then a 98 that erases z). About 50
jets: **+56 a jet, about +2.8k**. Unextract also has a return form of each normalizer (U184 with
two more L-products and a conditional block of about 40 GF(16) blocks, where the forward has
INV172 and one L-product), which the next entries measure node by node.

**Dec 3, 20:28. The seams, corrected; extract against unextract node by node.** The return state
that mirrors the forward seam 92,077,303 (all 34 heads and m0, m1 whole on the wires) is at
**115,137,810**, not at the return of h33 (115,072,848): the last fold's undo and the leader
recurrence's undo sit between them. With it (`ret_cost.py`, executed a shot):

| Stage | Forward | Return | Premium |
|---|---:|---:|---:|
| extract / unextract (115,137,810 to the end) | 55,787 | 66,007 | **+10,220** |
| synthesis / unsynthesis (113,272,000 to 115,137,810) | 30,639 | 36,793 | **+6,154** |
| convert / unconvert (104.70M to 113,272,000) | 40,350 | 42,349 | **+1,999** |
| all | | | +18,373 |

Node by node: the forward segment of node g runs from the birth of head 2g−1 to the birth of
head 2g+1, the return segment from the last presence of head 2g+1 to that of head 2g−1 (heads are
born in order 0..33 forward and die in order 33..0 on the return, so the segments pair up; each
holds the work of the blocked schedule done between two node completions):

| Node | Forward | Return | Premium | Return segment's units, against the forward's |
|---:|---:|---:|---:|---|
| 0 | 444.0 | 364.5 | −79.5 | |
| 1 | 937.5 | 1,136.5 | +199.0 | |
| 2 | 3,757.0 | 4,649.5 | +892.5 | prefix products (36 + 11 K) and node 2's normalizer |
| 3 | 702.0 | 815.5 | +113.5 | D126 L J LI forward (702) |
| 4 | 17,820.0 | 19,445.5 | +1,625.5 | 26 jets: forward `Jx12 Kx216 J Jx12`, return `J D98 RJx11 RJ Kx215 J D98 RJx12` |
| 5 | 702.0 | 815.5 | +113.5 | |
| 6 | 7,450.5 | 8,399.5 | +949.0 | jets and GF(64) runs (15 x 45 against 15 x 55) |
| 7 | 2,340.0 | 2,383.0 | +43.0 | |
| 8 | 5,433.0 | 6,134.8 | +701.8 | |
| 9 | 703.0 | 817.5 | +114.5 | |
| 10 | 1,770.5 | 2,455.3 | +684.8 | |
| 11 | 6,103.4 | 8,463.5 | **+2,360.0** | five junctions (below) and, on the return only, `Kx2 54c` six times, `Kx5 25c`, five lone L, two conditional runs of GF(16) blocks |
| 12 | 703.0 | 842.1 | +139.1 | |
| 13 | 3,524.0 | 4,636.8 | +1,112.8 | junctions, normalizers |
| 14 | 702.0 | 852.5 | +150.5 | |
| 15 | 1,993.0 | 2,814.4 | +821.3 | |
| 16 | 702.0 | 980.5 | +278.5 | |
| all | 55,787.0 | 66,006.8 | +10,219.8 | |

Three return units recur and carry most of it:

- **The jet**, about 50 of them. Forward `INV168 L99` = 267 (z = 1/x into fresh wires, then the
  product w = y z²; x and y X-measured). Return `D126 L99 D98` = 323: 1/z from a norm the previous
  unit left (no 42 of its own), the product, and a 98 (15 + 36c + 47c, executed in every shot of
  our draw) that erases z; the first jet of a run pays its own norm (`J D98` = 365). **+56 a jet,
  about 2.8k in all.** My own design of the same return (x = 1/z out of place 168, y = w x² 99,
  w erased by a bilinear phase in (y, z) for free, z erased by an inverse phase in L of about
  130) costs 397: the base's 323 is better than the obvious alternative, and the in-place form
  (the local inverse's 210 forward, about 190 back) totals 608 a round trip against the base's
  590. Not a lever on known kernels.
- **The junction**, 13 of them (the normalizer of a homogeneous node and the products around
  it). Forward `21 Lx4 9x10 K 15 56c 73 Lx2`: 891 written, 878.75 executed. Return `Lx4 9x10 N184
  9x5 19 9x9 19 L 9x4 22c 14c`: 1,005 written, 1,004.9 executed. **+126 a junction, about 1.6k.**
  The forward's closing pair of L-products (u = N Gi, sv = Lam Gi) becomes 164 + 99 + 36 + 36c on
  the return: the same ordering problem as the jet (to erase u = N/D the return needs N, and N
  needs D = 1/Gi). Not read at word level yet.
- **The local inverse** (head 2g+1), 17: forward `INV210` (in place), return `RLOC` (165) plus a
  conditional block of 16 to 70.

**Dec 3, 20:38. The junction and the jet, read on the wires; the repay-under-the-bit lever is
empty.**

- `ret_model.py` adds the projective chains to the model's dictionary (forward from U[g,h0] + H_h0,
  return from U[g,h1]); `ret_timeline.py --words proj:g0-g1:h0-h1` finds them. **Forward junction**
  (node 13, heads 16 to 21, 90,326,903 to 90,492,561): X = U[13,16] + H16, five chain products
  H_h D (h = 17..21; 90 + 4 x 99 = 486), the in-place inverse of D_f = fD[13,22] (K 15 56c 73, 173
  executed), U[13,22] = N_f Gi into fresh wires with N_f X-measured (99, then 24 HMR), a second
  product (99, then 24 HMR) after which Gi = 1/D_f is gone, and a 21. **Return junction** (node 15,
  117,806,088 to 118,056,801): the chain backwards from (U[15,22], 1), five products (486, the same),
  the end value rD[15,16] (which is Gi up to a constant, so the forward's debt on Gi is paid there
  for free) inverted in place to D_f (N184), then 164 + 36 to form X and erase the return chain's
  values, a product applied to X and taken off again (99), and 22c + 14c that erase D_f. The
  return has to re-create D_f (the forward measured D_f and N_f) and erase it again; that is the
  126.
- `ret_probe.py` (candidate words of one kernel instance, boundary by boundary). **Return jet**
  (node 16's starting jet, 129,382,255 to 129,431,278): a 42 assembles 1/P on the wires, D126 inverts
  it back to P (the forward inverted the derivative word P = L[16,4], not u), the L99 gives u, then 1/P
  is X-measured and the 98 pays (−1)^(m·1/P) with N(P), which sits mostly on the L99's leftover wires.
  Node 15's jet that follows pays no norm at all: its input and its norm appear during node 16's 98.
  So the 98 is a phase repay plus the next jet's norm (worth 42), about 56 for the phase. My
  GF(64)-tower design of the same phase (N6 15, inverse in GF(64) 17 to 20, one K x GF(64) product
  30, its erasure up to 9: 68 to 80) is dearer. **The jet is not a lever.**
- `ret_phaseanc.py` over the whole return (104.7M to the end, gen_dqi_dump --quantum and sig0's
  life.tsv): 38,058 workspace stretches carry values; only 578 serve phases alone, holding 225
  Toffolis in all, and **none** has unconditional writes feeding a phase under one bit. research.md
  4.3's "repay under the measured bit" is already done wherever it applies. **Dead**: at most 225
  Toffolis could be touched by it in principle.

**Milestone 1, closed (Dec 3, 20:40).** The 18,373 premium is accounted for by true seams (the `dqi`
lane's `seams_true.tsv` agrees to the instruction: 113,272,474 and 115,137,810), by stage, by node
segment and by unit class (tables above), and the three priced ideas of the brief are each answered:

| Brief's idea | Predicted | What the base does | Left |
|---|---:|---|---:|
| recover a head by a division over K, one coordinate known from a leading coefficient | −4.5k | a head costs about 140 (head 2g+1) or 240 (head 2g) plus 10, not 315 to 414: norm 42 + a 98 that divides two words of K by it through GF(64), and one product of L per node. And no coordinate is known from leading coefficients: P_(i−1) = h_i P_i + q_i P_(i+1) gives two equations on the top two coefficients in four unknowns (a_i, b_i, and the top two of P_(i+1)), so the head needs the residue at the node, an L-division | none found |
| repay a correction of degree 3 under its measured bit | part of −2.85k | already done: no candidate in the return | 0 (225 at most) |
| the carried scale (ThemBones' unextract) | up to −1,559 | the junction re-creates D_f by inverting the return chain's end, which is Gi itself: no scalar chain is replayed; the cross-file row compared the old texture cut, and the base's compaction moved 3.3k out of the forward extract for 1.6k more on the return (net −1.7k) | none found |

What is left unexplained, by size: node 11's return-only blocks (six rounds of two K-products and a
conditional 54 that rewrite heads 17 to 21 in place, then five lone L-products around conditional
GF(16) runs: about 1.5k, against one unconditional 54 forward), about 48 more K-products in
unextract than in extract (2.0k), and unconvert's 15 98-units (1.5k). These are next.

**Dec 3, 20:47. Re-plan after milestone 1: family R as briefed is dry; what is left is small.**
Why each part of the premium is where it is, and what a cheaper return would need:

| Part of the premium | Size | Why the return pays it | What would remove it | Verdict |
|---|---:|---|---|---|
| heads re-created in unsynthesis | +6.15k | forward folds X-measure each head (free); the return needs the head back as a value to undo the fold and to un-pull it in unextract, and it is determined only by the residue at its node (an L-division) | a fold that keeps a cheap hint of the head (qubits), or a cheaper division kernel (dqi2's GF(64) inverse search) | at its floor on known kernels |
| jets (about 50) | +2.8k | the forward erases x by X-measure (debt paid on the return for free); the return erases z = 1/x, and z never comes back, so its phase is paid on the spot (98, fused with the next norm) | a value that comes back later to pay on; none does (z = 1/P, P is prefix-corrected) | inherent |
| junctions (13) | +1.6k | the forward measures N_f and D_f; the return re-creates D_f by inverting the chain's end (which is Gi) and must erase it again | keeping the scale or holding more nodes projectively: 24 qubits a node (dqi4's trade) | inherent at this width |
| pole flags (node 11's return-only blocks, conditional blocks in nodes 10, 13, 15) | about 1.5k to 2k | the flags [D_f = 0] are measured forward; the return re-creates them. Not rare: 97% of shots have weight below 35, so the fraction ends early and late nodes see poles | a cheaper exact return of the flag logic | **not read yet: the next thing** |
| unconvert's return-only units | +2.0k | the converter's pivots, the same asymmetry | family C | not mine |

The candidate gain left in this family is the pole-flag return, at most about 1k at a guessed chance of
0.2. Dumps on weight-35 inputs (sig35) never take the pole paths; the reading needs inputs of weight 28
to 34.

**Dec 3, 20:50. The pole-flag return, parked** (integrator, by message after the 15:49 local decision: "park it, about 1k at chance
0.2 is less than the next thing").

- Executed Toffolis in the whole return do not depend on the input's weight: weight 35 (`sig35`),
  32 and 30 (`runs/dqi/ret/sig32`, `sig30`, gen_dqi_tofsig `--syndromes` on `jet_model.py make
  --weight 32/30`) and our draw give the same count in every phase to the decimal. The pole logic runs
  coherently; every "conditional" burst of the return is either always executed (its condition is a
  constant 1: the 54c blocks, the 98-unit's 36c and 47c) or a repay under one measured bit at 50%
  (42c at 21.5, 45c at 19).
- Poles are routine, not rare: 97% of the verifier's shots have weight below 35 (`floors.weights()`:
  weight 32 is 18.4%, 31 17.6%, 30 14.2%, 35 2.8%), and at weight w heads w to 33 are zero in every
  shot. So the flags cannot be dropped for their failure price (8.9 Toffolis a site applies only to
  events of probability 2^-24).
- base_model.py marks every shot of weight 30 or 32 bad (it inverts a zero at the first pole), so the
  readers cannot name words on those dumps; reading the pole paths needs the kit's pole conventions in
  the model first (kit-algebra.md 8).
- What is known of node 11's return-only blocks: the forward computes the derivative words V[g,22] of
  nodes 11 to 16 in one block (a 54 whose first 12 Toffolis run under one flag qubit, q243, which is then
  X-measured, and 14 K-products: 642), right after the six junctions; the return answers with six rounds
  of two K-products and a 54 whose 42 conditional Toffolis always run (1,058), and five lone L-products
  around a conditional run of GF(16) blocks that rewrite heads 17 to 21 and their node values in place
  (396 executed). Not read further.

## Family N, the return half (from Dec 3, 20:55; dqi4 holds the family: docs/dqi/brief-4-narrow.md)

Split agreed in the inbox (dqi4, 15:54 local): dqi4 has everything before 104,700,000 and the
whole-circuit price table and ILP; I have 104,700,000 to the end. Patches, if any, in
`gen/dqi/patches_narrow_return.h` (`add_narrow_return_patches`, emitted by `gen_dqi_replay
--narrow-return`). Common currency: dqi4's `gen_dqi_nar_life` / `gen_dqi_nar_cone` (value ids,
idle stretches, prices by replay) on our default draw; my table adds what each value holds.

**Dec 3, 21:05. The return half's peak, and what covers it.** From dqi4's live count
(`runs/dqi/peak/base/live.bin` of the dqi4 worktree): 262 runs at 900 live in my half (2.63M
instructions, 17.3k Toffolis a shot inside them; unconvert 78, unsynthesis 40, unextract 144),
451 at 898 or more, 521 at 896 or more. Each run has 48 to 866 values idle across it, and a greedy
cover with unit costs needs 10 idle values (one wire each) for all 262. The peaks sit in a few
kernel shapes: one 1.1M-instruction run over the reverse prefix block (130,182,755 to 131,299,384),
two long runs over K-product runs of unextract (0.61M and 0.16M), 58 runs inside products of L in
unextract, 20 + 20 inside each head's norm and 47-burst in unsynthesis, the converter's irregular
units. Long idle values are not automatically droppable: the 23 wires idle from 123.217M to 130.05M
(99 runs) hold m0 and m1, the moments at infinity, which are information (independent of the jets
and the heads).

**Dec 3, 21:15. The 50 values carried across the scan (dqi4's question).**
`docs/dqi/tools/ret_sym.py` runs convert's tail symbolically from 98,361,666 (it has no classically
conditioned value instruction): all 50 carried values (four 12-bit words and two single wires) are
**linear** in the wires just before convert's last six products (42, 42, 153 in GF(16) blocks, 42,
42, 42 at 98.3617M to 98.384M), with no AND term. 72 of the 84 entry wires they use are not in the
span of the post-convert bank (the last products consume them, then they are measured), and on
2,033 weight-35 shots (sig35; convert does not depend on the record, checked: all 50 values found
by value at 98.47M) none of the 72 lies in the span of the monic locator, the numerator and the
converted numerator together (1,260 dimensions). The two single wires are balanced on weights 35,
32, 30 and our draw: data, not flags. Unconvert first touches two words with the Z fix-ups of the
root-1330 position's ladder erasure (104,716,618; 104,729,856), two with CX (104,719,285;
104,719,816), the two wires at 104.752M. So the carried words are the operands unconvert needs to
undo convert's last stage; remaking one means rebuilding convert's late internal state from
(C, B): no algebraic remake, consistent with dqi4's replay bound (>= 1,276 a value, cones open at
400k nodes). With the ladder at 2,012 a qubit (dqi4), **the scan pins Q at 900 at k = 1.**

**The reverse prefix block** (130,182,755 to 131,299,384, 1.1M instructions at 900, 1,465 Toffolis):
only 48 wires are idle across it and they hold heads 1, 2 and 3 (information); everything else (the
15 later nodes in the prefix's gauge, the prefix polynomial's words, m0, m1, heads 0 and 2 in use)
works during it. One wire fewer there means the prefix holding one word fewer (its polynomial at
one coefficient at a time, recomputed from the heads: about 1.2k a direction by my guess, not
measured). Its forward mirror D is dqi4's.

**Dec 3, 21:25. No carried word is a cheap function of the others.** On 2,048 weight-35 shots
(sig35; the 50 sit on the same wires at 104.70M in sig35 and in our draw, so the post-scan layout does
not depend on the record): no bit of any carried word lies in the span of the constant, the other
carried bits and all their pairwise products (742 features, full rank), and no carried word is a
bilinear function of another carried word and one coefficient of the locator or of the converted
numerator (every pair, all 144 bit products). So a word cannot be remade from what else is carried
or held; its remake goes back into convert (dqi4's cones). Measured with throwaway scripts
(scratchpad `quadrel.py`, `prodrel.py`); the method is two calls of a GF(2) rank.

## Family C: convert and unconvert (from Dec 3, 21:40; integrator, by message: "take convert and unconvert as your family now")

Patches, if any, in `gen/dqi/patches_convert.h` (`add_convert_patches`, emitted by `gen_dqi_replay
--convert`, dqi lane 16:17 local); product sites of the dqi lane inside my ranges get settled range
by range (`runs/dqi/map/k42_sites_gf4_all.txt` in the dqi worktree). Seams (dqi lane's
`seams_true.tsv`): convert 92,999,384 to 98,470,000 (its last Toffoli at 98,384,067), unconvert
104,700,000 to 113,272,474.

**Dec 3, 21:45. The base's convert is not the kit's converter.** The parent kit's base algorithm
(kit-algebra.md 5.2: half-degree Euclid on (O, E) with payloads, 16 levels, K-only) counts 1,253
K-products, 32 masked products and 49 K-inversions a direction. The base's convert has 485
K-products, about 59 L-products (654 GF(16) blocks), 15 L-inversions (INV168), 6 D126, 294 GF(8)
blocks of 6 and many fused irregular blocks (67, 64, 65, 50, 53, 45, 44, 36, 34, 33). Read on the
wires (sig35 snapshots, 1,400 weight-35 shots): at the scan the bank holds the monic locator whole
(420 wires) and 470 other wires (the scan's numerator and the 50 carried) of which **none** is a
GF(2)-linear function of the coefficients of the locator, the numerator and the model's converted
numerator C = A / Lambda' mod Lambda, together; nor of C g mod Lambda (g = x, x^2, x^3, P, P/q0,
xP, xP/q0, P/q16), nor of the interpolant over the roots of e X^a P(X)^b (a = -1..2, b = -2..3),
e X P(X) q_k(X)^(+-1) (all 17 nodes), with the roots X or 1/X. The scan only needs e times a factor
fixed by the position (the verifier's phase is the bit-dot of e_j with M_j), so the numerator must be
nonlinear in (C, Lambda) jointly, e.g. C' + h Lambda with a quantum scalar h. The dqi lane found the
same (lane-dqi.md, 15:40). Matt Liston's converter (any-context EVO_LOG run 51) hands the scan K with
D' K = P^2 N mod D. A reader is on the kit's production overlays (kit-algebra.md 5.5) for the exact
algorithm, the kept words and the scan's numerator: `docs/dqi/kit-convert.md` when it lands.

**The netlist, level by level** (`levels.py` on `bursts_g3.tsv`, cut at every inversion unit;
Toffolis executed a shot on our draw):

| Forward | Toffolis | Return | Toffolis |
|---|---:|---|---:|
| start: 14 fused 67-blocks and 5 others | 1,173 | reverse of the top and of the Toeplitz-type map: an L-inversion, then six rounds of D126 + three L-products + D98 | 4,466 |
| descent: about eight levels whose K-product runs shrink by two (16, 14, 14, 12+28, 10+22, 8+16, 4+8), each opened by J (INV168 + L99) or D126 | 19,002 | reverse ascent: seven levels, each two units "J Lx2 Kx(2m)" and "J Kx(4m-1) L Kx(2m) L", 2m = 16..4 | 17,013 |
| middle (D140 and irregular units) | 1,356 | reverse middle | 2,001 |
| ascent: six levels "INV168 Kx(2m) Lx2 Kx(2m) L Kx(2m) L Kx(2m+1)", 2m = 6..16, 1,590 to 3,294 (+336 a level; the first two use GF(64)-thickened runs 15x16 and 15x22) | 14,688 | reverse descent: eight irregular levels, each opened by a D98 | 18,869 |
| last level, the Toeplitz-type map (seven rounds of 42 GF(8) blocks and two GF(64)) and the top | 4,131 | | |
| **total** | **40,350** | | **42,349** |

- **Each ascent level costs exactly 282 more on the return** (the return's pair of units against the
  forward's level, for 2m = 6..16: 1,872 / 1,590, 2,220 / 1,938, 2,568 / 2,286, 2,904 / 2,622,
  3,240 / 2,958, 3,576 / 3,294): the return runs two inversion-plus-product units (2 x 267) where the
  forward runs one inversion (168) and the same products. Six levels: +1,692.
- **The Toeplitz-type map and the top cost about +1.2k more back than forward**: forward seven cheap
  rounds of GF(8)-thickened products; the return six rounds of a division, three L-products and a 98.
- The descent's mirror is about 660 cheaper on the return than forward (start + descent + middle
  21,531 against reverse middle + descent 20,870).

**Dec 3, 22:05. Which element each inversion inverts** (scratchpad `invspan.py`: the operand space of
the norm product that opens each inversion unit, on our draw's 2,048 shots; two units invert the
same element when the spaces are equal). Every level of the Euclid has two elements of GF(2^24),
X_m and Y_m:

| Element | Forward (convert) | Return (unconvert) |
|---|---|---|
| X_m, 3 top levels | J on the way down (93.72M, 94.72M, 95.62M) and INV168 again on the way up (97.52M, 97.32M, 97.16M) | one J (105.13M, 106.22M, 107.12M) |
| X_m, 4 lower levels | INV168 on the way up only (97.03M, 96.93M, 96.85M, 96.80M) | one J (107.77M, 108.25M, 108.62M, 108.84M) |
| Y_m | one J or N172 on the way down (93.85M, 94.83M, 95.71M, 96.37M, 96.47M, 96.55M, 96.61M) | one J (105.23M ... 108.87M) |
| the Toeplitz-type map's divisors (6 D126, 7 D98, an INV168) | none: the forward does it with GF(8)-thickened products | 104.73M to 105.05M |
| the descent's 12-bit divisions | D126 (four, on the way down) | eight D98 on the way back up, matching no forward inversion |

So the "+282 a level" of the earlier table pairs the levels one apart: the return inverts X_m and
Y_m once each as J units (267), where the forward spends J + J (or N172) on the way down and INV168
again on the way up for the top levels (X_m inverted twice: the kit's "the same pivot is inverted
twice per level per direction", kit-algebra.md 5.3). Keeping the descent's inverse for the ascent
would remove a 168 a level but costs 24 qubits a level held through the recursion, and convert
already peaks at 900 by itself (dqi lane, 16:25 local): no.

**Dec 3, 22:15 (family N, closing note).** dqi4 priced one carried word's remake by replay (its job
#545, 16:31 local): over 101,577 Toffolis a shot and still open at 11.4M nodes, reaching back into
extract (85.58M). With no cheap remake from anything held (21:15, 21:25 above), a carried word cannot
leave the scan: Q 900 stands. dqi4 wrote DRY on family N (16:15 local).

**Dec 3, 22:45. Family C, my half (the recursion): the ideas priced; no lever.** Split with dqi4
(`docs/dqi/convert_cuts.tsv`): I hold convert 93,718,687 to 97,521,856 and unconvert 105,128,909 to
112,857,938 (35,045 forward, 36,670 back: +1,625). The reader's `docs/dqi/kit-convert.md` (the kit's
production converter and the line's overlays, read as text) gives the published algebra:

- **The base is far below every published design.** The kit's production converter is a half-degree
  Euclid on (O, E mod O) in GF(2^12) only, 15 levels at 6m+8 K-products and three K-inversions each
  (276m + 775 Toffolis a level): 61.8k forward, 62.2k back. The base does it in 40.4k / 42.3k with half
  as many levels, an inversion in GF(2^24) a level and about 30% fewer K-equivalents per two kit
  levels: a double-step Euclid that neither the kit nor the line's published patches contain (the
  reader found no GF(2^24) inversion in any published forward converter). Liston's convert is 724 /
  722 field products against the base's 474 / 406, Rithvik's 43.2k / 47.1k, ThemBones' 52.7k / 56.4k:
  no cheaper region in any public file.
- **"Fuse the pivot scalings" (headroom 3.2 C): nothing to fuse.** Of the 825 K-products in my ranges
  only 35 sit in runs that share an operand (23 of 445 forward, 12 of 380 back, runs of 2 to 4;
  scratchpad `sharedruns.py`: equal control spans on our draw). The base's evaluation-point products
  change both operands at almost every step; and dqi2 and the dqi lane closed the shared-operand
  kernel anyway (no bilinear discount; Tony Li's pair needs >= 12 ANDs of cancellation).
- **"The return trip on (O, E) that restores B": inherent.** The scan needs B whole, so the forward
  must restore (O, E) on its way up; the return must run the descent again to regenerate the quotients
  it undoes the payload map with, because the quotients (17 levels of two words) cannot cross the scan
  (dqi4's DRY: Q 900 at the scan, the 50 carried values already the limit).
- **The X_m inverted twice forward** (levels 2 and 3 in my range; level 1 shared with dqi4) is width-
  forced: keeping even the 6-bit GF(64) part needs free wires from 94.7M to 97.3M, and convert reaches
  900 in every window there (dqi lane, 16:25 local).
- **Where the +1,625 is**: inversion work is level (forward 4,227: 3 J(X), 6 J(Y), N172, 4 D126, 6
  INV168, D140; return 4,522: 14 J, 8 D98); the rest is in which products run in L against K, the
  return holding more L-products and fused units and fewer K-products (380 against 445).

What would remain is kernel-level: the fused irregular units of the descent (37, 64, 34, 45, 65, 44,
48, 43, 50, 53, 66 ... about 10k forward and as much back in my ranges), which the line found by
flip-graph search. That is dqi2's tooling; I hand it the list rather than search myself.

## The DQI base and the daily sweep (from Dec 3, 22:55; integrator: "the dqi lane is retired ... you now also hold the DQI base")

Handover: top of `docs/dqi/lane-dqi.md` (3af9470): `gen_dqi_replay emit <out> --from
data/public/dqi/3fb3bafb43fe.kmb [--narrow] [--convert] [--convert2] [--ksub SITES]`, the product-site
machinery (`ksites.py`, `kpairs.py`, `ksmerge.py`), the pooled failure rate (71 in 10,752,000 = 0.68
a draw, expected 305.97e9), the open questions. The dqi worktree's `runs/dqi/` stays readable.

**Dec 3, 22:55. DQI sweep.** `tools/pubnew --task dqi`: 0 new catalogue rows since the 15:45 UTC
mark; the best public DQI in our ledger is the base (305,021,015,757). Ten notebooks ran since; their
sources fetched with `tools/kfetch source` and searched for DQI costs: every one they quote is the
base on another draw (305,022,9xx,xxx to 305,041,576,300; 305,033,672,024 at seed 777); none claims
less. Nothing to re-base on. Not marked (`--mark` is global across tasks; left to the integrator).

**Dec 3, 23:05. The fused units of my half: listed, not priceable.** `docs/dqi/tools/ret_units.py`
(ksites.py's symbolic run on each burst, from `gen_dqi_ranges`): of the 276 irregular bursts in my
ranges (14,545 Toffolis as written), 206 are pure quadratic maps (10,382) and 70 are nested (3,961: a
measurement, a CCZ or an AND feeding an AND inside). The only cheap lower bound, the dimension d of the
span of the outputs' quadratic forms, is far too weak to price them: a plain product of GF(2^12) has
d = 12 against its 42 (proved floor 34), and the fused units show the same gap (50-AND units at d = 24,
64-AND units at d = 41). Their operand spaces (24 to 60 dimensions a side) are beyond the SAT searches
dqi2 can run (GF(8) to GF(64) size). So the kernel-level remainder of my half has no price and no tool.

**Dec 3, 23:20. The recursion's inversions are Euclid internals; my half of family C is dry.**
`docs/dqi/tools/ret_lpoint.py` (operand space of each inversion unit's norm product on 2,033
weight-35 shots, `runs/dqi/ret/sig35c` = gen_dqi_tofsig `--syndromes` w35 over convert and unconvert)
tests whether the inverted element is linear in the monic locator, the numerator, or both, and if so
at which point t + y of L. Validated on dqi4's unit: the INV168 at 104,733,201 comes out as
Lambda(1090 + y), as dqi4 found. **All 43 inversion units of my half (21 in convert, 22 in unconvert)
are linear in neither polynomial nor in both together**: they invert the Euclid's pivots and
quotients, nonlinear in (Lambda, A), so no point-evaluation (CRT) rewrite applies to them.

Family C, dqi3's half (convert 93,718,687 to 97,521,856, unconvert 105,128,909 to 112,857,938:
35,045 and 36,670), summed up:
- the base's recursion is a double-step Euclid that no published design has, 21k under the kit's
  production converter and under every public file's convert;
- "fuse the pivot scalings": 35 of 825 K-products share an operand with a neighbour; nothing to fuse;
- "the return trip on (O, E) that restores B": inherent (the scan needs B whole; the quotients cannot
  cross the scan);
- the X_m of levels 2 and 3 inverted twice forward: keeping any part of the first inverse needs free
  wires through a stretch where convert touches 900: width-forced;
- the +1,625 premium is in L-products and fused units, not in inversion work (forward 4,227, return
  4,522);
- the 206 quadratic fused units (10.4k) have no usable lower bound and are beyond dqi2's SAT reach.
