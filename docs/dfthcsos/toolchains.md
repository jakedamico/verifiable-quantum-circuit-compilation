# B3 dfthcsos: the two public loader toolchains, mapped

Dec 3 2026, `dfthcsos2` lane. Read as text by a subagent of this lane (nothing was executed); the
file:line pointers are its, spot-checked by it, not re-read line by line by me. `TB/` =
`data/public/_src/dataset/danishlynxthembones/vqcc-thembones-milestone-generators/….zip.d/`, `tools/` =
`TB/chem/tools/`, `core` = `tools/chem_loaders_core.py`, `c4` = `tools/chem_ld2_c4.py`; `AC/` =
`data/public/_src/github/any-context/kaggle-google-quantum-ai/`, `GC/` = `AC/src/gen_chem/`. Both are
Apache-2.0 (`credits/dfthcsos/src-thembones-generators.md`, `src-any-context.md`). Their words for
things differ from ours: ThemBones' **carrier** is our wire (CX bit 5 → bit 6); its **wire** is a
word qubit, or a planted bit-0 relation.

## 1. ThemBones: the formulation (the same cover problem as `lane-dfthcsos2.md`, "Design notes")

- Always 4|7: a = 16h + l, 77 blocks. **Complete caches**: low = 4 address bits + 5 carriers + 6 ANDs
  (the five carriers are the monomials l0l1, l0l2, l1l2, l0l3, l1l3, chosen by the table's gauge,
  `tools/r53_chem_gauge_car.py:4`; without carriers 11 ANDs); high = all 69 monomials of the 7 high
  bits below 77 (`core:230,1169-1175`), or 68 with the "C-4" closure (§3). Infra 74 Toffolis, nothing
  recomputed, 120 to 121 qubits.
- **Mixed tensor**: for each output bit the ANF of its delta; `T[q, M−1]` = 15-bit mask, the
  coefficient of x^M(h)·f_t(l) (`core:238-247`). Pure-low and pure-high parts are CX corrections.
  Gaussian elimination over the outputs gives basis outputs and a mask per word qubit (`core:248-277`).
- **Product** `[y1, A1, y2, A2, s]`: controls L(y1)+H(A2) and L(y2)+H(A1), fan-out s; mixed part
  A1⊗y1 + A2⊗y2 on every basis output in s (`core:9-10,456-467,1213`). A **feature** is (y, s); a
  product is two features with one s: a plane Y⊗s. Once the features are fixed and independent, every
  high vector comes from one linear solve (`core:609-618`). **So: the fewest planes whose span holds
  the row space W of the 76 × (15·outputs) matrix.**
- **Exact price** for a relation space Φ ⊂ W⊥ of dimension c on N cells: products = (N − c) − ν, ν the
  linear matroid parity of the planes inside the fan-out kernels, computed as a Lovász rank over
  GF(2^20) (`tools/chem_ld2_e19grp.py:215-249`).

## 2. ThemBones: the engines

- **Group engine** (`Decomp.solve_group`, `core:518-639`; every relation-carrying loader): outputs in
  groups of b ≈ 6. In a group, N = a·b cells (a = live low coordinates, 15), W = row space (dim ≤ 76),
  W⊥ = its relations. Choose Φ ⊂ W⊥ of dimension e = min(|W⊥|, a − 2) as random combinations; for each
  of the 2^b − 1 fan-outs s fold Φ onto s and take the kernel Y(s) (with e = a − 2 every fan-out keeps
  a plane); greedily take independent feature pairs per fan-out until the span holds W, then singles
  (`_select`, `core:641-702`). **Law: products = ⌈max(dim W, N − e)/2⌉**: 39 for a 6-group
  (N 90, e 13), 43 for a 7-group after one column kill.
- **Sharing between groups** (all per-output linear systems, exact): re-fan an earlier product into a
  later output (one CX) to **kill a column** (76 equations per output, `core:469-516`), **kill a row**
  (`core:490-500`), with the kills placed by a fixed plan per output count (`PLANS_BY_N`,
  `tools/chem_ld2_e17kill.py:111-124`: 23 outputs 149 products, 24: 153, 25: 157); **column ties**
  (`tools/r59_chem_groups_tie.py:95-125`); pool-free 38s by a search over all hyperplanes of W⊥
  (`tools/chem_c4_hyp.py:22-52`); annealed relation spaces priced by parity (43 → 42,
  `tools/chem_ld2_e19grp.py:350-434`); kernel rank drops (`tools/chem_c4_drop.py:87-314`).
- **Block engine** (`core:731-1072`, `tools/chem_own_engine.py`): the 15 low coordinates in five blocks
  of three, a relation space per block, pairing across blocks by matroid parity. Stage A of the
  30-output loaders.
