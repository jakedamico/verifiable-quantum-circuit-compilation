# B3 dfthcsos: research on what can still cut λ_eff × T × Q

Written Dec 2 2026 by a research agent (Phase 1 headroom map). Research only: no circuit, build or fit was run.
Every number marked **(computed)** comes from a short script run on this machine against the official
verifier's own modules and data (`scoreinfra/costs_prepare.py`, `scoreinfra/dfthc_math.py`,
`FeMoCo76o113e.fcidump`, `FeMoCo76o113e.fixed_shifts.npz`) or a public table. The scripts were throwaway
(scratchpad); every formula they used is written out below, so each number can be rebuilt. **(arithmetic)**
marks a hand estimate. A source I only saw as an abstract or a secondary quote is marked *unread*.

## 0. What matters, in five lines

1. **λ_eff is finished for everyone.** I proved λ_eff > √(E_floor · (−C0)) = **46.7862** for *any* accepted
   submission, whatever the shape (§2.1). The public best is 46.864, 0.17% above it. A competitor claimed 46.79
   (Ahmed Berat Özer); the claim is correct and the proof is four lines.
2. **λ_eff does not depend on the shape**, as long as the fit keeps the sign structure that every public table
   already has. Any (R, B, C, brot) that meets the 20 mHa gates with that structure scores λ_eff ≈ 46.79–46.87.
   So the shape should be chosen for T × Q alone, and λ only enters through feasibility.
3. **The formula is a staircase in B**: the inner preparation costs ≈ RC·⌈(B+1)/16⌉ Toffolis, and its scratch
   space (which sets Q) is 15·(⌈log₂B⌉+11) + small. At the public's own vector and square counts, moving from
   B = 127 to B = 63 or 47 cuts T × Q by 17–21% on formula terms alone (§3, T1). Every published table since
   early November sits at B = 127–143, and the one public shape scan I found (Ahmed Berat Özer, 8 bits, Oct 26)
   only covered B ≥ 127. The source paper's own FeMoCo shapes used B = 57–64.
4. **The accuracy floor is hard and computable**: R·C ≥ 290 squares for ε₂ ≤ 20 mHa, from the spectrum of the
   shifted two-body matrix (computed, §2.2). The public uses 405.
5. **Loaders**: the public bilinear GF(2) loaders (≈215 Toffolis per loader) sit at about 1.6–1.8× a counting
   floor (≈122–132 per loader for the public table). kickmix's own `gen_lookup` costs ≈1,217 per loader for the
   same table. Building a bilinear engine is a prerequisite just to reach the frontier (§3, T2).

## 1. The task

