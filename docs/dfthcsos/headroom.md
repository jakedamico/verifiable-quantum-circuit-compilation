# B3 dfthcsos: the headroom map

Written the night of Dec 2–3 2026 by the dfthcsos task agent (Phase 1). `public.md` is what is public and
what our tools measured on it; `research.md` is the literature pass, which ran nothing. This file says where
the cost is, what bounds it, which families are worth a session and in what order. Nothing here was
submitted and no Phase 2 work was started: the runs below are measurements of public files, calculations
with the verifier's own formulas, and feasibility probes of a few minutes each.

How to read the numbers:
- **measured**: a command and, for evaluator runs, a ledger id. The public best is
  `data/public/dfthcsos/7961b0d6d9ae/` (`credits/dfthcsos/7961b0d6d9ae.md`; its table and loaders are
  Apache-2.0 by their author's NOTICE, its weights by the catalogue's word only, §5).
- **official model**: the verifier's `SpinFreeData_V1`, imported unchanged (`tools/shape_cost.py`,
  `tools/shape_floor.py`).
- **computed**: `tools/floors.py`, on the verifier's own reference loader and numerics (imported unchanged).
- **probe**: `tools/probe_fit.py`, a short fit of error_2 only. A probe is evidence, not a result.
- **predicted**: arithmetic on the above. A prediction stays a prediction until a ladder run backs it.

All tools are under `docs/dfthcsos/tools/`; run them as `.venv/bin/python -I docs/dfthcsos/tools/<name>.py`.

## Summary

1. The public best costs 244,302,831.70 = λ_eff 46.862715 × T 12,872 × Q 405. λ_eff is 0.164% above a
   proved floor. Half of T is the loaders, a third is the inner preparation; 71% of Q is the inner
   preparation's workspace. The formula terms are set by the shape (R,B,C) and the word width alone.
2. **Inside the public design (same shape, word width, batch size and table size) at most 11.1% is left**,
   and 11.0 of that would need every loader at a counting floor nobody knows how to reach. `research.md`
   put the loaders at 1.6–1.8× their floor; its count lets an AND gate read gates that come after it.
   Counted correctly the public loaders are at 1.28× (§2.4). Loader polish is not where the money is.
3. **The money is in the shape.** The inner preparation is charged per weight (R·B·C/16 Toffolis) and its
   workspace per ⌈log₂B⌉; the loaders are charged roughly per √(table bits). Moving the same capacity into
   more, smaller groups (B ≤ 63) is priced at −18% to −21%, and at −26% to −30% with 6-bit words. Nobody
   public has gone below B = 127 at 7 bits. Whether such shapes pass the accuracy gates is the open
   question. Tonight's probes are a mark against doing it with no extra capacity (§3.1: 56.5 mHa at 18
   groups against 17.1 mHa at 9 under the same 15-minute treatment); the price table says small groups
   still win with up to 60% more vectors.
4. Every new table needs loaders of the public kind (215 Toffolis each). With kickmix's own lookup a new
   table would cost 3.3× the public best. So the two sessions are: **the table** (a fitter that works on
   the integer words, pointed at small groups) and **the loader engine** (our own generator, first
   re-emitting the public loaders exactly, then compiling any table).

## 1. Where the cost is

### 1.1 The three factors

| factor | value | share of the room it offers | source |
|---|--:|---|---|
| λ_eff | 46.862715 | floor 46.786180 (§2.1): 0.164% | measured, rung 3, ledger `20261202-232800-d93b`; split computed by `floors.py` |
| T_tot | 12,872 | see 1.2 | measured: `build/clang-release/vqk verify dfthcsos data/public/dfthcsos/7961b0d6d9ae --R 9 --B 127 --C 45` (PASS, 78,016 shots, 0 failed) |
| Q_tot | 405 | see 1.3 | same run |
| cost | 244,302,831.70 | 13.7354× below the reference's 3,355,599,588.32 | rung 3, three salts, same ledger id |

What one unit is worth at this point (the cost is a product, so these are exact to first order):
one Toffoli 0.00777% (1/12,872); **one qubit 0.247% = 31.8 Toffolis**; 1 Ha of Λ 0.178% = 22.9 Toffolis
(dλ_eff/dΛ = E_gap/λ_eff); 1 mHa of E_gap above its floor 0.0127%.

λ_eff taken apart (`floors.py`): Λ = 282.43838 = 281.5237 (forced: (E_gap − C0)/2, §2.1) + 0.9142
(positive eigenvalues of h1′) + 0.0005 (squares that are not semidefinite: 1 of 405). E_gap is 1.0e-5 Ha
above its floor. So of the 0.164%, 0.162% is the positive eigenvalues and the rest is margin.

### 1.2 T_tot = 12,872

| part | Toffolis | share | per unit | what sets it |
|---|--:|--:|---|---|
| loaders, both passes (simulated) | 6,450 | 50.1% | 3,225 a pass; 215 a loader (199–245); 2.65 per address a pass; 43.0 per word column a pass; 0.0050 per table bit | the table: 1,219 addresses × 75 words × 7 bits, cut into 15 batches of 5 words |
| inner state preparation (formula) | 4,137 | 32.1% | 8 per square (3,240 = R·C·⌈(B+1)/16⌉), i.e. 1/16 per weight; 897 that barely move | R·C = 405 squares, B = 127 |
| Givens rotations (formula) | 1,950 | 15.1% | 26 per rotation: 2·75·(2·brot − 1) | brot = 7 only |
| outer state preparation (formula) | 335 | 2.6% | — | R·C + 76 = 481 |

