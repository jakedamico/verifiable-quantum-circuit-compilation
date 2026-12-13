# Phase 2 brief 4 (role `dfthcsos4`): the shape bet, small groups at 6 or 7 bits, written for a full rebuild

You are a **Phase 2 lane** of Jake's entry in Google Quantum AI – Verifiable Quantum Circuit Compilation:
task dfthcsos (B3), role `dfthcsos4`, worktree `~/code/vqcc-dfthcsos4` (`scripts/session/worktree.sh
dfthcsos4` makes it). Follow the `vqcc-lane` skill. Read CLAUDE.md, PLAN.md (Status first: Dec 3 has the
evening's state), `kit/README.md`, then `docs/dfthcsos/headroom.md` §1.3, §1.4, §2, §3.1, §3.3, and the two
closures this brief reopens: `docs/dfthcsos/lane-dfthcsos.md` "Small groups at 7 bits: DRY" and
`docs/dfthcsos/lane-dfthcsos3.md` "DRY: the evidence in one place". You run unattended; decide, write the
decision down, carry on.

Written Dec 3 by the integrator for Jake's weekend rebuild lanes. **It is a long bet**, written because the
board's top teams are 4.9% above us on the mean and the shape is the one place on dfthcsos where a gain of
that size is priced. Read "What is closed" before anything: both halves of this bet were closed on Dec 3 by
measurement, and this lane exists only to test the one thing those closures did not test.

## The goal and the number to beat

The cost is λ_eff × T_tot × Q_tot. Our entry is the public best, held by our generator
(`gen/dfthcsos/base.cc`): `2b50c5450c6a`, **244,297,118.60**, 13.736× the reference (rung 3, Dec 3),
shape (R,B,C) = (9,127,45), 7-bit words, J = 5, 15 loaders, T 12,872, Q 405, λ_eff 46.8616 (0.16% above the
proved floor 46.7862, headroom §2.1). The shape is where the formula has room (headroom §3.1):

| shape | bits | predicted cost | against the base | at the loader price of |
|---|---|--:|--:|---|
| (18,63,23) | 7 | 201.36M | −17.6% | the public engine (215 a loader) |
| (24,47,17) | 7 | 192.74M | −21.1% | the public engine |
| (9,127,45) | 6 | 222.84M | −8.8% | the public engine |
| (18,63,23) | 6 | 180.88M | −26.0% | the public engine |
| any of the above | | **add about 9%** | | our compiler today (3,530 a pass on the public table against 3,225) |

Price every shape with `docs/dfthcsos/tools/shape_cost.py` and `shape_floor.py` before fitting it, and with
`gen_dfthcsos_compile` once a word table exists. A 10% gain on dfthcsos is 3.2% on the board's mean.

## What is closed, and why (do not redo)

- **Small groups at 7 bits** (Dec 3, 16:00, `lane-dfthcsos.md`): from random starts under identical
  treatment every smaller group loses at equal capacity, (12,95,34) +3.3 mHa, (18,63,30) +6.7, (14,79,29)
  +8.2, (18,63,23) +10.6 against the control's 19.21. The loss is **vector sharing, not rank**: a square of
  rank ≤ 63 with its own vectors costs nothing (4.08 mHa with 405 squares). Below about 127 vectors a group
  stops being overcomplete enough to serve all its squares. B ≤ 63 at 1,134 vectors reached 29.85; the
  1,512-vector test was not run because (24,63,17) at that size prices above the base at our compiler.
- **6-bit words at the public shape** (Dec 3, 16:31, `lane-dfthcsos3.md`): both gates missed by about 2.3×.
  The 6-bit rounding pays **1,934 mHa² against 276 at 7 bits** by the same recipe (7×), against the gate's
  whole budget of 400; the one-body rows reach 47 to 50 mHa against the 20 gate (the annealer beats the
  public at 7 bits, so this is the grid, not the search).
- **What Dec 3 evening changed** (and the only reason to reopen): the rounding itself. The table lanes
  found our 7-bit rounding is the binding gap even at the public shape (21.12 mHa uncoded, gate 20), ported
  ThemBones' ordering model (about 7% less damage in the model) and are porting their rounding
  (`chem_cd7_round.py`, Apache-2.0); codes chosen after rounding cost 1.8 mHa² a relation; dfthcsos3's
  one-body annealer reaches 13.7 mHa uncoded at 7 bits. **Whether a better rounding moves the 6-bit grid by
  the factor of 5 it needs is the open question**, and the small-group capacity question has not been asked
  with more than 1,134 vectors.

## The first experiment, and the kill

**Update, Dec 4 07:05 (integrator): step 2 was run on the three dfthcsos lanes and the brief is DRY at
today's engine.** At B = 63, from random starts under the control's treatment, the vector count decides:
1,134 vectors 27.0 to 28.0 mHa (C 23 to 26 moves it under 1), 1,512 16.8, 1,764 14.9, against the control's
17.2 at 1,143 vectors (`lane-dfthcsos.md`). The shapes our compiler prices under the base are R = 18 (A 1,210,
253 a loader, calibrated on a real port table at 3,800 a pass); the shapes with enough vectors have A 1,588 and
up, past the 128-qubit wall, at 439 to 507 a loader, and no build priced reaches the 260 to 290 they would
need (`lane-dfthcsos2.md`, `lane-dqi2.md`). Smaller groups cost lambda only +0.08% (`lane-dfthcsos3.md`).
What would revive it: a loader near 260 at A 1,588 (none known), and nothing else.

**Update, Dec 4 04:45 (integrator): day 1 was run early by `dfthcsos3` and the 6-bit half is CLOSED.**
With the ported rounding on main (ThemBones' `chem_cd7_round.py`: ctrlL uncoded 19.66 mHa at 7 bits,
21% less damage, lambda_eff back to 46.904 after `refit.py`), the one-body rows on the 6-bit grid reach
32.2 mHa at the lambda-optimal offsets and plateau near 27.5 with the offsets bent to them (+1.8% lambda),
against this brief's 25 and the gate's 20 (`lane-dfthcsos3.md`, "shape brief day 1"; the same tools give
11.64 at 7 bits). **This lane, if started, begins at step 2 at 7 bits**, with the port as its rounding.
Two more facts from the night of Dec 3 to 4 bear on step 2's pricing: our compiler's loaders are being
rebuilt (`lane-dfthcsos2.md` and `lane-dqi2.md`, the engine line's price at the top: about 216 to 221 a
relation loader at 6 relations a batch, 186 to 195 at 12), and a re-rounded table reaches the base's
lambda within 0.09% when its two-body passes with a little slack (`lane-dfthcsos3.md`, 04:11).

The accuracy gate decides, in this order, and the lane stops at the first failure:

1. **Day 1: the 6-bit grid with the best rounding we have.** On the table lanes' continuous control at the
   public shape (`ctrlL`, 13.03 mHa continuous), round to 6 bits with the ported rounding (whatever is on
   main from the `dfthcsos` and `dfthcsos3` lanes: the order model, the port, codes after rounding, the
   one-body annealer; use their tools, never edit their files). Measure the two-body rounding damage in
   mHa². **Pass: under 600 (1.5× the gate's budget; the continuous error can then be cut to fit). Kill the
   6-bit half: over 1,000.** The one-body rows the same day with dfthcsos3's annealer on the 6-bit grid:
   pass under 25 mHa at the λ-optimal offsets.
2. **Days 2 to 4: small groups with more capacity**, at whichever word width survived step 1. A capacity
   scan at B = 63: (18,63,C) and (24,63,C) with the vectors raised from 1,134 toward 1,800 and C from 23 to
   34, each fitted with the table lane's GPU fitter (`docs/dfthcsos/tools/fit_gpu.py`), priced first with
   `shape_cost.py` at **our** compiler's loader price. **Pass: a shape that prices at least 5% under the base
   at our compiler and reaches the continuous error the rounding of step 1 leaves room for (about 11.4 mHa
   at 7 bits today). Kill: no such shape by day 4.**
3. **Then a whole candidate**: the integer table through the co-design chain (rounding, exact conversion to
   the signed range, the one-body rows, `refit.py`, `pack_candidate.py`), loaders from
   `gen_dfthcsos_compile` (with `--J 6 --brot 6` at 6 bits) proved by `gen_dfthcsos_prove`, then
   `./ev run dfthcsos <dir> --rung 2`. A pass with a gain goes to the inbox for rung 3.

Kill date: **day 4 without a shape that passes step 2: write DRY with the curves.**

## The descent, once a candidate stands

By the `vqcc-lane` skill: the level table of the candidate (λ_eff, inner preparation, workspace, Givens,
loaders), each pushed one level down: the refit to the λ floor, planted relations from the co-design family
(its tools, at 1.8 mHa² a relation, 5 Toffolis a loader saved), the loader engine's improvements as they land
on main.

## Resources

- **The GPU** (RTX 5070, 12 GB, it also drives Jake's desktop): every GPU job through `./q --gpu -n 2 -m <GB>`,
  one at a time; GPU jobs take turns between sessions in a round of their own. `./q gpu off` holds them all
  when Jake games; your jobs wait. Never load CUDA outside `./q --gpu`.
- **The queue**: CPU fits and scans of many minutes through `./q --long -m <GB>`; anything that may pass 2 GB
  declares its peak. **The Dell** (`tools/dell run`): CPU-only jobs that name their inputs (14 cores, 14 GB,
  no GPU).
- **Files**: yours under `docs/dfthcsos/tools/shape4_*.py`, `gen/dfthcsos/shape4_*.cc`,
  `docs/dfthcsos/lane-dfthcsos4.md`, your worktree's `runs/dfthcsos/`. The four dfthcsos lanes' files are
  theirs: read and run their tools, never edit them (list the folder after every rebase before creating a
  file). Credit any public table or tool you build on in `credits/dfthcsos/`.
- Land with `scripts/session/land.sh`. Read the inbox lines that name you between steps.
