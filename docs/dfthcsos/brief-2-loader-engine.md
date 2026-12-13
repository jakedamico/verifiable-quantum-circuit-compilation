# Phase 2 brief, dfthcsos session 2: the loader engine

You are a **Phase 2 lane** of Jake's entry in Google Quantum AI – Verifiable Quantum Circuit Compilation:
task dfthcsos (B3), role `dfthcsos2`, worktree `~/code/vqcc-dfthcsos2` (the kit owner makes it with
`scripts/session/worktree.sh dfthcsos2`). Follow the `vqcc-lane` skill. Read CLAUDE.md, PLAN.md and
`kit/README.md` first, then `docs/dfthcsos/public.md` §5.3 and §6 (the public loaders taken apart) and
`docs/dfthcsos/headroom.md` §1.2, §2.4 and §3.2. You run unattended; decide, write the decision down,
carry on.

## The family and why

A dfthcsos submission is a factorization plus K circuits ANGLE_k that XOR batch k ⊕ batch k−1 of each
address's angle words into J word registers. The loaders are half of T_tot in the public best (6,450 of
12,872). Session 1 (`dfthcsos`, `docs/dfthcsos/brief-1-small-groups.md`) is redesigning the table, which
is where the large gain is priced (−10% to −20%). **Its tables are worth nothing without loaders of the
public kind**: kickmix's own lookup costs A − 2 Toffolis per loader, 18,255 a pass on a 1,219-row table
against the public 3,225, which would make any new table 3.3× worse than the public best. The public
loader code is not published; the best loaders exist as netlists only. So you build the engine.

You own the **circuits**: every `gen/dfthcsos/*.cc` that emits a loader, the plan compiler behind it, the
batch size J, and the word freedoms that do not change a vector (wires, dead words, gauge).

## Hypothesis and predicted cost

1. A C++ generator on kickmix's builder that emits a loader from a product plan can re-emit the public
   best's 15 loaders exactly. Predicted cost: Aaron Flouro's own submission, **244,318,102.78**, to the
   cent (T 12,872, Q 405).
2. A plan compiler of our own reaches the public count on the public table within 5% (3,225 to 3,390
   Toffolis a pass; cost 244.3M to 250.6M), and compiles a table it has never seen.
3. **Wider batches pay**: the same vectors in batches of J = 7 (11 loaders, 49 register qubits, 68 scratch)
   cost about 2,773 Toffolis a pass: T 11,968, Q 419, **235.01M**, 3.8% under the public best. Range
   230.8M to no gain; break-even is 3,010 a pass. Nobody public has tried J above 5 at 7 bits.

Do not expect much from polishing a fixed table: a counting argument puts the floor at 168 Toffolis per
loader for a table of this size, the public is at 215, and the field takes about one Toffoli a day
(headroom.md §2.4). The value of this lane is that it exists, then J, then co-design with session 1.

## Starting point

- **The loaders**: `data/public/dfthcsos/a6f864cf6dea/angle_k_0..14.kmb`, Aaron Flouro's team, Apache-2.0
  by their own NOTICE (`credits/dfthcsos/a6f864cf6dea.md`, `src-flouro-bundle.md`). Byte-identical to the
  loaders of the measured public best. Use this directory, not `7961b0d6d9ae` (headroom.md §5).
- **What they do** (`public.md` §5.3, measured): 128 qubits each: 11 selection, 5 × 7 word, 82 scratch, one
  classical bit. Five CX "wires" first (bit 5 → bit 6 of each word: on the chain that XOR is a fixed
  address function, so each loader has 30 free output bits). A cache of address products into scratch (82
  in the ten loaders that split the address 4|7; 144–147 pushed through the same 82 qubits in the five
  that split 3|8). Output products of two mixed linear forms, built in place on the selection qubits by
  CX and undone after, landing on a word qubit and spread by CX. Every cache qubit erased by HMR with Z/CZ
  fix-ups. No conditional Toffoli. 3,225 CCX, 537,422 CX, 1,543 HMR in all.
- **The anatomy tool**, `docs/dfthcsos/tools/loader_anatomy.py`: runs a loader as text on all addresses
  at once from the chain value and says, per Toffoli, what its controls and target are as functions of the
  address. It is the prototype of your plan extractor. `vqk profile` on a loader k > 0 starts from z = 0,
  which the verifier never does; use the anatomy tool or ask for the chain-aware profile (headroom.md §6).
- **To read, not to run**: the ThemBones chemistry tools (Apache-2.0, `data/public/_src/dataset/
  danishlynxthembones/vqcc-thembones-milestone-generators/…zip.d/chem/`: loader engines, relation and
  matroid-parity search, dead-word emitters, their (9,127,46) table and loader `.kmx`) and any-context's
  `src/gen_chem` (Apache-2.0, `data/public/_src/github/any-context/kaggle-google-quantum-ai/`). Anything
  you port gets a `credits/dfthcsos/` entry with author, URL and SHA-256.
