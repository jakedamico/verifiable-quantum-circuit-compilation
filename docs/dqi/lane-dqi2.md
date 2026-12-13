# Lane notes: dqi2 (the decoder's arithmetic; a four-day probe, reviewed Dec 7)

Role `dqi2`, worktree `~/code/vqcc-dqi2`, brief `docs/dqi/brief-2-kernels.md`. The map behind
it is `docs/dqi/headroom.md` (sections 1.1, 2, 3.2). The base of the task is held by the `dqi`
lane (`docs/dqi/lane-dqi.md`): this lane has no circuit of its own. It gives `dqi` kernels, or
proofs that a kernel cannot be had. Newest log entries are at the bottom. Every number has its
source beside it: a command, a file, or a citation.

## Brief 7, direction 1: the split Thiele chain. KILLED on day 1 (Dec 4); directions 2 and 3 below, DRY

The integrator's 05:04 decision gave this lane brief 7 (`docs/dqi/brief-7-architecture.md`), days 1 and 2: the split
chain on the model, with its kill and pass as written. **Kill**: the per-pair coefficients are generic in L, proved
algebraically and measured on 5,000 patterns. Model: `docs/dqi/tools/arch_split.py`; run: `runs/dqi/arch/split_1000.out`
(40 s, through `./q`).

**The derivation.** Delsarte–Genin's split Levinson and Bistritz–Lev-Ari–Kailath's immittance-domain algorithms (IEEE IT
35(3), 1989: "three-term recursions propagated in an impedance/admittance (or immittance) domain rather than the
conventional scattering domain"; the complex Hermitian case is their SIAM J. Matrix Anal. Appl. 12(3), 1991, paper)
get their saving from moving out of the scattering domain. There, forward and backward predictors are two rows
coupled by a reflection coefficient. In the immittance domain, one row follows a three-term recursion whose coefficient
polynomials are real. The base is already that algorithm. In projective form (f_i(α_j) = N_j/D_j, N' = q_ij D,
D' = N + m_ij D), every node j carries

    D^(i+1) = h_i(α_j) D^(i) + q_{i-1}(α_j) D^(i-1),   D^(-1) = 1, D^(0) = v_j, q_{-1} = 1,

the immittance three-term recursion of the Thiele fraction of 1/r:
- both coefficient polynomials are real (in K[x]): h_i = a_i + b_i x carries the step's data, and
  q_{i-1}(α_j) = κ_{i-1} + κ_j is a classical element of K;
- the second row is free, because the Loewner matrix's second generator is the conjugate of the first.

What the split algorithms make real is the coefficient polynomial; its value at a node off the real axis is not real.
The per-pair multiplier is m_ij = h_i(α_j) = a_i + b_i α_j.

**Why no rescaling gives a K coefficient (exact).**
- 1 and α_j are a K-basis of L, so m_ij / m_i'j' lies in K exactly when a_i b_i' = a_i' b_i, at every pair of nodes.
  Multipliers at one node lie in one K-line s_j K (a K × L pair after a classical rescaling) only if the head ratio
  t_i = a_i / b_i is the same at every step and on every input.
- The step's two data words cannot both leave the pair. With monic heads (t_i + x), the pair is one K × L product
  t_i·D, and α_j·D is linear. But the partial numerator becomes λ_{i-1} q with λ_{i-1} = 1/(b_{i-1} b_i) quantum: a
  second K × L product. A common per-step scale σ_i of D meets only one of the two conditions: σ_{i+1} = σ_i for the
  first, σ_{i+1}/σ_{i-1} = b_{i-1} b_i for the second.
- For fixed α_j, the map ((a, b), D) → (a + b α_j) D is the L × L product itself. So a pair costs one L × L (99) or
  two K × L (168), never one K × L (84).

**Measured** (1,000 random patterns at each weight, cf_model's 35 nodes):

| Weight | decoded exactly (three-term form) | heads with b = 0 | distinct t = a/b | multipliers by smallest subfield | ratios of two multipliers at one node in K | K-coefficient orthogonal recurrence: locator / breakdowns |
|---|---|---|---|---|---|---|
| 35 | 1,000 | 9 of 35,000 | 4,096 of 4,096 | GF(2^24) 594,807; K 186; GF(2^8) 7 | 8 of 33,966 | 991 / 9 |
| 34 | 1,000 | 9 of 34,000 | 4,095 | 593,865; 127; 8 | 9 of 33,966 | 990 / 10 |
| 31 | 1,000 | 3 of 31,000 | 4,095 | 584,918; 70; 12 | 11 of 33,966 | 995 / 5 |
| 20 | 1,000 | 5 of 20,000 | 4,060 | 474,877; 111; 12 | 14 of 33,966 | 994 / 6 |
| 3 | 1,000 | 0 of 3,000 | 2,117 | 67,000; 0; 0 | 7 of 33,966 | 1,000 / 0 |

- A generic element of L lies in K with probability 1 in 4,096, and in GF(2^8) with 1 in 65,536. The ratio count
  expected from genericity is 33,966 / 4,097 = 8.3; the measured 7 to 14 match it.
- The head ratio t takes every value of K.

**The recursion that does have K coefficients** is the three-term recurrence of the polynomials orthogonal for the
error measure Σ e_k δ_{x_k}, whose moments are the syndromes:
- p_{k+1} = (x + β_k) p_k + γ_k p_{k-1}, with β_k, γ_k in K.
- It finds the locator, but it breaks down on about 1% of shots at weight 35 (a zero ⟨p_k, p_k⟩, a singular Hankel
  minor; Berlekamp–Massey has no such breakdown).
- It needs ⟨x p_k, p_k⟩ and ⟨p_k, p_k⟩, i.e. the moments or modified moments as a second row (headroom §2.1). It is
  the Hankel/Lanczos route, B1, closed.

**Price** (extract, one way, weight 35: 595 pairs, 35 divisions):

| Form | Per pair | Total | Against the base |
|---|---|---|---|
| the base's form | 99 | 58,905 | the base |
| monic heads | 168 | 99,960 | +41,055 |
| hoped-for one K × L | 84 | 49,980 | −8,925, unreachable |
| hoped-for one K × K | 42 | 24,990 | −33,915, unreachable |

No priced path, so the whole-decode pricing the pass asks for does not arise.

## Brief 7, directions 2 and 3 on paper (Dec 4): no lever; with direction 1, brief 7 is DRY for this lane

**Direction 2, convert's classical scale factor κ: the freedom is real, but the base already spends it, and it cannot
reach the inversion.**
- *What κ allows.* The scan reads the stored words linearly at each position β (kit-convert.md §5.2: a free fold, the
  11-AND zero ladder on B(β), then a CCZ with the classical bits of c·E_j). A chart whose read is polynomial in β is
  a classical multiplier G with no root on K*. The scan's constant becomes 1/(β·Pscan(β)·G(β)), and convert must
  return R ≡ G·N / B′ (mod B), deg R < 35. Any other linear chart needs the 35 values solved at the quantum roots,
  i.e. an interpolation that the monomial chart turns into this same inversion modulo B.
- *What κ cannot reach.* B′ = O², and the half-degree Bézout U·O + V·E = 1 (17 steps on (O, E)) gives
  1/B′ ≡ U² + z·V² (mod B). That inversion depends on the data and not on G.
- *Every rewrite that trades the numerator for something else needs a second inversion or a second row.* Two
  examples:
  - With G = 1/P (P has no root on K*): the convergents' determinant gives N·B̃ = P at the roots, so
    R ≡ 1/(B̃·B′). That needs B̃, the other convergent's denominator, which is a second synthesis (the second row
    again), and the inverse of B̃·O², not of O².
  - G = P gives R ≡ N²·B̃ / B′.
- *Where κ is already spent.* The line's projective finish (kit-convert.md §5.3, credited to Syed Asad Ali's public
  decoder) takes G = M, the 17 node quadratics, so the closing becomes 17 L-products forward and 17 L-divisions
  back, with no Hankel and no rotation. The base runs a CRT finish of the same kind at seven points of L (dqi4,
  lane-dqi4.md Dec 3 17:40 to 18:10), priced there:
  - the forward is the Hankel map as middle products, a 4-word by 4-word round in 282 against 294 by evaluation;
  - the return spends 521 a node under the 900 ceiling;
  - the lever left is an in-place L-division kernel under 521 at 40 wires or fewer of scratch, which is kernel
    work, not κ.
- *The one variant nobody priced: R up to a quantum scalar γ* (a fraction-free Euclid with no pivot inversions).
  Removing γ before the scan costs one inversion and 35 K-products, about 1.5k. Pseudo-division scales the remainder
  and both payload words by the pivot at every level, about 3 extra products per coefficient: about 240
  K-equivalents over the levels (est.), about 10k forward. Against that, the pivot inversions it removes are
  4,227 forward in dqi3's half of convert (lane-dqi3.md, Dec 3 22:45), and the base already shares one inverse
  between two quotients. Net about +3k or worse each way (est.). No.

**Direction 3, failures traded: the base already sits at the optimum on every corner named.**
- *Prices.* One failed shot a draw costs 1,451 Toffolis a shot. The weight law (floors.py, the verifier's
  formula):
  - P(w ≤ 17) = 7.7e-7, 0.079 shots a draw: the base already fails all of these (headroom §1.5, 51 of 51);
  - P(w = 18) = 2.7e-6, 0.28 a draw;
  - P(w = 19) ≈ 1.1e-5 (P(w ≤ 20) = 5.45e-5).
- *Pole logic.* The next pole group (w = 18 and 19, about 1.4 shots a draw, +0.6%) must save about 2,000 Toffolis
  a shot to pay. The kit's pole logic for a group is about 550 there and back (est.: a 23-AND zero test, a 24-bit
  cswap, a controlled L-inverse; kit-algebra.md, FD:239-240). No.
