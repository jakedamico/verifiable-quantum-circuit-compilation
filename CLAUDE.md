# vqcc — CLAUDE.md

Jake's entry in Google Quantum AI – Verifiable Quantum Circuit Compilation
(Kaggle). Work stopped on Dec 4 2026 and the repo is public (README.md).
**[PLAN.md](PLAN.md)** is the plan of record: the rules, the field,
the stack, the verification ladder, the phases. Read it before working here.
This is its own project; nothing of it goes under war-room.

## Where things are

- **The working copy is here, inside WSL**: `~/code/vqcc` in the
  `Ubuntu-26.04` distro (user `jake`, passwordless sudo). Work and build here,
  never on `/mnt/c`. From Phase 1, `~/code/vqcc` is the clean integration
  checkout on `main` and every agent works in its own worktree,
  `~/code/vqcc-<role>` (PLAN.md §5, "Who does what").
- `Documents\code\vqcc` on the Windows side is a mirror, the
  `mirror` remote. `git push mirror main` after committing updates it; never
  edit it directly.
- `scripts/build.sh [gcc|clang] [Release|Debug]` fetches kickmix at the pinned
  commit into `vendor/` and builds everything into `build/<compiler>-<type>/`:
  the kickmix library, its command-line tool, our tools, and the Python
  extension (`py/`). `scripts/setup/` is how this distro was provisioned.
- **The kit** is `kit/`; `kit/README.md` is its manual. It builds
  `build/clang-release/vqk` (`verify`, `cost`, `profile`, `trace`) and the
  generator harness `kit/gen.h`. Generators are `gen/<task>/<name>.cc` and
  build as `gen_<task>_<name>`; `gen/invsqrt/reference.cc` is the worked
  example. `.venv/bin/python tests/kit_test.py` (36 s) holds the kit to the
  official numbers; run it after any change under `kit/`.
- **`./ev run <task> <path> -H "hypothesis" -p <predicted cost>`** is the
  evaluator: it climbs the ladder, prints one JSON document and writes the
  run to the ledger, `experiments.jsonl` in the main checkout (`./ev log`,
  `./ev best`). Run files go to `runs/<task>/<id>/`.
- **`./q -- <command>`** is the shared CPU queue: a heavy run waits there for
  its turn (`-n` threads, `-m` GB; `./q status`). A job gets half the machine
  unless it asks otherwise, and turns are shared between sessions, so keep
  each job short: one circuit, not a batch. A fit or a search of many
  minutes goes in with `--long` (low priority, beside the short jobs), and a
  job that uses the graphics card with `--gpu` (one at a time). `./ev run`
  queues itself at rung 2 and above. `./q lab on` while a Lab day runs.
- **Sessions**: `scripts/session/worktree.sh <role>` makes a worktree,
  `launch.sh <role> <brief.md>` starts its session in a tmux window on the
  model and effort of the session that launches it (Jake, Dec 3),
  `status.sh` says what each is doing; window logs are in `runs/<role>/` of
  the main checkout. `tools/kfetch` is the shared download cache for public
  Kaggle material (`data/public/_src/`), and `tools/pubnew` lists what is
  new in the public circuit sets. `kit/README.md` has the details.
- `data/` holds the competition download (verifiers, Kaggle's `kickmix.so`,
  the sample submission); `vendor/`, `build/`, `.venv/`, `data/` and `runs/`
  are git-ignored.
- pybind11 stays at 2.12.0, kickmix's own pin. With 3.1.0 the extension
  builds and then segfaults in kickmix's test suite.

## Rules

- **Stay in your role** (Jake, Dec 2; PLAN.md §5, "Who does what"). One
  agent per task: invsqrt, dqi, dfthcsos. `kit/`, the build files, `tools/`,
  the ledger and the session runner belong to the kit owner; ask it for a
  change (a new file of your own under `kit/` is fine). Submissions belong
  to the integrator. Keep your files in `gen/<task>/`, `docs/<task>/`,
  `runs/<task>/`, and send heavy runs through the shared CPU queue.
- **The repo is public; nothing else leaves Jake's machines** (Jake, Dec 13:
  "it can be public", after work stopped on Dec 4). GitHub holds a snapshot
  of `main`'s tree (see Git). Circuits, `runs/` and `data/` stay on this PC
  and the Dell: private sharing outside the team breaks the competition
  rules until 2027-01-20 23:59 UTC, and the Competition Data may not be
  redistributed at all. Anything new for GitHub is scrubbed of machine
  details (addresses, hostnames, Windows paths) first.
