# Lane notes: dqi (the base, held as our generator; then descended)

Role `dqi`, worktree `~/code/vqcc-dqi`, brief `docs/dqi/brief-1-exact900.md`. The map behind it
is `docs/dqi/headroom.md`; the public set is `docs/dqi/public.md`. Newest entries of the log
are at the bottom. Every number has its source beside it: a ledger id, a command, or the
section of a map.

## Handover (Dec 3, 16:40): the lane retires; dqi3 holds the base and the DQI sweep

Families P (the base descended), G (Liston's line) and the E question are closed with evidence
(log below: P DRY 16:19, G DRY for good 16:34, E answered in the inbox 16:39). The worktree
`~/code/vqcc-dqi` is kept; its git-ignored `runs/dqi/` holds the dumps and site files named here.

**Emit the base with every lane's patches.** From any checkout on main, after a build:

    build/clang-release/gen_dqi_replay emit <out.kmb> --from data/public/dqi/3fb3bafb43fe.kmb \
        [--narrow] [--convert] [--convert2] [--ksub SITES [--ksub-ranges OUT.tsv]]

- No flag: the base byte for byte (SHA-256 `3fb3bafb43fe...`, 21 s, 3 GB).
  `--from data/public/dqi/4b5721411adc.kmb` gives the second held base; `--any-base` accepts a
  file outside the table (for measuring a new public file).
- `--narrow`: dqi4's `gen/dqi/patches_narrow.h` (`add_narrow_patches`). `--convert`: dqi3's
  `gen/dqi/patches_convert.h` (`add_convert_patches`). `--convert2`: dqi4's
  `gen/dqi/patches_convert2.h` (`add_convert2_patches`). Each header is picked up by
  `__has_include` when it exists; a flag whose header is absent stops the run with its name.
  `--narrow-return` (dqi3) will not come. `--return` is the old Phase 1 hook, unused.
- The generator fails if two patches overlap. A product site inside a C lane's range: drop it
  from the site file first (`ksmerge.py` style), or emit without `--ksub`.
- `--ksub SITES`: replaces plain GF(2^12) product sites from a site file. Today's site files
  only re-emit at the base's cost (rung 2 PASS: `20261203-153655-8ceb`, 3,375 sites from
  `gen/dqi/kernels/k42_gf4.tbl`; `20261203-155535-47a5`, 59 pairs + 3,257 singles). They pay
  only when a kernel table under 42 (dqi2) or an exact pair table under 84 exists. Then:
  `ksites.py plan runs/dqi/map/k42_ranges.txt <table.tbl> <sites.txt> --affine` (each site proved
  as it is planned), `kpairs.py plan runs/dqi/map/k42_pair_ranges.txt <pair table> <pairs.txt>`,
  `ksmerge.py <singles> <pairs> > <merged>`, emit with `--ksub <merged> --ksub-ranges r.tsv`,
  then `gen_dqi_ranges <out.kmb> r.tsv r.txt` and `ksites.py prove <base ranges> r.txt`, the
  base ranges being `runs/dqi/map/k42_ranges.txt` for single sites or
  `k42_twin_base_ranges.txt` for the merged file (through the queue or the Dell). `runs/dqi/map/k42_ranges.txt` comes from `gen_dqi_ranges` on the base
  with `k42_ranges.tsv`.
- Then `./ev run dqi <out.kmb> -H "..." -p <cost> --rate 2048000` and rank by `expected_cost`.

**The failure rate, pooled.** 71 failed shots in 10,752,000 of the base: Phase 1, 17 in
2,048,000; salt `rate2`, 7 in 2,048,000; `fs1`, 45 value failures in 6,144,000 (phase failures
not collected); the integrator's 2 in 512,000. **0.68 a draw**, so 305.02e9 x (1 + 0.676 x
0.00459) = **305.97e9** expected. A failed shot a draw is worth 1,451 Toffolis a shot. One
2,048,000-shot `--rate` run (20 draws) has a standard error of about 0.18 a draw, so it cannot
tell rates apart closer than about 0.4. Failures: 43 of 45 are an inversion of zero in
GF(2^24) in extract or the entry block, spread over about 117 sites at 2^-24 each (Poisson, no
hot site); every weight-17 input fails at 89,596,308 (0.06 to 0.08 a draw).

**Open questions, none priced as a gain:**
- The scan's numerator form: `seamscan.py`'s synth dictionary does not name the word the scan
  reads as the numerator (C under scalars and fixed-polynomial factors tried). Unexplained, but
  convert's output is dqi3's now and dqi3 has read its 50 carried values.
- Weight 17: worth 91 to 115 Toffolis a shot at best; a fix needs correct pole handling from
  89,596,308 on, every shot paying it. Negative as far as priced (inbox 16:39).
- The two failures in synthesis's head (weights 33 and 34, `fail_fs1_2226_1426`,
  `fail_fs1_731_164`) and the one phase error of `rate2`: cause not found; at most about 48
  Toffolis a shot of value.
