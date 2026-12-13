# Phase 2 brief 2 (role `invsqrt2`): an exact integer model of the 36-qubit design and a joint search of its arithmetic

You are a Phase 2 lane of Jake's entry in Google Quantum AI – Verifiable Quantum Circuit
Compilation (Kaggle), task B1 invsqrt: `|x>|0> -> exp(2*pi*i/sqrt(x))|x>|0>` for every
22-bit x in [1, 3,133,452], relative error at most 2^-24, zero failures, cost
`Q x (Toffoli + T/4)`. Your worktree is `~/code/vqcc-invsqrt2`, branch `invsqrt2`
(`scripts/session/worktree.sh invsqrt2` makes it). Work by the `vqcc-lane` skill. Read
`CLAUDE.md`, `PLAN.md` sections 2 to 5, `kit/README.md`, then `docs/invsqrt/headroom.md`
(the map this brief comes from) and `docs/invsqrt/public.md` (the public set, measured).
Another session, role `invsqrt`, works `docs/invsqrt/brief-1-rebuild36.md` at the same
time; the split is in "Out of scope".

## The family, and why it was chosen

The public best is `19ac00a3612d`: Q 36, 1,433.24 Toffolis a shot, 33 rotations at
28.59 T each, cost 60,127.78 (34.54 times the reference). It computes a 26-bit phase
word by a chain of in-place digit recurrences (normalize, a short root, the root
continued, one correction division, a higher-order stage, a 22-digit main division) and
rotates the word's bits. headroom.md shows that nothing outside this family prices
within 6% (section 3.3) and that inside it the public line is flat in Q.

The chain's settings were reached one hand step at a time: the divisor's width m went
8 → 7, the root 8 → 13 bits, the tail schedule and one CX pair were tuned for margin.
**Nobody has an exact model of the 36-qubit chain**, so nobody has searched its settings
jointly. Every setting has a price that is now measured (headroom.md 1.3 to 1.5):

- one quotient digit of the main division: 18.25 Toffolis and a rotation, 25.4
  Toffoli-equivalents, **1.52%** of the cost;
- one row of the correction division: about 16 Toffolis, 1%;
- the margin: 4.62 Toffoli-equivalents per doubling (0.28%); the record keeps 9.5% of the
  largest margin there is and runs at 99.88% of the tolerance at its worst x (484);
- the rotation side: 235.84 today, 216.91 at the positional floor (window 35), 1.13%;
- one wire of the 24-wire division field: 46.4 Toffolis, **2.78%**, if one fed dividend
  bit can go (family C);
- a feature bit (an AND and a rotation): 8.15 before its undo, against 25.4 for a digit.

This lane is family D of headroom.md, and it also holds the kill experiments of families
C (35 qubits), G (m = 6), H (rotations) and I (a small table).

## Hypothesis and predicted cost

1. An integer model reproduces the record's phase word on every x, and with it the
   verifier's margin (58,803,256 units of 2^-64 turn at x = 484) and cost.
2. The record's settings are a local point, not the optimum: a joint search finds
   **−1% to −3% at 36 qubits (58,320 to 59,530)**. Chance 0.45 for 1% or more.
3. A variant with a 23-wire field (15 fed dividend bits) or with m = 6 passes on every x
   at a price under the break-even of one wire (+47.7 Toffolis): **35 × 1,685 = 58,980**,
   range 57,650 to 60,030. Chance 0.4. The other session builds it.

## Starting point