- *The extension field.* Each node moved into K fails about 0.85% of shots (an error at the node, 35/4,095), about
  875 shots a draw (headroom B3). No.
- *Approximate zero tests.* In the scan, k < 12 bits gives about 4,025·2^-k false roots a shot (2 at k = 11), each
  a coin-flip phase. On a 24-bit pole test, 16 bits gives about 1.5e-5 a test, about 1.4 shots a draw over 9
  groups, against 8 Toffolis saved a test. No. goodpjw2008's eight cuts (−8 a shot) are the public's share of this.
- *Zero divisors.* A guard costs 22 against a break-even of 8.9 a site (headroom §1.5): unguarded is right, and the
  base is.
- *Carried flags.* Dropping one flag of the scan's 50 carried qubits frees a wire only in the scan; every pass
  touches 900 (family N: over 2,000 Toffolis a qubit). A gap flag is set on about 2^-12 of shots (25 a draw).
  No.

**DRY for brief 7 (directions 1 to 3), with the obstruction each met:**
1. The split chain: the pair is an L × L product. Real coefficient polynomials take generic values at L nodes, and
   the base is already the immittance (split) form.
2. Convert's κ: the inversion of O modulo E does not depend on κ, and κ's one use (a CRT finish) is in the base.
3. Failures: every corner fails far more often than its Toffolis pay for, except the low weights, which the base
   already drops.

Direction 4 ("anything else without a second row") stays open as the brief has it. I have no candidate that passes
"Why nothing beats it".

## Where the probe ended (Dec 3, late; for the Dec 7 review)

Day 1 of 4, and every question of the brief is answered or out of the tools' reach. No kernel under
its public price was found, so nothing goes to the base; the gains are proofs and tools.

