# DQI decoders: what the literature offers against our design (Dec 3, research pass)

Two research agents, run by the integrator on Dec 3 evening for the full-rebuild briefs: one on
quantum and reversible RS/BCH decoders published 2023 to Dec 2026, one on classical decoding
algorithms judged under our cost model (in place, 70 words, one extra word = 8,400 Toffolis = about
200 K-products). Their reports, condensed; every claim keeps its source. "est." marks the agent's
own arithmetic. Nothing here was run; downloaded text only.

**Verdict of both: nothing published beats the base** (`3fb3bafb43fe`: Q 900, 316,112 Toffolis a
shot, about 3.0k K-product equivalents forward with about 5 extra words). Every alternative carries
a second row of storage (35 to 140 extra words) or is the base's design under another name.

## Quantum and reversible decoders, 2023 to Dec 2026

- **MaricelPS/verifiable-quantum-compilation, `dqi/`** (github, **MIT**, Nov 15-16 2026): the same
  instance, Bernstein–Yang divsteps (70 steps, quotients stored in the register freed by each
  division by x, 143 registers constant), tower-field GF(2^12) multiply 54 ANDs, inverse 78, Forney
  92 a position. v2: 2,046 qubits, 1,075,138 Toffolis, 2 failed shots; v3: 1,811, 1,089,324, 11. Its
  key equation is about 13k multiplication equivalents (est.). Not competitive. One idea that may
  carry over: recomputing swap bits from δ with a 7-qubit register for the rare exceptions.
- **Jo and Lee, ePrint 2026/2014** (Sep 2026): an exact in-place modular inverter at 3n/2 + o(n)
  qubits; it stores three of the four Euclidean quantities and rebuilds the fourth from the invariant
  R·t + r·T = p (eq. 1, p. 3); quotient digits and layout data are recovered and erased after each
  update. Prime-field integers, asymptotic only ("concrete estimates are left open", p. 4). The
  polynomial analogue (r_i u_{i+1} + r_{i+1} u_i = c·x^70) would let a solver keep three of four
  polynomials (est.): against headroom §2.1's block obstruction that is 3m words for 2m heads, still
  dead by about 3x instead of 5.5x.
- **Neiger, Safey El Din, Tran, arXiv 2609.21051** (Sep 2026, classical): rational reconstruction and
  extended GCD as relation bases modulo M; Padé (M = x^d) and Cauchy interpolation (M vanishing at
  chosen points); says BM-type computations get faster moved to Cauchy interpolation at structured
  points. Constants assume fast multiplication; no gain at d = 70 (est.). Same family as our Thiele
  design.
- **Rosmanis, arXiv 2601.15171** (Jan 2026): near-linear DQI for OPI over prime fields, fast EEA on
  the syndrome series then an inverse NTT over all positions: needs all n positions held. No.
- **Chevignard, Fouque, Schrottenloher, ePrint 2024/907** (ASIACRYPT 2024): reversible BM over F_2,
  O(n−k) space; over F_2 the discrepancy is one bit and there is no division, so it does not solve
  the GF(2^12) discrepancy problem.
- Also found, not usable: Luo et al. arXiv 2604.02311 (integer inverter), Tang et al. 2502.02356,
  Kadir et al. 2307.00891, Samanta et al. 2608.20855 (fast classical decoding/FFTs, all positions
  live), Bollmann–Hess 2603.24441, Patamawisut et al. 2504.18334, Sabater et al. 2509.08328, Bouland
  et al. 2610.03645 (DQI decoders for other code families or streaming models).
- **Searches that found nothing** (so the gap is real): citation tracking of 2510.10967 (37 citers),
  2610.22367 (15), 2610.23832 (10); arXiv full text "decoded quantum interferometry" (51, all
  listed), "Reed-Solomon decoder quantum", "Euclidean algorithm quantum circuit reversible"; web and
  GitHub searches for reversible or quantum Berlekamp–Massey, half-GCD, Chien search, Padé, Hankel /
  Toeplitz / Levinson solvers, BCH and Goppa decoders.

## Classical algorithms under our cost model