- **Dead cells as unknowns**: toggling a bit of a dead word adds a rank-1 term to that output's tensor;
  solved with the kills (`tools/r63_chem_wired_dc.py:144-317`, `tools/chem_c4_dead.py:291-627`).
- **Cubic block**: P0 = (A1+y2)(A2+y1) on a spare qubit, P1 = (A+y)(B+z+P0) to the fan-out: rank 6 from
  two Toffolis (`tools/chem_c4_cubic.py:182-427`).
- **30-output loaders**: block engine on 13 low points (149), then 8 helper ANDs and 20 point products:
  251 (`tools/r66_chem_plan244_mask3.py`, `…emit3.py`).

Costs by stage (infra 74): 25 outputs 235 → 227; 24 outputs 225 → 221; 23 outputs 220 → 217 (216
targeted); 30 outputs 251 / 250; k0 263. Shipped: **3,468 a pass** on their (9,127,46) table
(`TB/chem/record/asm_c4_t11r10ag2caa_parts.txt`). A lower bound for a whole loader: not found there.

## 3. ThemBones: the rest

- **68-AND cache ("C-4")**: a block set V (even, index XOR 0, block 76 in V) on which every delta bit
  has one V-sum for all 16 low points; then controls and corrections live in the 76-dimensional
  {f : Σ_V f = 0} and one high AND is saved (`c4:3-8,55-112,688-766`). Credited by them to Syed Asad Ali.
- **Emission** (`emit_c4`, `c4:770-990`): what `plan.h` describes: forms in place on pivots, CCX onto
  the first target with CX fan-out, corrections by solving each output's residue in the span of the
  cache, erasure reversed with rebuilt forms and one CZ.
- **Relations in the table**: an output whose delta is f(l) ⊕ g(h) has no mixed part and costs no
  product. Format `k | j:b j:b … | target` (`tools/chem_rk7_rel.py:3-8`); their table carries 50 bit-0
  and 13 bit-1 relations on 10 loaders (30 → 25 → 24 or 23 outputs), planted while rounding the
  factorization: rows of a group placed on addresses by an assignment (`tools/chem_rk7_relplace.py:
  161-282`), block constants fitted per block (`tools/r65_chem_all15_relg.py:156-216`). Worth 22 to 23
  Toffolis a pass per relation-carrying loader, about 4 per bit-1 relation; price +0.0256 in λ_eff for
  the tenth such loader.
- **Dead words**: 2,400 of 91,425 in their table; 661 rewritten by the loader stage, bits 2 to 4 mostly.

## 4. any-context

- **Its own 4|7 compiler** (`GC/loader_compile.py`): full caches, random relations, greedy pairing, no
  matroid parity: 3,709 a pass on the chain, 3,701 address-only.
- **Its 3|8 engine** (`GC/engine38.py`, `GC/retime38.py:500-581`): 4 low ANDs and a sliding window of
  at most 78 high caches; pieces c⊗⟨y1, y2⟩ found exactly over all 2,667 low 2-spaces; one-AND coset
  creation and Toffoli-free release of a cache qubit; "subspace Belady" eviction; an exact cut search
  (`GC/csrc/cutsearch2.c`). 226 to 227 for relation-carrying slots, 249 for 30 outputs, all
  address-only. Its stated floor: 226 = 4 + 144 + 78.
- **Address-only ("compliant") loaders**: no word bit is ever a control, with a static proof
  (`GC/xor_family.py:49-89`). Wires off costs 11 low ANDs instead of 6. Families at +2.03% to +3.36%
  against the wire family they compare with.
- Its notes on others: maoxin 3,357 a pass (30-output loaders at 240 through a 3|8 window of 81;
  relation-carrying ones at 217 with "dense mixed caches"); goodpjw 3,304 "by dead-word planting".
- Not in ThemBones: the 3|8 window engine, quadratic-form releases, the output layer re-solved over
  every AND. Lacking there by its own words: exact parity pairing, a MinRank-type bilinear solver.

## 5. What to port, by credited Toffolis

1. Planted relations (table side: session 1 and this lane together): −22 to −23 a pass per loader.
2. Wires as free low-cache qubits: 11 → 6 low ANDs.
3. The group law and its exact parity price; kills between groups: 45 → 39 → 36 to 38 per 6 outputs.
4. The 3|8 sliding window for loaders without relations: 251 → 240 (maoxin), 249 address-only.
5. Dead-word bits as unknowns: −2 to −3 a loader.
6. The 68-AND cache: −1. The cubic block: part of 220 → 217.

Where Flouro's loaders (199 to 205 and 240 to 245) stand against this: his 3|8 loaders are at
maoxin's level; his 4|7 loaders are 12 to 18 under ThemBones' with a cache of 50 instead of 74 and 29
to 32 mixed cache products, which neither toolchain has (`loaders.md` §1).
