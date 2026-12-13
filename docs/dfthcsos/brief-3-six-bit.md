# Phase 2 brief, dfthcsos session 3: 6-bit words

You are a **Phase 2 lane** of Jake's entry in Google Quantum AI – Verifiable Quantum Circuit Compilation:
task dfthcsos (B3), role `dfthcsos3`, worktree `~/code/vqcc-dfthcsos3`. Follow the `vqcc-lane` skill. Read
CLAUDE.md, PLAN.md (its Status first) and `kit/README.md`, then `docs/dfthcsos/headroom.md` (§1.3, §2 and
§3.3 are yours), `docs/dfthcsos/lane-dfthcsos.md` (the table lane's measurements: what its fitter and its
staged rounding do at 7 bits) and `docs/dfthcsos/lane-dfthcsos2.md` (the loader compiler). You run
unattended; decide, write the decision down, carry on.

Written Dec 3 by the integrator, when the invsqrt task went to maintenance and its session's slot came here:
the headroom ranking's third family, the best one on any task that no lane was working.

## The family and why

The cost is λ_eff × T_tot × Q_tot. The public best (`2b50c5450c6a`, 244,297,118.60, the task's base) uses
7-bit angle words in 5 registers (J = 5, brot 7, 35 qubits) and 15 loaders. **6-bit words with J = 6**
keep the word registers at 36 qubits, need 13 loaders instead of 15, cut the Givens rotations by about 300
Toffolis, and make B ≤ 32 legal for Q (headroom.md §1.3, §3.3). The history says a word width can fall
without new vectors: the public went from 8 to 7 bits with 1,144 to 1,143 vectors, by word-level search.

The table lane (`dfthcsos`) works the shape at 7 bits (small groups); you work the word width, first at the
public shape. You meet at the same file format, and the loader lane (`dfthcsos2`) compiles both.

## Hypothesis and predicted cost

A 6-bit table at the public shape (9,127,45) meets the gates (ε₁, ε₂ ≤ 20 mHa, Λ > 49, E_gap > 3.914898)
with at most a few percent more λ_eff.

| outcome | shape | T | Q | cost | against our best |
|---|---|--:|--:|--:|--:|
| target | (9,127,45), 6 bits | 5,590 + 4,137 + 1,650 + 335 = 11,712 | 406 | **222.84M** | −8.8% |
| with the table lane's target shape | (18,63,23), 6 bits | | | 180.88M | −26.0% |
| at 7 bits, nothing gained | | 12,872 | 405 | 244.30M | 0 |

(loaders at the public engine's price per row; price any variant with `docs/dfthcsos/tools/shape_floor.py`
and `shape_cost.py` before fitting it, and with `gen_dfthcsos_compile` once a word table exists.) The
headroom map gives the target one chance in four.

**What is already known against it** (headroom.md §3.3): rounding the public words to 6 bits and refitting
the weights gives 520.9 mHa, 26 times the gate. That rules out rounding and nothing else: by the same
measure the 7-bit table could not exist either. The table lane's staged rounding (most sensitive angles
first, stages sized by predicted damage, a refit after each) took its continuous control at the public
shape from 13.0 mHa to 21.1 mHa on 7-bit words, against 440 times that for independent rounding
(`lane-dfthcsos.md`, "Rounding the control to 7 bits"). **Correction, Dec 3 14:06** (the table lane): that
21.1 is an any-range table, 21% of its angles outside [−π/2, π/2), whose words the loader compiler cannot
take. `round_gpu.py` now rounds in the signed range by default (6-bit words in [−16, 15]) and holds free
angles inside it; the held result on the control (`r7s_hold`, in `lane-dfthcsos.md`) is the 7-bit
yardstick. Round in the signed range, and start from no signed rounding made before `55e3136`.

## Starting point

- The table lane's tools, used as they are, never edited: `docs/dfthcsos/tools/fit_gpu.py` (continuous fits
  on the GPU, float32 against a float64 reference), `round_gpu.py` (staged rounding; it takes `--bits 6`),
  `dfthc_ref.py` (the official numerics, unchanged), `floors.py`, `shape_floor.py`, `shape_cost.py`. Their
  torch environment is `~/code/vqcc-dfthcsos/runs/dfthcsos/venv-gpu`: run its python, install nothing into
  it. A tool you need changed: copy it to a file of your own (below) and say in its header where it came
  from, or ask `dfthcsos` through the inbox.