**What we submit.** A factorization `submission.npz` (`U` (R,B,76): only its shape is read; `W` (R,B,C) = the
weights w_b^(ρc); `H2_I` (R,C) = W^(ρc) + Σ_b w_b^(ρc), so the identity offset is W = H2_I − Σ_b w;
`H1_I` and `Hsym_lower` are ignored and replaced by the baseline's fixed shift (S, β₁)), a Givens tree
`tree_edges` (75 parent→child edges, rooted at 0, parent before child, any shape and any child order), and
K = ⌈75/J⌉ kickmix circuits ANGLE_k. Together they load, for every address a < A = 76 + R·B, 75 angle words of
brot bits (θ/π = word/2^(brot−1)). Rows 0..75 are the one-body vectors (matched to the eigenvectors of h1' by an
assignment, so any order and sign), rows 76.. are u_b^(ρ) in (ρ, b) order. The vectors are decoded from the
words the circuits load, not from `U`. ANGLE_k XORs Δ_k(a) = batch_k(a) ⊕ batch_{k−1}(a) into J word registers
of brot qubits; the verifier runs the family forward (z = batch_{k−1}(a) before circuit k) and then backward
(z = batch_k(a) before circuit k) on every address, 64 shots each (`scoreinfra/circuits.py`,
`recover_words_from_circuits`).

**Constraints** (`verify.py`, `dfthc_math.py`): ε₁ ≤ 0.020 Ha, ε₂ ≤ 0.020 Ha (Frobenius over all 76⁴ entries of
Σ X⊗X − tei − (S⊗I + I⊗S)/2, with tei rounded to float32); Λ > 49.0; E_gap > 3.914898 (strict); 0 < E_gap < 2Λ
with a 100-digit Decimal cross-check; every ANGLE_k ≤ 128 qubits; `selection` exactly ⌈log₂A⌉ qubits; J word
registers `word_0..` of equal width brot; no Z_POW; workspace back to |0⟩, no phase, selection unchanged and
identical words on all 64 shots, after every circuit in both directions; padding words zero.

**Cost.** score = λ_eff · T · Q, all formula terms from `costs_prepare.py` with N = 76, χ = 10, β = brot:

```
λ_eff  = sqrt(E_gap (2Λ − E_gap))
Λ      = Σ_j |λ_j(h1')| + ¼ Σ_ρc ( Σ_b |w_b^ρc| + |W^ρc + Σ_b w_b^ρc| )²
h1'    = H1_THC − (η/2) S + β₁ I − Σ_ρc W^ρc X^ρc,   X^ρc = Σ_b w_b^ρc u_b u_bᵀ
E_gap  = E_upper − E_SOS,  E_SOS = ecore − η β₁ − (Σ_j|λ_j| − Σ_j λ_j) − ½ Σ W²

T = 2·Σ_k Toff(ANGLE_k)            mean per shot; a gate under a classical condition counts only when it fires
  + T_outer + T_inner + 2(N−1)(2 brot − 1)
T_outer = 8⌈log₂X_o⌉ + QR(X_o, b1) + b1 + QI(X_o) + b1 + 1,      X_o = 76 + RC,  b1 = ⌈log₂X_o⌉ + 10
T_inner = RC·⌈(B+1)/2^k⌉ + 2^k b2 + QR(RC, B+1) + (B+1) + 76 + b2 + 8⌈log₂(B+1)⌉,   b2 = ⌈log₂B⌉ + 11
  k = the largest k ≤ argmin QR(RCB, b2) with ⌈log₂(RC⌈B/2^k⌉)⌉ + (2^k − 1) b2 < brot·75
      (Toffoli count only: then lowered while B < 2^k)
QR(L, M) = ⌈L/2^k + M(2^k − 1)⌉ at the better of k = ⌊κ⌋, ⌈κ⌉, κ = ½log₂(L/M);  QI(L) = QR with M(2^k−1) → 2^k − 1

Q = outer_p + inner_p + J·brot + max(outer_t, inner_t, angles_t)
outer_p = 2⌈log₂X_o⌉ + 22;   outer_t = ⌈log₂(X_o/2^k₁)⌉ + 2^k₁ b1 + max(0, ⌈log₂X_o⌉ − 2)   (k₁ = argmin QR(X_o, b1))
inner_p = b2 + 10 + ⌈log₂R⌉ + 2 + ⌈log₂(B+1)⌉ + 2
inner_t = ⌈log₂(RC⌈(B+1)/2^k⌉)⌉ + (2^k − 1) b2 + max(0, ⌈log₂(B+1)⌉ − 2)  (k as above, without the B < 2^k step)
angles_t = max_k qubits(ANGLE_k) − ⌈log₂A⌉ − J·brot        (the selection register is not charged)
```

**Where the money goes** (my calculator reproduces both rows exactly; computed):

| | λ_eff | T: loaders (2 passes) | outer | inner | Givens | T total | Q: persistent | J·brot | temp (who) | Q | cost |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|
| Baseline (65,60,60), brot 12, J 8 | 49.301 | 79,480 | 846 | 9,461 | 3,450 | 93,237 | 90 | 96 | 544 (inner) | 730 | 3.356e9 |
| Public best (9,127,45), brot 7, J 5 | 46.864 | 6,450 | 335 | 4,137 | 1,950 | 12,872 | 83 | 35 | 287 (inner) | 405 | 2.443e8 |

Public best = Aaron Flouro's bundle (Dec 2, loaders 3,225 per pass) with goodpjw2008's refit of its weights
(version 50 of "Shorter Chemistry Loaders", λ_eff 46.863983, cost 244,309,440.86). 13.7× below the baseline.
Half of T is loaders and a third is the inner preparation; Q is 71% the inner preparation's scratch space.

## 2. Lower bounds and floors

### 2.1 λ_eff: a shape-independent floor of 46.7862 (proved here)

Let s_ℓ = Σ_b w_b (the trace of X_ℓ, since the u_b are unit vectors), a_ℓ = Σ_b |w_b|, neg = Σ of |negative
eigenvalues of h1'|, pos = Σ of positive ones, and C0 = E_upper − ecore + η β₁ (fixed by the shift).

1. E_gap = C0 + 2·neg + ½ΣW²  (from E_SOS above).
2. a_ℓ + |W_ℓ + s_ℓ| ≥ |s_ℓ| + |W_ℓ + s_ℓ| ≥ |W_ℓ|, so the two-body part of Λ is ≥ ¼ΣW².
3. Λ ≥ pos + neg + ¼ΣW² = pos + (E_gap − C0)/2, so 2Λ − E_gap ≥ 2·pos − C0 ≥ −C0.
4. λ_eff² = E_gap(2Λ − E_gap) ≥ E_gap·(−C0) > 3.914898 × 559.132473.

C0 = −559.132473 Ha (computed from the FCIDUMP's ecore −21021.214012 and β₁ = 4.955105 of the fixed shift), so
**λ_eff > 46.78622** for every accepted submission. Equality needs pos = 0 (h1' ⪯ 0), every square semidefinite
(all w_b^(ρc) of one sign, a = |s|), every W opposite in sign to s with |W| ≥ |s|, and E_gap at the floor.

Checked on the public table (computed with the verifier's own `dfthc_math`): Λ = 282.4741 = 281.5237 (the bound
term (E_gap − C0)/2) + 0.9401 (pos) + 0.0103 (sign excess); λ_eff 46.865644, ε₂ 19.99998 mHa, E_gap 3.9148990.
The table has W·s < 0 and |W| ≥ |s| on all 405 squares and 94% of squares exactly semidefinite. So the public
already fits under exactly these constraints ("a fit with hard sign constraints", ThemBones notebook).
Its only remaining slack is pos = 0.94 Ha, worth 0.17%.

**Consequence for design.** With the structure enforced, Λ = (E_floor − C0)/2 + pos, so
λ_eff = 46.786·√(1 + 2·pos/559.13), independent of R, B, C and brot. The fitter can drop λ from its objective
and treat the structure as constraints: find words and weights that meet ε₁, ε₂ ≤ 20 mHa with semidefinite
squares, W = −c·s (c ≥ 1), E_gap at the floor and h1' ⪯ 0. A useful identity for the fitter:
Σ_ℓ s_ℓ² = ⟨I,(Σ X⊗X) I⟩ ≈ Σ_pq M_pp,qq = 521.85 (computed; ±1.52 from the error budget), and the optimum has
|W| ≈ 1.41|s| (computed from the relaxed bound).

**Price of breaking the structure** (computed): dλ_eff/dΛ = E_gap/λ_eff, so **1 Ha of Λ costs 0.178%**.
One qubit costs 0.247% and one Toffoli of T 0.0078%. A square that is not semidefinite
(a − |s| = δ) adds ¼δ(a + (2c−1)|s|) ≈ 0.7·δ·|s| Ha to Λ (arithmetic, c ≈ 1.41). Because λ_eff grows only as
√Λ, a shape that cuts T·Q by a factor r breaks even with Λ up to ≈ Λ/r² (break-even column of the table in §3).
Every 1 mHa of E_gap above the floor costs 0.0127%: sit on it.

**Other bounds, for context.** The source paper's Table 2 gives λ_eff ≥ 21.691 for FeMoCo-76 (S = 3/2 sector,
SDP gap 4.240, LCU bound Δ_μ/2) for a free SOS representation. That bound does not apply here, because the
competition fixes the shift and the gap floor. The verifier's Λ > 49.0 floor never binds: the fixed shift already
forces Λ ≥ 281.52.

### 2.2 Accuracy: R·C ≥ 290, from the spectrum of the shifted two-body matrix

For any factorization Σ_ℓ vec(X_ℓ)vec(X_ℓ)ᵀ has rank ≤ L = R·C. So ε₂ ≥ the error of the best rank-L PSD
approximation of M = tei + (S⊗I + I⊗S)/2. In the √2-weighted packed pair basis (2,926 dims, same Frobenius norm
as the full 76⁴ tensor): ‖M‖_F = 12.184, one negative eigenvalue (−0.0003), top eigenvalues 7.24, 5.09, 3.80,
3.78, 3.25 (computed). **Minimum squares**: 290 for ε₂ ≤ 20 mHa, 296 for 18 mHa, 307 for 15, 330 for 10
(computed). Quantization error and the DFTHC structure only add to this. So (9,127,32) (L = 288) can never pass,
and C = 43 at R = 9 was found infeasible in public (fixed-word e2 floor 21.26 mHa, Ahmed Berat Özer).
The two-body vector count is bounded the same way, R·B ≥ 290.

Structure of the leaves (computed): the top leaf (σ = 7.24) is ≈ −I/√76 (trace overlap −0.97), full rank and
negative definite, so the "charge" leaf is semidefinite. The other leaves are indefinite (about half their
eigenvalue mass positive), with matrix rank 40–60 at 99% Frobenius. A naive DF truncation (no refit) of every
leaf to rank B < 76 fails badly (2.5–9.6 Ha), so B well below 60 is risky. But the baseline reached ε₂ = 18.6 mHa
with B = 60 after fitting, so B ≈ 60 is workable.

Public and paper anchor points for how much capacity 20 mHa needs at low precision:

| shape | brot | vectors (RB) | squares (RC) | result | source |
|---|---:|---:|---:|---|---|
| (9,127,45) | 7 | 1,143 | 405 | ε₂ 19.99998 mHa, λ 46.864 | public best |
| (10,129,46) | 8 | 1,290 | 460 | 13.08 mHa continuous → 19.41 mHa after 8-bit rounding | saddamaditya notebook |
| (8,143,44) | 7–8 | 1,144 | 352 | passes, λ 46.893 | Ahmed Berat Özer |
| (1,496,384) | 11 | 496 | 384 | passes (THC-like) | anazemcev |
| (65,60,60) | 12 | 3,900 | 3,900 | 18.6 mHa, λ 49.30 | baseline |
| (15,57,19) | 16 | 855 | 285 | ε_fro 82.5 mHa (looser target) | 2502.15882 Table 5 |
| (15,64,32) | 16 | 960 | 480 | ε_fro 48.9 mHa | 2502.15882 Table 11 |

### 2.3 T

- **Givens** 2·75·(2·brot − 1): 1,950 at brot 7, 1,650 at 6, 1,350 at 5. Fixed by brot; the tree does not change it.
- **Outer** ≈ 300–340 for X_o ≈ 380–500. Small.
- **Inner** ≈ L·⌈(B+1)/16⌉ + ~800 at k = 4 (computed for the shapes below). With L ≥ 290 the floor is ≈ 1,950 at
  B ≤ 63 and ≈ 3,100 at B ≤ 127. The public pays 4,137.
- **Loaders: counting floor** (arithmetic). A circuit with t ANDs over n = 11 inputs and free XOR realizes at
  most 2^((n+t+1)(2t+m)) tables with m outputs. A random 1,219 × 35-bit table needs (12+t)(2t+35) ≥ 42,665, so
  t ≥ 132 per loader, or 122 if the 5 "wire" bits per batch are fixed (30 free outputs). Measurement-based
  uncomputation of the feature cache is free (an AND erased while its two input forms are live needs only a
  Clifford CZ fix-up), so this is the whole cost. The public is at ≈215 per loader, 1.6–1.8× the floor. The
  classic √(m·2ⁿ)-type constructions give ≈ 207, which is where the public sits. Beating it needs either less
  information (fewer addresses, fewer bits, more zero or dead or related words) or a better synthesizer.
- **Overall (arithmetic)**: at brot 7 and A ≈ 1,219, T ≳ 1,950 + 300 + 1,950 + 2·15·122 ≈ 7,900, i.e. 61% of the
  public's 12,872. The rest of the room needs smaller A or lower brot.

### 2.4 Q

inner_t is set by k, and k = 4 for every realistic shape (computed):
- b2 = 18 (B 65–128): inner_t ≈ 287. b2 = 17 (B 33–64): ≈ 270, and k = 5 stays excluded at brot ≤ 7 because
  31·17 + log > 525.
- b2 = 16 (B 17–32): k = 5 fits under 75·7 = 525, so inner_t jumps to ≈ 505 at brot 7. It is ≈ 253 only at
  brot ≤ 6.
- b2 = 15 (B ≤ 16): ≈ 236, at brot ≤ 6, or at brot 7 when RCB is small enough that QR already picks k = 4.
- k = 3 needs RCB ≲ 128·b2 ≈ 2,000, which is impossible with L ≥ 290.
- brot ≥ 8 lets k = 5 in: Q jumps by ≈ 290 (697 at (9,127,45)) unless B ≥ 129 (b2 = 19, inner_t ≈ 303).
  Ahmed's B = 143 table at 8 bits had Q 427.

Persistent qubits: outer_p 40 (X_o ∈ (256,512]), inner_p 42–43, plus J·brot. So **Q ≥ ≈ 387 at brot 7 with
B ≤ 64, 405 with B ≤ 127, ≈ 364 at brot 6 with B ≤ 31, ≈ 346 with B ≤ 15.** Loader scratch (82 qubits in public)
never binds: the cap is 128 per circuit.

## 3. Techniques, ranked by expected gain on λ_eff × T × Q

Loader model used for T estimates (arithmetic, calibrated on the public 3,225 per pass at A = 1,219, J·brot = 35):
per loader ≈ κ·√(2·A·J·brot) with κ = 0.736, the √(table bits) scaling of the bilinear engine. The estimates
assume λ_eff stays ≈ 46.87, which by §2.1 holds for any shape that meets the gates with the sign structure.

**Shape price list** (formula terms computed; loader column modelled):

| shape | brot | A | L=RC | formula T | loaders/pass | T | Q | T·Q vs public | Λ excess (Ha) at break-even |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| (9,127,45) public | 7 | 1219 | 405 | 6,422 | 3,225 | 12,872 | 405 | 1.000 | 0 |
| (10,111,41) | 7 | 1186 | 410 | 6,023 | 3,181 | 12,385 | 405 | 0.962 | 22 |
| (12,95,34) | 7 | 1216 | 408 | 5,567 | 3,221 | 12,009 | 405 | 0.933 | 42 |
| (14,79,29) | 7 | 1182 | 406 | 5,116 | 3,176 | 11,467 | 404 | 0.889 | 75 |
| (18,63,23) | 7 | 1210 | 414 | 4,691 | 3,213 | 11,117 | 387 | 0.825 | 131 |
| (24,47,17) | 7 | 1204 | 408 | 4,216 | 3,205 | 10,626 | 387 | 0.789 | 170 |
| (9,127,45) | 6 | 1219 | 405 | 6,122 | 2,986 | 12,094 | 400 | 0.928 | 45 |
| (24,47,17) | 6 | 1204 | 408 | 3,916 | 2,967 | 9,851 | 382 | 0.722 | 258 |
| (36,31,11) | 6 | 1192 | 396 | 3,388 | 2,953 | 9,293 | 364 | 0.649 | 386 |
| (9,79,45) | 7 | 787 | 405 | 5,111 | 2,591 | 10,294 | 404 | 0.798 | 160 |
| (9,63,45) | 7 | 643 | 405 | 4,649 | 2,342 | 9,334 | 386 | 0.691 | 307 |
| (6,63,60) | 7 | 454 | 360 | 4,431 | 1,968 | 8,367 | 385 | 0.618 | 454 |
| (5,63,63) | 7 | 391 | 315 | 4,215 | 1,826 | 7,868 | 385 | 0.581 | 550 |

Formula traps found on the way (computed): B = 128 is +415 T over B = 127; B = 64 is +415 over 63; B = 65 is +16 Q
over 64; B = 31 at brot 7 is +218 Q; brot 8 is +290 Q at B ≤ 128. Sweet spots are B = 16m − 1 (15, 31, 47, 63,
79, 95, 111, 127), where B+1 is a multiple of 16.

### T1. Re-shape the factorization for the formula (B staircase, same capacity). Expected 5–20%.

- **What.** Keep roughly the public's capacity (≈1,140 vectors, ≈405 squares) but split it into more, smaller
  groups at a staircase sweet spot: (18,63,23), (24,47,17), (14,79,29). The inner Toffolis fall because the cost
  is per (square × B-block of 16), and inner_t falls by 17 qubits at B ≤ 64.
- **Source.** The formula (`costs_prepare.py`, read in full). The DFTHC paper's own FeMoCo-76 choices were B = 57
  and 64 with R = 15 (2502.15882 Tables 5 and 11), and its text says "an exhaustive search for optimal (R,B,C)
  would lead to even further improvement" (§IV B).
- **Gain (computed formula, modelled loaders):** T·Q −17.5% at (18,63,23), −21% at (24,47,17), −11% at
  (14,79,29), with λ unchanged if feasible. Smaller groups are strictly less expressive at equal vector count
  (the core Z becomes more block-diagonal; two groups that share vectors are just one group with more squares),
  so some extra vectors or a small λ relaxation will probably be needed. Each +10% of vectors costs ≈ +4.9% of
  loader T (√A model). Net realistic gain: 5–20%.
- **How it maps.** Factorization side only (`W`, `H2_I`, words, tree). The loaders are rebuilt for the new table
  (A stays ≈ 1,200, so the loader engine is unchanged).
- **Tools.** A quantization-aware fitter that, for a given (R,B,C,brot), minimizes ε₂ and ε₁ under the §2.1
  structure constraints with E_gap pinned, and reports feasibility. Then black-box search (CMA-ES or grid) over
  the shape. Evaluation is cheap with the closed form of the competition paper, eq. (80):
  ε₂² = ‖h2‖² − 2xᵀH₂x + Σ_ℓm (x_ℓ·x_m)². any-context's `FastModel` claims 1e-16 agreement this way.
  Licensed starting points for the fitter:
  - Ahmed Berat Özer's prune → refit → progressive-quantize frontier pipeline (v8 dataset; own parts Apache-2.0),
    the closest existing tool to this scan;
  - the ThemBones fit and rounding tools (Apache 2.0);
  - the starter kit's JAX trainer (Apache 2.0).
- **Risks.** Infeasibility. The public saw C = 43 fail at (9,127,·), so capacity is tight at 7 bits. ε₁ sits at
  the gate too (19.99 mHa).
- **Public.** Not done below B = 127. Every published table since early November is (8–10, 127–143, 40–46),
  inherited and polished through a "refit chain". Ahmed Berat Özer's v8 dataset (Oct 26) holds a real shape scan
  (`src/chem/shape_costs.py`, `shape_table.py`, `run_frontier.py`, `prune_shape.py`). It ran at 8 bits over
  R ∈ {4,5,6,8}, B ∈ [127, 303], C ∈ [64, 128] with R·C ≥ 300, by pruning a continuous (4,303,128) solution and
  re-quantizing. That is the right machinery, pointed at the wrong corner: at 8 bits the formula forces B ≥ 129
  (§2.4), and the staircase below 127 was never priced. Its results table is not published.

### T2. Our own bilinear GF(2) loader engine. Prerequisite; beyond the frontier, 2–8%.

- **What the public does** (goodpjw2008 v50 markdown; lightningv08 "Bezout-Schur + 5-Word QROM";
  any-context `src/gen_chem/README.md`). Split the 11-bit address into high h (7 bits, 77 "banks") and low l
  (4 bits, 16 columns), or 8|3 ("3|8 engine", maoxin123). Compute a cache of high-only and low-only functions on
  the ≈82 free qubits (128 − 11 − 35). Each Toffoli computes (α(h)+q1(l))·(β(h)+q2(l)) into an output mask c,
  which adds two rank-one "mixed" pieces c⊗(α q2) and c⊗(β q1). Products needed ≈ ½·(15 low monomials × outputs
  − relations), plus the cache. Relations come from kernel vectors (c·Δ = 0), dead words and "wired" bits. The
  cache is erased by measurement with Clifford fix-ups.

  | | per pass |
  |---|---:|
  | kickmix `gen_lookup` (unary iteration) on the same table | 15 × ≈1,217 = 18,255 |
  | public bilinear loaders | 3,225 |
  | counting floor (§2.3) | ≈1,830–1,980 |

- **QROAM / select-swap does not help (arithmetic).** With λ copies of b output bits under the 128 cap
  (λb ≤ ≈105), the unary part alone is 75·brot·A/(λb) ≥ 6,095 per pass at brot 7. The bilinear engine dominates.
  The measurement-based "unlookup" (Berry et al. 1902.02134; kickmix `gen_unlookup`) does not apply either,
  because each ANGLE_k must map the chain both ways with the same gates.
- **What we can add.** (a) Exact pairing: the choice of which two pieces share a Toffoli is a linear matroid
  parity problem. ThemBones price plans "by a randomized matroid-parity rank", and any-context says their own
  greedy pairing loses to it. (b) SAT/exact multiplicative-complexity synthesis on small blocks
  (mockturtle/ABC), as a polisher of the output layer. (c) Search over the bank|low split per loader (4|7 vs 3|8;
  the cost model is ≈ (2^l − 1)·n_out/2 + A/2^l, minimized near 2^l ≈ √(2A/n_out)).
- **Gain.** Matching the public is worth 2 × (18,255 − 3,225) ≈ 30,000 Toffolis against `gen_lookup`, i.e. it
  is required. Beyond the public: the gap to the counting floor is ≈ 1,300 per pass (2,600 T, 20% of T), of which
  maybe a quarter is realistically reachable: 5% of T.
- **Maps to.** One C++ generator per loader (kickmix builder: `reset_and`/`del_and`, `cx`, HMR + conditioned CZ)
  plus an offline solver (GF(2) linear algebra, matroid parity, SAT). The generator emits from a product plan.
  Licensed starting points for the plan search: the ThemBones chemistry tools (Apache 2.0) and any-context's
  `loader_compile.py` / `engine38.py` (Apache-2.0); see the table in §5.
- **Risks.** Measurement fix-up phase errors: the verifier samples only 64 shots per address. Public authors run
  all-HMR-assignment symbolic proofs (kirilltym, Ahmed Berat Özer, any-context `angle_xor_check.py`); we need the
  same in our C++ verifier.
- **Rule risk ("wires").** Every public 7-bit family reads the previous batch: bit5 ⊕ bit6 of a word equals a
  low-address monomial on the chain, so the word registers act as free cache (any-context: "every competitive
  family reads z only through the 5 wires"). That breaks the README's literal "for every z" XOR-oracle text
  (paper eq. 72), but the verifier only feeds chain values (read in `circuits.py`). A host clarification
  (Tanuj Khattar, discussion 753092, quoted by kirilltym's notebook; *unread*) says only reachable states are
  required. any-context built eq.-72-compliant families as a hedge at +1.3–3.6% chemistry cost.
  Recommendation: use wires, and keep a compliant fallback in mind.

### T3. brot 6 (and B = 31 at brot 6). Expected 0–15%, uncertain.

- **What.** 6-bit words (step π/32). Givens −300 T, J·brot −5 qubits, loader bits −1/7 (√ model −7%).
  At brot 6, B ∈ [17, 32] becomes legal for Q (inner_t 253), so (36,31,11) reaches T·Q 0.649 on paper.
- **Gain (computed/modelled).** −7.2% at the public shape, −28% at (24,47,17), −35% at (36,31,11), all if
  feasible.
- **Risk.** Accuracy. The public went 12 → 11 → 8 → 7 bits and published nothing at 6. The (10,129,46) data
  point (13.1 mHa continuous → 19.4 mHa after 8-bit rounding) shows how fast quantization eats the budget. The
  quantization error of a vector depends on the tree (§4, S5), so tree design and integer word optimization
  (T5) are what could make 6 bits work.
- **Maps to.** Fitter plus tree choice; loaders unchanged in kind, smaller.

### T4. Fewer vectors (smaller A). Expected 0–30%, high risk.

- **What.** (9,79,45), (9,63,45), (6,63,60): ≈450–800 vectors instead of 1,143, with near-full-rank cores
  (C close to B). Loaders scale as √A; the inner cost falls with B.
- **Gain (modelled).** T·Q −20% at (9,79,45), −31% at (9,63,45), −38% at (6,63,60). The break-even Λ budget is
  large (150–450 Ha), so a lot of λ relaxation (non-semidefinite squares) can be spent to buy accuracy.
- **Risk.** The public needed ≈1,140 vectors at 7 bits but only 496 at 11 bits. Whether that is fundamental or
  an artefact of their rounding method is unknown. Test this with the T1 fitter, starting from the
  continuous-error curve ε₂_cont(RB, RC) and then the rounding penalty per brot.

### T5. Integer word optimization (enables T1, T3, T4). Expected: as an enabler, not on its own.

- **What.** Choose the angle words as integers jointly with the weights, rather than round-then-refit. Public
  practice: Adam with progressive freezing (saddamaditya), staged rounding and "word descent" by ±1/±2/±4 steps
  scored by KKT multipliers (goodpjw2008 v30–v47), SQP/Newton-CG refits at fixed words (many authors). Ideas not
  seen in public: lattice rounding of each vector's angle vector given its sensitivity (Babai-style),
  coordinate descent with exact O(L·N²) incremental ε₂ updates from eq. (80), and a sensitivity-weighted tree
  (S5).
- **Maps to.** The factorization code (float64 numerics; JAX trainer from the starter kit as a base).

### T6. Table co-design for the loaders. Expected 2–8% of T.

Exact freedoms that keep every metric unchanged:
- **Dead words.** Words below a zero-amplitude vertex are arbitrary: 2,400 in the public table, about 5 free
  bits each.
- **Sign and π gauges** of the Givens decode: w → ±w + 64c per edge (any-context `free_cells.py`; Atakan's
  "π-gauge").
- **u → −u per vector.**
- **Address permutations.** Groups ρ, vectors within a group (S_B ≀ S_R, with `W` permuted along) and the 76
  one-body rows. any-context found "all swap classes singletons" on one table once wires and relations are
  imposed, so the room is in choosing them before the relations are fixed.
- **Tree and edge order** (§4).

Freedoms that cost accuracy:
- **"Wired" bits**: force bit5 ⊕ bit6 to be a low monomial (ThemBones: 10 of 15 loaders wired, 13 more bit
  relations).
- **Merged values**: any-context measured +0.59% λ per merged group boundary.
- **Sparsity.** In the public table only 4% of words are exactly zero, but 60% of vector components are below
  0.01 (computed). An L1/support-pruning term could create far more zero words.

Gu et al. 2610.22367 (§ on Fe₂S₂ alias tables) show the same principle on a sparse lookup: permute rows and pick
among equivalent tables so the QROM tree has repeated subtrees (a 3.7× Toffoli cut). They say explicitly that in
DFTHC "a circuit-aware choice could make its coefficient data repeated or sparse and therefore cheaper to load".

### T7. Q micro-levers. Up to 4%, mostly inside T1.

- B ≤ 64 at brot 7: −17 qubits (inner_t 287 → 270), −4.2%.
- J = 5 is optimal (computed with the √ model): J = 4 saves 7 qubits but adds 4 loaders' caches (net ≈ +1%);
  J = 6 the reverse.
- A ≤ 1,024 frees one selection qubit for the loader cache, but does not reduce Q (selection is not charged).

### T8. λ_eff: drive pos → 0. ≤ 0.17%.

Penalize positive eigenvalues of h1' (make h1' ⪯ 0) in the refit. The public's pos is 0.94 Ha
(Λ = 281.52 + 0.94 + 0.01). Worth doing last, on the final table.

### T9. Robustness (not a gain, avoids a FAIL)

The public sits 4e-11 Ha under the error gates and 1e-6 above the gap floor. BLAS differences can move ε₂ by
~1e-12 (any-context: "1e-12 noise"). Keep ≥1e-9 margins: they cost nothing measurable (1e-9 Ha of Λ is
2e-10 %). The 64-shot sampling cannot catch rare-branch phase bugs: prove loaders for all measurement records.

## 4. First-principles ideas nobody has written up (speculative)

- **S1. Localized vectors with subtree-aligned batches.** In the public table a vector has on average 30
  components above 0.01 and 9 above 0.05 (computed). FeMoCo's active orbitals are atom-centred, so with an L1 or
  support constraint each u could live on a few atoms. Build the tree from the orbitals' spatial clusters and
  order edges so each batch covers one cluster's subtree: a vector's words outside the clusters on its root path
  are then zero or dead. Prior art: Ahmed Berat Özer's `src/chem/run_sparse.py` (v8 dataset) fits a masked
  dictionary where each vector keeps its s largest components, so most angles land exactly on the grid; its
  outcome is not published, and nothing public combines it with subtree-aligned batches. Per batch most rows would load nothing, and a loader could skip them: kickmix's
  `UnaryIterationCursor` visits arbitrary address lists at bit_width(a⊕b) − 1 Toffolis per move, and sparse
  rows also feed the bilinear engine's relations. Sparse-QROM theory says the cost then scales with √(nonzeros)
  (Li et al. 2607.28260, *unread* beyond abstract). The price is accuracy per vector.
- **S2. Edge order as a loader knob.** Batches are fixed blocks of consecutive edges, but any parent-before-child
  order of any spanning tree is allowed. Ordering edges so that words t and t+J are correlated (siblings in
  similar positions, or both usually zero) makes Δ_k sparse. Δ is what the loader actually loads, and dead words
  can be set equal to the neighbouring batch's value (the public does that last part).
- **S3. Reachable-z beyond wires.** The verifier feeds only z ∈ {batch_{k−1}(a), batch_k(a)}. Any word bit whose
  Δ is identically zero, or bits arranged so that a function of z is the same on both chain values, is a free
  feature. The public uses only the bit5⊕bit6 = monomial form. Same rule caveat as T2.
- **S4. One-body rows as free data.** h1' has 33 eigenvalues below 0.1 Ha, 12 below 10 mHa and 3 below 1 mHa
  (computed on the public table). Rows for near-zero eigenvalues could be chosen for loader convenience, but ε₁
  is already at the gate. A fit that makes h1' low-rank (through W) would free more of the 76 rows (6% of A).
- **S5. A sensitivity-weighted tree.** A word's error moves component v by the amplitude arriving at its parent
  times π/2^(brot−1). A tree that puts each orbital's typical large amplitudes on short paths, or orders children
  so large-amplitude children come first, lowers the quantization error per vector at fixed brot. This could be
  the lever that makes brot 6 (T3) or fewer vectors (T4) feasible. The public's tree has depth ≤ 6, up to 7
  children, mean depth 3 (computed). Prior art: Ahmed Berat Özer's v8 dataset has `tree_design.py` (an
  average-linkage dendrogram tree with a first-order rounding-noise objective) and `tree_sens.py` (a Huffman tree
  minimizing the importance-weighted depth Σ m_v d(v), with the derivation |∂u/∂θ_k| = amplitude at the parent).
  Their v23 notebook still lists "a curvature-weighted Givens tree" as untried, so no result was published.
- **S6. Approximate symmetry.** FeMoCo has an approximate three-fold axis. Gu et al. used approximate cluster
  reflections as Clifford "frames" to make table rows related. Here the Givens decode is not equivariant unless
  the tree is, but a symmetric tree plus a symmetric factorization could make the three images of a vector load
  related words. Hard; listed for completeness.

## 5. The public field

- Sources read: Kaggle notebooks via the API, and two GitHub repos (any-context/kaggle-google-quantum-ai, which
  documents its chemistry tooling, and AsteriosPanoras/kaggle-portfolio).
- Discussions are closed to the API (403 `forums.get`).
- Two notebooks are no longer public (403): marculera's "DF-THC 10x compact groups" and Atakan Aldemir's
  "native chemistry co-design".

**Licences.** Jake's rule (Dec 2): licensed public work may be a starting point; unlicensed work stays
reference-only; anything used goes into `credits/` with author, URL and SHA-256. Where licences come from:
- **Kaggle datasets**: read from the Kaggle API (`datasets/view`, field `licenses`) and their descriptions.
- **GitHub repos**: read from the GitHub API (`/license`).
- **Kaggle public notebooks**: carry Kaggle's notebook licence, Apache 2.0, shown on each notebook page. The API
  metadata has no licence field, so I did not check each page. A notebook that embeds other people's circuits
  passes on their terms, which its own credits state.
- **Papers**: ideas only, no code taken.

Chemistry milestones (λ_eff, T, Q as reported by their authors, except the two rows re-scored here):

| date | who | shape, brot, J | λ_eff | T | Q | idea | licence of the files |
|---|---|---|---:|---:|---:|---|---|
| Oct 22 | organizers | (65,60,60), 12, 8 | 49.30 | 93,237 | 730 | baseline, unary-iteration QROMs | starter kit dataset Apache 2.0 |
| late Oct | anazemcev (ViberTeam) | (1,496,384), 11, 10 | – | – | – | THC-like, 572 vectors | dataset Apache 2.0 |
| Oct 26 | Ahmed Berat Özer, lightningv08 | (4,255,128), 8, 4→5 | 47.48 | 21,627 | 421 | J = 5, paired products + 72 cache; shape scan at 8 bits | Ahmed's dataset "Other": own parts Apache-2.0 |
| ~Nov 4 | Syed Asad Ali, Lera, SomeJoint | (8,143,44–60), 7–8, 5 | 46.89–47.18 | 14,966–15,459 | 427 | compact groups, π-gauge, progressive rounding | Syed's dataset Apache 2.0 |
| Nov 13 | maoxin123 | 7, 5 | 46.92 | 14,706 | 427 | 3\|8 loader engine, 4,022/pass | notebook (Apache-2.0 / CC0 per its text) |
| Nov 20 | ThemBones | (9,127,46), 7, 5 | 46.932 | 13,436 | 405 | sign-constrained fit, wired loaders, 3,468/pass | generators dataset Apache 2.0 |
| Nov 21–Dec 2 | goodpjw2008 and others | (9,127,46), 7, 5 | 46.910 | 13,108 | 405 | dead-word block synthesis, 3,304/pass; word descent | notebook Apache 2.0 |
| Dec 2 | Aaron Flouro | (9,127,45), 7, 5 | 46.8656 | 12,872 | 405 | own table, 3,225/pass | bundle dataset Apache 2.0 |
| Dec 2 | goodpjw2008 v50 | same | 46.8640 | 12,872 | 405 | channel-gauge Givens sweep + SQP refit | notebook Apache 2.0 |

### Usable starting points (licensed; best first)

| source | author | what it gives us | licence | URL |
|---|---|---|---|---|
| VQCC 33.62172 bundle | Aaron Flouro | **The best public table and loaders**: `submission.npz` (U, W, H2_I, `angle_words` 1219×75, `tree_edges`) for (9,127,45) at brot 7, and the 15 loader netlists (3,225/pass). Netlists only, no generator code. NOTICE says the table and loaders are their own work. | Apache 2.0 (dataset licence and NOTICE.txt) | kaggle.com/datasets/aaronflouro/vqcc-33-62172-bundle; notebook kaggle.com/code/aaronflouro/pushing-the-limits-bundle-apache-2-0 |
| goodpjw2008 v50 weights | goodpjw2008 | The refit of Aaron's W and H2_I (λ_eff 46.863983), embedded in the notebook output; written-up loader method (dead-word block synthesis). | notebook Apache 2.0 | kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285 |
| ThemBones milestone generators | Danish Ali (team ThemBones) | **The most complete chemistry toolchain public**: loader engines (`chem_own_engine.py`, `chem_loaders_core.py`, relation/matroid-parity search, dead-word emitters), factor fitting (`chem_factor_fit.py`, `chem_own_fit.py`, refits), staged-rounding tools, the (9,127,46) table and 15 loader `.kmx`. Missing: search seeds and the GPU fit race (README). Needs JAX/optax and a GPU for fits. | Apache 2.0 (LICENSE and NOTICE in the dataset) | kaggle.com/datasets/danishlynxthembones/vqcc-thembones-milestone-generators |
| Q2026 v154 chemistry generator | Diana (dziyanavalenta) | A deterministic driver that regenerates loaders from words with the ThemBones tools (patch set, `generate_exact.sh`). | own code Apache 2.0; ThemBones parts Apache 2.0; the bundled competition files stay under competition terms | kaggle.com/datasets/dziyanavalenta/q2026-v154-chemistry-generator |
| any-context/kaggle-google-quantum-ai | any-context | Python tooling: `FastModel` (closed-form metrics at fixed words), augmented-Lagrangian refit, O(C) Givens gauge sweep, own 4\|7 loader compiler, 3\|8 engine (`engine38.py`), dead-cell/gauge freedom tools, eq.-72 compliance proof. Their own loaders are worse than the public ones. | Apache-2.0 (LICENSE) | github.com/any-context/kaggle-google-quantum-ai |
| VQCC v8 components | Ahmed Berat Özer | (4,255,128) 8-bit table and 19 loaders; a PyTorch/CUDA fitter (`q8lib.py`, `q8opt.py`: progressive quantization, word sweeps); a **shape-frontier pipeline** (prune, refit, re-quantize); tree-design and sparse-dictionary scripts. | dataset "Other": description says own parts Apache-2.0, mrmeows parts Apache-2.0; marculera's loaders and kozykappa's code have no licence stated there, so check per file | kaggle.com/datasets/ahmedberatozer/vqcc-v8-components |
| Verifiable Circuit Compilation Starter Kit | organizers (sohier) | JAX DFTHC trainer (`train_df_thc_sga.py`, `train_df_thc_qaggle.py`), original cost model, tree builders (`task2_angles/trees.py`), baselines for 8 systems. | Apache 2.0 | kaggle.com/datasets/sohier/verifiable-circuit-compilation-starter-kit |
| VQCC Own-Circuit Portfolio | Syed Asad Ali | The (8,143,44) table, its loaders and compiler (per downstream credits; not opened, 1 GB). | Apache 2.0 | kaggle.com/datasets/syed3000/vqcc-own-circuit-portfolio |
| VQCC FeMoCo Angle Words | Dmitrii Gluzdov | Angle-word tables of earlier factorizations (389 MB; not opened). | Apache 2.0 | kaggle.com/datasets/dmitriigluzdov/vqcc-femoco-public-factorization |
| ViberTeam R6 DF-THC | anazemcev | R6 and THC-like (1,496,384) tables at 11 bits (not opened). | Apache 2.0 | kaggle.com/datasets/anazemcev/vqcc-viberteam-verified-circuits |

Reference-only or unclear:
- ahmedberatozer/vqcc-v23-portfolio: the dataset licence is "Other" and the description states none (its
  notebook says the authors' own edits are Apache-2.0 and other circuits keep their authors' terms).
- The two notebooks that are now private (marculera, Atakan Aldemir's co-design).
- Anything quoted only second-hand.

Other repos named in the brief:
- zikuanqi/google-verifiable-quantum-circuit-compilation: MIT. An early cost model (`src/dfthc_cost_analysis.py`).
- AsteriosPanoras/kaggle-portfolio: Apache-2.0. Refit notebooks and notes.
- afei8732-hub/kickmix-compiler: Apache-2.0. No chemistry files.

**What they do.** The sign-constrained DFTHC fit (which is why λ hugs the floor), refits of W and H2_I at fixed
words (SQP, augmented Lagrangian, Newton-CG, O(C) channel-gauge Givens sweeps that leave every Gram invariant),
word descent on live words, dead words given useful values, wired bits, bilinear 4|7 and 3|8 loader engines with
GPU-hour relation searches, all-HMR symbolic proofs, and re-rolling file bytes for better public draws (which
does not change the private score).

**What they do not do** (the prize list):
- any shape scan below B = 127, or at 7 bits. Ahmed's 8-bit scan covered B ≥ 127, and nothing prices shapes
  with the full score and the shape-independent λ floor in hand;
- brot ≤ 6;
- designs with few vectors;
- tree design for quantization or sparsity, beyond Ahmed's unpublished `tree_design.py`, `tree_sens.py` and
  `run_sparse.py`;
- edge-order and row-permutation co-design before relations are frozen;
- exact matroid-parity pairing (any-context lists it as open);
- a counting-floor view of the loaders.

**Watch.** The organizers' internal Benchmark III run is committed by hash (paper footnote 2: 9b8d0…f644), so
Google has a better circuit than anything public as of Oct 22. The public frontier moved from 2.55e8 (Nov 20) to
2.44e8 (Dec 2), a 4% drift in two weeks, almost all from loaders and refits.

## 6. Bibliography

Read (full text or the parts cited):
- Khattar, Rubin, Gidney, Broughton, Low, Babbush, "Leveraging verifiable structure in quantum circuits to find
  more efficient compilations with agentic AI", arXiv:2610.23832 (`data/verifiable_circuit_compilation.pdf`):
  §II (kickmix gate set, HMR semantics), §III C (Benchmark III: eqs. 44–87, the fixed tensor network, the 128-cap
  rationale, eq. 80 closed form for ε₂), App. A (tree coefficients, generators, cost accounting).
- Low, King, Berry, Han, DePrince, White, Babbush, Somma, Rubin, "Fast quantum simulation of electronic structure
  by spectrum amplification", arXiv:2502.15882 (PRX 15, 041016): §IV (DFTHC, Rot/Qroam/Sel scaling), Table 2
  (λ_eff ≥ 21.691 for FeMoCo-76, general SOS), Table 5 ((15,57,19), ε_fro 82.5 mHa, Λ 179.7, λ_eff 43.65),
  Table 11 ((15,64,32)).
- Lee, Berry, Gidney, Huggins, McClean, Wiebe, Babbush, "Even more efficient quantum computations of chemistry
  through tensor hypercontraction", arXiv:2011.03494: Table V (Li FeMoCo THC M = 450, λ = 1201.5, 3.2e10
  Toffolis, 2,196 qubits, 20-bit rotations), the DF table for Li (L = 394, 20,115 eigenvectors, λ = 1171.2).
  Context only: other normalizations, no fixed shift.
- Gu, Kemeny, Yelin, Lukin, "Discovering state-of-the-art quantum circuits with large language models",
  arXiv:2610.22367: the Fe₂S₂ sparse-Hamiltonian alias-table section (row permutation, equal-word scheduling,
  repeated-subtree pruning; DFTHC co-design remark).
- Competition verifier and kickmix source: `verify.py`, `scoreinfra/*.py`, `SCORING_README.md`,
  `example_submission/angle_k_reference_circuit.py`; `vendor/qualtran/kickmix/src/kickmix/gen/lookup/gen_lookup.cc`
  (unary lookup, `gen_unlookup`), `gen/iteration/gen_unary_iteration.{h,cc}` (cursor with arbitrary visit order).
- Starter kit (`sohier/verifiable-circuit-compilation-starter-kit`, Apache 2.0):
  `spin_free_block_encoding_costs.py` (the original cost model; its `rotation_angles_state_prep` priced one
  N + RB lookup of all angles at once, which the competition replaced by our loaders under the 128-qubit cap),
  `systems.toml`.
- Public notebooks (kaggle.com/code/…; all Kaggle public notebooks, Apache 2.0 per Kaggle, not checked per page):
  - goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285: loader method, dead words, version log.
  - aaronflouro/pushing-the-limits-bundle-apache-2-0: the table read and re-scored here (dataset Apache 2.0).
  - ahmedberatozer/quantum-ai-df-thc-group-compression: the bound 46.7862, shape prices, negative results.
  - danishlynxthembones/gift-from-thembones-vqcc-31-67924: method notes; it says its notebook, dataset and files
    are Apache-2.0.
  - lightningv08/bezout-schur-5-word-qrom: the J = 5 algebra.
  - saddamaditya/narrowed-877q-dqi-and-progressive-r10-chemistry: 13.08 → 19.41 mHa.
  - maoxin123/qcc-28-24-4-022-toffoli-chemistry-loaders: its text says Apache-2.0 / CC0.
  - kirilltym/quantum-circuits-exact-gauge-5-word-qrom and quantum-circuits-four-loaders-eight-toffolis:
    all-HMR audits, the host quote.
  - asteriospanoras ablation notebook.
- Kaggle datasets (licence from the API):
  - danishlynxthembones/vqcc-thembones-milestone-generators: Apache 2.0.
  - dziyanavalenta/q2026-v154-chemistry-generator: Apache 2.0.
  - ahmedberatozer/vqcc-v8-components: "Other"; own parts Apache-2.0 per its description. Read here: README,
    `shape_table.py`, `shape_costs.py`, `run_frontier.py`, `prune_shape.py`, `tree_design.py`, `tree_sens.py`,
    `run_sparse.py`.
  - aaronflouro/vqcc-33-62172-bundle: Apache 2.0.
  - syed3000/vqcc-own-circuit-portfolio, dmitriigluzdov/vqcc-femoco-public-factorization,
    anazemcev/vqcc-viberteam-verified-circuits, atakanaldemir/qcc-c44-five-helper-release-sources,
    victorzhong0110/vqcc-dfthc-cost-precision-atlas: all Apache 2.0 (not opened).
- GitHub any-context/kaggle-google-quantum-ai (Apache-2.0): `src/gen_chem/README.md`, `tools/chem/README.md`,
  `src/common/dfthc_frontier.py`. FastModel, the 4|7 compiler, the 3|8 engine, eq.-72 compliance tools, table
  levers (plant38 "NO GAIN", cap_table "levers closed").
- GitHub zikuanqi/google-verifiable-quantum-circuit-compilation (MIT) and AsteriosPanoras/kaggle-portfolio
  (Apache-2.0): skimmed.

Abstract or secondary only (*unread*):
- Motlagh, "Halving the cost of QROM again via dense encoding", arXiv:2610.02321. Dirty-qubit QROM storing two
  bits per qubit in the Z and X bases. Probably not expressible in kickmix (no standalone H); also clean scratch
  is free here.
- Li, Ou, Wang, Yao, Yuan, "Optimal T counts under sparsity: from QROM to state preparation and block encoding",
  arXiv:2607.28260. Sparse QROM T-count Θ(n + min{s, √(s(m+log(2^{n+1}/s)))}); the theory behind S1.
- Nie, Zi, "Nearly optimal quantum circuits for Boolean oracles", arXiv:2607.28402. Size/ancilla trade-offs for
  multi-output Boolean oracles; the general theory of our loaders.
- Fu, Shang, "Exact verification of Givens rotation circuits for efficient quantum phase estimation of
  iron-sulfur clusters", arXiv:2610.37847. Cheaper fused Givens adders for DFTHC; formula-priced here, so no gain
  in this competition.
- Zhu, Sundaram, Low, "Unified architecture for quantum lookup tables", arXiv:2406.18030. Clean/dirty QROAM
  family; dominated by the bilinear engine under the 128 cap (T2 arithmetic).
- Low, Kliuchnikov, Schaeffer, arXiv:1812.00954 (select-swap, dirty qubits). Same conclusion.
- Babbush et al., arXiv:1805.03662. Unary iteration; what kickmix `gen_lookup` implements.
- Berry et al., arXiv:1902.02134. QROAM and measurement-based uncompute of lookups; unlookup not usable for
  ANGLE_k (T2).
- Khattar, Gidney, "Rise of conditionally clean ancillae", arXiv:2407.17966. Fewer-ancilla unary iteration;
  only relevant if a sparse-iteration loader (S1) runs short of scratch.
- Gidney, arXiv:1709.06648 (temporary AND, measurement uncompute); arXiv:1905.07682 (windowed arithmetic).
- Loaiza, Izmaylov, arXiv:2304.13772 (BLISS) and Caesura et al., arXiv:2501.06165 (BLISS-THC). Symmetry shifts;
  disabled here (the shift is fixed).
- Oumarou et al., arXiv:2212.07957 (regularized compressed DF) and Rocca et al., arXiv:2403.03502
  (symmetry-compressed DF). Regularized fitting ideas for a T1/T4 fitter.
- von Burg et al., arXiv:2007.14460 (DF). Koridon et al., arXiv:2103.14753 (orbital rotations for the 1-norm;
  not applicable, the basis is fixed and the vectors are free anyway). Loaiza et al., arXiv:2208.08272 (LCU
  1-norm reductions).
- Reiher et al., arXiv:1605.03590, and Li, Li, Dattani, Umrigar, Chan, arXiv:1809.10307: the 76-orbital,
  113-electron FeMoCo active space used here.
- Kivlichan et al., arXiv:1711.04789, and Jiang et al., arXiv:1711.05395: Givens networks. Depth and
  connectivity do not enter this cost; the tree only shapes the words.
- Babbush et al., arXiv:2603.28846 (kickmix origin); Long et al., arXiv:2609.28882 (ecdsa.fail record-and-replay
  arithmetic); Crichigno, Flammia, arXiv:2610.31352 (agentic certified optimization); Harrigan et al.,
  arXiv:2409.04643 (Qualtran).

Not found: any paper after Oct 22 2026 on DFTHC loaders, apart from Fu and Shang (Givens) and the agent papers
above. The Semantic Scholar citation list of 2502.15882 was rate-limited (HTTP 429) and could not be read;
arXiv searches for "DFTHC", "spectrum amplification" and "tensor hypercontraction" found nothing else relevant.
