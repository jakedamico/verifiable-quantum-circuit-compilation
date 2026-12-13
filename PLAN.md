# VQCC — plan of attack

Google Quantum AI – Verifiable Quantum Circuit Compilation (Kaggle,
`google-verifiable-quantum-circuit-compilation`). Plan written Nov 30 2026,
seven weeks before the deadline; the stack (section 3) double-checked Dec 1.
**Stopped Dec 4 2026** (Jake's usage went to other projects; the last status
entry below says where each task stood). Public since Dec 13; README.md is
the summary.

## Status (Dec 2)

Done:
- Jake joined the competition; the token works; the data is in `data/`.
- WSL Ubuntu 26.04 with 22 GB, GCC 15.2, clang 21.1, mold, ccache, uv,
  Python 3.13, Claude Code. The working copy is `~/code/vqcc`; the Windows
  folder is its mirror.
- kickmix builds from source in 40 s with both compilers (library,
  command-line tool, Python extension); its own 3,403 Python tests pass on
  both.
- All three baselines are reproduced exactly with the official verifiers on
  Kaggle's own `kickmix.so` (`scripts/verify_official.sh`; results in
  `runs/baseline/`):

  | Task | Score | What it is made of | Time |
  |---|---|---|---|
  | invsqrt | **2,076,774.23** | Q 260 × (7,735 Toffoli + 37 rotations and 1 T) | 78 s |
  | dqi | **2.4439 × 10¹³** | R 1.191 × Q 1,893² × 5,725,108 Toffoli per shot; 0 failures in 102,400 shots | 59 s, 9.3 GB |
  | dfthcsos | **3,355,599,588** | λ_eff 49.301 × 93,237 Toffoli × Q 730 | 25 s |

  Our clang build gives the same scores to the last digit on invsqrt and dqi
  (GCC checked on invsqrt).
- Chemistry, from the verifier's own breakdown: of the 93,237 Toffoli, 79,480
  are the Angle loaders we write (39,740 a pass) and 13,757 are formula-priced
  (inner state preparation 9,461, Givens 3,450, outer 846). Of the 730 qubits,
  only 186 persist; **544 are the inner state preparation's temporary
  workspace**, set by the factorization's shape, not by our circuits.
- **The instruction-level kit is built and tested** (Dec 2). `kit/README.md`
  is its manual; `tests/kit_test.py` holds it to the official numbers in
  36 s.
  - **Our C++ verifier** (`vqk verify`: kickmix's own `Sim` at 2,048 shots a
    step, every core) and cost model give the official numbers to the last
    digit:

    | Task | Our score | Official | Ours | Official |
    |---|---|---|---|---|
    | invsqrt, all 200,540,928 shots | 2076774.233715282 | the same | 11.1 s | 78 s |
    | dqi, the official draw replayed | 24439463583672.93 | the same | 7.7 s, 1.2 GB | 59 s, 9.3 GB |
    | dfthcsos, the official numerics on the words we recover | 3355599588.3155365 | the same | 0.9 s + 6 s numerics | 25 s |

    That is about 1.1 trillion gate-shots a second: 7× the official invsqrt
    and dqi verifiers end to end, not the 275× the stack table once
    projected. kickmix's per-shot operation counting, which the score needs,
    costs about 2× (1,700 against 900 billion gate-shots a second on
    the invsqrt reference on 16 threads, `bench/README.md` section 3).
  - **A C++ generator on kickmix's builder** (`gen/invsqrt/reference.cc`)
    re-emits the invsqrt baseline byte for byte (SHA-256 `e2bf8eb6...`).
  - **The profiler** (`vqk profile`) gives Toffolis per region and live
    qubits at every instruction. On the DQI reference: the two Euclid passes
    36.8% each, Chien/Forney 25.2%, and at most 1,874 of its 1,893 qubits
    nonzero at once in a 2,048-shot sample. On the invsqrt reference: 241 of
    260.
  - **The tracer** (`vqk trace`) runs one input on 2,048 measurement-outcome
    streams and names the first instruction that departs. Three planted bugs
    (a wrong constant, a missing phase fix-up, a forgotten uncompute) are
    each located at the instruction that causes them.
  - **The evaluator and the ledger**: `./ev run <task> <path> -H ... -p ...`
    climbs rungs 0 to 3 and writes `experiments.jsonl`. Its first entries are
    the three baselines through rung 3: the official verifier on Kaggle's
    `.so`, 3 salts each, all passing (invsqrt and dfthcsos at exactly the
    reference cost on every salt; dqi with zero failures and a cost within 7
    parts in 10 million of the reference, because its Toffoli mean depends on
    the drawn inputs).
  - The sanitizer build (`scripts/build.sh gcc Debug`) runs the kit clean. It
    found one bug on the way: the 3.7 MB counting simulator sat on each
    thread's stack (now on the heap).

Next (the rest of Phase 0): `pack` (deterministic zip), `submit` and the
promote gate; the sample submission through Kaggle; the public circuit sets
and the frontier (33.62 on Dec 2, §2) reproduced locally. Then the session runner.

### Overnight Dec 2–3 (the kit owner's unattended run)

Jake's brief: build the session runner, map the public circuit sets with three
research subagents, run the three Phase 1 task agents, stop when three public
maps, three headroom maps and six Phase 2 briefs are on `main`. All nine were
on `main` at 01:25. Nothing was uploaded to Kaggle and Phase 2 was not started.

**What landed**

- **The session runner and the CPU queue** (`fd9b974`, `26558e6`, `0ee4ccf`):
  `scripts/session/` (`worktree.sh`, `launch.sh`, `status.sh`, `watch.sh`) and
  `./q`; `kit/README.md` has the manual. `./ev run` queues itself at rung 2 and
  above and `--public` keeps public circuits out of `ev best`. Also
  `tools/kfetch`, the shared download cache (`3a2ca1a` fixes it), the
  `credits/` format (`89505f5`) and the Phase 1 briefs in `docs/briefs/`
  (`a568c9b`).
- **The simulator word on AVX2** (`ae763c0`), an inbox request for the Dell:
  the same shots and outcomes as the AVX-512 build, field for field, on the
  three references and a planted fault (`tests/avx2_word_test.py`); 1.8 to 2.2
  times slower than AVX-512 on this PC. Not pushed to the Dell, not timed there.
- **Three public maps**, `docs/<task>/public.md`, with 94 `credits/` entries
  (dfthcsos `7169d04`..`0d90bb4`, invsqrt `79c018a`..`eb35f01`, dqi
  `92b0c04`..`cb2cefd`), and **three headroom maps with two Phase 2 briefs
  each** (invsqrt `11846ff`..`c79ffe3`, dfthcsos `fee1309`..`afce36c`, dqi
  `819aa9b`, `fe45c17`):

  | Task | Public best, measured on the official verifier (3 salts) | The headroom map's outlook | Briefs |
  |---|---|---|---|
  | invsqrt | `19ac00a3612d`: Q 36, 1,433.24 Toffolis, 33 rotations, **60,127.78**, 34.54× | 2 to 4% (57,500 to 59,000), all inside the public family; six designs outside it price at +6% to +95% | `brief-1-rebuild36`, `brief-2-intmodel` |
  | dqi | `3fb3bafb43fe`: Q 900, 316,111 Toffolis, **3.050e11 to 3.064e11**, 80.12× to 79.76×; it failed 0, 1 and 1 shots | **0 to 4%, not the 10 to 30% of §5**: one architecture, close to its floor | `brief-1-exact900`, `brief-2-kernels` |
  | dfthcsos | `7961b0d6d9ae`: (R,B,C) = (9,127,45), λ_eff 46.8627, T 12,872, Q 405, **244,302,831.70**, 13.735× | at most 11.1% left at the public shape; (18,63,23) prices at −17.6% if a fit reaches the gates, and tonight's short fits count against that at equal capacity | `brief-1-small-groups`, `brief-2-loader-engine` |

  171 invsqrt, 32 dqi and 22 dfthcsos public candidates are in `data/public/`
  and scored; 6, 4 and 4 of them went to rung 3.
- **What the measurements corrected in the research pass**: the invsqrt record
  is Aaron Flouro's team's file, and its first correction stage is the square
  root continued, so research idea 4.1 is already in it; the public DQI best
  is not failure-free (about 0.7 to 0.9 failed shots per draw, so about 79.8×
  expected); 48% of the public loader Toffolis compute an address-only cache,
  which puts the loader floor at 168 a loader, not 122, and the public loaders
  at 1.28× the floor.

