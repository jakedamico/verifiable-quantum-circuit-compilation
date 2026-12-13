# Phase 2 brief 7 (role `dqi5`): a DQI decoder that is not the published line, written for a full rebuild

You are a Phase 2 lane of Jake's entry in Google Quantum AI – Verifiable Quantum Circuit Compilation
(Kaggle), task B2 dqi: a Reed–Solomon syndrome decoder over K = GF(2¹²), (m, n, b, r) = (4095, 70, 12,
2016), up to 35 errors; the 70 syndrome words S0..S69 (840 qubits) are restored, every other qubit ends
at zero, and the phase (−1)^(Σ_j popcount(e_j & E_j)) is applied for the classical record E. Cost
R(ε+) × Q² × T over 102,400 shots. Your worktree is `~/code/vqcc-dqi5`, branch `dqi5`
(`scripts/session/worktree.sh dqi5`). Work by the `vqcc-lane` skill. Read `CLAUDE.md`, `PLAN.md` (Status
first), `kit/README.md`, then, in this order: `docs/dqi/research-decoders-2026.md` (what the literature
offers, Dec 3), `docs/dqi/headroom.md` §1 to §3 (the map), and the handovers at the top of
`docs/dqi/lane-dqi.md`, `lane-dqi2.md`, `lane-dqi3.md`, `lane-dqi4.md`. You run unattended; decide,
write the decision down, carry on.

**Update, Dec 4 05:30 (integrator): directions 1 to 3 were run early by `dqi2` and are DRY**
(`docs/dqi/lane-dqi2.md`, top; `docs/dqi/tools/arch_split.py`). (1) The base is already the immittance
three-term recursion the split algorithms reach; its coefficient polynomials are in K[x], but their values
at the L nodes are generic in L (on 5,000 patterns, 7 to 14 of 33,966 multiplier ratios in K, chance level),
so no K-valued pair product exists; the only K-coefficient three-term recursion is the Hankel route (B1).
(2) Convert's scale factor cannot remove its inversion (the half-degree Bezout does not depend on it), and
kappa's one use, a CRT finish, is in the base already. (3) No failure trade pays (the next pole group saves
about 550 against the 2,000 it must). **Only direction 4 is open, with no candidate**: a lane started on this
brief begins there, and should be given a concrete idea first.

Written Dec 3 by the integrator for Jake's weekend rebuild lanes (Jake: "the leaders likely run an
unpublished decoder"). The top two teams are 4.9% above us on the board's mean; every DQI family on the
map closed today with evidence. **This brief is a bet on a different design, and its first job is to
decide in two days whether the one concrete lead has anything in it.** Do not re-research what is below.

## The number to beat, and the exchange rates

- Our DQI entry is the public best `3fb3bafb43fe`, held by our generator (`gen/dqi/replay.cc`): Q 900,
  316,112 Toffolis a shot, **305.02e9 clean, 80.12×**; it fails 0.68 shots a draw pooled over 10.75
  million shots, so its expected cost is **305.97e9** (79.88×) (`lane-dqi.md`, handover).
- Leading the board from DQI alone takes about **15% off this task** (4.9% on the mean is 15.4% on one
  of three ratios). A 5% gain here is 1.6% on the mean.
