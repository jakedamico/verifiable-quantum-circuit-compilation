# Phase 2 brief 4 (role `dqi4`): fewer qubits at the peak

You are a Phase 2 lane of Jake's entry in Google Quantum AI – Verifiable Quantum Circuit
Compilation (Kaggle), task B2 dqi: a Reed–Solomon syndrome decoder over GF(2¹²),
(m, n, b, r) = (4095, 70, 12, 2016), up to 35 errors, 840 syndrome qubits. Cost
`R(ε+) × Q² × T` over 102,400 shots; one failed shot costs 0.46%. Your worktree is
`~/code/vqcc-dqi4`, branch `dqi4`. Work by the `vqcc-lane` skill. Read `CLAUDE.md`, `PLAN.md`
(Status first), `kit/README.md` ("A public circuit as the base", "Solvers", "The queue"), then
`docs/dqi/headroom.md` (sections 1.4, 2 and family N in 3.2 are yours), `docs/dqi/lane-dqi.md`
(the base lane's notes: the level table with peak live qubits per phase, the census, the
reader) and `docs/dqi/public.md` §5.3 ("What holds the Q peak"). You run unattended; decide,
write the decision down, carry on.

Written Dec 3 by the integrator. Jake, Dec 3: "just keep working towards an improvement over
the public best we have rn". Our DQI entry is the public best `3fb3bafb43fe`, emitted by our
generator; nothing of ours is under it yet.

## The family, and why

Family N of headroom.md §3.2. Q enters the cost squared, so **one qubit is 0.22% of the DQI
cost, about 700 Toffolis a shot** (headroom.md: 1 qubit ≈ 702 Toffolis at Q 900). The base holds
900 qubits; 840 are the syndrome. Phase 1 measured that **10.3% of the Toffolis run at 900 live
qubits and 20% at 895 or more**: the peak is not one moment but long stretches of extract,
synthesis, convert, scan and their reverses (`lane-dqi.md`'s level table: every phase from B to
O touches 900; the folds of synthesis run at 877 to 881). Konrad, who wrote the base, found no
linear slack at the peaks. What nobody public has tried is a **keep-or-recompute choice over
the values live at the peak**: a value measured away and computed again later costs Toffolis
and frees a wire; an ILP or a pebbling search picks the cheapest set of such choices that lowers
the peak by k.

Other lanes on this base: `dqi` (the base lane: product kernels, the synthesis stage),
`dqi3` (the return trip), `dqi2` (kernel formulas, a probe to Dec 7). Width is yours alone.

## Hypothesis and predicted cost

The peak can come down by k qubits at under 700 Toffolis a qubit of recompute.

| outcome | Q | T change | cost change |
|---|--:|--:|--:|
| target | 895 | +2,000 | −0.5% net (−1.1% from Q², +0.6% from T) |
| good | 890 | +4,000 | −1.0% |
| nothing | 900 | 0 | 0 |

Chance 0.2 for 895 or better (headroom.md §4). Every number is to be measured before it is built.

## Starting point

| What | Where |
|---|---|
| The base, held as our generator | `build/clang-release/gen_dqi_replay emit <out.kmb> --from data/public/dqi/3fb3bafb43fe.kmb` (`gen/dqi/replay.cc` on `kit/replay.h`; 21 s and 3 GB: always `./q -m 4`). Apache-2.0, Syed Asad Ali named first (`credits/dqi/3fb3bafb43fe.md`) |
| Live qubits at every instruction | `vqk profile <circuit> --inputs dqi` (`kit/README.md`); the phase table with peak live per phase in `lane-dqi.md` |
| What each live wire holds | `gen_dqi_tofsig --life-all` (every stretch a qubit is nonzero, what made it nonzero, what ends it; 119,446 stretches, none ends at a Toffoli), `docs/dqi/tools/reader.py` (wires as trace forms over reference words), `base_model.py` |
| A narrower scan exists in public | hengck23's `7a378f475560` scans at 851 live qubits where the base holds 890 between positions (`lane-dqi.md`, cross-file table); Apache-2.0, `credits/dqi/7a378f475560.md` |
| Solvers | kissat, CaDiCaL, CryptoMiniSat, Z3 on the PATH; an ILP: `scipy.optimize.milp` (HiGHS) in `.venv` |

## Milestones

Each ends in a measurement, with the prediction written first (lane notes; the ledger for a whole
circuit: `./ev run dqi <path> -H ... -p ...`).

1. **The peak map** (days 1 to 2). Every stretch of instructions with 896 or more live qubits:
   its range, its Toffolis, and for each wire live there what it holds (a syndrome bit, a word of
   a named value, a temporary), when it was made, when it is last used, and what it would cost
   to measure it away at the start of the stretch and compute it again before its next use. A
   table in your lane notes. This is the ILP's input.
2. **The price of k** (day 3). The keep-or-recompute ILP (or a pebbling search for the stretches
   where order matters): the least Toffolis added for a peak of 900 − k, for k = 1 to 10. Predicted:
   under 700 a qubit for k ≤ 5.
3. **One qubit off, built** (days 4 to 5). The cheapest k = 1 plan as patches on the base, each
   recompute proved equal to the value it replaces on every input (`docs/dqi/tools/ksites.py
   prove` for product sites, SAT equivalence for the rest), the whole circuit to rung 2 at Q 899.
   Then k as far as the price table says it pays.

Rung 3 is the integrator's: write a `REQUEST` line when a variant passes rung 2 with a gain.

## Kill criteria

- Milestone 2's table prices every k at over 700 Toffolis a qubit: the base is narrow for its
  algorithm; write `DRY` with the table.
- No qubit off, proved, by day 6: `DRY` with the evidence.
- A variant whose rate on 2,048,000 shots is above 1.5 failed shots per 102,400: drop it.

## Files, and how your patches meet the other lanes'

- Your patches live in `gen/dqi/patches_narrow.h` (`void add_narrow_patches(vq::Replay &r)`) and a
  generator of your own, `gen/dqi/narrow.cc`. Never edit `gen/dqi/replay.cc`: when a patch passes
  rung 2 with a gain, write the inbox, and the base lane includes your header. Patches on disjoint
  ranges compose; a width change touches many ranges, so say in the inbox which ranges you hold.
- Lane notes `docs/dqi/lane-dqi4.md`, tools `docs/dqi/tools/nar_*.py`, `gen/dqi/nar_*.cc` (list the
  folders after every rebase before creating a file: five lanes share them), runs in your
  worktree's `runs/dqi/`.
- Memory: a replay is 3 GB, `tofsig` up to 6 GB, a profile of the base several GB: every such job
  through `./q -m <GB>`; ILPs and searches through `./q --long -m <GB>`, each bounding its own
  memory.
- Land with `scripts/session/land.sh`. Nothing leaves this machine.