(`vqk verify`'s `resources`; the formula rows are identical in `shape_cost.py 9,127,45,7,5,3225`.)

The loaders, from `public.md` §5.3 (its anatomy tool; I re-ran `vqk profile angle_k_0.kmb --inputs zero
--init "selection<1219"`: 245.0 Toffolis per shot, 245 written, peak 123 live qubits of 128):

- No Toffoli is conditional: the count per shot is the written count.
- 1,543 of the 3,225 Toffolis a pass (47.8%) compute products of address bits into scratch (the cache);
  1,682 (52.2%) write a product into a word qubit. Ten loaders split the address 4|7 (82 cache + 117–123
  output = 199–205); five split it 3|8 (144–147 cache through the same 82 scratch qubits + 95–98 output =
  239–245).
- Each loader has 30 free output bits per address, not 35: bit 5 ⊕ bit 6 of every word is held equal to a
  fixed address function through all 15 batches (the "wires"). Checked tonight on the recovered words:
  for each of the 5 word slots the column bit5⊕bit6 is one single pattern across the 15 batches.
- The words the circuits load are not the `angle_words` array in the public `submission.npz`: 1,246 of
  91,425 words differ, in 520 rows, and both tables decode to the same vectors to 3e-16 (measured). The
  difference is words the decode does not read: 2,329 words (2.55%) sit under a parent amplitude of exactly
  zero, and the loaders use them.

### 1.3 Q_tot = 405

| part | qubits | share | formula | what sets it |
|---|--:|--:|---|---|
| inner preparation workspace (temporary) | 287 | 70.9% | ⌈log₂(RC·⌈(B+1)/2^k⌉)⌉ + (2^k − 1)·b2 + ⌈log₂(B+1)⌉ − 2 = 12 + 15·18 + 5 | b2 = ⌈log₂B⌉ + 11 = 18 and k = 4 |
| inner preparation, persistent | 43 | 10.6% | b2 + 10 + ⌈log₂R⌉ + 2 + ⌈log₂(B+1)⌉ + 2 | B, R |
| outer preparation, persistent | 40 | 9.9% | 2⌈log₂(76 + RC)⌉ + 22 | 256 < 76 + RC ≤ 512 |
| word registers | 35 | 8.6% | J·brot | 5 words of 7 bits |

Temporary space is a maximum, not a sum: outer 90 and the loaders' own scratch 82 are both under 287, so
neither costs anything. The loaders are limited by the 128-qubit cap per circuit, not by Q.

k is not free (`public.md` §5.2, re-checked with `shape_floor.py`): the model takes the largest k with
⌈log₂(RC·⌈B/2^k⌉)⌉ + (2^k − 1)·b2 < 75·brot. At brot 7 that is k = 4 for every shape with B ≥ 33. Two
traps follow: B ≤ 32 at brot 7 lets k = 5 in (Q 622), and so does brot 8 at B ≤ 128 (Q 697).

### 1.4 How the cost follows from the shape

Three rules carry almost everything (official model; the loader rule is §2.4's count, calibrated on the
measured 215 per loader):

1. **Inner Toffolis ≈ R·C·⌈(B+1)/16⌉ + 900**: one sixteenth of a Toffoli per weight, in steps at
   B + 1 = 16, 32, …, 128. The public sits on the top of the step 113–127.
2. **Workspace = 15·(⌈log₂B⌉ + 11) + 17**: 287 for B in 65–128, **270 for B in 33–64**, 253 for B in
   17–32 (legal only at brot ≤ 6).
3. **Loaders ≈ 75·√(A·(brot − 1)/J) × constant** for A addresses in batches of J words: they grow with the
   square root of the table, so one more row costs 2.65 Toffolis at the margin (both passes; half the
   average), and a weight costs as much as 12 table bits.

Priced with these (`shape_floor.py`; "engine" means loaders at the public engine's measured distance from
the count, 1.28×; the first row reproduces the measured 12,872 and 405; accuracy is unknown for every row
but the first):

| shape, brot, J | A | weights | loaders | inner | Givens | T | Q | cost | × public |
|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| (9,127,45), 7, 5: the public best | 1,219 | 51,435 | 6,450 | 4,137 | 1,950 | 12,872 | 405 | 244.30M | 1.000 |
| (12,95,34), 7, 5 | 1,216 | 38,760 | 6,450 | 3,282 | 1,950 | 12,017 | 405 | 228.08M | 0.934 |
| (14,79,29), 7, 5 | 1,182 | 32,074 | 6,335 | 2,831 | 1,950 | 11,451 | 404 | 216.79M | 0.887 |
| (18,63,23), 7, 5 | 1,210 | 26,082 | 6,412 | 2,404 | 1,950 | 11,103 | 387 | 201.36M | 0.824 |
| (24,47,17), 7, 5 | 1,204 | 19,176 | 6,412 | 1,931 | 1,950 | 10,628 | 387 | 192.74M | 0.789 |
| (9,127,45), 6, 6 (13 loaders) | 1,219 | 51,435 | 5,590 | 4,137 | 1,650 | 11,712 | 406 | 222.84M | 0.912 |
| (18,63,23), 6, 6 | 1,210 | 26,082 | 5,557 | 2,404 | 1,650 | 9,948 | 388 | 180.88M | 0.740 |
| (24,47,17), 6, 6 | 1,204 | 19,176 | 5,557 | 1,931 | 1,650 | 9,473 | 388 | 172.24M | 0.705 |
| (36,31,11), 6, 6 | 1,192 | 12,276 | 5,523 | 1,407 | 1,650 | 8,911 | 370 | 154.52M | 0.632 |
| (9,127,45), 7, 7 (11 loaders) | 1,219 | 51,435 | 5,546 | 4,137 | 1,950 | 11,968 | 419 | 235.01M | 0.962 |
| (24,63,17), 7, 5: small groups that need 32% more vectors | 1,588 | 25,704 | 7,487 | 2,377 | 1,950 | 12,149 | 387 | 220.33M | 0.902 |
| (28,63,15), 7, 5: 54% more vectors | 1,840 | 26,460 | 8,139 | 2,431 | 1,950 | 12,858 | 387 | 233.20M | 0.955 |
| (18,63,36), 7, 5: 60% more squares | 1,210 | 40,824 | 6,412 | 3,423 | 1,950 | 12,191 | 390 | 222.80M | 0.912 |

The last three rows are the price of a shortfall: small groups stay ahead until they need about 60% more
vectors or about twice the squares.

## 2. The floors

### 2.1 λ_eff > 46.78618. Proved, for any accepted submission

I re-derived `research.md` §2.1 from `dfthc_math.py` and it holds. With pos and neg the sums of the
positive and of the absolute negative eigenvalues of h1′, s = Σ_b w_b and a = Σ_b |w_b| per square, and
C0 = E_upper − ecore + η·β₁:

1. E_gap = C0 + 2·neg + ½ΣW² (from the E_SOS line of `evaluate_dfthc_vectors`).
2. a + |W + s| ≥ |s| + |W + s| ≥ |W|, so the two-body part of Λ is at least ¼ΣW².
3. Λ ≥ pos + neg + ¼ΣW² = pos + (E_gap − C0)/2, so 2Λ − E_gap ≥ −C0.
4. λ_eff² = E_gap·(2Λ − E_gap) ≥ E_gap·(−C0) > 3.914898 × 559.132473.

Computed (`floors.py`): ecore −21021.214012, β₁ 4.955105, C0 −559.132473, floor **46.786180**. It assumes
nothing about the circuit or the shape; it uses only the fixed shift and the gate E_gap > 3.914898. The
public best is 0.164% above it, and on its table the three pieces of step 3 are 281.5237 + 0.9142 + 0.0005
= 282.4384, the measured Λ. **λ_eff offers 0.16% and no more.**

The proof also says what a fit must keep to stay on the floor: every weight of a square of one sign, and
the offset W opposite to s with |W| ≥ |s| (all 405 squares of the public table do; mean |W|/|s| = 1.44).
Breaking it has a price, 0.178% per Ha of Λ, which a family may choose to pay (§3.4).

### 2.2 Accuracy: R·C ≥ 290 and R·B ≥ 290. Proved, and far from tight

error_2 is the Frobenius distance between Σ_ℓ x_ℓx_ℓᵀ (one term per square, each x_ℓ in the span of its
group's B pair densities) and the fixed matrix M = tei + (S⊗I + I⊗S)/2 in the packed pair basis (2,926 ×
2,926; ‖M‖_F = 12.1842, the same as over the 76⁴ tensor). The approximant has rank at most R·C and at most
R·B, so by Eckart–Young error_2 is at least the tail of M's spectrum. Computed (`floors.py`): rank 288
leaves 20.514 mHa, **rank 290 leaves 19.858 mHa**, rank 330 leaves 9.974, rank 405 leaves 3.895; M has one
negative eigenvalue (−0.0003). This agrees with `research.md` §2.2.

What it assumes: nothing beyond the verifier's formula. What it misses: the squares of one group must
share B rank-one terms, and the vectors live on the angle grid. The public needs 405 squares and 1,143
vectors at 7 bits, and sits on the gate: with its vectors fixed and the sign structure kept, refitting all
51,435 weights for error_2 alone reaches 19.69 mHa (probe: `probe_fit.py base`; its starting point
reproduces the official 19.9990). So the public table has 0.3 mHa of slack in its weights. Letting its
vectors leave the 7-bit grid reaches 17.90 mHa after 47 s more (same probe, `--joint 150`), and 17.07 mHa
after 15 minutes from a damaged start (§3.1), still falling slowly: the grid costs this table about 3 mHa.

### 2.3 The formula terms: exact functions of the shape

Not bounds but arithmetic (official model): Givens = 150·(2·brot − 1), whatever the shape or tree (1,950 /
1,650 / 1,350 at 7 / 6 / 5 bits); outer ≥ 298 (at R·C = 290); inner by rule 1 of §1.4. With R·C ≥ 290
the inner term is at least 1,113 for B in 17–31, 1,492 for B in 33–47 and 1,818 for B in 49–63 (a scan of the
model over R with C = ⌈290/R⌉), against 4,137 paid now. These hold for any circuit, because no circuit enters them.

### 2.4 The loaders: a counting floor of 168 Toffolis per loader at the public table size. Argued

A loader is a circuit of AND gates with free XOR (uncomputing by HMR is free, as `public.md` measured:
1,543 HMR and no conditional Toffoli). Count the functions t ANDs can reach on n address bits with m
output bits: gate i takes two linear forms in the n inputs and the i earlier gates (constants and the six
ways to name one gate's input pair change nothing a later XOR cannot undo), and each output is an affine
form in everything: at most 2^(Σ_{i<t} (2(n+i) − log₂6) + m(n+t+1)) functions. A table with A rows and m
free bits per row is one of 2^(A·m). So for all but a vanishing fraction of tables

    t² + (2n − 3.6 + m)·t + m(n + 1) ≥ A·m.

Computed (`floors.py`): **t ≥ 168** for A = 1,219, n = 11, m = 30 (the public's 30 free bits; 181 at
m = 35). `research.md` §2.3 gives 122 and 132 for the same tables: it counts (n+t+1)(2t+m), which lets
every gate read all t gates, the later ones included, and so counts the t² term twice. **The measurement
side is unchanged (215 per loader); the floor moves from 122 to 168, and the public's distance from it
from 1.76× to 1.28×** (the ten 4|7 loaders: 1.18–1.22×; the five 3|8 loaders: 1.42–1.46×).

Status: argued, not proved, and in both directions. It can be beaten by a table with structure (the count
is over all tables; ours is one we choose), and nothing says a circuit that meets it exists. What it
assumes: nothing about the construction, and no qubit cap (the cap can only raise the true minimum).
What it is good for:

- **The room in the loaders at this table size is at most 3,225 − 15·168 = 705 Toffolis a pass, 11.0% of
  T**, not the 20% `research.md` gives. The public spent two weeks going from 3,468 to 3,225.
- **The price of information.** At t ≈ 200 one more AND buys 2t + 2n + m ≈ 450 bits of table. A Toffoli
  saved per loader needs about 450 bits of that loader's 36,570 to become free or structured. That is the
  exchange rate for dead words, planted relations and shared structure (§3.5).
- **Address permutations are worth nothing.** Reordering vectors inside groups, the groups and the 76
  one-body rows is about 6,800 bits of freedom in all (log₂ of 9!·127!⁹·76!) against 548,550 bits of table:
  under 1% of the loader Toffolis even if all of it were usable.
- **The scaling rule** of §1.4: t ≈ √(A·m) for a large table, so the family total goes as
  75·√(A·(brot − 1)/J).

On `public.md`'s remark that the floor misses the cache: the count covers every AND, cache or output. What
the anatomy shows is where the public engine stands inside its own family. Its cache is the full set of
functions of the high address part and of the low part: 69 + 11 = 80 products for 77 banks of 16 at the
4|7 split, against 82 measured. So the cache is at that family's floor, and the output products (117–123)
are already under the generic figure (153) by planted relations. A loader design that wants to gain has
to leave "cache everything about the address", which is a statement about the table, not the circuit.

### 2.5 Q: 385 at brot 7, 368 at brot 6. Exact, inside the cost model

Q = 40 + inner_p + J·brot + inner workspace, with the workspace by rule 2 of §1.4 (k = 4 whenever
R·C·B > 128·b2 and the trap of §1.3 is avoided). At brot 7 the least is B in 33–64: 40 + 41 + 35 + 269 =
**385** at R ≤ 16, and 387 at (18,63,23) (public 405). At brot 6 with J = 6, B in 17–32 gives 368 to 370. The loaders cannot
lower Q (their scratch is under the workspace already) and cannot raise it short of 270 scratch qubits.

### 2.6 The cost

| floor | value | × public | status | assumes |
|---|--:|--:|---|---|
| the public design: same shape, brot, J and table size, loaders at the count, λ_eff at its floor | 217.19M | 0.889 | λ proved, formula exact, loaders argued | the shape (9,127,45), 7 bits, J = 5, a table without more structure than today's |
| the same with the loaders where they are | 243.90M | 0.998 | proved | the public loaders |
| any shape with R·C ≥ 290 and R·B ≥ 290 at brot 7, loaders at the count | 51.47M | 0.211 | not a usable bound | only the rank bound of §2.2, which a real factorization cannot meet (the scan lands on B = 1) |

(`shape_floor.py`, second block and last block.) The first row is the one that matters: **the current
design has at most 11.1% left in it, 11.0% of which is a loader floor that may not be reachable.** The
third row says the opposite about the design space: outside the public shape there is no bound that
bites, so the map of what is feasible has to be measured. That is the place to look.

## 3. The algorithm families

Costs are in millions; "× ref" is the reference cost 3,355.60M over the cost (the task's factor in the board
score); "gain" is against the public best, 244.30M. Predictions come from `shape_floor.py` (official
formula terms; loaders by the count of §2.4 at the public engine's 1.28×, which reproduces the measured
6,450) with λ_eff held at 46.8627. Chance and effort are my estimates. Effort is in session-days.

| # | family | starts from | predicted cost (range) | × ref | gain | chance | effort |
|--:|---|---|---|--:|--:|--:|--:|
| 1 | **Small groups**: the same capacity in 18–24 groups of B ≤ 63 | our own fitter; the public best table (Apache-2.0) as control and warm start | **201.4** at (18,63,23) (192.7 at (24,47,17); 216.8–228.1 at the fallbacks (14,79,29), (12,95,34); 244.3 if nothing below B = 127 passes) | 16.66 | 17.6% | 15% for the target, 50% for some gain from a shape below 127 | 6–9, plus loaders from 2 |
| 2 | **Our loader engine**: a C++ generator emitting bilinear loaders from a product plan, for any table and any J | Aaron Flouro's 15 loaders (Apache-2.0), rebuilt as our generator that emits them exactly; ThemBones chemistry tools and any-context `gen_chem` (both Apache-2.0) read for the plan search | **244.3** at parity; **235.0** with J = 7 on the public table (230.8–244.3); 239–243 after polish | 13.74 → 14.28 | 0% → 3.8% | 85% parity on the public table, 50% J = 7 pays | 3 to parity, 8–12 to a compiler for new tables |
| 3 | **6-bit words** with J = 6 (13 loaders) | family 1's fitter | 222.8 at the public shape; 180.9 with (18,63,23); 154.5 at (36,31,11) | 15.06; 18.55; 21.72 | 8.8%; 26.0%; 36.8% | 25% | 3–5 on top of 1 |
| 4 | **Mixed-sign squares**: pay Λ for capacity | family 1's fitter with the cost as objective | 237.6 for C 45 → 40 at +2 Ha of Λ (236.8–244.3) | 14.12 | 2.7% | 20% | 1–2 inside 1 |
| 5 | **Information diet**: fewer bits where the decode is insensitive (deep edges), words shared inside a bank | family 1's fitter, family 2's engine | 228–241 (loaders −3% to −13%) | 13.9–14.7 | 1.3–6.7% | 30% | 4–6 after 1 and 2 |
| 6 | **Fewer vectors**, near-full-rank cores: (9,95,45), (9,79,45), (9,63,45) | family 1's fitter | 211.0; 192.7; 165.4 | 15.9; 17.4; 20.3 | 13.7%; 21.1%; 32.3% | 10% | a scan inside 1 |
| 7 | **Loader polish on the public table**: exact pairing, SAT on output blocks | family 2 | 239–243 (floor 217.2) | 13.8–14.0 | 0.5–2% | 60% for 0.5% | open-ended |
| 8 | **λ polish**: positive eigenvalues of h1′ to zero | a weight refit at fixed words | 243.9 at best | 13.76 | ≤ 0.16% | 90% for half of it | 1 |

Licences as recorded in `credits/dfthcsos/`: Aaron Flouro's table and loaders (`a6f864cf6dea`, the loaders
of the public best) are Apache-2.0 (`src-flouro-bundle.md`: Kaggle licence field and `NOTICE.txt`); the
weights that make `7961b0d6d9ae` the best are a different matter (§5, question 2). The
ThemBones generators dataset carries its own `LICENSE` and `NOTICE` (Apache-2.0), on disk under
`data/public/_src/dataset/danishlynxthembones/vqcc-thembones-milestone-generators/…zip.d/` with a `chem/`
folder (tools, table, loaders); any-context's repository has an Apache-2.0 `LICENSE`, on disk under
`data/public/_src/github/any-context/`. Neither has a `credits/` entry yet: the session that first builds
on one writes it. The starter kit and its JAX trainer are not on disk, and `.venv` has no JAX or torch.

### 3.1 Small groups

**Idea.** The formula charges the inner preparation per weight (R·B·C/16) and its workspace per ⌈log₂B⌉,
and charges nothing for the number of groups beyond ⌈log₂R⌉ qubits. The public shape spends 51,435
weights; (18,63,23) holds the same 1,134 vectors and 414 squares in 26,082 weights and drops the workspace
from 287 to 270. Every public table since Oct 28 has B between 127 and 143; the only public shape scan
ran at 8 bits, where the formula forces B ≥ 129 (`public.md` §5.2).

**Predicted.** (18,63,23), brot 7, J 5: T = 6,412 + 2,404 + 1,950 + 337 = 11,103, Q = 387, cost
46.8627 × 11,103 × 387 = **201.36M**, 16.66× the reference, 17.6% under the public best. (24,47,17):
192.74M (21.1%). Range: if the smaller groups need a third more vectors, (24,63,17) is 220.33M (9.8%);
past about 60% more vectors or twice the squares there is no gain (§1.4). With loaders only as good as
ThemBones' on Nov 20 (231 each) (18,63,23) is 210.12M (14.0%). The fallbacks that keep B above 64 are
(14,79,29) at 216.79M and (12,95,34) at 228.08M.

**What tonight's probes say** (`probe_fit.py`, error_2 only, sign structure kept, vectors continuous in
the joint stage; logs in `runs/dfthcsos/probes/`). Each starts from the public best's vectors:

