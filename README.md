# Verifiable Quantum Circuit Compilation: preliminary research

This repo is preliminary research for Google Quantum AI's
[Verifiable Quantum Circuit Compilation](https://www.kaggle.com/competitions/google-verifiable-quantum-circuit-compilation)
competition on Kaggle (Nov 2026 to Jan 2027). It also holds the beginnings of an agent harness
for working the competition with parallel Claude Code sessions. I got as far as an entry level with
the best public circuits and a map of where the remaining gains were not. I didn't take it deeper
because my usage was needed for other projects, and the work stopped on Dec 4 2026.

**Result:** 33.62341 on the public leaderboard on Dec 3 2026, 169th of 4,154 teams (the top two
were at 35.27 and 35.03). That entry was the best licensed public circuit for each task, re-emitted
from our own generators, not a new design.

## The competition

Each of three circuits is written in kickmix (the circuit format and simulator that ships in
Qualtran) and priced against the organizers' reference. The leaderboard takes the geometric mean of
reference cost / our cost over the three tasks.

| Task | The circuit | Cost (lower is better) | Our entry vs the reference |
|---|---|---|---|
| `invsqrt` | applies a phase of 2π/√x to a 22-bit input, correct for every input | qubits × (Toffolis + T/4) | ×34.5 |
| `dqi` | a Reed-Solomon syndrome decoder over GF(2¹²), up to 35 errors | failure factor × qubits² × Toffolis | ×79.8 |
| `dfthcsos` | a DF-THC factorization of a chemistry Hamiltonian, plus the circuits that load its angles | λ_eff × Toffolis × qubits | ×13.7 |

## What got built

- **An instruction-level kit** (`kit/`, manual in `kit/README.md`). Its core is a C++ verifier on
  kickmix's own simulator that matches the official scores to the last digit and runs about 7×
  faster end to end: all 200 million invsqrt shots take 11 s, against the official verifier's 78 s.
  Around it are a cost model, a profiler (Toffolis per region, live qubits at each instruction), a
  tracer that names the first instruction where a run goes wrong, and a circuit diff.
  `tests/kit_test.py` checks the kit against the official numbers.
- **Generators** (`gen/<task>/`). Each circuit is a C++ program on kickmix's builder, one call per
  instruction, and an emitted circuit is never edited by hand. The generators reproduce the
  reference circuits and the licensed public ones byte for byte, and every change starts from
  that base.
- **A verification ladder** (`./ev`). A circuit passes lint, then our verifier, then the official
  verifier with Kaggle's own `kickmix.so` on several salts, and only then goes to the board. Each
  run records its hypothesis and predicted cost in `experiments.jsonl` before it starts, and the
  result after.
- **The agent harness** (only a start). Claude Code sessions ("lanes") work in parallel, one or
  more per task, each in its own git worktree and tmux window (`scripts/session/`). They share a
  CPU queue (`./q`) and a runner that offloads jobs to a second machine (`tools/dell`), and they
  land work on `main` by fast-forward. `CLAUDE.md` holds the rules they worked under.
  `.claude/skills/` holds the integrator's procedure (`vqcc-phase2`) and the lane loop
  (`vqcc-lane`). The loop takes each region of a circuit down a ladder: a new algorithm, then the
  library subroutine, then a version specialized to our sizes, then one fused across calls, then a
  solver's proof that it is minimal.
- **Research** (`docs/<task>/`): the public field measured file by file, the briefs the lanes
  worked from, and their notes. `PLAN.md` is the plan of record, with a dated status log at the
  top.

## What the research found

- **dqi:** none of the redesigns we priced beat the best public decoder, so our entry sits at that
  design's floor. Those redesigns included cheaper GF(2¹²) multipliers, a cheaper return trip, other
  widths, blocked decoding and the other public lines. The leaders probably run a different
  decoder, and we found none in the literature (`docs/dqi/research-decoders-2026.md`).
- **invsqrt:** nothing beat the 36-qubit public family. Designs outside it priced 6% to 95% worse
  (`docs/invsqrt/rebuild-no-brief.md`).
- **dfthcsos:** our own loader compiler emitted proved loaders, but at 221 Toffolis against the best
  public loaders' 199 to 205. The one gain we priced, planting relations in the table while
  rounding it, needed more relations than the accuracy limit allowed (`docs/dfthcsos/`).

On Dec 3 and 4, up to seven lanes ran at once. By the morning of Dec 4, every brief had run to its
stopping point, and no task had a priced path to a gain.

## Building

You need Linux (here, Ubuntu under WSL) with clang, CMake, Ninja and uv. `scripts/build.sh clang`
fetches kickmix at the pinned commit into `vendor/`, then builds kickmix, the kit and the generators
into `build/clang-release/`. The competition data (the official verifiers, Kaggle's `kickmix.so`,
the sample submission) goes in `data/`. It comes from the competition's Data tab and is not
redistributed here. `scripts/setup/` shows how the machine was provisioned.

## Credits and license

Apache-2.0. `credits/` lists every public circuit, generator and notebook this work builds on or
measures against, with its author, source, SHA-256 and license. Files without a license were
studied, never copied.
