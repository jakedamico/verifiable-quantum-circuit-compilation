# DQI (task B2): research report

Written Dec 2 2026 by the DQI research agent. Research only: nothing here was built or run except tiny
Python calculations (marked "own arithmetic"). Every claim carries its source. "Unread" means I saw only an
abstract or a secondary description, not the source itself. Downloaded sources are in the session scratchpad,
not in the repo.

**Headline.** The public best is no longer the ~888-qubit / ~390k-Toffoli circuit in PLAN.md. It is
**Q 900, T ≈ 316.1k, cost ≈ 3.05e11, 80.1× the reference** (Konrad's `3fb3bafb`, on Tony Li's decoder
`4b572141`, as of Dec 2). In that line the per-position Forney inversion is already gone: the scan costs
**11 Toffolis a position (45k in all)**. About 85% of the Toffolis now go into the forward and reverse passes
of the key-equation decoder, and the reverse pass costs as much as the forward one or more. Those passes are
the lever. Section 3 ranks the techniques that attack them. §5.1 lists the licensed public sources we may
start from (Jake's rule, Dec 2): the frontier decoder itself is Apache 2.0, but mostly as recovered netlist;
the best fully-sourced generator is Syed Asad Ali's Q 890 D70 (Apache 2.0, about 10% costlier).

---

## 1. The task, exactly as the verifier checks it

Sources: `data/verifiers/dqi/verify_submission_dqi.py`, `dqi_reference_circuit.py`, companion paper
arXiv 2610.23832 §III.B, `runs/baseline/dqi.kaggle.json`, our rung-2 profile
`runs/dqi/20261202-222735-04be/result.json`.

**Contract.** The circuit has exactly these registers: `S0..S69` (12 qubits each, 840 qubits) and `E0..E4094`
(12 classical bits each, 49,140 bits), little-endian. The input `S_i = Σ_j e_j α^{(i+1)j}` for i = 0..69,
over F₂[α]/(α¹²+α⁶+α⁴+α+1) in the polynomial basis (paper §III.B.2). The evaluation points are all 4,095
nonzero field elements, so this is the full-length dual RS code [4095, 4025, 71] and the decoder corrects
35 errors. `E_j` holds the record `M_j`. Each shot must
(a) restore every `S` bit, (b) leave every other qubit at 0, and (c) multiply the phase by
`(−1)^{Σ_j popcount(e_j & M_j)}`. `Z_POW` is rejected. A shot fails on a value error (any S bit or ancilla
wrong) or on a wrong phase. A wrong decode is caught only when its phase differs, which happens with
probability 1/2 under a random `M`.

**What counts.** Q = `circuit.num_qubits`: every distinct qubit wire, the 840 syndrome qubits included. This
is wire count, not live peak, so wire reuse must be explicit. T = the mean over shots of executed
`CCX + CCZ + CSWAP` (the `_IF` variants count only in the shots where their condition bit is 1)
(`py/operation_statistics.pybind.cc`, `num_toffoli_like`). A CSWAP counts as **one** Toffoli. Classical bit
ops (`BIT_STORE`, `BIT_INVERT`, conditioned) are free. HMR outcomes are uniform random bits, seeded from
SHA-256(kmb) plus the salt. There is no Z-basis measurement, so no gate can be conditioned on quantum data:
`push_condition` takes only classical bits (op set in `circuit/op_type.h`).

**Score.** `R(ε+)·Q²·T`, with `R(ε) = ln2 / −ln(1/2 + 2√ε)` and ε+ the one-sided Clopper–Pearson bound at
δ = 2⁻¹²⁸ over N = 102,400 shots.

| failed shots k | ε+ | R | R/R₀ |
|---:|---:|---:|---:|
| 0 | 8.66e-4 | 1.1913 | 1.0000 |
| 1 | 9.10e-4 | 1.1967 | 1.0046 |
| 3 | 9.84e-4 | 1.2056 | 1.0120 |
| 10 | 1.19e-3 | 1.2290 | 1.0317 |
| 50 | 2.02e-3 | 1.3134 | 1.1025 |
| 100 | 2.86e-3 | 1.3887 | 1.1657 |

(own arithmetic, same formula as the verifier). So one failed shot costs +0.46%, worth about **1.45k
Toffolis** at T ≈ 316k. A decoder whose wrong-decode probability is p expects 102,400·p/2 failed shots.

**Error-weight distribution** (w_k², the principal eigenvector of the DQI tridiagonal matrix; own
arithmetic, which reproduces the paper's E[w] = 31.05 and P(w = 35) ≈ 2.8%):

| w | ≤16 | ≤18 | ≤20 | ≤22 | ≤24 | 26 | 28 | 30 | 31 | 32 | 33 | 34 | 35 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| P | 1.6e-7 (cum) | 3.5e-6 (cum) | 5.5e-5 (cum) | 6.2e-4 (cum) | 5.1e-3 (cum) | .017 | .062 | .142 | .176 | .184 | .154 | .092 | .028 |

Positions are uniform and distinct, values uniform nonzero, and `M` is uniform. Consequences: weights below
about 19 can be ignored inside a 1e-5 failure budget, and every shot does essentially full work (mean 31).

**Exchange rates at the frontier** (Q 900, T 316.1k; own arithmetic): d ln cost = 2 dQ/Q + dT/T, so
**1 qubit ≈ 702 Toffolis** and 1 failed shot ≈ 1.45k Toffolis. A 10% cut in T is worth ×1.10 on the task
and ×1.032 on the overall score.

**Where the baseline spends** (Q 1,893, T 5,725,108, R 1.1913, cost 2.4439e13; our profile):

| region | Toffolis/shot | share |
|---|---:|---:|
| forward synchronized EEA (222 steps) | 2,109,450 | 36.8% |
| Chien + Forney (4,095 × ~351) | 1,444,390 | 25.2% |
| reverse EEA | 2,109,450 | 36.8% |
| initial shift, both ways | 61,824 | 1.1% |

The per-position 351 is a 315-Toffoli Itoh–Tsujii inverse (5 multiplies × 63) plus the zero test and a
12-Toffoli AND (`dqi_reference_circuit.py` lines 571–599, kickmix `gen_gf_inverse.cc`, `gen_gf_mul.cc`).

**Where the public best spends.** No current stage table is public for `3fb3bafb`. The two published
breakdowns of the same architecture family:

| stage | hengck23 iter 010 (Q 889) | Day/agent14 final (Q 892) |
|---|---:|---:|
| forward extraction | 63,991 | 114,240 |
| forward synthesis | 32,932 | 34,750 |
| forward convert ("amplitude conversion") | 68,808 | 80,412 |
| scan (11 per position) | 44,275 | 45,045 |
| reverse convert | 69,930 | 82,662 |
| reverse synthesis | 41,874 | 45,376 |
| reverse extraction | 123,602 | 132,090 |
| total | ≈445k | 534,575 |

Sources: hengck23 Kaggle notebook "DQI: kmb at 59.56854" (HANDOFF §3); jday96314/QuantumAI-archive
`docs/optimization_iteration_6.md`. The frontier has since reached 316k by many smaller steps (§5). The
reverse passes take 53–58% of each total.

---

## 2. Lower bounds and floors

| quantity | floor | source / basis |
|---|---|---|
| Q | 840 + workspace. One GF(2¹²) product needs about 1 ancilla if every AND is fanned out and measured away at once (own analysis, §3.3). The scan's 12-bit zero test needs an AND tree. Public narrow decoders: 877–881 qubits at higher T. | verifier; Kaggle notebooks "Narrowed 877Q DQI" (saddamaditya), "881Q Paired DQI" (anazemcev) |
| Q in the public line | 889 is "optimal for the current op set" at the 24-bit projective normalizations (exhaustive pebbling search). Going lower needs an in-place 24×24 multiplier that keeps its factor. | hengck23 HANDOFF §4 (A16) |
| GF(2¹²) multiply (bilinear rank μ₂(12)) | **best known 42**; lower bound **≥ 31** | 42: Ballet et al. arXiv 1906.07456 Table 2 (μ₂^sym(12) ≤ 42). Constructions: GF((2³)⁴) by 7-point interpolation, 7·6 = 42; GF((2²)⁶), 14·3 = 42 (own arithmetic). ≥31: a rank-N algorithm gives a binary [N,12,≥12] code (Ballet Cor. 4.3), and Griesmer gives N ≥ 31 (own arithmetic). The trivial bound is 2n−1 = 23. |
| GF(2²⁴) multiply | best known 99 (GF(4¹²): 3·33; GF(16⁶): 9·11); lower bound **≥ 66** (Griesmer, own arithmetic) | Ballet Table 2 (μ₄(12) ≤ 33); hengck23 quotes 99 and a bound of 47 (2n−1). The code bound is stronger. |
| GF(2⁶), GF(2³) multiply | 15, 6 | Ballet Table 2; Gu et al. code constants KT6 = 15, KT3 = 6 |
| GF(2¹²) inverse | 66 to compute (tower (2,2,3): 15 + [6 + 3 + 12] + 30); about 30 to erase by HMR with a phase repay | Gu et al. `tasks/dqi-reed-solomon/circuits/discovered/circuit.py` §D; Day/agent14 report ("66-Toffoli creation with a 30-Toffoli phase cleanup"). The kickmix library inverse is 315. |
| Zero test of a 12-bit word | 11 ANDs (the multiplicative complexity of OR₁₂ is n−1). The phase (−1)^{z·b} for 13 inputs is also 11. | standard (Boyar–Peralta–Pochuev 2000, unread); every public scan uses 11 |
| Scan, Chien type | 11 × ~4,025 positions ≈ **44.3k** (70 positions are removed for free by mask projection; 4,024.02 expected) | Gu et al. SI I.1; Day `optimization_iteration_5.md` ("guarantees 70 skipped positions") |
| Key equation, BM | Σ_r 2·min(⌈r/2⌉, L) ≈ 2,500 GF products forward (≈105k Toffolis at 42); reverse ≈ 1,260 with discrepancy recovery | own arithmetic; Gu et al. measured 141,071 forward and 86,176 reverse (cswaps and inverses included) |
| Polynomial product over GF(2¹²), degrees a, b | a + b + 1 field products by evaluation and interpolation at classical points (constant maps cost CNOTs only); this is optimal (Winograd) | Ballet Thm 2.1/2.2; used by Gu et al. ("omega" 147 products vs 630 schoolbook) |
| R | 1.1913 at zero failures | verifier |

**Lower-bound verdict.** Nothing proven bounds the decode passes. The scan (~44k) is a hard floor for any
Chien-type design. Everything else (~270k at the frontier) is algorithm and engineering.

---

## 3. Techniques ranked by expected gain on R·Q²·T

Reference point: the frontier, Q 900 and T 316.1k. A "−x k" estimate means x thousand Toffolis a shot at the
same Q. Each item gives what it is, the source, the gain with its arithmetic, how it maps to kickmix, the
tools it needs, the risks, and whether public circuits use it.

### 3.1 Make the reverse passes cheaper than the forward ones

- **What.** In every public breakdown, reverse ≥ forward: hengck23 reverse 236k against forward 166k; Day
  260k against 229k. Reverse extraction is about 2× forward in hengck23 ("the projective reverse needs two
  value chains ... which the erasure of the reverse scale needs"). Gu et al. show the opposite is possible:
  their BM reverse costs **0.61×** forward (86,176 vs 141,071), because the reverse *recovers* each erased
  discrepancy from the current state (Λ₀ = δ⁻¹ after a replace round) instead of recomputing it. Known
  sub-techniques:
  (a) **state recovery**: design the forward so that each value it erases can be cheaply re-derived from
  what remains (Gu's discrepancy from the constant coefficient; Day's "num = head × den" remainder
  consumption, −12.6k);
  (b) **one shared scale** across nodes (ACC1, David Pilný: −31.6k Toffolis for +24 qubits, net about −3% at
  their cost);
  (c) **measure and repay instead of recompute**: erase an accumulator by HMR, then repay its phase term by
  term under the measured bit, so a non-Clifford repay runs on half the shots (hengck23 lead 1);
  (d) erase inverses by HMR plus a ~30-Toffoli repay instead of a 66-Toffoli recompute (Day).
- **Gain.** If the reverse falls to 0.65× forward: (270k − 45k)/2 ≈ 113k a direction, so the reverse goes
  from about 113k to 73k, about **−40k (−13%)** (own arithmetic; it assumes the frontier's split matches the
  published ones).
- **kickmix.** `hmr` + `cz_if`/`ccz_if` repays, `push_condition` on the HMR bit for repays that should fire
  on half the shots; recovery logic written as ordinary gates.
- **Tools.** Our tracer and profiler (per-stage forward/reverse Toffoli split); pebbling/ILP to decide
  which intermediates to keep across the scan (a qubit costs about 700 T).
- **Risks.** Recovery rules that fail on rare inputs (Gu's one-entry stack fails at 1.0e-4 overall,
  1.4e-4 with the cutoffs); repays that are right on generic inputs but wrong on padded or low-weight paths
  (ACC1's first pole flag was wrong on 21–25% of shots).
- **Public use.** Partly: ACC1 (Nov 10), Day's remainder consumption, `deferred_bulk.py` in Syed's D70
  (−126 static). Nobody has published a design whose reverse is systematically cheaper than its forward.

### 3.2 Halve the degree of the convert inversion (Λ′ = O²)

- **What.** The scan needs the amplitude polynomial C = A·(Λ′)⁻¹ mod Λ, and convert builds it (~70–80k each
  way). In characteristic 2, Λ = E(z)² + z·O(z)², so Λ′ = O², with deg E, O ≤ 17 or 18. One EEA on the
  half-degree coprime pair (E, O) gives A_E·E + B_O·O = 1, and then Ψ = B_O² + z·A_E² satisfies Ψ·Λ′ ≡ 1
  mod Λ (I checked the identity: ΨΛ′ = (B_O O)² + zA_E²O² = 1 + A_E²Λ). EEA cost grows like degree², so the
  inverse costs about a quarter. Square roots and squares are CNOT-only.
- **Source.** Gu, Kemeny, Yelin, Lukin arXiv 2610.22367, SI I.1 "Precomputed reciprocal"; their code:
  `euclid` 44,470 Toffolis each way.
- **Gain.** Convert = inverse (half-degree EEA, ~44k as Gu built it, less with §3.3 products) + C = A·Ψ
  mod Λ (eval/interp product 35+18 → 54 products, plus a reduction of about 100–600 products) ≈ 50–65k a
  direction against 70–80k. That is **−20 to −60k in all (−6% to −19%)** (own arithmetic). Wide range: I do
  not know what the frontier's convert does inside (hengck23 mentions a "897 stream converter", "gap-2
  lookahead" and rejects only a projective Euclid).
- **The catch is space.** Gu's version holds Λ, Ω and Ψ at once (1,837 qubits). At Q ≈ 890 the 70-word bank
  holds (Λ, A) and nothing more. This needs an **in-place** A → A·Ψ mod Λ. One route: run the (E, O) EEA in
  place as a Dialog / transition-matrix sequence (Khattar et al. 2510.10967 §III.B.3, "direct division") and
  apply it to A instead of materialising Ψ. Erasing A afterwards is cheap because A = C·Λ′ mod Λ needs no
  inverse.
- **kickmix.** Polynomial MACs (`ccx` per bilinear product, fan-out by `cx`, `hmr` + `cz_if`); CNOT
  networks for the square roots (`gen_linear_map`).
- **Tools.** FLINT/Sage to verify the algebra over all weights 0..35, the gap cases and zero pivots; our
  exact verifier on tens of millions of patterns.
- **Risks.** Zero pivots in the half EEA (Gu: 4.5e-6 for a second one); space.
- **Public use.** Gu uses it at Q 1,837. I found no public Q≈890 decoder that does. Check this first when
  the frontier file is profiled.

### 3.3 Treat every bilinear step as its GF(2) bilinear rank: one Toffoli per rank-one term, about one ancilla

- **What.** In kickmix any bilinear map β(x, y) of GF(2)-rank R costs **exactly R Toffolis**. For each
  rank-one term ℓ(x)·m(y): put ℓ(x) and m(y) on single wires by in-place CNOT networks, `ccx` into one clean
  ancilla, fan it out with `cx` into every output bit it feeds, then `hmr` it and repay with a `cz_if`
  between the two linear forms. The repay is Clifford, and the operands stay put. Its uncompute is free. So:
  - **Polynomial products and middle products over GF(2¹²)**: evaluate both operands in place at a+b+1
    classical points (CNOT only), take a+b+1 field products, interpolate into the target (CNOT only).
    Degree 35 × 35 costs 71 products = 2,982 Toffolis, against 1,296 products schoolbook. Gu's in-place
    "omega" uses this (147 against 630 products).
  - **Field products**: 42 for GF(2¹²) (§2). The kickmix library still uses 63 (recursive Karatsuba,
    `gen_gf_mul.cc`), and PLAN.md's "51 in the literature" is Maslov–Yosri–Gavinsky's circuit
    (arXiv 2511.20618, Khattar et al. Table VIII). Neither is the frontier: everyone public uses 42.
  - **Phase by product is free**: `(−1)^{Tr(γ·a·b)}` with a classical γ is CZ-only (kickmix
    `gen_gf_phase_by_product`).
- **Gain.** Any remaining schoolbook (a+1)(b+1) site becomes a+b+1. The frontier already uses this widely
  (Day: "evaluation/interpolation made a linear-polynomial update use roughly 73 field products per step
  instead of 142"). varianceofx's census of an older Q 890 file found only 34% of the AND mass in whole
  42-AND products and 66% in specialised partial products. Expect **0–5%** on the current frontier; it is
  the arithmetic substrate of every other item here.
- **Tools.** A rank census of every block (exact ANF / tensor-rank over GF(2) of each block's bilinear
  part); our SAT tools to prove a block has no lower rank in a given basis.
- **Public use.** Yes, widely.

### 3.4 Lower-rank multipliers: GF(2²⁴) below 99, GF(2¹²) below 42, cheap single-input quadratic maps

- **What.** (a) **GF(2²⁴)**: the public extraction works over the quadratic extension (nodes outside
  GF(4096), so they are never poles), at 99 Toffolis a product. The gap to the code bound (66) is wide.
  Candidate constructions: Chudnovsky–Chudnovsky interpolation on curves over GF(4) or GF(16) with many
  rational places (Ballet et al. survey §3, §9); mixed-degree places; or a direct search. Each unit of rank
  is worth about 1.4k Toffolis (hengck23 HANDOFF §5.5). (b) **GF(2¹²)**: bilinear rank in [31, 42].
  Toffoli circuits may also use *quadratic* algorithms (an AND of two forms that mix x and y), whose count
  can fall below the bilinear rank but not below half of it. Day's agents searched several families and
  found nothing under 42 ("not a lower-bound proof"). (c) **Single-input quadratic maps** cost less than a
  product: Day's GF(2¹²) cube used 28 ANDs against 42; the GF(2²⁴) norm D^{1+2¹²} (24 → 12 bits, about 170
  calls) has quadratic complexity in [21, 42] and is done at 42 (hengck23 lead 2: about −2k at 30 ANDs).
- **Gain.** Rank 99 → 90 at about 1.4k a unit is about −12k (−4%); 42 → 39 on whole products alone is about
  −7% of the product mass, so −2% to −5% overall. Speculative: no construction known.
- **Tools.** Tensor-decomposition search over GF(2) (Khoruzhii, Gelß, Pokutta arXiv 2602.15285; the
  AlphaTensor-Quantum line cited by the companion paper); SAT for exact small-rank existence; Sage for
  algebraic-function-field constructions.
- **Risks.** Low; any multiplier is checked exhaustively (2²⁴ or 2⁴⁸ inputs, or algebraically).
- **Public use.** No public multiplier below 42 or 99.

### 3.5 The Q↔T trade and the failure budget, priced exactly

- **What.** At the frontier, 1 qubit ≈ 702 T and 1 failed shot ≈ 1.45k T. The public line has run this
  trade in both directions: 888 → 900 qubits to save Toffolis (Entangled Team / Tony Li); ACC1 +24 Q for
  −31.6k T; low-weight guards dropped (hengck23: "no ∞-class logic for targets g ≤ 9, wrong only for
  w ≤ 2g−2"); approximate zero tests (goodpjw2008's eight cuts in a 24-bit zero test, −8 T per shot;
  ozertuu's deleted CCZ). Weight facts for this (own arithmetic): P(w ≤ 18) = 3.5e-6, so handling of
  w ≤ 18 is free to drop; a single accidental zero discrepancy hits about 1.5% of shots and must be handled,
  while two hit about 1e-4 and can be left to fail.
- **Gain.** 1–3% (the public has mined most of it).
- **Risk: the private salt.** A file with expected failures λ draws Poisson(λ) on the private salt.
  Asterios Panoras records a public file that was clean locally but lost shots on the board draw. Pick
  λ ≲ 0.3 and test on many salts (PLAN §5 Phase 3).
- **Public use.** Yes.

### 3.6 Fold syndrome-linear erasures into the classical scan mask (new, as far as I can find)

- **What.** The scan applies `(−1)^{Σ_j Tr(β_j e_j)}` for an arbitrary **classical** β. A record bit pattern
  selects a GF(2)-linear functional, and every such functional is Tr(β·x) for one β. Classical bit ops are
  free, so β can be any classical function of `M` and of HMR outcomes. Hence **any register whose value is
  GF(2)-linear in the syndromes (or in e) can be erased by HMR before the scan for 0 Toffolis**: the repay
  `(−1)^{r·L(S)}` equals `(−1)^{Σ_j Tr(P_r(x_j) e_j)}` for a classical polynomial P_r of degree ≤ 70, so add
  P_r(x_j) to β_j classically. This generalises the mask projection the public already uses (Gu's `zlin`;
  Konrad's additive-FFT selector), which spends this freedom on zeroing 70 positions.
- **Where it could pay.** Any forward stage that makes linear copies or classical-coefficient combinations
  of syndrome data: node evaluations Σ_k S_k u^k at classical nodes, Vandermonde/CRT transforms, first
  rows of a Hankel or Schur recursion. Those copies need no reverse uncompute. **It does not remove the need
  to restore S itself** (the contract checks S), so the in-place bijection S ↔ (Λ, C) still costs a forward
  and a reverse. Gain unknown and design-dependent: worth a look in every new decoder design.
- **kickmix.** `hmr` into a classical bit, then `bit_invert` with conditions to update the β bits of the
  scan (mask arithmetic is free), no quantum repay gates.
- **Risk.** The repay must be exactly linear in e on *all* inputs, approximate paths included; the β update
  must be computed for the right basis (the scan applies Tr against its own amplitude convention).

### 3.7 A second family: in-place Berlekamp–Massey over GF(2¹²), with no extension field

- **What.** The public line pays 99-Toffoli GF(2²⁴) products to put the nodes outside GF(4096). A BM or
  Schur recursion on the series at z = 0 uses only GF(2¹²) products (42). Gu et al. built BM with
  "conditional routing" (replace and retain share one path), discrepancy recovery for the reverse, and
  per-round degree cutoffs: 141k forward and 86k reverse, but at Q 1,837 because S, Λ and the template are
  all live. Two in-place facts help: (i) Gu's transform (Λ; S) ↔ (Λ; Ω ∥ 0) is unit-triangular, so it runs
  in place, and it frees 35 words once Λ is known; (ii) in a Schur-form BM the residual Λ^{(r)}·S has zeros
  in positions [L_r, r), which could host Λ^{(r)} as the syndromes are consumed (own analysis; the
  template's residual is the unsolved part).
- **Gain estimate.** BM about 2,500 products forward and 1,260 reverse (own arithmetic), so 105k + 53k,
  plus about 25–30k of controlled swaps (12 Toffolis per word under the replace flag, ~36 words × 70 rounds)
  and 140 inversions (~9k), plus convert (§3.2) and the 44k scan: **about 260–300k at Q ≈ 890 if it fits in
  place**. That is about level with the frontier, not clearly better. A research lane, not the first lane.
- **Risks.** The in-place packing is unsolved; Gu's failure budget (1.4e-4) is already in the R penalty
  zone.
- **Public use.** Gu's BM is public, at Q 1,837 only. Its cost under this metric would be
  1.1913 × 1,837² × 442,397 ≈ 1.78e12, 5.8× worse than the frontier (own arithmetic): Q² rules it out as is.

### 3.8 Already done by the public; listed so nobody redoes it

Phase-only Forney through a trace functional (Tr(β e) instead of materialising e; Gu SI I.1). The
precomputed amplitude polynomial C = A/B′ mod B, so the scan is 11 per position (Day/agent14 report). Mask
projection, which removes 70 positions (Gu; Day iteration 5). The tower inverse at 66. The 42-Toffoli
GF(2¹²) product. MBU of every product (kickmix `gen_gf_unmul`). Measurement-based flag clearing.
Classically conditioned phase-zero (hengck23 step 001). Approximate zero tests. "Retained products"
(a product kept on a spare wire to save a recompute; Areeb Ali, Asterios Panoras, kirilltym audits). The
additive-FFT classical selector (Konrad, after Lin–Chung–Han 2014). Bounded schedules and windows for the
EEA (Syed D60: windows {17, 14, 11}).

**Closed, with evidence.** Blocked or half-gcd Euclid at this size. My count: a block of k rounds costs
about 6L + 8k + 4k² products against 2Lk classically, never better for L ≤ 35 (own arithmetic). Day's
blocked continued fractions did not become a complete win. Hankel elimination: about 996k at Q 883
(hengck23). Full Fermat polynomial inverse: millions of Toffolis (Day iteration 5). A per-point division in
the scan: 68–89 per point (Day; hengck23). Swap-free BM via a fixed parity schedule: a single zero
discrepancy shifts the parity for the rest of the run, so every later round needs the controlled swap
again (own analysis). Predicating the zero test on quantum data: no qubit-to-bit copy exists in the ISA
(varianceofx).

---

## 4. First-principles ideas the literature hints at but nobody has written up (speculative)

1. **An in-place multiplier that keeps its factor, in a local ring.** hengck23's exhaustive pebbling
   shows 889 is the qubit floor of the public line unless "an in-place 24×24 multiplier keeping its factor
   (≈99 T, ≤18 scratch)" exists. Field multiplication by a quantum unit is not triangular, but
   multiplication by a unit in GF(2¹²)[[z]]/(z^k) is: that is why Gu's Ω transform runs in place. If the
   projective normalizations can be recast as power-series scalings rather than field scalings, the 48
   private qubits at those sites could shrink. Halpenny–Sireesh–Wallden (arXiv 2611.26605, unread: abstract)
   do ancilla-free in-place multiplication modulo 2ⁿ by an odd multiplier, the 2-adic analogue. Value:
   about 700 T a qubit, so 10 qubits ≈ 7k T.
2. **The continued-fraction determinant is classical.** In the raw continued-fraction synthesis
   (N, B) ← (l_i N + q_i B, N) with fixed node polynomials q_i(x) = x² + x + κ_i (Day/agent14),
   N_k B_{k−1} − N_{k−1} B_k = ±∏ q_i(x), a classical polynomial. At the roots of B_k, N_k(x) =
   ±Q(x)/B_{k−1}(x). So either numerator can stand in for the other in convert, with the classical factor
   folded into the mask. I see no direct saving yet; it is an invariant worth handing to the convert and
   reverse-synthesis designers (state recovery, §3.1).
3. **Half the cost for degree-3 repays.** A repay gate behind the HMR outcome bit fires on half the shots.
   Erasing a register that holds a cubic function by HMR, then `ccz_if` repays, costs 0.5 Toffolis per term
   on average, against 1–2 to recompute. Wherever the decoder holds products of three registers (scaled
   updates, chained normalizations), this halves the cleanup.
4. **Price the GF(2²⁴) detour.** The extension doubles word size and multiplies product cost by 2.36
   (99/42). Its job is to avoid poles. A Schur recursion whose only node is z = 0 (classical BM) never has
   poles but loses the CF's swap-free fixed schedule. A hybrid (GF(2¹²) BM for the first ~38 rounds, which
   are generic for every weight ≥ 19 except accidental zero discrepancies, then extension-field CF for the
   tail) is unexplored.
5. **Christoffel weights.** The syndromes are moments of a discrete measure with nodes x_j and weights
   e_j x_j. The error values are Gauss-quadrature (Christoffel) weights, e(x) = 1/K(x), and in
   characteristic 2, K(x) = Σ p_i(x)²/h_i = (Σ p_i(x)/√h_i)² is a square. This does not remove the inverse
   (C = (R⁻¹ mod Λ)²), but it gives another linear route to the denominator from quantities a Lanczos/BM
   pass produces. Not promising on my arithmetic; listed for completeness.

---

## 5. The public field

**Lineage** (credited authors in brackets; the licence is as I found it on Dec 2, see §5.1 for how it was
checked):

| date | circuit | Q | T | what it introduced | licence |
|---|---|---:|---:|---|---|
| Oct 15 | Gu et al. BM | 1,837 | 442,397 | BM with conditional routing, discrepancy recovery, in-place Ω, half-degree Ψ, 23-T scan (arXiv 2610.22367; github.com/andigu/uncompute) | Apache-2.0 (repo LICENSE) |
| Oct 24 | Day/agent14 raw continued fraction | 892 | 534,575 | quadratic-extension Schur extraction, nodes outside GF(4096), raw CF synthesis (N, B) ← (lN + qB, N), amplitude polynomial C = A/B′ mod B, **11-T scan** (github.com/jday96314/QuantumAI-archive) | Apache-2.0 (repo LICENSE) |
| Oct 29 | hengck23 iter 014 | 889 | 433,785 | projective (left-looking) extraction, continuant prefix, SomeJoint's 897 stream converter (SomeJoint "fused confluent decoder", 892 q) | circuit: Apache 2.0 (dataset `hengck23/hengck23-dqi-59-57`); generator withheld |
| Oct 31 | manwithacat HW-01 | 888 | ~430k | "the 888-qubit DQI" in PLAN.md (yoyobar 889 line) | Apache 2.0 (Kaggle notebook) |
| Nov 10 | ACC1 (David Pilný) | 915 | −31.6k | one shared 24-bit denominator across node chains | Apache-2.0 (stated in the notebook) |
| Nov 12 | maoxin123 | 892 | 392,016 | (dataset `maoxin123/qcc-dqi-392k-toffoli-decoder`) | CC0 (dataset) |
| Nov 20 | Syed Asad Ali D70 lane B | 890 | 356,981 | windows, retained head coordinate, deferred bulk cleanup, rank-23 GF(8) outer product (dataset `syed3000/vqcc-own-circuit-portfolio`, `dqi_generator/README.md`) | Apache 2.0 (dataset), with a NOTICE that requires Syed Asad Ali to be named first in every derived work's credits |
| Nov 22 | Tony Li (Entangled Team) `4b572141` | 900 | 316,133 | wider decoder, fewer Toffolis; cost 1.3% below the 890 lines | Apache 2.0 (dataset `tonylica/quantum-ai-32-85306-task-generators`) |
| Nov 23–Dec 2 | goodpjw2008, evgendvorkin, ozertuu rewrites; Konrad `3fb3bafb` | 900 | ≈316.1k | approximate zero-test cuts (−9 T), six-anchor additive-FFT selector (−3 T); cost 305.02e9 at zero failures | Apache 2.0 (dataset `konradbhopenottaken/qcc-light-mu-selector-dqi`) |

Sources: kadirov0 "VQCC 33.40 anatomy" (`dqi = dict(Q=900, T=316111.13, R=1.19673)`); liuzewen123 "DQI
Zero-Test Cuts"; konradbhopenottaken "Best-per-task merge"; Asterios Panoras "QCC LB 33.62285 and how we
reached here"; manwithacat "How the newest circuit families work"; varianceofx "A 25% cheaper DQI decoder
is not a rewrite"; avazaku "Gauge-Amplitude Cycle + 888-Qubit DQI"; davidpiln "ACC1". Public score: invsqrt
34.5 × DQI 80.1 × chemistry 13.7 → 33.62.

**How they got from 5.7M to 316k, idea by idea.**
(1) The 42-T multiplier and the 66-T tower inverse (Day iteration 1: 5.7M → 3.77M, still the 222-step
EEA).
(2) The per-point division replaced by phase-only Forney, then by the precomputed amplitude polynomial:
351 → 89 → 80 → **11** per point.
(3) The synchronized EEA replaced by a continued-fraction / Schur extraction in the quadratic extension,
in place in the syndrome bank (Q 1,861 → ~890).
(4) Evaluation/interpolation for polynomial products.
(5) Measurement-based cleanup everywhere, retained products, deferred repays.
(6) Priced approximations under the weight law (low-weight guards, one-entry stacks, approximate zero
tests).
(7) Q/T rebalancing (890 → 900).

**What the public does not do** (each is a lead for us):
- No public Q≈890 decoder whose reverse is systematically cheaper than its forward (§3.1).
- No sign of Gu's half-degree Λ′ = O² inversion inside an in-place convert (§3.2).
- No multiplier below 99 (GF(2²⁴)) or 42 (GF(2¹²)), and no published quadratic-complexity search (§3.4).
- No syndrome-linear workspace erased through the scan mask (§3.6).
- No in-place BM line at Q ≈ 890 (§3.7).
- Hidden: Google's internal circuits beat every public one on all three tasks (paper, Acknowledgements;
  the DQI hash is `0701f553...`, revealed after the competition). Room exists, by an unknown margin.

**Code worth reading**: Gu's `tasks/dqi-reed-solomon/circuits/discovered/circuit.py`
(2,103 lines; clean, documented: the 42/15/6-product tables, the tower inverse, the in-place Ω); Day's
`initial_experiments/6/agent14/destructive_quotient.py` and `OPTIMIZATION_REPORT.md`; the ThemBones DQI kit
(dataset `danishlynxthembones/vqcc-thembones-milestone-generators`, `dqi/kit/kv_unfused5`); Syed's
`dqi_generator` (630-file D70 source; builds an 829 MB circuit in ~13 min); Tony Li's generator (§5.1).
Public DQI circuits are 480–830 MB and ~70–100M operations, so our tools must stream them.

### 5.1 Usable starting points (licensed public DQI sources)

Jake's rule (Dec 2): public work under a licence that permits use can be our starting point; unlicensed work
stays reference-only. How I checked: GitHub repos by their `LICENSE` file (GitHub API `/license`); Kaggle
datasets by the dataset's own licence field (Kaggle API); Kaggle notebooks by Kaggle's standard notice that
public notebooks are released under Apache 2.0. The notebook API returns no licence field, so I did not
confirm notebook licences one by one; ACC1, Syed's and Konrad's notebooks also state Apache-2.0 in their own
text. Apache-2.0 obliges us to keep each upstream NOTICE and credit the authors (CLAUDE.md: `credits/` with
author, URL, SHA-256). Syed Asad Ali's NOTICE further asks that he be named first in the credit line of any
derived work, at any remove; most of the 890–900 public line descends from his decoders.

Ranked by how close each puts us to the frontier and how much editable source it gives:

| # | source | what it gives us | Q / T | licence | author | URL |
|---|---|---|---|---|---|---|
| 1 | `tonylica/quantum-ai-32-85306-task-generators`, `dqi/` | `build.py` rebuilds `4b572141` byte for byte (the decoder the frontier `3fb3bafb` is built on). Editable Python for the classical selector (`selector.py`) and the four D16 field-product sites (`arithmetic.py`, 70- and 84-term formulas). **Everything else is recovered KMX assembly**, a netlist in stages (`stages.json`, `decoder/*.kmx.xz`); "the upstream optimizer that chose the formulas was not recovered". | 900 / 318,972 static, 316,133 mean | Apache 2.0 | Tony Li (Entangled Team) | kaggle.com/datasets/tonylica/quantum-ai-32-85306-task-generators |
| 2 | `konradbhopenottaken/qcc-light-mu-selector-dqi` | `3fb3bafb`, the current best public DQI: #1 plus ten public gate rewrites and Konrad's six-anchor additive-FFT selector. Netlist, plus his selector change. | 900 / ≈316.1k | Apache 2.0 | Konrad (The Loose Goose), on Tony Li; rewrites by goodpjw2008, evgendvorkin, ozertuu | kaggle.com/datasets/konradbhopenottaken/qcc-light-mu-selector-dqi |
| 3 | `syed3000/vqcc-own-circuit-portfolio`, `dqi_generator/` | **Full generator source** for D70 lane B (`python build.py`, 630-file vendored source, rebuilt byte for byte on two machines per its README); the best fully-sourced 890-qubit decoder. | 890 / 356,677 mean (stack-100 profile) | Apache 2.0, NOTICE: name Syed Asad Ali first | Syed Asad Ali and collaborators | kaggle.com/datasets/syed3000/vqcc-own-circuit-portfolio |
| 4 | `danishlynxthembones/vqcc-thembones-milestone-generators`, `dqi/` | Generator chain and DQI kit (`kv_unfused5`, 353 files) for ThemBones' Q 901 file; chain not re-run by its authors. | 901 / ≈344k (derived from the cost 3.33e11, own arithmetic) | Apache 2.0 | Team ThemBones (Danish Ali) on Atakan Aldemir's bundle | kaggle.com/datasets/danishlynxthembones/vqcc-thembones-milestone-generators |
| 5 | `mliston/vqcc-milestone-generators-32-30740` | Generator (his own compiler on Syed's v12 decoder source), rebuilt byte for byte by manwithacat. | 889 / not read | Apache 2.0 | Matt Liston, on Syed Asad Ali | kaggle.com/datasets/mliston/vqcc-milestone-generators-32-30740 |
| 6 | github.com/jday96314/QuantumAI-archive | **Full source** of the raw continued-fraction (quadratic-extension Schur) decoder, `build_raw_cf_destructive.py`, plus design reports. The ancestor of the 890-qubit line's architecture; cleanest place to learn it. | 892 / 534,575 | Apache-2.0 | James Day (jday96314) and agents | github.com/jday96314/QuantumAI-archive |
| 7 | github.com/andigu/uncompute, `tasks/dqi-reed-solomon/circuits/discovered/` | **Full, documented source** of the BM decoder (`circuit.py`, `gen_constants.py`, `search.c`): the 42/15/6-product tables, the 66-T tower inverse, the in-place Ω, the half-degree Ψ. Best source of arithmetic kernels; the architecture loses at this Q. | 1,837 / 442,397 | Apache-2.0 | Andi Gu, Alek Kemeny, Susanne Yelin, Mikhail Lukin | github.com/andigu/uncompute |
| 8 | `b05204047elias/vqcc-dqi-889q-source-tree`; `dziyanavalenta/q2026-v156-dqi-generator`; `atakanaldemir/qcc-c44-five-helper-release-sources`; `somejoint/qcc-dqi-892` and `qcc-dqi-898` | More 889–898-qubit sources and builds of the same family (not read in detail). | 889–898 / 390–430k era | Apache 2.0 (each dataset) | Elias T.-H. Shieh; Diana (Quantum 2026); Atakan Aldemir; SomeJoint (Agniv Banerjee) | kaggle.com/datasets/<owner>/<slug> |
| 9 | `maoxin123/qcc-dqi-392k-toffoli-decoder` | Netlist only. | 892 / 392,016 | CC0 | maoxin123 | kaggle.com/datasets/maoxin123/qcc-dqi-392k-toffoli-decoder |
| 10 | `hengck23/hengck23-dqi-59-57` | Netlist only (generator deliberately withheld); the HANDOFF notebook is the useful part. | 889 / 433,785 | Apache 2.0 | hengck23 | kaggle.com/datasets/hengck23/hengck23-dqi-59-57 |

**Reference-only or unclear.** `alexchilton/qcc-schur-dqi-rebuild` ("Other": mixed provenance, each part
under its author's terms; the decoder inside is Day's, so use #6 instead). `jackvd/dqi-dual-moment-decoder`
("Other (specified in description)"; licence line not found in what I read; Q 899 at cost 6.5e11, not
competitive). `tonylica/quantum-ai-32-85306-ready-input` ("Other"). The four GitHub repos named in the brief
all carry licences: `any-context/kaggle-google-quantum-ai`, `AsteriosPanoras/kaggle-portfolio` and
`afei8732-hub/kickmix-compiler` Apache-2.0, `zikuanqi/google-verifiable-quantum-circuit-compilation` MIT.
None of them holds a competitive DQI generator.

**Reading of the table.** If Jake wants a licensed start near the frontier, #1/#2 give the best circuit but
mostly as a netlist, so our generator would wrap recovered assembly. #3 is the best start with complete
source (13% more Toffolis, 10 fewer qubits, 10% higher cost: own arithmetic from 336.56e9 vs 305.02e9). #6 and #7 are the clean sources of the architecture and of the arithmetic kernels.

---

## 6. Bibliography

Papers (arXiv/ePrint), with what each offers us:

- Khattar, Rubin, Gidney, Broughton, Low, Babbush, arXiv 2610.23832 (companion paper; read §II and
  §III.B in full): the contract, the weight law, R(ε), the baseline. Says "every part of this baseline ...
  can be improved".
- Khattar, Shutty, Gidney, Zalcman, Yosri, Maslov, Babbush, Jordan, arXiv 2510.10967 v2 (read §II–III,
  App. C–D): 2nb-qubit synchronized EEA, the Dialog (implicit Bézout, direct division), Table VI explicit
  vs implicit costs, a 51-PCTOF GF(2¹²) multiplier (Table VIII), MBU of products, and the open question
  "can the Dialog shrink to ~n when one GCD input is classical?" (ours is z⁷⁰).
- Gu, Kemeny, Yelin, Lukin, arXiv 2610.22367 (read the main text and SI I.1) and github.com/andigu/uncompute
  (README, circuit header): the BM decoder, discrepancy recovery, Λ′ = O², the 23-T scan, mask projection,
  eval/interp Ω.
- Jordan et al., Nature 646, 831 (2025), arXiv 2408.08292 (unread here, via the verifier and 2510.10967):
  DQI, Lemma 9.2 weight law.
- Ballet, Chaumine, Pieltant, Rambaud, Randriambololona, Rolland, arXiv 1906.07456 (read Table 2, §2, §4.1):
  best known bilinear ranks (μ₂^sym(12) ≤ 42, μ₄(12) ≤ 33), the Winograd bound, the code bound
  (Cor. 4.3), m₂ ≥ 3.52.
- Yosri, Gavinsky, Maslov, arXiv 2511.20618 (abstract): O(m^{log 3}) ancilla-free GF(2^m) multiply and
  division; the "51" in PLAN.md.
- Long et al. (ECDSA.Fail), arXiv 2609.28882 (read abstract and intro): record-and-replay GCD, Jump-2
  compression, comparison-free ping-pong (fixed alternation, 1-bit decisions, no data-dependent swaps),
  MBU lookup cleanup.
- Babbush et al., arXiv 2603.28846 (read App. 4–5): kickmix and MBU, Fiat–Shamir fuzzing; MBU repays are
  sometimes much cheaper than recompute.
- Sarwate, Yan, arXiv 0906.3778 (read abstract and §I): modified EEA with fixed 2t iterations and no
  degree tests; its equivalence to RiBM.
- Sarwate, Shanbhag, "High-speed architectures for Reed–Solomon decoders", IEEE TVLSI 9(5), 2001 (unread:
  secondary): RiBM, the inversionless BM in a 3t+1 systolic array; the discrepancy-domain (Schur) form.
- Bernstein, Yang, "Fast constant-time GCD computation and modular inversion", ePrint 2019/266 (unread
  here; via 2510.10967 and 2610.22367): divsteps, the basis of the Dialog.
- Proos, Zalka, quant-ph/0301141; Kaye, Zalka, quant-ph/0407095 (via 2510.10967): register-shared reversible
  Euclid.
- Roetteler et al. arXiv 1706.06752; Häner et al. arXiv 2001.09580; Banegas, Bernstein, van Hoof, Lange
  ePrint 2020/1296; Kim, Hong arXiv 2303.06570 (via 2510.10967 Table IV, unread): reversible
  binary-field/integer GCDs at 4nb+ qubits. The tricks that carry over (shared registers, constant-time
  steps) are already in the Dialog and public lines.
- Luo et al. arXiv 2607.13816; Schrottenloher arXiv 2606.02235; Häner et al. arXiv 2609.05625 (via
  2510.10967 §VII, unread): MBU register recycling in EEA (3n + O(log n)).
- van Hoof arXiv 1910.02849 (via 2510.10967, unread): in-place Karatsuba GF(2^m) multiply (kickmix's
  `gen_gf2_poly_mul`).
- Gidney, "Halving the cost of quantum addition", Quantum 2, 74 (2018): measurement-based AND uncompute.
- Khattar, Gidney, arXiv 2407.17966 (abstract): conditionally clean ancillae; possible Q trims in AND trees.
- Yang, Yuan, arXiv 2611.02345 "MBUndo" (abstract): automatic sound MBU insertion; a tool idea for our
  generator.
- Khoruzhii, Gelß, Pokutta, arXiv 2602.15285 (abstract): GF(2) tensor decomposition for CCZ-count; a
  multiplier search tool.
- Halpenny, Sireesh, Wallden, arXiv 2611.26605 (abstract): in-place, ancilla-free multiplication and
  inversion modulo 2ⁿ (§4.1).
- Gao et al. arXiv 2604.15025 (abstract): DQI performance with imperfect decoding, layer-weighted.
- Peralta, Circuit Minimization Team page, cs.yale.edu/homes/peralta/CircuitStuff/CMT.html (secondary): AES
  S-box at 32 ANDs (tower-field inversion), the standard for tower inversion counts.
- Lin, Chung, Han 2014 additive FFT (via Konrad's notebook, unread): the classical selector.

Code and notebooks (all public, read on Dec 2 2026; licence as found, see §5.1):

- github.com/andigu/uncompute `tasks/dqi-reed-solomon` (Gu et al. circuit, cost table). Apache-2.0.
- github.com/jday96314/QuantumAI-archive (`docs/optimization_iteration_1..6.md`, `initial_experiments/6/agent14/OPTIMIZATION_REPORT.md`). Apache-2.0.
- github.com/any-context/kaggle-google-quantum-ai (`notes/GEN_PUBLIC_SURVEY.md`, `E4_DQI_QUBIT.md`, `E6_DQI_DEVIATION.md`). Apache-2.0.
- github.com/AsteriosPanoras/kaggle-portfolio (`competitions/google-qcc/README.md`): frontier history. Apache-2.0.
- github.com/afei8732-hub/kickmix-compiler (metadata only). Apache-2.0. github.com/zikuanqi/google-verifiable-quantum-circuit-compilation (metadata only). MIT.
- Kaggle notebooks (Apache 2.0, Kaggle's public-notebook licence; ACC1, Syed's and Konrad's also state Apache-2.0 in their text): hengck23 "DQI: kmb at 59.56854" (stage table, dead ends, open leads); davidpiln "ACC1"; varianceofx "A 25% cheaper DQI decoder is not a rewrite"; kadirov0 "VQCC 33.40 anatomy"; manwithacat "How the newest circuit families work"; liuzewen123 "DQI Zero-Test Cuts"; konradbhopenottaken "Best-per-task merge"; asteriospanoras "QCC LB 33.62285 and how we reached here"; avazaku "888-Qubit DQI"; syed3000 "VQCC Own-Circuit Portfolio Notebook".
- Kaggle datasets (licence from each dataset's own field): `syed3000/vqcc-own-circuit-portfolio` (Apache 2.0, NOTICE: Syed named first; read `dqi_generator/README.md`, `vendor/d70-source/README.md`, `README_DESIGN60.md`); `danishlynxthembones/vqcc-thembones-milestone-generators` (Apache 2.0; README DQI section); `tonylica/quantum-ai-32-85306-task-generators` (Apache 2.0; `dqi/README.md` and file list); `konradbhopenottaken/qcc-light-mu-selector-dqi` (Apache 2.0; not opened); `maoxin123/qcc-dqi-392k-toffoli-decoder` (CC0); `hengck23/hengck23-dqi-59-57`, `mliston/vqcc-milestone-generators-32-30740`, `somejoint/qcc-dqi-892`, `somejoint/qcc-dqi-898`, `b05204047elias/vqcc-dqi-889q-source-tree`, `dziyanavalenta/q2026-v156-dqi-generator`, `atakanaldemir/qcc-c44-five-helper-release-sources`, `alexchilton/uncompute-dqi-port`, `asteriospanoras/qcc-circuit-atlas`, `manwithacat/vqcc-apache-public-circuits` (all Apache 2.0; metadata only); `alexchilton/qcc-schur-dqi-rebuild`, `jackvd/dqi-dual-moment-decoder` ("Other": reference-only).

Not reached: Kaggle discussion threads (I tried no discussion endpoint); the "QCC Circuit Atlas" contents
(dataset `asteriospanoras/qcc-circuit-atlas`, not downloaded); Tony Li's generator beyond its DQI README and
file list; the afei8732-hub and zikuanqi repos beyond their metadata.