| probe | shape probed | weights refit, vectors fixed | then vectors free, about 160 steps | still falling? |
|---|---|--:|--:|---|
| `base` | (9,127,45) | 19.69 mHa | 17.90 (47 s) | slowly |
| `split 2`: each group cut in two | 18 × (63–64, 22–23) | 861.7 | 236.1 (50 s) | fast, 15 mHa per 13 steps |
| `split 3` | 27 × (42–43, 15) | 1,643.8 | 354.4 (119 s) | fast |
| `split 4` | 36 × (31–32, 11) | 2,300.0 | 513.0 (90 s) | fast |
| `dropB 111`: 16 vectors fewer per group | (9,111,45) | 246.8 | 104.6 (82 s) | 5 mHa per 13 steps |
| `dropB 95` | (9,95,45) | 599.5 | 188.6 (103 s) | 10 mHa per 13 steps |
| `dropC 40` | (9,127,40) | 57.1 | 43.7 (90 s) | 1 mHa per 13 steps |
| `bits 6`: words rounded to 6 bits | (9,127,45) | 520.9 | not meaningful (leaves the grid) | |

Reading: the public table is a point solution. Its cores are not block-diagonal (cutting a group in two
with the vectors held costs 862 mHa), it has no spare vectors (16 fewer per group: 247 mHa) and no spare
precision (one bit less: 521 mHa). None of that says a table fitted for the new shape fails: the joint
short runs were all still falling when they stopped, and a table built for another shape is a poor start.
So two runs were given 15 minutes each.

