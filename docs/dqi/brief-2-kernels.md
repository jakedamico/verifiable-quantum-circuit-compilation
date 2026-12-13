# Phase 2 brief 2 (role `dqi2`): a four-day probe of the decoder's arithmetic: the kernel questions nobody has closed

You are a Phase 2 lane of Jake's entry in Google Quantum AI – Verifiable Quantum Circuit
Compilation (Kaggle), task B2 dqi: a Reed–Solomon syndrome decoder over GF(2¹²), up to 35
errors, 840 syndrome qubits; cost `R(ε+) × Q² × T` over 102,400 shots (T = executed CCX, CCZ
and CSWAP per shot; one failed shot costs 0.46%). Your worktree is `~/code/vqcc-dqi2`, branch
`dqi2` (`scripts/session/worktree.sh dqi2` makes it). Work by the `vqcc-lane` skill. Read
`CLAUDE.md`, `PLAN.md` sections 2 to 5, `kit/README.md`, then `docs/dqi/headroom.md` (the map
this brief comes from; sections 1.1, 2 and 3.2 are yours) and `docs/dqi/public.md`. The first
session, role `dqi`, works `docs/dqi/brief-1-exact900.md` at the same time: it holds the
public best as a generator and substitutes what you find. The split is in "Out of scope".

**This lane is a probe with a kill date.** The likely outcome is a proved "no", in four
days, and that is worth having. Do not stretch it.

## The family, and why it was chosen

Family K of headroom.md. The decoder every competitive team uses is field arithmetic: 86% of
the public best's 316,112 Toffolis are products, inverses and divisions over K = GF(2¹²) and
L = GF(2²⁴). The architecture around them is at its floor (headroom.md 2.1), so the price of
the arithmetic is the only lever that could move this task by more than 3%:

| Kernel | Public price | Proved floor | Uses | One Toffoli off is worth |
|---|---:|---:|---:|---:|
| product of K (12 × 12 bits) | 42 | 31 | 3,430 in Matt Liston's 889-qubit file (any-context's census); about 3,200 in the public best (estimate) | 3,000 to 3,400 (1.0%) |
| product of L (24 × 24) | 99 | 66 | 486 plain in Liston's file | about 500 |
| two products of L fused (the extract chain step) | 166 in Liston's file, 173 to 192 elsewhere | | 380 in Liston's file | about 400 |
| inverse in K | 58 | | about 200 | 200 |
| norm L → K | 42 | 31 | about 170 | 170 |

Floors: Griesmer on the code a T-product algorithm defines (headroom.md section 2,
`docs/dqi/tools/floors.py`). They hold for products of two forms that mix both operands,
which kickmix prices like any other product: CX the two parities onto two wires, one CCX,
CX back; the erase is HMR with a CZ and Z fix-up.

**Most of this search has been done in public, and found nothing.** A competing team's log,
`data/public/_src/github/any-context/kaggle-google-quantum-ai/notes/EVO_LOG.md` (Apache-2.0;
`credits/dqi/src-any-context-notes.md`), records it. Read it first, all 240 lines. Closed
there (their results; headroom.md 3.2 has the table with run numbers):

- K at 41 by flip-graph walks from the 42: nothing in 1.85e12 flips.
- L below 99: nothing in 5.8e11 flips; 99 is tight for the tower and genus-0 constructions.
- Mixed products on the small fields: GF(8) needs 6, GF(16) needs 9, GF(64) needs 15, so
  every tower route for K is at least 42. (Ours agrees where we ran it: GF(4), GF(8), and one
  GF(4) element times two, by SAT, `docs/dqi/tools/quad_rank.py`.)
- One element times two (shared operand): no discount.
- The fused two-product blocks, the GF(64) inverse, the inverse sub-blocks: at their optimum
  or within 1 in the quadratic model.

**What is open**, and is this lane:

1. **K at 39.** K = GF(4)⁶. If multiplication in GF(4⁶) over GF(4) has bilinear rank 13
   instead of the 14 in use, K costs 13 × 3 = 39. Their note: "bounds 12 ≤ μ_4(6) ≤ 14 known to
   us"; their walks did not find 13. Worth −9k to −10k Toffolis: **+3%**.
