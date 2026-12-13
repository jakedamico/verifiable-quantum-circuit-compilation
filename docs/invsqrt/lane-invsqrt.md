# Lane notes: invsqrt (role `invsqrt`)

The lane that holds the invsqrt base. Brief: `docs/invsqrt/brief-1-rebuild36.md`; method:
the `vqcc-lane` skill (it decides where the two differ). Map: `docs/invsqrt/headroom.md`;
public set: `docs/invsqrt/public.md`. Every number below has its ledger id or its command.

## Where the lane stands

| | |
|---|---|
| Base | `19ac00a3612d` (Aaron Flouro's team, Dec 2; Apache-2.0, `credits/invsqrt/19ac00a3612d.md`), held by `gen/invsqrt/base.cc` on `kit/replay.h` |
| Our best | **60,127.79**, Q 36, 1,433.24 Toffolis a shot, 33 rotations; rung 2 on 3 salts, ledger `20261203-104551-f390`; the generator's output with no patch, SHA-256 equal to the base's. Rung 3 asked of the integrator Dec 3 |
| Public best | the same circuit: 60,127.78 at rung 3 (ledger `20261202-232454-4298`) |
| Patches on the base | none yet |

    scripts/build.sh clang
    build/clang-release/gen_invsqrt_base emit runs/invsqrt/base/base.kmb          # every patch on
    build/clang-release/gen_invsqrt_base emit runs/invsqrt/base/base.kmb --none   # the base, byte for byte
    build/clang-release/gen_invsqrt_base list                                     # the patches and their ranges

## How the milestones changed on Dec 3

Phase 2 started with Jake's plan: start from the best openly licensed public circuit,
held as our own generator, then poke at the public files, combine their best regions and
improve what is there. The brief's road (write the 36-qubit design from scratch, value
for value, M2 to M6, six to eight days to parity) is now the second road. What changes:

| Brief | Now |
|---|---|
| Parity at M6, day 7, chance 0.6 | **Parity on day 1, done**: the base replayed exactly by `gen_invsqrt_base`, rung 2 passed. The risk that A fails (the M6 kill criterion) is gone |
| M1, the row toy and the two 8-input functions | Kept, as work on the base: the rows are read out of the base's own instruction ranges, and a new row goes back in as a patch on those ranges. The two functions still decide the 35-qubit route |
| M2 to M6, the stages written from scratch | Not built unless a change needs them. A change that fits a replaced range (a row, a stage's undo, END's router) is a patch. The rebuild comes back only for a change that moves the whole layout: 35 qubits (family C), or a variant the other session's model asks for that changes every row |
| M7, M8: family B, the undo's row by search, then on the whole circuit | Moved up: the first improvement after the cross-file table. The undo rows of MAIN are 14 like ranges of the base; a cheaper row is one patch body used 14 times |
| M9: family C, 35 qubits | Unchanged in aim, later in order; it is the first user of the rebuild |
| Kill criterion "above 60,700 at day 9" | Void: we stand at 60,127.79. The lane's measure is now the gain under the base per day; the dry rule of the skill applies |
| New: the cross-file table | For every region of the base, the cheapest version of that region in any other public file, with what it costs in wires. The 37-qubit files (1,401.87 Toffolis, 31 fewer than the base on one more wire) and the 39-qubit file (1,339.87) are the donors to look at; the 36-qubit siblings are ancestors of the base |
| New: re-basing | When a public file beats the base and its license is open, it becomes the base and the patches move over. `648b715b4653` (Dec 3) did not: it is the base with two commuting instructions swapped (below) |

The split with `invsqrt2` stands: the arithmetic's settings and the integer model are
theirs; once the base generator is on `main` their variants are patches on it too.

## Level table of the current best (the base, no patch)

Toffolis per shot by phase, from `docs/invsqrt/headroom.md` 1.3 (the scan of 65,536
inputs; `docs/invsqrt/tools/phases.py phases` with `cuts_19ac00a3612d.json`). Every region
is at L1 (taken as it is) until a patch replaces it.

| Region | Base instructions | Toffolis a shot | Wires live, peak | Level | From | Tried |
|---|---|---:|---:|---|---|---|
| NORM | 0 to 860 | 46.00 | | L1 | base | |
| ROOT, 7 rows | 860 to 1,570 | 35.00 | 36 | L1; at the floor: one Toffoli a carry (2, 3, 4, 5, 6, 7, 8) | base | |
| CENTRE | 1,570 to 1,810 | 9.00 | | L1 | base | |
| DIV1, the root continued | 1,810 to 3,930 | 150.00 | | L1 | base | |
| DIV2 | 3,930 to 5,920 | 139.00 | | L1 | base | |
| HO | 5,920 to 6,650 | 57.00 | | L1 | base | |
| MAIN, 22 rows | 6,650 to 9,020 | 171.00 | 36 | L1; 24 for the first rows, then 14 rows of 8 (7 carries on 2 scratch wires and 1 Toffoli into data: one Toffoli a carry, the floor), then 7, 8, 7, 6, 4, 3 | base | no XOR relation among the 34 live wires at a row boundary (`peak.py rank`), so no bit of the window is a free copy |
| END: router in, 33 rotations, router out | 9,020 to 12,120 | 133.00 | 36 | L1; read in outline (log below): 18.5 re-code, 80 router pairs of which 18 are paid twice, the rest sign and k | base | |
| MAIN undo | 12,120 to 23,290 | 213.38 | 36 | L1; its 13 full rows are **at the optimum of the row game for 3 scratch wires** (10.25 each, below) | base | a cheaper row on 3 wires: none exists in the game |
| HO undo | 23,290 to 26,000 | 76.90 | | L1 | base | |
| DIV2 undo | 26,000 to 29,500 | 137.00 | 36 | L1; its full rows are at the floor (7 carries on 7 scratch wires, 8 Toffolis) | base | |
| DIV1 undo | 29,500 to 33,720 | 182.50 | 36 | L1; 5 to 9 scratch wires in use, no wire idle; within about 2 of the game's sum for its rows (below) | base | |
| CENTRE undo | 33,720 to 33,960 | 9.00 | | L1 | base | |
| ROOT undo | 33,960 to 34,712 | 41.00 | 35 | L1; 35 are ROOT's rows at the floor (9, 7, 6, 5, 4, 2, 2: one Toffoli a carry), 6 are the head of NORM's undo (the cut is 13 instructions late) | base | |
| NORM undo | 34,712 to 35,426 | 33.49 | | L1 | base | |
| **Total** | | **1,433.28** (scan); 1,433.24 on every x | 36 | | | |