| Question | Answer | How sure | Where |
|---|---|---|---|
| 1. K at 39 or 36 through GF(4): mu_4(6) = 13 or 12? | **No: mu_4(6) = 14.** The base's 42 is optimal for its construction | exhaustive frame search, 141M frames, calibrated on the published 2,025 | Log, Dec 3 20:50; `gen/dqi/mu_frames.cc` |
| 2. K anywhere from 34 to 41 | open | floor raised to 34 (code tables); no exact method for this range | headroom.md floor 8 |
| 3. L at 96 | open | out of the frame search's reach (n = q for GF(8^8)) | M3 decided |
| 4. ANDs reading ANDs | stand-ins exact: GF(16) inverse 5 (tower 9); one GF(4) element times two 6 (no discount). GF(64) inverse (19 public, floor 9): **undecided**, the solver cannot reach even the known 19 (14 runs x 55 min, layered and prefix-fixed) | exact where stated; the rest a null that cannot be weighed | Log, Dec 3 night |
| Integrator: one word times two scalars (pair70) | proved as g(d1, d2) plus garbage; exact with `pair70_cancel28` (98 for one word, 70n + 28 for n words sharing two scalars); the base's sites are one word times many: **no site** | proved tables | Log, Dec 3 evening |
| Integrator: runs of 16 and 17 by one word | needs a pointwise discount; none found (GF(4) n=2: 6, also with garbage on the shared word); n=3 at 8 undecided; at most about 100 Toffolis | exact for n = 2 | Log |
| Integrator: in-place L-division under 521 | **built**: 351 at 36 scratch, proved blocks, traced on 240 inputs; the base's rounds share one inverse between two quotients (422 for that part), and sharing from my tables costs 252 against 224 and needs width the round lacks: **no site** | tables proved; kernel traced | Log, Dec 3 night |

Tools that stay: `gen/dqi/kern.cc` (prove and emit a kernel table; targets mulK, mulL, normLK,
times<n>K[~], the subfield blocks, any GF(2^m)), `docs/dqi/tools/kern_tables.py` and `gfkit.py`
(tables by construction), `gen/dqi/mu_frames.cc` (exact bilinear rank of GF(q^n) over GF(q) at
length 2n and 2n+1), `docs/dqi/tools/xag_sat.py` + `xag_decide.sh` (circuits with nested ANDs,
garbage and bilinear modes, orbit and layer symmetry breaking; CaDiCaL), `gen/dqi/kern_div.cc`
(in-place L-division, 351).

## Level table: the kernels

The lane's "regions" are the field kernels under 86% of the base's Toffolis. Price = Toffolis
in the public best's line. Level: L1 taken as public, L4 proved minimal or on a written floor
(`vqcc-lane` skill). Uses are per shot; the base's own census is `dqi`'s milestone M3.

| Kernel | Public price | Floor, and its model | Uses a shot | Level | Ours | Tried, and what it showed |
|---|---:|---|---:|---|---|---|
| product of K (12 × 12) | 42 | 34 for any sum of products of forms (code tables); **42 within GF(4)-bilinear: μ_4(6) = 14, proved here** | 3,524 (the `dqi` census) | L4 in the GF(4) model; open between 34 and 41 outside it | `gen/dqi/kernels/k42_gf4.tbl`, `k42_gf8.tbl`, proved; `k42_gf4` substituted on 3,009 sites by `dqi` (rung 2, base cost) | the frame search (`gen/dqi/mu_frames.cc`): no 13 or 12 over GF(4). Not searched: semilinear GF(4) forms, mixed forms, GF(2)-bilinear 34 to 41 |
| product of L (24 × 24) | 99 | 72 (code tables) | 5,607 GF(16) blocks of 9 (`dqi`) | L1 | `gen/dqi/kernels/l99.tbl`, proved | 96 through GF(8)⁸ or μ_4(12) ≤ 32: out of the frame search's reach (n = q; length far from 2n + 1) |
| norm L → K | 42 | 34 (it is the K product up to CX) | 118 sites with by-products, more inside inversions | as the K product | `gen/dqi/kernels/norm_lk42.tbl`, proved (for `dqi3`) | |
| K-scalar times L (the last step of an inversion of L) | 70 (fused, with a cross term) | 54 bilinear, 43 mixed | about 776 inversions | L1 | | stand-in GF(4): a·(b, c) needs exactly 6 ANDs even nested (all 10 orbits UNSAT at 5) |
| inverse of GF(64) inside each K inverse | 18 to 19 | 9 (any-context) | about 776 | L1 | | stand-in GF(16): exact 5, tower 9. GF(64): the search with a fixed norm prefix did not reach even 19 in 30 minutes; undecided |
| inverse in K | 58 | none written | about 776 | L1 | | its GF(64) part above |

## Cross-file table

Not this lane's: `docs/dqi/lane-dqi.md` holds it. The kernel prices of the public lines are
headroom.md 1.1.

## What is proved, by whom, in which model (milestone M1, Dec 3)

"Bilinear": the kernel is a sum of products l(x)·r(y). "Mixed": products of two forms of all
inputs. "Nested": an AND may read another AND's output. μ_q(n) is the bilinear rank of
multiplication in GF(qⁿ) over GF(q). Sources were read by me or by a reader agent I sent
(marked R); a reader's own inference is marked so.