- Exchange rates under R·Q²·T at the base (headroom §1): **one qubit = 702 Toffolis; one 12-bit word of
  live storage = 8,400; one failed shot a draw = 1,451**. Failures a draw cost (computed with
  `docs/dqi/tools/floors.py`, the verifier's own formula): 1: +0.43%; 2: +0.81%; 5: +1.79%; 10: +3.13%;
  20: +5.30%. Decoding only up to weight 34 would fail about 2,800 shots a draw: no weight cutoff.
- Kernel prices you may use (proved tables in `gen/dqi/kernels/`, `gen_dqi_kern`): K multiply 42 (optimal
  for the GF(4) construction: μ₄(6) = 14, `lane-dqi2.md`), L = GF(2²⁴) multiply 99, K × L 84, K inverse
  58, L inverse 172 to 222, L division 315 to 375 (an in-place one of ours at 351 with 36 scratch,
  `gen/dqi/kern_div.cc`), zero test of n bits n − 1. Proved floors: K multiply ≥ 34, L ≥ 72, K × L ≥ 54
  bilinear (headroom §2, floors 8 to 10).

## What is closed, and why (do not redo)

- **Every family of the map** (headroom §3.1, §3.3): B1 in-place Berlekamp–Massey (raw syndromes must
  stay: 105 words at the end), B2 blocked / half-GCD (a block's second column: dead by 5.5x on storage;
  also priced on paper by `dqi4` on Dec 3: the best blocked design is 1,154 L-equivalents a direction even
  with free storage, against the base's 1,281 in 75 words, `lane-dqi4.md` "B2 probe"), B3 other node
  fields (K nodes: 41% of shots hit poles; quartic: +11% on Q²), B4 stored convergents, S1 and S2 scans
  (11 a position is the degree bound), W two banks.
- **Dec 3, the base descended** (each with its evidence in the lane notes): the base's own stages
  (synthesis is already under a plain triangle), a cheaper K multiplier (μ₄(6) = 14, exhaustive), the
  shared-operand and pair kernels (the base's sites are one word times many), the return trip (its three
  priced levers are already in the base; the rest is measure-forward, re-create-back), the width (any
  qubit off costs over 2,000 Toffolis: the scan holds 890 independent values), convert's two ends and its
  recursion (the base's double-step Euclid is 21k under the parent kit's converter and cheaper than every
  public convert), Matt Liston's line with our convert (a carried word's remake passes 100k), an in-place
  division (the base shares one inverse between two quotients), guards against failures (+0.036% at best).
- **The public field and the literature**: `docs/dqi/research-decoders-2026.md`. No published decoder
  beats the base; the nearest public circuit for this instance (MIT) is 2x the qubits and 3.4x the
  Toffolis. Every classical alternative (BM, RiBM, Euclid, Welch–Berlekamp, Gröbner, Levinson, Schur,
  superfast) carries a second row of 35 to 140 words. any-context's log reaches the same wall
  (`data/public/_src/github/any-context/kaggle-google-quantum-ai/notes/EVO_LOG.md`, runs 9, 20, 32, 34:
  "the rest needs a structural change ... for which no public source exists"); Konrad found no linear
  slack at the peaks (affine rank 901 of 901, headroom §1.4).

## The directions still open, each priced on paper before anyone builds it

1. **A split Thiele chain with K-valued coefficients** (the lead; research doc, "The two leads", 1).
   Delsarte–Genin and Bistritz–Lev-Ari–Kailath halve Levinson's multiplications for Hermitian Toeplitz
   matrices with three-term recursions whose coefficients are real. Our Loewner matrix
   (v_i + v̄_j)/(α_i + ᾱ_j) is the finite-field analogue of a Hermitian Pick matrix with K as the real
   axis, and its pivots already lie in K. If a split recursion's per-pair coefficient lies in K, each of
   the 595 pairs is a K × L product (84) instead of L × L (99): about −8.9k Toffolis each way, **−5.6%**;
   if the pairs become K × K, about −34k each way, **−21%**. Against it: the present chain's per-pair
   coefficient is a generic element of L.
2. **The classical scale factor in convert.** The scan needs C only up to a classical factor κ(x)
   absorbed by the mask (the continued-fraction determinant P is one; Yu–Loeliger's inverse up to a scale
   factor another). One inversion modulo B is unavoidable; whether some κ makes it cheaper than the
   base's convert (40.4k forward, 42.3k back on the true seams, `lane-dqi3.md`) is priced nowhere.
3. **Failures traded for Toffolis or width.** A design that drops a costly corner (pole handling, the
   extension field, an exact zero test) and accepts failures pays the table above: it must save at least
   1,451 Toffolis a shot per failed shot a draw it adds, and more as failures grow (10 a draw: 9,900).
   Price any candidate by `--rate` on a model before building. The headroom's B3 shows K nodes fail far
   too often; look for corners that fail on under 10⁻⁵ of shots.
4. **Anything else that does not carry a second row**, with the obstruction of headroom §2.1 named and
   answered on paper first (a block's second column in o(m) words, or an in-place step that is not a
   shear). The research doc's "Why nothing beats it" is the test every new idea must pass first.

## The first experiment, the kill date, and what a pass looks like

- **Days 1 and 2: the split chain on the model.** Extend `docs/dqi/tools/cf_model.py` (the architecture
  on field elements, exact at every weight; `base_model.py` reproduces the base's own conventions) with
  a split three-term recursion for the Loewner matrix at the base's 35 nodes, derived by you from the
  Hermitian-Toeplitz split Levinson algorithms (read Delsarte–Genin and Bistritz–Lev-Ari–Kailath; the
  research doc cites them). Run it on 1,000 random error patterns at weights 35, 34, 31, 20 and 3.
  **Pass: the recursion decodes exactly and its per-pair coefficients lie in K (or in a subfield) on
  every input.** Then price a whole decode with it in the word-level model (words live at the peak ×
  8,400 + Toffolis by kernel), forward and back. **A pass is a priced path at least 5% under the base's
  expected cost (under 290.7e9)**.
- **Kill: end of day 2 if the coefficients are generic in L**; then directions 2 and 3 get one day each
  on paper. **End of day 4 with no priced path at least 5% under the base: write DRY** with the
  evidence, and say which obstruction each direction met.
- After a pass: a generator from scratch on kickmix's builder (`kit/gen.h`, one call per instruction;
  `gen/dqi/kern.cc`'s proved kernels for the arithmetic), its stages proved against the model on every
  input of the model's sweep, then `./ev run dqi <path> -H ... -p ... --rate 2048000` (rung 2 and the
  failure rate; rank by `expected_cost`), then a `REQUEST` for rung 3 (the integrator runs it on the
  Dell, 8 salts).

## The descent, once a design stands

By the `vqcc-lane` skill: the level table of the new decoder by stage and kernel, the hottest region
first, each region pushed down (proved kernels, the base's tricks where they fit: projective chains,
measured erasures, the hoisted prefix, the 11-Toffoli scan, the double-step convert). Any region of the
base's netlist that the new design can use unchanged is a transplant through `kit/replay.h` (Donor,
donor_ops), credited.