Wires live per phase, from the scan (`xfile.py live`): DIV1 forward never has more than
35 live and DIV2 forward never more than 34; every other phase from NORM to DIV1's undo
touches 36 at some instruction; CENTRE's, ROOT's and NORM's undo stay at 35 or below.

## Cross-file table

First version, from `docs/invsqrt/public.md` 5.7 (the base against the 39-qubit
`68eb8c13ebc7`, Areeb Ali, Apache-2.0 by the catalogue). Toffolis a shot.

| Region | Base (36 q) | `68eb8c13` (39 q) | Difference | What the donor does differently |
|---|---:|---:|---:|---|
| NORM, forward / undo | 46.0 / 33.5 | 51.0 / 45.3 | base cheaper | |
| ROOT, forward / undo | 35.0 / 41.0 | 35.0 / **33.0** | **−8.0 in the undo** | not yet read |
| CENTRE | 9.0 / 9.0 | 9.0 / 9.0 | | |
| DIV1 | 150.0 / 182.5 | 113.0 / 108.0 | −37.0 / −74.5 | a 7-wire carry bank, which 36 wires do not have at that point; a different stage (a division, not the root continued) |
| DIV2 | 139.0 / 137.0 | 112.0 / 112.0 | −27.0 / −25.0 | the same bank |
| HO | 57.0 / 76.9 | 93.0 / 102.5 | base cheaper | |
| MAIN | 171.0 / 213.4 | 174.0 / 218.1 | base cheaper | |
| END | 133.0 | **125.0** | **−8.0** | not yet read |

Against the best 37-qubit file of the same line (`fb9f8e5aa5ce`, maoxin123, Nov 29;
1,401.88 Toffolis), interval by interval between the instructions where both files hold
the same values on the same 2,048 inputs (`xfile.py cuts`; both scanned with `--inputs
common`):

