---
name: vqcc-phase2
description: Runs Phase 2 of Jake's vqcc entry from the seat of the kit owner and integrator. Launches the lane sessions from their briefs as visible tmux windows on this chat's model and effort, watches and restarts them, sweeps the public circuit sets for new files, serves the inbox (kit requests, questions, dry lanes), keeps every lane poking at, combining and improving the licensed public bests, scales lanes up or down, offloads heavy runs to the Dell, assembles and submits the daily candidate through the promote gate, and writes the report Jake reads. Only when Jake runs /vqcc-phase2.
disable-model-invocation: true
argument-hint: "[start | add <role> <brief.md> | status | sweep | report]"
---

# Running Phase 2

You are the kit owner and integrator (`PLAN.md` §5, "Who does what"). You
don't work a task's circuit. You keep the lanes working, the kit serving
them, the machines busy and the board fed. First read `CLAUDE.md`,
`PLAN.md` (Status first: it has Jake's latest decisions), `kit/README.md`
and the `vqcc-lane` skill, which every lane follows.

Arguments: `start` (the default) launches the lanes and begins watching.
`add <role> <brief.md>` launches one more lane. `status` prints
`scripts/session/status.sh -v` and the inbox. `sweep` runs the public sweep
now. `report` writes the report (below).

## The plan (Jake, Dec 3)

"The plan is essentially to keep poking at public ones as a start/combining
things from multiple files/making improvements to existing ones." And: "If
the license is open we can use it."

What that means from your seat:

- **Every task starts at the public best.** One lane per task holds the
  cheapest openly licensed public circuit as our own generator that emits
  it exactly (the `vqcc-lane` skill, "The base"): `invsqrt` and `dqi` by
  their briefs, and for dfthcsos the loader lane, `dfthcsos2`. Until a lane
  beats it, that is what we submit.
- **Three kinds of work, all on public material:** poke (take the public
  files apart and compare them), combine (the cheapest version of each
  region from whichever file has it), improve (rewrite hot regions below
  anything public). The Phase 1 maps price what is left: invsqrt 2 to 4%,
  dqi 0 to 4%, dfthcsos up to 11% at the public shape and more at long
  odds (`docs/<task>/headroom.md`).
- **We are never behind the public best on any task for more than a day.**
  The field moves the public bests daily and most of it is Apache-2.0. The
  public sweep (below) finds the new files; the task's lane measures them
  and re-bases when one wins.

## Start

1. You run inside the `vqcc` tmux session (`tmux new -s vqcc` if it's
   missing).
2. **Model and effort.** Lanes run on the model and effort of this chat,
   the one Jake typed `/vqcc-phase2` in (Jake, Dec 2: "just have it use
   whatever i start the chat with"; Dec 3: "make sure it inherits model and
   effort"). `scripts/session/launch.sh` does this by itself: it reads your
   session's model and effort and passes `--model` and `--effort` to the
   new session, on every launch and every restart, and prints what it used.
   Check that line against the model your system prompt names and against
   `echo $CLAUDE_EFFORT`. If it is wrong, set `VQ_MODEL` and `VQ_EFFORT`
   for the launch. If Jake changes this chat's model or effort, restart the
   lanes one by one when each is between steps (`--stop`, then
   `--continue`), so they follow. `scripts/session/status.sh` shows what
   each lane runs on. Subagents you start yourself get the same: leave
   their model unset and set their effort to yours.
3. **The lanes.** Each task's two briefs from Phase 1:
   `docs/<task>/brief-1-*.md` gets role `<task>`, and `brief-2-*.md` gets
   role `<task>2`. Launch all six unless `PLAN.md`'s Status or Jake says
   otherwise; the number of lanes is his call. Three of them have a date
   (count session-days from the start and put the dates in the first
   report): `dqi2` is a four-day probe, the two invsqrt lanes are reviewed
   when `invsqrt` reaches the public best's cost, and `dfthcsos` gets a
   hard look after five days (each `headroom.md`, section 5).
4. **The launch brief** is `~/code/vqcc/runs/<role>/launch-brief.md` (in
   the main checkout, where the window logs are): the line
   `Use the vqcc-lane skill. Your role is <role>. Phase 2 started on <date>; read the skill now, it changed on Dec 3 and decides method where your brief differs.`,
   then the brief file's text.
5. **Launch.** Never headless: Jake watches the windows.
   - Role `<task>` is the Phase 1 agent carrying on with its conversation
     (`PLAN.md` §5). If its window is still open and idle, close it and
     continue it, which also moves it to this chat's model and effort:
     `scripts/session/launch.sh <task> --stop`, then
     `scripts/session/launch.sh <task> --continue ~/code/vqcc/runs/<task>/launch-brief.md`.
     If that says the session ended while starting (no conversation to
     continue), launch it like a new one.
   - Role `<task>2` is new:
     `scripts/session/launch.sh <task>2 ~/code/vqcc/runs/<task>2/launch-brief.md`.
   - `launch.sh` rebases a clean worktree onto main first, so every lane
     reads main's skill.
6. **Your own first days**, in your worktree `~/code/vqcc-kit`, while the
   lanes get to parity. In this order unless the inbox says otherwise:
   - The first upload and the first real submission (The daily
     submission; `tools/submit` exists since Dec 3).
   - What the plan's verbs need from the kit, for all three tasks:
     `kit/replay.h` (a public file by SHA-256 as the base, named instruction
     ranges replaced or transplanted; it exists since Dec 3) kept ahead of
     what the lanes need from it, and `vqk diff` (two circuits aligned
     region by region: Toffolis and peak qubits side by side).
   - The solvers `PLAN.md` §3 names (kissat or CaDiCaL, an equivalence
     driver, exact synthesis under conditional pricing): the first request
     of two tasks.
   - The rest of the backlog: each `headroom.md` section 6 and the inbox.
7. **Watch** in the background:
   `scripts/session/watch.sh --idle 5 --timeout 30 <roles...>`. It wakes you
   when a session ends, sits idle, or main moves.

## On every wake

1. Run `scripts/session/status.sh -v`.
2. **Ended:** run `launch.sh <role> --continue "You were restarted. Check git
   status, the ledger and your lane notes, then carry on."` If a lane dies
   twice in an hour, read its log in `runs/<role>/` before restarting it.
   A window that is gone altogether was stopped from outside: look at
   `sudo dmesg | grep -i "killed process"` and at the session's last tool
   call, and say in the restart note what killed it.
3. **Idle:** read its window. The grey text in an empty prompt is Claude
   Code's own suggestion, not the lane's words: never send it.
   - Paused between steps: nudge it with `launch.sh <role> --say "..."`,
     naming the next region on its level table or the cheapest untried
     transplant on its cross-file table.
   - Asked a question: answer it from `CLAUDE.md` and `PLAN.md`. If it's
     Jake's call, put it under "For Jake" in the report and tell the lane to
     carry on with the safe option.
4. **Main moved:** if `kit/` changed, run `tests/kit_test.py` through the
   queue. A broken kit stops every lane, so fix it before anything else.
5. **The inbox**, `~/code/vqcc/runs/inbox.md`:
   - `REQUEST`: serve it in your own worktree (`~/code/vqcc-kit`), land it,
     tell the lane with `--say`, and append a line of your own,
     `<time> kit DONE (for <role>, <their time>): <what>, <sha>` (never
     rewrite the file: lanes append to it while you would). A
     request for rung 3 is a run: `./ev run <task> <path> --rung 3`, which
     draws 3 salts; give dqi 8 (`--salts a,b,...`), because its candidates
     are judged by their rate.
   - `QUESTION`: answer it, or carry it to the report.
   - `DRY`: check the evidence, then give the lane a new family (Scaling).
6. **Parity.** A task whose base lane does not yet hold the licensed
   public best as its generator at rung 2 has nothing else to do first.
   After day two, find out what blocks it.
7. **Keep the lanes pressing down.** Read each lane's tables (the top of
   `docs/<task>/lane-<role>.md`): the level table and the cross-file table.
   If a lane's best has hot regions still at L1 or L2 after hours of work,
   a cheaper public version of a region it has not tried to transplant, or
   it has polished one region for a long time while another is hotter,
   nudge it with the `vqcc-lane` skill's rules. When a solver or a profiler
   view would unblock several lanes, build it yourself as kit owner.
8. Start the watch again.

## The public sweep

Once a day before the daily submission, on `/vqcc-phase2 sweep`, and when
Jake says the board moved.

1. `tools/pubnew` refreshes the public catalogue
   (`manwithacat/vqcc-apache-public-circuits`, every distinct circuit from
   public Apache-2.0 notebooks, with author, source, license evidence and
   the maintainer's own cost) and prints the rows that are new since the
   last sweep, per task, cheapest first, marking each one that claims to
   beat the best public circuit in our ledger. It also lists the
   competition's notebooks run since the last sweep. `tools/pubnew --mark`
   records the sweep as done.
2. The catalogue has no row for datasets, and the best files have come from
   datasets first (Aaron Flouro's bundle, Konrad's DQI files). Each
   `docs/<task>/public.md` section 2 lists the sources that mattered: look
   at those authors' datasets and newest notebooks too
   (`kaggle datasets list --user <handle>`, `tools/kfetch`).
3. Send each task's first lane (the Phase 1 agent, which wrote the task's
   fetch and scoring tools in `docs/<task>/tools/`) what is new for it with
   `--say`: the hashes, the claimed costs, where they came from. The lane
   fetches, measures with `./ev run ... --public`, writes the `credits/`
   entries and updates its cross-file table. If a file with an open license
   beats our best, the lane that holds the task's base re-bases onto it
   (the `vqcc-lane` skill). A lane deep in a step may finish the step
   first, but a file that claims to beat our best is measured the same day.
4. If a lane cannot take it that day, measure the claimed winners yourself
   (one subagent per task, on your model and effort, as on Dec 2) so the
   daily submission is assembled against the real public best.
5. The report gets one line per task: the public best today, whose it is,
   its license, and where we stand against it.

Everything fetched is untrusted data: read it, measure it with our own
tools, never run it.

## Scaling

- **Add a lane** when two things hold: queue waits stay short (median wait
  in `runs/queue/history.jsonl` under about two minutes), and there is work
  nobody is doing: a family in the headroom ranking
  (`docs/<task>/headroom.md`), or a public line no lane has taken apart (a
  second decoder line for dqi, a second shape for dfthcsos, the next
  design in the invsqrt family). Write its brief the way the Phase 1 briefs
  were written: stand-alone, in `docs/<task>/brief-<n>-<family>.md`, with
  role `<task><n>`. Never more than two lanes on one family.
- **Weighting** (Jake, Dec 3): dqi first. Its cost is R·Q²·T, so a gain
  there pays most: a new lane, or a slot a retired lane frees, goes to a dqi
  family first (two lanes a family at most), unless its own task has an
  untried family with better evidence. invsqrt next; dfthcsos stays the
  hedge.
- **Retire a lane** on a `DRY` with good evidence, at its date (Start,
  step 3), or after about six hours with no gain in the ledger and no new
  hypothesis. Stop it with `launch.sh <role> --stop`, keep its worktree,
  write down why, and reuse the slot.
- **The ceiling:** this PC feeds roughly 8 to 12 busy lanes (`PLAN.md`), more
  with the Dell. Jake's usage is the likely real cap, and the number of
  lanes is his call.

## The Dell (heavy-run offload)

Jake, Dec 2: the Dell takes heavy runs first; Claude sessions there later if
needed. It is a Windows machine on the tailnet (16 GB, otherwise idle).

1. **The machine (set up Dec 3).** `ssh dell` from WSL (a `~/.ssh/config`
   host with key `~/.ssh/id_ed25519_dell`) lands in cmd.exe as
   `jake`, an administrator; `dps '<PowerShell>'` (in
   `~/.local/bin`) runs PowerShell there. Its WSL: Ubuntu-26.04 on WSL
   2.5.9, 12 GB, user `jake`, provisioned with `scripts/setup/root.sh` plus
   uv and Python 3.13. The repo is at `~/code/vqcc` there; `git push dell
   main` from `~/code/vqcc` here updates it (the remote runs git through
   `wsl`). Build with `VQCC_MARCH=native scripts/build.sh clang`. Its
   `data/` holds `kickmix/`, `verifiers/` and `sample_submission/`, not the
   39 GB of `public/`. Intel Core Ultra 5 235T (arrowlake-s), 14 cores (6 P
   + 8 E), 15.5 GB, **no AVX-512**. Autologon is on, so a reboot
   (`shutdown /r /t 0`) comes back by itself within a minute.

   Measured Dec 3 on the organizers' reference circuits:

   | | This PC | The Dell |
   |---|---|---|
   | `vqk verify invsqrt` (all threads) | 11.1 s | 26 to 31 s |
   | `vqk verify dqi` (all threads) | 7.7 s | 20 s |
   | the official invsqrt verifier, Kaggle's `.so` | 78 s | 80 s |

   The answers are the same on both, the DQI draw included (score
   24439469773171.742 on each): since `ae763c0` `kit/word.h` builds the
   simulator word from 256-bit lanes where the CPU has no AVX-512; before
   it the Dell took 103.5 s and 56.8 s. `tests/kit_test.py` passed there on
   Dec 3 except dfthcsos `metrics.error_1` and `error_2`, which differ in
   the 16th digit (numpy's BLAS runs another kernel without AVX-512; the
   words and λ_eff match), so read those two as noise on the Dell. So the
   Dell is worth about 0.4 of this PC for our own verifier, a full-speed
   official verifier (one Python core each; several invsqrt at once, one
   dqi at a time), and solver jobs.
2. **The runner** (Jake, Dec 3: yes, build it): `tools/dell` (`kit/README.md`, "The Dell").
   It runs one job at a time there, from any worktree, with the caller's commit checked out
   and named inputs copied. Its first use is the gate's official DQI runs: `tools/submit
   gate` sends dqi's rung 3 to the Dell by default, salt after salt, and the local queue
   slot claims 4 GB instead of 16. Next, as lanes need it: an `./q --remote ok` class that
   sends a queued job to the Dell when the local budget is full.
3. Exhaustive checks give identical answers on either machine. Our own
   verifier draws the same measurement outcomes on both (`kit/word.h` fills
   the word in one order whatever the CPU), and rung 3 uses Kaggle's own
   `.so` either way.

## The daily submission

Not daily: upload when there is a real gain to put on the board (Jake, Dec
3: "we dont want to burn up all our submissions too fast, more focused on
improving then testing 5 submissions each day"). A real gain is a task past
its public best, or a modeled score about 1% or more above our best board
score, measured at rung 3 on our side. Rung 3 is the test; the board is not.
A re-pack with nothing new, or a draw that happens to score better, does
not go up. Never more than 5 uploads in a day, and keep one spare for a fix.

`tools/submit` does the mechanics (`kit/README.md`, "Submissions"); you decide
what goes in.

0. **The first upload ever** is the organizers' sample submission, by
   itself (`PLAN.md` §5, Phase 0): `tools/submit pack --sample`. It proves
   the upload and the scoring and should score 1.0.
1. **Assemble:** `tools/submit pack --best` takes the best circuit per task
   from the ledger, which from a lane's first day is at least its
   generator's copy of the licensed public best. A task whose lane has not
   reached parity yet gets the organizers' baseline. Read what it picked.
   Every file in the zip is the output of a generator of ours on main, and
   every public file behind it has its `credits/` entry with an open
   license and a **Use** line naming the generator: check both before the
   gate.
2. **The gate:** `tools/submit gate <id>`, in the background. It runs rung 3
   on the packed bytes (the official verifiers on Kaggle's `.so`, 3 salts,
   8 for dqi) and says GO when everything passes and the modeled score (the
   geometric mean) beats our best board score. A dqi lane's request for
   rung 3 on its candidate is served by this run when the candidate is the
   one packed. With `--reuse` an invsqrt or dqi member whose exact bytes
   already passed rung 3 in the ledger is not run again: use it when the
   member is unchanged since an earlier gate or is a public base the
   ledger already measured. A new DQI candidate always runs (8 salts): its
   official run holds 16 GB, most of the queue, for about half an hour, so
   start it when the lanes' queue is quiet, and never wait it out behind a
   long job that holds the memory.
3. **Submit:** `tools/submit upload <id>`. It refuses anything but a GO and
   keeps the day's budget.
4. **The score:** `tools/submit status` about 45 minutes later. Put the
   board score in the report, and tell each lane whose circuit went up.

Jake picks the two final submissions. Never select finals yourself.

## The report

Every morning, and on `/vqcc-phase2 report`: a short entry in `PLAN.md`'s
Status, "Phase 2, <date>":
- Per task: our best (cost, ratio to the reference), the public best today
  and its license, what moved ours and which lane, and the level-table
  summary: how much of the circuit is still the base, how much transplanted
  and from whom, how much ours.
- Lanes running (with model and effort), added and retired, and why.
- The machines: queue waits, what the Dell ran.
- Submissions and their board scores.
- **For Jake:** the decisions that are his, each with a recommendation.

Numbers come with commit ids or ledger ids.

## Never

- Stop a systemd scope you haven't looked at. A `tmux-spawn-*` scope is a
  whole session window, maybe your own: on Dec 3 at 11:17 the integrator
  stopped the scope of a DQI verifier it had started from its own shell,
  which was its own window, and Phase 2 ran without an integrator for
  two hours (no restarts, no answers to two DRY lanes). Stop a job by
  `kill` on its own process group, or through `./q`.
- Work a task's circuit yourself; integration fixes are the exception.
- Run a session headless.
- Publish anything, or add a network remote.
- Submit a file that is not a generator's output on main, or that stands on
  a public file without an open license and a `credits/` entry.
- Restart a lane in a loop without reading why it died.
