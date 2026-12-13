# Phase 2 brief 6 (role `dqi`, after family P): the frontier's convert on Matt Liston's 889-qubit line

You are the `dqi` lane, continuing in `~/code/vqcc-dqi` with your conversation. Family P (the base
held, then descended) closed with evidence on Dec 3 (DRY, 16:19, `docs/dqi/lane-dqi.md`). You keep
the task's base and `gen_dqi_replay`, and keep emitting the other lanes' patch headers. Work by the
`vqcc-lane` skill. Written Dec 3 by the integrator.

## The family, and why

Family G of `docs/dqi/headroom.md` §3.2, the one DQI family with a priced gain that no lane holds,
and the plan Jake named for Phase 2: combining things from several public files.

- **Matt Liston's 889-qubit decoder** (`data/public/dqi/3c03fa53dd86.kmb`, Apache-2.0,
  `credits/dqi/3c03fa53dd86.md`; its generator `data/public/_src/dataset/mliston/
  vqcc-milestone-generators-32-30740/`, read as text, never run) costs 313.7e9 (77.9×, 2.8% behind
  our base) and failed no shot in 7 draws. Q 889: 11 qubits under the base, worth about 7,700
  Toffolis at the base's exchange rate.
- **The frontier's lead is its conversion**: 474 and 406 field products against Liston's 724 and
  722 (any-context's log; headroom.md §3.2). Our base holds that conversion, and you have read it
  on its true seams.
- If the base's conversion runs inside Liston's line at 889 qubits: 1.19126 × 889² × 319.3k =
  **300.6e9, 81.3×, about +1.5% over the base**. If it needs the base's 11 extra qubits, the result
  is the frontier again. any-context built on Liston's line since Dec 2 and stopped at "the rest
  needs a structural change (synthesis with one inversion per node; converter with fewer products;
  end node) for which no public source exists": the converter is exactly what we have.

## The kill test first (day 1)

Before any port, the width question: what does Liston's line hold live across its convert and
unconvert (its peak 889), and what does the base's convert need beyond the words both designs
share (its peak 900)? With `gen_dqi_nar_life` and `nar_peak.py` (dqi4's, on main) run on both files
and `seamscan.py` on Liston's: if the base's convert needs more live words than Liston's line has
free at that point, at 889, write `DRY` the same day with the counts. Write the prediction in your
notes before measuring.

## Then (days 2 on), if it fits

1. Liston's file as a replay base (`kit/replay.h`; add its SHA-256 to `BASES` in your generator or
   a generator of its own), byte-exact, through rung 2: our second DQI base.
2. Its convert's interface: which words it hands to the scan and takes back, in which gauge
   (`seamscan.py --kit` already reads the parent kit's geometry); the base's convert's interface
   (yours). The transplant needs a map between them on Liston's wires.
3. The base's convert emitted on Liston's wires (`Replay::Donor`, `donor_ops`, a wire map, bits
   renumbered), with whatever gauge change the two interfaces need, proved equal at both seams on
   every input of the model; the whole circuit to rung 2 and `--rate 2048000`. Predicted 300.6e9
   expected cost.

Kill criteria: the day-1 width test; a gauge change between the interfaces costing more than
5,000 Toffolis a shot; no transplant through rung 2 after a week.

## Files

Lane notes `docs/dqi/lane-dqi.md` (a new section, "Family G"), tools `docs/dqi/tools/g_*.py` and
`gen/dqi/g_*.cc` (list the folders after every rebase). Credit Liston's file and generator in
`credits/dqi/` with the Use line set when a circuit is built on them. Land with
`scripts/session/land.sh`; read the inbox lines that name you between steps.