| Stretch of the base | Base | `fb9f8e5a` (37 q) | Difference | |
|---|---:|---:|---:|---|
| 0 to 3,571 (NORM, ROOT, CENTRE, most of DIV1) | 2,654 intervals at equal cost: 386.50 in each, with the tail below | | 0 | the same instructions on the same values |
| 3,572 to 29,582 (end of DIV1 to the start of DIV1's undo) | 951.28 | 924.88 | −26.40 | no cut in common: the donor holds one wire more all the way; this is what the 37th wire buys |
| 29,912 to 32,447 (DIV1's undo) | 81.51 | 76.00 | −5.5 net | five places where the base re-computes a short chain under an outcome (0.5 to 1.5 Toffolis each) and the donor clears the same debt with a CZ on a carry it still holds on its extra wire |
| 35,323 on (NORM's undo) | | | 0 net | pairs of ±0.5 that cancel |
| **Total** | 1,433.28 | 1,401.88 | **−31.39** | |

Nothing here is a transplant: every interval where the donor is cheaper has 37 wires
live in the donor. The table prices the 37th wire at 31.4 Toffolis against the 46.4 a
wire costs at the base, which is why the base wins by 15 (0.9%).

## Log

**Dec 3**

- **The new public row `648b715b4653` is not a new circuit.** Our instruction diff against
  the base: instructions 19,191 and 19,192 (`CX q15 q6`, `CX q16 q7`, which commute) are
  swapped, nothing else (4 bytes). Rung 2 on 3 salts: 60,127.77, margin 0.998823 at
  x = 484, the base's margin to the last digit (ledger `20261203-104240-1704`, `--public`).
  Its claimed 60,127.76 against the base's 60,127.78 is another draw of the conditional
  Toffolis, since new bytes give the verifier a new seed. Not re-based: no gain exists to
  carry, and a draw is not chased. Credited (`credits/invsqrt/648b715b4653.md`).
- **The two Circuit Atlas notes, read and credited** (`credits/invsqrt/src-circuit-atlas.md`).
  Both are about other designs (62 and 46 qubits). What they give this lane is two
  methods, taken as ideas: joining files of one design at cuts where the whole state
  agrees (our cross-file table, at instruction grain), and the dead-write motif (a
  Toffoli onto a wire that is only X-measured afterwards is a measurement and a
  conditional CZ) as a scan of the base.
- **Parity.** `gen/invsqrt/replay.h` re-emits a circuit through kickmix's builder, one
  call per instruction, and replaces named instruction ranges with our own instructions;
  `gen/invsqrt/base.cc` pins the base's SHA-256. Predicted 60,127.78; measured
  **60,127.79**, rung 2, 3 salts, 0 failures, SHA-256 equal to the base's (ledger
  `20261203-104551-f390`). `replay.h` has nothing task-specific in it: the kit owner can
  lift it as it is.
- **The cross-file tools.** `gen_invsqrt_pubscan --inputs common` scans two files on the
  same x; `docs/invsqrt/tools/xfile.py` (`cuts`, `near`, `live`, `wires`) compares them
  between the instructions where they hold the same values. First use above: against the
  37-qubit sibling nothing transplants.
- **The undo's row is a pebbling game, solved exactly** (`gen/invsqrt/pebble.cc`,
  `gen_invsqrt_pebble`; the game is in the file's header). A row has carries c_1 to c_n;
  placing one costs a Toffoli and needs the carry below on a wire; erasing one is free
  while the carry below is on a wire; a carry measured without the one below leaves a
  phase debt half the time, cleared for nothing the next time the carry below is held.
  A conditional Toffoli counts by how often it runs, so the cost is the expected number
  of placements. Fewest expected Toffolis, n carries (rows) on s scratch wires (columns):

  | n \ s | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
  |---:|---:|---:|---:|---:|---:|---:|---:|
  | 5 | 7.38 | 6.00 | 5.50 | 5.00 | 5.00 | 5.00 | 5.00 |
  | 6 | 9.81 | 7.50 | 7.00 | 6.50 | 6.00 | 6.00 | 6.00 |
  | **7** | 12.59 | **9.25** | 8.50 | 8.00 | 7.50 | 7.00 | 7.00 |
  | 8 | 15.70 | 11.00 | 10.00 | 9.50 | 9.00 | 8.50 | 8.00 |
  | 9 | 19.15 | 13.00 | 11.50 | 11.00 | 10.50 | 10.00 | 9.50 |
  | 10 | 22.93 | 15.13 | 13.00 | 12.50 | 12.00 | 11.50 | 11.00 |
  | 11 | 27.04 | 17.25 | 14.75 | 14.00 | 13.50 | 13.00 | 12.50 |
  | 12 | 31.48 | 19.50 | 16.50 | 15.50 | 15.00 | 14.50 | 14.00 |

  (`gen_invsqrt_pebble table`, 1.2 s.) A full row of MAIN has 7 carries and one Toffoli
  into a data wire: **9.25 + 1 = 10.25 on 3 scratch wires, exactly what the base's 13
  full undo rows pay** (`rowfit.py --rows --phase "MAIN undo"`: 24 written, 10.25 run, 3
  scratch wires, no wire idle, on each). So the hypothesis of the brief's M7 ("the undo's
  row can be had under 10.25 on 3 wires") is **dead: 10.25 is the optimum of the game**,
  and the base's authors are on it. The brief's kill criterion for M7 applies: the row is
  dropped from family B.
- **What the table prices.** A 4th scratch wire in MAIN's undo is worth 0.75 a full row,
  about 10 Toffolis over the 13 rows (0.6%): less than the 46.4 a wire costs, so it pays
  only as a data wire given up for the length of the undo, not as a 37th wire. On 2
  scratch wires the row costs 13.59: a 35-qubit layout that takes a scratch wire from
  the undo loses 3.34 a row, 43 Toffolis, nearly the whole wire (46.4). **35 qubits must
  come from a data wire, not from the undo's scratch.**
- **The other undos against the same table** (`rowfit.py`). DIV2's undo runs its full
  rows on 7 scratch wires at 8.00, the floor (7 carries and 1): no premium, as its total
  says (137 against 139 forward). DIV1's undo uses 5 to 9 scratch wires and leaves no
  wire idle; the game's optimum for its 12 rows at the wires its data leaves (8, 8, 7, 5,
  then 4) sums to about 162 with the tail's 19 to 22 on top: 181 to 184 against the 182.5
  it pays. The row cutter (`rowfit.py`) is exact on MAIN and DIV2 and cuts DIV1's and
  HO's undo wrongly where rows overlap, so that last figure is by hand. **The undo
  premium (86 Toffolis) is the price of the wires, paid at the game's optimum
  everywhere I can measure it.** Family B as the brief had it is closed.
- **A session lost, and the rule it made.** `rowfit.py` handed the solver a stretch of
  39 "carries" it had failed to cut; the solver's table is 4^n numbers and went to 18 GB
  outside the queue; the kernel killed it and the session's window with it (11:08).
  The solver now refuses a table over 1 GB before allocating (n ≤ 13) and `rowfit.py`
  never asks past n = 12. Any search of mine bounds its table and goes through `./q`
  with its memory said.
- **ROOT is at the floor both ways.** Its 7 rows cost 2, 3, 4, 5, 6, 7, 8 forward and the
  same back (`rowfit.py --rows`); the 41 of headroom.md 1.3 for its undo counted 6
  Toffolis of NORM's undo (instructions 34,699 to 34,704, products of the k wires), so
  NORM's undo is 39.5, not 33.5, and ROOT's is 35. The 39-qubit file's "33 against 41"
  in the cross-file table is the same cut placed differently: its NORM and ROOT undo
  together are 78.3 against the base's 74.5.
- **Forward rows.** Every forward row pays one Toffoli a carry plus the one into data,
  with every carry measured at once and its debt left to the undo (DIV1: 10, 11, 10, 11,
  12, 14, 13, 12, 11, 10, 9, 8 and a tail of 19; DIV2: nine rows of 8, then 8, 9, 8, 7,
  6, 5 and 24 in the tail; MAIN as in the table). Nothing to take there without a
  different adder or a narrower row, which is the arithmetic (`invsqrt2`).
- **Value-based peephole scan: nothing** (`docs/invsqrt/tools/peephole.py`, on the scan's
  2,048 inputs, the 1,296 Toffoli-like instructions that always run). No Toffoli whose
  controls are never both 1; none where one control implies the other (a CX); no CSWAP
  of equal wires; no Toffoli whose AND is already an XOR of live wires; no Toffoli onto
  a wire that is only X-measured afterwards (the Circuit Atlas's dead-write motif). A
  true hit would show on any sample, so these five motifs are absent from the base. The
  418 conditional Toffolis are not tested by it.
- **END in outline** (from its instructions and `peak.py roles`; not yet a model). (a)
  9,020 to 9,113: six Toffolis re-code three divisor wires (q18, q19, q20) and q34 so
  that the three can be measured away; they are END's work wires. (b) k is on four wires
  for the router (k3 re-derived onto q20 by 2 Toffolis; the middle holds it on 3). (c)
  The router: 18 pairs applied in place before the rotations and again after (12 CCX
  under k1, 6 CSWAP under k0: 36 Toffolis), and about 62 Toffolis that select one token
  under k2 and k3 onto a rotation wire, each erased by a measurement after its rotation:
  80 distinct pair operations for 33 weights, where a plain four-stage shifter of 22
  tokens needs about 105. (d) 11,690 to 12,120: 12.5 Toffolis put the three divisor
  wires back and leave q34, q22 and q27 clear: **that is where the undo's third scratch
  wire comes from** (live wires at 9,019: all but q22, q27; at 12,119: all but q22, q27,
  q34). The re-coding costs 18.5 Toffolis, and the first rows of MAIN cost 36.4 to undo
  against 24 forward, which is where the missing digit is paid for. What is left in END
  is the 18 pairs paid twice for want of wires.
- **A fourth scratch wire for MAIN's undo, priced: no.** It would save 0.75 on each of 13
  rows and about 2 in the tail, 11.5 Toffolis. The next wire to give up is q35 (the digit
  of row 3, a function of the divisor and q30 like q34). q34 as a function of those 8
  wires needs at least 3 AND gates (`docs/invsqrt/tools/mcsynth.py`, CryptoMiniSat: 1
  and 2 proved insufficient; 3 to 6 unresolved in 45 s each; its ANF has degree 7 under
  the zero completion, which alone would need 6). The base paid about 18.5 + 12.4 for
  the first such wire and END's three. A second at half that price is break-even. Not
  pursued; the same arithmetic closes the 35-qubit route through q35 unless the function
  comes out at 6 gates or fewer.
- **Mistake to record**: the first `mcsynth.py` sweep ran CryptoMiniSat on 4 threads for 3
  minutes outside the queue. Solver sweeps go through `./q -n <threads>` from here on.

- **The block prover** (`gen/invsqrt/blockcheck.cc`, `gen_invsqrt_blockcheck identity`). It
  runs instruction ranges as one block on every basis input of the wires they touch and
  on every outcome pattern: outcomes that steer control flow are enumerated, outcomes that
  only set the condition of a Z, CZ or CCZ are tested one at a time (each is an
  independent factor of the phase; the argument is in the file's header). First use:
  MAIN's row 17 with its complement layers and its undo row (`8274:8386,14078:14665`,
  scratch q22, q27, q34): 262,144 inputs, 9 control outcomes, 27 phase-only ones, 14,336
  runs in 8.5 s: **the identity, on every input and outcome pattern, at 18.25 expected
  Toffolis** (8 forward, 10.25 back; between 16 and 20 by the outcomes). That is the
  proof a patch of a row has to pass, and the exact price of a block.
- **The row map** (`docs/invsqrt/rowmap.md`, `docs/invsqrt/tools/rowmap.py`): every
  forward stage cut into rows, each row's Toffolis with their operands, its complement
  control and its measurement bits. What it shows: DIV1 is six rows of the root
  continued and then a truncation triangle (13, 12, ..., 4, 2); DIV2 is ten full rows of
  8, one of 7, a triangle (8 down to 2) and a 17-Toffoli block of products; MAIN is a
  special start of 22, **fifteen full rows of 8** (not fourteen, as headroom.md 1.3 has
  it) and a triangle of 7, 7, 6, 5, 4; HO's last rows write products of divisor wires
  onto the top wires of the field, which is the start of the main division and the
  reason q34 and q35 are functions of the divisor. A triangle starts where the field
  has no wire left below the window, so the number of full rows is tied to Q. The 20
  product carries of the triangles (10, 7 and 3) are single steps for the arithmetic
  search. Written for `invsqrt2`'s model as much as for this lane's patches.

- **Probes on the arithmetic, at the circuit** (`gen/invsqrt/probe.cc`: the base less a
  list of instructions; `docs/invsqrt/tools/ablate.py`). One product carry of a triangle
  taken out, forward and undo together. For MAIN's row 21 (`q3 q16`: 2 instructions
  forward, 4 in the undo) the row and its undo are still a proved pair
  (`gen_invsqrt_blockcheck` on `8715:8781,12505:12669` of the variant: identity, 13.0
  expected Toffolis against 15.5: 2.5 saved) and the whole circuit then fails 134 of
  3,133,452 x. The scan over all 20 carries: where the deletion is consistent, between
  28 and 2,304 x fail (MAIN `q1 q18` 28, DIV2 `q25 q20` 85, MAIN `q3 q16` 134, DIV1
  `q3 q14` 241 up to DIV2 `q0 q18` 2,304); for the other 11 the simple rule (the
  Toffolis on the pair and the CZ repairs within 200 instructions) misses repairs made
  elsewhere and the variant is not a valid circuit (about 390,000 x fail), so they are
  untested. The failures are not narrow: on the two variants re-solved with the model
  lane's LP (`gen_invsqrt_wordscan`, `anglelp.py`), the first failing x is 1 and 2 and
  the best angles leave errors of a quarter turn. **A product carry is part of the
  recurrence on special inputs (small x, exact cases), not a precision trim**: none can
  be dropped alone. The pipeline (probe, pair proof, every-x run, word scan, LP) runs
  in about 10 s a variant.
- **The error budget, from the margin's definition.** The rotation price depends on
  m = min over x of (tolerance − |error|), in turns: 0.56 T a rotation for each halving,
  4.62 Toffolis for all 33. m cannot exceed the smallest tolerance, 6.21e8 units at the
  largest x; it is 5.88e7 units, 9.5% of that. So the whole rotation lever is 3.4
  doublings (15.7 Toffolis, 0.9%) at zero error, and one doubling needs the error at
  the largest x cut from 0.905 of its tolerance to 0.81. At the largest x the last
  digit's rounding alone is ±21.6% of the tolerance; the rest of the 90% is truncation
  in the triangles. (Arithmetic on the verifier's numbers; for `invsqrt2`.)
- **What a wire is worth, from the game table.** One more scratch wire is 0.5 to 0.75
  Toffoli a row in every undo: MAIN 12.5, DIV1 and DIV2 12.5, HO about 3, END 3 to 6:
  about 31 Toffolis, which is what the 37-qubit sibling has over the base (31.4). The
  other way, a 35-qubit layout of the same data loses 3.34 a row in MAIN's undo (14 rows
  and the tail: about 50) and 12.5 in DIV1 and DIV2, about 74 against the 47.7 that a
  wire is worth: **35 qubits needs a data wire gone, and the field's wires are the full
  rows of the divisions** (rowmap.md), so it is a question of precision, not of layout.

- **Where the undo premium sits, cut at exact mirror points** (12:30; this replaces two
  earlier attributions of mine, both made on cuts that were a block off). A mirror point
  is a pair of instructions whose states are equal on every scanned x ≥ 64 (for x ≤ 63
  the undo half is encoded differently; END moves the exponent's flags): 6,453 and
  23,789; 5,618 and 26,831. Toffolis a shot from the scan:

  | Piece | Forward | Its undo | Premium | Against the game |
  |---|---:|---:|---:|---|
  | HO, the square and cube block | 57.00 (5,619 to 6,454) | **84.63** (23,790 to 26,832) | **+27.6** | not explained: 30 or 31 wires are live for 1,672 of its 3,042 instructions (5 or 6 idle), and its repairs fire at 0.5 to 0.88 |
  | MAIN's start, rows t = 18 to 14 with their sign logic | 39.00 (6,454 to 6,952) | 46.65 (21,145 to 23,790) | +7.7 | as the game prices rows of 5 to 7 carries on 3 wires (each row is written twice, once per value of an outcome bit) |
  | MAIN's 14 rows of 8 | 112.00 | 143.50 | +31.5 | at the optimum (10.25 a row on 3 wires) |
  | MAIN's tail | 37 | 33.5 | −3.5 | |
  | DIV1 | 150.00 | 182.50 | +32.5 | between the game's sum for 3 scratch wires in its triangle (187) and for 4 (175) |
  | DIV2 (the model's cut) | 122 | 119 | −3 | at the floor: seven scratch wires |
  | NORM, ROOT, CENTRE | 90 | 83.5 | −6.5 | |
  | **all** | 607.0 | 693.3 | **+86.3** | |

  So the premium has three parts of about 30 each. Two are the game's price for the
  wires at hand. **HO's undo is the outlier**: it pays 27.6 over its forward block
  while wires stand idle.
- **Why HO's undo is not a mirror, as far as read.** Forward, HO adds C(P) into the
  register that holds P itself. Its operands are the top wires (q5 to q14, XORed with
  each other and the sign); it adds four strings into positions 1 to 6 and one into 7 to
  11, keeps the carries out of those chains on scratch wires (carry-save: q22, q27, q24)
  and merges them later, and ends with a 6-Toffoli ripple into positions 12 to 17, which
  are the operand wires. The undo has to take the ripple off first and for that needs
  the carry into position 12, which is a function of the top wires as they were before
  the ripple. The base's undo breaks that circle with conditional recomputation: 52 of
  its measurement outcomes steer control flow (`gen_invsqrt_blockcheck` refuses the pair
  for that reason), against 9 in a row of MAIN. Classical bits cross the block's ends in
  one place only: b2124, written inside, conditions two T/S gates just after it. The
  forward block's 47 debts are repaid inside the undo; END also folds them into three
  parity bits (b475, b476, b477) that correct x ≤ 63.
- **What that makes of HO.** The model lane found HO's rounding to be what limits the
  margin; this lane finds HO's undo to be the one block paying well over the game. Both
  point at the same 142 Toffolis (8.5% of C): **a new HO, designed as a forward block
  and its undo together**, is the lane's next piece of work. The design question is how
  to add a function of the register's top wires into the register without the final
  carry forcing recomputation: candidates are a carry kept on the spare top wire of the
  field until MAIN's start has run (the start is where the top wires are rebuilt
  anyway), and a correction term for the carry (a controlled add of a short string, 6
  Toffolis) in place of the recomputation. Each candidate is a function C'(z) the model
  lane can score before any circuit exists, and a forward block and undo this lane can
  prove as a pair on all 2^21 inputs.
- `docs/invsqrt/tools/symtrace.py`: every Toffoli of a range as an AND of two XORs of
  symbols. On HO it gives the 57 ANDs: four strings added into positions 1 to 6, one
  into 7 to 11, products of two and three wires, merges of the kept carries and a
  6-Toffoli ripple into positions 12 to 17.

- **HO's undo, worked through (12:15 to 12:45): the 27.6 is the price of adding a
  function of a register into that register, and I found no way under it.** HO computes
  N ← N + C(N): the operands of C are the register's own wires from position 8 up, and
  the sum writes positions 0 to 10 and ripples above. Forward that is clean (every
  operand is read before it is written). An undo needs the operands as they were, and
  they differ from what it finds by exactly the carries it is trying to recompute: the
  carry into position 12 (0 or 1), the carries out of the low 8 positions (0 to 3 over
  the chains) and the change of the wires at positions 8 to 11, which are operands of the
  ten small terms. Each scheme I wrote out (subtract with the operands as found, read
  the borrow, repair the difference when it is 1) lands at 84 to 96 expected Toffolis:
  the record's 84.6 is that kind of scheme done well, not a slip. What would make the
  undo a mirror at about the forward price is 2 or 3 bits of the forward pass's history.
- **One bit of history can be kept, and it is not enough by itself: scored, not built**
  (`docs/invsqrt/tools/hopark.py` writes the table, the model lane's `hoscore.py` scores it; 7 s a
  variant). The register's lowest wire can hold the carry into position 12 the way the
  record parks an exponent flag there:

  | HO table | LP margin, units | × the record | C' − ideal, N-LSBs |
  |---|---:|---:|---|
  | the record's | 58,803,292 | 1.000 | −4.55 to +4.31 |
  | the record's, lowest bit = the carry | **−27,313,932** (no angles pass) | | −5.06 to +5.31 |
  | the ideal | 164,134,671 | 2.791 | ±0.50 |
  | the ideal, lowest bit = the carry | 120,129,007 | 2.043 | ±1.50 |

  So parking costs one N-LSB, which the record's block cannot afford and an accurate
  block can; but with that one bit known the best undo I can write still pays for the
  other carries (about 86 in all). A parked bit pays only together with a second one,
  and position 1 holds P's lowest digit.
- **35 qubits, priced with the game table against the model lane's result** (its M5: a
  23-wire field passes on every x at 0.78 of the margin if the tail's carries track the
  truncated fraction; break-even quoted at 44.7 Toffolis for that carry logic). The
  field is only MAIN's share of the wire. Every other phase that touches 36 loses one
  scratch wire: DIV1's undo about 15.7 (its triangle rows go from 4 scratch wires to 3,
  its first rows from 8, 8, 7, 5, 4, 4 to one less), DIV2's undo 5.5 (its seven-wire bank
  becomes six on ten rows), HO and its undo about 5, MAIN's start and its undo 3, END 5
  (router pairs it can no longer hold), NORM about 3: **about 37 Toffolis**. With the
  1.64 of rotation charge that leaves 46.39 − 38.6 = **7.7 Toffolis for the tracked
  carries of five rows, forward and undo together**. Functions of 6 to 14 inputs do not
  come at 0.8 of a Toffoli a row a direction. Family C by the shorter field is closed
  unless the carry logic is nearly free; the same 37 stands against the early-digit road.