**What failed or fell short**

- **The queue's first version starved two agents.** It served jobs in arrival
  order and gave each all 16 threads; two long DQI batches held a 4-minute
  invsqrt run for 11 minutes and a 37-second dfthcsos run for 14 (Jake saw an
  agent that looked stuck; `runs/queue/history.jsonl` has the waits).
  `0ee4ccf` gives a job half the machine and shares turns between sessions. To
  move the jobs already waiting I edited two fields of a running job's ticket
  by hand (its CPUs, then its memory claim, 14 GB against 4.2 GB used).
- **Why the public DQI best fails a shot is not known.** The dqi agent traced
  four failing inputs: the final state is wrong as a whole (406 to 435 of 900
  qubits set, against 116 to 124 on passing inputs), and the block where the
  failures first show is not where they happen. Comparing forward and return
  states at 48 seams did not locate it (`b1f7301`; `headroom.md` §1.5 says
  what it takes instead).
- No session died, so the restart path ran only in the runner's own test.
- Not measured: a dfthcsos notebook's claimed best of 244,302,381.40 (its
  output would not download) and Elias Shieh's invsqrt notebook (403). Kaggle
  rate limits cut four dataset listings short. Only the rung-3 files above
  have official numbers; the rest stand on rung 1 or 2.
- Kit requests not built (in each `public.md` §9, each `headroom.md` §6 and
  `runs/inbox.md`): no SAT or exact-synthesis solver is installed; a
  per-instruction scan and cut points for files without region marks; a
  chain-aware loader profile and a loader check over every outcome record; a
  circuit diff; DQI failure rates as a result; `kfetch` back-off on HTTP 429.
  The research agents wrote their own tools for most of these
  (`gen/<task>/`, `docs/<task>/tools/`).
- Still open from Phase 0: `pack`, `submit`, the promote gate, the sample
  submission through Kaggle.

**What needs Jake's decision**

1. **What counts as "rebuilt as our own generator"** (CLAUDE.md). The three
   maps each propose a different reading: invsqrt, our own generator of the
   same design, value-exact at 17 stage cuts and at cost parity, not
   byte-exact; dqi, a generator that replays the licensed bytes exactly and
   then replaces regions; dfthcsos, Aaron Flouro's loaders re-emitted exactly
   from a plan read out of his netlists. Each agent recommends its own.
2. **How Phase 2's sessions are split.** The maps' outlooks are invsqrt 2 to
   4%, dqi 0 to 4%, dfthcsos up to 17.6% at long odds. The dqi agent asks for
   one session for the phase plus a four-day kernel probe; invsqrt for two
   sessions in week one; dfthcsos for two, with a hard look at small groups
   after 5 session-days. §5's B2 outlook (10 to 30%) needs revising either way.
3. **DQI failures: score against safety.** Every decoder of the public
   architecture fails about 0.5 to 0.9 shots per draw (0.3 to 0.4% expected;
   one draw in four to seven loses 0.85% or more). Is an exact decoder worth a
   week, or does the safety pick carry the 889-qubit line (77.9×, no failed
   shot in 7 draws)?
4. **Licences.** The dfthcsos best's weights file has a second-hand licence
   and two claimed authors: the agent recommends building on Flouro's own
   files (63 ppm worse). Shieh's notebook page needs one look in a browser.
   Syed Asad Ali's NOTICE asks to be named first in any derived work's credit.
5. **Which kit requests come first.** The solvers are the first request of
   two tasks and PLAN §3 already names them.
6. My brief said public files were reference only; CLAUDE.md changed at 23:04
   (`6b3c3c6`) to allow licensed starting points, and the maps and briefs
   follow CLAUDE.md. Say if tonight's brief was meant to hold.

Each map's section 5 has its own questions in full.

### Dec 3: the Phase 2 plan (Jake), and the skill made ready

Jake, Dec 3, after reading the entry above: "The plan is essentially to keep
poking at public ones as a start/combining things from multiple files/making
improvements to existing ones." "If the license is open we can use it." "I
want to start phase 2 soon so get the skill ready. Also make sure it inherits
model and effort."

**What that settles from the list above**

- 6: licensed public work is the starting point, not reference only.
- 4, in part: an open license is enough. Where a file's author or license is
  unclear (the dfthcsos weights `a15f8e88`: two claimed authors), the lane
  takes the next best file and asks; Aaron Flouro's own `a6f864cf6dea` is 63
  ppm behind it.
