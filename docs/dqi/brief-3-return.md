# Phase 2 brief 3 (role `dqi3`): the return trip, cheaper than the way out

You are a Phase 2 lane of Jake's entry in Google Quantum AI – Verifiable Quantum Circuit
Compilation (Kaggle), task B2 dqi: a Reed–Solomon syndrome decoder over GF(2¹²),
(m, n, b, r) = (4095, 70, 12, 2016), up to 35 errors, 840 syndrome qubits. Cost
`R(ε+) × Q² × T` over 102,400 shots (T = executed CCX, CCZ and CSWAP per shot); one failed shot
costs 0.46%. Your worktree is `~/code/vqcc-dqi3`, branch `dqi3`. Work by the `vqcc-lane` skill.
Read `CLAUDE.md`, `PLAN.md` (Status first), `kit/README.md` ("A public circuit as the base",
"Solvers", "The queue"), then `docs/dqi/headroom.md` (sections 1.3, 1.5 and 3.2 are yours),
`docs/dqi/lane-dqi.md` (the base lane's notes: the level table, the census, the reader, M5) and
`docs/dqi/public.md` §5. You run unattended; decide, write the decision down, carry on.

Written Dec 3 by the integrator. Jake, Dec 3: "just keep working towards an improvement over
the public best we have rn"; our DQI entry is the public best, emitted by our generator, and
nothing of ours is under it yet.

## The family, and why

Family R of headroom.md §3.2, ranked third there and the largest priced lever on DQI. Phase 1
measured that the base's reverse half costs **18,373 Toffolis more than its forward half**
(extract +8.3k, synthesis +6.9k, convert +3.1k; headroom.md §1.3). The cause is structural:
going forward a consumed value is measured away (HMR) and its phase correction deferred; coming
back the value must exist again so the correction can be applied and the product undone.

- **35 head recoveries.** Each head h_i is recovered as N(α_i)/B(α_i): one division in GF(2²⁴)
  (L), 315 to 414 Toffolis, 35 times.
- **The scale chains** of projective extract, rebuilt on the way back ("two value chains", 777 a
  round in hengck23's file); team ThemBones carry a 24-bit scale across the scan instead
  (`2c043a9afc55`, unextract 61,286 against the base's 62,845).
- **In-place inversions** X-measure their old input and repay its phase on the way back.
- The base lane measured one deferred correction across the whole decoder: a bit measured at
  instruction 82,294,459 is used once, at 131,867,280 (headroom.md §1.3).

The base lane (`dqi`) has this as its M7, weeks away; it is on the product kernels (M5, done)
and the synthesis stage (M6) now. You take R now, in parallel, on the same base.

## Hypothesis and predicted cost

Priced in headroom.md §3.2, each to be measured before it is built:

| Idea | Predicted | Basis |
|---|---:|---|
| Recover a head by a division over K (GF(2¹²)) where one coordinate is known from a leading coefficient | about −130 a head, −4.5k for 35 | §3.2 |
| Repay a correction of degree 3 under the measured bit, so it runs on half the shots | part of −2.85k already taken by the netlist; the rest unmeasured | research.md §4.3 |
| The carried scale (ThemBones' unextract) instead of the rebuilt chain | up to −1,559 | the cross-file table in `lane-dqi.md`; an upper bound until the stage contracts are read |

The lane's target is **−2k to −8k Toffolis a shot (0.6% to 2.5% of the DQI cost)** at Q 900 and
an unchanged failure rate. Chance 0.3 for −2k or better (§4).

## Starting point

| What | Where |
|---|---|
| The base, held as our generator | `build/clang-release/gen_dqi_replay emit <out.kmb> --from data/public/dqi/3fb3bafb43fe.kmb` (`gen/dqi/replay.cc` on `kit/replay.h`; 21 s and 3 GB: always `./q -m 4`). Apache-2.0, Syed Asad Ali named first (`credits/dqi/3fb3bafb43fe.md`) |
| The phases and their instruction ranges | `lane-dqi.md`, the level table: unsynthesis L 113.19M–115.70M, unextract M 115.70M–130.05M, N, the exit block O 131.31M–131.89M |
| Reading the netlist | `gen_dqi_dump` (instructions by range), `gen_dqi_tofsig` (every Toffoli's operand values on 2,048 shots; `--life-all`: every stretch a qubit is nonzero and what ends it), `gen_dqi_seams`, `docs/dqi/tools/reader.py` (wires and controls as trace forms over reference words), `regions.py`, `base_model.py` (the base's algebra; reproduces the true locator) |
| Proving a replacement | `docs/dqi/tools/ksites.py prove` (a range against its replacement on every input); SAT equivalence with the solvers on the PATH (`kit/README.md`, "Solvers") for blocks it does not cover |
| The failure sites | `lane-dqi.md`: 45 failing inputs, 43 an inversion of zero in extract. A change to the return trip must not raise the rate: rank every variant by cost at zero failures times the expected R at its measured rate (`docs/dqi/tools/floors.py`) |
| The licensed sources of the ideas | ThemBones' kit (`data/public/_src/dataset/danishlynxthembones/vqcc-thembones-milestone-generators/…/dqi/`), Tony Li's generators, hengck23's hand-off: read as text, never run; credit what you build on in `credits/dqi/` |

## Milestones

Each ends in a measurement, with the prediction written first (lane notes; the ledger for a whole
circuit: `./ev run dqi <path> -H ... -p ...`, rung 2 by default).

1. **The premium, unit by unit** (days 1 to 2). For each of the 35 head recoveries and each scale
   chain: its instruction range on the return trip, its Toffolis, the forward unit it undoes, and
   the measured bits it repays. A table in your lane notes that sums to the 18,373. Measured with
   `tofsig`, `reader.py` and `dump`. This replaces §1.3's three numbers with 35 + n rows.
2. **One head, cheaper** (days 3 to 4). The K-division recovery of one head written as a patch
   on the base (the head's range replaced, everything else replayed), proved equal to the base's
   range on every input, then the whole circuit through rung 2. Predicted: about −130 Toffolis a
   shot, the same failures.
3. **All 35** (day 5). The same for every head where the leading coefficient is known; rung 2,
   then 2,048,000 shots of our verifier for the rate. Predicted −4.5k (1.4%).
4. **The scale and the deferred repays** (week 2): ThemBones' carried scale on the base's wires,
   and corrections of degree 3 repaid under their bit; each priced from milestone 1's table
   first.

Rung 3 is the integrator's: write a `REQUEST` line when a variant passes rung 2 with a gain.

## Kill criteria

- Milestone 1 does not account for at least 15,000 of the 18,373 by day 3: the premium is not
  where §1.3 says; write what it is and re-plan before building anything.
- No head recovered cheaper, proved, by day 5: write `DRY` with the evidence.
- A variant whose rate on 2,048,000 shots is above 1.5 failed shots per 102,400: drop it.

## Out of scope, and whose it is

- The base, the product kernels, the synthesis stage, the census: the base lane `dqi`.
- Multiplier, inversion and division formulas found by search: `dqi2` (a four-day probe to
  Dec 7). Use its tables when it lands them; ask it in the inbox for a division formula.
- Submissions: the integrator.

## Files, and how your patches meet the base lane's

- Your patches live in a header of your own, `gen/dqi/patches_return.h`, with one function
  `void add_return_patches(vq::Replay &r)` that adds named patches (`r.add(...)`), and a
  generator of your own, `gen/dqi/return.cc`, that emits the base with them. Never edit
  `gen/dqi/replay.cc`: when a patch passes rung 2 with a gain, write the inbox, and the base
  lane includes your header so its patches and yours are emitted together (patches on
  disjoint ranges compose in `kit/replay.h`).
- Lane notes `docs/dqi/lane-dqi3.md`, tools `docs/dqi/tools/ret_*.py` and `gen/dqi/ret_*.cc`
  (list the folders after every rebase before creating a file: four lanes share them), runs in
  your worktree's `runs/dqi/`.
- Memory: a replay is 3 GB, a `tofsig` run up to 6 GB, an official verifier 16 GB: every such job
  through `./q -m <GB>`, searches through `./q --long -m <GB>`.
- Land with `scripts/session/land.sh`. Nothing leaves this machine.