2. **K between 31 and 41 by a mixed-product algorithm that follows no tower.** Their
   heuristic was "weak at n ≥ 6". Each Toffoli is 1%.
3. **L at 96**: GF(8)⁸ with 16 products over GF(8) instead of the 16.5 the 99 amounts to.
4. **Circuits where an AND feeds an AND** (not a sum of products of input forms), for the
   fused blocks and the inverses. Nobody public has a tool for it.
5. **Three 2026 papers nobody in this field seems to have read**: arXiv 2603.07280
   ("Automated lower bounds for bilinear complexity over finite fields"), arXiv 2605.12295
   ("Symmetric tensor decompositions over finite fields"), and Lalani's 2026 tensor-rank
   manuscript (cs.toronto.edu/~ali). Found by a web search in Phase 1; titles only.

## Hypothesis and predicted cost

1. One of questions 1 to 3 has a positive answer we can construct: chance **0.15**. Then the
   public best with the kernel substituted is Q 900, **T 304k to 313k, 293.3e9 to 302.0e9
   clean, 80.9× to 83.3×**: K at 41 is −3.2k (313k), K at 39 is −9.6k (306.5k), with L at 96
   on top −2k more.
2. Otherwise (0.85): exact negative answers for 1 and 3 in the bilinear model, a documented
   null for 2, and the lane stops on day 4. Cost unchanged: 305.02e9.

## Starting point

| What | Where | License |
|---|---|---|
| The log of what is closed, with tool names (`flip.c`, `qflip.c`, orbit SAT) | `data/public/_src/github/any-context/kaggle-google-quantum-ai/notes/EVO_LOG.md`; the repository around it (`build/` is not in the clone: check what is) | Apache-2.0 (`credits/dqi/src-any-context-notes.md`) |
| Our SAT model of "T products span the outputs", bilinear or mixed, with a shared-operand mode; validated on GF(4) and GF(8); too weak at GF(16) without symmetry breaking (18 minutes, no answer) | `docs/dqi/tools/quad_rank.py` (needs python-sat: not in the project `.venv` on Dec 3; Phase 1 used `uv venv` + `uv pip install python-sat` in the session scratchpad; kit request 3 of headroom.md) | ours |
| The floors | `docs/dqi/tools/floors.py` | ours |
| The 42 as a table and as a construction (interpolation over GF(4): 14 products of GF(4), 3 Toffolis each) | Gu et al.: `data/public/_src/github/andigu/uncompute/tasks/dqi-reed-solomon/circuits/discovered/gen_constants.py`, `search.c`; the kit: `.../vqcc-thembones-milestone-generators.zip.d/dqi/kit/kv_unfused5/playbook/kit/decoder/exp/arithmetic/field.py` (`mul_xor0`) | Apache-2.0 (`credits/dqi/src-andigu-uncompute.md`, `src-thembones-generators.md`) |
| The 99 (11 evaluations over GF(16) × 9) and the fused kernels | the kit: `exp/mul99/kernels.py`, `exp/jet24/`, `dqi/tools/dqi_build_patch_prefix3.py`, `r81_dqi_fold_dots.py` | Apache-2.0 (same) |
| Tony Li's fused block as tables of mixed products (70 and 84 terms over three 12-bit words) | `data/public/_src/dataset/tonylica/quantum-ai-32-85306-task-generators/quantum-ai-32-85306-task-generators.zip.d/dqi/d16/`, `dqi/arithmetic.py` | Apache-2.0 (`credits/dqi/src-tonylica-generators.md`) |
| kickmix's own multiplier and inverse (63 and 315), the library default | `vendor/qualtran/kickmix/src/kickmix/gen/gen_gf_mul.cc`, `gen_gf_inverse.cc` | Apache-2.0 (Qualtran) |

Field conventions: K = GF(2)[x]/(x¹² + x⁶ + x⁴ + x + 1) (0x1053, the verifier's
`km.GF2Field(12)`); L = K[y]/(y² + y + 2048) in the public line. The basis of each operand
and of the output is free (a change of basis is CX only), so search up to linear equivalence.
Public material is read as text and never run.

