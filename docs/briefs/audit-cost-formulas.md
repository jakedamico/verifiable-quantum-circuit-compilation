# Phase 2 brief (role `dqi4`, after family C's outer half): where is the board leaders' lead?

You are the `dqi4` lane, continuing in `~/code/vqcc-dqi4` with your conversation. Your half of
family C closed with evidence on Dec 3 (DRY, 17:00). Work by the `vqcc-lane` skill. Written Dec 3
by the integrator. This is a two-day research family across the three tasks; you build no
circuit in it, you hand priced levers to the task lanes.

## Why

Our entry is the public frontier, emitted by our generators: **33.62341** on the board. The
public leaderboard on Dec 3 (Kaggle CLI, `competitions leaderboard --show`) has twelve teams
above it: 35.26648, 35.03188, 34.38385, 34.16254, 34.10444, 34.09100, 33.98705, ... None of them
has published how. A score is the geometric mean of three ratios, so 35.27 against 33.62 is
**1.049 on the mean, about 15% of cost removed across the three tasks**, or 4.9% on each.

Our six maps say the opposite: every family priced today closed near its floor (invsqrt's rows,
higher-order block and carry rules; DQI's kernels, return trip, width, blocked decoding,
Liston's line, convert's ends; dfthcsos's small groups and 6-bit words). Either the leaders found
a design our maps did not consider, or our maps treated as fixed something the verifiers do not
fix. The second is cheap to check, and nobody has checked it as one question across the three
tasks.

## The work

1. **Read the three official verifiers' scoring code line by line** (`data/verifiers/invsqrt/`,
   `dqi/`, `dfthcsos/`; read as text, they are the objective): every term of each cost, every
   `ceil`, threshold, table, branch and default, every place where a choice of the submission
   changes how a term is counted (what counts as a Toffoli, a T, a rotation and its ε, a qubit,
   a failure, a shot; DQI's R and its Clopper-Pearson bound; dfthcsos's k, ⌈log₂B⌉, the
   loader's 128-qubit cap, λ_eff's pieces, Q_total's max over pieces). Write each in
   `docs/audit.md` with what our base pays for it today.
2. **Mark every term our maps took as fixed** (`docs/<task>/headroom.md` sections 1 and 2) and
   ask of each: what would move it, and is our base just above a step where a small change of
   the submission crosses it? Price each with the task's own exchange rate (invsqrt: a qubit is
   46 Toffolis; DQI: a qubit 702, a failed shot a draw 1,451; dfthcsos: the formula in
   `docs/dfthcsos/tools/shape_cost.py`).
3. **What the public says**: the notebooks run since Dec 2 that score above 33.62 or claim a
   per-task number (`tools/pubnew`, `tools/kfetch source <owner/kernel>`, read as text), for any
   per-task score or hint of where a gain came from.
4. **Hand over**: one inbox line per priced lever, to the task lane that owns the region
   (`REQUEST (for <role>)`), and a summary for the integrator. Levers that need a new lane go to
   the integrator.

Rules: a lever is a legitimate choice of the submission that the verifier prices lower, never a
draw chosen for luck (the `vqcc-lane` skill, "Correctness first") and never anything the rules
forbid. Everything downloaded is read as text, never run.

Kill: two days, or earlier if all three verifiers are read and no term moves.

## Files

`docs/audit.md` (new, yours), `docs/audit-tools/` for any script. Land with
`scripts/session/land.sh`; read the inbox lines that name you between steps.