| Algorithm | Source | K-products at t = 35 | Extra words | In place, syndromes consumed |
|---|---|---|---|---|
| **The base**: Thiele chain + tail synthesis + half-degree convert | headroom §1.1 | about 3.0k | about 5 | yes |
| Berlekamp–Massey + evaluator | Massey 1969 | about 3.1k (est.) | +35 | no (closed, headroom §3.3 B1) |
| RiBM, inversionless BM in the discrepancy domain | Sarwate–Shanbhag, TVLSI 9(5) 2001 | 14.8k as built, 7.3k pruned (est.) | +142 | no |
| ePIBMA + Horiguchi–Koetter | Y. Wu, IEEE Trans. Commun. 63(8) 2015 | about 9.9k (est.) | +72 | no |
| Sugiyama's Euclid; Sarwate–Yan modified EEA | Sugiyama 1975; arXiv 0906.3778 | about 4.9k (est.) | about +70 | no |
| Reverse BM | Yu–Loeliger arXiv 1301.7236 | about 2.5k | +35 | no |
| Welch–Berlekamp (Dabiri–Blake), Kötter, Fedorenko | IEEE IT 41(4) 1995; arXiv 1406.0053 | 2.5k to 4.9k (est.) | about +70 | no |
| Fitzpatrick's Gröbner key equation | IEEE IT 41(5) 1995 | as BM | +35 | no |
| PGZ by elimination; Levinson, Trench, Zohar | standard | 14.3k; 3.7k to 4.9k (est.) | +1,150; +70 | no, and singular minors break them |
| Schur on power series, Chebyshev, qd | standard | about 2.5k; qd about 1.2k divisions | +70 | no |
| One-row power-series continued fraction | est. | about 29.8k | about 0 | yes, at 20x the base's extract |
| Superfast solvers, Newton iteration | Brent–Gustavson–Yun, Beckermann–Labahn | above t² at t = 35 | 2x2 matrices | no (headroom §3.3 B2) |
| Transform domain: recursive extension, Euler–Jacobi sum | Blahut | key equation as BM, then 35+ products a position: about 141k | 0 | yes, but the scan dies |
| GKO Schur on Loewner/Cauchy-like matrices; Nevanlinna–Pick; Thiele–Werner | Gohberg–Kailath–Olshevsky, Math. Comp. 64 1995; Salzer 1962; Wuytack 1975 | the base's pair triangle | +70 with both generator columns | the base is their one-row form |
| Osculatory Thiele, node multiplicity μ | Salzer, Wuytack | μ = 1: 1.69k; μ = 2: 1.73k; μ = 3: about 2.0k | about 0 | yes; the base's μ = 2 is right |
| Simultaneous (Hermite–)Padé on split syndromes | | needs 3t = 105 data words | | impossible |
| In-place polynomial arithmetic | Giorgi–Grenet–Roche arXiv 2002.10304; Dumas–Grenet 2302.13600 | remainders and R += A·C mod B in O(1) words | | no in-place gcd or half-gcd exists |

**Why nothing beats it**: every power-series or point-by-point method carries a second row (BM's
auxiliary polynomial, RiBM's θ, Euclid's previous remainder, Levinson's backward predictor,
Welch–Berlekamp's second pair). That row is the second column of the convergent matrix, which
headroom §2.1 shows cannot be regenerated cheaply. The literature's one-row algorithms all work in
the evaluation domain, and they fit in one row here only because the Loewner matrix
(v_i + v̄_j)/(α_i + ᾱ_j) is Frobenius-Hermitian: its second generator column is the conjugate of the
first, free in characteristic 2. That is exactly the base.

**The evaluator**: the scan needs a polynomial C in hand; C's coefficients carry a power of
Res(B, O) in their denominator (B′ = O²), so one inversion modulo B is unavoidable, paid once (the
base's convert) or at every root (Forney; Horiguchi–Koetter replaces A by the auxiliary polynomial,
the same inverse). C is needed only up to a classical factor κ(x) that the scan's mask absorbs
(examples: the continued-fraction determinant P; Yu–Loeliger's "inverse up to a scale factor").

**Scan state**: (B, C) at 70 words is the algebraic floor; the information floor is about 59 words
(log₂ C(4095, 35) ≈ 287 bits of positions + 420 of values). No algebraic encoding reaches it, and
extract, convert and scan all peak near 900 anyway.

## The two leads (both low odds; both in brief 7)

1. **A split Thiele chain** (Delsarte–Genin, IEEE ASSP 34 1986; Bistritz, Lev-Ari, Kailath, IEEE IT
   35(3) 1989): for real-symmetric and Hermitian Toeplitz matrices they halve Levinson's
   multiplications with three-term recursions whose coefficients are real. Our Loewner matrix is the
   finite-field analogue of a Hermitian Pick matrix with K as the real axis, and its pivots already
   lie in K (with q_i = x² + x + κ_i, L_ii = Tr(v_i)). If a split chain had a per-pair coefficient in
   K, each pair would be a K×L product (84 Toffolis) instead of L×L (99): about **−8.9k Toffolis each
   way** (est.), −5.6% of T; a K×K pair would be about **−34k each way**, −21%. Against it: the
   per-pair coefficient h_i(α_j) of the present chain is a generic element of L.
2. **The classical scale factor in convert**: C up to κ(x). Whether a choice of κ makes the one
   unavoidable inversion modulo B cheaper than the base's double-step Euclid (40.4k forward, 42.3k
   back) is not priced anywhere.