| Question | Proved | By whom | Model | Still open |
|---|---|---|---|---|
| 1. K at 39: is μ_4(6) = 13? | 12 ≤ μ_4(6) ≤ 14. Lower: μ_q(n) ≥ 2n − 1 with equality iff n ≤ q/2 + 1. Upper: 5 points and 3 quadratic places of the line over GF(4) | Ballet, Pieltant, Rambaud, Randriambololona, Rolland, Chaumine, survey, arXiv 1906.07456 (R); the table is Cenk and Özbudak 2010 | bilinear | **13 and 12 were both open in print.** The survey lists "μ_q(n) = 2n only in Shokrollahi's range" as an open problem, so its converse gives no 13. Cotardo and Zullo (arXiv 2605.12295, May 2026, R) list 12–14 for the symmetric rank and decide nothing. Wang (arXiv 2603.07280, 2026, R): matrix and polynomial products over GF(2) and GF(3) only, extension fields named as future work. Lalani (Toronto, Sept 2026, R): asymptotic only. any-context: undecided, an exhaustive method priced at 1e9 to 1e10 core-seconds (run 37). **Ours: the log, Dec 3** |
| 2. K between 34 and 41 with no tower | floor 34 (not 31): a T-product algorithm, bilinear or mixed, gives a binary [T, 12, ≥ 12] code, and codetables.de has d ≤ 11 at length 33 (R; headroom.md's 31 is Griesmer's bound) | Brockett and Dobkin's argument; Grassl's tables | bilinear and mixed | everything from 34 to 41. Best published bilinear: 42 (Cenk and Özbudak 2010); nothing lower found in print, flip-graph papers included (R). Mixed: nothing in print; any-context's walks found nothing and failed their own calibration at n = 12 |
| 3. L at 96: is μ_8(8) = 16? | a [16, 8, 8] code over GF(8) exists, so the code bound allows 16 (R); 17 is known | codetables.de; any-context run 40: no 16 near the curve constructions | bilinear | 16. Our lemma below does not reach it (it needs n ≥ q + 2) |
| 4. ANDs feeding ANDs | for one or two quadratic forms nesting never helps | Mirwald and Schnorr 1987 (R, abstract) | nested | "It is still not known whether this is true for (n, m)-functions in general" (Boyar and Find, arXiv 1407.6169, R). GF(16) multiply: 9 is the bilinear rank; under general circuits "it remains unclear" (arXiv 2409.07501, R). Morse (arXiv 2608.30238, 2026, R): the 4-term binary polynomial product needs exactly 9 ANDs unrestricted, the 3-term 6. any-context: the GF(8)-sized norm block needs 6 "for all programs" (run 26) |

Two things the reading changed. The K floor is 34. And the public exhaustive searches
(Barbulescu, Detrey, Estibals, Zimmermann 2012; Covanov 2019; Dumas, Lia and Sheekey, arXiv
2602.09577, 2026) all stop at base fields GF(2) and GF(3): nobody has settled a GF(4) case.

## The bench (milestone M1, Dec 3)

- `docs/dqi/tools/kern_tables.py <name>` builds a table from first principles (evaluation on the
  line over a subfield, then a linear solve for the outputs): `k42-gf8` (7 places × 6), `k42-gf4`
  (14 products of GF(4) × 3), `l99` (11 places of GF(16) × 9). They are the public prices,
  computed here, not copied.
- `gen/dqi/kern.cc` (`gen_dqi_kern check | emit | model`): the table format is in its header.
  A table without `tmp` rows is proved by comparing every coefficient of the quadratic
  polynomial of every output bit with the target's (300 coefficient vectors for K, 1,176 for
  L); a table with ANDs of ANDs is run on all 2ⁿ inputs. The emitter writes one CCX a row, on
  the wires the forms read; a `tmp` is a CCX into scratch, erased by measurement.

| Table | `gen_dqi_kern check` | `vqk cost` of the emitted circuit | `vqk trace` against the model, random inputs |
|---|---|---|---|
| `k42_gf8.tbl` | proved, 300 compared | Q 36, 42 CCX | 20 of 20 OK |
| `k42_gf4.tbl` | proved, 300 compared | Q 36, 42 CCX | 20 of 20 OK |
| `l99.tbl` | proved, 1,176 compared | Q 72, 99 CCX | 20 of 20 OK |
| the 42 with two rows moved to scratch (a test of the nested path) | proved on 2²⁴ inputs, 0.35 s | Q 38, 42 CCX, 2 HMR | 10 of 10 OK |
| the 42 with one output bit flipped (a test of the checker) | rejected at the first coefficient | | |

## The frame lemma (the method behind the μ_4(6) search)

F = GF(qⁿ), k = GF(q), Tr the trace to k. An algorithm of length T is T triples with
Tr(abc) = Σ Tr(u_i a) Tr(v_i b) Tr(w_i c). R_i is the form (b, c) ↦ Tr(v_i b) Tr(w_i c), B_a the
form (b, c) ↦ Tr(abc). Assume T is the least length there is.

1. *The code.* The R_i are independent (else one is dropped). C = {c(a) = (Tr(u_i a))_i} has
   dimension n, and c(a) is the only way to write B_a in the R_i. B_a has rank n for a ≠ 0, so
   every word has weight ≥ n: C is a [T, n, ≥ n] code.
2. *Frames.* If c(a) has weight exactly n, on a set I, then the v_i (i in I) are a basis of F,
   and w_i = a·v_i\*/c(a)_i with v\* the dual basis for Tr(xy). Call I a frame at a. The
   symmetry (u, v, w) ↦ (αu, βv, w/αβ) moves a frame to a = 1.
3. *A frame exists* when no [T, n, n + 1] code exists. For q = 4, n = 6: [12, 6, 7] would be MDS
   and [13, 6, 7] does not exist (codetables.de: by shortening to [10, 3, 7], a 10-point set in
   the plane over GF(4) with at most 3 on a line; the largest has 9).