- **The higher-order block as a family (Dec 3, 13:40 to 13:52): the targets do not hold.**
  Assigned at 13:3x with the model lane's targets (pairs to 13 with the cube of 4
  digits: 1.59x margin, about 48 adders against the record's 57; pairs to 14: 2.27x). Four
  measurements, each on the 447,323 sign patterns that occur
  (`docs/invsqrt/tools/hodesign.py`, `hocount.py`; the model lane's `imodel.ho_pairs`
  for its own tables):

  | Question | Answer | Evidence |
  |---|---|---|
  | Can a block compute pairs to 13? | **No**: 2P + C has 73 collisions (pairs of reachable P with one N_reg), at every offset and with either cube; no undo can return them. Pairs to 14, 15, 16, the ideal table and the record's table have none | `imodel.ho_pairs(13, 4)` and `(13, 6)`: 73; `(14, *)`, `(15, *)`, `(16, 7)`, `ho_ideal`, the record: 0. Collisions from P = −236,545 to 4,095: truncating at i + j = 13 makes C jump by up to 4 between neighbouring P, where 2P rises by 2 |
  | Can the undo premium be removed by parking the kept carry on N's lowest wire (D even, carry in bit 0)? | **No, for any table**: 500 to 750 collisions for S = 13, 14 and 15, with or without the sign on bit 0 | `hodesign.py grid`. For P < 0, C falls about 2 per 128 of P; an even table drops by 2 at a block boundary while 2P rises by 2, and the carry is equal on both sides |
  | Is the kept carry cheap to resolve from the block's output? | **No**: on every x it is a function of all 20 output bits (with the top 13, 22,290 x stay ambiguous; with 19, 134) | the record's kept carry (q23 before its final ripple, 6,411) against the state at 6,453; it is 1 on 8.7% of x. The record's undo spends about 23 Toffolis resolving it: that is the 27.6 premium |
  | What does an exact pair table cost forward? | **More than the record's block**: column compression alone, constants included, 56 Toffolis for pairs to 13, 62 for 14, 71 for 15, before the cube (whose bits cost ANDs and about 10 more compressions) | `hocount.py`; the model lane's 48 left out the constant (2048 minus the pair weights, negative, so its sign bits fill the top columns) |

  **Correction (14:05) to the last row.** The counter prices plain column compression,
  and the record beats it: `hosearch.py` (greedy: drop pairs from pairs to 14 while the
  table stays injective) puts pairs to 14 with the cube at 78 Toffolis and stops at 72
  (36 pairs, error ±3.9) with no removal left that keeps injectivity, while the record
  computes a table of pairs-to-13 quality in 57. Its 57 is read off its instructions:
  for each i a *string* (the pairs (i, j), j running, are the contiguous wires of z_j
  conjugated by z_i, added by one ripple into positions 1 to 6: about six Toffolis and a
  kept carry each), one string into positions 7 to 11, about seven products standing in
  for the pairs of weight 1 (i + j = 13) and the cube, and the final 6-Toffoli ripple
  that folds the kept carry into the operand wires. By that model pairs to 13 is 42
  Toffolis before cube and constants and pairs to 14 is 48: **a clean pairs-to-14 block
  is about 6 dearer forward than the record's and about 7.5 dearer in its undo, +13.5
  for the pair**, against −5.27 (the 2^-36 rotation), −5.45 (margin) or −8.84 (DIV2's
  last row). Net about +5 to +8 Toffoli-equivalents: a loss, as the model lane's own rule
  says ("a doubling of the margin is worth 4.62, less than one Toffoli a row"). The
  record sits at the efficient point the injectivity constraint allows. **The family is
  closed**: recommendation to the integrator at 14:06, invsqrt to maintenance.

