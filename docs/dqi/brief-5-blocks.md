# Phase 2 brief 5 (role `dqi4`, after family N): a three-day probe of blocked decoding (B2)

You are the `dqi4` lane, continuing in your worktree `~/code/vqcc-dqi4` with your conversation.
Your family N (fewer qubits at the peak) closed with evidence on Dec 3 (DRY, 16:15:
`docs/dqi/lane-dqi4.md`). Work by the `vqcc-lane` skill. Written Dec 3 by the integrator.

## The question, and why it is worth three days

`docs/dqi/headroom.md` §2.1 and §3.3, family B2: a **blocked or half-GCD key-equation solver
in place**, from scratch, at Q 900. If the second column of a block can be held in far fewer
than 2m words, the decoder could cost 251k to 271k Toffolis a shot instead of 316k:
242e9 to 261e9, **+17% to +26% on DQI**, the one bet on this task with a payoff above 10%. The
map gives it at most one chance in twenty: on its count the design is dead by a factor of 5.5
on storage, and public attempts agree (any-context's 3-node blocks need a second-order jet, 5
registers, +24 qubits, their run 34; their half-GCD convert "does not fit under 890"; James
Day's blocked fractions never closed). Nobody has written the word-level model that would say
so for certain. That model is the probe.

## The experiment, and the kill

**One experiment** (headroom.md §3.3): a word-level model, an extension of
`docs/dqi/tools/cf_model.py` (the architecture on field elements, exact at every weight), that
shows a **full decode in at most 75 words of live storage with under 900 L-product equivalents
a direction**. Anything else kills the family.

- Day 1: the model's design in your lane notes: which block size, what each block stores, the
  word count at the peak, written before any code. Price it on paper against the 75-word and
  900-product bounds; if the paper price already fails both, write `DRY` the same day.
- Days 2 to 3: the model in Python, run on the weight distribution the verifier draws (the
  dqi lane's `base_model.py` and `cf_model.py` show how), counting words live and products per
  direction at every step. Exact on every weight up to 35, or it does not count.
- End of day 3: either the model meets both bounds, and the next step is a cost estimate in
  Toffolis and qubits against the base for the integrator and Jake, or `DRY` with the counts.

No circuit is built in this probe. Nothing goes into `gen/` until the model passes.

## Files

Lane notes `docs/dqi/lane-dqi4.md` (a new section, "B2 probe"), tools `docs/dqi/tools/blk_*.py`
(list the folder after every rebase before creating a file). Land with
`scripts/session/land.sh`. Read the inbox lines that name you between steps.