The one long run (`split 2 --joint 4000 --seconds 900`): 18 groups of 63–64 vectors and 22–23 squares,
the public's 1,143 vectors freed, 2,647 steps in 15 minutes: 861.7 → 191.0 → 120.2 → 98.3 → 85.8 → 77.9
→ 72.5 → 68.3 → 65.1 → 62.4 → 60.2 → 58.2 → **56.5 mHa**, each interval (204 steps) gaining about 0.83 of
the one before, which points to a limit near 48 mHa for this start and this method.

The calibration (`base --perturb 0.012 --joint 4000 --seconds 900`): the public shape, its vectors
damaged by noise to 1,000.7 mHa (765.5 after a weights refit), the same method and budget, 3,230 steps:
765.5 → 58.5 → 36.8 → 29.2 → 25.1 → 22.7 → 21.0 → 19.8 → 19.0 → 18.3 → 17.8 → 17.4 → **17.07 mHa**, still
falling by 0.3 per interval.

| same method, 15 minutes, start near 800 mHa | after about 250 steps | at the end |
|---|--:|--:|
| 9 groups of 127 vectors, 45 squares each (damaged public table) | 58.5 mHa | 17.07 mHa |
| 18 groups of 63–64 vectors, 22–23 squares each (public table split) | 191.0 mHa | 56.5 mHa |