## What is closed, what is open (Dec 3, 11:35)

Closed with evidence: the undo's row on 3 wires (the game's optimum is what the base
pays); every forward row (one Toffoli a carry); transplants from the 37- and 39-qubit
files (every cheaper stretch holds more wires); five peephole motifs; a fourth scratch
wire.

Closed since (12:30): single product carries (structural, above); HO's forward rows are
in the row map, and its undo's premium (19.9) is what the game gives rows of 5 to 9
carries on the 2 or 3 scratch wires left beside MAIN's 34 data wires.

Closed since (12:45): HO's undo (the premium is intrinsic to an in-place add of a
function of the register; a parked carry does not pay alone); 35 qubits by the shorter
field (the other phases charge about 37 for the wire).

Open: a new HO that is closer to the ideal table at the record's price (the model lane:
it would buy the 2^-36 rotation, 9.3, or DIV2's last row, 10); it needs the record's
undo technique, which I can price but have not rebuilt. END's 18 pairs paid twice;
NORM, not modelled. **In place, the base is at the optimum of its design under 36 wires:
what is left on this task is a change of the arithmetic, which every tool above now
serves** (the row map, the probe, the pair prover, the game table for pricing any row).
- **Public sweep, Dec 3 13:59.** `tools/pubnew --task invsqrt`: no new catalogue row (manifest of
  12:38 UTC). The invsqrt files of the three newest portfolio notebooks
  (`kozykappa/vqcc-33-62341-sota-apex-audit-re-draw`,
  `mizeroluckygall/quantum-circuits-33-62341-one-norm-kink-refit`,
  `areebbb/qai-trim-the-loader-tune-the-circuit-33-62341`, fetched with `tools/kfetch output`)
  are the base `19ac00a3612d` and the known re-draw `648b715b4653`. The public best has not
  moved; the base stands. The sweep is not marked (`pubnew --mark` is shared by all tasks).