- An exact times2K under 84 or a K product under 42 (dqi2's searches): the site machinery takes
  either the same hour.

**Tools** are listed in "State of the lane" below; the log at the bottom has every measurement
with its source.

## Where we stand (Dec 3)

- **Our DQI circuit is the public best, emitted by our generator.**
  `build/clang-release/gen_dqi_replay emit <out.kmb> --from data/public/dqi/3fb3bafb43fe.kmb`
  (21 s, 3 GB). The output's SHA-256 is the base's,
  `3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f`, and `cmp` finds the two
  files equal.
- **Rung 2 passed: 305,022,608,565, 80.12 times the reference** (ledger `20261203-104600-bdf5`):
  Q 900, 316,111 Toffolis a shot, no failed shot on 3 random salts. Rung 1 on the default salt
  drew one failed shot (306.43e9), the same one the public file draws: this decoder fails
  about 0.7 to 0.9 shots per 102,400 (headroom.md 1.5), so expect 305.0e9 to 307.6e9 on any
  one draw, about 306.0e9 on average.
- Rung 3 on 8 salts: asked of the integrator (inbox, Dec 3).
- No replacement yet: every region is the base's own instructions (level L1 below).

## The base

| | |
|---|---|
| File | `data/public/dqi/3fb3bafb43fe.kmb`, 1,014,609,960 bytes, 132,046,043 instructions |
| Author, license | Konrad (The Loose Goose), on Tony Li's decoder `4b5721411adc`; Apache-2.0; the line carries Syed Asad Ali's NOTICE (`credits/dqi/3fb3bafb43fe.md`) |
| Generator | `gen/dqi/replay.cc` on the kit's `kit/replay.h` (the integrator lifted it from the three lanes' headers on Dec 3, `8bab6c2`; ours, `gen/dqi/replay.h`, is deleted). It refuses a base whose SHA-256 is not in its table (`BASES`); the table has this file and `4b5721411adc` (also re-emitted exactly, Dec 3) |
| How a change is made | a patch (`Replay::add`): base instructions [first, end) dropped, ours emitted there through the builder, or a donor file's on our wires (`Replay::Donor`). `--identity FROM:TO` sends a range through that path as a copy of itself; four ranges at once gave the base's SHA-256 (Dec 3, again after the move to the kit's header) |

## Level table (current best = the base)

Toffolis a shot and the phase cut are public.md 5.1 (2,048 shots of our draw; total 316,111.8).
Peak live qubits: public.md 5.1 and headroom.md 1.4. Levels are the descent ladder's
(`vqcc-lane` skill): L1 = taken as it is.

| Region (phase) | Instructions | Toffolis a shot | Peak live | Level | From | Tried |
|---|---|---:|---:|---|---|---|
| A classical selector | 0 to 82.24M | 0 | 840 | L1 | base | |
| B entry block | 82.24M to 82.44M | 1,340 | 900 | L1 | base | |
| C initial linear map | 82.44M to 82.72M | 0 | 840 | L1 | base | |
| D extract, prefix | 82.72M to 83.93M | 2,058 | 900 | L1 | base | |
| E extract, body | 83.93M to 91.97M | 51,108 | 900 | L1 | base | |
| F synthesis | 91.97M to 93.45M | 33,094 | 900 | L1 | base | |
| G convert | 93.45M to 98.47M | 39,177 | 900 | L1 | base | |
| H classical, scan setup | 98.47M to 99.67M | 0 | 890 | L1 | base | |
| I scan | 99.67M to 104.70M | 44,188 | 900 (890 between positions) | L1 | base | |
| K unconvert | 104.70M to 113.19M | 42,307 | 900 | L1 | base | |
| L unsynthesis | 113.19M to 115.70M | 39,997 | 900 | L1 | base | |
| M unextract, body | 115.70M to 130.05M | 58,540 | 900 | L1 | base | |
| N unextract, prefix | 130.05M to 131.31M | 2,058 | 900 | L1 | base | |
| O exit block | 131.31M to 131.89M | 2,247 | 900 | L1 | base | |
| P final linear map | 131.89M to 132.05M | 0 | 840 | L1 | base | |
| total | 132,046,043 | 316,112 | 900 | | | |

The phases are still the unit here because the netlist has no finer names. The region map
(brief M3) replaces this table with kernel instances.

## Cross-file table

The same stage in the other public lines, Toffolis a shot (public.md section 6, our profiles
of each file's own tags). "Cheapest elsewhere" is the best of the files measured there; all
are Apache-2.0.

| Stage | Base | Cheapest elsewhere | In | What it does differently | If it fitted |
|---|---:|---:|---|---|---:|
| extract (B, D, E) | 54,506 | 57,807 | ThemBones `2c043a9afc55`, Q 901 | nothing cheaper: the base leads | 0 |
| synthesis (F) | 33,094 | **27,846** | Rithvik Redrouthu `175a61e31f5a`, Q 890 | the plain triangle, 663 products of GF(2¹²) at 42 and nothing else; the base pays a 4,621 head and 1,173 in the bank on top of 650 products | −5,248 |
| convert (G) | 39,177 | 43,205 | Rithvik Redrouthu | nothing cheaper | 0 |
| scan (I) | 44,188 | 44,188 to 44,275 | every line: 11 Toffolis a position | Toffolis level. Width is not: hengck23's `7a378f475560` scans at 851 live qubits, the base holds 890 between positions | 0 Toffolis |
| unconvert (K) | 42,307 | 47,103 | Rithvik Redrouthu | nothing cheaper | 0 |
| unsynthesis (L) | 39,997 | **37,058** | Rithvik Redrouthu | reverse of his triangle | −2,939 |
| unextract (M, N, O) | 62,845 | **61,286** | ThemBones `2c043a9afc55` | carries a 24-bit scale across the scan instead of rebuilding it | −1,559 |
| total | 316,112 | | | all three: 306,366, 295.6e9 clean, 82.7× | −9,746 |

None of the three is a drop-in. The lines differ in what a stage hands the next one (the form
of the continued-fraction terms, the scale, which words are live) and in where each word sits;
a transplant needs the donor's stage to start from the base's values and end in the base's
layout. Whether each fits is the first thing the region map has to answer.

## State of the lane (Dec 3, 16:40), for whoever reads this after a compaction

- Family P is DRY (16:19, accepted). The base `3fb3bafb43fe` is held by `gen/dqi/replay.cc`
  (byte-exact); `gen_dqi_replay emit <out> --from data/public/dqi/3fb3bafb43fe.kmb` plus
  `--ksub SITES [--ksub-ranges F]` (product sites), `--narrow` (dqi4, patches_narrow.h),
  `--narrow-return` (dqi3, not coming), `--convert` (dqi3, gen/dqi/patches_convert.h,
  add_convert_patches). Overlapping patches fail the run.
- Product sites: `runs/dqi/map/k42_ranges.txt` (the 3,524 bursts of 42, from `gen_dqi_ranges`),
  `docs/dqi/tools/ksites.py census|plan|prove`, `kpairs.py plan|twin`, `ksmerge.py`; site files
  `runs/dqi/map/k42_sites_gf4_all.txt` (3,375 sites) and `k42_sites_twin_merged.txt` (59 pairs +
  3,257 singles), each proved; rung 2 ledger ids 20261203-153655-8ceb, 20261203-155535-47a5.
- Reading the base: `gen_dqi_tofsig` (every Toffoli's operand values; `--bounds`, `--syndromes`,
  `--events --input`, `--life-all`), four dumps of 2,048 weight-35 inputs each in
  `runs/dqi/map/sig35`, `sig35_2`, `sig35_3`, `sig35_4` (patterns in `w35*`); `reader.py --model
  runs/dqi/map/w35` (operands named by the model; `--from K --refs a,b,m0,m1 | pair`);
  `seamscan.py` (dictionaries heads, synth, scan, jets; `--kit` for the parent kit's geometry);
  `base_model.py` (the base's algebra, reproduces the locator; `converted()` gives C = A/Lambda'
  mod Lambda); `jet_model.py` (the kit's geometry); `stages.py` with `runs/dqi/map/seams_true.tsv`.
- Seams of the base on its wires: extract 82,255,946 -> 92,077,303 (heads) -> synthesis ->
  92,999,384 (the pair) -> convert -> scan (99,737,820 to 104,715,300) -> unconvert ->
  113,272,474 -> unsynthesis -> 115,137,810 (heads) -> unextract -> end. Forward / reverse:
  55,787 / 66,007; 30,639 / 36,793; 40,350 / 42,340; scan 44,196.
- Failures: `gen_dqi_failshots` (every failing input), `events.py`, `failsites.py`: 45 failing
  inputs in 6.1M shots, 43 an inversion of zero in extract. Pooled rate 0.68 a draw, expected
  305.93e9.
- ThemBones' file read: `runs/dqi/map/tb/` (dump, bursts, heads seams at 32,717,688 and
  78,433,973 with a 24-bit carried word).

## Family G (brief 6): the base's convert on Matt Liston's 889-qubit line

Plan (brief 6): day 1 is the kill test. Does the base's convert fit inside Liston's 889 qubits?
If not, DRY the same day with the counts. Then Liston's file as a second replay base, both
convert interfaces, the transplant with `Replay::Donor`, proved at both seams, rung 2 and
`--rate`. Predicted if it fits: 300.6e9 expected, 81.3x, about +1.5% over the base.

**Prediction for the kill test, written before measuring (16:40).** What I know: at the base's
synthesis seam (92,999,384) exactly 840 wires are live (nothing carried into convert); inside
convert the base runs at 899 or 900 live for about 7,900 of its 40,350 Toffolis (Phase 1 tables);
and it hands the scan 890 (the 840-wire bank plus 50 carried values, which dqi3 read as linear in
the wires before convert's last six products). So the base's convert uses up to 60 qubits over the
bank. At 889, Liston's line has at most 49 over an 840-wire bank. My prediction: **it does not fit
as it stands** (about 0.7). It fits only if the base's convert's 900-moments come from the 50
values it keeps for the scan, and Liston's scan does without them; the measurement is the live
words at each of the base convert's 900-moments split into "the convert's own scratch" and "kept
for the scan", against Liston's free qubits across his convert.

**Dec 3, 16:25. Kill test, the base's side.** dqi4's live counts of the base
(`~/code/vqcc-dqi4/runs/dqi/peak/base/live.bin`, `nar_peak.py`) and Phase 1's per-Toffoli table:
convert starts from exactly 840 live (the synthesis seam, 92,999,384) and climbs back to 900 in
every 500,000-instruction window from 93.5M to 98.0M, before the 50 values kept for the scan exist
(dqi3: made from convert's last six products, 98.36M to 98.38M). So it needs up to 60 qubits over
the 840-wire bank on its own: 2,157,051 of its 6.74M instructions and 9,627 of its 40,361 Toffolis
(24%) run above 889; unconvert 8,613 of 42,380 (20%). Posted as a DRY at 16:25 with "Liston's line
leaves at most 49", which assumed his line holds only the bank there. Wrong, see the next entry.

**Dec 3, 16:30. Liston's side, and where the transplant is really pinned.** Phase 1's tables of
`3c03fa53dd86` (`runs/dqi/public/3c03fa53dd86/phases/`; no stage tags):
- His live count never drops below **864** between 12M and 53M instructions: the minimum before
  each of his 314,468 Toffolis there is 864 (865 for 109,713 of them). So his line has at most
  **25** free qubits anywhere in its decoder, not 49. 887 wires are live from before 12.1M to
  after 53M; 840 of them in a single span (the bank).
- His scan is the stretch at <= 875 live, 25,618,247 to 30,898,233: 865 + a 10-wire ladder.
- **The scan pins the transplant, not convert.** The base's convert leaves 50 values (four 12-bit
  words and two wires) across the scan, which the base's unconvert needs to undo convert's last
  stage (dqi3 21:15, 21:25: no carried word is a cheap function of anything held, and every one is
  linear in convert's late scratch; dqi4: replay of any one >= 1,276 Toffolis, cones open at 400k
  nodes). Transplanted, they cross Liston's scan too: 840 + 50 + 10 = **900 at every scan
  position**, before any of his 24-25 extra wires. To reach 889 the scan must lose 11: the ladder
  gives at most 5 at 2,009 a qubit (dqi4), so at least one carried word must be remade after the
  scan. Route "5 ladder + 6 carried" costs over 10,045 + 1,276; route "one whole word (12 wires)"
  costs one word's replay, which dqi4's job #545 (cone cap 12M nodes) is pricing. G is alive only
  if that is well under 4,000, and if Liston's 24 extra wires are not carried across his scan
  (otherwise the transplant needs 35 off, three words). `gen_dqi_nar_life` on his file is running
  to settle the second question (`runs/dqi/g/life_liston`).

**Dec 3, 16:34. Family G DRY for good: the transplant needs 24 qubits off the scan, and one carried
word costs over 100k.** Both open questions answered:

- **Liston's line carries 13 wires across the whole middle.** `gen_dqi_nar_life` on
  `3c03fa53dd86` (`runs/dqi/g/life_liston`, from 10,800,000; 17 s, 0.5 GB): his working state is
  864 wires (wires 840 to 863 are live during about 333,100 of his 333,684 Toffolis, the bank
  0 to 839 besides). At 15,160,245 an AND ladder over the complement of wires 840 to 851 sets
  flag 874 = [that word is 0] (1 shot in 2,048); at 15,160,278 the flag CSWAPs the word on 852 to
  863 into 840 to 851; at 45,514,641 the same 12 CSWAPs undo it and 874 is measured
  (`runs/dqi/g/swap_ranges.txt`, from `gen_dqi_ranges`). In between, the word on 852 to 863 and the
  flag are idle (one use each, at 45.51M): 13 values carried from his extract's end (56,319
  Toffolis a shot before 15.16M) to his unextract's start (61,830 after 45.51M), across his
  synthesis, convert, scan, unconvert and unsynthesis. A transplant keeps them live.
- **So the transplant's scan holds 840 + 50 + 13 + 10 = 913**, and the base's convert and
  unconvert reach 900 + 13. 889 needs **24 off** at every scan position (not 11), and 24 off over
  13,890 of convert's and 15,699 of unconvert's Toffolis a shot (those above 876).
- **The scan's 24 cannot be bought.** The ladder gives at most 5 (2,009 each, dqi4); the rest must
  be carried words remade after the scan. dqi4's job #545 (`~/code/vqcc-dqi4/runs/dqi/peak/
  cone_deep/cones.tsv`, cone cap 12M nodes): rebuilding one carried value (id 15606039, wire 98)
  just before 99,670,000 replays **101,577 Toffolis a shot**, 11,419,601 nodes, back to
  85,578,793 (inside extract), and the cone is **still open** (complete 0, 873 nodes missing): a
  lower bound. The 12 bits of a word share that cone, and dqi3 found no algebraic remake. Even
  without Liston's 13 (the integrator's 11), "5 ladder + 6 carried" is over 10,045 + 101,577.

G is worth about 5,400 a shot; its narrowing costs over 100,000. Not done, so nobody repeats it
blind: neither convert's nor unconvert's own 24 was priced (unnecessary once the scan is over 20x
the line), and Liston's file was not replayed.



## Log

**Dec 3, 10:46. Parity.** `gen/dqi/replay.h` re-emits a base through kickmix's builder, one
builder call per instruction; the registers are declared first, same names and contents.
Result: SHA-256 equal on `3fb3bafb43fe` (132.0M instructions) and on `4b5721411adc` (69.8M),
`cmp` equal on both. Predicted 306.42e9 for the worst of 3 salts (one failed shot, chance 0.44
at 0.8 failed shots a salt); measured 305.02e9, no failed shot on any (chance 0.09). The
circuit is the public file, so this is the draw and nothing else. Lesson for later runs: a
3-salt rung 2 of this decoder says nothing about its rate. Rank variants on 2,048,000 shots
(brief M2).

**Dec 3, 10:55. The two notebooks the integrator named carry no new DQI circuit.**
`dennis6886/...fused-dqi-reproduction` repacks the 33.62315 submission with a chemistry refit
(its `dqi.kmb` is the base, by size and by its parent's log); `ghazarosbarseghyan91/...v30-gate`
is a packer that pins `6f78ecdd6360`, measured in public.md 3.1. Read as text, not run.

**Dec 3, 11:15. First census of the base, by what each Toffoli multiplies.**
`gen_dqi_tofsig` (ours, 16 s for the whole file) records, just before every Toffoli, the value
of its three qubits on 2,048 shots of our draw. `docs/dqi/tools/regions.py` cuts the Toffolis
into bursts: runs whose control values fill two spaces over GF(2) and then stay inside them. A
product of two words of GF(2^12) is one burst of 42 with two 12-dimensional spaces, wherever the
netlist has moved the words and in whatever basis. Toffolis as written (318,962 in all;
`regions.py runs/dqi/map/sig0`; a burst is counted in the phase of its first Toffoli, so the
phase totals are off by one burst at some seams):

| Phase | Products of GF(2^12), 42 each | GF(16) blocks, 9 each | GF(64) blocks, 15 each | Other bursts | All |
|---|---:|---:|---:|---:|---:|
| B entry | 5 | 42 | 4 | 734 | 1,382 |
| D prefix | 48 | | | | 2,016 |
| E extract | 554 | 1,665 | 186 | 10,143 | 51,186 |
| F synthesis | 728 | 55 | 6 | 1,933 | 33,094 |
| G convert | 485 | 654 | 112 | 11,252 | 39,188 |
| I scan | | | | 44,295 | 44,295 |
| K unconvert | 397 | 893 | 184 | 14,900 | 42,371 |
| L unsynthesis | 700 | 344 | 42 | 8,074 | 41,200 |
| M unextract | 545 | 1,878 | 237 | 16,615 | 59,962 |
| N prefix | 48 | | | | 2,016 |
| O exit | 14 | 76 | 5 | 905 | 2,252 |
| **all** | **3,524 = 148,008 Toffolis (46.4%)** | 5,607 = 50,463 (15.8%) | 776 = 11,640 (3.6%) | 64,556 (20.2%) | 318,962 |

- **3,524 products of GF(2^12) at 42**, where headroom.md 1.2 estimated about 3,200 (and
  any-context counted 3,430 in Matt Liston's file). One Toffoli off that multiplier is 3,524
  Toffolis, 1.1% of the circuit. This is the number brief 2 (`dqi2`) asked for.
- The 9-Toffoli blocks are products of GF(16); they come in runs of 11 (one product of GF(2^24)
  at 99: eleven evaluations) in the forward phases and in runs of 5, 9, 10 and 15 as well in
  the reverse: about 510 products of GF(2^24) if every block belongs to one. The 15-Toffoli
  blocks are products of GF(64), inside inversions.
- "Other" is not unexplained noise. In extract it is one unit, repeated: a 99, then 42 + 15 + 36
  + 40 + 20 + 15 = 168 in which later Toffolis read earlier ones' results (an inversion of
  GF(2^24) by its norm, as the tagged ancestor's 172). With the scan, 79.8% of the Toffolis are in
  the three clean classes; the rest needs the word-level reading below before it can be counted.
- **Synthesis is not the plain triangle plus waste.** It holds 728 products where the plain
  triangle has 663, plus 2,518 Toffolis of other kernels. Its products multiply an evaluation of
  the head (a 12-dimensional subspace of the head's 24) by one stored word each, which is the
  663-product form; the head of the phase does 70 products in pairs with a shared operand
  before the triangle starts. The cross-file table's −5,248 for synthesis assumes those 65 extra
  products and the other kernels do nothing the next stage needs. Not established: Rithvik
  Redrouthu's extract is 7,035 dearer than the base's, and the sum of extract and synthesis is
  87,600 here against 89,387 there. Treat the three transplant rows above as upper bounds until
  the stage contracts are read.

**Dec 3, 11:17. Closed: erasing a product by computing it again.** `gen_dqi_tofsig --life-all`
lists every stretch in which a qubit is nonzero and what made it zero again. Of 119,446
stretches none ends at a Toffoli: every erased value is measured away (HMR) or moved (SWAP) or
cancelled by CX. There is no recompute-to-erase product to replace by a measurement.

**Dec 3, 11:45. The word-level reader, and what the first kernels are.**
`docs/dqi/tools/reader.py` walks the bursts and solves every wire and every Toffoli control as
a trace form Tr(sum_j gamma_j d_j) over reference words d_j (first the 70 syndromes, each with
its value on all 2,048 shots). A product's controls then name its operands as combinations of
the references, and an inversion is recognized when a wire turns out to hold 1/t or x/t of a
known word. Measured on the entry block (B, the first 1,340 Toffolis; `reader.py runs/dqi/map/sig0
runs/dqi/map/bursts_g3.tsv --to 82440000`, 40 s):

- The first 42 Toffolis multiply two combinations X, Y of all 70 syndromes: the two coordinates
  of one node value v in GF(2^24), taken straight from the syndromes before the initial linear
  map. Then the norm N = X Y + (maps of X and Y that are linear over GF(2)), which is never on
  12 wires: the linear part is folded into the CX fans that feed the next Toffolis. Then 15 +
  36 + 40 + 20 + 15 Toffolis, after which the wires hold exactly X/N and Y/N: **the 168-Toffoli
  unit is an inversion in GF(2^24)**, 1/v = conj(v)/N.
- **A product kernel leaves more than the product.** After the first 42 Toffolis nine extra
  wires hold forms Tr(sum_e c_e X Y^(2^e)) with e odd only: a product of GF(4) by three Toffolis
  gives the two bits of x y and one bit of x y^2 for nothing, and the netlist keeps some of
  those bits and uses them later. So the kernels here are not "one multiplier, one word":
  the optimizer that made this file shares Toffolis between a product and what follows it.
- The 99-Toffoli unit after the inversion multiplies 1/v by a word that is linear over GF(2)
  in the syndromes but not over the field (it has squares in it), and its 24 output wires are
  twisted products too. The reason is in the parent kit's own docstrings
  (`exp/jet24/kernel.py`, `exp/confluent_extract/model.py`, read as text): the design is not 35
  simple nodes, as `cf_model.py` and headroom.md 1.1 have it, but **confluent nodes: a value and
  a derivative per node** ("singleton-first confluent quadratic-node map": 24 + 17 x 48 = 840),
  and its core kernel inverts a dual number, J(u, v) = (1/u, v (1/u)^2), 290 Toffolis forward in
  the kit. 168 + 99 = 267 here is that kernel. headroom.md 1.1 needs this correction; the floor
  arguments of its section 2 count field products per pair and have to be redone for jets.
- A subagent is reading the kit's production path for the exact algebra of every stage (what is
  stored at each seam, each kernel's function); the reader gets its word definitions from that.

**Dec 3, 11:47. Tools for the failure table.** `gen_dqi_failshots` runs N steps of the verifier's
own draw and writes a repro file for every shot with a wrong value (`vqk verify` writes the
first only). Checked: on the default salt it finds shot 44,831, the verifier's own first
failure. A 6.1-million-shot collection (about 50 failing inputs expected) and the second
2,048,000-shot rate run are queued in the long class.

**Dec 3, 11:57. The rate, second run (M2).** `vqk verify dqi <the replay's output> --shots 2048000
--salt rate2` (295 s on 8 threads, long class; `runs/dqi/rate/verify_rate2.json`): **7 failed
shots, 6 value errors and 1 phase error**, at weights 17, 30, 30, 31, 31, 32 and 34.

| Run of the base on our verifier | Shots | Failed | Per 102,400 |
|---|---:|---:|---:|
| Phase 1, default salt (public.md section 1) | 2,048,000 | 17 | 0.85 +- 0.21 |
| Dec 3, salt `rate2` | 2,048,000 | 7 | 0.35 +- 0.13 |
| both | 4,096,000 | 24 | **0.60 +- 0.12** |

- The two runs are 2 sigma apart (17 and 7 around a mean of 12). The yardstick for a variant
  is therefore 0.6 failed shots a draw, known to about 20%: telling a variant's rate from the
  base's to 0.2 a draw takes about 5 million shots each. Expected cost of the base at 0.6:
  305.02e9 x (1 + 0.6 x 0.00459) = 305.9e9 (79.9x), the public samples' figure.
- **The phase error is the first one seen on this decoder** (every earlier failure, ours and the
  public ones, was a value error): a shot whose registers all come back right and whose phase
  is wrong. `gen_dqi_failshots` does not catch that kind. The only shot of weight 17 in the
  run failed, as every shot of weight 17 or less has so far (public.md section 1).

**Dec 3, 12:25. Where a failing input goes wrong (M4): an inversion of zero, located input by
input, without a model.** `gen_dqi_failshots` collected every value failure of the base in
6,144,000 shots of our draw (salt `fs1`, 3,000 steps, 16 min on 8 long threads): **45, or 0.75
per 102,400** (`runs/dqi/fails/fs1.json`). Each failing input was then run alone on 2,048
outcome streams with `gen_dqi_tofsig --events --input` (16 s each), and
`docs/dqi/tools/failsites.py` looked for the first burst of 15 or more Toffolis whose controls
are all zero on both sides (`runs/dqi/fails/table_fs1.txt`):

- **In 43 of the 45 the first such burst opens a whole inversion unit with zero operands in the
  extract (41) or the entry block (2)**: a 42 whose two operands are both zero (the two halves
  of an element of GF(2^24)), then its 15, 36 and so on, all zero. The other two have it in
  the head of synthesis, where two passing inputs of weight 31 and 33 have one too (the natural
  end of a fraction of weight under 35), so those two fail for another reason, not found.
- **The sites are spread**: 37 different instructions for 45 inputs; none has more than 4.
  That is what about a hundred unguarded inversions at 2^-24 each look like, and it matches the
  rate (100 x 2^-24 x 102,400 = 0.6 a draw). Konrad's and any-context's readings (headroom.md
  1.5) are confirmed on the base itself, with the instruction of every case.
- **Weight 17 is one site**: all four inputs of weight 17 fail at instruction 89,596,308
  (weights 24 to 34 are spread over the rest). Nothing of weight 18 to 23 was drawn.
- A control that depends on measurement outcomes is no sign of a failure: passing inputs have
  about 6,300 Toffolis with one, the first at instruction 90,137,683. (So Phase 1's "one
  outcome-dependent qubit at 91,120,000" was nothing.)
- What it means for an exact variant: the zero has to be handled at every inversion of
  GF(2^24), as the parent kit's jet does with a flag (23 Toffolis for the test alone, about 100
  sites, twice): more than the 870 Toffolis the failures cost (0.6 x 0.459% of 316,112). Same
  conclusion as headroom.md 1.5, now with the sites. Guarding the weight-17 site alone would
  remove 9% of the failures: worth 80 Toffolis, less than its test.

**Dec 3, 12:30. The base is not the published kit's design.** A subagent read the parent kit
(`docs/dqi/kit-algebra.md`, 930 lines, a source line for every formula): 17 double nodes
2g + y and a double node at 0; extraction node by node on jets (value, derivative); an
inversion of GF(2^24) at 170 Toffolis = 42 + 15 + 18 + 25 + 70 whose output register is the
"raw cache" of 21 product wires (the 9 extra wires of the 11:45 entry); synthesis by full
folds with no inversion; un-synthesis as 33 divisions; convert as a half-degree Euclid with 49
inversions of GF(2^12) each way. I wrote that algebra as a model on 2,048 inputs of weight 35
(`docs/dqi/tools/jet_model.py`; its jets and first head agree with the true locator and
numerator of every pattern) and compared it with the base (`gen_dqi_tofsig --syndromes`):

- The base's first two operands, as polynomials in the syndrome index, factor completely:
  Y = 0x04b x q(c61) x prod of 16 other quadratics squared, X = (x + 1) Y. So the first thing
  the base inverts is **the value u = r(gamma) at its first node**, in the head form (a, b),
  and its node polynomial is **17 double nodes with constants of its own** (kappa = c3e, c61,
  cb9, ce6, d38, d67, dbf, de0, e08, e31, e57, e8f, ed0, f0e, f51, f89, fd6), **degree 68, no
  node at 0**: the two top syndromes are not in it (a double point at infinity). The kit's
  nodes (kappa = 800 and so on) are not the base's, and its first Toffolis are the inverse of
  v_0 + hi(u_0), not of u.
- So the kit tells us what the kernels are and how the stages are meant; it does not give the
  base's words. Those have to be read from the base (reader.py), with a model rebuilt on the
  base's own nodes: the node order, what stands at infinity, and whether the fraction is of r
  or of 1/r are the next things to fix. `cf_model.py` (35 simple nodes) and headroom.md 1.1
  describe neither the kit nor the base in this respect; the prices and the floors there are
  per kernel and per field product and stand until the stage contracts are read.

**Dec 3, 12:34. Node order, the prefix, and the census of inversion units.**
`docs/dqi/tools/nodes.py` solves every Toffoli control that is a combination of syndrome bits
and reads which node quadratic its operand has a pole at (10 s for B, D and E):

- Order in which the base takes its nodes (kappa): **c61, cb9**, then c3e, ce6, e8f, e57, ed0,
  e08, d67, dbf, d38, f89, de0, f51, fd6, f0e, e31.
- c61 and cb9 are worked in the entry block B, straight from the syndromes: for c61 the
  inversion of its value u (168) and the 99 that multiplies 1/u by a word with a double pole
  there (the derivative): the kit's jet J(u, v) = (1/u, v/u^2). So **the base expands 1/r, not
  r**: every node starts with a jet of its raw pair, and the tail of the fraction is linear,
  fed by the two top syndromes (the point at infinity).
- The 48 products of the prefix D have operands with poles at all 15 later nodes at once: the
  first heads are applied to every later node together, on words that are coefficients of one
  polynomial, at 42 a product (the line's "hoisted prefix", kit-algebra.md 3.7). Each later
  node then appears once at the start of E with one 99 on its own value.
- After that no operand is syndrome-linear: the rest of E has to be read through the reader.

Units opened by a 15-Toffoli GF(64) block, that is, by the norm of a GF(2^12) element on its
way to being inverted (`bursts_g3.tsv`; a unit is that block, the 42 before it if adjacent, and
the irregular bursts after it):

| Unit (bursts) | Toffolis | What it is (kit-algebra.md 7) | B | E | F | G | K | L | M | O | all |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 42+15+36+40+20+15 | 168 | inverse in GF(2^24): norm 42, inverse of the norm 58, both halves times it 68 | 1 | 49 | 1 | 16 | 14 | | 4 | | 85 |
| 15+36+40+20+15 | 126 | two words of GF(2^12) divided by a third: 58 + 68 | | 5 | 1 | 4 | 6 | 2 | 50 | 1 | 69 |
| 15+36+47 | 98 | one word divided by another: 58 + 40 | | | | | 14 | 17 | 51 | | 82 |
| 42+15+36+47 | 140 | a 42, then the 98 | | | | 1 | | 18 | 4 | 1 | 24 |
| 42+15+36+35+37+45 | 210 | inverse in GF(2^24) in place (the kit's "reverse" form is 209) | 1 | 11 | 2 | | | | | | 14 |
| 42+15+37+46+32 | 172 | another inverse in GF(2^24) | 1 | 9 | 1 | 1 | | | 3 | | 15 |
| 42+15+36+48+43 | 184 | | | | | | | 2 | 12 | | 14 |
| lone 15 | 15 | a GF(64) product outside an inversion | | 100 | | 84 | 138 | | 101 | | 423 |

About 300 inversions of GF(2^12) run per decode (every unit has one), and with what is
multiplied by them they are 64,500 Toffolis as written, 20% of the circuit. The kit's best
prices for the same functions are 170, 58 and 209: the base is at or under them. The reverse
phases K, L and M segment less cleanly (units of 1,300 to 2,100 Toffolis are merged bursts),
so their rows are lower bounds.

**Dec 3, 12:37. The base's algebra, pinned by a model that reproduces the locator.**
`docs/dqi/tools/base_model.py` is the kit's confluent design on the base's own geometry: the 17
double nodes in the base's order, P of degree 68, the expansion of 1/r (each node starts from the
jet (1/u, v/u^2) of its raw pair), and a tail that is linear and comes from the two moments at
infinity (f_i = alpha_i z + beta_i + ..., alpha' = 1/(alpha + b_i)). `base_model.py check
runs/dqi/map/w35`: on 2,048 patterns of weight 35 its P_-1, divided by its leading coefficient,
**equals the true locator in all 2,033 shots** in which the model itself inverts no zero.
With that model as its dictionary (`reader.py --model`), the reader names what the base does:

    B 82255946 n=42:  (u0.a) * (u0.hi)                    the norm of u_0, the first node's value
    B 82264633 n=15:  (N(u0)) * (N(u0))                   its norm down to GF(64); then 1/N found on wires
    B 82272639 9 x 11: (v0 words) * (1/u0)                V[0,0] = v_0/u_0^2: the jet of node 0
    B 82300488 n=42:  (V[0]+b0 .a) * (V[0,0].hi)          the norm of V + b_0; then W0 = 1/(V + b_0): head 1
    B 82311418 9 x 11: (U[0,0]) * (u1)                    head 0 times node 1's value: node 1's first step

So the entry block is node 0 (jet, then local inverse: two heads) and the start of node 1,
taken straight from the syndromes. A full read of the forward pass is running (about 1 s a
burst, single thread); its log is `runs/dqi/map/read35_fwd.txt`.

**Dec 3, 12:45. A fault in the reader, fixed; what stands.** Profiling showed its reference
set had passed 2,048 dimensions, the number of shots, in the prefix: from there every wire
"solved". Anything it printed after the entry block without a model name was not evidence
(that includes "852 wires read at the end of B" in the 11:45 run; the facts in the entries
above were each checked another way: the inverse by a 36-dimensional candidate test, the raw
wires by a 144-dimensional one, the named operands by equal values on every shot). Now: four
dumps on different inputs are read as one (8,192 shots), twisted products are added one twist
at a time, and wires that need more become atoms. The entry block reads in 9 s with 98
reference words.

**Dec 3, 12:52. The first stage contract: what extract hands to synthesis.**
`docs/dqi/tools/seam.py` solves every live wire at a burst boundary over the bits of chosen
model words. On 8,192 weight-35 inputs (76 left out because the model inverts a zero):

- **At instruction 92,058,755 exactly 840 wires are live and 67 model words sit on 12 wires
  each**: the heads a_0..a_32 and b_0..b_32, and m0; 12 more wires read m0 + m1; the last 24
  hold the last node's V + b_32 before its inverse. The unit that starts there (42 + 15 + 36 +
  35 + 37) is that inverse: head 33. So **extract ends at about instruction 92,077,000, not at
  91.97M** (public.md 5.1 cut it by texture), and what it hands over is canonical: **the 34
  heads (a_i, b_i) of the expansion of 1/r and the two moments, 70 words, each on 12 wires,
  nothing projective, no scale**. The 4,600 Toffolis public.md called the head of synthesis
  are the end of extract (the last node). Synthesis proper is then 726 products of 42 and
  little else: the kit's full folds (660 + 66 + 4 = 730).
- At the scan the wires hold the monic locator: 30 of its 35 coefficient words read whole at
  the first boundary after it, the rest partly. The other 35 words there are the converted
  numerator (not yet in the model).
- Between synthesis and convert the wires do not hold the locator and numerator as monomial
  coefficients under any of the normalizations tried (plain, or divided by the leading
  coefficient of P_-1, P_0 or P_1): only the two top words match. What synthesis leaves, and
  where the last fold with head 0 happens, is the next thing to read; `reader.py --from K
  --refs a,b,m0,m1` starts a read at the seam with the heads as references.

Why this matters: extract is 55% of the forward pass and its two ends are now fixed and
checkable (syndromes in, 70 named words out, on named wires). Any other way of computing those
70 words can be dropped in and tested against the model word by word, before a verifier run.

**Dec 3, 13:20. Session moved to Opus 5.5 by Jake; nothing of mine was running.** The rate
runs and the failure collection had finished; the forward read I had stopped myself.

**Dec 3, 13:35. Synthesis, read from the seam (partial).** `reader.py --from 92077303 --refs
a,b,m0,m1` reads the first 70 products of synthesis by name: the leader recurrence of the kit
(lead' = b_i lead + lead_prev, and next to it d += (a_i + b_i) lead^2), in the base's form
(U[g,h] and W_g are the two heads of node g). Then an inversion of the final leader and folds
whose second operand is a stored coefficient the dictionary does not have yet (the base keeps
its banks normalized; which normalization is still open). Left there for now: the product
sites below matter more.

**Dec 3, 14:00. M5, the replacement machinery: every plain product site of the base, on its own
wires, re-emitted from a table of ours and proved.** Three tools:

- `gen_dqi_ranges` dumps chosen instruction ranges in one pass (12.9M instructions for the
  3,524 42-Toffoli bursts, 15 s).
- `docs/dqi/tools/ksites.py` runs a range symbolically: every wire as an affine form of the
  range's entry values plus a set of ANDs, each AND a product of two forms of the entry values.
  A range whose ANDs read no earlier AND is exactly `s' = L s + c + Q(s)`. It then classifies the
  range, finds the bases in which Q is multiplication in GF(2^12) (gf.field_gauge), and writes
  any 42-row (or 39-row) table's rows as ANDs of entry-wire parities, added to the wires
  X = L^-1 Q, so that "the rows, then the range's own linear instructions" equals the range.
  Each plan is proved by running it through the same symbolic simulation: equal affine part and
  equal quadratic polynomial on every wire (exact, all inputs; the block is the same
  permutation, so the same unitary).
- `gen_dqi_replay --ksub SITES` emits it: each site's rows as Tony Li's product_term (load,
  CCX, unload), then the site's non-Toffoli instructions in order; `--ksub-ranges` says where
  each landed; `ksites.py prove` proves the emitted instructions against the base, range by
  range (3,010 of 3,010 equal, 8.6 min).

Census of the 3,524 bursts of 42 (`ksites.py census runs/dqi/map/k42_ranges.txt`):

| Kind | Sites | Toffolis |
|---|---:|---:|
| plain product in GF(2^12): 12 x 12 words into 12 output dimensions | 3,010 | 126,420 |
| the same with complemented controls (an X before a CCX): a product plus linear terms | 292 | 12,264 |
| plain product whose target wires are also read (in place) | 96 | 4,032 |
| product into 21 output dimensions (the norm with its raw cache, in an inversion) | 97 | 4,074 |
| product into 18 or 28 output dimensions | 21 | 882 |
| CCZ (a phase product) | 6 | 252 |
| under a classical condition | 2 | 84 |

So **a 39-Toffoli multiplier from dqi2 is worth 3 x 3,010 = 9,030 Toffolis on the plain sites
(2.9%, 296.3e9 clean), and 10,194 (3.2%) with the affine and in-place ones**; one at 41 is
3,010 to 3,398. The 97 + 21 by-product sites are inversion kernels and are not ordinary
products.

First whole-circuit run: rung 1 FAILED (ledger `20261203-141218-4fb7`): values right, 25,640
phase errors. Cause: one planned site, b10377, is a whole product under a classical condition
(42 CCX_IF), and the dump prints `CCX_IF` as `CCX ... if bN`, which my parser read as
unconditional; its replacement ran in every shot. The parser now keeps the condition
(ksites.py refuses the site) and the site is out of the plan: 3,009 sites. A lesson worth
keeping: the proof covered only what the parser showed it.

**Second run, rung 2 PASS** (ledger `20261203-143721-4531`): 3,009 sites (126,378 Toffolis)
re-emitted from `k42_gf4.tbl`; 316,112.5 Toffolis a shot (the base's), Q 900; rung 1 on the
default salt 0 failed shots, 305.02e9; rung 2 salts `4d331c28`, `94f4d4e5`, `46a2cc27`: 2, 0, 0
failed shots (the same unitary on a new outcome draw), worst 307.6e9. The replacement
machinery works on the whole circuit. Equal cost, as M5 asks: the gain comes only with a
table under 42. The emitted file's own 3,009 sites were then proved equal to the base's ranges
(`ksites.py prove`, 3,009 of 3,009; `runs/dqi/replay/ksub_gf4_prove.txt`).

Affine sites: the first proof compared the affine part of a wire in two pieces (the wire's own
form, and what its ANDs contribute through x x = x and constants); a plan that moves an AND's
linear leftover into CX fixes splits the same function differently, so all 114 affine plans
were refused. The proof now compares the whole polynomial (and still refuses a plan with one
row dropped). The 3,009 plain proofs passed the stricter test, so they stand.

**Dec 3, 15:04. M6 closed: the base's synthesis is at the floor of its design; a plain triangle
costs more.** Two more seams, read with `seam`-style solves on 8,192 weight-35 inputs:

- Mid-fold the banks are K-linear combinations (q-adic digits, as in the kit) of the pair
  (P_i, P_i+1) divided by lead(P_-1), the locator's leading coefficient: 403 to 444 of 876 live
  wires solve as such combinations at 92.55M to 92.96M.
- **At instruction 92,999,384 exactly 840 wires are live and every one is a linear combination
  of the coefficients of (P_-1, P_0)/lead(P_-1)**: the monic locator and the numerator in the same
  gauge. That is synthesis's output seam. From there to 93.45M is the start of convert (14
  bursts of 67 Toffolis and five others, 1,173 Toffolis).

So synthesis proper is 92,077,303 to 92,999,384, **30,639 Toffolis**: the leader recurrence
(67 products, 2,814), the inversion of lead(P_-1) (492), and 650 products of folds on normalized
polynomials plus 33 (27,333). A plain triangle needs 663 products (27,846) and then a
normalization of 70 words by the leader (an inversion and 69 products, about 3,050): about
30,900, more than the base. Normalizing first is what makes the folds cheap. The cross-file row
"synthesis 27,846 in Rithvik Redrouthu's file" compares stages with different outputs (his convert
takes an unnormalized pair) and is withdrawn. The 14:55 estimate of -940 came from the phase cut,
which put 1,173 Toffolis of convert into synthesis.

**Dec 3, 15:20. The other lanes' patches, and the last product sites.**

- `gen_dqi_replay --return --narrow` adds the patches of dqi3 (`gen/dqi/patches_return.h`,
  `add_return_patches`) and dqi4 (`gen/dqi/patches_narrow.h`, `add_narrow_patches`) when their
  headers are in the tree, together with `--ksub`; kit/replay.h refuses overlapping ranges.
- With complemented controls the 3,175-site circuit passes rung 2 at the base's cost
  (`20261203-150818-c967`: 316,109.8 a shot, 1, 2, 1 failed shots on three salts).
- The last 222 product sites (96 in place, 126 whose fixes would read a written wire) get the
  other order: the range's linear instructions first, then the rows on the exit wires (forms
  pulled back through L^-1), then the affine difference between the base range and the rest,
  computed symbolically, as CX/X fixes. ksites.py `plan` tries it when the first order fails;
  the site line says `post`; the generator emits it. Plan of all sites queued.

**Dec 3, 15:40. The census on true seams; M5 complete.**

Seams read on the wires (`docs/dqi/tools/seamscan.py`, dictionaries `heads`, `synth`, `jets`,
`scan`; 8,192 weight-35 inputs; `runs/dqi/map/seams_true.tsv`), Toffolis run a shot between
them (`docs/dqi/tools/stages.py` on Phase 1's phase tables):

| Stage | From | To (what is on the wires) | Forward | Reverse | Premium |
|---|---:|---|---:|---:|---:|
| extract / unextract (entry and exit blocks included) | 82,255,946 | 92,077,303 (34 heads + m0, m1; 840 live, all explained) | 55,787 | 66,007 | **+10,220** |
| synthesis / unsynthesis | 92,077,303 | 92,999,384 (840 live, all linear in the monic locator and the numerator in its gauge) | 30,639 | 36,793 | **+6,154** |
| convert / unconvert | 92,999,384 | the scan's first position (99,737,820) | 40,350 | 42,340 | **+1,990** |
| scan (the special root at 104.715M included) | | | 44,196 | | |

The reverse seams: the pair at 113,272,474 (one 12-bit word the forward does not hold there is
live as well), the heads at 115,137,810 (840 live, all explained: exact), the jets at 131,872,663
(one extra word). The premium totals 18,364, as Phase 1 found, but its split by the phase cut
(+8.3k / +6.9k / +3.1k) was off by the misplaced seams; unextract carries the most. Sent to dqi3.
The scan's numerator is not C = A / Lambda' mod Lambda under any scalar or fixed polynomial
factor I tried (only the locator sits whole on the wires there); its form is open.

**M5 complete** (ledger `20261203-153655-8ceb`, rung 2 PASS, 316,111.2 a shot, 0, 1, 0 failed
shots): **3,375 product sites** (141,750 Toffolis) re-emitted from `k42_gf4.tbl`: 3,175 in the
first order, 200 in the second (planned on the Dell in 9 min); each plan proved; the emitted
3,175-site file proved site by site (3,175 of 3,175), the 3,375-site one running. A 39-row table
is now worth **10,125 Toffolis (3.2%)**, a 41-row one 3,375.

**Dec 3, 16:10. One element times two: a known kernel, few places to use it.** The parent line
names Tony Li's 70-term block (on 4 sites of the base, in convert and unconvert): "the payload
pair, one word times two scalars, at 70 terms instead of 84" (kit-algebra.md 5.6,
`T/dqi_pub_pair.py`), a mixed-product kernel 14 Toffolis under two products. 3,194 of the 3,524
product sites share an operand word with some other site, but almost all of that is a forward
product and its mirror on the return trip, far apart. Among the 3,375 plain sites, 83 consecutive
pairs share an operand with only linear instructions between them, plus one run of 16 and one
of 17 products by one word: about 600 Toffolis (0.2%) with a pair kernel, not built. In
synthesis the operand spaces do not repeat within the pass at all.

**Dec 3, 16:00. The reader masks the shots the model cannot name.** On the 76 of 8,192 shots
where the model itself inverts a zero, its values are meaningless; seamscan.py masked them, the
reader did not, so a read started at the convert seam explained no wire. With the mask the first
convert products read by name: odd coefficients of the locator (the O of Lambda = E^2 + z O^2)
and the moment m0, as in the kit's top reduction. Convert's Euclid is not in the model yet, so
the read stops after six bursts.

**Dec 3, 16:05. Pair mode built, the pair lever closed.** `docs/dqi/tools/kpairs.py` re-emits two
consecutive products by one word (x*y1, x*y2) from a fused table: the combined range runs
symbolically, each product gets its own field gauge with x in one common basis, the two x's must
agree up to a constant and a Frobenius power (absorbed linearly), the rows go out in the second
order with the affine difference as fixes, and every plan is proved. 59 of the 66 candidate pairs
plan (7 have a measurement between the two products); with the trivial 84-row twin table, the
merged circuit (59 pairs + 3,257 single sites, `ksmerge.py`) passes rung 2 at the base's cost
(ledger `20261203-155535-47a5`). dqi2 landed Tony Li's 70-term table (`pair70_tonyli.tbl`): it
computes g*(d1, d2) plus garbage in the scalars alone. `pairfix.py` shows the garbage span (9
forms) holds no rank-2 form, so cancelling it takes at least 10 ANDs; dqi2 sharpened that to 12
(one garbage form has alternating rank 24). A standalone pair is then at least 82 against 84:
at most 2 a pair, about 120 on 59 sites. Closed unless an exact pair table under 84 appears;
the machinery stays for it.

**Dec 3, 16:18. The ThemBones-style extract: no lever at Q 900.** Team ThemBones' file
`2c043a9afc55` does extract + unextract in 119,093 by its tags against the base's 121,794 on true
seams (extract 57,807 against 55,787; unextract 61,286 against 66,007). Its tags sit on the same
algebraic seams: dumped on the 2,048 weight-35 inputs and scanned with the kit-geometry model
(`seamscan.py --kit`), 840 wires each read one of the 34 heads or the zero node's pair at
32,717,688 (its extract tag ends at 32,720,111) and at 78,433,973 (its unextract tag starts at
78,433,947). The other 24 live wires at both seams hold a word the base does not have there:
the 24-bit scale its T1 junction carries across synthesis, convert and the scan (kit-algebra.md
3.7). That carried scale is what buys its 4.7k cheaper unextract. In the base those stages run at
the 900 peak, so carrying it would cost 24 qubits, about 16,800 Toffolis, for 2.7k. dqi3 reached
the same verdict from the return side ("junctions: inherent at this width").

**Dec 3, 16:19. DRY: family P has no priced lever left in this lane.** The evidence, each with its
entry above:

| Lever | Result |
|---|---|
| The base held as our generator (M1, M2) | done: byte-exact, rung 2; rung 3 is the integrator's |
| Products of K under 42 (with dqi2) | closed by dqi2's proof mu_4(6) = 14 (no 39 by the GF(4) construction); 34 to 41 has no exact method. The substitution machinery (M5: 3,375 sites, proved, rung 2 at the base's cost) delivers any table the hour it exists |
| One word times two (pair kernels) | built (59 pair sites, proved, rung 2); the only table (Tony Li's 70) carries garbage that costs >= 12 ANDs to cancel: <= 2 a pair, closed |
| Synthesis (M6) | at the floor of its design: 30,639 against about 30,900 for a plain triangle |
| The reverse premium (M7) | +18,364 on true seams; dqi3: inherent (heads re-created by divisions, jets, junctions), DRY |
| In-place kernels traded for width | no inversion unit has 24 qubits of room (all run at 876 to 900 live) |
| A ThemBones-style extract | its saving comes from a 24-bit word carried across the 900-qubit middle: no lever at Q 900 |
| Convert (family C) and the width (family N) | dqi3 and dqi4 hold them |

Level table: every region of the base is at L1 (its own instructions) or re-emitted at equal
cost (the product sites); the kernels sit at their known optima (K 42, mu_4(6) = 14; L 99; the
inversions at or under the kit's prices), the scan at its argued floor, synthesis at its design's.
What is left in this lane: integration (the other lanes' patch headers are emitted by
gen_dqi_replay), the substitution machinery, and the reading tools (reader, seams, model).

## Next

Family P DRY (Dec 3 16:19) and family G DRY for good (16:34); waiting for a new family from the
integrator. Meanwhile:
emit the other lanes' patches with ours as they land (--narrow, --narrow-return, --convert),
answer their questions, and run any new kernel table through `ksites.py` / `kpairs.py`.