**That is a mark against (18,63,23) at equal capacity: 3.3 times the error under the same treatment.** It
is not a verdict on the family. The damaged table starts inside the basin of a known solution and the
split one does not; the method is one local descent; the squares were kept one-signed; no vector or
square was added. What it changes: the target row of the price table is now the unlikely case, and the
session's first job is a capacity scan (how many vectors and squares B = 63 needs), not one fit.

**First experiment.** Continuous fits (vectors free, one-signed squares) at B = 63 over a short capacity
scan, (18,63,23), (21,63,23), (24,63,17), (18,63,30), each from several starts and run to convergence,
beside the same fitter at (9,127,45) as the control. The control has to
reach 17 mHa or better (the calibration reached 17.07 in 15 minutes). A candidate shape goes on to the
integer stage if it reaches the control's value plus 1 mHa: the public table needs that much room between
its continuous value and the gate. Kill: B ≤ 63 above 30 mHa at 1,134 vectors and above 20 mHa at 1,512
vectors ((24,63,17)); then try (14,79,29) and (12,95,34) once each and stop.

**Effort.** 6–9 session-days to a table that passes rung 1 on kickmix lookups (fitter 2, integer words
3–4, the gates on error_1, E_gap and pos 1–2). A submission also needs family 2's loaders.

**Risks.** Capacity (above). Integer words: the gate is met at 7 bits only by optimizing the words
themselves, which took the public field three weeks; rounding is hopeless at any width below about 12
bits (the reference's own 12-bit rounding leaves 18.6 mHa). error_1, at 19.999 mHa in the public table,
is its own integer problem on the 76 one-body rows. A new table has no planted relations, so its loaders
start nearer 231 than 215.

### 3.2 Our loader engine

**Idea.** A loader computes Δ_k(a) with a cache of address products, output products of two mixed linear
forms, CX layers and HMR erasure (`public.md` §5.3). We need a C++ generator that emits such a loader
instruction by instruction from a product plan, and a plan compiler: split choice per loader, cache,
relations, pairing. With it: any new table gets loaders; J becomes a knob; solvers get a plan to work on.

**Why it is needed.** kickmix's `gen_lookup` costs A − 2 per loader (measured on the reference: 3,974 at
A = 3,976), so 15 × 1,217 = 18,255 a pass on a 1,219-row table: T = 42,932, 3.34× the public best. No
table from families 1, 3–6 can be submitted without this engine.