## 35 qubits, re-checked against the 10th place's lead (Dec 3, evening)

Reopened 17:22 on the dqi4 audit's lead: 10th place (codebeforework, 33.94019) fits our DQI
and dfthcsos files with an invsqrt of 58,459.8 = 35 x 1,670.28, the base's C at one qubit less.
Split with dqi4 (inbox 17:24, 17:26): dqi4 maps NORM, ROOT, CENTRE, HO, END and the undos of
DIV1, DIV2 and HO; this lane takes MAIN and writes the rewrites.

**Where the base is 36 wide** (`docs/invsqrt/tools/live36.py`, the 65,536-input scan; 6,897 of
35,426 instructions):

| Phase | Instructions at 36 | What fills the 36 | Cheapest route found | Price, Toffolis a shot | Status |
|---|---:|---|---|---:|---|
| NORM | 59 (1 stretch) | | | | dqi4 |
| ROOT | 6 | at all 6 a wire is an XOR of the others (GF(2) rank, 2,048 inputs) | uncompute and remake with CX | 0 | to confirm on every x |
| CENTRE | 6 | | | | dqi4 |
| HO | 111 (16) | | | | dqi4 |
| MAIN, rows 1 to 6 (6,650 to 7,133) | 172 (about 34) | 24 field + 7 divisor + 3 k + 2 carries | a top field wire is a function of the 7 divisor wires and one more wire on every x (q30, q35 of q23 in rows 1, 3, 5; y6 of q35 in row 6); each needs at least 3 ANDs (SAT: 1 and 2 unsatisfiable for all 8 tested; ANF degree 7 to 8, 101 to 136 monomials) and each is an operand of its own row | a remake in every row | **at least 18** (3 x 6) | lower bound |
| MAIN, rows 7 to the tail (7,134 to 9,019) | 592 | the same | y6 and y7 are functions of the divisor and y8 on every x (x < 16 too) from row 6 on: measure y6 away after its last use, remake it where END needs it | at least 3 | lower bound |
| END | 876 (33) | 22 of the 876 have an XOR dependency | dqi4: no replay closes END cheaply | | dqi4 |
| MAIN undo to row 8 (12,120 to 20,535) | 3,153 | 23 field + 7 + 3 + 3 scratch | y7 (q35) is first used again at 20,536 and is a function of the divisor and q30 there on every x: measure at END, remake at 20,535 | at least 3 | lower bound |
| MAIN undo, row 7 (20,536 to 21,144) | 232 | y7 back as the row's control | the row on 2 scratch wires (pebbling table: 13.59 against 10.25) | +3.34 | priced |
| MAIN undo, rows 6 to 1 and the start (21,145 to 23,289) | 710 | the mirror of rows 1 to 6 | remakes as forward, or 2 scratch wires at +3.34 a full row | **at least 18** | lower bound |
| HO undo | 254 (12) | | dqi4: a replay closes 8 of 12 for 0 to 2 a stretch | | dqi4 |
| DIV2 undo | 323 (18) | | dqi4: all 18 by replay, 0 to 2 a stretch | | dqi4 |
| DIV1 undo | 403 (30) | 16 have an XOR dependency | dqi4: all 30 by replay, 0 to 2 a stretch | | dqi4 |
| DIV1, DIV2, CENTRE undo, ROOT undo, NORM undo | 0 | already 35 or less | | 0 | |