- **The rule**: a public netlist we build on is first rebuilt as our own generator that emits it exactly;
  no emitted `.kmb` is ever edited (CLAUDE.md). The plan search is a solver you run; the generator is the
  source.

## Milestones

Each ends in a ladder run with its prediction.

1. **One loader, exactly** (day 1). The plan of loader 2 (4|7, 205 Toffolis: the simple kind, 82 cache
   products computed once and measured out once) read out of the netlist; `gen/dfthcsos/bilinear.cc` emits
   it from the plan. `./ev run dfthcsos <Flouro's family with loader 2 replaced> --rung 2
   -p 244318102.78`: same words, T_tot 12,872. Instruction-for-instruction equality with the public file
   is the target; if the order of commuting CX differs, equal words, counts and a clean trace decide.
2. **All 15, exactly** (days 2–3), the five 3|8 loaders with their recomputed cache included. Rung 3,
   predicted 244,318,102.78. This is our first dfthcsos entry in `./ev best` (13.7346× the reference),
   with a generator behind every instruction.
3. **The compiler** (days 4–10). From a table alone (words, J, the wire choice) to plans: the split per
   loader, the cache, the output products as a bilinear decomposition over GF(2), relations, pairing.
   Test on Flouro's words: rung 2, predicted at most 3,390 a pass (cost at most 250.6M), aiming at 3,225.
   Then on a table it was not tuned for, the ThemBones (9,127,46) table (public 3,304 a pass on it):
   predicted at most 3,470.
4. **J = 7 and J = 6 on Flouro's vectors** (2 days after 3). Re-batch the same 75 words, re-choose the
   wires, compile. Rung 3 for whichever wins. Predicted J = 7: 2,773 a pass, 235.01M. With 68 scratch
   qubits the 4|7 cache (82) does not fit: use a 5|6 split or recompute, and say which.
5. **Session 1's tables** as they come: compile, return the Toffolis per word column and the relations
   that would have helped. Rung 3 on the first one that beats our best; that is the integrator's candidate.
6. **Then polish on whatever table is ours**: exact pairing (linear matroid parity), SAT or exact
   synthesis on output blocks, every rewrite proved equivalent. Per the descent ladder of the skill.

## Kill criteria

- If milestone 2 is not done in 5 session-days, stop and write down which instructions resist a plan: the
  engine model is wrong somewhere, and that is worth a note to Jake before more time goes in.
- If the compiler is still above 3,480 a pass on Flouro's table after 10 session-days (8% over the
  public), port the ThemBones plan search as it stands (licensed, credited) instead of your own, and go on
  from there.
- J: above 3,010 a pass at J = 7 and above 3,115 at J = 6 means no gain; record it and return to J = 5.
- If session 1 reports that no new shape passes (its kill test, about day 5), your lane becomes the main
  one: J, then the information diet with session 1 (headroom.md §3.5), then polish.

## Risks to design for

- **Rare-branch phase errors.** The verifier samples 64 measurement records per address; a fix-up that is
  wrong on a rare record passes locally and can fail on the private salt. Until the kit has an all-outcome
  check (headroom.md §6, request 1) keep the engine to patterns whose fix-up is determined by construction
  (an AND erased while both its inputs are live: HMR, then CZ on the inputs if the outcome is 1), and run
  rung 2 on at least 10 salts for any new pattern.
- **Wires.** They are right only for the values the verifier feeds (PLAN.md §6). Jake's call is to use
  them. Keep the wire choice a parameter of the plan so a compliant variant can be emitted later.
- **Words you may change.** Dead words (under a parent amplitude of exactly zero: 2,329 in the public
  table) and the gauge bit behind the wires. Check after any such change that the table decodes to the
  same vectors (`docs/dfthcsos/tools/dfthc_ref.py`, `decode`), and that rung 1's metrics are unchanged.

## Out of scope (session 1 owns it)

The factorization: shape, word width, tree, the vectors and the weights. You never change a word that
changes a vector. Do not edit `kit/`, `tools/`, `ev`, `q`: ask the kit owner.

## What to land and when

- `gen/dfthcsos/bilinear.cc` and the plans (as data files the generator reads, under `gen/dfthcsos/plans/`)
  at milestones 1 and 2; the plan extractor and compiler under `docs/dfthcsos/tools/` or `gen/dfthcsos/`;
  `docs/dfthcsos/loaders.md`, one row per family compiled (table, J, split per loader, cache and output
  products, Toffolis a pass, ledger id), updated daily.
- `credits/dfthcsos/` for everything built on.
- Land on `main` at every milestone and at least daily (`git rebase main`, `git -C ~/code/vqcc merge
  --ff-only dfthcsos2`, `git -C ~/code/vqcc push mirror main`). Heavy runs through `./q`; nothing leaves
  this machine.