**Predicted.** Parity on Flouro's own submission (`a6f864cf6dea`: the public best's loaders with his own
weights, §5) is its cost exactly, 244,318,102.78: the same instructions. J = 7 on the same vectors (11 loaders, 49 register qubits, 68 scratch): loaders
11 × 252 = 2,773 a pass, T 11,968, Q 419, **235.01M** (3.8%). It breaks even at 3,010 a pass
((12,872 − 2x)·419 = 12,872·405 gives x = 215). J = 6: 242.20M (0.9%); J = 10: 230.79M on the count, but
with 47 scratch qubits the cache no longer fits and I do not trust the model there. `research.md` T7
calls J = 5 optimal; the public only ever compared J = 3, 4 and 5.

**First experiment.** Take the plan of public loader 2 (4|7, 205 Toffolis) out of its netlist with the
anatomy tool, emit it from our generator, and verify the family with that one loader replaced:
`./ev run dfthcsos <dir> --rung 2 -p 244318102.78`. The number: T_tot 12,872 and the same words.

**Effort.** 3 days to all 15 loaders emitted exactly; 8–12 to a compiler within 5% of the public count on
the public table; 2 more for the J experiment.

**Risks.** The public table was made for its loaders (its NOTICE: "69 relations"), so parity on that
table says little about a new one. A phase error on a rare HMR branch passes 64 shots per address: the
engine needs an all-outcome check (§6). The wires rest on a host statement we have second-hand (PLAN.md
§6). The public keeps shaving these loaders by a Toffoli a day: parity is a moving number.

### 3.3 6-bit words

**Idea.** brot 6 with J = 6 keeps the register at 36 qubits (35 now) and needs 13 loaders instead of 15;
Givens falls by 300; and B ≤ 32 becomes legal for Q (§1.3).

**Predicted.** Public shape: T = 5,590 + 4,137 + 1,650 + 335 = 11,712, Q = 406, 222.84M (8.8%). With
(18,63,23): 180.88M (26.0%). At (36,31,11): 154.52M (36.8%).

**Evidence.** Rounding the public words to 6 bits and refitting the weights gives 520.9 mHa (probe
`bits 6`), 26 times the gate. That rules out rounding and nothing else: by the same measure the 7-bit
table could not exist. The history is the better guide: the public went from 8 to 7 bits without adding a
vector (1,144 to 1,143), by word-level search.

**First experiment.** Family 1's integer stage at 6 bits on the public shape, started from the rounded
public table: error_2 after a day of descent. Under 40 mHa and falling: go on. Flat above 100 mHa: stop.

**Risks.** Accuracy on both gates; one bit less is half the grid points per angle and the search gets
harder as well as the optimum worse. Effort 3–5 days once family 1's integer stage exists.

### 3.4 Mixed-sign squares

**Idea.** §2.1's proof says Λ stays on its floor only while every square is one-signed. The public fits
under that as a hard constraint, so nobody has priced the alternative: a square with signed weights is a
general matrix in its group's span instead of a semidefinite one, and costs ¼δ(a + (2c − 1)|s|) of Λ for
a sign excess δ = a − |s|, at 0.178% per Ha. The fitter minimizes λ_eff × T × Q itself and decides.

**Predicted.** If mixed signs let C fall from 45 to 40 at 2 Ha of Λ: T 12,474, λ_eff × 1.0036, 237.6M
(2.7%). C = 40 breaks even at 17 Ha. The larger use is inside family 1, as what may let a small-group
shape pass.

**Evidence** (public vectors fixed, weights refit for error_2 alone, 300–400 steps):

| | one-signed squares | signs free (`--signed`) | Λ the free signs would cost, unpenalized |
|---|--:|--:|--:|
| C = 45 (`base`) | 19.69 mHa | 19.62 mHa | 2.3 Ha (0.40%) |
| C = 40 (`dropC 40`) | 57.1 mHa | 29.4 mHa | 190 Ha (34%) |

At the public point free signs buy nothing (0.07 mHa). At C = 40 they halve the error, so the capacity
is real, but the probe's Λ is an upper bound of little use: it starts from each core's top eigenvectors,
the most mixed-sign basis there is, and nothing in it pays for Λ. Break-even for C = 40 is 17 Ha.

**First experiment.** The same probe with Λ in the objective and the squares rotated within each group
toward one sign: the curve of error_2 against Λ excess at (9,127,40) and at a small-group shape. One day.
Effort 1–2 days as an option of family 1's fitter.

### 3.5 Information diet

**Idea.** By §2.4 a loader costs about √(rows × free bits), and a Toffoli is worth 450 bits. The public
table spends 6 free bits on every word (4.0% of its words are zero, 8.0% are multiples of 32). But a word's
effect on the vector is scaled by the amplitude arriving at its edge's parent, so words deep in the tree
matter less. Three ways to load less: fewer low bits on insensitive word columns (a bit that is always 0
is no output); words shared by the 16 rows of a bank (then they come out of the cache with no product);
a tree built so that the insensitive edges fall in the same batches.

**Predicted.** If the average word needs 4.5 bits instead of 6: loaders × √(4.5/6) = 0.87, T −864,
227.9M (6.7%). At 5.25 bits: 236.4M (3.2%). From tonight's measurement alone (below): 0.32 bits a word,
loaders −2.7%, 241.0M (1.3%).

**Evidence** (probe `lsb --depth …`: the low bit dropped on some word columns of the public table only;
error_2 before any refit, and after a 300-step weights refit):

| word columns, by the depth of the edge's child in the tree | columns | before | after refit | per column, in quadrature |
|---|--:|--:|--:|--:|
| depth 1 | 7 | 650.1 mHa | 364.6 | 246 mHa |
| depth ≤ 2 | 26 | 861.0 | 462.4 | depth 2 alone: 129 |
| depth ≥ 3 | 49 | 538.7 | 267.3 | depth 3 alone: 93 |
| depth ≥ 4 | 24 | 275.3 | 147.0 | 56 |
| all (`bits 6`) | 75 | 1,028.6 | 520.9 | |

