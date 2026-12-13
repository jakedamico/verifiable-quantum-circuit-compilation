# Phase 2 brief 1 (role `invsqrt`): the 36-qubit design as our own generator, then the undo and 35 qubits

You are a Phase 2 lane of Jake's entry in Google Quantum AI – Verifiable Quantum Circuit
Compilation (Kaggle), task B1 invsqrt: `|x>|0> -> exp(2*pi*i/sqrt(x))|x>|0>` for every
22-bit x in [1, 3,133,452], relative error at most 2^-24, zero failures, cost
`Q x (Toffoli + T/4)`. Your worktree is `~/code/vqcc-invsqrt`, branch `invsqrt`. Work by
the `vqcc-lane` skill. Read `CLAUDE.md`, `PLAN.md` sections 2 to 5, `kit/README.md`, then
`docs/invsqrt/headroom.md` (the map this brief comes from) and `docs/invsqrt/public.md`
(the public set, measured). A second session, role `invsqrt2`, works
`docs/invsqrt/brief-2-intmodel.md` at the same time; the split is in "Out of scope".

## The family, and why it was chosen

The public best is `19ac00a3612d`: Q 36, 1,433.24 Toffolis a shot, 33 rotations, cost
60,127.78 on the worst of 3 official salts (34.54 times the reference; ledger
`20261202-232454-4298`). It is a netlist. **No generator of the 36- or 37-qubit design
is public**; the field moves it by hand edits (1.4% in the twelve days to Dec 2).

headroom.md prices everything else: designs outside this family cost +6% to +95%
(section 3.3), and inside it the frontier is flat in Q (36, 37 and 39 qubits within
2.6%). What is left is at the level of the row and of what the circuit holds at its
peak, and none of it can be done by editing a netlist:

- the undo costs 693 Toffolis against 607 forward: an 86-Toffoli premium (5.2% of C) for
  erasing carries on two or three wires (headroom.md 1.3; family B);
- Q = 36 is 7 (the divisor) + 3 (the exponent k) + 24 (the division field) + 2 (carries)
  in the forward main division, while the undo half already runs on 33 data wires
  (headroom.md 1.2); one wire is 46.4 Toffolis, 2.78% (family C).

So this lane builds the asset first: **our own instruction-level generator of the
36-qubit design** (family A), and then spends it on B and C.

## Hypothesis and predicted cost

1. The design can be written as our own generator at the record's cost: **36 × (1,433 to
   1,445 + 237.0) = 60,130 to 60,560** (34.3 to 34.5 times the reference). Chance 0.6
   within 8 days; 0.85 for 61,300 or better (the record's forward pass with an undo of
   our own that is 30 Toffolis dearer).
2. On that generator the undo premium can be at least halved: 36 × (1,670.2 − 46) =
   **58,470** (−2.75%); range 57,020 to 59,590. Chance 0.4 for 1.8% or more.
3. One data wire can come off the forward main division: through the redundancy
   measured in headroom.md 1.6 (an early quotient digit measured away and rebuilt at
   END), a 23-wire field or a 6-wire divisor:
   **35 × 1,685 = 58,980** (−1.9%); range 57,650 to 60,030. Chance 0.4. Whether the
   arithmetic allows the last two is decided in the other session's model, not here.

The lane's target is 57,500 to 59,000.

## Starting point