- 1, as the kit owner reads Jake's words, for him to overrule: the public file
  is the generator's input, named by SHA-256, and the generator emits it
  exactly; every change after that is generator code replacing a named
  instruction range, proven. That is the dqi map's reading, now for all three
  tasks (`vqcc-lane`, "The base"). A rebuild of a design from scratch (the
  invsqrt brief's road) comes second, where a change cannot be made in place.
  `CLAUDE.md`'s "no patches of public files" now reads "no hand-edited public
  files".
- Still open: 2 (the skill launches all six briefs, with the three review
  dates the maps ask for), 3 (decided at the freeze), 5 (the skill's order:
  pack and the promote gate, a replay harness and a circuit diff, the solvers).

**What changed** (`f4f13cd`)

- **The skills.** `vqcc-lane`: the base (the cheapest public circuit with an
  open license, held as our generator, parity first, re-based when the public
  best moves), the three moves (poke, combine, improve) with a cross-file
  table beside the level table, and the descent ladder starting from the
  base's own instructions. `vqcc-phase2`: the plan, the public sweep, parity
  as a standing check, the Phase 1 agents carried on with their conversations,
  the first days' kit work, the first upload (the sample submission).
- **Lanes inherit the model and effort of the chat that launches them.**
  `scripts/session/launch.sh` reads both from the calling session and passes
  `--model` and `--effort`, on launches and restarts; `status.sh` shows them.
  Checked with a throwaway session: started from this chat it reported
  `claude-fable-5-2` at `xhigh`; restarted with an override it came back on
  Sonnet 5.5 at medium with its conversation kept. `launch.sh` also rebases a
  clean worktree onto main, so every lane reads main's skills.
- **`tools/pubnew`**: the rows new in the public catalogue since the last
  sweep, per task, and the notebooks run since. Its first run, Dec 3 14:48
  UTC: the public board is at 33.62340 (33.62317 last night); 1 new invsqrt
  row (`648b715b4653`, 60,127.76 claimed, 0.02 under the record) and 3 new
  dfthcsos rows (`1a517055de45`, 244,298,424.42 claimed, 18 ppm under the best
  we measured). None is measured yet: that is each lane's first sweep.
- **The AVX2 word timed on the Dell** (main pushed there, built with
  `VQCC_MARCH=native`): `vqk verify` on the references takes 26 to 31 s
  (invsqrt) and 20 s (dqi), against 103.5 s and 56.8 s before and 11.1 s and
  7.7 s here; the scores are the same to the last digit, the DQI draw
  included. `tests/kit_test.py` there fails only `metrics.error_1` and
  `error_2`, as before (BLAS, 16th digit).

### Phase 2, Dec 3: started

Jake started Phase 2 at 10:40 ("begin phase 2 using the skill and close those
windows"). The three Phase 1 windows were closed and their conversations
carried on as lanes; three more lanes are new. All six run on
`claude-fable-5-2` at effort `xhigh`, the kit owner's chat's, passed by
`launch.sh`.

| Lane | Brief | Holds the task's base | Review |
|---|---|---|---|
| `invsqrt` (the Phase 1 agent) | `docs/invsqrt/brief-1-rebuild36.md` | yes | with `invsqrt2`, when it reaches the public best's cost |
| `invsqrt2` | `docs/invsqrt/brief-2-intmodel.md` | | the same |
| `dqi` (the Phase 1 agent) | `docs/dqi/brief-1-exact900.md` | yes | |
| `dqi2` | `docs/dqi/brief-2-kernels.md` | | Dec 7: a four-day probe |
| `dfthcsos` (the Phase 1 agent) | `docs/dfthcsos/brief-1-small-groups.md` | | Dec 8: a hard look at small groups |
| `dfthcsos2` | `docs/dfthcsos/brief-2-loader-engine.md` | yes | |

Each lane's launch brief (`runs/<role>/launch-brief.md`) carries the first
sweep's news for its task; the sweep is marked done at 15:37 UTC, with the
public board at 33.62341. The kit owner's order of work: `tools/pack` and the
promote gate, the sample submission as the first upload, a shared replay
harness and `vqk diff`, the solvers.

### Phase 2, Dec 3 afternoon: what broke, what changed

- **Lanes moved to Opus 5.5.** Jake stopped all six at 13:19 (his Fable usage);
  the integrator continued each with its conversation at 13:26 on
  `claude-opus-5-5`, effort `xhigh`.
- **Three windows lost to memory, one to the integrator.** The invsqrt lane's
  searches outside the queue reached 18 GB (11:08) and 17 GB (12:45); each time
  the kernel's kill stopped the lane's whole window (a tmux window's scope has
  `OOMPolicy=stop`). At 11:17 the integrator stopped the scope of a DQI
  verifier it had started from its own shell, which was its own window, and
  Phase 2 ran without it until 12:53. Fixed: every queue job and every session
  runs in a memory cage of its own (`34f119b`); the queue lets a job that fits
  pass one that cannot yet and counts memory as held (`dbedf48`); the skills say
  never to stop a scope you haven't looked at (`b9417db`).
- **Both invsqrt lanes wrote DRY** (12:32, 12:43), with evidence: rows,
  transplants from the 37- and 39-qubit files, 35 qubits and the settings are
  closed. New families (Jake: "give them new families"): `invsqrt` the
  higher-order block, forward and undo together (the margin's limit and a third
  of the undo premium); `invsqrt2` END, NORM and the DIV1/DIV2 carry rules.
  Review of both: Dec 5.
- **Parity on all three tasks** at rung 2 by 10:51: our generators emit the
  licensed public bests byte for byte (invsqrt `19ac00a3612d`, dqi
  `3fb3bafb43fe`, dfthcsos `2b50c5450c6a`: goodpjw2008's weights on Aaron
  Flouro's table and loaders). Modeled board score 33.6234; the public board was
  at 33.62341.
- **Submissions.** The sample submission (pipeline test) scored **1.00000** on
  the board (`20261203-105015-5fd9`). The first real one, the three bases
  (`20261203-110605-2443`), is in the gate again; its first gate run was cut off
  at 11:17.
- **invsqrt is in maintenance** (14:02 and 14:45). Both lanes closed their new
  families with evidence: the higher-order block cannot be built cheaper (pairs to
  13 is not injective; pairs to 14 is a net loss of 5 to 8 Toffoli-eq), and the
  record's carry rules are the best of their families at their price. No priced
  gain under the base is left. Both windows are closed, their worktrees kept; the
  integrator sweeps for invsqrt daily, and a public file that beats the base
  reopens the task. One slot went to **dfthcsos3, 6-bit words**
  (`docs/dfthcsos/brief-3-six-bit.md`, headroom family 3, the best untried family
  on any task); the other is free (For Jake, below).
- **Board: 33.62341** for `20261203-110605-2443`, the three bases from our
  generators (modeled 33.57205, DQI at its worst salt): level with the public
  board's top. The mirror refused pushes at 14:08 after two lanes pushed at once;
  repaired (its files were at main's commit, only its branch lagged), and lanes now
  land through `scripts/session/land.sh`, one at a time (`9bfbeac`).
- **For Jake**: (1) the sixth slot. The maps rank nothing untried highly: dqi's
  reverse premium R (−2k to −8k Toffolis, 0.3% a week) is the dqi lane's M7 and
  its map says it is "a later milestone of brief 1, not a lane"; dfthcsos's
  information diet waits on families 1 and 2. Recommendation: leave it free and
  save the usage until a family earns it. **Answered** (Jake, 15:0x: "dont worry
  about usage ... just keep working towards an improvement over the public best"):
  the slots went to dqi, which Jake's 14:06 weighting puts first: `dqi3` the return
  trip (`docs/dqi/brief-3-return.md`) and `dqi4` the width (`brief-4-narrow.md`),
  seven lanes in all. (2) The graphics card: **answered** (Jake, 15:09): it stays on
  for the dfthcsos lanes while he uses the PC.
- **Kit since 14:00**: `tools/dell` and `./ev run --official-on dell` (`4dffaf0`: a DQI
  official salt in 95 s on the Dell, the local slot claiming 4 GB, not 16; the gate
  sends dqi there by default); `./ev run dqi --rate SHOTS` (`3912eb4`: the failure rate
  and the expected cost at that rate, in the ledger).
- **Kit since the morning**: `kit/replay.h` (`8bab6c2`), solvers kissat, CaDiCaL,
  CryptoMiniSat, Z3 (`43c3eaf`), `vqk diff` (`e09ebe1`), the queue's `--long`
  and `--gpu` (`902c6c1`), `kfetch` renaming agent files in downloads (`e2f23a1`).


### Dec 3, 2 pm: the first real submission, and Jake's calls

- Uploaded `20261203-110605-2443` at 13:57: the three licensed public bases
  from our generators, GO at rung 3 (invsqrt ×34.54, dqi ×79.76, dfthcsos
  ×13.74; modeled 33.57). It is parity with the public frontier (33.62
  merged), the starting line, not a gain.
- Jake, Dec 3: dqi gets the most lanes (its cost is R·Q²·T, so it pays most
  per gain); the Dell gets the remote queue, the gate's official DQI runs
  first; uploads only for a real gain, not daily ("more focused on improving
  then testing 5 submissions each day"); he watches usage himself. The
  `vqcc-phase2` skill carries all three (Scaling, The Dell, The daily
  submission).

### Dec 3, evening: where the lanes stand, and what the board says

- **The board**: our 33.62341 ranks 169 of 4,154; 110 teams are above it, 6 at 34 or
  more, the top two at 35.27 and 35.03 (both hold authors of the public DQI lines; their
  datasets went private). Our public score had a lucky DQI draw (0 failed shots against a
  0.68 average): expect about −0.1% on the private split (dqi4's audit, `docs/audit.md`).
- **The cost formulas hold no lever our maps missed**: all three verifiers read line by
  line; DQI's only steps are failed shots, invsqrt has none, dfthcsos's ceilings are shape
  choices already priced (`docs/audit.md`).
- **invsqrt is reopened** on a lead: the 10th team's 33.94019 is exactly our DQI and
  dfthcsos files with an invsqrt of 58,459.8 = 35 qubits × 1,670.28, our base at one qubit
  less for the same Toffolis (+0.94% on the mean). The invsqrt lane is back on it for two
  days, re-checking its own price of the 36th wire (about 37 Toffolis).
- **DQI closed with evidence today**: the base's own stages, a cheaper K multiplier
  (μ₄(6) = 14 by exhaustive search: 42 is optimal for the GF(4) construction), the
  shared-operand and pair kernels, the return trip, the width (a qubit costs over 2,000
  Toffolis against 702), blocked decoding (on paper), Liston's line with our convert (a
  carried word's remake passes 100k), convert's two ends, an in-place division (the base
  shares one inverse between two quotients). Open: convert's recursion (`dqi3`, which now
  also holds the base and the sweep), the GF(64) inverse search (`dqi2`, to Dec 7). The dqi
  lane is retired; its handover tops `docs/dqi/lane-dqi.md`.
- **dfthcsos**: small groups at 7 bits and 6-bit words closed with evidence; the table lane
  and dfthcsos3 now plant relations in the words while rounding (co-design), and the loader
  engine is at 3,530 a pass against the public's 3,225. First prices: 130 planted relations
  would come to about 3,205 a pass if spread relations pay like single ones.
- **Lanes now**: invsqrt, dqi2, dqi3, dqi4 (the audit, two days), dfthcsos, dfthcsos2,
  dfthcsos3; all on `claude-opus-5-5` at `xhigh`.
- **For Jake (a reminder, already decided)**: our dfthcsos loaders are the frontier's kind,
  right on the verifier's trajectory but not XOR oracles for arbitrary incoming words
  (`docs/audit-tools/xor_oracle_test.py`). Your Dec 2 call stands (§6): use them, hedge at
  the freeze; any-context prices compliant loaders at −0.87% of the score.

### Dec 3, 6 pm: DQI and invsqrt closed with evidence; dfthcsos is where we can pass the public

- **DQI: every family on the map closed today** (convert's recursion last: the base's
  double-step Euclid is 21k under the kit's production converter and cheaper than every
  public convert). Our DQI entry, the public best from our generator, is at its design's
  floor on our evidence. dqi, dqi3 retired with handovers; the integrator sweeps DQI daily.
- **invsqrt: the 35-qubit lead closed** (the field-top route costs at least 45 Toffolis,
  the second fold of k over 38, against a break-even of 47.7 and a kill line of +20). invsqrt
  is back in maintenance; dqi4 retires after its map and the audit.
- **dfthcsos is the one task where a gain over the public is priced today**: with 13
  relations planted per batch our compiler prices the loaders at 3,179 Toffolis a pass
  against the public's 3,225 (dfthcsos2's price law, 17:37), if the rounding still meets
  the gates under those codes. An any-range rounding converts exactly into a compilable
  signed-range table (dfthcsos3, 17:58), so the table lane's 21.1 mHa control rounding is
  usable. Four lanes run there: dfthcsos and dfthcsos3 (co-design: relations planted while
  rounding), dfthcsos2 and dqi2 (the loader engine: the steered piggyback; exact pairing,
  SAT re-synthesis).
- **The queue** stalled once (17:00 to 17:53: a starved job waiting on a long job's memory
  held every short and GPU job); fixed in `1a4fabb`.
- **For Jake**: the board's top teams (35.27, 35.03; they include the authors of the public
  DQI decoders) are 4.9% above us. Our maps put the published DQI design at its floor, so
  the leaders likely run a different DQI decoder; Phase 1 priced seven redesigns and all
  lost. A first-principles DQI architecture lane is a long shot; recommended only if you want
  that bet. Otherwise four lanes on dfthcsos, the rest of the slots free. **Answered**
  (Jake, Dec 3 evening): "Leave it for now. When my usage resets over the weekend I may send
  agents at doing full rebuilds." No DQI architecture lane until then; four lanes on dfthcsos.
- **The loader hedge is priced** (for the freeze, §6): XOR-compliant loaders from our compiler
  (`gen_dfthcsos_compile --no-wires`) pass the XOR-oracle test on all 15 loaders and rung 2 at
  258,645,209.16 (ledger `20261203-182110-b259`): +1.08% against our own wired loaders, +5.87%
  against the public base, whose wired loaders have no compliant version yet. Directory:
  `~/code/vqcc-dfthcsos2/runs/dfthcsos/nw`.

### Dec 4, 07:05: every rebuild brief is closed; no task has a priced path to a gain

- **Shape bet (brief 4): DRY at today's engine.** 6 bits failed at day 1 (rows 27.5 mHa); at 7 bits the vector
  count decides the fit (1,134 vectors 27 to 28 mHa, 1,512 16.8, 1,764 14.9, control 17.2), and the shapes with
  enough vectors need 1,588 or more addresses, past the 128-qubit wall of our loaders (439 to 507 a loader
  against the 260 to 290 they would need; no build priced reaches it).
- **DQI (brief 7): directions 1 to 3 DRY**, direction 4 without a candidate. **invsqrt**: no brief (no
  mechanism). **dfthcsos co-design and loader engine**: parked (05:10 above).
- The four lanes hold at their prompts. Public sweep at 06:00: nothing new beats our bases (the notebooks at
  33.62343 to 33.62344 are weight refits worth about 1e-6 on the mean).
- **For Jake**: I would not start the weekend rebuild lanes on these briefs; each has been run to its kill.
  What could still move the board is a new idea, not more lane-days on these: for DQI a decoder without a
  second row (none known to us or in the literature, `docs/dqi/research-decoders-2026.md`); for dfthcsos a
  loader engine near 260 at 1,600 addresses (the public's relation-rich rounding is the other way, and our
  port cannot plant relations under the gates). Your call whether to keep the four lanes open, point them at
  something else, or close them.

### Dec 4, 05:10: the dfthcsos co-design parked; two weekend briefs started early on free lanes

- **Parked (DRY for now)**: the co-design family (relations planted while rounding) and the loader engine
  line behind it. The port of ThemBones' rounding works (ctrlL uncoded 19.66 mHa, 21% less damage, and a
  re-rounded table refits to lambda_eff 46.904, +0.09% over the base), but with the public's 50 bit-0
  relations it stands at 22.76 mHa at half frozen and rising (gate 20), and the co-design only pays at
  about 12 relations a batch. The one-body rows are a second wall (the layout is fixed by the verifier; no
  address relabel fits the cache). The engine line is real but small: the first new loader is emitted and
  proved at 221 Toffolis (loader 8 of a dealt, re-gauged table; Flouro's are 199 to 205). Every piece
  stays on main behind its flag; the lane notes carry the numbers.
- **Started early, on lanes already running** (Jake: "just keep working towards an improvement"): the
  shape brief's day 1 failed at 6 bits (rows 27.5 mHa against 25 and the gate's 20, so it begins at step
  2 at 7 bits), and its step 2 now runs on `dfthcsos`, `dfthcsos2`, `dfthcsos3` (the capacity scan at B = 63,
  kill day 4). DQI brief 7's directions 1 to 3 were run on `dqi2` and are DRY by 05:26 (the split chain's
  coefficients are generic in L; convert's inversion stays; no failure trade pays); `dqi2` joins the shape
  scan on the loaders. So **the DQI rebuild has no first experiment left**: a weekend DQI lane needs a new idea
  for direction 4 before it starts, and I have none. **For Jake**: the
  weekend rebuild lanes you planned can start fresh on these briefs, or take over from these four; say
  which, and whether to stop these lanes before then.

### Dec 3, night: the full-rebuild briefs for Jake's weekend

Jake asked for briefs for full-rebuild lanes to start when his usage resets, one bet each on a design
the published lines do not use, so that they build on day one. Written, not launched; the four dfthcsos
lanes' work is untouched.

| Brief | Bet | Payoff if it holds | Chance (mine) | Lane-days to a verdict | Expected gain per lane-day, on the board's mean |
|---|---|---|---:|---:|---:|
| `docs/dfthcsos/brief-4-shape.md` (`dfthcsos4`) | small groups (B ≤ 63) at 6 or 7 bits, reopened on the better rounding being ported | −9% to −26% on dfthcsos at the public engine's loaders, about 9 points less at ours (3% to 6% on the mean) | 0.05 to 0.1 | 1 (the 6-bit gate), 4 (the capacity scan) | about 0.05% |
| `docs/dqi/brief-7-architecture.md` (`dqi5`) | a decoder that is not the published line; first, a split Thiele chain with GF(2¹²) coefficients | −5.6% on DQI (K×L pairs) to −21% (K×K): 1.8% to 6.7% on the mean | 0.05 and 0.01 | 2 (the coefficient test), 4 (DRY or a priced path ≥ 5%) | about 0.02%, but the only bet whose payoff is the size of the gap |
| `docs/invsqrt/rebuild-no-brief.md` | none: no mechanism beats the 36-qubit floor; every design outside the family prices +6% to +95%, and every in-family lever closed today | | | | 0 |

- **What the research found** (`docs/dqi/research-decoders-2026.md`, two research subagents): no
  published decoder beats our DQI base; the nearest public circuit for this instance (MIT) is 2x the
  qubits and 3.4x the Toffolis; every classical alternative carries a second row of 35 to 140 words; our
  base is the one-row (Frobenius-Hermitian) form of the evaluation-domain algorithms. The split chain is
  the one concrete lead, and the research itself says the present per-pair coefficients look generic.
- **Launch order and size, my recommendation**: start **both** on the first day, two lanes beside the
  four dfthcsos lanes. Each settles its bet in 1 to 2 days (dfthcsos4 at the 6-bit gate on day 1, dqi5 at
  the coefficient test on day 2) and stops by day 4 unless it has a priced path at least 5% under our
  entry. dfthcsos4 needs the ported rounding on main first (the table lanes are finishing it); if it is
  not there by the weekend, start dqi5 alone and dfthcsos4 when it lands. A third lane is not worth it:
  nothing else is priced.
- **The honest outlook** (corrected 23:30 the same night): neither bet is likely to close the 4.9%, and
  **no task has a priced path to a gain today**. I first wrote here that 40 planted relations would save
  about 3% on dfthcsos; that saving is against an uncoded table at our compiler, not against the base. A
  new table cannot use Flouro's public plans (3,225 a pass, his words only), and our compiler pays 226 a
  relation batch and 252 a plain one (dfthcsos2's price table, 22:30): 20 bit-0 relations price **+7.1%**
  on dfthcsos, 40 **+5.5%**, all 75 that bit-0 allows about **+2.7%**, Flouro's own words +4.7% (measured).
  So every dfthcsos gain, the co-design's and brief 4's alike, waits first on the loader engine closing its
  gap on relation batches (ours 225 to 231 against his 199 to 205; the steered piggyback, the one route
  found to his count, closed today) or on about 9 relations in every batch (bit-1 relations) under the
  accuracy gate. The rounding port (a four-hour run on the card) is the step that decides how many
  relations the gate allows.

## 1. The competition (verified Nov 30 2026; Overview tab checked Dec 2)

The Overview tab: https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation/overview
(a local copy, `docs/kaggle-overview.md`, is kept out of Git: it is Kaggle's text).

| | |
|---|---|
| Entry and team-merge deadline | **2027-01-13 23:59 UTC** (join before this or never) |
| Final submission deadline | **2027-01-20 23:59 UTC** |
| Submission | file upload `submission.zip`: `invsqrt.kmb`, `dqi.kmb`, `dfthcsos/angle_k_0..n-1.kmb` + `dfthcsos/submission.npz` (arrays `U, W, H2_I, H1_I, Hsym_lower, tree_edges`); `.kmx` text also accepted; 20 GiB limit |
| Budget | 5 submissions a day; **2** final picks are scored; scoring takes about 45 min |
| Leaderboard | public = 50% of the verifier's draw, private = the other 50% (a different salt) |
| Account | Kaggle identity verification required |
| Prizes ($150k) | 50k / 25k / 10k / 5k / 5k / 5k; **$10k single-task prize per task**, to the *selected* submission with the best score on that task (so the two final picks decide it); $10k longest leader (needs public notebooks by Jan 4); milestone prize closed Nov 20 |
| Obligations | winners release code Apache-2.0, reproducible (the additional prizes too); **private sharing outside a team is forbidden**, public sharing allowed. From a competitor's notes: the Rules tab itself is not yet copied |

**Score** = geometric mean over the three tasks of `cost_ref / cost` (the
reference scores 1.0; a 1% cut on any task is worth the same).

| Task | What the circuit does | Cost (lower is better) | Reference |
|---|---|---|---|
| **B1 invsqrt** (fusion) | `|x>|0> -> exp(2πi/√x)|x>|0>`, 22-bit `x`, all `x` in [1, 3,133,452], relative error ≤ 2^-24; 64 shots per `x` (200.5M shots), **zero failures allowed** | `Q × (Toffoli + T/4)`; each finer `Z_POW` priced `0.56·log2(1/ε)+5.3` T | Q 260, C 7,988 → 2,076,774 |
| **B2 dqi** (optimization) | Reed–Solomon syndrome decoder over GF(2^12), (m,n,b,r) = (4095,70,12,2016), up to 35 errors; applies `(-1)^(c·bin(e))` given syndrome `s` (840 qubits) and record `c` (49,140 bits); 102,400 shots | `R(ε+) · Q² · T`; zero failures gives ε+ ≈ 8.7e-4, R ≈ 1.19 (the floor); ε+ ≥ 1/16 scores nothing | Q 1,893, T 5.73M → 2.44e13 |
| **B3 dfthcsos** (chemistry) | choose a DFTHC factorization (R, B, C, vectors, weights, Givens tree) and write the Angle loader circuits (≤ 128 qubits each); ε₂ ≤ 20 mHa, ε₁ ≤ 0.020 Ha, Λ > 49.0, E_gap > 3.914898 | `λ_eff × T_tot × Q_tot`, `λ_eff = √(E_gap(2Λ−E_gap))`; Outer/Inner/Givens priced by formula, loaders simulated | 3,355,599,588 |

kickmix (in Qualtran, `kickmix/`) is the circuit format and the verifier's
engine: reversible classical gates, diagonal phases, `HMR` measurement-based
uncompute, classical bits; basis-state fuzzing seeded by SHA-256 of the `.kmb`
plus a private salt (no grinding, no overfitting a fixed test set).

## 2. The field

- **4,103 teams** (Dec 2: 10,489 entrants, 68,697 submissions). Public
  frontier **33.62** on Dec 2 (the best public file per task, merged: 34.5 ×
  80.1 × 13.7; Asterios Panoras "QCC LB 33.62285"), up from 33.31 on Nov 30;
  the board leader is about **35** (undated snapshot; read it once logged in).
- The field works by **patching public files**: whole circuits are published
  as Kaggle notebooks and datasets (the "QCC Circuit Atlas" holds every public
  circuit), re-packaged within hours, and the public frontier now gains about
  0.0001 a day (one Toffoli here, two swapped CXs there).
- **The best public file per task on Dec 2**, as its authors report it (the
  research pass, `docs/<task>/research.md` §5, has the lineage, the ideas
  and the licences). Phase 1 re-measures all of it on our own verifier.

  | Task | Best public | Q | Toffoli (per shot) | Cost | × reference | Licensed starting point |
  |---|---|---:|---:|---:|---:|---|
  | B1 invsqrt | Ertuğrul Özer `19ac00a3`, Dec 2 | 36 | ~1,434 + 33 rotations (C ≈ 1,670) | 60,127.79 | 34.5 | ThemBones generators (Apache 2.0) build the family; no public generator for the 36-qubit files |
  | B2 dqi | Konrad `3fb3bafb` on Tony Li `4b572141`, Nov 22–Dec 2 | 900 | ≈316.1k (R 1.197) | 3.05e11 | 80.1 | Tony Li's generator (Apache 2.0, rebuilds `4b572141` byte for byte, mostly recovered assembly); Syed Asad Ali's D70 source (Apache 2.0, Q 890, ~10% costlier, credit him first) |
  | B3 dfthcsos | goodpjw2008 v50 on Aaron Flouro's table, Dec 2 | 405 | 12,872 (λ_eff 46.864) | 2.443e8 | 13.7 | Aaron Flouro's bundle (Apache 2.0, circuits only); ThemBones toolchain; any-context tools; the starter kit (all Apache 2.0) |

- **What the research pass settled** (Dec 2, read from public files and
  papers; our own runs still to confirm):
  - B3: **λ_eff > 46.7862 for any accepted submission**, whatever the
    shape (proved from the verifier's formulas; it confirms the 46.79 one
    competitor claimed). The public best is 0.17% above it.
  - B2: the per-position Forney division is solved in public (a
    precomputed polynomial, 11 Toffolis a position); about 85% of what is
    left is the decoder's forward and reverse passes.
  - B1: every public circuit since Nov 12 is one family (normalize by 4^k,
    short root, two correction divisions, a main division, 33 rotations).
    Newton, Horner, wide tables, CORDIC and digit-recurrence 1/√x all need
    62 qubits or more and are closed.
- Google says its internal Gemini runs beat every published circuit on all
  three tasks (a hash of those circuits is in the paper, revealed after the
  competition). There is room past the frontier.

**What follows from this:**
1. The public frontier is our **measuring stick and, where licensed, our
   starting point** (Jake, Dec 2): rebuild it locally as our own generator,
   run our passes on it, measure our circuits against it. Licensed work
   (Apache-2.0, MIT, BSD, CC0, CC-BY) may go into a submission, credited;
   unlicensed work stays reference only (CLAUDE.md).
2. The money is in **structural redesigns nobody has published**. Micro-patching
   public files tops out at the frontier, which is the same for everyone.
3. Whatever we find stays private until Jan 20. The board shows only the total
   score, so a single-task breakthrough held back can win that task's $10k as
   well as lift the overall rank.

## 3. The stack (no shortcuts; double-checked Dec 1)

Jake, Nov 30: assume fast agent iteration and a custom feedback loop; take the
most capable stack from day one even when it is harder. Dec 1: "double check
this, specifically the stack". I read kickmix's simulator source and built it
both ways on this PC. What the check changed is marked **(changed)**.

### Measured (9800X3D; scripts and full tables in `bench/`)

| Simulator | Shots per step | Gate-shots per second, one core |
|---|---|---|
| pip build, as Python's `km.Simulator` runs it | 256 | 7.9 billion |
| Same source built for this CPU, same width | 256 | 47–109 billion |
| kickmix's 512-wide path (`Sim<b512>`), reachable only from our own C++ driver | 512 | 112–198 billion |
| Our own 2,048-wide word on the same simulator, clang | 2,048 | 277 billion |
| **The whole machine: 16 processes, 2,048-wide, clang** | 2,048 | **2,178 billion in total** |

The first three rows moved by up to 40% between runs while the PC did other
work; the two clang rows repeated closely. GCC on the same wide word: 98–176
billion on one core, 1,108 billion on the whole machine. clang is the
compiler for our verifier.

What this settles:
- **The batch width is fixed in the source per entry point, not by compiler
  flags.** Python is fixed at 256, the C++ fuzzer and the command-line tools
  at 64; nothing ships that uses 512. The first version of this plan said a
  `-march=znver5` build gives 512 trajectories per word. Wrong: flags alone
  give 6–14× on the Python path, and 512 and wider need our own driver.
- **Simulation stops being the bottleneck.** The bare simulator reaches about
  2 trillion gate-shots per second; our verifier, which also keeps kickmix's
  per-shot counts, measured 1.1 trillion (Dec 2), so a full official-size run
  takes 11.1 s (invsqrt), 7.7 s (dqi) and 0.9 s (dfthcsos). Going
  wider than 2,048 is slower (the state leaves the core's 1 MB L2 cache), so
  no JIT or GPU simulator: that road ends here. What stays slow is the Python
  around the official verifiers, and the search itself.
- **The random draw depends on the compiler.** kickmix fills a word with
  `_mm512_set_epi64(rng(), rng(), ...)`, and C++ leaves the order of those
  calls open: GCC and clang builds give different streams from one seed.
  Reproducing Kaggle's draw bit for bit means matching its compiler; our own
  verifier does not depend on it.
- **The official verifiers are slow because of Python, not the simulator.**
  The full invsqrt run (200.5 million shots, 16 processes) takes 78 s on
  Kaggle's `.so`, 69 s on our clang build and 72 s on our GCC build, with
  identical output. A faster extension buys 10%; the speedup has to come from
  our own C++ verifier.
- **Cost is the mean count per shot, and a gate counts only in shots where its
  classical condition is true** (`masked_increments(cond)` in `sim.h`). A
  Toffoli behind a random measurement bit costs one half. Our cost model must
  count the same way.

### The lowest level (Jake, Dec 2)

Jake, Dec 2: "i want to be at the lowest possible level essentially assuming
nearly infinite dev velocity."

The kickmix instruction set is the lowest level there is: it is what gets
scored. An abstraction between the agent and the instructions buys
productivity, which is nearly free here, and costs ceiling: it decides how
things are computed and hides tricks no compiler would choose, such as ANDs
shared across subroutines, dirty qubits borrowed and returned, gates run only
under classical conditions, and phases kicked back from partial products
without ever forming the value. So:

- **Agents author circuits at the instruction level, on kickmix's C++
  builder.** The builder already works instruction by instruction: every raw
  gate (`ccx`, `cx`, `cz`, `ccz`, `cswap`, `hmr`, `z_pow`, `push_condition`,
  ...) is one call. Its three conveniences are bookkeeping: downgrading (a
  gate with a classical-bit control becomes the cheaper classically
  controlled form; it only removes cost), broadcasting (a gate over a list
  is a loop) and allocation (qubit and bit numbers; the generator still
  decides when qubits are freed, which sets Q). A second emitter would write
  the same bytes. Nothing between the agent and the instructions makes a
  choice the agent did not ask for.
- **kickmix's subroutine library is the default, replaced piece by piece**
  (Jake, Dec 2). Its adders, comparators, lookups, unary iteration and
  GF(2¹²) arithmetic are correct, written by the Google team, used by the
  official references, and general-purpose (the field multiplier is a
  recursive Karatsuba built for any width). A library subroutine is replaced
  when a profile or a solver shows we beat it: a block specialized to our
  exact sizes (the baseline's 12-bit multiply costs 63 Toffolis; every public
  DQI circuit uses 42, the best known bilinear rank, against a lower bound
  of 31, and that block runs millions of times a shot), or a
  region fused across call boundaries (ANDs shared, a cleanup the next step
  would undo skipped). The replacement is written instruction by
  instruction, starting from the library's own source; small blocks are
  proven minimal by a solver.
- **The algorithm still changes; it is written at the gate level.** A new
  decoding method, a new approximation of 1/√x or a new loader structure is
  a new instruction-level generator.
- **The circuit is its own exact model.** Our verifier runs about 1.1
  trillion gate-shots a second (measured Dec 2), so the instructions
  themselves are checked on every input: all 3,133,452 invsqrt inputs in
  0.25 s on the reference, and 13,000 DQI error patterns a second on the
  86-million-instruction reference (a circuit N times smaller checks N times
  as many: the first plan's "tens of millions in under a minute" needs a
  circuit about 25× smaller than the reference). There is no separate
  model to drift.
- **Solvers are tools agents run on their own instructions:** exact synthesis
  and SAT superoptimization of blocks (GF(2¹²) arithmetic, zero tests,
  lookups, fixed-data tables), SAT equivalence for every rewrite, ILP / CP-SAT
  for qubit allocation and the keep-or-recompute trade.
- **Instruction-level dev tools come first**, because bugs are easiest to
  write at this level: a tracer (one input through every instruction, the
  first point it departs from the expected value), a profiler (Toffolis per
  region, qubits live at every instruction), a diff between two circuits.
- **The generator is the source.** Nobody edits an emitted `.kmb` file; a
  change is a change to its generator, so every circuit can be rebuilt
  (the winners' release needs it).

### The layers

| Layer | Choice | Why | Shortcut rejected |
|---|---|---|---|
| Platform **(changed)** | **WSL2 Ubuntu 26.04**, the repo inside the Linux filesystem, `.wslconfig` raising the 16 GB default | 26.04 ships GCC 15.2, clang 21, mold and ccache; 24.04's GCC 13 and clang 18 predate this CPU (`znver5`). Linux builds on a Windows folder go through a slow file bridge | Ubuntu 24.04; the repo on `C:`; Docker or Kaggle notebooks as the dev box |
| Toolchain **(changed)** | clang 21 for our tools (measured: about 2× GCC 15 on the wide simulator word), GCC kept as a second build; `-O3 -march=znver5`, mold, ccache, ninja; a sanitizer build for generator bugs. A full build is 40 s, an incremental one under 10 s | Seconds per agent iteration | One compiler chosen without measuring |
| kickmix **(changed)** | Source at a pinned commit, built three ways: a C++ library for our tools; a Python extension for the official verifier scripts (same results; only about 10% faster, see below); and Kaggle's own `.so` kept for the final check | Measured above | The pip build (`-mno-avx`: 256-wide words emulated with scalar code) |
| Verifier **(changed)** | **Our own C++ verifier per task** (`vqk verify`), built with clang, 2,048 shots a step, one thread per core, the official check on the same integers | Measured Dec 2 on full official-size runs: 11.1 s, 7.7 s and 0.9 s against the official 78 s, 59 s and 25 s, with identical results | The Python verifiers as the working loop |
| **Instruction-level authoring (Jake, Dec 2)** | C++20 generators on kickmix's C++ builder, one call per instruction; kickmix's subroutine library as the default, each piece replaced where a profile or a solver shows a win, the replacement written instruction by instruction | The lowest level is what is scored; the builder adds bookkeeping only; the library is correct but general-purpose | A construction language or compiler between agents and gates; a second emitter; re-deriving library pieces that already win |
| ↳ checking | The circuit is its own exact model: our C++ verifier runs every invsqrt input and tens of millions of DQI patterns on the instructions themselves | A separate model can drift from the circuit | Sampled checks only |
| ↳ dev tools | Tracer, profiler (Toffolis per region, live qubits per instruction), circuit diff | Gate-level bugs (dirty qubits, phase errors) must be found in seconds | Debugging by reading verifier failures |
| ↳ solvers | **mockturtle** + **ABC** (AND-count minimization, exact synthesis) and **CaDiCaL / kissat** (SAT superoptimization of blocks, equivalence proofs), run by agents on their own instructions | Small fixed functions have provably minimal circuits only a solver finds; every rewrite is proven | Hand-tuned blocks; fuzz-only acceptance |
| Algebra | FLINT / NTL (C++) and SageMath for GF(2¹²) and polynomial algebra | B2's multiplier, inverse and key-equation algebra are where a structural win would come from | — |
| Solvers | HiGHS (LP/MILP), OR-Tools CP-SAT (scheduling, pebbling, allocation), in-process black-box search (CMA-ES, annealing) over generator parameters | An exact-model evaluation takes milliseconds, so a real search is affordable | Hand-picked parameters |
| Chemistry numerics **(changed)** | float64 throughout; the starter kit's JAX trainer first; CPU against GPU measured on day 1 | The RTX 5070 runs float64 at 1/64 of its float32 rate, about the level of this CPU's AVX-512. The GPU is not the default | Assuming the GPU wins |
| Agent loop **(changed)** | One evaluator command that returns JSON (cost, margin, failures, cost by subroutine); several sessions per task, each on a different hypothesis, each interactive and visible in its own tmux window, sharing the ledger | The loop is the product. One session per task was too thin | One chat per task |
| Glue | Python 3.13 + uv: Kaggle API, packaging, the official verifiers unchanged | Only glue | — |

Not checked by this pass: mockturtle, ABC, HiGHS and CP-SAT are chosen on
reputation and not yet run here; how Kaggle's `.so` was built is unknown until
the data is downloaded.

## 4. The verification ladder

Every candidate climbs it; each rung is cheaper than the next.

| Rung | What | Time |
|---|---|---|
| 0 cost | Toffoli, T, rotations and qubits counted the verifier's way on 2,048 sampled inputs (a conditional gate counts in the shots where its condition holds), and cost by subroutine (`vqk cost`, `vqk profile`) | 0.02 s / 3.9 s / 0.1 s on the baselines |
| 1 exact | The instructions on their inputs: B1 every x once (exact margin and score), B2 102,400 shots of our draw, B3 every address and the official numerics on the recovered words (λ_eff) | 0.25 s / 7.7 s / 6 s |
| 2 full | Our own C++ verifier at full official shot counts, 3 random salts, all cores | 11.1 s / 7.7 s / 0.9 s per salt |
| 3 official | The **official verifier scripts, unchanged, with Kaggle's own `kickmix.so`**, full shots, **≥ 3 salts**: zero failures on every salt for B1 and for B2 (the private board is a different draw; a DQI clean locally lost 0.05 on the board on Nov 18). If Phase 0 shows our AVX2 build reproduces Kaggle's `.so` exactly, it takes over here | minutes |
| 4 submit | Through a promote gate: rung 3 passed and the modeled score beats our best board score | 45 min, 5/day |

`./ev run <task> <path> -H "hypothesis" -p <predicted cost>` climbs the
rungs in order and stops at the first that fails; on a failure it traces the
first failing input and reports the first instruction that departs.

Ledger: `experiments.jsonl` in the main checkout, two lines per run: `open`,
with the hypothesis and the predicted cost, appended **before** anything
runs, and `result` after (a run that died shows as open). Appending is safe
with several sessions writing at once. Official results are the truth; local
numbers rank variants.

## 5. Phases

### Who does what (Jake, Dec 2)

One agent per task in every phase where the work splits by task, so no agent
carries all three. The tasks barely overlap (fixed-point arithmetic; coding
theory over GF(2¹²); factorization numerics and lookup tables), and one agent
holding all three papers, verifiers and circuit sets would spread its context
thin.

| Phase | Agents |
|---|---|
| 0, stand up | The one WSL agent working now. Splitting mid-kit would put several agents in the same files. It becomes the kit owner and integrator. |
| 1, headroom map | **Three task agents** (invsqrt, dqi, dfthcsos): each profiles the public best for its task, writes the floors, lists the algorithm families and writes the session briefs. **Plus the kit owner and integrator.** |
| 2, parallel sessions | Per task, the Phase 1 agent carries on as one of the task's two sessions, keeping its context; a second session takes the next family on the list. The kit owner and integrator carries on. |
| 3, freeze | The integrator runs the robustness checks and assembles the final candidates; Jake picks the two. Each task agent answers for its task's circuit. |

Two jobs are never split by task:
- **The shared kit** (`kit/`, the build files, `tools/`, the ledger, the
  session runner) has one owner, the kit owner. A task agent that needs a
  change asks for it; adding a new file of its own under `kit/` is fine.
- **Submissions.** Every upload contains all three tasks, so the integrator
  puts each task's current best into one zip, runs rung 3 on it and spends
  the 5-a-day budget.

Keeping agents apart:
- From Phase 1 every agent, the kit owner included, works in its own git
  worktree, `~/code/vqcc-<role>` on branch `<role>` (`kit`, `invsqrt`, `dqi`,
  `dfthcsos`, and in Phase 2 one more per task). `~/code/vqcc` stays on
  `main` as the clean integration checkout nobody edits. To land work:
  `git rebase main` in the worktree, then `git -C ~/code/vqcc merge --ff-only
  <role>` and `git -C ~/code/vqcc push mirror main`. Land often, so rebases
  stay small.
- A task agent's files live in its own folders: `gen/<task>/`,
  `docs/<task>/`, `runs/<task>/`.
- Heavy runs (official verifiers, full-shot verifies, full builds) go through
  one shared CPU queue, so agents never take all 16 threads at once. While a
  Lab day runs, the queue uses 12 threads at low priority.
- The session runner, the kit owner's first Phase 1 job, makes a worktree
  with `data/`, `vendor/` and `.venv/` linked from `~/code/vqcc` rather than
  copied, launches a session with its brief as an interactive Claude Code session in its
  own window of the `vqcc` tmux session (never headless: Jake watches them),
  logs the window to `runs/<role>/`, and runs the CPU queue.


**Phase 0: stand up (Dec 1–4)**
Who: the one WSL agent working now.
- Jake's steps (section 7).
- WSL Ubuntu 26.04 with the repo moved into its filesystem; GCC 15, clang 21,
  mold, ccache, ninja, uv, Python 3.13; kickmix built the three ways.
- Download the competition data (verifiers, `kickmix.so`, sample submission,
  paper), the official starter kit (`sohier/verifiable-circuit-compilation-starter-kit`)
  and the public circuit sets (QCC Circuit Atlas and the current frontier
  notebooks).
- The instruction-level kit: the emitter, our C++ verifier, the tracer, the
  profiler and the cost model. The tests: our verifier and cost model give
  the official numbers on all three baselines, and the invsqrt baseline
  re-emitted from a C++ generator on the builder reproduces its exact cost.
- Harness: the evaluator command, rungs 0–3, the ledger, `pack`
  (deterministic zip) and `submit`.
- Reproduce the three baselines exactly (B1 2,076,774; B2 ~2.44e13; B3
  3,355,599,588) and the public frontier (33.62 on Dec 2) locally.
- First submission = the organizers' sample submission (scores 1.0). Proves
  the upload and scoring pipeline with nobody else's work.

**Phase 1: headroom map (Dec 4–8)**
Who: three task agents, one per task, plus the kit owner and integrator,
who first builds the session runner (worktrees, launch, CPU queue).

Study the best public circuits as designs: what algorithm each implements and
where it spends (`vqk profile`). Our solvers run on them as their
benchmark. The best licensed public design for each task is the
starting point (Jake, Dec 2), rebuilt as our own generator that emits it
exactly; unlicensed files are studied, not copied.

For each task: decompose the frontier's cost (Q, Toffoli by subroutine),
write a lower bound, and list the algorithm families worth trying, from the
papers and from first principles. Rank by expected gain per week. The
research pass (Dec 2, `docs/<task>/research.md`) is each task agent's
starting brief; what it found, in short:
- **B2** (outlook 10–30% past the frontier): the qubit floor is 840 (the
  syndrome) and the frontier spends 900, trading 60 qubits for Toffolis (1
  qubit ≈ 702 Toffolis there); **Toffoli count is the lever**, and most of it
  is the decoder's forward and reverse passes. Leads: a reverse pass cheaper
  than the forward (≈ −13%); Λ′ = O² in characteristic 2, halving the
  degree of the convert-stage inversion (−6% to −19%, if not already in the
  frontier); every bilinear step at its rank and searches for lower-rank
  GF(2²⁴) and GF(2¹²) multipliers; syndrome-linear workspace erased through
  the classical scan mask (found nowhere in public); the failure budget
  priced exactly (weights ≥ 18 have total probability 3.5e-6).
- **B3** (outlook 5–20%, more if the risky shapes hold): λ_eff is at its
  floor, and Q is nearly fixed (about 387–405 at brot 7), so **the lever is
  T**, set by the factorization's shape and our loaders. Leads: smaller
  groups at the same capacity (B 127 → 63 or 47: −17% to −21% on the
  formula, nobody public below 127); our own loader engine first (kickmix's
  `gen_lookup` costs ~18,000 Toffolis a pass on the public table, against
  3,225); brot 6; fewer vectors; loader-table co-design. Accuracy floor:
  R·C ≥ 290 squares.
- **B1** (outlook a few percent): one qubit is worth about 46 Toffolis, so
  **width is the lever**. Leads: 36 → 35 or 34 qubits with conditionally
  clean ancillae and measured-then-rebuilt values (none in public invsqrt
  files); a joint search over the family's settings fitted to its exact
  integer pipeline; deferred measurement repairs; rotations to their
  positional floor (~1% left). kickmix has no H gate, so phase-gradient
  additions are out: every fine phase is a priced `Z_POW`.

**Phase 2: three lanes (from Jake's start, Dec 3 or after, to Jan 10)**
Who: per task, the Phase 1 agent plus a second session; the kit owner and
integrator. How: Jake starts `/vqcc-phase2` in the kit owner's session; every
lane follows the `vqcc-lane` skill. The plan (Jake, Dec 3): "keep poking at
public ones as a start/combining things from multiple files/making
improvements to existing ones." Each task's first lane holds the cheapest
public circuit with an open license as our own generator that emits it
exactly, so we stand at the public best from the first days; the lanes then
take the public files apart, combine the cheapest version of each region, and
rewrite the hot regions, the descent ladder keeping each region going down
until a solver proves it minimal (Jake, Dec 2: "keep pressing down to the
lowest level possible"). The integrator sweeps the public sets every day
(`tools/pubnew`) and the lanes re-base when a public file wins. Heavy runs
offload to the Dell (Jake, Dec 2: offload first, Claude sessions there later
if needed). Lanes run on whatever model Jake starts the kit owner's chat
with (Jake, Dec 2) and at its effort (Jake, Dec 3): `launch.sh` passes both;
once his Fable usage runs out that is Opus 5.5, and he may add more lanes.

Several interactive Claude Code sessions per task, each in its own tmux window so Jake can watch or step in (Jake, Dec 2: no headless runs) (2 each to start), each in its
own worktree owning an algorithm family from the headroom map, sharing the
instruction-level kit, the evaluator and the ledger; Jake is not in the inner
loop. Each runs: idea → instruction-level generator → solvers
on its blocks → rungs 0–2 → ledger, with promotion to rung 3 in batches and the best
candidate submitted daily. A session that builds a tool (a solver
driver, a profiler view, a debugging aid) adds it to the kit for every lane. Lanes are weighted by the headroom
map. The CPU is shared: heavy runs queue so sessions never fight for all 16
threads.

**Phase 3: freeze (Jan 10–20)**
- Jan 13: entry and merge deadline (we are entered long before).
- Robustness: every final candidate passes rung 3 on many salts; B2 picks a
  decoder with real margin, not a lucky draw.
- Final 2 picks: one for maximum score, one for maximum safety. Decide then
  whether the safety pick carries the B3 hedge, chemistry loaders right for
  every z instead of wires (§6).
- The Apache-2.0 reproducibility package is ready, in case of a prize.
  Nothing goes public before Jan 20 23:59 UTC.

## 6. Risks

- **The Kaggle `.so` and the public source differ.** Rung 3 always uses
  Kaggle's own `.so`, and Phase 0 checks the two agree on the baselines.
- **The private draw.** B1 needs zero failures and B2 pays for every failure.
  Design for exact correctness (B1's exhaustive margin, B2's model-measured
  failure rate), never for a passing seed.
- **The frontier moves daily.** Re-read the public sets weekly, so we know
  the number to beat.
- **B3 loaders that read the previous batch ("wires").** Every competitive
  public chemistry loader reads the previous batch's value from the word
  registers, so it is right only for the values the verifier actually
  feeds, not "for every z" as the README's wording (paper eq. 72) reads. A
  host clarification (Tanuj Khattar, Kaggle discussion 753092) says only
  reachable states are required; we have it secondhand, quoted in
  kirilltym's notebook, because the API refuses discussion threads. Jake,
  Dec 2: if the host said so we should be fine, but it is something to
  note. So we use wires. **The hedge** (noted, not a focus for now; Jake,
  Dec 2): loaders that are right for every z (any-context built them,
  +1.3–3.6% on chemistry, about 0.4–1.2% of the total score) in the second
  final pick, so that pick still stands if the hosts ever rule wires out.
  Decided at the freeze (Phase 3). Read the post itself before the final
  picks.
- **Gate-level bugs.** Dirty qubits and stray phases are easy to write at
  this level. The tracer and the exhaustive verifier are built first and
  find them in seconds; no circuit climbs the ladder without both.
- **Seven weeks is short.** The kit is small and built first (week 1); the
  lanes start on it and add tools as they need them. Phase 0 and 1 must not
  slip.
- **This PC also runs the war room's Lab days.** Heavy runs take 12 of the 16
  threads at low priority while a day is running; posts come first.

## 7. Jake's steps

Done (Dec 2): **SSH on the Dell**, so heavy runs can go there. `ssh dell`
from WSL reaches it over Tailscale. What Jake ran on
the Dell, in an administrator PowerShell:

```powershell
Add-WindowsCapability -Online -Name OpenSSH.Server~~~~0.0.1.0
Start-Service sshd
Set-Service -Name sshd -StartupType Automatic
Add-Content -Path C:\ProgramData\ssh\administrators_authorized_keys -Value '<the public half of the offload key>'
icacls C:\ProgramData\ssh\administrators_authorized_keys /inheritance:r /grant "Administrators:F" /grant "SYSTEM:F"
```

The key is this PC's WSL key for the offload (`~/.ssh/id_ed25519_dell`; only
its public half goes there). The kit owner does the rest over SSH.

Done Dec 1: the Kaggle account, the competition joined, the token in
`~/.kaggle/access_token` (Windows and WSL). Solo for now; merging is allowed
until Jan 13.

Open: sign in to Claude Code inside WSL once (an Ubuntu terminal, `claude`),
so the lanes can run there.

## Sources

- Paper: arXiv 2610.23832 (Khattar, Rubin, Gidney, Broughton, Low, Babbush)
- Google Open Source blog, Oct 21 2026: announcing the competition
- Qualtran `kickmix/` (read at commit f559b12, Nov 12 2026): `setup.py`
  (`-mno-avx`), `BUILD` (`-march=native`), `src/kickmix/simd/b512_avx.h`,
  `src/kickmix/gen/`, `src/kickmix/circuit/mutable_circuit.h`
- Measured Dec 1 2026: `bench/` (GCC 15.3 in Docker on the 9800X3D);
  `src/kickmix/sim/sim.h` (the interpreter, the per-shot conditional counters),
  `py/interactive_simulator.pybind.h` (`Sim<b256>`), `sim/fuzzer.h` and
  `cmd/main_util.h` (`b64`); Ubuntu 26.04 and 24.04 package versions from
  their Docker images
- Kaggle metadata (unauthenticated `CompetitionService/GetCompetition`, as
  quoted by afei8732-hub/kickmix-compiler `RULES_NOTES.md`, Nov 28)
- Field: zikuanqi/google-verifiable-quantum-circuit-compilation (scoring,
  submission format, baselines), AsteriosPanoras/kaggle-portfolio (frontier
  history to Nov 30), any-context/kaggle-google-quantum-ai
- Related: Gu, Kemeny, Yelin, Lukin, arXiv 2610.22367 (LLM circuit
  optimization; repo andigu/uncompute); ecdsa.fail results, arXiv 2609.28882