4. *A pencil.* Let F be a frame at 1 and Z the other T − n positions. The words that vanish
   on Z are the multiples of c(1), so C restricted to Z has dimension n − 1. No word has one
   nonzero on Z: its q translates by multiples of c(1) would each vanish at most once on F, and
   the n positions of F each vanish in exactly one translate, but n > q. So the dual of the
   restriction is a code of dimension T − 2n + 1 with no zero column. For T = 2n it has
   dimension 1: every two positions of Z carry a word of C that is zero on the rest of Z. For
   T = 2n + 1 its columns are n + 1 points of a line with q + 1 points: two coincide when
   n > q, with the same conclusion. Take such a word c(a') on F + {i, j}. Its q translates
   c(a' + γ) have weight 2 + n − z_γ ≥ n, so z_γ ≤ 2, and Σ z_γ = n: at least n − q of them
   vanish on exactly two points of F. With n ≥ q + 2 there are two, at a₁ and a₁ + δ, on
   disjoint pairs P₁, P₂ of F: the frames (F − P₁) + {i, j} and (F − P₂) + {i, j}.
5. *Two pencils.* For T = 2n every two positions of Z give a pencil. For T = 2n + 1 the n + 1
   columns fall in at most q + 1 classes; either two classes hold a pair each or one class
   holds three positions, since n + 1 > 2 + q. In both cases the frame has two pencils (two
   different lines {a₁ + γ}), each with its own pair of extra positions.
6. *What a pencil forces.* Write U = span(v_P₁), s = 1/a₁. Comparing the two dual bases on
   (F − P₁): s·v_l = e_l v_l + (an element of U) with e_l in k\*, for l in F − P₁, and
   v_i, v_j span a₁U. The translate at a₁ + δ vanishes on P₂ exactly when e_l = 1/δ there, so
   span(v_P₂) = tU with t = a₁/(a₁ + δ). No other e is 1/δ, and no e is taken three times
   (a translate would vanish three times). So every frame with a pencil is: a 2-dimensional U
   (up to F\* and Galois), t outside k, δ in k\*, two points of U, two of tU, and the other
   n − 4 basis vectors among the points of (s − e)⁻¹U, e in k\* − {1/δ}, at most two for each e.

The search (`gen/dqi/mu_frames.cc`). Enumerate these frames (δ = 1 without loss: a₁ is fixed
up to k\* only). For each, find every pencil it has by linear algebra: the s for which
multiplication by s is diagonal on four basis vectors modulo the other two is the null space of
the 12 products v_j\*v_l. Keep frames with two pencils. Then finish each frame in every way:

- *Two pencils in different classes* (their pairs of extra points independent modulo the
  frame): frame and the two pairs span everything an algorithm of length 2n + 1 spans modulo
  the B_a (dimension n + 1), so its other points are rank-one vectors of that span. A vector
  (l_1..l_{n−1}) is rank-one exactly when l_d = v·w^(q^d): three table lookups reject almost all,
  so the span is walked whole: q^(n−1) vectors of the frame's span, for each of the 10 × 10
  choices of the two pairs and each of the q − 1 ratios between them.
- *Two pencils in one class, or sharing a point* (a class of three): the span is one short;
  every rank-one form (1,863,225 for GF(4⁶)) is run against it. This is the completion the
  first calibration used.
- *Length 2n*: all extra points lie over frame and one pair; the same walk sees them, and an
  algorithm shorter than T is reported as such.

A minimal algorithm of length T has such a frame, so finding none is a proof.

What checks the program, not the proof: on every enumerated frame the pencil it was built from
must be found again by the scan (the count of misses is printed and must be 0); every
algorithm reported has been checked on all triples of basis vectors; and each frame is
finished once, from one of the ways it is built (`--no-canon` finishes it from all of them and
must agree).

## Log

**Dec 3. Read; the bench; the frame search calibrated.**

- Read any-context's log (240 lines), headroom.md, public.md 5.5 and 5.6, the kit's
  `field.py` and `mul99/kernels.py`. Three reader agents: the two arXiv papers of the brief's
  question 5 and a literature pass (the table above). None of the three papers settles a
  question of ours.
- The bench: above.
- **Calibration of the frame search on a case with a published count.** GF(16) over GF(2),
  9 products: `gen_dqi_mu_frames --q 2 --n 4 --T 9` enumerates 180 frames (0 without their
  pencil), completes 78, and finds 406 algorithms whose images under scaling and Frobenius are
  **2,025 algorithms: exactly the count of Barbulescu, Detrey, Estibals and Zimmermann** (their
  table, quoted in Estibals's thesis: "F_2^4, rank 9, 2025 / 2025"). With `--T 8`: none
  (μ_2(4) = 9). 0.03 s.
- GF(4⁴) with 8 products (a case with n < q + 2, so outside the lemma; a test of the GF(4)
  arithmetic only): 4,669 algorithms found, each checked on all 64 triples; 88 s on 8 threads.
  That run and the start of a GF(4⁵) run went outside the CPU queue by my mistake (a
  foreground test that grew); stopped, and everything since is queued.
- **GF(4⁶): the frames counted** (`runs/dqi/mu/q4n6T13_frames.log`, the first version of the
  program, 8 threads, 13 minutes): 93,093 subspaces U in 10 classes; 121,104 triples
  (U, t, δ); **423,072,000 frames, none without its pencil**; 191,923,992 of them have a second
  pencil (16,082,002 distinct frames). The second pencil is no accident: when the last two
  basis vectors take the same e (the pencil has three frames, "type O"), the five spaces
  (s + γ)⁻¹U, γ on the projective line over GF(4), hold the frame (three of them), the pencil's
  pair (a fourth) and a second pencil's pair (the fifth), always. 20 of the 45 choices of the
  last two vectors are of this type: 44%, as counted. So "two pencils" does not thin the
  frames and the completion has to be fast: rewritten as above. That first run also held 16
  million frames in memory (about 5 GB) on a queue ticket that said 2 GB: my mistake; the
  rewrite keeps nothing.
- Calibration repeated on the rewrite: GF(16) over GF(2), 9 products, **2,025 again** (428
  found; the same 2,025 with `--no-canon`), 8 products none.
- **The completion checked against an independent one.** With frames finished by the walk and
  the class scan, the program was run with `--verify-scan`: each thread's first class scans
  repeated by the brute-force completion (every rank-one form reduced against the span,
  sorted into classes, every class tried). The first comparison counted point sets and
  disagreed on 104 of 450 scans; printed, every disagreement was the same algorithm written
  with different points of the same span (an algorithm's forms can be any basis of its span).
  Compared as spans: **1,539 scans on GF(4⁵), 96 on GF(4⁶), none differ**
  (`runs/dqi/mu/q4n5T11_verify.json`, `q4n6T13_verify.json`).
- Further runs of the final program, for what they show of its reach: GF(4⁴), 8 products, the
  whole space (`q4n4T8.json`; outside the lemma, n < q + 2): 11,960 algorithms, 6 minutes on 4
  threads. GF(4⁵), 11 products, 4 of 64 slices: 104,401 algorithms (any-context proved
  μ_4(5) = 11 by their own exhaustive search; we agree that 11 is reached).
- **The GF(4⁶) run** (`runs/dqi/mu/run_q4n6.sh`: 8 queue jobs of 8 of the 64 slices of t,
  the binary frozen as `runs/dqi/mu/gen_dqi_mu_frames.run`, SHA-256 in `binary.sha256`; one
  part takes 10 to 17 minutes on 8 long threads at 214 MB). Parts 0 and 1 finished before
  the 13:19 stop; part 2 was killed by it and was run again. **Parts 0 to 2: 52,880,000
  frames, none without its pencil, no anomaly, no algorithm of length 13 or 12.**

**Dec 3, after the move to Opus 5.5. M4 begun: ANDs that read ANDs.**

- `docs/dqi/tools/xag_sat.py`: the general model (an AND reads XORs of inputs and of earlier
  ANDs) as CNF with native XOR lines for cryptominisat5. Symmetry breaking added today: a gate
  is fixed by the 2-dimensional space its two forms span, so the forms must be that space's
  reduced basis; no gate unread; and the first gate fixed to one representative of each
  orbit of 2-dimensional form spaces under the target's own symmetries (`--orbits`, `--rep`:
  2 orbits for GF(16) inversion, 4 for GF(64), 15 for the GF(16) product). With them the GF(16)
  inverse at 4 ANDs is UNSAT in 0.7 s (49 s before) and 5 is found in 0.02 s: **the stand-in's
  exact minimum is 5** (Boyar and Peralta's number), where the tower (norm 3, GF(4) inverse 0,
  two GF(4) products sharing an operand 6) costs 9. At the stand-in, nesting beats the tower
  by 4 of 9.
- What that means for the decoder: every inverse of K = GF(2¹²) is a tower, 58 = norm 15 +
  inverse of GF(64) 18 + products 25 (public.md 5.5), and the inverse of GF(64) is itself a
  tower (norm 6, GF(8) inverse 3, two GF(8) products 10; 19 in the parent kit's
  `inverse6_init19`). any-context's lower bound for it is 9. About 220 inverses of K a shot,
  so each AND off the GF(64) inverse is about 220 Toffolis (0.07%).
- From scratch the solver does not reach these sizes: GF(32) inverse at 8 and 10 ANDs
  undecided in 75 s; GF(64) inverse at 20 (a size that exists) not found in 3 minutes even with
  the 6-AND norm fixed (`runs/dqi/xag/`). So a large-neighbourhood search: `--fix FILE` keeps the
  first gates of an earlier result and asks for the rest. The norm x⁹ of GF(64) takes 6 ANDs
  (found in 26 s; 5 undecided in 50 s), `runs/dqi/xag/norm6_K6.json`.
- **Tony Li's D16 block, read as a map** (his `d16/inputs_70.tsv`, `outputs_70.tsv`, read as
  data; Apache-2.0, `credits/dqi/src-tonylica-generators.md`). The 70 products over three
  12-bit words compute A = C(w₀, w₂) + Φ(w₀, w₁) and B = C′(w₁, w₂) + Φ′(w₀, w₁). The w₂
  blocks are field products: for every one of 60 random nonzero w₀ (and w₁) the map w₂ ↦ A
  (w₂ ↦ B) has rank 12. The (w₀, w₁) blocks have rank 6 to 9. So D16 is a scalar of K times an
  element (w₀, w₁) of L, plus a lower-rank product of the element's two halves: 70 mixed
  products where the scalar times the element alone costs 84 as two products. That is the
  shape of the last step of every inversion of L (x^q times N⁻¹), which the `dqi` lane finds
  at 168 a unit with by-products left behind. Its floors: 54 bilinear (for a fixed nonzero
  scalar the map has rank 24: a [T, 12, ≥ 24] code, Griesmer), 43 with mixed products.
- The plain shared-operand product a·(b, c) is the stand-in for that block (any-context: no
  discount in the bilinear model over GF(4) and GF(8)). Asked of the nested solver next
  (`mulsh2`, `mulsh3`).
- **The solver matters more than the encoding.** On the GF(4) shared-operand product at 5
  ANDs (10 first-gate orbits) cryptominisat left every orbit undecided at 60 s; the same CNF
  with its XORs chained into clauses (`docs/dqi/tools/xor2cnf.py`) is UNSAT in 8 to 11 s an
  orbit with CaDiCaL and 20 to 60 s with kissat. `xag_sat.py` now runs CaDiCaL by default
  (`--solver`), and the M4 questions are queued again with it (`runs/dqi/xag/run_m4.sh`, one
  decision a queue job, long class, 1 thread).
- **M3, decided.** (a) L at 96 is not reachable by the frame search: GF(8⁸) has n = q, where
  the pencil argument fails (a word with one nonzero outside a frame is allowed), and the
  field has 2.4 million projective points, so 5.7e12 rank-one forms against 1.9 million for
  GF(4⁶). The other road to 96, μ_4(12) ≤ 32 over GF(4), is far from 2n + 1 = 25, where the
  lemma lives. Both stay open, as any-context left them. (b) No mixed-model walk for K: a walk
  that cannot be calibrated at n = 12 (any-context's failed there, after 1.2e11 quadratic
  flips) adds a null nobody can weigh; the CPU went to exact questions instead.
- **Exact, nested model: one element of GF(4) times two needs 6 ANDs.** `mulsh2` (a·(b, c),
  6 inputs, 4 outputs) at 5 ANDs is UNSAT on all 10 first-gate orbits with CaDiCaL
  (`runs/dqi/xag/mulsh2_K5.jsonl`); 6 is found. any-context had 6 in the bilinear model;
  letting an AND read another AND does not help either. The stand-in of the shared-operand
  block (the last step of every inversion of L) has no discount at GF(4).
- **The handover, ready before it is needed.** The `dqi` lane's M5 (main, 43de7d9) puts any
  `mulK` table into the base on every plain product site, each proved; my `k42_gf4.tbl` went
  through on 3,009 sites at the base's cost. So a search result has to become a table:
  `kern_tables.py from-uvw <gen_dqi_mu_frames result>` writes 3 ANDs for each product of
  GF(4) (A = p₀q₀, B = p₁q₁, C = (p₀+p₁)(q₀+q₁); real part A + B, ω part A + C). Tested on the
  search's own GF(4⁴) algorithm: a 24-row table that `gen_dqi_kern check` proves is the
  product of GF(256) (target `mul8:11d`, added for this test); a corrupted row is rejected.
  A 13-product algorithm of GF(4⁶) would be a 39-row `mulK` table the same minute.
- **The GF(64) inverse by large-neighbourhood search: no answer.** With my 6-AND norm and its
  3-AND GF(8) inverse fixed (`pow54_K9.json`), the inverse at 19 ANDs (the public price) is
  undecided after 30 minutes of CaDiCaL (`runs/dqi/xag/inv6_fix9_K19.json`), so 18 was not
  asked. any-context's sub-block results explain why this prefix is the wrong one: the two
  scalar products alone need 11 or 12 on fresh variables, and the public 19 = 6 + 3 + 10 gets
  its 10 only by reusing by-products of its particular norm circuit ("reuse two redundant raw
  norm directions as output", the parent kit's `inverse6_init19`). A search below 19 has to
  choose the norm and the rest together; at 64 rows and 18 ANDs that is beyond this encoding.
  Left open, with the tools (`xag_sat.py --fix`, `xag_decide.sh`).
- **For `dqi3` (started Dec 3 on the return trip's divisions in L):** the norm L → K as a
  proved table, `gen/dqi/kernels/norm_lk42.tbl` (`kern_tables.py norm42`): N(a + by) =
  a² + ab + x¹¹b² as the 42 rows of the K product on (a, b) and the squarings as `lin` rows
  (CX only). `gen_dqi_kern check`: proved against `normLK` (300 coefficient vectors); emitted,
  Q 36, 42 CCX, 5 of 5 random inputs trace OK. Conventions as `mulL`: a in bits 0 to 11, b in
  12 to 23, y² = y + x¹¹ (the base's basis of L may differ: a change of basis is CX only).

**Dec 3, 20:50. M2 answered: μ_4(6) = 14. K at 39 (and at 36) through GF(4) is impossible.**

- All 64 slices of the GF(4⁶) search ran (`runs/dqi/mu/q4n6T13_part0..7.json`; parts 0 to 5
  and 7 here through the queue on the frozen binary `gen_dqi_mu_frames.run`, part 6 on the
  Dell built from the same source, SHA-256 `8faefca6…` of `gen/dqi/mu_frames.cc`, after its
  own GF(16) calibration gave 2,025 again). The slices cover 0 to 63 once each. In all:

  | | |
  |---|---:|
  | 2-dimensional U up to F* and Galois | 10 classes |
  | (U, t) pairs | 40,368 |
  | frames enumerated | 141,024,000 |
  | frames whose generating pencil was not found again | **0** |
  | anomalies (a pencil's pair not independent, a dual basis missing) | **0** |
  | frames with two pencils | 63,974,664 (16,084,264 finished, one generation each) |
  | choices of two pairs walked | 1,981,911,864 |
  | rank-one vectors tested | 6.43e12 |
  | class scans | 141,336 |
  | candidate point sets checked | 301,777,776 |
  | **algorithms of length 13 or 12 found** | **0** |

  Core time: about 2.3 core-days (16 to 17 minutes a part on 6 or 8 threads here, 9 minutes
  on the Dell's 14); peak 214 MB.
- **What it proves.** By the frame lemma above, a multiplication algorithm of GF(4⁶) over
  GF(4) of minimal length 12 or 13 contains a frame with two pencils, built from a U, a t and
  basis vectors the search enumerates; finishing every such frame in every way found nothing.
  So μ_4(6) ≥ 14, and the 14 of the interpolation algorithm is optimal: **μ_4(6) = 14**. The
  literature had 12 ≤ μ_4(6) ≤ 14 (Cenk and Özbudak's table, the 2021 survey, Cotardo and
  Zullo 2026); any-context left it undecided (runs 36, 37). As far as the reading went, this
  value is new.
- **What it rests on.** (1) The lemma, written out above and checked by hand, not by a proof
  assistant. (2) The program: it reproduces the published count of 2,025 nine-product
  algorithms of GF(16) over GF(2) and finds none with eight; its fast completion agreed with
  the brute-force one on 1,635 scans; every one of 141 million frames had its own pencil found
  again; two builds on two machines. (3) Exactly what the model is: products of GF(4)-linear
  forms of x and of y, each a product in GF(4) (3 Toffolis), summed with GF(4) coefficients.
- **What stays open** (none of it searched here): 13 products of GF(4) whose forms are only
  GF(2)-linear (semilinear: Frobenius inside a form); products of forms mixing x and y over
  GF(4); and any GF(2)-bilinear or mixed algorithm of 34 to 41 products that is not built
  from GF(4) products (question 2). The base's 42 is the GF(4) construction (the `dqi` lane's
  census), and the cheapest way under it that anyone named is now closed.
- headroom.md 3.2 (a) corrected in the same commit.

**Dec 3, evening. The integrator's reorder: the "one word times two scalars" pair first.**

- **pair70, proved** (`gen/dqi/kernels/pair70_tonyli.tbl`, Tony Li's D16 rows copied as data by
  `kern_tables.py from-d16`, credited): `gen_dqi_kern check` with the new target `times2K~`
  (one word g times scalars d1, d2, up to a function of the scalars alone) proves it is
  g·d1 and g·d2 plus garbage: cross terms d1·d2 spanning 9 forms (least alternating rank 8,
  some output's form of rank 24) and linear terms. Read as `times2K` (pure) it is rejected.
- **Its structure**: the 70 rows are 14 groups of 5, one per GF(4) product of the base's
  construction (grouped by the word's evaluation), each the 5-AND GF(4) kernel with garbage on
  the scalars, the same 5 our solver finds for one GF(4) element times two with garbage on the
  b's (`mulsh2_2`, 5 SAT with `--garbage b`; pure it is 6, and 5 is UNSAT with garbage on
  the shared a, all 10 orbits). Each group leaves one bilinear form of rank 2.
- **The cancellation**, `gen/dqi/kernels/pair70_cancel28.tbl` (`kern_tables.py cancel70`): 2
  products l(d1)·m(d2) per group, 28, plus CX. `kern_tables.py join pair70 cancel28 times2K`
  is proved by `gen_dqi_kern` (98 rows: exact). Floor for any cancellation: 12 (one output's
  garbage form has rank 24, an AND adds at most 2); the `dqi` lane's bound was 10.
- **Prices.** A lone pair: 98 against 84, a loss; with the best conceivable cancellation 82,
  2 a pair: the pair lever at the `dqi` lane's 59 sites (one word x times y1, y2: garbage on
  the y's, new at every site) is closed, as `dqi` concluded on its own. Where the SAME two
  scalars multiply many words (the parent kit's `pair_level`: a degree-1 quotient
  (q0, q1) times every word of a polynomial), pair70 per word plus one `cancel28` fanned out to
  every target costs 70n + 28 against 84n: 0 at n = 2, −14 at n = 3, −196 at n = 16, −210 at
  n = 17. Checked on a 3-word run (900 random products, 0 mismatches; exact by the joined
  proof, since each word's targets get pair70 and the same scalar-only cancellation).
- **Garbage on the shared word does not help** (GF(4), n = 2: 6, the same as pure; GF(4), n
  = 3 at 8 undecided). The freedom is on the side that varies.
- **The base's shapes decide it.** `dqi`'s map (lane-dqi.md, 16:10): 59 planned pairs x·y1,
  x·y2 and one run of 16 and one of 17 products by one word, x·y1 .. x·yn, x shared in every
  case. Pair70's saving needs two shared scalars over many words; here the scalars are the y's,
  new at every product, so its garbage cannot be shared, and garbage on the shared x adds almost
  no freedom (one quadratic form a point at GF(4)). What is left for the runs is a pure discount
  per evaluation point, one element times three under 3 x 3 at GF(4) (deciding 8 now) or one
  times two under 12 at GF(8) (deciding 11 now): at most about 100 Toffolis on the 33 products.
  `pair70_cancel28` stays on the shelf for any place where two scalars multiply a polynomial.

**Dec 3, night. The in-place L-division (the integrator's 22:00 question, from dqi4's DRY).**

- **Built and verified: `gen/dqi/kern_div.cc`** (`gen_dqi_kern_div emit | model`): x -> x/y in L,
  y kept, **351 Toffolis, 36 qubits of scratch** (Q 84 for the standalone circuit), from proved
  tables: l99, norm_lk42, k42_gf4, and six new blocks in K's subfields built by
  `docs/dqi/tools/gfkit.py` (evaluation designs, outputs solved by linear algebra) and proved by
  `gen_dqi_kern` against its own C++ field definitions: norm6 N -> N^65 (15), scal64 (N, t) ->
  N^64 t (30), norm3 (6), inv8 (3), scal8 (12), mul64 (15). Steps: x *= conj(y) (99; old x
  measured, paid at the end by CZs against y), N = Norm(y) (42), u = 1/N with N kept (66: M =
  N^65, 1/M through GF(8), N^64/M; every intermediate erased free because each is a quadratic
  function of what stays: tt = Norm6(u), P = Norm3(tt), n3 = inv8(P), M = Norm6(N)), both halves
  times u (84; old halves erased free against N), u erased (60: measured first, its phase paid
  once 1/M is rebuilt), N and the deferred phase free. The parent line's 'dr' is the same shape
  at 315 (its cached 12-bit inverse is 58 where ours is 66, and it erases u by a classical-
  controlled phase, 36, where ours rebuilds, 60).
- Verified: `vqk trace` on 240 random (x, y != 0), 2,048 outcome streams each: x = x/y, y
  unchanged, no dirty qubit, no outcome-dependent phase; a wrong expectation is caught. The proof
  for every input is the composition: each table proved, each erasure's identity checked on
  every element (Norm6(1/N) = 1/Norm6(N), Norm3(1/z) = 1/Norm3(z), 1/N = N^64 (N^65)^-1,
  1/z = z^8 (z^9)^-1: all of K* and GF(64)*), the rest algebra (o = h/N, so h = o N).
- **No site for it in the base** (dqi4's answer, inbox 17:11): each round of unconvert's CRT
  finish divides TWO values by one Lambda(a), out of place, with a Lambda'(a) product between, and
  the base makes 1/Lambda(a) once (126) and erases it once (98): 422 for the two quotients. A
  division per quotient costs about 601 against the base's 521. Sharing an inverse from my
  tables: N 42 + u 66 + 1/Lambda = conj(Lambda) u (84) + u erased 60 = 252 to make and erase,
  against the base's 224, and it needs u (12 wires) live across the two products, which run at
  900 live: the width wall dqi4 found. Closed. The kernel stays for any place that divides in
  place (the parent line's own reverse used it seven times).
- The runs' last question, one GF(4) element times three under 9 (pure mixed, 8 ANDs): undecided
  on all 10 first-gate orbits at 300 s each (`runs/dqi/xag/mulsh3_2_K8_pure.jsonl`); GF(8) one
  times two at 11 was undecided on its first orbit at 900 s and stopped. Worth at most about 100
  Toffolis on the base's 33 run products: left open, not worth more CPU.
- **The GF(64) inverse, closed as out of reach.** A 14-run CaDiCaL portfolio on the Dell (seeds
  1 to 7, 55 minutes each), shape layered as the tower (norm 6, GF(8) inverse 3, products 10 or
  9): **all 14 undecided, the 19-AND calibration included** (`runs/dqi/xag/dell_inv6_K1*_s*.json`).
  A search that cannot find the public circuit cannot speak about 18. The GF(64) inverse stays at
  19 public, floor 9.

## dfthcsos loaders

From Dec 3, late, this lane works the dfthcsos loader engine's solver side: notes in
`docs/dfthcsos/lane-dqi2.md`.
