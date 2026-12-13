# Phase 2 brief, dfthcsos session 1: the table (small groups)

You are a **Phase 2 lane** of Jake's entry in Google Quantum AI – Verifiable Quantum Circuit Compilation:
task dfthcsos (B3), role `dfthcsos`, worktree `~/code/vqcc-dfthcsos`. Follow the `vqcc-lane` skill. Read
CLAUDE.md, PLAN.md and `kit/README.md` first, then `docs/dfthcsos/headroom.md` (the map this brief comes
from; §1.4, §2 and §3.1 are the ones you need) and `docs/dfthcsos/public.md` §1 and §5. You run
unattended; decide, write the decision down, carry on.

## The family and why

The cost is λ_eff × T_tot × Q_tot. The public best (244,302,831.70; shape (R,B,C) = (9,127,45), 7-bit
words, 15 loaders) is 0.16% above a proved floor on λ_eff and has at most 11% left inside its own design
(headroom.md §2.6). The room is in the shape: the verifier's formula charges the inner state preparation
one sixteenth of a Toffoli per weight (R·B·C) and its workspace 15 qubits per bit of ⌈log₂B⌉. **The same
vectors and squares in more, smaller groups cost less**, and nobody public has tried a group size under
127 at 7 bits (headroom.md §3.1, §4).

You own the **table**: the shape, the word width, the tree, the integer angle words and the weights.
Session 2 (`dfthcsos2`, `docs/dfthcsos/brief-2-loader-engine.md`) owns the loader circuits.

## Hypothesis and predicted cost

A DFTHC factorization of FeMoCo with groups of B ≤ 63 meets the gates (ε₁, ε₂ ≤ 20 mHa, Λ > 49,
E_gap > 3.914898) at 7 bits with at most about a third more vectors than the public's 1,143.

| outcome | shape | T | Q | cost | against the public best |
|---|---|--:|--:|--:|--:|
| target | (18,63,23) | 11,103 | 387 | **201.36M** (16.66× the reference) | −17.6% |
| best case | (24,47,17) | 10,628 | 387 | 192.74M | −21.1% |
| needs a third more vectors | (24,63,17) | 12,149 | 387 | 220.33M | −9.8% |
| fallback above B = 64 | (14,79,29) / (12,95,34) | 11,451 / 12,017 | 404 / 405 | 216.79M / 228.08M | −11.3% / −6.6% |
| nothing below B = 127 passes | | | | 244.30M | 0 |

(λ_eff 46.8627; loaders at the public engine's 215 each, scaled by table size:
`docs/dfthcsos/tools/shape_floor.py`. Price any shape with it before fitting it.) My estimate when writing
this: 15% for the target row, 50% for some row above the last.

**What is already known against it** (headroom.md §3.1, probes of Dec 3): the public table cut into 18
groups, vectors then freed, reached 56.5 mHa in 15 minutes and was slowing down. The same method and
budget brought a noise-damaged copy of the public 9-group table back to 17.07 mHa. The split start was a
solution built for 9 groups, so it is not a verdict, but equal capacity is not the way to bet: **your
first job is a capacity scan**, how many vectors and squares B = 63 needs, and the price table says how
many you can afford (about +60% vectors or 2× squares is break-even).

## Starting point

- `docs/dfthcsos/tools/probe_fit.py`: error_2 in the packed pair basis, weights refit with fixed vectors,
  a joint L-BFGS over continuous vectors and weights (gradient checked against finite differences), about
  0.3 s a step on 8 threads. It fits error_2 only and keeps one-signed squares. It is the seed of your
  fitter, not the fitter. `dfthc_ref.py` loads the official reference and numerics unchanged;
  `floors.py` splits Λ into its three pieces.
- The licensed table to measure against and to warm-start from: Aaron Flouro's
  `data/public/dfthcsos/a6f864cf6dea/` (Apache-2.0 by its own NOTICE, `credits/dfthcsos/a6f864cf6dea.md`;
  cost 244,318,102.78). Do not build on `7961b0d6d9ae`: its weights have a second-hand licence
  (headroom.md §5).
- To read, not to run: the ThemBones fit tools (Apache-2.0, `data/public/_src/dataset/danishlynxthembones/
  vqcc-thembones-milestone-generators/…zip.d/chem/tools`) and any-context's refit code (Apache-2.0,
  `data/public/_src/github/any-context/kaggle-google-quantum-ai/tools/chem_refit.py`). Anything you port
  gets a `credits/dfthcsos/` entry.
- The structure a fit must keep to hold λ_eff at its floor (headroom.md §2.1): every weight of a square of
  one sign; the offset W opposite to s = Σ_b w with |W| ≥ |s|; E_gap just above its floor; the positive
  eigenvalues of h1′ small. Then λ_eff ≈ 46.79–46.87 whatever the shape.
- float64 numpy/scipy; no JAX or torch in `.venv`, none needed so far.

## Milestones

Each ends in a ladder run. Write the prediction with `shape_cost.py` before the run; the numbers below
are my own estimates of those predictions.

