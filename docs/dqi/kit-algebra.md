# The parent kit's decoder at word level (reference for reading the base)

What this is: a reading of team ThemBones' published generator kit, the readable ancestor of the
DQI base `3fb3bafb43fe` (Tony Li's decoder is a compacted descendant of the same line). Source:
`data/public/_src/dataset/danishlynxthembones/vqcc-thembones-milestone-generators/` (Apache-2.0;
`credits/dqi/src-thembones-generators.md`). It was read as text on Dec 3 by a subagent of the
`dqi` lane; nothing in it was run. Every formula carries the file and line it was read from, so
it can be checked. It describes the kit, not the base: where the base differs (measured with
`docs/dqi/tools/reader.py`), `docs/dqi/lane-dqi.md` says so. "Your counts" and "the context I was
given" in the text are the lane's measurements on the base, passed to the reader as questions.


Read as text only; nothing was run or imported. Every formula carries `file:line`.

Path abbreviations (all under
`/home/jake/code/vqcc-dqi/data/public/_src/dataset/danishlynxthembones/vqcc-thembones-milestone-generators/vqcc-thembones-milestone-generators.zip.d/dqi/`):

- `K5/` = `kit/kv_unfused5/`
- `PB/` = `kit/kv_unfused5/playbook/kit/decoder/`
- `FD` = `PB/final_decoder/decode.py` (the skeleton every later layer patches)
- `XS` = `K5/exp/r-main/narrow240/exact_subs.py`
- `PJ` = `PB/exp/jet24/pro_jet.py`
- `T/` = `tools/` (the ThemBones "line": patches applied on top of the kit; partly published)

Notation: K = GF(2^12), L = GF(2^24), `+` is XOR. A 24-qubit register is `(lo, hi)` = two 12-bit words = `lo + hi*y`.

**How sure each part is.** The kit is a stack of about 60 monkey-patching installers (each replaces functions in a
private copy of the previous decoder's function graph, some by code identity found at build time). I followed them
by reading; I could not execute them, so "production uses X" means "the installer chain names X and asserts it found
its target". Sections 5 and 6.1 were read by two helper agents under the same rules and merged here; I spot-checked
them against what I had read but not line by line.

---

## 0. Which modules are the production path

Entry: `K5/build.py:22` loads `K5/decode_carry_round7.py` and calls `decode(b, S, E)`.

1. `K5/decode_carry_round7.py:11-14`: `import decode_next_best` (the base), `flag_carry.install(base.decode)`, then
   `from decode_trace_merged_completed_return import decode`.
2. Base chain (each file imports the previous one and installs one change):
   `K5/decode_next_best.py:11` -> `exp/next/a23/decode_mixed_extra_combo7.py` -> `decode_mixed_combo7.py` ->
   `exp/next/root/decode_combo7.py` -> `decode_combo6.py` -> `exp/next/a19/decode_frobenius_cap898.py` (executes the
   text of `exp/next/a13/decode_inv72_cap898.py` with one import swapped) -> `exp/next/a01/dispatch.py:14`
   (`install(16, 900)`) -> `K5/decode_best.py:14` -> `exp/new/root/decode_norm5log7.py` ->
   `exp/new/a16/decode_norm5log7_character.py` -> `exp/new/a14/decode_nine_character.py` -> `decode_character.py` ->
   `decode_owner_cap900.py` -> `decode_owner.py` -> `exp/new/root/fast_base.py:17` -> `K5/decode_q8q9.py`.
3. `K5/decode_q8q9.py:28-33`: front half (mask projection, initial map, extract, synthesis) =
   `K5/decode_frontier.py` -> `exp/frontier/root/decode_combo_v18.py` -> v16 -> v15 -> v14 -> v13 -> v12 -> v11 -> v9
   -> v8 -> v7 -> v6 -> v5 -> v4 -> v3 -> `exp/r-main/narrow240/decode_combo.py` -> `XS` -> `FD`.
   Back half (convert) = `convert_safe` taken from the closure of `K5/research/production/final_root_v3.py`
   (`research/production/selected.py`, `ported.py`, `prior/decode_backhalf_q7.py`).
4. Stage order of the built decoder, `K5/exp/round7/root/decode_norm_deferred_flag_unsynthesis.py:12-25`:
   `project` (masks), `linear_words(S, matrix)`, `extraction(S)`, `synthesize(S, pole)`, `convert_safe(A, B,
   monic_root=True)`, `scan`, `convert_safe(..., True)`, `consume_synthesis` + `route_words` (the un-synthesis is NOT
   the mirror `undo()`, see 6.1), `extraction(S, True, et)`, `linear_words(..., True)`, `restore`.

Not on the production path (but they explain names): `PB/decode.py` (the 883-qubit "baseline": singleton-first nodes,
289 jets, outer fold), `PB/exp/decoder/{extract,synthesis}.py` (the oldest form: 35 simple nodes, triangular extract
with 595 L-inverses), `PB/exp/partial_gauge`, `tail_alias`, `safe_scalar/converter.py` in its unpatched form, and most
of `exp/next/a02..a27`, `exp/round7/a01..a12` (experiments: Schur pivots, column returns, shrinking sweeps).

---

## 1. Conventions

**K.** GF(2^12), modulus x^12+x^6+x^4+x+1 = 0x1053 (`PB/exp/arithmetic/field.py:340`, `PB/exp/confluent_extract/model.py:12`,
`T/dqi_x12c_gf.py` docstring line 3: "primitive element 2"). Word bit i = coefficient of x^i; register S_i = qubits
12i..12i+11 (`K5/build.py:31-33`). `field(n) = km.GF2Field(n)` (`field.py:61`).

**L.** L = K[y]/(y^2 + y + K0), K0 = 2048 = x^11 (`PB/exp/decoder/common.py:12`; it is "the smallest trace-one word",
`field.py:349`, asserted by `PB/decode.py:29`). Element `a | (b<<12)` = a + b*y; the LOW word is a (coefficient of 1),
the HIGH word is b (coefficient of y).
- product: (a+by)(c+dy) = (ac + K0*bd) + (ad + bc + bd)*y (`common.py:39-41`)
- conjugate: conj(a+by) = (a+b) + b*y, done as `cx(hi, lo)` (e.g. `FD:353`)
- norm: N(a+by) = a^2 + a*b + K0*b^2 in K (`common.py:42-43`; circuit `PB/exp/noscratch/schedules.py:12-16`)
- inverse: 1/(a+by) = ((a+b)*t) + (b*t)*y, t = 1/N (`common.py:42-44`)
- square root: sqrt(y) = y + sqrt(K0) (`T/r37_dqi_ext_chain.py:153-156`); squaring/sqrt of a 24-bit register is a
  free linear map (`FD:286-297` `external_square24`).

Three bases of L occur inside kernels (all related by free GF(2)-linear maps):
1. decoder basis (lo, hi) above;
2. "standard GF(2^24) polynomial basis" of `km.GF2Field(24)`: `extension_columns(K)` (`field.py:336-355`); the 99-term
   product tensor and the jet kernel work here (`PB/exp/mul99/kernels.py:47-50`, `PJ:153-161`);
3. tower basis r + g*w, w^2 + w = K24 (`tower(24)`, `field.py:160-175`), with r = a + c*b, g = b for the constant c
   solving c^2 + c = K0 + K24 (`field.py:351-354`: y = w + c). The subfield coordinates are in the same K basis
   (`embed = root^i`, root a root of the K modulus, `field.py:169-170`). Norm = r^2 + r*g + K24*g^2 (`field.py:181-185`).
   `tower(12)` (K over GF(64)) and `tower(6)` (GF(64) over GF(8)) are the same construction one and two levels down.

**Nodes (production geometry, `FD:22-41`).** NOT 35 simple nodes. There are 17 DOUBLE nodes and one double node at 0:
- group g = 0..16: c_g = 2g, gamma_g = c_g + y (`gamma = c|4096`), kappa_g = c_g^2 + c_g + K0, minimal polynomial
  q(x) = x^2 + x + kappa_g, multiplicity 2 (value and derivative); it owns heads 2g and 2g+1 and words 4g..4g+3
  (`FD:24-29`).
- "zero group": the point x = 0 in K with multiplicity 2 (value and derivative), head 34, words 68, 69 (`FD:30-32`).
- `ks[i] = kappa_{i//2}` for heads i = 0..33, `cs[i] = c_{i//2}` (`FD:45-46`); q_i(x) = x^2 + x + ks[i].
- node polynomial P(x) = x^2 * prod_g (x^2 + x + kappa_g)^2, degree 70 (`FD:23,29`); `Pscan = P / q_0` (`FD:47`).
- no reordering of nodes: groups are processed in increasing g, then the zero group.
- `corrections[i] = sum_{j<i} 1/ks[j]` (zero node) and per group `c_i = sum_{j<i} 1/(ks[j] + kappa_g)` (`FD:48-50`,
  `FD:397-401`); both sums are 0 over all heads because ks comes in equal pairs.

(Other geometries in the tree: `PB/exp/decoder/extract.py:7-16` = 35 simple nodes c = 0,2,..,68, the original
design; `PB/exp/confluent_extract/model.py:29-46` = one simple node at y plus 17 double nodes c = 2..34, used by the
883-qubit baseline `PB/decode.py`. Neither is the production geometry.)

**Syndromes.** S_j = sum_e eps_e * X_e^(j+1), j = 0..69, X_e = alpha^(position), alpha = 2 (exponents 1..70):
`PB/exp/confluent_extract/model.py:117-124` (`start = w/P(root)`, `error = start/root`, `syndrome[j] += start*root^j`),
`PB/exp/mask_projection/kernel.py:82-84,100-101` (the phase paid is Tr(sum_k S_k F_{k+1}) for F(beta) = sum_k F_{k+1}
beta^(k+1)), `T/dqi_arch_model.py:7` ("Y'_k = Y_k X_k"). This agrees with the official verifier in this repository,
`/home/jake/code/vqcc-dqi/data/verifiers/dqi/verify_submission_dqi.py:8` ("S_i = sum_j e_j alpha^{(i+1) j}").

**Before the initial map: mask projection (0 Toffolis, 0 quantum arithmetic).** `PB/exp/mask_projection/kernel.py:92-104`:
the 70 masks of positions 0..69 (`SELECTED`, line 13) are interpolated by a polynomial F of degree <= 70 with F(0)=0;
the phase Tr(sum_k S_k F_{k+1}) is applied by CZ between S and classical bits (line 101); F's values are subtracted from
every mask (additive FFT, classical); scan then skips positions 0..69. No scaling of S, no "gauge" on the syndromes.

**Initial linear map (free, K-linear, in place).** `linear_words(b, S, matrix)` (`common.py:77-82`, row operations
from `matrix_ops`, lines 63-75) replaces the 70 words by `new[i] = sum_j matrix[i][j] * S_j`. Rows (`FD:33-40`), with
`synthetic(Q, gamma)` = Q/(x + gamma) over L (`model.py:22-26`):
- rows 4g, 4g+1 = (lo, hi) of the coefficients of P/(x + gamma_g) -> word pair u_g
- rows 4g+2, 4g+3 = (lo, hi) of the coefficients of P/(x + gamma_g)^2 -> word pair v_g
- row 68 = coefficients of P/x, row 69 = coefficients of P/x^2

So with w_e = eps_e * X_e * P(X_e) and r(z) = sum_e w_e / (z + X_e) (checked in the model: `model.py:126-134,148`):

    u_g = r(gamma_g) = sum_e w_e/(X_e + gamma_g)      (L, words 4g, 4g+1)
    v_g = r'(gamma_g) = sum_e w_e/(X_e + gamma_g)^2   (L, words 4g+2, 4g+3)
    N_Z = r(0) = sum_e w_e/X_e   (K, word 68)         L_Z = r'(0) = sum_e w_e/X_e^2   (K, word 69)

The scaling by P is inside the matrix (not a separate step). The values at conj(gamma_g) are the conjugates and are
never stored.

---

## 2. What is stored at each stage boundary

**After the initial map** (70 words): (u_g, v_g) for g = 0..16 as above, (N_Z, L_Z). This pair (value, derivative) at a
double node is what the source calls a **jet**; "confluent" = Hermite (double-node) interpolation
(`model.py:1`, `PB/exp/jet24/kernel.py:1-2`).

**Continued fraction being extracted** (`T/dqi_research_model.py:5-10`): f_0 = r, f_i = h_i + q_i/f_{i+1}, h_i(x) = a_i
+ b_i*x (the **head**, two K words), q_i = x^2 + x + ks[i]. Head i is stored in words 2i, 2i+1 as (a_i, b_i); its value
at a node gamma = c + y is H = (a_i + c*b_i) + b_i*y (`head_value`, `T/dqi_research_model.py:70-72`; the conversion
value <-> coefficients is `cx(hi -> lo, c)`, `FD:433-434`).

**During extract.** The order is node by node (each node pulls all earlier heads), `FD:426-435`:
- finished groups j < g: heads 2j, 2j+1 as (a, b) coefficient words (final, read-only from here on);
- group g being processed: either the affine jet (u, v) (ordinary route) or the projective triple (N, D, L) with D in 24
  fresh qubits (homogeneous route); see section 3;
- groups j > g and the zero group: still the raw (u_j, v_j), untouched;
- extract values between nodes are AFFINE. The kit has NO scale carried from node to node: on the homogeneous route D
  starts at 1 for every group, the node is normalized (divided by D) at its end, and D is X-measured (a classical
  24-bit "gauge" mask, `FD:408`). Projective values (N, D, L) exist only inside one node's chain.
- flags: one **pole flag** per homogeneous group, pole_g = [D_final = 0] (`FD:406`). In `FD` nine flags (groups 8..16)
  stay live to the return. In production (`K5/exp/next/carry/flag_carry.py:18,22-31`) groups 5..15 X-measure their
  flag at once and only group 16's flag qubit is kept; the return rebuilds flag g-1 as flag_g AND [N of group g-1 = 0]
  (`flag_carry.py:43-51`; "fails only on rare inputs", line 8).

**After extract** (70 words + flags): heads (a_i, b_i), i = 0..33, in words 2i, 2i+1; the zero-node pair in words 68,
69: u_Z = N_f/D_f, v_Z = L_f/D_f^2 of the K-chain at x = 0 (`FD:233-242`), in a chart selected by the zero node's pole
flag (1 qubit, handed to synthesis: `et['pole']`); the carried group-16 pole flag (1 qubit); classical masks.

**After synthesis** (70 words; `FD:170-203`): two coefficient banks of 35 words each. decode's `B` = the low 35
coefficients of P_0, monic of degree 35 (implicit leading 1); decode's `A` = P_1, degree <= 34, top coefficient
r = b_0. f_1 = P_0/P_1 (head 0 is NOT folded in: "no outer fold", `PB/final_decoder/synthesis.py:1-4`). See section 4.
The zero node's pole flag is still live (consumed by the un-synthesis tail).

**After convert**: bank "A" holds the residue-converted numerator (the scan evaluates it and uses it directly as the
error value up to a classical constant), bank "B" the monic locator; plus the converter's classical phase token and its
flag bank (section 5).

**During scan** (`PB/exp/scan/scan.py:16-50`): for position j (beta = alpha^j) the coefficient k of both banks has been
scaled in place by beta^k (free, line 46); `A[0] += A[1..34]`, `B[0] += B[1..34] + beta^35` expose A(beta), B(beta)
(lines 28-29); an 11-AND ladder gives [B(beta) = 0] (line 40) and `ccz(flag, A[0], m)` applies the phase
(-1)^(m . A(beta)), m = transpose-multiplication of mask E_j by the constant 1/(beta * Pscan(beta)) (lines 30-36, 41).
11 Toffolis per position, skipped when m = 0 (classical condition, lines 37-39) and at the 70 projected positions.

**Things the request names that do not exist in the kit under that name.**
- "carried scale (24 bits)": not in the kit. It is the ThemBones line's T1 junction ("rider", "G"), see 3.7.
- "history word", "quotient heads", "gap flags": converter terms, section 5.
- "partial gauge", "alternating gauge": synthesis representations in which the continuant leading coefficients live in
  head slots (`PB/exp/partial_gauge/prefix.py:1-5`: (b, p, q) -> (q*b + p, p, q); `PB/exp/alternating_gauge/kernel.py:1-6`).
  Production keeps the alternating form: two rolling leader words `r` and `border` (section 4).

---

## 3. Extract, step by step

### 3.1 Driver (`FD:426-442` `external_extraction`, `FD:233-242` `extraction`)

    for g in 0..16:
        if g in HOMOGENEOUS: homogeneous chain over heads 0..2g-1 on (N, L) = (u_g, v_g)      (3.3)
        else:                 one jet per head 0..2g-1 on (u_g, v_g)                           (3.2)
        a <- lo(u) + c_g*hi(u), b <- hi(u)      # u becomes head 2g = (a_{2g}, b_{2g})          FD:433
        v <- v + b_{2g}                         # only the low word changes                    FD:433
        v <- 1/v   in L                         # the "local" inverse                          FD:433
        lo(v) <- lo(v) + c_g*hi(v)              # v becomes head 2g+1                          FD:434
    then the zero node chain over all 34 heads in K                                           (3.4)

HOMOGENEOUS = groups 8..16 in `FD:284`; production widens it to 5..16 (`flag_carry.py:18,95-99`); the line's entry
sets 3..16 (`T/dqi_build_entry.py:6,21`).

Identity of the local step: f_{2g+1} = q/(f_{2g} - h_{2g}) is 0/0 at gamma_g, so
f_{2g+1}(gamma_g) = q'(gamma_g)/(f_{2g}'(gamma_g) - b_{2g}) = 1/(v + b_{2g}) (q' = 1 in characteristic 2). So
**head 2g+1 has value 1/(v_g + b_{2g}) at gamma_g**, where v_g is the derivative after all earlier heads.
For g = 0 nothing precedes it: head 0 = (lo(u_0), hi(u_0)) and head 1 = 1/(v_0 + hi(u_0)), both straight from the
initial map. That inverse of a syndrome-linear L element is the first non-Clifford operation of the kit's decoder.

### 3.2 Ordinary route: the jet (`FD:337-349`)

For head h = (a, d) (d = b_h) and node g, q = ks[h] + kappa_g (= q_h(gamma_g)):

    u <- u + H,  H = (a + c_g*d) + d*y        # translate, free           FD:342-343
    v <- v + d                                 # low word only, free
    (u, v) <- J(u, v) = (1/u, v/u^2)           # jet_forward               FD:345, PB/exp/jet24/kernel.py:2
    v <- q*v;  v <- v + u;  u <- q*u           # free scalings and a CNOT  FD:345

i.e. u' = q/(u + H), v' = q*(v + d)/(u + H)^2 + 1/(u + H): the value and derivative of f_{h+1} = q_h/(f_h - h_h) at
gamma_g. (`T/dqi_research_model.py:96-112` is the same in classical code.)

`jet_forward` (`PJ:153-161`, `PJ:19-36`), in the standard polynomial basis:
1. `z, F = inverse24(u)` = `cached_inverse(u, PLAN24, True)`: z = inv0(u) in 24 fresh/raw wires, F = [u = 0] (`PJ:228,177-226`);
2. u is X-measured, z swapped into its place (`PJ:21-24`);
3. `safe_square(u, F)`: register <- (z + F)^2 by a free linear map (`PB/exp/jet24/kernel.py:73-76`);
4. `mul_xor99_zero(v, u, out)`: out = v * (z + F)^2, the 99-term L product (`PJ:27`);
5. unsquare, X-measure v, swap out into v, X-measure F (`PJ:28-35`).
269 Toffolis = 170 + 99 (`PJ:1`).

### 3.3 Homogeneous route (`FD:394-409` forward; kernel replaced by `XS:122-136`)

State: N = the u wires, L = the v wires, D = 24 fresh qubits set to 1. For i = 0..2g-1 with head (a, h=b_i),
H = h_i(gamma_g), q = ks[i] + kappa_g, c = c_i (running sum of 1/q, `FD:397-401`):

    first step (i = 0, free):  L <- q*(L + b_0);  D <- N + H_0;  N <- q*1            FD:319-323
    step i >= 1:               L <- q*(L + (b_i + c_i*H) * D^2)                       FD:306-313,324-326
                               (N, D) <- (q*D, N + H*D)                               FD:300-303,326

Invariant (my derivation from 3.2; it reproduces `T/dqi_research_model.py:134-140` and the docstring formula at its
lines 9-10): with u, v the affine jet after i heads, N/D = u and **L = v*D^2 + c_i*N*D**. Because c_total = 0, at the
end N/D = u and L/D^2 = v exactly.

Kernel of one step, production: one fused bilinear map on (H, D) -> (N, L), `joint_tensor(c)` + `accumulator`
(`XS:67-105,108-119`): `N += H*D` and `L += (c*H + b)*D^2` together.
- c != 0 (odd i): 192 terms = 12 shared (one GF(16) evaluation block serves both products) + 90 + 90 (`XS:72-88,104`);
  later layers bring some (c, group) charts to 189 (`K5/exp/next/a20/conjugate_joint.py:1-5`,
  `K5/exp/next/a23/joint_mixed.py:19-20`, `joint_mixed_extra.py`) and one to 186 (`conjugate_extra.py:10,38`).
- c = 0 (even i >= 2): 182 terms = the 99-term N product + two 42-term K products `lo(L) += b*lo(D^2)`,
  `hi(L) += b*hi(D^2)` (a K scalar times an L element: an 84-term block over three 12-bit words b, lo(D^2), hi(D^2)),
  with one term merged (`XS:89-99,104`).
Square-root form of the same step (the line's model): with Lam = sqrt(L), `Lam += l*D`, l = sqrt(b) for even i and
l = sqrt(a + ks[i]*b) + sqrt(b)*gamma_g for odd i (`T/r37_dqi_ext_chain.py:9-10,159-177`).

End of the chain (`FD:406-409`; production normalization `K5/exp/round7/a18/direct_deferred_companion.py:20-37,49-50`):

    pole <- [D = 0]                      # 23-AND ladder on 24 bits            PB/exp/arithmetic/division.py:94-102
    cswap(pole, N, D)                    # on a pole N and D trade places (then N = 0)
    Lam <- sqrt(L)                       # free                                 direct_deferred_companion.py:21
    N <- N*conj(D);  Lam <- Lam*conj(D)  # two 99-term L products               :22
    n <- N(D) in 12 fresh qubits         # 42                                   :23
    n <- 1/n in place                    # streamed K inverse, 63               :24, PB/exp/noscratch/schedules.py:19-48
    each of the 4 halves of N, Lam <- half * n    # 4 x 42                      :26-29
    X-measure n (mask kept), recompute N(D) once more (42) to pay phases, L <- Lam^2, X-measure D (the "gauge" mask)

Result: N = u = N_f/D_f, L = v = L_f/D_f^2 (affine again), D gone. Then the common tail of 3.1 makes heads 2g, 2g+1.
There is NO L-inversion of D on this route in the kit: 1/D is applied as conj(D) (L products) times 1/N(D) (K scalings).
(`FD:352-381` `external_normalize_paired` is the older form of the same thing: L*conj(D)^2 instead of sqrt(L)*conj(D).)

### 3.4 The zero node (`FD:233-242`, steps `FD:206-222`)

Same chain in K at x = 0: N = word 68, L = word 69, D = 12 fresh qubits = 1, H = a_i (the head's value at 0),
q = ks[i] (= q_i(0)), c_i = `corrections[i]`:

    first:  N <- N + a_0; swap; N <- ks[0]*N;  L <- ks[0]*(L + b_0)                    FD:213-215
    step:   L <- ks[i]*(L + (b_i + c_i*a_i)*D^2);  (N, D) <- (ks[i]*D, N + a_i*D)      FD:206-210  (two 42-products)
    pole <- [D = 0]; cswap(pole, N, D)                                                 FD:239
    di <- 1/D (K inverse); N <- N*di; L <- L*di^2; X-measure di                        FD:225-230
    if pole: L <- 1/L  (controlled_inverse: inverse, cswap, measure)                   FD:96-102,240
    X-measure D (12-bit gauge mask)                                                    FD:241

### 3.5 Where inversions happen in the forward extract, and of what

| what is inverted | where | kernel in production | Toffolis |
|---|---|---|---|
| v_g + b_{2g} in L, 17 times ("local") | `FD:433` | `inverse24_forward_flagfree` (`K5/exp/frontier/root/decode_flagfree_cached.py:73-87`): `cached_inverse` on PLAN24, no zero flag; fallback `inverse24_forward190` when fewer than 36 free qubits | 170 + rebuild (179..183 seen by the line, `T/dqi_dq3_inv24.py:8-9`) or 190 |
| u + H in L, once per (ordinary group g, head i < 2g): 20 jets for groups 0..4 | `FD:345` | `PJ:19-36` | 170 (+99 product) |
| N(D_f) in K, once per homogeneous group (12) | 3.3 | in-place streamed inverse | 63 (after a 42 norm) |
| D_f and possibly L in K, zero node | `FD:227,97` | `inverse_initialized` (flag-free cached where room: `decode_flagfree_cached.py:90-96`) | 58..64 |

### 3.6 THE BLOCKING QUESTION: what the inversion kernel outputs

**In the kit the 24-bit output of the kernel is exactly inv0(x) = conj(x)/N(x)** (0 for x = 0), where x is the L
element whose norm products open the kernel. `cached_inverse(b, x, plan)`, `PJ:177-226`:

1. `linear_inplace(x, to)`: x in tower coordinates (r, g) (`PJ:180-181`).
2. `raw = raw_cache(x, plan)`: 42 rank-one products of forms of (r, g) accumulated into **21** wires (`PJ:183,234-238`;
   PLAN24 `terms`, `size: 21`, `PJ:175`). My reading of 21 = 7 x 3: the GF(8) products at the 7 evaluation points of
   the K product; 12 dimensions of them are the K product in the norm, 9 more are kept ("raw cache").
3. `D = raw[:12]`, `D += affine(x)`: now D = N(x) (`PJ:184-185`).
4. `k, F = cached_inverse(D, PLAN12)`: the same one level down: 15 products into 10 raw wires, `D6 = N_6(D)`, the 18-AND
   GF(64) leaf `inverse6_joint18_12extra` (6 + 3 + 9 ANDs, `PJ:287-331`), then 25 products (5 leaves of 5 gates,
   `PJ:16,174`) -> k = 1/N(x) in 12 wires, F = [x = 0] (`PJ:186-188`).
5. `D += affine(x)` again (D is raw again), `linear_inplace(raw, reduce)`, **`out = raw wires + 3 fresh wires`**,
   `linear_inplace(out, plan['out'])` (`PJ:189-201`).
6. final stage: 7 leaves of 10 gates = **70 products of mixed linear forms of (r, g, k)** XORed into `out`, plus CNOT-only
   terms from x and k and X gates (`PJ:202-221`; `LEAF1`, `PJ:17`).
7. `_erase_norm(out, k)`: k = N(out) is measured out (`PJ:222-223`); `out` back to the standard basis (`PJ:225`).

Total 42 + 15 + 18 + 25 + 70 = 170. After step 6, `out` = 1/x in tower coordinates: out_lo = (r+g)/N, out_hi = g/N.
What follows it:
- in a jet: the 99-term product v * (out + F)^2 (3.2);
- in a local inverse: nothing nonlinear; x is X-measured and `out` takes its place (`decode_flagfree_cached.py:82-86`).

So if the unit you see were the kit's kernel, the 24 wires would be in the span of the bits of X/N, Y/N. Things that
make a span test fail on the kit's own kernel, in order of likelihood:
- the unit boundary: before step 6 completes, the 24 wires are the raw cache (9 bilinear forms that are NOT functions
  of N alone) plus partial sums. The output register is physically the raw-product register, not a fresh one.
- step 6 also adds CNOT-only (linear) terms of x and of k and constants into `out`; a tracker that follows only
  Toffoli outputs misses them.
- the kit's numbers are 170 = 42+15+18+25+70; yours are 168 = 42+15+36+40+20+15. The totals agree to within the
  line's known savings (leaf 18 -> 17 on nonzero inputs, `T/r46_dqi_ext_inv17.py:5-8`), but I could not derive your
  split 36/40/20/15 from any kernel in the kit. See below.

**Not from the source (my reading of your counts; test it on the netlist).** 40 = 5 x 8, 20 = 5 x 4 and 15 = 5 x 3 are
sizes of blocks over the 5 GF(4) evaluation points that the kit uses for GF(64) products (`field.py:70-71`: n = 6 is
k = 2, d = 3), i.e. "four 6-bit parts times one GF(64) scalar" (60 unfused), "two parts times one scalar" (30 unfused),
"one product". The kit's own L division has exactly that shape: x*conj(y) (99), halves times conj6(N) (2 x 42),
M = N_6(N) (15), t = 1/M (20), four 6-bit parts times t (4 x 15) (`PB/final_decoder/synthesis.py:24-65`). A kernel
built that way leaves the inverse unfinished over GF(64) or over K. Candidates for your 24 dimensions, each a one-line
span test:
1. conj(v) * t with t = 1/N_6(N) = N^(-65) in GF(64) (so 1/v = that times N^64);
2. conj(v) * N^64 (so 1/v = that times t);
3. the chart pair (rho, t') = (a/b, b/N) used by the return's normalizers (`K5/exp/round7/a02/narrow_gauge.py:141-144`:
   "rho(1/C) = A/g + 1 + F", "1/g(1/C) = Norm(C)/g"); a/b is not in your span;
4. sqrt or square of any of these (free linear maps, same span).

### 3.7 What is special for the first nodes

Kit: (a) group 0 has no chain; its two heads are u_0 and 1/(v_0 + hi(u_0)) (3.1). (b) the first step of every
homogeneous chain is free (3.3). (c) nothing is computed from the syndromes before the linear map; the first Toffolis
of the kit's decoder are group 0's local inverse.

ThemBones line (published only as patches and models; the junction source `dqi_junc_r8p_ipjunc` and patch `t1` are
NOT in the dataset):
- **Hoisted-L prefix** (`T/dqi_build_patch_prefix3.py:3-8`, `T/dqi_build_patch_prefix5.py:3-10`, J = 6 in
  `T/dqi_int_j6sched.py`): for every later node g the L-products of chain steps 1..4 are replaced by one correction
  before the chain, `L0 += U(w_g)/(Q0g^2 Q1g^2) * (x + H_0)^2 + G(w_g)/Q1g^2`, w_g = gamma_g^2, with polynomials
  `Y = mu_3 + b_4 h_3^(2)`, `G = Q1^2 (b_2 + b_4) + Y h_2^(2)`, `U = Q1^2 mu_1 + Q0^2 Y + G h_1^(2)`,
  mu_i(w) = (a_i + kappa b_i) + b_i w, h^(2)(w) = a^2 + b^2 w (`T/dqi_build_prefix5_check.py:7`). U is held
  by its values at 4 points (three 12-bit products per point); then one 99-product per homogeneous group, or in the
  polynomial-loop form 31 (32 with the zero node) 42-products per call (`T/dqi_int_pfdp.py:6-9`). Chain steps with
  heads 1..4 then do only `N += H*D` (99). The same block runs again in the return.
- **T1 junction with a carried scale** ("rider", G; model `T/r37_dqi_ext_chain.py:194-250`, HOM = groups 3..16):

      X = u_g + H_0(gamma_g);  Lam0 = sqrt(v_g + b_0)                 # both syndrome-linear       :203-204
      first homogeneous group:  N = q0, D = X, Lam = sqrt(q0)*Lam0                                 :221
      later groups (j_in):      D = rider * X (99);  Lam = sqrt(q0) * (rider * Lam0) (99);  N = q0*rider   :225-229
      chain i = 1..2g-1:        N += H*D;  Lam += l*D  (square-root form)                          :230-238
      j_out:                    Gi = 1/D  (the in-place 24-bit inverse of the scale);
                                u = N*Gi (99);  sv = Lam*Gi (99);  v = sv^2                        :239-246
      local:                    w = 1/(v + hi(u))                                                  :247
      rider <- Gi                                                                                  :249

  Nothing is measured at the junction, so the return runs no scalar replay. The scale's inverse is "iota = 1/Norm(n)
  (norm 42 + cached 12-bit inverse 58), conj, two K-products (84): 184", replaced where width allows by the kit's
  flag-free cached form at 179..183 (`T/dqi_dq3_inv24.py:5-9`); it runs 14 times a decode forward (line 6), and the
  junction norms are 28 per decode over both directions (`T/dqi_int_inv17map2.py:14`). "In the first homogeneous group
  the chain starts without a scale" (`T/r46_dqi_ext_fgret.py:3`).
  In this design the pattern "norm, inverse, then an L-product of the 24-bit result with something else" is `j_out`
  (1/D then N*Gi, Lam*Gi) and the next group's `j_in` (rider times X and rider times Lam0, where X and Lam0 are
  syndrome-linear "known" words). My arithmetic, not a count from the source: 2 L-inverses per homogeneous group and
  direction (junction + local) x 14 groups x 2 directions = 56, which is the number of 168-units you report.
  Return identities the model checks for this design (`T/r37_dqi_ext_chain.py:286-304`), with G = 1/n the rider,
  d = hi(u), y = v + d, w = 1/y, Z = Lam + sqrt(d)*n: `n = Z * sqrt(w)`, `Lam = 1/(G*sqrt(w)) + sqrt(d)/G`, and for the
  last chain step `N_prev * G = 1 + H'*u/q`. Product prices used by the model (line 318): N-only 99, odd-step L 87,
  even-step L 79, j_in and j_out products 99 each.
- **Z-T** (`T/dqi_pub_zt.py:3-22`, `T/r32_dqi-ext_zt.py:3-9`): the zero node runs on a 12-bit unit nu of the carried
  scale: chain from (nu*u0, nu, nu^2*v0), ends with nu' = nu * (the nonzero one of N_f, D_f); no gauge measured.

---

## 4. Synthesis (forward)

Driver: `FD:170-203` as edited in production by `K5/exp/frontier/root/decode_fullfold.py:17-54` (installed with
`prefix_gauge=True`, `K5/exp/frontier/root/decode_combo_v8.py:10`) and rebuilt with the same edits by
`K5/exp/frontier/a11/decode_virtual_leader.py:84-111`. The formulas below are the edited (production) form; where it
differs from `FD` as written I say so.

Representation: polynomial COEFFICIENTS (words). Products are done by evaluation at the small points t = 0, 1, 2, ..
(as K elements), with the interpolation constants folded into free linear maps: each 42-product is
`(a_i + t*b_i) * (sum_j t^j W_j)`, a head evaluated at t times one exposed linear combination of stored words
(`rank_affine`, `PB/exp/partial_gauge/synthesis_noflag.py:42-52`; `PB/exp/convert/kernels.py:28-38,40-43`).
Recurrence being run, for i from 33 down to 1: (P_{i-1}, P_i) from (P_i, P_{i+1}) with P_{i-1} = h_i*P_i + q_i*P_{i+1}
(the numerator/denominator pair of f_i from that of f_{i+1}).

**Head (the paired products), `FD:171-178` edited.** d, border = the two words of head 0 (a_0, b_0); r is fresh.

    r <- b_0;  border <- 1;  d = a_0 (untouched)                              decode_fullfold.py:39-40
    for i = 1..33:  (qi, target) = (r, border) if i odd else (border, r)
        target += b_i * qi                                                    FD:176   (42)
        d += (a_i + b_i if i odd else a_i) * qi^2                             FD:177 with the parity flipped
                                                                              (decode_fullfold.py:41-42);
                                                                              PB/final_decoder/synthesis.py:169-175,
                                                                              PB/exp/alternating_gauge/kernel.py:14-16 (42)

66 products in 33 pairs sharing qi (the second uses qi^2, squared in place by a free map). r and border are the
leading coefficients of consecutive continuants (lead_{i+1} = b_i*lead_i + lead_{i-1}); d accumulates the
next-to-leading coefficient. (`FD` as written starts d at a_0 + b_0, uses the other parity and adds `d += r*border`
at the end; the edit removes that product, `decode_fullfold.py:43`.) Together with the first four products of the
tail, which all have q = border as an operand (`p += q*v`, `d += q^2*u`, `p += q*v`, `v += q*u`; `FD:143,144,148,151`),
that is 70 products with a shared leader operand, which matches what you measured.

**Tail, `tail_inplace` `FD:140-155`** ("(d, u, v) <-> (delta, N0, N1), with p, q the implicit leaders"; p = r, q =
border, (u, v) = the zero-node pair, pole = the zero node's flag). Generic path (no flag set):

    p += q*v;  d += q^2*u                                   FD:143-144
    d <- d/p  (unless pole)   [K inverse of p]              FD:146-148
    p += q*v  (undone)                                      FD:148
    Z = [d = 0]; d safe;  v <- v*d (unless pole);  v += q*u;  u <- u*d      FD:149-153
    tail_finish: qi = 1/q (zero-safe); under F = Z and not pole: v += p*qi, u += v*qi;
                 under pole: v <- v*q, d <- d/q; cswap(pole, u, v); cswap(pole, v, d)       FD:119-137,105-116

K inverses in the forward tail: of p and of q (d is inverted only in the reverse). Start of the folds: A = [u, v],
B = [d] (`FD:180`). In closed form on the generic path (derived by the un-synthesis reader from the reverse):
u = N0/delta, v = (N1 + q*u)/delta, d = delta*(p + q*v) + q^2*u.

**Folds, `FD:181-189` edited.** k = len(B) = 34 - i, len(A) = k + 1. In production EVERY fold is the full fold
`absorb_even` with (qi, p) = (r, border) for odd i and (border, r) for even i (`decode_fullfold.py:26-27`); qi is the
implicit leading coefficient of A and p the explicit top word of the other bank
(`PB/exp/zero_padding_synthesis/kernel.py:51-61`):

    value = A(gamma_i) with its implicit leader, exposed in place in A[0], A[1]   (free; synthesis_noflag.py:31-40)
    F = [value = 0]   (23 ANDs);  un-expose;  A[0] bit 0 += F   (zero-safe factor)          kernel.py:54-55
    full = spare(2 fresh words) + B + [p]   (k+3 words)
    free embedding (remainder, quotient) -> q_i*quotient + remainder                        PB/exp/decoder/synthesis.py:57-63
    full += h_i * (A + [qi])  by k+3 products at t = 0..k+2                                 PB/exp/alternating_gauge/even_fold.py:8-10
    under F: top words += p * (kappa, 1)   (12 Toffolis)                                    kernel.py:57
    head X-measured (24-bit mask); spare takes the head's wires; F X-measured

new A = head + B (k+2 words, leader p updated in place), new B = old A. No inversion and no L-product in a forward
fold. The fold with len(B) = 33 and c = 0 (i = 1) is a special `absorb_virtual_one`
(`decode_virtual_leader.py:76-80`), which I did not read in detail. `absorb_odd` with its 99-product (residue at
gamma_i times H_i, then CRT to the top words; `kernel.py:17-40`, `PB/exp/fold_joint/kernel.py:23-45`) is what `FD` as
written uses for odd i; production does not call it in the forward direction.

End: `border` (back to 1) is freed; returns `C = B + [r]` (35 words) and `A` (35 words) (`FD:190,203`). After the 33
folds the leaders are back at (r, border) = (b_0, 1), so:
- decode's `B` (= the returned `A`, wires of heads 1,3,..,33 and word 0) = the low 35 coefficients of P_0, MONIC of
  degree 35 (implicit leader border = 1);
- decode's `A` (= `C`, wires of heads 2,4,..,32, words 68, 69 and r) = P_1, degree <= 34, with top coefficient r = b_0.
With f_1 = P_0/P_1, f_0 = h_0 + q_0*P_1/P_0: P_0 is the locator (times padding), and q_0*P_1 is the numerator modulo P_0.
The outer fold with head 0 / q_0 is omitted; the scan divides by `Pscan = P/q_0` instead of P (`FD:47,268`).
Product count of the folds: sum over k = 1..33 of (k+3) = 660 K-products.

---

## 5. Convert

(Read by a helper agent, same rules; "[derived]" marks its own algebra, not stated in the source. Extra path
abbreviations: `NW/` = `K5/exp/r-main/narrow240/`, `Q7` = `K5/prior/decode_backhalf_q7.py`, `RA/` = `K5/research/agents/`.)

### 5.0 What is live

- Base: `PB/final_decoder/conversion.py:205-218`; skeleton `PB/exp/convert_short_hankel/kernel.py:65-92`; recursion
  `PB/exp/safe_scalar/converter.py`; root `conversion.py:128-181`. `T/dqi_mid_conv.py` mode `'monic'` transcribes exactly
  this as a word-level model (skeleton lines 420-475, recursion 210-331, root 334-373).
- Production: `g['convert_safe']` = `install_thickening(...)` (`K5/exp/new/a14/decode_owner.py:80`) over
  `K5/research/production/final_root_v3.py:23-28` <- `selected.py:27-69` <- `Q7` <- `NW/high_stream.py` <-
  `NW/direct_converter.py` <- `NW/measured_heads.py` <- base. Later installers that touch it: `install_thickening`,
  `install_cache_schedule`, `install_full_cache` (`K5/exp/next/root/decode_combo6.py:18-20`).
- Dead in kv_unfused5: the three-frame fusions never fire (their trigger `pre_partial` has only two callers,
  `RA/a07/blocked_three_noscratch.py:113` and `RA/a07/root_fused_three.py:20`, neither installed: `selected.py:30-46,65`).

### 5.1 In / out

- Call `convert_safe(b, A, B, monic_root=True)` (`FD:267`).
- **B (2nd argument) = the monic locator**: 35 words, `B[k]` = coefficient of z^k, B_35 = 1 implicit and never stored
  (`PB/exp/convert/convert.py:4`; `PB/exp/convert/kernels.py:63`); the scan adds the constant beta^35 to `B[0]`
  (`PB/exp/scan/scan.py:28-29`).
- **A (1st argument) = the numerator-side bank**, degree < 35, `A[k]` = coefficient of z^k, top word `A[34]` = r.
  (In section 4's names: A = P_1, B = P_0.)
- `monic_root=True` selects `_bez_monic` (`kernel.py:74`; `Q7:774`): the root divisor O is monic, so the root's quotient
  top is q1 = 1/a with no product, and "divide by q1" becomes "multiply by a" (`kernel.py:33-34`).
- **History word**: 12 zero qubits lent as the root's leading-coefficient word f[17]; set to 1, used as the q1 slot and
  returned to 0 (`PB/exp/safe_scalar/converter.py:154-158,163`; `kernel.py:59-60`; passed at `PB/decode.py:66-73`). In
  `final_decoder` and production the parameter is accepted but unused: f[17] is the cached inverse word,
  `f = list(O) + [ai]` (`conversion.py:140,175-181`).
- **OUT**: `A[k] = C_k` with C * B' = A_in (mod B), deg C < 35, B' = O(z)^2 (`T/dqi_arch_model.py:8-9`; checked form
  `T/dqi_mid_conv.py:505-508`). B is returned unchanged. The node polynomial is not folded in: the scan applies the
  classical constant 1/(beta * Pscan(beta)) to the mask (`scan.py:30-36`), so the scan phase is
  E_j . C(beta)/(beta * Pscan(beta)) when B(beta) = 0.

### 5.2 Algorithm (base, forward)

Notation: e_i = sqrt(B_{2i}) (i = 0..17), o_i = sqrt(B_{2i+1}) (i = 0..16, o_17 = 1), a~ = a + [a = 0].

1. **Frobenius.** Every word of B and A <- x^2048 = sqrt(x) (free) (`kernel.py:71`; `convert.py:110-112`).
2. **Split** (`kernel.py:72`): `E = B[::2]` (18 words), `O = B[1::2]` (17), `u = A[1::2]` (17), `w = A[:34:2]` (17),
   `top = A[34]`. Meaning: B = E(z)^2 + z*O(z)^2, A = A_e^2 + z*A_o^2, A_e = sum w_i z^i + top*z^17, A_o = sum u_i z^i
   (`T/dqi_arch_model.py:9,146-151`).
3. **Top reduction.** `w[i] += top*O[i]`, i = 0..16: w = A_e mod O. 17 products (`kernel.py:77`; `Q7:777`).
4. **Reduce.** `E[i] += E[17]*O[i]`, i = 0..16: E[0..16] = E mod O = R_1. 17 products, repeated after the solve to
   restore E (`conversion.py:176-179,181`).
5. **Half-degree Euclid with payloads [u, w]**: `look_root_cached(O, E[:-1], [u, w])` (`conversion.py:180`).
   - Frame at level m: f has m+1 words, g has m words, each payload m words. Child: f <- g, g <- f[:-2], payloads
     v[:-1] (`converter.py:143-144`). Levels 17 (root), 16..2, base 1.
   - Remainder chain [derived]: R_0 = O, R_{j+1} = R_{j-1} mod R_j; level m has f = R_{17-m}, g = R_{18-m}; pivot
     a_m = g[m-1] = lc(R_{18-m}); quotient top q1_m = a_{m+1}/a_m with a_18 = 1.
   - **pre** (`converter.py:58-65`), a = g[m-1], q0 = f[m-1], q1 = f[m]:
     `v[m-1] <- v[m-1]/a~` for both payloads (the payload head c) (:61);
     `v[i] += g[i]*v[m-1]`, i < m-1 (so V = c*g + V') (:62);
     `q1 <- q1/a~; q0 += q1*g[m-2]; q0 <- q0/a~` (the **quotient heads** q0 + q1*x) (:63);
     `f[0..m-2] += (g[0..m-2]*(q0 + q1*x)) mod x^(m-1)` (convolution at m points; f = (q0 + q1 x)*g + r, r in f[:-2])
     (:63 `'c'`; `kernels.py:73-79`).
   - **post_look** (`converter.py:108-121`): q_post `v[m-1] <- v[m-1]/q1` (:99, generic); dots
     `v[m-1] += sum_{i<m-1} g[i]*v[i]` (:110-112); last `v[m-1] <- v[m-1]/a~`, then `f[:-2] += conv; q0 <- q0*a~;
     q0 += q1*g[m-2]; q1 <- q1*a~` (:115-116): f is restored.
   - **base** m = 1 (`converter.py:123-134`): net `v0 <- v0/(f1*g0)`.
   - **cached root** (`conversion.py:109-125`): the q1 word is ai = 1/a~ and is never scaled.
     pre: `v[16] <- v[16]*ai; v[i] += g[i]*v[16]; q0 += ai*g[15]; q0 <- q0*ai; conv`.
     post: `v[16] <- v[16]*a~; dots; v[16] <- v[16]*ai; conv; q0 <- q0*a~; q0 += ai*g[15]`.
   - Invariant [derived]: look_solve(f, g, [V]) replaces V's coefficients by s_j = [x^(-j-1)](T/f), j < m, with
     T = V/g mod f. After step 5: u_i = [z^(-i-1)] K_o/O and w_i = [z^(-i-1)] K_e/O with K_o = A_o/E mod O,
     K_e = A_e/E mod O.
6. **Top dot.** `top += sum_{i=0..16} E[i+1]*w[i]` (17 products) (`kernel.py:79`). [derived] top = sqrt(C_0).
7. **Pair swap.** `A[2i] <-> A[2i+1]` (`kernel.py:80`): x_{2i} = u_i, x_{2i+1} = w_i. [derived]
   x_j = sqrt([z^(-j-1)] C/B) (the "X" of `T/dqi_arch_model.py:16-17,377-385`).
8. **Short Hankel / Toeplitz.** `hankel(B[1:], A[:34])` (`kernel.py:81`; `kernels.py:62-71`): q = reversed(B[2:]);
   `tri`: `x_i += sum_{j<i} q_{i-j} x_j` (`kernels.py:50-60`); then the 34 words are reversed. Result
   `A[k] = sum_{j=0..33-k} b_{k+j+2} x_j` = sqrt(C_{k+1}). 141 rank-one products (tri(35) = 147 is stated at
   `PB/exp/convert/hankel_check.py:72`).
9. **Rotate.** `A[34] -> A[0]`, `A[k] -> A[k+1]` (`kernel.py:82`).
10. **Frobenius back.** x <- x^2 on both banks (`kernel.py:90`): A = C, B restored.

There is no CRT in convert: the closing is the scalar dot plus the Toeplitz map. The reverse is the mirror, starting
with the same square root on both banks (`kernel.py:70,84-90`).

### 5.3 K-inverses, and of what

Every one is zero-safe: `ai, F = inverse_zero(a)`, then `a += F`, `ai += F` (the divisor reads 1 when it is 0)
(`PB/exp/safe_scalar/kernel.py:35-38`; `converter.py:51`).

- Base, per direction: 49 inversions = root 1 (of a_17, cached as the q1 word across the whole recursion,
  `conversion.py:135`) + levels 16..2 three each (a_m in pre `converter.py:65`, q1_m in q_post :97, a_m again in last
  :118) + base level 3 (:132). I.e. 33 pivot inversions and 16 quotient-head inversions (model counters
  `T/dqi_mid_conv.py:215,245,276,356`).
- Production, per direction: 49 sites again. Root 2 (the root inverse is measured out during the descent and rebuilt:
  forward R = q1_16 * a~_16 is re-inverted, `RA/a07z/ephemeral_root_block.py:4-7,21,27`; reverse
  `RA/a12/reverse_root_lifetime.py:47-49,70-73`). Level 16: 2, both of a_16; its q1 inversion is one product,
  1/q1_16 = (1/a~_17)*a_16 (`Q7:489-500,512-513`). Levels 15..2 and base: 3 each.
- "Cached 12-bit inverses at pivots" = the same pivot is inverted twice per level per direction, so part of the first
  inversion is kept: forward level 5 keeps the 6-bit t = 1/N_6(a) in GF(64), the second inversion is then two GF(64)
  products (`RA/a12/forward_norm_cache.py:17-51`; schedule `decode_combo6.py:18`); forward level 8 keeps a full 12-bit
  copy of ai plus its zero bit (`K5/exp/next/a03/install_full_cache.py:25-38`); reverse levels 11 and 5 keep the 6-bit
  t (`RA/a14/reverse_caches.py:45-56,75-87`; `decode_combo6.py:19`).
- Stated kernel counts: `inverse_zero` 67T (`PB/exp/safe_scalar/kernel.py:10`), 65T/Q31 (`PB/exp/inverse12_escape/zero1.py:1`),
  66T/Q31 (`PB/exp/inverse19_joint/kernel.py:54`), initialized 64T/Q31 (`PB/exp/inverse12_escape/joint.py:2,56`);
  production swaps in `XS:522-539` (15 + 18 + 30 = 63 by my count; "63" is stated in `T/dqi_int_zcache.py:5`);
  `phase_inverse36_zero` <= 36 mean, 168 static (`PB/exp/safe_scalar/phase.py:36-38`); `phase_inverse34` 34T
  (`PB/exp/fold_cached_norm/phase34.py:1`); zero test 11-AND ladder (`converter.py:33-42`); model prices: product 42,
  inverse 65, zero flag 11, cswap 12, masked product 66 (`T/dqi_mid_conv.py:39`). The cached PLAN12 form (58) is not
  referenced from the kit's converter; the line adds it there (`T/dqi_int_zcache.py`).

### 5.4 Gaps and zeros

- **Gap flag** F_m = [g[m-1] = 0] at entry of level m (`conversion.py:77`); in the child the same predicate is
  [q1_child = 0] (`converter.py:93`).
- F = 1 at level m: `rotate(g, F)` makes g <- x*g, so the pivot becomes the old g[m-2] (`PB/exp/convert/repair.py:24-26`);
  pre runs, then `canonical_permute` (`converter.py:67-73`) gives the child f_c = (r, 0) and g_c = the unshifted g; the
  child therefore has q1_c = 0 and q0_c = r_{m-2}/a: the degree-2 quotient is split as x*(q0 + q1 x) + q0_c.
- Child's q_post with F = 1 (`conversion.py:46-70`): `cswap(F, q, p)` borrows the parent's q1 as divisor,
  `cswap(F, v[-1], t)` exchanges the payload heads of the two levels, `v[-1] <- v[-1]/q1_parent`,
  `t += F*v[-1]*q0_parent` (masked product, `converter.py:75-81`), then swaps back.
- Decodes correctly: coprime (E, O), i.e. squarefree B, with every Euclid degree drop equal to 1 or 2
  (`converter.py:1,5`). Drops >= 3 or gcd(E, O) != 1: the clipped pivot a~ = 1 is used, the round trip restores but the
  decoded phase is wrong (`converter.py:2,9`; `convert.py:5-6`; `repair.py:3-5`). Not determined: how weight < 35
  instances (x-power padded locators) look to the converter.
- KEEP_FULL / KEEP_CHILD only set flag lifetimes (`conversion.py:3-7`): KEEP_FULL levels hold the flag qubit from
  convert through the scan to unconvert; KEEP_CHILD levels also pass it live to the child. Base: {2,4,..,16,17} and that
  plus {3} (`conversion.py:42-43`). Production: KEEP_FULL = {15,16,17} (`Q7:445`), KEEP_CHILD = {2,3} (`Q7:754`).

### 5.5 Production overlays, word level

- **Direct levels, m >= 6 and root** (`NW/direct_converter.py:10,63-84`): g is not rotated. `pivot`:
  `cswap(F, g[-1], g[-2])` (:13-14); `aligned`: `cswap(F, f[i], g[i])`, i <= m-2 (:16-18). Products use the implicit
  x-shift: `shifted_product` gives `v[:-1] += g_low*(c*x^F)`, `shifted_conv` uses Q*x^F, `cross` is
  `q0 += q1*sel(g[-2], g[-3])` (:20-21; `NW/direct_kernels.py:37-59`); `selected_dot` computes both sum g_i v_i and
  sum g_i v_{i+1} and selects by F (`direct_kernels.py:62-75`). Levels 2..5 keep rotate/permute (`NW/measured_heads.py:94`).
- **Head restoration** (`measured_heads.py:54-68`, `NW/head_stream.py:5-17`, `NW/high_stream.py:15-29,62-75`): f is not
  restored by the mirrored `conv; q0*a~; q0 += q1 g; q1*a~`; it is recomputed as the full product
  `f[:-2] + [lo] += g*Q` at m points plus `hi = a*q1`, and the old q0, q1 are X-measured (2 products fewer per level
  and direction). Un-post recomputes the heads with forward-style operations (`high_stream.py:76-86`); un-pre restores
  f by the full product (`Q7:88-102`). `NW/root_fusion.py:11-46`: the same at the root (17 points plus a constant).
- **Q7**: one shared AND bank `u = F*q0_parent` serves both masked products (:34-50); reverse zero flags are handed
  child -> parent instead of re-tested (:600-716); the top dot `delta = sum E[i+1] w[i]` goes into a fresh word that
  stays live through the scan, and unconvert XORs it out and closes it with 17 zero-Toffoli phase products (:779-793).
- **joint_cached** (`RA/r06_joint_top/joint_cached.py:80-93`): delta = sum_{i=9..16} E[i+1] w[i] (8 products) +
  sum_{j=2,4..16} B[j+1] A[j] (8 products) + an extra row of the Hankel root middle product (:21-25,33-34).
- **Hankel** (`RA/a11/hankel_cache_even.py:23-39,52-78`): forward the same Toeplitz map by "leaf" middle products;
  reverse split 18/16; one original word is kept from forward through the scan (12 qubits) and swapped back in.
- **scalar_compact_v3** (`RA/a08/scalar_compact_v3.py:74-77,118-132,161-177,186-200`), reverse only: payload heads are
  multiplied by a or q before the inverse exists (`x*a` into a fresh word, old word X-measured); the inverse is then
  computed only to close the phase, with (Norm, 1/Norm) retained. `RA/a12/known_zero_inverse.py:51-57,70-95`: the
  reverse un-pre inverse reuses the handed zero flag.
- **Thickening** (`K5/exp/new/a03/install_thickening.py:87-97,113-122`): any `conv` / `convolution_xor` with 2..17
  output words and both inputs >= 2 words uses a GF(64)-thickened binary tensor when it has fewer than 42*N terms.
  Same word map; sizes not stated in the source.

### 5.6 Product kernels and counts

- K-product 42; `scale` = 1 product (the old word is X-measured and paid by a zero-Toffoli bilinear phase,
  `converter.py:20-24`); `rank_update` = 1 K-product of two constant-linear combinations (`kernels.py:28-38`);
  `convolution_xor(a, c, out)`: len(a)+len(c)-1 points t = 0, 1, 2, .. (`kernels.py:73-79`), m products at level m;
  `conv(g, q, out, N)` (`direct_kernels.py:19-24`): N = m-1 for `shifted_product`, m for `shifted_conv`, m+1 for the
  full restore; `shifted_pair` = 2 word cswaps; `selected` = 12 ANDs; `selected_dot` = m-1 products + 12; masked
  product = 12 ANDs + one product (`converter.py:75-81`); truncated tensors of length 2 and 3 at 99 and 153
  (`NW/truncated_small.py:1`); Hankel root middle product = 35 rank-one products at points zeta^i, zeta = alpha^117
  (`joint_cached.py:15-25`).
- Per level and direction, in K-products: base m >= 3: pre 3m+3, post 3m+5 plus 2 masked (6m+10); base root 53 + 55;
  production levels 2..15 before thickening: 6m+8.
- Base forward tally: skeleton 209 (17+17+17+17+141) + root 108 + levels 928 + base 8 = 1253 K-products, plus 32 masked
  products and 49 inversions.
- Line patches seen in your counts: the two payload dots with one n-word vector at 154/224/308 terms for n = 2, 3, 4
  (`T/r81_dqi_fold_dots.py`, `T/dqi_int_prek.py:10`), and the payload pair "one word times two scalars" at 70 terms
  instead of 84 (`T/dqi_pub_pair.py:3-6`).

---

## 6. Reverse pass

### 6.1 Un-synthesis: heads recovered by division (not the mirror)

(Read by a helper agent, same rules; "(my count)" / "(my derivation)" are that reader's own arithmetic and algebra.
Extra path abbreviations: `NDF` = `K5/exp/round7/root/norm_deferred_flag_return.py`, `A6/` = `K5/exp/round7/a06/`,
`A5/` = `K5/exp/round7/a05/`, `A14/` = `K5/exp/next/a14/`, `PC` = `K5/exp/next/a06/paired_coefficient.py`.)

**What is live.** `consume_synthesis` is `A6/padded_fused_return.py:45-57`, cloned with `sweep` replaced by
`NDF:140-175` (`NDF:178`); the divider is `NDF:19-137`; the bodies are `A6/padded_rank_return.py:13-31`; the tail is
`A5/raw_live_return.py:45-57` plus `A5/tail_join.py:21-44`; `route_words` is `A5/raw_return.py:66-81`. Imported but not
called on this path: `A6/padded_entry_return.py`, `A6/padded_return.py` (except `constant_qadic`), `A14/raw_pair_fused.py`,
`raw_pair_narrow.py`, `raw_pair_head24_erased.py`, `PC` `pivot` / `closed_scale24`, `K5/exp/round7/a01/outer_quadratic.py`,
`K5/exp/next/a02/*`; `K5/exp/next/a22/*` is not imported at all.

**In.** `consume_synthesis(b, C, B, pole, old_undo)` (`A6/padded_fused_return.py:45`):
- bank C (decode's A) = monomial coefficients of P_1, degree <= 34, top coefficient `r` (= b_0 on entry);
- bank B (decode's B) = low 35 coefficients of P_0, monic of degree 35; its leader `border` is identically 1 and was
  freed (`FD:190`; `K5/exp/frontier/a11/decode_outer_alias_constant.py:3-4`); the sweep re-creates it as `beta = 1`
  (`NDF:142-143`);
- relation (my derivation, from `PB/exp/zero_padding_synthesis/kernel.py:54-57` and `PB/exp/alternating_gauge/even_fold.py:8-10`):
  P_{i-1} = q_i P_{i+1} + h_i (P_i + F_i) + F_i * lead * (kappa_i + x) * x^(deg-2), i = 1..33, F_i = [P_i mod q_i = 0];
- leaders `[C[-2], C[-1], beta]` = (a1, a2, beta) (`NDF:144`): the top two digit words of the C bank and the top digit
  of the B bank;
- transcript: closure cells of `undo` (33 rows `(i, aa, bb, qi, p, t)` with t = (24-bit head mask, 1-bit flag mask) per
  fold, and the tail token); pole = one qubit, used only in the tail.

**Out.** `heads[i]` = (a_i, b_i), i = 0..33, as coefficient words: `heads[2j] = A[2j:2j+2]`, `heads[2j+1] = B[2j:2j+2]`
(`A5/tail_join.py:21-24`), where `A = h0 + C[:-2]`; heads 1..33 come out in place on their original wires;
`real = [A[-1], B[-1]]` = (u, v) = words 68, 69 (`A5/raw_live_return.py:57`); `route_words` is a fixed wire permutation
onto S0..S69.

**q-adic representation.**
- Digit basis e_{2i} = q^i, e_{2i+1} = x*q^i, q = x^2 + x + k; a bank of n words w is P = sum_i w_i e_i.
  `qadic_matrix(n, k)` (`PC:121-129`): column j = the first n digits of x^j; applied as a free linear map.
- `qadic(b, C, B, k=2048)` (`PC:141-147`, called at `NDF:141`): both 35-word banks go from coefficients to q_0-adic
  digits; then `B[i] += implicit_offsets(35, k)[i]`, the low digits of x^35 (`PC:132-138`).
- **Frame** j = `(a, d, k)` = `(A[2j:], B[2j:], kappa_j)` (`A14/raw_pair.py:79-84`); 17 frames, j = 0..16,
  n = len(a) = 35 - 2j. The A-side polynomial of a frame is the n+2 digits `a + [a1, a2]`, the B-side the n+1 digits
  `d + [beta]`. `qframe` (`A14/raw_pair.py:73-76`) re-expresses both in the next kappa (free; `NDF:158-159`).
- `constant_qadic(k, degree, n)` (`A6/padded_return.py:22-32`): the first n q-adic digits of (k + x)*x^(degree-2).
- **U and W**: `U = combine(a[:2])`, `W = combine(d[:2])` (`NDF:154-155`): the lowest digit pair = the residue mod q_k,
  written u + h*xbar with xbar^2 = xbar + kappa_j. The kernels are called with `K=k` (`NDF:166,174`): **the 24-bit
  arithmetic of frame j is K[x]/(x^2 + x + kappa_j), a different extension constant per frame**, with no shift to the y
  basis. As an L element the value at gamma_j is (u + 2j*h) + h*y (my derivation). Frame 0 has kappa = 2048 = L itself.

**The sweep** (`NDF:140-175`). Frame 0 has no first half-pivot (`NDF:157`). For frame j (n = 35 - 2j, k = kappa_j):

    first half-pivot (j >= 1), head 2j:
        completion under F = [W = 0]:  A += F * a2 * (k + x) * x^(n-1)      (12 Toffolis)     NDF:160-164
        U <- U / (W + F)   in K[x]/q_k:   h_{2j} = (A mod q)/(B mod q)                        NDF:165-166
        body:  T = a[2:] + [a1, a2] (n words), S = d + [beta] (n+1 words):  T += floor(h_{2j} * S / q)
               net  A' = (A + h*B)/q,  degree <= n-1                                          A6/padded_rank_return.py:26
    second half-pivot, head 2j+1:
        source = A' mod q   (a[2:4]; for n = 3: [a[-1], a1])                                  NDF:167
        completion under F = [source = 0]:  B += F * beta * (k + x) * x^(n-2)                 NDF:168-172
        W <- W / (source + F):   h_{2j+1} = (B mod q)/(A' mod q)                              NDF:173-174
        body:  T = d[2:] + [beta] (n-1 words), S = a[2:] + [a1, a2] (n words):  T += floor(h * S / q)
               net  B' = (B + h*A')/q,  degree <= n-2                                         A6/padded_rank_return.py:27

Body `quotient_add(b, head, S, T, k)` (`A6/padded_rank_return.py:13-21`): T(x) += sum over t = 0..len(S)-1 of
l(t) * S'(t) * floor(x*L_t(x)/q), with l(t) = head0 + t*head1, S' = S[1:], L_t the Lagrange basis at the points
t = 0..len(S)-1 (`PB/exp/decoder/synthesis.py:27-35`). One 42-product per term: **len(S) K-products per body** (n+1 for
the first, n for the second). Kit total (34+32+..+4) + (35+33+..+3) = 627 (my count); the line's CRT body uses len(T)
each, total 594 (`T/r48_dqi_ret2_lateflag.py:33`, `T/dqi_pub_a1.py:6-16`).
**33 divisions in L-like algebras** (1 + 2*16), giving heads 1..33 in order; none in the tail; head 0 comes from the tail.

**Division kernel** `divide_from_norms(b, x, y, fm, before, after, owner, K)` (`NDF:19-137`); x <- x/y, y kept:

| # | step | Toffolis | lines |
|---|---|---|---|
| 1 | N = Norm_K(y) = y0^2 + y0*y1 + K*y1^2 (K = this frame's kappa) | 42 | `NDF:25-26` |
| 2 | F = [N = 0] (same predicate as [y = 0]) | 11 | `NDF:27` |
| 3 | `before(F)`: targets[i] += F * co[i] * lead | 12 | `NDF:28` |
| 4 | y0 += F (a zero divisor becomes 1); F X-measured | 0 | `NDF:29-32` |
| 5 | x <- x * conj(y) | 99 | `NDF:35-37` |
| 6 | M = N_6(N) in GF(64) | 15 | `NDF:38-41` |
| 7 | F = [M = 0]; N0 += F; M0 += F | 5 | `NDF:42-44` |
| 8 | each 12-bit half of x <- half * N^64 | 2 x 42 | `NDF:45-57` |
| 9 | t = 1/M in GF(64) | 19 or 20 | `NDF:58-67` |
| 10 | each of the four 6-bit parts of x <- part * t | 4 x 15 | `NDF:68-84` |
| 11 | M rebuilt from N and kept coordinates; masks paid | (not counted) | `NDF:85-107` |
| 12 | undo the safes; `after()` = the body, with N, M, t, F still live | body | `NDF:109-112` |
| 13 | F, t, M, N erased by measurement and phases | <= 6 executed | `NDF:113-137` |

Net: x <- x * conj(y) * N^64 / M = x/y; with y = 0 the completed dividend is kept. Steps 1-10 sum to 347 with the
19-product inverse (my sum). Step 9 has three code paths (`inverse6_xor20`; `norm_keep2` + streamed inverse;
`produce_retained`, which the tools say is `inverse6_retained19` in the built decoder, `T/dqi_junc_r8p_div6.py:3-6`).

**Tail** (`A5/raw_live_return.py:45-57`). After the last frame P_33 = `A[34] + a1*x + a2*q_16`, P_34 = `B[34] + beta*x`.
Rename (a1, r, q) = (a1, a2, beta), z = B[-1], u = A[-1]; to monomials: `u += kappa_16 * r`, `a1 += r` (:46-48).
`tail_inplace(b, p=r, q, d=z, u, v=a1, pole, True, tt)` (:50; body `FD:156-167,119-137`), "(delta, N0, N1)" back to
"(d, u, v)":

    1. if pole: (u, v, d) <- (d, u, v)                                          FD:121
    2. qi = inv0(q), Zq = [q = 0]; q, qi made safe                              FD:122,125
    3. if pole: d <- d*q, v <- v/q                                              FD:127-128
    4. Z = [d = 0]; F = Z and not pole; u += F*v/q; then v += F*p/q             FD:132,105-116
    5. di = 1/d (d, di made safe by Z);  u <- u/d;  v += q*u                    FD:161,159
    6. if not pole: v <- v/d                                                    FD:160
    7. p += q*v;  if not pole: d <- d*p (p safe);  p += q*v (restored)          FD:163-166
    8. d += q^2 * u                                                             FD:167

Generic closed form (my derivation): u = N0/delta, v = (N1 + q*u)/delta, d = delta*(p + q*v) + q^2*u. 11 K-products and
3 K-inversions (of q, d, p) (my count). Then the prefix return (`A5/tail_join.py:27-44`): for i = 33 down to 1,
(s, t) = (r, q) if i odd else (q, r): `d += (a_i + [i odd]*b_i) * s^2`, `t += b_i * s` (66 K-products); it ends with
r = b_0, q = 1, z = a_0. Routing puts a_0, b_0 on head 0's handles and (u, v) on words 68, 69 (:54-57). Finally
`cz(heads[i], hm_i)` for i = 1..33 pays the forward's head measurements (`A6/padded_fused_return.py:54-56`).

**Zero handling.** A zero divisor makes the division the identity on the completed dividend; the completion cancels the
forward's F-term (`A6/padded_return.py:3-6`: "P += [source=0]*lead*(k+x)*x^(d-2). The predicate is coherent and the rank
is never inspected"; `A6/padded_rank_return.py:5`). The kit carries no proof (`PC:3` cites a PROOF.md that is not in the
archive). On valid inputs W = 0 only at a terminated fold (ghost head 0, raw dividend = lead * (c0, c1))
(`T/r48_dqi_ret2_lateflag.py:8-10,23-26`). Older docstrings state open obligations for the raw sweep without the padding
completion (`A5/raw_return.py:6`, `A5/raw_live_return.py:6-7`, `A5/tail_join.py:8-9`); the source does not say whether
a06 closes them for every input. Tail zeros are all "made safe" (Zq = [q = 0], Z = [d = 0], [p = 0]).

**Line (tools) changes on top**, for reference: r6n = norm after the product, flagged folds test the 24-bit divisor
(23 ANDs), unflagged folds have no flag and no completion (`T/dqi_build_patch_r6n.py:3-12`; 15 flagged, 18 unflagged,
`T/r48_dqi_ret2_lateflag.py:1,14`); latem = M after the half scalings (`T/dqi_junc_r8p_latem.py:4-8`); div6 = 21-AND
GF(8)-tower inverse of M (`T/dqi_junc_r8p_div6.py:8-14`); a1 = CRT body, a free premap of the old dividend plus len(T)
products (`T/dqi_pub_a1.py:6-16`); r48 = product first, then F = [M = 0] (5 ANDs) or from the 3-bit norm (2 ANDs), exact
at W = 0 only for terminated folds (`T/r48_dqi_ret2_lateflag.py:14-44`).

### 6.2 Un-extract

Mirror in structure, but every measured value has to be re-created to pay its phase, and three things are
recomputed rather than mirrored.

**Local inverse (17x).** `v <- 1/v` again: v currently holds head 2g+1's value w; the reverse computes N(w), t = 1/N(w)
(keeping u6 = N_6(t)), w <- conj(w)*t = v + b, then erases N by a 19-AND cache phase and pays the forward mask
(`PB/exp/inverse12_escape/joint.py:74-78`: 42 + 64 + 84 + 19 = 209). Production variants keep partial norms
(`K5/exp/frontier/root/decode_local_norm_partial.py`, `K5/exp/frontier/a16/decode_partial_many.py`); the line's forms are
`T/dqi_junc_r8p_rinv24b.py` (+15), `T/dqi_var_rinv27.py` (27-AND erasure).

**Jet (ordinary groups).** `reverse_canonical` (`PJ:101-151`; production keeps the 6-bit norm, `K5/exp/frontier/a03/jet_norm6.py:14-48`):
J is an involution on values, so the reverse recomputes it on z = the current u (= 1/u_old): N = N(z) (42),
k = 1/N_6(N) with flag F (15 + 18), `out = v * (conj(z)+F)^2` (99), t = 1/N finished (2 x 15), the two halves of the
new v times t^2 (2 x 42; v is now v_old), the two halves of conj(z) times t (2 x 42; u is u_old again), then N and k
are erased by a 17-AND phase kernel and the forward masks are paid. 42+33+99+30+84+84+17 = 389 (`PJ:1,101-151`).

**Homogeneous group return** (`FD:410-423` is the plain form; production is `K5/exp/new/a01/companion.py:119-177` as
rewritten by `flag_carry.py:54-81` and the round-7 finishers):

    R <- copy of N (= u)                              companion.py:134-135   "terminal ratio"
    D <- 1 (24 fresh); if pole: (N, D) <- (N+1, D+1)  companion.py:136-139   (the projective point at infinity)
    for i = 2g-1 .. 1:  N <- N/q; swap(N, D); L <- L/q; then the same fused products as forward:
                        N += H_i*D;  L += (b_i + c_i*H_i)*D^2                              FD:317-318,324; XS:125-132
    N <- N/q0; swap; L <- L/q0                        companion.py:142-145
    # now (N, D, L) = lambda*(u_g + H_0, 1, lambda*(v_g + b_0)) with lambda = 1/D_f the forward gauge
    normalize N, L (and R) by D                       companion.py:146-148 -> normalize_three / finish_fused
    N += H_0;  L += b_0  (low word)                   companion.py:149-153
    the forward gauge D_f is re-created from R and the chart (R/lambda = N_f) and its mask is paid;
    one N-only reverse chain  (N, D) <- undo of (q*D, N + H*D), i = 2g-1..0  (99 each) returns D to 1   companion.py:168-175

What is recomputed and why: the forward measured D_f out (it would cost 24 live qubits per group through the middle
stages), so the return (i) runs the chain backwards from the affine point (u, 1, v), ending at the original jet times
an unknown scale lambda = 1/D_f, (ii) divides that scale out (one more division by a 24-bit D), and (iii) needs D_f
itself once to pay the measurement: `FD:416-422` replays the N-only "scalar chain" up and down (2 x 2g x 99); the
companion keeps a copy R of u so that N_f = R*D_f is available and only ONE N-only chain is run (`companion.py:1-7`).
The normalizers of the return (`K5/exp/round7/a18/early_shared_companion.py:26-36`, `early_fused_product_companion.py:12-40`,
`K5/exp/round7/a02/narrow_gauge.py`) divide by D in a narrow way: write D = r + g*y, F = [g = 0] (swap halves if so),
rho = r/g, chart word rho^2 + rho + K0 (+ (K0+1)F) = N(rho + y), t = 1/(g * N(rho+y)); then x/D = x*(rho + 1 + y)*t
(`narrow_gauge.py:141-144`, `K5/exp/new/a14/decode_character.py:3`). They use in-place K inverses (63), K products
(42) and "source" scalings by a quantum K word done through GF(8) logarithms and controlled linear maps
(`K5/exp/next/a07/log_source_cap898.py:60-129`: 65-AND GF(64) log, 7-AND log scale, 5-AND norm scale, one Toffoli per
transvection). These are reverse-only kernels with non-bilinear shapes; I did not reduce them to one formula each.
`multiply_pair_and_restore` (`K5/exp/round7/a18/early_virtual_product_companion.py:29-40`): N <- N*C, sqrt(L) <- sqrt(L)*C
(two 99-products), with u = 1/N(C) used only for phases.

**Zero node return.** Plain form (`XS:281-297`, `K5/exp/r-main/narrow240/replay_erase.py:67-88`): undo the controlled
inverse of L, chain backwards from (u_Z, 1), `normal_form` again, then the 12-bit scalar chain (33 x 42 up, 33 x 42
down) to re-create D_f for the gauge mask. Production (`K5/exp/frontier/a12/decode_trailing_companion.py:36-93`), which
is the cleanest statement of the "companion" idea used for the 24-bit groups too:

    ratio <- copy of N (= u_Z)                                              :43-44
    D <- 1; pole correction; 33 reverse steps; N <- N/ks[0]; swap; L <- L/ks[0]      :45-53
    # now D = 1/C, N = (N0 + a_0)/C, L = (L0 + b_0)/C^2, ratio = N_f/C,  C = D_f     :54 (source comment)
    D <- 1/D = C (in-place K inverse);  N <- N*C;  ratio <- ratio*C = N_f;  L <- L*C^2   :55-60
    pay the forward gauge mask on D = D_f                                   :70-71
    N += a_0;  L += b_0  (the original pair);  X-measure N, put ratio (= N_f) in its place   :72-77
    one N-only reverse chain takes (N_f, D_f) back to (N0, 1); free D; pay N's mask  :78-92

The line's Z-T removes even this chain (3.7).

**Un-initial**: the inverse linear map, free.

---

## 7. Kernel inventory (production path), with counts as the source states them

Products (all "in-place rank-one" form: CNOT fan-in onto one wire of each operand, one CCX, CNOT fan-out; 0 ancillas):

| kernel | function | Toffolis | source |
|---|---|---|---|
| GF(4), GF(8), GF(64), K product | z += x*y | 3, 6, 15, 42 | `field.py:64-111` (`tensor`: GF(64) = 5 GF(4)-points x 3; K = 7 GF(8)-points x 6), `field.py:486-500`, `PB/exp/noscratch/kernels.py:27-29` |
| L product, 99 | z += x*y in L | 99 = 11 GF(16)-points (0..9, infinity) x 9 | `PB/exp/mul99/kernels.py:1,14-50,67-74` |
| L product, 105 / 126 | same | 7 GF(64)-points x 15; 3 K-products | `field.py:70-71,461-483`; `common.py:104-111` |
| in-place L multiply | x <- x*y, old x X-measured | 99 | `PB/exp/mul99/schedules.py:17-20` |
| chain pair | N += H*D, L += (c*H+b)*D^2 | 192 / 189 / 186 (c != 0), 182 (c = 0) | `XS:67-105`; `K5/exp/next/a20/*`, `a23/*` |
| norm L -> K | z += a^2 + a*b + K0*b^2 | 42 | `PB/exp/noscratch/schedules.py:12-16` |
| norm K -> GF(64), GF(64) -> GF(8) | same in `tower(12)`, `tower(6)` | 15, 6 | `field.py:160-185` |
| rank-one polynomial update | target += W * (sum a_j x_j)(sum b_j y_j) | 42 | `PB/exp/convert/kernels.py:28-38`; `synthesis_noflag.py:42-52` |
| masked K multiply | x += F*x*(f+1) | 12 + 42 | `FD:62-67` |
| controlled constant | targets += F*c_j*x | 12 | `PB/exp/partial_gauge/tail.py:26-27` |
| cswap of two L registers | | 24 | `FD:406` |

Inverses:

| kernel | function | Toffolis | source |
|---|---|---|---|
| GF(8) inverse | fresh z = inv0(x) | 3 | `field.py:199-226`; `noscratch/kernels.py:35-49` |
| GF(64) inverse, generic tower | 6 + 3 + 2 x 6 | 21 | `field.py:208-239` ("I3=3, I6=21, I12=66, I24=192"); `decode_flagfree_cached.py:17-35` |
| GF(64) inverse, searched | z += inv0(x) | 20; 19; 18 with zero flag; 17 initialized | `PB/exp/inverse_search/inverse20.py:67-72`; `PB/exp/inverse19_joint/kernel.py:12-18`; `PJ:287-331`; `K5/exp/frontier/a18/decode_initialized17_retire_last.py:1` |
| GF(64) leaf on a nonzero input | one AND is 1+a+b | 17 | `T/r46_dqi_ext_inv17.py:5-8`, `T/dqi_int_leafnz.py` |
| K inverse, tower | N_6 (15) + leaf + conj*t (2 x 15) | 63 (leaf 18), 64 (19), 66 (21) | `XS:522-539`; `T/dqi_int_zcache.py:5`; `PB/exp/inverse12_escape/joint.py:55-58` |
| K inverse, cached | 15 raw + leaf 18 + 25 | 58 | `PJ:174,177-226`; `T/dqi_int_zcache.py:6-7` |
| K inverse, in place (streamed) | x <- inv0(x), mask of old x | 15 + 18 + 15 + 15 = 63 | `PB/exp/noscratch/schedules.py:19-48` |
| L inverse, tower | 42 + K inverse + conj*t (2 x 42) | 192 / 190 | `field.py:208-245`; `joint.py:80` |
| L inverse, cached | 42 raw + 58 + 70 | 170 (+ rebuild of retired raw rows: 179, 181, 183) | `PJ:175,177-229`; `decode_flagfree_cached.py:59-87`; `T/dqi_dq3_inv24.py:8-9`, `T/dqi_dq3_om36.py` |
| L inverse, reverse (in place, pays the forward mask) | | 209 (216 generic) | `joint.py:74-78`; `field.py:309-333` |
| jet J(u,v) = (inv0 u, v*(inv0 u + [u=0])^2) | | 269 forward, 389 reverse | `PJ:1,19-36,101-151`; `PB/exp/jet24/kernel.py:1-3` |

Divisions:

| kernel | function | Toffolis | source |
|---|---|---|---|
| K division | x <- x/y | 117; zero-aware 113/117; inverse map 141/144 | `PB/exp/partial_gauge/scalar.py:9-10`; `PB/exp/alternating_gauge/scalar.py:12-39`; `PB/exp/fold_cached_norm/kernel.py:70-72` |
| L division, low width | x*conj(y) 99, N(y) 42, in-place 1/N 63, halves 2 x 42, N(y) again 42, phase <= 36/39 | 369 / 372 | `PB/exp/mul99/schedules.py:23-47` |
| L division, retained norm | 99 + 42 + 64 + 84 + phase 34/36 | 323 / 325; zero-aware 324 | `PB/exp/fold_cached_norm/kernel.py:19-60` |
| L division, GF(64) leaf ("fused") | 99, N 42, halves x conj6(N) 84, M = N_6(N) 15, t = 1/M 20, four parts x t 60 | about 320 + phases | `PB/final_decoder/synthesis.py:24-100` |
| L division of un-synthesis | N 42, [N=0] 11, completion 12, x*conj(y) 99, M 15, [M=0] 5, halves x conj6(N) 84, t = 1/M 19 or 20, four parts x t 60; per-frame extension constant kappa_j | about 347 + rebuild and phases | `K5/exp/round7/root/norm_deferred_flag_return.py:19-137` (6.1) |

Zero tests and phases:

| kernel | function | Toffolis | source |
|---|---|---|---|
| zero flag | F = [x = 0], n-1 ANDs | 5 / 11 / 23 for 6 / 12 / 24 bits | `PB/exp/arithmetic/division.py:94-102` |
| zero ladder held (scan) | | 11 | `common.py:84-94` |
| zero phase | (-1)^(m*[y=0]) | 22 + 1 CCZ for 24 bits | `division.py:105-120` |
| inverse phase, K, classical mask | (-1)^(m . inv0(x)) | <= 36 / 34 / 32 executed (line: 27) | `PB/exp/mul99/phase36.py:38-68`; `PB/exp/fold_cached_norm/phase34.py`; `XS:417-507`; `T/dqi_pub_inv27.py:1-14` |
| inverse phase, GF(64) | | <= 9 / 6 / 4 | `PB/exp/arithmetic/lowwidth.py:47-48`; `XS:383-415` |
| bilinear phase | (-1)^(m . x*y), CCZ under classical control | 0 quantum-controlled Toffolis | `field.py:147-153`; `division.py:27-36` |

---

## 8. Failure handling

Zero-safe conventions (every map is a permutation of all inputs; "exact" below means it also decodes correctly):
- inverses are inv0 (0 -> 0): local inverse (`decode_flagfree_cached.py:73-87`, no flag), K inverses in the tail.
- jet with u + H = 0: (u, v) -> (0, v) by `safe_square` with F = [u = 0], then (0, q*v) (`PJ:25-28`;
  `T/dqi_research_term.py:4`). `model.py:102` calls it `jet_zero_value`; a zero local inverse is `local_zero_inverse`
  (`model.py:94`). The classical oracle calls the cause an "extension pole": the denominator of f_i vanishes at the
  node, i.e. q_i divides it (`model.py:139-140`).
- homogeneous chain: pole = [D_f = 0]; N and D are swapped, so the head value becomes 0 and the node is still
  normalized by a nonzero word (`FD:406`). Both N_f and D_f zero "would be the kit's own failure"
  (`T/r32_dqi-ext_zt.py:18`).
- zero node: pole swap, then L <- 1/L under the pole flag (`FD:239-240`); the synthesis tail has three flags:
  pole, Z = [d = 0], Zq = [q = 0] (`FD:105-137`).
- synthesis folds: F = [A(gamma_i) = 0] replaces the factor by 1 ("that repair can change the decoded rational function
  after an extension pole", `PB/exp/decoder/synthesis.py:3-6`).
- un-synthesis: a zero divisor W means a terminated fold (ghost head 0); exact when the fold is a true termination,
  "cannot occur on a decodable input" otherwise (`T/r48_dqi_ret2_lateflag.py:8-12,24-26`).
- errors of weight < 35: the continued fraction ends early; later heads are 0, later groups see poles, and the
  synthesized locator is the true one times padding factors q_i and a power of x (`model.py:159-162`).
- converter: degree gaps, section 5.
- pole flag carry: P(g-1) = P(g) AND [N(g-1) = 0] "fails only on rare inputs" (`flag_carry.py:8`).

Measured rates for the ThemBones line's own files (`record/best_q31zc14_SOURCE.txt:19-31`, `best_q31zc13_SOURCE.txt:35-38`):
2 to 3 failed shots in 12 runs of 102,400, every one inherited from the parent circuit on the same input. The source
never states which input class they are.

---

## 9. Where the source contradicts the context I was given

1. Nodes: 17 double nodes gamma_g = 2g + y plus a double node at 0, not 35 simple nodes (`FD:22-41`). Consequences:
   two heads per node, a derivative word v next to every value u, a "local" L-inverse per node (head 2g+1 =
   1/(v + b_{2g})), and a K-only chain for the 35th head.
2. Extract order is node by node (each node pulls all earlier heads), not head by head.
3. The kit carries no 24-bit scale between nodes; projective (N, D, L) lives inside one node's chain and D is measured
   out. A carried scale exists only in the line's T1 junction (3.7), whose generator is not in the dataset.
4. Nothing nonlinear precedes the initial linear map in the kit. If your netlist has Toffolis before its big CNOT
   block, either the compactor moved commuting pieces of the map past them, or it is a later redesign.
5. The kit's forward L-inverse is 170 = 42+15+18+25+70 and its reverse 209 = 42+15+19+30+84+19; your 168 and 210 are
   close in total but not in their parts.
6. Your "70- and 84-term blocks over three 12-bit words" have two sources in this family: the even chain step's
   `L += b * D^2` (two K-products sharing b, 84; 3.3) and the converter's payload pair g*(d1, d2) at 70 instead of 84
   (`T/dqi_pub_pair.py:3-6`). The inverse's own 70-product final stage is over (r, g, k) too.
7. Synthesis does not fold head 0 (no outer fold); the scan uses P/q_0. In production every forward fold is a full
   polynomial product (k+3 K-products); there is no L-product and no inversion in a forward fold (section 4).
8. Un-synthesis is not the mirror of synthesis: it is a q-adic division sweep with 33 L-type divisions, and each frame
   j works in K[x]/(x^2+x+kappa_j), i.e. with its own extension constant, so its 99-term products and norm networks
   differ from frame to frame (6.1).
9. Convert is a half-degree Euclid on the square-root halves (B = E^2 + z*O^2) with two payloads, closed by a dot and a
   Toeplitz (short Hankel) map; no CRT. 49 K-inverse sites per direction: pivots a_m twice per level, quotient tops
   q1_m once (section 5).

## 10. What I could not identify

- your split 36/40/20/15 of the 168-unit and 36/35/37/45 of the 210-unit: no kernel in the kit or in the published
  tools states those part sizes (searched docstrings and sources for them);
- the 47-Toffoli block with 17 x 17 operand dimensions in the reverse pass. Candidates by arithmetic only: a K-inverse
  after its norm (leaf 17 + two GF(64) products 30), or a K product plus a 6-bit zero test (42 + 5);
- your 1,340-Toffoli entry block: the kit has no block before the linear map; the line's prefix loop is 31 or 32
  K-products (1,302 or 1,344) per call (`T/dqi_int_pfdp.py:9`, `T/r37_dqi_ext_rp_phase.py:18` "32 products per
  call") but contains no norm/inverse unit, so it is not what you describe;
- anything in Tony Li's file that is later than this dataset (packed 2026-11-20): I have no source for it.