- The table lane's continuous control at the public shape and its rounded tables are in
  `~/code/vqcc-dfthcsos/runs/dfthcsos/fits/` (`ctrlL.npz` and the `r7*` files): read them, copy what you
  start from into your own `runs/dfthcsos/`.
- The base `data/public/dfthcsos/2b50c5450c6a/` (Apache-2.0, `credits/dfthcsos/2b50c5450c6a.md`), the table
  every number is measured against.
- Loaders for a 6-bit table: `build/clang-release/gen_dfthcsos_compile <words.npy> <out_dir> --J 6 --brot 6`
  (without `--brot 6` it builds 7-qubit word registers and the official decode reads 7-bit words: a wrong
  candidate) and `gen_dfthcsos_prove <out_dir> --addresses <A> --words <words.npy>` (the loader lane's
  compiler, `docs/dfthcsos/loaders.md`). Its plans are not at the
  public's quality yet (3,657 a pass on Flouro's table against 3,225): price a table's loaders with it,
  and ask `dfthcsos2` for the real circuits when a table passes the gates.
- `./ev run dfthcsos <dir> -H ... -p ...` climbs the ladder on a whole candidate (a directory with
  `angle_k_*.kmb` and `submission.npz`).

## Milestones

Each ends in a measurement, with the prediction written first (lane notes, and the ledger for a candidate).

1. **The first experiment** (day 1). Staged rounding to 6 bits of the table lane's continuous control at
   the public shape (`round_gpu.py --bits 6`, the budgeted settings that gave 21.1 mHa at 7 bits), and of
   the base's own table refit as a continuous start. Measure: error_2 on the integer words, and how it
   falls stage by stage. **Under 40 mHa and still falling: go on. Flat above 100 mHa: stop and write DRY.**
2. **Both gates at 6 bits** (days 2 to 4). The one-body side (ε₁, 76 eigenvector rows) at 6 bits, the
   weights refit, Λ and E_gap checked with `dfthc_ref.py`. Measure: the four official metrics on the
   integer table. Predicted: ε₂ under 20 mHa needs more continuous capacity than 7 bits did; say how much.
3. **A whole candidate** (day 5 on). With `dfthcsos2`: 13 loaders compiled and proved for the table, then
   `./ev run` to rung 2. Predicted 222.84M at the public engine's loader price, more at the compiler's
   today; write both.
4. **Then the shapes**: the table lane's best passing shape at 6 bits, and B ≤ 32 (legal for Q only at 6
   bits).

## Kill criteria

- Milestone 1's test above.
- Five session-days with no 6-bit table under 25 mHa on ε₂: write DRY with the curve.
- A passing 6-bit table whose loaders cost more than the 7-bit public's by more than the Givens and loader
  savings (about 1,500 Toffolis a pass): not a candidate; record it and go to the shapes.

## Out of scope, and whose it is

- The shape at 7 bits, mixed-sign squares, λ polish: the table lane, `dfthcsos`.
- Loader circuits: `dfthcsos2`. You hand over a table (`words.npy`, `submission.npz`), you get circuits.
- The task's public sweep: `dfthcsos`. The task's base: `dfthcsos2`.

## Machine, files, landing

- **The GPU is shared** with the table lane: every GPU job is `./q --gpu -n 2 -m <GB> -- ...`, one at a
  time, and the queue takes turns between the two lanes. Under half the card's 12 GB; it also drives
  Jake's desktop. Fits of many minutes on the CPU: `./q --long`.
- Your files: `docs/dfthcsos/lane-dfthcsos3.md` (lane notes, level table at the top),
  `docs/dfthcsos/tools/six_*.py` (list the folder after every rebase before creating a file: three lanes
  share it), `gen/dfthcsos/six_*.cc`, your worktree's `runs/dfthcsos/`.
- Land by the `vqcc-lane` skill. Nothing leaves this machine.