## Resources

- **The queue**: a model sweep or a search of many minutes through `./q --long -m <GB>`; anything that may
  pass 2 GB declares its peak (a base replay is 3 GB, a `tofsig` dump up to 6 GB). No GPU work here.
- **The Dell** (`tools/dell run`, 14 cores, 14 GB, kissat, CaDiCaL, CryptoMiniSat and Z3 installed):
  SAT and model sweeps that name their inputs; rung 3's official DQI verifier
  (`./ev run ... --official-on dell`, 95 s a salt).
- **Tools on main**: `cf_model.py`, `base_model.py`, `floors.py`, `reader.py`, `seamscan.py`
  (`docs/dqi/tools/`); `gen_dqi_replay` (the base with every lane's patches), `gen_dqi_kern`,
  `gen_dqi_tofsig`, `gen_dqi_nar_life` and `nar_cone` (width); the kernel tables in `gen/dqi/kernels/`.
- **Files**: `docs/dqi/lane-dqi5.md` (lane notes, level table at the top), `docs/dqi/tools/arch_*.py`,
  `gen/dqi/arch_*.cc`, your worktree's `runs/dqi/`. List the folders after every rebase before creating a
  file. Credit any public idea you build on in `credits/dqi/`.
- Land with `scripts/session/land.sh`. Read the inbox lines that name you between steps.