The contributions add in quadrature (861² + 539² ≈ 1,016² against 1,029²). A word on a top-level edge is
4.4 times as sensitive as one at depth 4 or below, 2.1 bits. With the same number of bits on every
column the table's precision is not where its sensitivity is: spreading the same error evenly would need
0.32 bits a word less (½·log₂ of the mean square over the geometric mean square of the four classes).
That is small; the larger part of the family is a tree and a fit made for it, which is not measured.

**First experiment.** The sensitivity of error_2 to the low bit of each of the 75 word columns of the
public table (75 weight refits), then a tree chosen for it. Effort 4–6 days, after families 1 and 2.

**Risks.** It is the same trade as fewer vectors or fewer bits: information for accuracy. The fit
decides where information is cheapest; the public table gives no sign that anyone asked.

### 3.6 Fewer vectors

(9,95,45) is 211.0M, (9,79,45) 192.7M, (9,63,45) 165.4M on paper. The probes say the public table cannot
spare 16 vectors per group without a refit (247 mHa fixed, 105 after 82 s free and falling), and the
field has sat at 1,143–1,144 vectors through three changes of shape and word width, which reads as a
capacity wall at this precision. A scan point for family 1's fitter, not a session.

### 3.7 Loader polish on the public table, and 3.8 λ polish

The floor leaves 705 Toffolis a pass in theory (§2.4); the field has been taking about one a day. Exact
pairing by matroid parity (any-context lists it as open) and SAT on the output layer are the tools. It is
what family 2 does after parity, on whatever table is then ours. λ polish is 0.16% at most (§2.1), is what
the public does daily, and is a last step on the final table.

### 3.9 Looked at and dropped

- **Unary iteration, QROAM, select-swap**: at least 6,095 Toffolis a pass under the 128 cap (`research.md`
  T2 arithmetic; unary measured at A − 2 per loader).
- **Erase and reload** (measure the previous batch away, fix the phase with a small lookup, load the new
  batch fresh): the fresh load costs as much as the XOR load and the phase fix-up adds about 2√A; and the
  same circuit has to run the chain backwards.
- **Conditional Toffolis**: a Toffoli under an HMR outcome counts one half, but kickmix has no measurement
  that reads a qubit's value (only HMR, whose outcome is uniform), so a classical bit never knows the
  address and nothing in a loader's forward computation can be made conditional.
- **Address permutations**: 6,800 bits (§2.4).
- **J below 5, brot 8 and above, B in 17–32 at 7 bits, R·C below 290**: priced or proved out (§1.3, §2.2,
  `public.md` §3).
- **A smaller inner QROAM block (k = 3)** to halve the workspace: the model only takes k = 3 when
  R·C·B ≤ 128·b2, about 2,300, or at brot ≤ 3.

## 4. The ranking

Expected gain per week = chance × gain / effort, with the dependencies made explicit:

| rank | family | chance × gain | weeks | per week | note |
|--:|---|--:|--:|--:|---|
| 1 | 1 small groups | 0.15 × 17.6% + 0.35 × 9% ≈ 5.8% | 1.5 | 3.9% | needs 2 to be submitted |
| 2 | 2 loader engine | 0.5 × 3.8% + 0.6 × 1% ≈ 2.5% of its own | 2 | 1.3% of its own | and it is the gate for 1, 3, 4, 5, 6: without it their gain is zero |
| 3 | 3 6-bit words | 0.25 × 8.8% ≈ 2.2% (more on top of 1) | 0.8 | 2.8% | a mode of family 1's fitter |
| 4 | 4 mixed-sign squares | 0.2 × 2.7% ≈ 0.5%, plus what it adds to 1's chance | 0.3 | 1.8% | an option of family 1's fitter |
| 5 | 5 information diet | 0.3 × 3% ≈ 0.9% | 1 | 0.9% | after 1 and 2 |
| 6 | 6 fewer vectors | 0.1 × 20% ≈ 2% | 0.3 | — | scan points of 1 |
| 7 | 7 loader polish | 0.6 × 0.5–1% | open | low | what 2 does at the end |
| 8 | 8 λ polish | 0.1% | 0.2 | low | last step |

**The two that go first: family 1 and family 2, as one design in two sessions.**

- **Family 1** is the only place a double-digit gain is priced, it is a redesign nobody has published, and
  families 3, 4 and 6 are settings of the same fitter. Its session owns the table: shape, word width,
  words, weights, tree. Its first week answers the question the whole ranking turns on (does a small-group
  shape reach 20 mHa), and the answer is worth having even if it is no.
- **Family 2** scores low on its own and still goes second, because every table but the public one is
  worth nothing without loaders of the public kind (§3.2), and the public's loader code is not published
  (the best table and loaders are netlists only). Its own unpublished lever is J. Its session owns the
  circuits.

The two meet at a file: a table (`words.npy`, `submission.npz`) goes from session 1 to session 2, and
loader costs per column and requests for relations come back.

**Not worth a session:** loader polish on the public table (the field does it daily and the floor caps
it at 11%), λ polish (0.16%), fewer vectors on its own, and everything in §3.9.

A ranking led by a polish step would need a reason; this one is led by a redesign of the factorization.
The reason the second place goes to infrastructure is above.

## 5. For Jake

1. **Our loaders will be Aaron Flouro's design rebuilt.** The public best's loaders are Apache-2.0 netlists
   with no generator. Family 2 starts by emitting them exactly from our own C++ generator, with the plan
   read out of the netlist. That is the generator rule of CLAUDE.md as I read it, credited to him. Do you
   agree that an exact re-emission from an extracted plan counts as "rebuilt as our own generator"?
   My recommendation: yes; it is the only way to have their loader quality in week 1.
2. **The licence of the weights `a15f8e88` is second-hand.** The best table and loaders are Aaron Flouro's
   (licence read in his NOTICE). The weights refit that makes `7961b0d6d9ae` the best is attributed to two
   different people by two sources, and its Apache-2.0 status is the catalogue's word. Recommendation:
   never submit that file; use Flouro's own `a6f864cf6dea` (244,318,102.78, 63 ppm worse) as the licensed
   starting point, and refit the weights ourselves (family 8, a day).
3. **Wires.** Every competitive loader reads the previous batch. PLAN.md §6 already records your call
   (use them, hedge at the freeze). Family 2 follows it; a compliant variant costs 1.3–3.6% by
   any-context's count and is not built unless you ask.