| What | Where | License |
|---|---|---|
| The exact model and the stage formulas of the family at 39 qubits and before (the specification to re-write as our own code; read as text, never run) | `data/public/_src/dataset/danishlynxthembones/vqcc-thembones-milestone-generators/vqcc-thembones-milestone-generators.zip.d/invsqrt/src_dq18c/`: `invsqrt_sw_model.py` (model and angle LP), `invsqrt_fc_gen.py` (`ref_norm`, `ref_root`, `st_centre`, the stage docstring), `invsqrt_fc_arith.py`, `invsqrt_fk_router.py` | Apache-2.0 (LICENSE and NOTICE in the dataset; `credits/invsqrt/src-thembones-generators.md`) |
| The circuits whose words the model must reproduce | `data/public/invsqrt/c639a045edc8.kmb` (39 qubits, that generator's output: 63,054.92 at rung 1, worst error 0.999555 at x = 89) and `19ac00a3612d.kmb` (36 qubits: 60,127.34 at rung 1, worst error 0.998823 at x = 484) | Apache-2.0 (`credits/invsqrt/`) |
| What is already read out of the record | public.md 5.6 (DIV1 is the root continued: the operand table and where the root bits sit), 5.3 (the 33 angles), 5.5 (the margin CX pair, the parameters m = 7, R = 0, MR = 0, H = 0); headroom.md 1.2 (the 24-wire field: 8 remainder wires and 16 fed bits at instruction 6,650) | ours |
| Our tools | `gen/invsqrt/pubscan.cc` (the state of every wire after every instruction for 2,048 inputs; the pattern for your all-x scan); `docs/invsqrt/tools/scanlib.py` (`chain_series`: n, k, Q, δ as integers), `peak.py word` (the rotations: instruction, wire, weight), `floors.py` (the verifier's target and tolerance for every x) | ours |
| The LP solver | `scipy.optimize.linprog` (HiGHS inside) in `.venv`; no stand-alone solver is installed (kit request 1 in headroom.md section 6) | |

## Milestones

Each ends in a measurement. Until a circuit of ours exists, the measurement is the
model's prediction for a public file against our verifier's result for that file,
entered in the ledger as `./ev run invsqrt <public file> --public --rung 1 -H "<what the
model predicts>" -p <predicted cost>`. Lane notes: `docs/invsqrt/lane-invsqrt2.md`.

| | Day | What | Measurement | Predicted |
|---|---|---|---|---|
| M1 | 1 | **The word scan.** `gen/invsqrt/wordscan.cc` on the kit: for every x, the bit each rotation acts on when it fires, the Clifford and T part of the phase, and optionally the wires at a given instruction (`--state-at`). Then the phase from the bits and the file's angles, against the verifier's target and tolerance | the margin and worst x recomputed from the scan for `19ac00a3`; `./ev run ... 19ac00a3612d.kmb --public --rung 1` | margin 58,803,256 units at x = 484, to the unit; cost 60,127.34 |
| M2 | 1 to 2 | **The LP.** Max-min-margin angles for a given set of word bits over all x, by cutting planes on the worst points (scipy). Run it on the record's own bits | LP margin over the file's margin | 1.00 (the public says the angles are optimal). Above 1.02 is a finding: the same circuit with our angles, 33 × 0.56 × log2(ratio)/4 Toffoli-equivalents cheaper |
| M3 | 2 to 3 | **The model at 39 qubits.** Our own code (`gen/invsqrt/imodel.h`, `.cc`; C++, so the generator can call it), the chain of `c639a045` from the public specification: n, k, Q, δ, the two division digit strings, the higher-order word, the dividend, the quotient digits, the routed word | mismatches between the model's word and the scanned word over all x; `./ev run ... c639a045edc8.kmb --public --rung 1` | 0 of 3,133,452; cost 63,054.92, worst error 0.999555 at x = 89 |
| M4 | 3 to 5 | **The model at 36 qubits.** The record's chain: the root continued to 13 bits in place of the first division, what DIV2 divides, the short higher-order stage and its merge into the dividend N, MAIN's fed bits (16 by the count of headroom.md 1.2; the model confirms or corrects it) and five tail rows with their rounded divisor, the CX pair. Each stage checked against the wires of the scan at its cut (`--state-at 1810, 3930, 5920, 6650, 9020`) | mismatches of the word over all x; the stage values handed to the other session as `model --x` | 0 of 3,133,452 |
| M5 | 6 | **The price table and the one-step sensitivity table** (`docs/invsqrt/model.md`). Prices: Toffolis forward and back per row by divisor width, per stage, from headroom.md 1.3. Steps, each with the angles re-solved on every x: one fed dividend bit fewer (the 23-wire field), one guard bit fewer in the higher-order word, one digit fewer in DIV2, the root one bit shallower or deeper, each tail row dropped or added, window 35, m = 6 | per step: pass or fail on every x, margin, predicted C and Q | at least one step passes and saves ≥ 15 Toffoli-equivalents (0.9%); the 15-fed-bit step passes with a margin ≥ 1e-12 turn (chance 0.4) |
| M6 | 7 to 8 | **The joint search**: the discrete settings together, the LP inside, feature bits (an AND of two word or flag bits, one rotation) priced at 9 to 10 with their undo; a table for the higher-order term priced by its row count | the three best variants with predicted cost, each passing on every x in the model | best at 36 qubits ≤ 59,530 (−1%); best at 35 ≤ 58,980 |
| M7 | 9 on | **The best variant built**: on the other session's generator (`gen/invsqrt/chain36*`), as `gen/invsqrt/variant_<name>.cc` that calls its stages with other settings; angles from the LP | `./ev run` to rung 2; the model's predicted C against the measured C | the model's cost to within 0.3% (180 units); the circuit under 60,127.78 |

After M7 the lane goes on by the `vqcc-lane` loop: the next variant by predicted gain,
built, measured, the price table corrected from what the circuit showed.

## Kill criteria

- **M2**: the LP does not reproduce the file's margin to 1% within a day: use the file's
  angles as they are and move on; come back to it at M5.
- **M4, timeboxed to three days**: if the higher-order stage or DIV2 does not come out
  exact by the end of day 5, stop decoding them. Read the dividend N itself from the
  wires at instruction 6,650 for every x (the scan's `--state-at`) and model only MAIN
  and END exactly; the search then covers the fed bits, the tail schedule, the window and
  features, which is where C's question sits. Tell `invsqrt` which stages they must read
  from the scan themselves.
- **M5, the one that matters**: no single step passes with a saving of 0.5% (300 cost
  units) or more, and the 15-fed-bit step fails. Then the record is locally tight. Give
  the structural settings two more days (m = 6 priced exactly, the root at 12 and 14
  bits, a table for the higher-order term); if the best predicted gain is still under
  0.5%, write `DRY` to the inbox with the table. What to switch to: the same model on
  the 39-qubit arithmetic, to predict family E's variants at 37 and 38 qubits
  (headroom.md 3.2) before anybody builds them.
- **M7**: the built variant misses the model's cost by more than 1%: the price table is
  wrong; fix the table from the circuit's profile before building a second variant.
- A variant counts as passing only on every x, with the exact integers of the verifier
  (`floors.py` has them). No sampled acceptance.

## Out of scope: the other session owns it

- **Instructions.** Rows, adders, carries, measurement and repair, the undo, the wire
  layout, width by layout, solver work on a row. You do not write generator stages; you
  emit a circuit only by calling the other session's stages with other settings (M7).
  If a price in your table looks improvable, tell `invsqrt`; do not improve it.
- The undo half (END's re-coding onto 33 data wires, the undo's rows), the undo premium
  (family B) and the solver experiment on its rows. Your model covers the forward chain
  and the phase word; it does not have to model the undo.
- Your files: `gen/invsqrt/wordscan.cc`, `gen/invsqrt/imodel*`, `gen/invsqrt/
  variant_*.cc`, `docs/invsqrt/tools/` scripts of your own, `docs/invsqrt/model.md`,
  `docs/invsqrt/lane-invsqrt2.md`, `runs/invsqrt/` in your worktree. Theirs:
  `gen/invsqrt/row.cc`, `gen/invsqrt/chain36*`, `docs/invsqrt/lane-invsqrt.md`. `kit/`,
  `tools/`, the build files and the ledger are the kit owner's: ask through the inbox
  (`~/code/vqcc/runs/inbox.md`); kit request 3 of headroom.md (per-x output from the
  verifier) would replace your word scan.
- Submissions and rung 3 are the integrator's.

## What to land, and when

- Day 1: `wordscan.cc` and the lane notes. It is the tool the other session needs first.
- M3 and M4: `imodel.h`, `imodel.cc` as soon as a stage is exact, stage by stage, with a
  note in the lane notes on what each stage computes. The other session's `model --x`
  waits for M4.
- M5: `docs/invsqrt/model.md` with both tables. It answers family C's question; write
  the answer in one line to the inbox for the integrator.
- Every variant: its settings, the model's prediction, the ledger id of its run.
- Commit on `invsqrt2`, files staged by name, the message ending with the attribution
  line your session is given; then `git rebase main`, `git -C ~/code/vqcc merge
  --ff-only invsqrt2`, `git -C ~/code/vqcc push mirror main`. Nothing leaves this machine.