0. **A reference loader generator** (half a day). `gen/dfthcsos/reference.cc`: kickmix's unary lookup per
   batch, for any words file, emitting the organizers' sample exactly. It lets any table climb rungs 0–2
   before session 2 has an engine. Run: `./ev run dfthcsos <sample re-emitted> -p 3355599588.32`, the
   reference cost to the cent. (If the kit owner has delivered loader-less evaluation, headroom.md §6
   request 2, skip this and use that.)
1. **The numerics chain, on a table that already passes** (1 day). Your fitter's weights (W, H2_I) at
   Flouro's fixed words, all gates handled by your code (ε₁, ε₂, E_gap, the sign structure, margins of
   1e-7 Ha), with his 15 loaders unchanged. Run to rung 3: predicted 244.31M, equal to his within 60 ppm.
   This proves your Λ, E_gap and ε₁ agree with the official numerics, and gives us a candidate at the
   public frontier with a clean licence. Pushing the positive eigenvalues of h1′ down is worth at most
   0.16%; take what comes, do not chase it.
2. **The feasibility frontier, continuous** (2–3 days). A fitter from scratch (many starts; not only
   L-BFGS from a split table) with the vectors continuous and the structure above. Control first:
   (9,127,45) must reach 17 mHa or better (the probe reached 17.07 in 15 minutes from a damaged copy of
   the public table). Then B = 63 and B = 47 over R and C, and (14,79,29), (12,95,34): for each B the
   least vectors and squares that reach the control's value plus 1 mHa (the public table needs about
   3 mHa between its continuous value and the gate for the integer words). Pick the
   cheapest by `shape_floor.py`. Ladder run for the pick: the continuous table rounded to 12 bits (rounding
   is safe there: the reference's 12-bit rounding leaves 18.6 mHa) with reference loaders, rung 1: the
   official ε₂ and ε₁ under 20 mHa. Its cost is large and is not the point; the gates are. For
   (18,63,23) at 12 bits, J = 8 and unary loaders the model gives T 29,795, Q 719, about 1,004M.
3. **Integer words at 7 bits** (3–4 days). Word-level search on the picked shape: the words as integers
   with the weights refit as they move (coordinate moves scored by exact incremental error_2; freeze and
   refit; the 76 one-body rows as their own search for ε₁). Ladder run with reference loaders, rung 2:
   gates passed; for (18,63,23) the predicted cost with unary loaders is about 742M
   (T 2·15·1,208 + 4,691 = 40,931, Q 387).
4. **With session 2's loaders** (as soon as its compiler takes a new table). Rung 3. Predicted for
   (18,63,23): 201–210M (215 to 231 Toffolis a loader). This is the first candidate for the integrator.
5. **Then, in this order:** mixed-sign squares as an option of the fitter (the objective becomes the
   modeled cost; 0.178% per Ha of Λ; headroom.md §3.4); 6-bit words with J = 6 on the best shape
   (§3.3: 222.8M at the public shape, 180.9M at (18,63,23)); fewer low bits on insensitive word columns
   (§3.5).

## Kill criteria

- Milestone 2: if B ≤ 63 stays above 30 mHa at 1,134 vectors **and** above 20 mHa at 1,512 vectors
  ((24,63,17)), with the control at 17 or better, small groups are dead at 7 bits. Try (14,79,29) and
  (12,95,34) once each. If they fail too, switch to milestone 5's list on the public shape, 6-bit words
  first.
- If the control itself cannot reach 18 mHa from scratch in two days, the fitter is the problem, not the
  shape: fix it before judging any shape.
- Milestone 3: if the integer search is still above 25 mHa after 4 days on a shape whose continuous value
  is 17 or better, write down the curve and ask for the Dell (headroom.md §5) before giving up.
- A hard look after 5 session-days in any case: write what the frontier looks like in
  `docs/dfthcsos/fits.md` and land it.

## Out of scope (session 2 owns it)

Loader circuits beyond the reference generator of milestone 0; the batch size J as a loader knob; wires,
dead words and gauge choices, which change words without changing vectors. You hand over a table
(`words.npy`, `submission.npz`, the tree); session 2 returns loaders and the Toffolis each word column
cost, and may ask for relations to be planted. Do not edit `kit/`, `tools/`, `ev`, `q`: ask the kit owner
(headroom.md §6 lists what this lane needs).

## What to land and when

- `gen/dfthcsos/reference.cc` at milestone 0; the fitter under `docs/dfthcsos/tools/` (or
  `gen/dfthcsos/` if it becomes C++) as it grows; `docs/dfthcsos/fits.md`, one row per shape fitted
  (shape, vectors, squares, continuous error_2, integer error_2, command, time), updated every day.
- Tables that pass rung 1 go to `runs/dfthcsos/tables/<name>/` (git-ignored) with their hashes in
  `fits.md`.
- Land on `main` at every milestone and at least daily (`git rebase main`, `git -C ~/code/vqcc merge
  --ff-only dfthcsos`, `git -C ~/code/vqcc push mirror main`). Long fits go through `./q`, in the
  background; nothing leaves this machine.