4. **Margins at the gates.** The public best sits 1e-6 Ha under the error gates and 1e-5 above the gap
   floor. A margin of 1e-9 Ha is free; BLAS differences move error_2 by about 1e-12. Recommendation: our
   tables keep 1e-7 Ha on each gate, which costs under 1 ppm.
5. **The Dell.** Family 1's fits are float64 linear algebra on 2,926 × 2,926 matrices, about 0.3 s per
   step on 8 threads here, hours per shape. A shape scan is many independent fits. Recommendation: offload
   the scan to the Dell once the fitter is stable, and keep this machine's queue for the ladder.
6. **How long to give family 1 before the fallback.** If no shape below B = 127 reaches the gate, session
   1's time is lost except for the fitter. Recommendation: a hard look after 5 session-days (§3.1's kill
   test), then switch that session to family 3 on the public shape and family 5.

## 6. Kit requests

In order of need:

1. **An all-outcome loader check** in `vqk verify dfthcsos` (or `vqk prove`): for every address, that the
   output words, the clean workspace and the phase hold for every HMR record, not for 64 samples. A loader
   is CX, X, CCX, HMR and conditioned Z/CZ, so the phase is a GF(2) polynomial in the outcomes and can be
   checked symbolically. Family 2 cannot trust a new engine without it.
2. **`./ev run dfthcsos` on a table without loaders**: rungs 0–1 from `words.npy` plus `submission.npz`,
   with the loader Toffolis given as a number (`--loaders-per-pass`). Family 1 needs the official
   numerics and the modeled cost on hundreds of tables before any loader exists.
3. **A chain-aware profile** (`public.md` kit request 3): `vqk profile --family <dir> --k <i>` starting
   loader i from batch i−1. And per-Toffoli records (`public.md` request 4).
4. **A fit job class in the queue**: fits run for hours on 8 threads; `./q` is built for short jobs. A
   low-priority long slot, or the Dell offload as a queue target.
5. **JAX or torch are not needed**: the fitter is numpy/scipy float64 (measured 0.3 s a step). No request.
6. **`shape_cost.py` as a kit function**: `vqk cost dfthcsos --shape R,B,C --brot b --J j --loaders n`,
   the official model in C++, so a generator or a search can price a shape without Python.

## 7. Where `research.md` and the measurements disagree

The measurement wins in every row; `public.md` §7 has the rest (it confirmed the formula prices and the
shape of the loaders).

| `research.md` says | what I find | consequence |
|---|---|---|
| §2.3: loader counting floor 122–132 per loader; the public at 1.6–1.8× | 168–181 (`floors.py`; its count lets a gate read later gates); the public at 1.28× | the loader room at this table size is 705 a pass, not about 1,300; loader polish drops in the ranking |
| §2.3: overall T ≳ 7,900 at brot 7 and A ≈ 1,219 | 11,462 at the public shape with the corrected count (§2.6) | "61% of the public's T" becomes 89% |
| T7: J = 5 is optimal by the √ model | the same model gives J = 6 at −0.9% and J = 7 at −3.4%; the count-based model −0.9% and −3.8% (`shape_floor.py`) | J is a lever of family 2, untested |
| T1: the same capacity in smaller groups, −17.5% | the price is confirmed (0.824); a 15-minute probe at equal capacity stopped at 56.5 mHa where the same treatment of the public shape reached 17.1 (§3.1) | the family stays first but its target is a capacity scan, not one shape |
| T3: (10,129,46) went 13.08 → 19.41 mHa "after 8-bit rounding", as a measure of what rounding costs | rounding the public 7-bit words to 6 bits costs 1,029 mHa, 521 after refitting the weights (probe `bits 6`) | no table at 8 bits or below is made by rounding; a fitter has to search the integer words, and that is most of family 1's effort |
| §5: the bundle's `submission.npz` holds `angle_words` 1219×75 | it does, but they are not the words the loaders load: 1,246 differ, all in words the decode never reads; the vectors are identical | read words from the circuits (`vqk verify --words-out`), never from the npz |
| §2.1: Λ of the public table = 281.5237 + 0.9401 + 0.0103 | that was Flouro's own weights; the current best is 281.5237 + 0.9142 + 0.0005 | 0.162% of λ_eff is left, all of it the positive eigenvalues of h1′ |
| §0, §2.1, §2.2: the λ_eff floor 46.7862 and R·C ≥ 290 | both confirmed by my own calculation (46.786180; rank 290 leaves 19.858 mHa) | — |

And one remark in `public.md` (§5.3, §7) that I read differently: the counting floor does not "miss the
cache"; it counts every AND. The cache is where the public engine sits on its own family's floor (§2.4).

## 8. Tools and commands

All under `docs/dfthcsos/tools/`, run with `.venv/bin/python -I`; none executes downloaded code.

| tool | what it gives | time |
|---|---|---|
| `dfthc_ref.py` | the official reference and numerics, imported unchanged; the packed target M; a candidate's weights and decode. Caches the reference in `runs/dfthcsos/_cache/` | 10 s the first time |
| `floors.py [candidate dir]` | §2.1 (C0, the λ_eff floor, Λ in three pieces), §2.2 (spectrum of M, least squares per error), §2.4 (the loader count) | 20 s |
| `shape_floor.py` | §1.4 and §3: any (R,B,C), brot, J priced with the official formula and the loader model; `price(R,B,C,brot,J)` | 30 s |
| `probe_fit.py <probe>` | §3's probes: `base`, `split K`, `dropB B`, `dropC C`, `bits b`, `lsb --depth geN`, with `--joint N --seconds S` for a joint run, `--perturb x` for the calibration and `--signed` for weights of either sign | 1–17 min, through `./q -n 8` |
| `shape_cost.py`, `loader_anatomy.py` | the research and public agents' tools, used as they are | |

The probe logs are in `docs/dfthcsos/probes/` (copied from `runs/dfthcsos/probes/`, queue lines removed),
with the scripts that ran them. No probe went into the ledger: none is a circuit. The only ladder
numbers in this file are the public agent's (ledger ids in `public.md` §3) and tonight's
`vqk verify dfthcsos` on the public best (PASS; T 12,872; Q 405).