## Plan

Each milestone ends in a measurement. A kernel result goes in your lane notes
`docs/dqi/lane-dqi2.md`; the ledger entry comes when `dqi` substitutes a kernel in the full
circuit (predicted cost = 305.02e9 × (316,112 − saving × uses) / 316,112).

**M1 (day 1). Read, then the bench.** Read the any-context log and the three papers of open
question 5. Measure: a one-page table in the lane notes: for each of questions 1 to 4, what is
proved, by whom, in which model. If a paper settles μ_4(6) or gives a GF(2¹²) algorithm below
42, that is the day's result. Then `gen/dqi/kern.cc`: emits one kernel as a standalone circuit
from a formula table (rows of two input masks and an output mask), and a checker that proves a
table by comparing the quadratic form of every output with the target map's. Measure:
`vqk cost` gives 42 and 99 for the public tables and the checker passes both; `vqk trace`
clean.

**M2 (day 2). K at 39, exactly.** The bilinear rank of multiplication in GF(4⁶) over GF(4):
13 or 14. As SAT or exact cover over GF(4) with the symmetries divided out (the Frobenius, the
multiplicative group, the output code: a 13-product algorithm gives a [13, 6, ≥ 6] code over
GF(4), a short list). Jobs of at most an hour through `./q`. Measure: a 13-product table that
the M1 checker proves (then K = 39 and you go to M5), or UNSAT, or "undecided after N
core-hours" with the instance saved so the kit owner's long lane can finish it.

**M3 (day 3). L at 96, and K outside the towers.** (a) μ_8(8) = 16 by the same method.
(b) A local search of our own in the mixed model for K, started from random points and from
the 42, with moves the public walks did not have (their flips kept the bilinear shape; let a
move trade one product for garbage cancelled by another). Measure: best term counts, with
moves and core-hours, so a null is worth something.

**M4 (day 4). ANDs feeding ANDs, on one block.** Take the smallest fused kernel of the public
best that `dqi`'s census names (or the K inverse, 58: 15 + 18 + 25) and ask the question no
public tool asks: is there a circuit with fewer ANDs when an AND may read another AND's
output? As SAT on the block's truth table, for the stand-in over GF(16) first. Measure: the
exact minimum for the stand-in, and whether it is below the sum-of-products minimum.

**M5, only with a win. Delivery.** A kernel that beats its public price lands as
`gen/dqi/kern_<name>.h` (a function that emits it on given wires with given scratch), its
table under `gen/dqi/kernels/`, and its proof. `dqi` substitutes it in the replay of the
public best (its milestone M5) and runs the ladder. Measure: the full-circuit cost at rung 2,
predicted as saving × census count.

## Kill criteria

- **End of day 4, no kernel below its public price: stop.** Write the table of what is now
  proved and what stayed undecided, add `DRY` to the inbox, and ask the integrator for a
  lane on another task (headroom.md section 5, question 3). Do not start a week of walks: the
  public record says they do not pay.
- A kernel that saves Toffolis but adds scratch: keep it only if saving × uses exceeds 702 ×
  the qubits it adds to the circuit's peak.
- Any table the checker cannot prove: discard. No kernel is accepted on random tests.

## Out of scope (the other session owns it)

- The replay of the public best, its region map, the census, the failure analysis, stage
  transplants and every full-circuit run: `dqi` (brief 1). Ask it for counts and for the
  exact instruction shape of a kernel in the netlist; give it kernels.
- The decoder's structure: nodes, schedules, the scan, the selector.
- Re-running what any-context closed. Cite it.
- Submissions: the integrator.

## What to land, and when

- Day 1: the reading table; `gen/dqi/kern.cc` and the checker.
- Days 2 to 4: each exact answer the day it is known, in the lane notes, and a one-line
  correction to headroom.md 3.2 where it settles an open question.
- Any winning kernel the day it is proved, with `credits/dqi/` entries for the public tables
  it starts from.
- The SAT instances and the search program as tools others can run (`gen/dqi/` or a file of
  your own under `kit/`).