**No zero-cost 35 exists for this circuit.** At 6,835 of the 6,897 instructions at 36 the 36
wires are affinely independent (GF(2) rank 37 with the constant, 2,048 inputs), so no wire can
be removed and remade with CX alone; the 62 exceptions are ROOT (6), END (22), MAIN undo (18)
and DIV1 undo (16), none in MAIN forward. Every route out of a peak in MAIN costs Toffolis:
the carries are at their floor (a 1-Toffoli stage needs the old and the new carry at once);
the three k wires hold k, which nothing downstream determines (on every x at 7,187, with the other 35 wires fixed, q28, q32 and q33 still differ on 12,177, 573,636 and 180,417 pairs of x; the divisor's q15 by contrast is determined by the rest, but only as a function of the whole state); N's low bits (idle in MAIN's
first rows) are not small functions of anything (with 14 other wires, about half of all x stay
undetermined); the divisor's bits are operands of every stage. What is left is the field's
top bit, redundant given the divisor, which costs at least 3 ANDs every time it is remade.

**So MAIN alone costs at least 18 + 3 + 3 + 3.34 + 18 ≈ 45 Toffolis a shot** against the kill
line of +20 and the break-even of +47.7, before END and before any realistic remake (a
degree-8 function with 100 or more monomials is unlikely to cost 3).

What the lead may be instead (for the integrator): the fit takes the 10th team's DQI and
dfthcsos to be our files byte for byte. The public DQI architecture fails 0.5 to 0.9 shots a
draw and its score moves with the bytes (a re-draw changes the draw); if their DQI file is a
re-draw of ours, the implied invsqrt cost moves by up to a few hundred, and C = 1,670.28 at 35
is then one point in a band about 30 wide rather than a match to 0.08.

### The second fold of k, priced (Dec 3, evening; integrator after dqi4 17:39)

The route: keep one bit of k off a wire over (872, 9,111) and (11,689, 34,700) by folding it
into an arithmetic register, as the base folds [k ≥ 8] into DIV2's dividend and separates it
in END for about 5 ANDs each way. Break-even about 38 Toffolis for the fold, both directions.
The bit is F = [k ≥ 4] (q28; q32 and q33 are k's low bits, needed in every class). Measured on
every x with the model lane's `imodel` and LP (`docs/invsqrt/tools/kfold.py`, peak 3.2 GB):

| Where F is folded | Margin, angles re-solved | Can END read F back from its 34 wires? |
|---|---|---|
| nowhere (the base) | 58,803,292 units, x1.000 (the record, reproduced) | no: 24,354 x share END's state with the other value of F (so q28 is a wire) |
| N's lowest wire (MAIN's dividend, where [k = 9] rides) | **58,803,292, x1.000: no precision cost** | **yes, on every x** (0 x) |
| N's position 1 | fails (−3.8e9) | yes |
| DIV2's dividend, lowest bit (where [k ≥ 8] rides; ideal table, against its own 2.791) | fails (−1.1e9) | yes |

So there is exactly one precision-free place, and it does not carry the fold far enough or
cheaply enough:

- **It starts too late.** N's lowest wire exists from HO; before that q24 is one of HO's own
  scratch wires (target and control in HO's strings). F stays on q28 through HO's 111
  instructions at 36 and CENTRE's 6 (ROOT's 6 close free), and the earlier register that
  would cover HO, DIV2's dividend, fails on precision.
- **END cannot separate it cheaply.** END's 34 wires (Q's 7, y6..y27, the remainder's two low
  bits, the two k wires left, [k ≥ 8]) determine F on every x, but F is not an XOR of them,
  over all x or within any k code (GF(2) rank 35 → 36 globally and in each code; only the 63
  inputs with k ≥ 8 are trivial). F = V0 ⊕ g, where g is the remainder bit an unfolded input
  would have, and g has no small support (with 14 wires, 43% of x stay undetermined). The
  base's own separation of [k ≥ 8] is cheap only because the class it shares a code with,
  k = 7, has 192 inputs (a parity of a dozen wires finds it); here the partner classes have
  2,097,165, 789,504, 197,376 and 49,344 inputs.
- **The undo needs it again.** The undo half runs the forward backwards: at the mirror of the
  fold (HO's undo, about 23,789) F has to come off N's lowest wire, and the base's HO undo
  uses q24 as a control, so F cannot ride into it. That is a second separation, from N and Q
  ("is this N's parity the one the lattice of reachable N for this Q has"), no cheaper than
  END's.
- **What it would leave**: HO forward (111), CENTRE (6), NORM (59), END's 19 stretches in the
  router, and two separations. With the game prices for HO and the replay prices dqi4
  measured, the parts other than the separations are already near the 38.

**Over 38: the family is DRY.** Neither route found prices under +20 a shot: remaking the
field's top bit is at least about 45 (MAIN alone); the second fold costs nothing in precision
but needs two separations of a bit that is a nonlinear function of the whole state, plus the
phases it does not cover. The 36-live table above stands as the family's record.