| What | Where | License |
|---|---|---|
| The record, as the design to read and the numbers to match | `data/public/invsqrt/19ac00a3612d.kmb`; its per-instruction scan `runs/invsqrt/pubscan/19ac00a3612d.{ops.tsv,state.bin,x.tsv}` (redo: `build/clang-release/gen_invsqrt_pubscan data/public/invsqrt/19ac00a3612d.kmb runs/invsqrt/pubscan/19ac00a3612d --steps 32`); the phase cuts `docs/invsqrt/tools/cuts_19ac00a3612d.json` | Apache-2.0 (the NOTICE of `aaronflouro/vqcc-33-62172-bundle`; `credits/invsqrt/19ac00a3612d.md`) |
| The family's specification: NORM, ROOT, CENTRE, the division rows, the router, an exact integer model | `data/public/_src/dataset/danishlynxthembones/vqcc-thembones-milestone-generators/vqcc-thembones-milestone-generators.zip.d/invsqrt/src_dq18c/` (`invsqrt_fc_gen.py`, `invsqrt_fc_arith.py`, `invsqrt_fk_router.py`, `invsqrt_sw_model.py`). Read it as text; never run it | Apache-2.0 (LICENSE and NOTICE in the dataset; `credits/invsqrt/src-thembones-generators.md`) |
| The 39-qubit files of that generator's line, for stage-by-stage comparison | `data/public/invsqrt/c639a045edc8.kmb` (1,379.37 Toffolis, 63,054.92 at rung 1), `68eb8c13ebc7.kmb` (1,339.87, 61,696.18) | Apache-2.0 (`credits/invsqrt/`) |
| Our tools | `gen/invsqrt/pubscan.cc`; `docs/invsqrt/tools/phases.py` (`phases`, `rows`, `values`), `peak.py` (`roles`, `rank`, `word`), `scanlib.py` (the chain's reference functions) | ours |
| The worked example of a generator with a model | `gen/invsqrt/reference.cc` (`emit`, `model --x`) | ours |

What "our own generator" means here (a decision taken in Phase 1, question 1 of
headroom.md section 5, open to Jake): we write the design ourselves, stage by stage; each
stage's values equal the public file's at its cut on every x, and its Toffolis are held
to the public file's phase table (headroom.md 1.3). We do not edit or splice the public
netlist, and the result need not be byte-identical to it. Where a block is taken over
instruction for instruction (the kill criterion of M1), it is written as generator code
and credited: licensed work rebuilt, which CLAUDE.md allows. Credit stays in
`credits/invsqrt/`.

What is known about the design (public.md section 5, headroom.md section 1), and what is
not:

- Known: the stage list and its cuts; NORM, ROOT (7 rows) and CENTRE exactly; DIV1 is
  the square root continued to 13 bits below its leading one (rows add a root register
  that grows from 8 to 11 wires); DIV2 and MAIN add the fixed divisor on q15 to q21;
  MAIN is 17 full rows of 8 Toffolis and five tail rows (7, 7, 6, 5, 4) on a field of 24
  wires; a forward row is `CX c a; CX c b; CCX a b c'; CX c b; CX c a; CX c c'; CX a b;
  CX c b; HMR c` per bit with the carries alternating on two wires; END routes the
  digits onto four rotation wires (q18, q19, q25, q31), one rotation per weight 2^-4 to
  2^-36.
- Known about the undo half (headroom.md 1.2, 1.3): **it is not the forward pass run
  backwards.** END measures three divisor wires away at instructions 9,104 to 9,109 and
  re-codes the state; from 12,119 on the data is on 33 wires and q22, q27, q34 are three
  scratch wires. A row of MAIN's undo is 24 Toffolis as written, 10.25 run: five carries
  computed unconditionally with free erasure while the carry below is live, then one
  carry measured without repair and the rest of the row under that outcome and the
  outcomes nested in it.
- Known about redundancy (headroom.md 1.6, every x): from row 4 of MAIN to its end the
  wires q34 and q35 (the quotient digits of rows 2 and 3) are each a function of the
  seven divisor wires and q30 (the digit of row 4). The all-x tools are
  `gen/invsqrt/statescan.cc` and `docs/invsqrt/tools/depend.py`.
- Not known: what DIV2 divides and how HO merges (the other session's model, its
  milestone M4); what END's re-coding is and which redundancy it uses; the cost of the
  two functions above; the router's stages; the tail rows' rounded divisor.

## Milestones

Each ends in a measurement. A whole circuit goes through `./ev run invsqrt <path> -H ...
-p <predicted cost>` (rung 2 by default). A stage alone is not an invsqrt circuit: it is
measured with `vqk profile` and `vqk trace` against the generator's own `model --x`, and
its numbers go into the lane notes (`docs/invsqrt/lane-invsqrt.md`) with the prediction
written first. Days are session-days.

| | Day | What | Measurement | Predicted |
|---|---|---|---|---|
| M1 | 1 | **The row.** `gen/invsqrt/row.cc`: one division stage on its own (7-wire divisor, 24-wire field, 17 full rows, then the rows back), written from the record's rows: forward, carries alternating on two wires, measured at once; back, three scratch wires and the conditional scheme of instructions 14,109 to 14,695. Also the day's solver task: the two 8-input functions of headroom.md 1.6 (q34 and q35 from the divisor and q30, 65 free patterns), fewest ANDs | `vqk profile --inputs random`: Toffolis per row forward and back; `vqk trace`: clean on 2,048 outcome streams for 1,000 inputs against the model | 8.00 forward on 2 scratch wires, ≤ 10.25 back on 3; a mirror of our own on 2 scratch wires is expected near 12; the two functions at ≤ 12 ANDs each (over 25 closes that route to 35 qubits) |
| M2 | 2 | **The front.** `gen/invsqrt/chain36.cc` with `emit` and `model --x`: NORM, ROOT, CENTRE and their mirrors, x restored, no phase yet. Each value checked against the public file's wires at cut 1,810 for every scanned x (`phases.py values`) | `./ev run ... --rung 0` (a partial circuit has a cost floor, not a cost) and `vqk trace` | Toffolis 173.5 ± 10 (the record: 46 + 35 + 9 forward, 33.5 + 41 + 9 back), Q ≤ 36; cost floor 36 × 173.5 = 6,250 |
| M3 | 3 to 4 | **A first whole circuit**, the documented 39-qubit arithmetic (DIV1 and DIV2 as divisions by d, the ThemBones higher-order stage, MAIN, a plain router, 33 rotations at power-of-two angles or the LP's), plain rows where the two-wire row is not ready | `./ev run` to rung 2: every x passes, 3 salts | **70,400** (41 × (1,480 + 237)); range 65,500 to 76,400. Day 3 ends with the divisions in and a rung-0 run (cost floor 40 × 700 = 28,000 ± 4,000) |
| M4 | 5 | The two-wire row of M1 in every division stage, the mirror's deferred repair, the layout re-coloured | `./ev run` to rung 2 | 38 × (1,400 + 237) = **62,200**; range 61,300 to 63,100 |
| M5 | 6 | The record's arithmetic in place of the 39-qubit one: the continued root for DIV1, m = 7, the short higher-order stage (from the other session's model, its M3; if it is late, read DIV1 from the scan yourself: public.md 5.6 has the operand table) | `./ev run` to rung 2 | 37 × (1,420 + 237) = **61,300**; range 60,600 to 62,000 |
| M6 | 7 | The record's END (four rotation wires, the divisor wires measured away, the re-coding onto 33 data wires) and its undo rows on three scratch wires; NORM and HO laid out at 36, the margin CX pair (public.md 5.5), the angles from the other session's LP | `./ev run` to rung 2, then ask the integrator for rung 3 (inbox) | **parity: 60,130 to 60,560**; 61,300 if the undo is still our own |
| M7 | 8 | **Family B, the solver experiment**: a row of MAIN's undo as a search problem (8 window wires, 7 divisor wires, 3 scratch, the 7 outcome bits of the forward row): fewest expected Toffolis; it is a pebbling of a chain of 8 carries where a measured pebble costs a re-computation with probability 1/2. If the kit's solver driver (kit request 1) is not there, write the search in `gen/invsqrt/` or `docs/invsqrt/tools/`. In the same run: the row on 2 scratch wires (what 35 qubits would cost the undo), and a row pair on one | the row's expected Toffolis, proved on the block's full truth table and all outcome patterns | < 10.25 back on 3 scratch wires (each Toffoli off is 14 over MAIN's full rows: 0.84%); on 2 scratch wires ≤ 12; a one-wire row pair at ≤ 20.4, chance 0.05 |
| M8 | 9 to 10 | B on the whole circuit: the row M7 found; more carry wires in the undos of DIV1 and DIV2 where the data leaves room under 36 (a carry that stays live until the carry above it is gone is erased by a measurement and CZs, free); deferred repair as a pass | `./ev run` to rung 2 | 36 × 1,624 = **58,470**; range 57,020 to 59,590 |
| M9 | 11 on | **Family C, 35 qubits**: by the route of headroom.md 1.6 if M1 synthesised the functions small (one early digit measured away after row 4 and rebuilt at END; rows 1 to 4, END and the undo re-laid at 35), or on a variant the other session's model has passed on every x (a 23-wire field, or m = 6 priced under +47.7 Toffolis): MAIN's field, then every other phase that touches 36 | `./ev run` to rung 2 | 35 × 1,685 = **58,980**; range 57,650 to 60,030 |

After M9 the lane goes on by the `vqcc-lane` descent ladder: the level table of the
current best, the most expensive region not yet proven minimal, one level down, measure.

## Kill criteria

- **M1**: if by the end of day 1 our forward row needs a third scratch wire, or our row
  back more than 12 Toffolis, stop designing it and transcribe the record's rows from
  `19ac00a3612d.ops.tsv` (instructions 7,396 to 7,469 forward, 14,109 to 14,695 back)
  as our generator code, credited; understand them afterwards in M7. The record's row
  back works on END's re-coded data: if that blocks the transcription, keep our own
  mirror row and carry its extra Toffolis (about 2 a row) to M6.
- **M3**: no whole circuit passing rung 1 by the end of day 5: add no stage until the
  failing one traces clean; write one inbox line with the stage. Still none at day 6:
  the lane is not converging; write `DRY` with the evidence.
- **M6, the one that matters**: by the end of day 9 the best passing circuit is above
  60,700 (the public 37-qubit level) and the level table names no stage that explains
  the gap. Then A has failed as a route to the frontier. Switch to family E
  (headroom.md 3.2): the same generator held at 37 to 39 qubits, where the public
  generator specifies every stage, and tell the integrator.
- **M7**: the solver proves 10.25 minimal for three scratch wires: drop the row from B,
  give M8 two days for the spare-wire and repair routes (about 1%), then go to M9.
- **M9**: the functions of M1 came out over 25 ANDs and the model passes no 35-qubit
  variant: do not build one. Stay at 36 and keep descending on Toffolis.
- At any point: a circuit that passes rung 2 and that you cannot explain (a repair that
  "never fires", a margin that moved for no reason) is not kept (`vqcc-lane`,
  "Correctness first"). Every conditional block is checked on all outcome patterns of
  its measurements, not on 64 shots per x; until the kit has that option (kit request
  2) do it per block in a toy generator.

## Out of scope: the other session owns it

- **The arithmetic's settings**: how many digits each stage has, guard bits, the tail
  schedule, m, the depth of the root, the window's length, feature bits, the angle LP.
  You build what the model says; if a row count looks wrong, tell `invsqrt2`, do not
  retune it.
- **The integer model of the whole chain** (`gen/invsqrt/imodel*`, `docs/invsqrt/
  model.md`) and the word scan (`gen/invsqrt/wordscan.cc`). Your generator's `model --x`
  may start as your own few lines per stage and should call theirs once it exists.
- Your files: `gen/invsqrt/row.cc`, `gen/invsqrt/chain36*.cc` and headers beside them,
  `docs/invsqrt/lane-invsqrt.md`, `runs/invsqrt/`. Theirs: `gen/invsqrt/imodel*`,
  `gen/invsqrt/wordscan.cc`, `gen/invsqrt/variant_*.cc`, `docs/invsqrt/model.md`,
  `docs/invsqrt/lane-invsqrt2.md`. `kit/`, `tools/`, the build files and the ledger are
  the kit owner's: ask through the inbox (`~/code/vqcc/runs/inbox.md`).
- Submissions and rung 3 are the integrator's.

## What to land, and when

- Day 1: the lane notes with the level table started, and `row.cc`.
- After every milestone: the generator, the lane notes (the prediction, the result, what
  died and why), and the ledger id. A stage that changed the row or the layout also
  updates the table of headroom.md 1.3 for our circuit, in the lane notes.
- At M6: a line to the inbox asking for rung 3 on the parity circuit.
- Commit on `invsqrt`, files staged by name, the message ending with the attribution
  line your session is given; then `git rebase main`, `git -C ~/code/vqcc merge
  --ff-only invsqrt`, `git -C ~/code/vqcc push mirror main`. Nothing leaves this machine.