- **Licensed public work is our starting point** (Jake, Dec 2: "we can
  use stuff as our starting point if it has a license for use definitely";
  Dec 3: "If the license is open we can use it", and the plan for Phase 2:
  "keep poking at public ones as a start/combining things from multiple
  files/making improvements to existing ones").
  A public generator, circuit, factorization or dataset whose license allows
  use and our Apache-2.0 release (Apache-2.0, which Kaggle gives public
  notebooks; MIT, BSD, CC0, CC-BY) may be built on and submitted, credited
  in `credits/`. Without a license (a GitHub repo with no LICENSE file is
  all rights reserved) it stays reference material: study it, measure
  against it, don't copy it. Any other license (GPL, CC-BY-SA, NC): ask
  Jake. The generator rule still holds: a public netlist we build on is
  first rebuilt as our own generator that emits it exactly (the `vqcc-lane`
  skill, "The base": the public file is the generator's input by SHA-256,
  and every change is generator code). The pipeline test is the organizers'
  sample submission (score 1.0).
- **Author at the lowest level** (Jake, Dec 2: "i want to be at the lowest
  possible level essentially assuming nearly infinite dev velocity"; PLAN.md
  §3). Circuits are written as C++ generators on kickmix's C++ builder, one
  call per instruction: every qubit index, AND, measurement and condition
  chosen explicitly (the builder's downgrading, broadcasting and allocation
  are bookkeeping). kickmix's subroutine library is the default (Jake, Dec
  2); a piece is replaced when a profile or a solver shows we beat it, and
  the replacement is written instruction by instruction, starting from the
  library's own source. No compiler or construction language sits between
  the agent and the instructions. Algorithms still change, written at the
  gate level. Solvers (exact synthesis, SAT superoptimization, SAT
  equivalence, ILP) are tools agents run on their own instructions. The
  generator is the source: never edit an emitted `.kmb`. Try many algorithm
  families; agent time is cheap, a narrow search is not. And keep pressing
  down (Jake, Dec 2: "make sure we continue to optimize and keep pressing
  down to the lowest level possible for improvements"): every region of a
  circuit is pushed down the descent ladder in the `vqcc-lane` skill until a
  solver proves it minimal or a floor stops it.
- **The stack is fixed (PLAN.md §3); no shortcuts.** Every circuit is checked
  on the instructions themselves by our own C++ verifier (every invsqrt
  input; tens of millions of DQI patterns) and debugged with the tracer and
  profiler; Python is glue only. Do not fall back to the pip kickmix build,
  a second emitter, fuzz-only acceptance or hand-edited public files because
  they are quicker to start. Improving a licensed public circuit through
  our own generator, each replaced range proven, is the Phase 2 plan (Jake,
  Dec 3), not a shortcut.
- **Measure, don't assume.** A speed or cost claim goes in the plan only with
  the run that produced it (`bench/` is the pattern). The first stack table
  claimed a 512-wide simulator from compiler flags alone; it was wrong.
- **The ladder decides (PLAN.md §4).** Write the hypothesis and the predicted
  cost to `experiments.jsonl` before every run, and the result after
  (`./ev run` does both and will not run without them). Rung 3
  (the official verifier with Kaggle's own `kickmix.so`, full shots, ≥ 3
  salts) is the only local number that counts; the board is the truth.
- **Submissions** go through the promote gate only (rung 3 passed, modeled
  score above our best board score), at most 5 a day. Jake picks the two
  final submissions.
- **Credit public work.** Any public file or idea we build on gets its
  author, source URL and SHA-256 in `credits/` (Apache-2.0 NOTICE); the
  winners' release needs it.
- **Secrets**: the Kaggle token lives in `~/.kaggle/access_token`; never print
  it, never commit it.

## Phase 2 skills

- `/vqcc-phase2` (`.claude/skills/vqcc-phase2/`) is how the kit owner and
  integrator runs Phase 2: launching, watching and scaling lanes, the inbox
  (`runs/inbox.md`), the Dell offload, the daily submission and the report.
  Only Jake starts it.
- `vqcc-lane` (`.claude/skills/vqcc-lane/`) is how every lane session works:
  the improve loop, the descent ladder, the inbox, landing.

## Git

Commit your own finished work without asking, files staged by name. In
Phase 0 that is on `main` in `~/code/vqcc`, then `git push mirror main`. From
Phase 1, commit on your worktree's branch and land it with
`scripts/session/land.sh` from the worktree: `git rebase main`, `git -C
~/code/vqcc merge --ff-only <role>` and `git -C ~/code/vqcc push mirror main`,
under one lock for every lane. The repo's local identity is the GitHub
noreply address. The public repo,
https://github.com/jakedamico/verifiable-quantum-circuit-compilation, is one
snapshot commit of `main`'s tree, not this history (older commits carry
the Dell's address); refresh it with a new snapshot commit on top of the
public one, pushed from Windows, where `gh` is signed in.
