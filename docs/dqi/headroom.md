# DQI (task B2): the headroom map

Written in the night of Dec 2 to 3 2026 by the dqi task agent (Phase 1). It builds on
[public.md](public.md) (the public files, measured) and [research.md](research.md) (the literature
pass, which ran nothing). Where they disagree the measurement wins, and section 3.4 lists what that
changed. Nothing here was submitted or uploaded. Downloaded generators and notebooks were read, never run.

**In one paragraph.** The public best (Q 900, 316,112 Toffolis a shot, 80.1× the reference on a clean
draw, 79.8× to 79.9× expected) is one architecture that every competitive file shares, and it sits
close to that architecture's floor: two triangles of field products each way, a half-size Euclid each
way, and an 11-Toffoli scan. I priced every redesign I could think of or find; each one that removes a
triangle needs storage the 840-qubit bank does not have, and at this cost function one extra
12-bit word costs 8,400 Toffolis. So my honest outlook for this task is **0% to 4% past the public
best**, not the 10% to 30% of PLAN.md §5. The arithmetic under 86% of the Toffolis is the only lever
that could give more, and a public team's log (any-context, section 3.2) shows most of that search
already done, with nothing found. The two briefs follow from that: hold the frontier as our own
generator and descend into it, and a four-day probe of the kernel questions still open.

**Corrections from Phase 2's first day (Dec 3).** Measured on the base with the lane's tools;
the detail, with commands, is in [lane-dqi.md](lane-dqi.md).

- **Section 1.1, the architecture.** The base is not 35 simple nodes with one head each. It is
  the confluent design of the parent kit ([kit-algebra.md](kit-algebra.md)): 17 double nodes, a
  value and a derivative at each, two heads a node, and a tail fed by the two top syndromes (a
  double point at infinity). The base has its own node constants and order, and it expands 1/r.
  `docs/dqi/tools/base_model.py` is that algebra and reproduces the true locator on 2,033 of
  2,033 patterns of weight 35; `cf_model.py` describes an older design. The unit of extraction
  is the jet J(u, v) = (1/u, v/u^2): an inversion in GF(2^24) at 168 Toffolis and a product at
  99. The count "595 pairs" does not apply; with double nodes there are 272 (node, earlier
  head) pairs.
- **Section 1.2, the census.** 3,524 products of GF(2^12) at 42 (46.4% of the Toffolis as
  written, where this map estimated 3,200), 5,607 GF(16) blocks of 9 (about 510 products of
  GF(2^24)), about 300 inversions of GF(2^12) which with what is multiplied by them are 20%
  of the circuit, the scan 13.9%. A product kernel also leaves "raw" wires (bilinear forms
  that are not the product) which later Toffolis use, so the kernels are not independent.
- **Section 1.3, the reverse premium**, on seams read on the wires (lane-dqi.md, Dec 3 15:40):
  extract 55,787 against unextract 66,007 (+10,220), synthesis 30,639 against 36,793 (+6,154),
  convert 40,350 against 42,340 (+1,990); total +18,364. The split by the phase cut (+8.3k,
  +6.9k, +3.1k) put 1,173 Toffolis of convert into synthesis and the end of extract into
  synthesis too.
- **Section 1.5, failures.** Located. 45 failing inputs from 6,144,000 shots (0.75 a draw):
  in 43 the first degenerate kernel is an inversion of zero in GF(2^24), at 37 different
  places in the extract; every input of weight 17 fails at one place. A second
  2,048,000-shot run gave 7 failed shots, one of them the first phase error seen; both runs
  together 0.60 ± 0.12 a draw. The conclusion stands: handling the zero everywhere costs more
  than the failures.
- **Sections 2 and 3.** The floors are stated per field product and per kernel and were
  argued on the 35-node picture. Floors 1 to 10 (kernels, the scan, Q) do not depend on it.
  Floor 11 ("two triangles each way") and the prices of families G, R and C have to be redone
  on the confluent design once the stage contracts are read; until then read them as
  estimates. The cross-file "transplants" of section 3.2 (synthesis at 27,846 and so on) come
  from a line with a different stage interface: the base's synthesis is the kit's full folds,
  660 + 68 products, and is not 65 products of waste.
- **Section 3.2, family K.** One Toffoli off the 42 is 3,524 Toffolis (1.1%), not 3,000 to
  3,400.

How numbers are tagged:

| Tag | Meaning |
|---|---|
| **measured** | a run of ours tonight: the command is given; files are under `runs/dqi/` of the `dqi` worktree (git-ignored) or in the ledger |
| **public.md** | measured by the public-circuit agent tonight; the section is given |
| **computed** | own arithmetic: the formula or the script (`docs/dqi/tools/floors.py`, `cf_model.py`) is given |
| **source** | read in a public source by me or by a reader agent I sent; the file is named. Not checked by a run unless it says so |
| **any-context** | `data/public/_src/github/any-context/kaggle-google-quantum-ai/notes/EVO_LOG.md` (Apache-2.0, commit `9c1c1d5`, Dec 2): the running log of another team's solver campaign on the 890- and 900-qubit DQI files, runs 1 to 51. Read by me; their results, not ours (`credits/dqi/src-any-context-notes.md`) |

The reference costs 24,439,463,583,672.93 (Q 1,893, T 5,725,108). "Ratio" is reference over cost.

## 1. Where the cost is

The public best is `3fb3bafb43fe` (Konrad, Nov 30, on Tony Li's 900-qubit decoder `4b5721411adc`;
both Apache-2.0, `credits/dqi/3fb3bafb43fe.md`). Cost = R · Q² · T.

| Factor | Value | Source |
|---|---|---|
| Q | 900 = 840 syndrome qubits + 60 | measured: `vqk profile data/public/dqi/3fb3bafb43fe.kmb --inputs dqi --depth 1` (`runs/dqi/headroom/profile_3fb3bafb43fe.json`): `num_qubits` 900, `live_qubits.peak` 900, `idle_at_peak` 0 |
| T | 316,111.8 a shot on 2,048 shots of our draw; 316,109 to 316,114 on official draws; 318,962 as written | measured (same run); rung 3, ledger `20261202-231823-f6b9` (public.md §1) |
| R | 1.191260 with no failed shot; 1.196731 with one; 1.201388 with two | computed: `floors.py`, the verifier's own formula |
| Cost, clean draw | 305.02e9, ratio 80.12 | rung 3 (public.md §1) |
| Cost, expected | 305.9e9 to 306.2e9, ratio 79.9 to 79.8, at 0.69 to 0.89 failed shots a draw | computed: `floors.py` (Poisson mean of R); rates from public.md §1 |

One qubit is worth 702 Toffolis and one failed shot 1,452 (computed: 2T/Q and (R(1)/R(0) − 1)·T). A
12-bit word of extra workspace is therefore worth **8,400 Toffolis**, 2.7% of the circuit.

### 1.1 The architecture, as algebra

No public description covers the frontier netlist itself (Tony Li's generator replays recovered
assembly; "the upstream optimizer that chose the formulas was not recovered", his `dqi/README.md`).
The architecture is James Day's, and team ThemBones' kit (Apache-2.0, the parent of Tony Li's file)
documents it. Read in source by a reader agent, then **checked by my own model run**:
`.venv/bin/python docs/dqi/tools/cf_model.py --shots 50 --weight 35` (and 34, 31, 20, 3) decodes 50 of
50 random error patterns exactly at every weight, with the steps below on field elements.

With K = GF(2¹²) and L = GF(2²⁴) = K[y]/(y² + y + 2048):

1. **Initial map (free: CX only).** Pick 35 nodes α_i in L outside K, with minimal polynomials
   q_i(x) = x² + x + κ_i, P = ∏ q_i. The 70 syndrome words become the 35 values v_i = r(α_i) of
   r(z) = Σ_k w_k / (z − x_k), w_k = e_k x_k P(x_k), a rational function with one pole per error. A node
   outside K is never an error position, which is why the extension field is there.
2. **Extract.** The continued fraction f_i = h_i + q_i / f_{i+1}: head h_i is the two-word value of
   f_i at node i, and every later node is updated. (My model starts it from 1/r, so that it ends
   after w heads at weight w; the public files differ in such conventions and in their nodes: the
   ThemBones line uses 17 double nodes and a double node at 0.) 35 heads of two words fill the 70 words. The work
   is one operation per (head, later node) pair: **595 pairs**. Affine form: one L-inversion per pair
   (Day, 114k). Projective form, used since Oct 29: a chain (N, D) ← (q D, N + H·D) per target node,
   **one L-product per pair**, then one L-division per node.
3. **Synthesis.** From the tail: (N, B) ← (h_i N + q_i B, N). One product of a two-word head with a
   growing polynomial per step, len(N) + 1 products of K by evaluation and interpolation: **663
   K-products** in all (computed by the model). At 42 Toffolis that is 27,846, exactly Rithvik
   Redrouthu's measured synthesis (public.md §6). The result is r = A/B: locator B (35 words) and
   numerator A (35 words).
4. **Convert.** The scan needs C = A / B′ mod B, so that C(x_k) = w_k at every root. In
   characteristic 2, B = E² + zO² and B′ = O²; the kit runs a **half-degree** Euclid on (O, E), 17
   steps of degree-1 quotients, acting on the two halves of A, then a triangular map of 147 products
   (source: kit `exp/convert/convert.py`, header "Reversible fixed-generic-chart half-degree CONVERT",
   read by me).
5. **Scan.** Per position: B(x_j) and one masked bit of C(x_j) arrive by CX only; a 12-bit zero test
   and a CCZ: **11 Toffolis**. 4,025 positions after the mask projection.
6. Then unconvert, unsynthesis, unextract, and the final map.

Kernel prices in this line (source: kit files; ours where marked):

| Kernel | Toffolis | Note |
|---|---:|---|
| K multiply (12 × 12 bits) | 42 | bilinear rank, GF(4) interpolation; no scratch |
| L multiply (24 × 24) | 99 | 11 evaluations over GF(16) × rank 9 |
| K × L (12 × 24) | 84 | two K products (kit). Tony Li's 70-term "D16" block is **not** a K × L product, as public.md §5.5 read it: its 24 outputs pair word 0 with words 1 and 2 and word 1 with words 0 and 2 of three 12-bit inputs, and all 70 of its products mix the three words (measured by me from his `d16/inputs_70.tsv` and `outputs_70.tsv`). It is a fused kernel: with its 84-term companion it does in 154 what the parent did in 168 |
| K inverse | 58 | 15 + 18 + 25, measured in `2c043a9afc55` (public.md §5.5); 66 in Gu et al. |
| L inverse | 172 to 192 forward, 209 to 222 reverse | norm 42 + K inverse + products |
| L division | 315 to 375 | 36 to 49 private qubits |
| zero test of n bits | n − 1 | |
| chain step, two products fused | 182 to 192 | against 2 × 99; found by flip-graph search (ThemBones' notebook) |

### 1.2 Toffolis by phase

public.md §5.1 cut the untagged netlist at its seams; my profile reproduces its total (316,111.8).

| Phase | Toffolis a shot | Share | Model count at list prices (computed) |
|---|---:|---:|---|
| entry block and prefix (B, D) | 3,398 | 1.1% | first-node work and the hoisted prefix |
| extract (E) | 51,108 | 16.2% | 595 pairs × 99 = 58,905, plus 35 divisions: the netlist is **below** list price (fused chain kernels, hoisted prefix) |
| synthesis (F) | 33,094 | 10.5% | 663 × 42 = 27,846: the netlist pays 5,248 more (a 4,621 head and 1,173 in the bank, public.md §5.6) |
| convert (G) | 39,177 | 12.4% | 17 Euclid steps over about 35 live words, 147-product map, about 48 pivot inverses |
| **forward** | **126,776** | **40.1%** | |
| **scan (I)** | **44,188** | **14.0%** | 4,025 × 11 = 44,275 written; 7.96 positions a shot skipped by the classical gauge |
| unconvert (K) | 42,307 | 13.4% | |
| unsynthesis (L) | 39,997 | 12.7% | 27,846 + 35 head recoveries |
| unextract (M) | 58,540 | 18.5% | |
| prefix and exit (N, O) | 4,305 | 1.4% | |
| **reverse** | **145,149** | **45.9%** | forward + 18,373 |
| total | 316,112 | | |

Per iteration: synthesis is a triangle, 42·k Toffolis at step k (650 products, public.md §5.6);
extract is the pair triangle; convert ends in six growing iterations of 1,506 to 3,210. Per position:
10 CCX + 1 CCZ.

Census by kernel. Nobody has one for the frontier netlist. For Matt Liston's 889-qubit file, whose
generator is public, any-context bracketed every generator call (run 51): 281,562 of its 333,740
Toffolis are products from one emitter: **3,430 products of K at 42 (144k), 486 products of L at 99
(48k), 380 fused two-product blocks at 166 (63k)**, others; scan 44,286; everything else 7,892. "So the
count is the number of bilinear multiplications of an algebraic program." My own estimate for the
frontier, from its stage totals before I read that: about 3,200 K-products and about 930 L-products
or their fused equivalents. So **one Toffoli off the K multiplier is 3,000 to 3,400 Toffolis (1.0%),
one off the L multiplier 500 to 900 (0.2% to 0.3%)**. Brief 1 measures the frontier's own counts (its
milestone M3). The same log says where the frontier's lead over that file comes from: "a re-emitted
conversion (474 / 406 field products against 724 / 722) and a synthesis with one inversion per node".

### 1.3 Why the reverse costs 18,373 more than the forward

The premium is +8.3k in extract, +6.9k in synthesis, +3.1k in convert (public.md §5.1). The cause is
structural, not sloppy (sources, each read by me: the kit's `decode.py` line 49, "The forward
synthesis multiplies; only its undo divides"; Day's report on "quotient recovery", a 348-Toffoli
kernel; hengck23's hand-off, "Unextract being ~2× extract is not a bug"):

- Going forward, a consumed value is **erased by measurement for free and its phase correction is
  deferred**: the head h_i is measured away (HMR) after its product. Coming back, the head must exist
  again as a value so that the deferred Z corrections can be applied to it and the product undone. It
  is recovered as N(α_i)/B(α_i): one L-division, 315 to 414 Toffolis, 35 times.
- In projective extract the chain's scale was measured away the same way; the reverse rebuilds it
  ("two value chains", 777 a round in hengck23's file; ThemBones carry a 24-bit scale across the scan
  instead).
- An in-place inversion X-measures its old input; the reverse repays that phase (192 forward, 222
  reverse in Day's file).

**Measured on the netlist** (mine): the bits of the two measurements where every traced failure
"starts" are used exactly once each, 49.6 million instructions later, in the exit block:

    build/clang-release/gen_dqi_dump data/public/dqi/3fb3bafb43fe.kmb 82294459 60000000 | grep -E 'b(55996|55675)\b'
    82294459   HMR q830 b55996        131867280  Z q146 if b55996
    82294869   HMR q870 b55675        131867295  Z q709 if b55675

So block B measures values away and the exit block repays them: a deferred correction across the
whole decoder. This also explains public.md's puzzle (next section).

### 1.4 Q: the 840 plus what

- 840 syndrome qubits and 60 work qubits. All 900 are live at the peak (measured, profile).
- The work qubits are not scratch that comes and goes: each is live for 67% to 94% of the quantum part
  of the circuit (computed from `runs/dqi/public/3fb3bafb43fe/phases/qubits.tsv`).
- Live qubits at window ends, by phase (min / median / max; computed from `phases/win.tsv`):
  extract 840 / 865 / 900, synthesis 840 / 877 / 898, convert 840 / 852 / 900, **scan 890 / 890 / 900**,
  unconvert 840 / 875 / 900, unsynthesis 842 / 866 / 899, unextract 840 / 876 / 900. Every pass touches
  900; the scan sits at 890 between positions (50 carried qubits) and its AND ladder takes the last 10.
- Toffolis by live qubits just before the gate (computed from `phases/tof.tsv`): 10.3% run with all 900
  live, 12.8% with 899 or more, 20.0% with 895 or more, 30.3% with 890 or more, 44.1% with 880 or
  more; 8.3% run with exactly 840 (products accumulated straight into the bank).
- What the carried 50 are: the sources name, for the 901-qubit parent, a 24-bit chain scale "idle
  between the two trips", a 12-bit word, a pole flag, nine gap flags and a 12-bit history word. Not
  verified on the netlist.
- Public evidence on going narrower (source: Konrad's notebook): at five peak cuts the 900 wires have
  affine rank 901 of 901 with the constant, so no fixed linear compression removes a wire there.
  hengck23's exhaustive pebbling: 48 private qubits is optimal for his operation set (889).

### 1.5 The failure rate and its price

- Rate: 0.89 ± 0.13 failed shots per 102,400-shot draw on our verifiers, 0.71 and 0.54 in the two
  public samples, 0.69 pooled (public.md §1). any-context counted 0.82 over 50 official draws (0 failed
  shots 23 times, 1 15 times, 2 11 times, 4 once; log line 207). Expected price: +0.30% to +0.39% (computed,
  `floors.py`).
- **What fails** (source: Konrad's notebook, his own analysis of this decoder, read by me): every
  tested input of weight 1 to 17 fails (51 of 51; 0.079 such shots a draw), and above that the
  failures are **zero divisors**: "a forced zero divisor in one GF(2²⁴) block caused 8/8 failures ...
  the zero multiplier and the following reset can erase operand data"; 10 of his 11 recorded failures
  hit zero-related paths. An L-value is zero with probability 2⁻²⁴. any-context found the same in the
  890-qubit line on its own: "a deterministic function of the input ... zero 24-bit unit in an active
  Thiele slot", a full fix priced at about 590 Toffolis of break-even against at least 828 for
  detection alone (run 20).
- **Price of one unguarded divisor** (computed): 2⁻²⁴ × 102,400 = 0.0061 failed shots a draw =
  0.0028% of cost = **8.9 Toffolis**. A guard pays only below that; a 12-bit zero test and its undo is
  22. Konrad priced 76 norm guards at 1,672 Toffolis against a break-even of 1,452 and a real bypass at
  5,320 to 10,640. Our measured rate implies about 100 to 135 such sites ((0.69 to 0.89 − 0.08) / 0.0061).
- So the field's choice is rational: at this exchange rate **an exact decoder of this architecture
  costs more than the failures it removes**, by a factor of 2.5 or more. Exactness is a safety option
  (a draw with two failed shots costs 0.85%, three 1.2%), not a score gain. That is a decision for
  Jake (section 5).
- **public.md's open question, answered in part.** It found that all four traced failures "start" at
  one of two HMRs in the entry block B. Those are the deferred measurements of section 1.3: the
  tracer reports the first measurement whose correction turns out wrong, and when the decoder goes
  wrong anywhere in between, the value those Z gates meet at the exit is not the value that was
  measured. Block B is where the failure becomes visible, not where it happens.
- **Where it happens: tried tonight, not located.** `gen/dqi/seams.cc` (ours) prints every qubit just
  before chosen instructions for one input. I took 48 seams where only the bank is live (the window
  ends with 840 live qubits in `phases/win.tsv`), two inputs of my own that pass (weights 31 and 33)
  and the four failing inputs (`gen_dqi_seams data/public/dqi/3fb3bafb43fe.kmb <input.json>
  <k1,k2,...>`, 7 s a run; `runs/dqi/headroom/seams/`). What it shows:
  - On the passing inputs the final state has exactly the input's set bits (431 of 431, 412 of 412).
    On each failing input the final bank is wrong **as a whole**: it differs from the state at the
    start of the decoder in 406 to 435 of 900 qubits, against 116 to 124 for a passing input at the
    same two points. A failure is not a few bad bits at the end; a wrong value entered a pass and
    went through every linear map after it.
  - **Ruled out: locating the stage by comparing forward and return states bit by bit at these
    seams.** Even on the passing inputs no return seam reproduces a forward seam: the nearest pair
    (117,540,000 against 91,000,000) differs in 79 to 80 qubits and every other pair in about 420,
    as unrelated states do. The return trip does not pass through the forward trip's states in the
    same layout at window boundaries (the netlist moves words by free swaps, and a 10,000-instruction
    window end is not an exact mirror point).
  - One failing input (salt `acf9018f`) has a qubit whose value depends on the measurement outcomes
    at 91,120,000, inside the forward extract; no passing input has one there. One data point, not a
    finding.
  What it takes: the exact mirror instructions of each stage, or a map of which qubit holds which
  word at each seam. Both come out of brief 1's region map (its M3); kit request 2 is the general
  tool.
- A wrong decode that still restores S is caught only when its phase differs, with probability 1/2
  (verifier: `phase_err = (phase_flipped ^ phases) & ~val_err`). The public failures are value errors
  (caught always). A decoder whose round trip is exact on every input would pay half per wrong decode.

## 2. The floors

Each floor says what it assumes. "Any circuit" floors are nearly empty here; the floors that bind are
family floors, and section 3 is about leaving the family.

| # | Quantity | Floor | Status | Assumes |
|---|---|---|---|---|
| 1 | R | 1.191260 | **proved** | the verifier's formula with zero failed shots of 102,400 (computed) |
| 2 | Q | 840 | **proved** | the contract: S0..S69 are 840 distinct qubits |
| 3 | Q | 850 | argued | any design whose scan tests a 12-bit word with a 10-qubit AND ladder while the bank is full. The bank is full at the scan: (B, C) is 70 words for weight 35 |
| 4 | Q | 889 | **family**, source | the projective chain with 24-bit normalisations: 48 private qubits optimal by hengck23's exhaustive pebbling. Not checked by us |
| 5 | T, any circuit | degree − 2 | **proved**, useless | multiplicative complexity is at least the algebraic degree − 1 (Schnorr), and a CCZ can end the chain. For one scan position, as a function of the bits of (B, C), the degree is 13: 11 Toffolis. The degree of the whole phase in the 840 syndrome bits was not computed; it cannot exceed 840 |
| 6 | T, any circuit | 28 | argued, useless | counting: 2^48,300 distinct phase functions as the record varies (4,025 masks of 12 bits), against at most 2^(2nT + T²) circuits of T ANDs on n ≈ 864 inputs when the classical record may choose the circuit; 2nT + T² ≥ 48,300 gives T ≥ 28. No argument I know gives more for an arbitrary circuit |
| 7 | scan | 4,025 × 11 = 44,275 | argued | a Chien scan: one 13-input AND per position (11 each, proved by the degree bound), no sharing between positions. The 12-bit forms B(x_j) of any 35 positions are linearly independent (Vandermonde on the 35 free words of B), so no two positions share a sub-AND. 70 positions leave by the 840 free linear phases. The kit's model lists three more free quadratic phase terms (three more syndromes, CZ only): 4,022, worth 33 Toffolis |
| 8 | K multiply | ~~31~~ **34** | **proved** for products of forms | a T-product algorithm gives a binary [T, 12, ≥ 12] code; Griesmer gives 31 (computed, `floors.py`), and Grassl's tables (codetables.de, read Dec 3 by `dqi2`) have no [33, 12, 12] code, so 34. Holds for bilinear and for mixed ("quadratic") products: each product adds rank ≤ 2 to a form of rank 24. Best known 42 |
| 9 | L multiply | ~~66~~ **72** | **proved**, same argument | [T, 24, ≥ 24]: Griesmer 66; codetables.de has d ≤ 23 at [71, 24], so 72 (`dqi2`, Dec 3). Best known 99 |
| 10 | K × L | 54 bilinear, 43 mixed | **proved** | bilinear: for a fixed nonzero K-operand the map has rank 24, so the code on that operand is [T, 12, ≥ 24]: 54. With mixed products only the output-side code [T, 24, ≥ 12] remains: 43. Best known 84 |
| 11 | key equation, in place | two triangles each way: 595 L-products and 663 K-products | **argued, family** | section 2.1 |
| 12 | reverse premium | 35 head recoveries, at least an L-inverse and an L-product each: 9.5k | argued, family | heads erased by measurement going forward (section 1.3) |

Checked against research.md §2: its R, weight law, exchange rates and both Griesmer bounds are
reproduced by `floors.py`. Its "66 to compute" for the K inverse is 58 in the measured files. Its
"key equation, BM: about 2,500 products forward, 1,260 reverse" is right for Gu et al.'s
out-of-place decoder (2,688 forward by a reader agent's count from their source) and does not carry
over: see family B1 in section 3.

### 2.1 Why two triangles (floor 11), and what it would take to break it

The state is 70 words throughout: the syndromes, then heads plus not-yet-processed node values, then
(A, B), then (C, B). Every stage is a chain of in-place steps, and each step multiplies a growing or
shrinking list of words by one new quantity. That gives n²/2-type sums with n = 35:

- extract: head i meets every later node: 595 products of L;
- synthesis: head i meets a polynomial of i + 1 words: 663 products of K.

Every classical algorithm with fewer products does one of two things, and I priced both:

1. **Keeps more than 70 words.** Berlekamp–Massey reads raw syndromes for its discrepancies, so the
   syndromes must stay while the two polynomials grow: 70 + r/2 words at round r, 105 at the end
   (computed), Q ≥ 1,260 + workspace, a factor 2.0 on Q² for a pass that is not even cheaper (104k
   of products at 42 against 87k). Left-looking extract with stored convergents has no extract
   triangle at all (two L-products per node instead of a chain) but holds four polynomials where two
   fit: 70 + 2m words after m heads.
2. **Works in blocks** (half-GCD, blocked continued fractions). A block of m heads acts on a later
   node through a 2 × 2 polynomial matrix. Its entries are free to evaluate at the node (linear), so
   the block costs 4 products per node instead of m. But the matrix is 4m words and the heads it
   comes from are 2m: the second column is redundant information that is expensive to regenerate
   (a modular inverse). Holding it costs 2m words = 16,800·m Toffolis of Q; it saves at most
   198·(m − 4)·(35 − m) Toffolis over both directions (computed: 99 a product, two directions). The
   best ratio is at m = 11 or 12: 33k to 36k saved for 185k to 202k paid. **Dead by a factor of
   5.5**, and by more for every other m (m = 19 saves the most, 47.5k, for 319k).
   The public's "hoisted prefix" (the first five heads, held as four words in existing workspace) is
   the one corner where it pays, and it is in the frontier.

I also checked the tempting shortcut that A is cheap once B is known (A = V·B mod P is one polynomial
product, and half the node values can be read back as A(α)/B(α) with 17 divisions and no triangle).
It moves the work without removing it: what remains is a 36-unknown Löwner system whose elimination
is again 18 steps over 35 nodes, 630 L-products (computed by hand; not run).

Independent count (any-context, run 32): the deployed key equation and synthesis of the 890-qubit line
are "2,262 GF12-mult equivalents, 15-20 % below best textbook and the only one fitting 50 ancillas ->
no 10 % lever". My model count is 595 × 99/42 + 663 = 2,066. On a half-GCD convert (run 9):
"half-gcd does not fit under 890. Closed."

**What would break the floor:** a way to hold a block's second column in o(m) words, or an in-place
step that is not a shear. I do not have one. This is the place a breakthrough would be, and it is
priced as family B2 below at a low chance.

### 2.2 The cost floors that follow

| Scenario | Q | T | Cost | Ratio | Status |
|---|---:|---:|---:|---:|---|
| public best, clean draw | 900 | 316,112 | 305.0e9 | 80.1 | rung 3 |
| best public stage of each kind, if they composed (public.md §6: extract 54,506, synthesis 27,846, convert 39,177, scan 44,188, unconvert 42,307, unsynthesis 37,058, unextract 61,286) | 900 | 306,368 | 295.6e9 | 82.7 | computed; the stages come from three different lines and do not plug together as they are |
| the same at the narrowest public width that is competitive | 889 | 306,368 | 288.4e9 | 84.7 | computed; nobody has both at once |
| this architecture with the two multipliers at their proved lower bounds (31 and 66), nothing else changed | 900 | about 250,000 | 241e9 | 101 | conjectural envelope: nobody knows such multipliers |

Rows two and three bound what polish inside the family can reach: 3% at this width, 6% if the
narrowest width cost nothing, which it does not. The last row is why the arithmetic would be the
lever if anyone could move it: the gap between known and proved multiplier costs is worth more than
everything else together. Section 3.2 says how much of that search is already done.

## 3. The algorithm families

Prices: cost on a clean draw = 1.191260 · Q² · T; "expected" multiplies by 1.0030 for 0.69 failed
shots a draw, the pooled public rate, which any decoder of this architecture inherits unless it pays
for guards (section 1.5). Public best: 305.02e9 clean (80.12×), about 306.0e9 expected (79.9×).
Sensitivities used below (section 1.2): one Toffoli off the K multiplier ≈ 3,000 to 3,400, one off the
L multiplier ≈ 500 to 900, one qubit = 702, one word = 8,400. Session-days are days of one Phase 2 session.

### 3.1 The table

| Id | Family | Starts from | Predicted Q, T | Predicted cost (clean), ratio, gain over 80.12 | Chance | Effort | Verdict |
|---|---|---|---|---|---:|---:|---|
| **P** | `exact900`: the public best rebuilt as our generator, its kernels and failures counted, stages transplanted and descended | Tony Li and Konrad, Apache-2.0 (`credits/dqi/4b5721411adc.md`, `3fb3bafb43fe.md`); Rithvik Redrouthu's and ThemBones' generators, Apache-2.0, for transplants | 900; 306k to 316k | 295.6e9 to 305.0e9; 80.1 to 82.7; 0 to +3.2% | parity 0.9; ≥ 1% 0.4 | 2 days to parity, then 2 weeks | **brief 1** |
| **K** | `kernels`: the arithmetic under 86% of the Toffolis, by solver: the kernel questions any-context left open (a 39-term K multiplier through GF(4), mixed-product algorithms outside the towers, a 96-term L multiplier, circuits where ANDs feed ANDs) | our own search; the public formulas (Tony Li's tables, the kit's `field.py`, Apache-2.0) as seeds and as the bar; any-context's log as the list of what is closed | 900; 304k to 316k | 293.3e9 to 305.0e9; 80.1 to 83.3; 0 to +4% | ≥ 1% 0.15; ≥ 3% 0.04 | 4 days, then stop or go on | **brief 2** (a probe with a kill date) |
| G | `readable`: an instruction-level port of Matt Liston's 889-qubit generator (the public line with readable source), then the frontier's conversion re-derived on it | Matt Liston, Apache-2.0 (`credits/dqi/3c03fa53dd86.md`, `src-mliston-generators.md`); Rithvik Redrouthu's stages, Apache-2.0 | 889; 319k to 333k | 300.6e9 to 313.7e9; 77.9 to 81.3; −2.8% to +1.5% | parity with its base 0.8; past the frontier 0.2 | 3 to 4 weeks | brief 1's fallback; a full second lane only if Jake wants one on DQI for the whole phase |
| R | `return`: the 18.4k reverse premium | inside P's generator | 900; 308k to 314k | 297e9 to 303e9; 80.6 to 82.2; +0.6% to +2.6% | 0.3 | 1.5 weeks | third |
| C | `convert`: the half-size Euclid, 81.5k both ways | inside P's generator; kit `exp/convert/` (Apache-2.0) as the readable version | 900; 308k to 316k | 297e9 to 305e9; 80.1 to 82.2; 0 to +2.6% | 0.2 | 2 weeks | fifth |
| N | `narrow`: Q against T by allocation search | inside P's generator | 892 to 896; ≈ 316k | 299.6e9 to 302.3e9; 80.8 to 81.6; +0.9% to +1.8% | 0.2 | 1 week | fourth |
| E | `exact`: guards on every divisor, an exact round trip | inside P's generator | 900; +1.7k to +10k | 306.6e9 to 314.7e9; 77.7 to 79.7 clean, and that is also its expected ratio | 0.8 | 1 week | a safety variant, not a score gain (for Jake) |
| B1 | in-place Berlekamp–Massey over K (research.md §3.7) | Gu et al., Apache-2.0 | ≥ 1,290; ≈ 330k | ≥ 6.5e11; ≤ 37; −53% | | | not worth a session |
| B2 | blocked or half-GCD key equation in place | from scratch | 900; 251k to 271k **if** a block's second column fits in o(m) words | 242e9 to 261e9; 93 to 101; +17% to +26% | ≤ 0.05 | 2 weeks | a three-day probe if a lane is free; otherwise no |
| B3 | other node fields: nodes in K; quartic nodes in GF(2⁴⁸) | from scratch | K nodes: 900, extract 101k for 59k each way. Quartic: ≈ 948, −18k | K nodes: +84k, −21%. Quartic: −5.7% T for +11% Q²: −4% | | | not worth a session |
| B4 | left-looking extract with stored convergents (no extract triangle) | from scratch | 840 + 12·(70 + 2m) words: ≥ 1,700 | ≥ 3.6× | | | not worth a session |
| S1 | scan with a bilinear pairing, no modular product (Gu et al.; ThemBones' "design W") | Gu et al., Apache-2.0 | 900; +48k scan, −30k convert at best | +18k: −5% | | | not worth a session |
| S2 | scan with a division per position ("design R"; Day's and hengck23's attempts) | | 900; 68 to 89 a position | +230k: −42% | | | not worth a session |
| W | two-bank decoders | public files `05453a3aec72`, `76a31222b2a5` | 1,797 to 1,818 | 10× (public.md §6) | | | not worth a session |
| X | the classical selector | Konrad, Apache-2.0 | | 87.5 Toffolis a shot in all; 3 a shot from the last rewrite | | | finished |

### 3.2 The families worth a session

**P. `exact900`.**
*Idea.* Hold the public best as our own generator from the first week, then descend into it. The
netlist is 132M instructions with no marks, permuted qubits and an optimizer nobody published, so
"our generator" starts as an exact replay (the licensed bytes re-emitted through kickmix's builder,
SHA-256 equal) and becomes ours region by region: cut into phases (public.md §5.1), then into kernel
instances (recognize every 42-, 99-, 70/84-term product, inverse and division by its shape), then
replace an instance class with our own instruction-level code and let the ladder judge.
*Arithmetic.* Parity: 305.02e9 clean. Transplants, if the stages can be made to fit (three public
lines, three interfaces): synthesis 33,094 → 27,846 (Rithvik's, exactly 663 × 42), unsynthesis 39,997
→ 37,058, unextract 62,845 → 61,286: −9,744, T 306,368, 295.6e9, 82.7×. I put the likely outcome at
−3k to −5k.
*First experiment.* `gen_dqi_replay emit` reproduces `3fb3bafb43fe` with the same SHA-256, and
`./ev run dqi ... --rung 3 -p 3.0502e11` gives 305.0e9 to 306.5e9 by draw. Then the census: K-products,
L-products, divisions and inverses counted on the netlist. It should show about 3,200, 930 and 100;
if the product mass is under 70% of the passes, the kernel family's sensitivities fall with it.
*Risks.* The recognizer covers too little of the netlist (then family G: port Matt Liston's readable
889-qubit generator and re-derive the frontier's conversion on it, a different and longer job; the one
public estimate for reading this netlist is "blob decode 1-2 weeks", any-context). A transplant changes which inputs
fail: every variant needs 20 draws' worth of shots, not one. A wrong turn costs a 130M-instruction
rebuild and a 3-minute verify, so changes are made per kernel class and checked on a short circuit
first.

**K. `kernels`.**
*Idea.* The passes are field products at prices 42 (K), 99 (L) and 166 to 192 (the fused chain step).
The proved floors are far below (31 and 66), and kickmix prices a product of two forms that mix both
operands like any other, a wider model than the bilinear one the textbook constructions live in. Tony
Li's 70-term block is such an algorithm (section 1.1). So the search space is larger than the one
the constructions cover.
*What is already closed in public* (any-context's log; their results, read by me, not re-run except
where marked):

| Question | Their result | Run |
|---|---|---|
| K at 41 by flip-graph walks from the 42 | nothing after 608M flips, then 1.85e12 on GPU ("114k distinct 42 states") | 1, 38 |
| L below 99 | "rank 99 is tight for the genus-0 and GF(16)-tower constructions; 5.8e11 flips found nothing" | 4 |
| mixed products on small fields | "quadratic complexity GF(8) = 6, GF(16) = 9 (code + orbit SAT)"; GF(64) needs 15 ("no [14,6,6] code") | 35, 40 |
| so every tower route for K | at least 42: GF(8)⁴, GF(16)³, GF(64)² | 35 |
| one element times two (the shared-operand product) | no discount: rank exactly 6 over GF(4), 12 over GF(8) (11 is UNSAT) | 6, 7 |
| the fused two-product blocks (186 and 173 in the 890 line) | 3.2e10 flips, then closed by structure | 2, 3, 4, 7 |
| the GF(64) inverse, the inverse sub-blocks, the scalar chains | each proved optimal in the quadratic model or within 1 | 10, 30, 40 |

*Measured tonight, ours* (`docs/dqi/tools/quad_rank.py`, a SAT encoding of "T products of two linear
forms span the outputs"; python-sat in a scratch environment). It agrees with their small cases:

| Target | Bilinear | Mixed products | Run |
|---|---|---|---|
| GF(4) multiply | 3 (2 is UNSAT) | 3 (2 is UNSAT) | under 0.1 s |
| GF(8) multiply | 6 (5 is UNSAT, 0.7 s) | 5 is UNSAT (1.6 s) | |
| one GF(4) element times two | 6 (5 is UNSAT) | 5 is UNSAT (6.6 s) | Konrad reports 5 "with compensating garbage" for this atom |
| GF(16) multiply | 9 is SAT (0.1 s); 8 did not finish | 8 did not finish | 18 minutes on one thread each through `./q`, then stopped to free the queue: the plain encoding needs symmetry breaking at this size. any-context reports 9 proved |

*What is still open* (their own list, runs 35 to 40, and mine):
(a) **K at 39**: K as GF(4)⁶ with 13 products over GF(4) instead of 14 ("bounds 12 ≤ μ_4(6) ≤ 14 known
to us"); 13 × 3 = 39 would be −9k to −10k, +3%. Their GPU walks stayed at 42. **Closed (dqi2, Dec 3):
μ_4(6) = 14 by an exhaustive search over frames (`docs/dqi/lane-dqi2.md`); 13 and 12 do not exist.** (b) Mixed-product
algorithms for K that follow no tower, anywhere from 31 to 41; their heuristic was "weak at n ≥ 6".
(c) L at 96 through GF(8)⁸ with 16 products over GF(8). (d) Circuits in which an AND feeds another
AND, for the fused blocks: nobody has a tool. (e) Three 2026 papers on exactly this that neither they
nor I have read: arXiv 2603.07280 (automated lower bounds for bilinear complexity over finite
fields), 2605.12295 (symmetric tensor decompositions over finite fields), and Lalani's 2026 tensor
rank manuscript (found by a web search tonight; titles only).
*Arithmetic.* K at 41: −3.0k to −3.4k (1.0%). K at 39: −9k to −10k (3%). L at 96: −1.5k to −2.8k.
*First experiment.* Day 2 of the brief: read the three papers for a bound or a table that settles
(a) or (c); then (a) as a SAT or exact-cover instance over GF(4) with the symmetry of the field
divided out. A 13-product algorithm, or a proof that there is none in the bilinear model, is the
number it should show.
*Risks.* The likely outcome is nothing: a team with the same tools spent weeks here. That is why
this is a probe with a day-4 kill and not a lane. A kernel that needs more scratch moves Q. Every
kernel must be proved on all inputs: by comparing forms, exactly.

**G. `readable`.** Matt Liston's 889-qubit decoder is the one competitive design whose generator is
public and has been rebuilt by two outside parties (byte for byte by the catalogue's curator;
any-context reproduces its cost). It costs 313.7e9 (77.9×, 2.8% behind) and failed no shot in our 7 draws. any-context
has built on it since Dec 2: "own generator = mliston + border grid, 889 Q, 3.13442e11 ... Tie needs
−8,940 more. Kernel-level items left: about 1.7k at most. The rest needs a structural change
(synthesis with one inversion per node; converter with fewer products; end node) for which no public
source exists." That is the same wall from the other side: the frontier's lead is a conversion with
474 and 406 field products against 724 and 722, at 11 more qubits. If that conversion can be
re-derived at 889 qubits the result is 1.19126 × 889² × 319.3k = 300.6e9, 81.3×, +1.5%; if it needs
the 11 qubits it is the frontier again. Three to four weeks for an instruction-level port. It is
brief 1's fallback if the netlist cannot be read.

**R. `return`.** The premium is 35 head recoveries and the scale chains (section 1.3). Ideas with a
price: recover the head by a K-division instead of an L-division where one coordinate is known from a
leading coefficient (about −130 a head, −4.5k); repay under the measured bit so that a correction of
degree 3 runs on half the shots (research.md §4.3; the netlist already skips 2,850 a shot this way);
ThemBones' carried scale applied to the head chain. −2k to −8k. It needs P's generator, so it is a
later milestone of brief 1, not a lane.

**C. `convert`.** 17 Euclid steps over about 35 words each way, plus the 147-product map. The step
count is the family's (the degree is already halved). What might move: fusing the pivot scalings (one
pivot times many words is the shared-operand shape), and the return trip on (O, E) that restores B.
No number I can defend beyond "0 to −8k"; it also needs P's generator.

**N. `narrow`.** 10.3% of the Toffolis run at 900 live qubits and 20% at 895 or more, so cutting five
qubits means re-allocating a fifth of the circuit; Konrad found no linear slack at the peaks. An ILP
over keep-or-recompute choices can only be run on a generator whose values we know, so it follows P.
Each qubit is 0.22%.

**E. `exact`.** Section 1.5: a guard pays below 8.9 Toffolis a site and costs 22. An exact variant is
worth building once, cheaply, for the safety pick, and its failure rate is then a measured zero in 20
draws rather than 0.7 a draw. A cheaper half-step: make the round trip exact on every input (no reset
of a qubit that can be nonzero, no deferred correction that can meet a different value), so that a
wrong decode restores S and is caught only half the time.

### 3.3 The families that leave the architecture, and why each one is closed

- **B1, in-place Berlekamp–Massey.** research.md §3.7 priced it at 260k to 300k "if it fits in
  place". It does not: the discrepancy reads raw syndromes, so they stay while the polynomials grow,
  105 words at the last round (section 2.1). Gu et al.'s reverse is 0.61 of their forward only because
  the discrepancy is computed into a fresh register beside an intact syndrome bank (a reader agent's
  breakdown of their source: forward 141,071 = 55,692 discrepancy + 54,306 update + 15,876 swaps +
  rest; reverse 86,176 with the discrepancy erased by measurement). With the bank consumed there is
  nothing to compute it from.
- **B2, blocks.** Section 2.1: dead by a factor of 5.5 on storage unless the second column of a block
  can be held in far fewer than 2m words. Public attempts agree: any-context's 3-node blocks need a
  second-order jet, 5 registers, +24 qubits (run 34); their half-GCD convert "does not fit under
  890"; Day's blocked fractions never closed. If Jake adds a lane, three days on exactly that
  question is the one bet here with a payoff above 10%. Its first experiment is a word-level model
  (an extension of `cf_model.py`) that must show a full decode in ≤ 75 words with under 900 L-product
  equivalents a direction; anything else kills it.
- **B3, other nodes.** Nodes in K make 70 one-word heads: 2,415 pairs at 42 = 101k against 595 at 99 =
  59k, and all 4,095 nonzero points are error positions, so poles appear in 41% of shots even when the
  70 mask-free positions are used as nodes (computed: 1 − (1 − 70/4095)^31). Quartic nodes halve the
  chain steps per node (my count: about −9k a direction with a kernel of the 99 kind for 2 × 4 words)
  but double the 48-qubit chain workspace: +48 qubits is +11% on Q². any-context's cubic nodes: 88k of
  products against 51.6k and abnormal on 0.555% of shots (source).
- **B4, stored convergents.** Two L-products per node instead of a chain, and no extract triangle, but
  four polynomials where two fit: 70 + 2m words.
- **S1, S2, the scan.** 11 a position is the degree bound for one position. Gu et al.'s 23 a position
  removes the modular product but adds 12 × 4,025 = 48k; a division a position is 68 to 89.
  any-context closed the scan the same way (run 20: "point floor 4095 − 70 ... per-point floor 11
  (degree 13), no cross-point sharing (disjoint form spaces), quantum flags cannot skip gates").
- **W, two banks.** Q² (public.md §6).

### 3.4 research.md's leads against what was found tonight

| research.md lead | Its estimate | Found | Verdict |
|---|---|---|---|
| §3.1 a reverse cheaper than the forward | −13% | the reverse is the forward plus the recovery of what the forward erased for free (section 1.3). Gu's 0.61 needs an intact syndrome bank | closed as stated; the premium itself (5.8%) is family R |
| §3.2 Λ′ = O², the half-degree inverse | −6% to −19% "if not already in the frontier" | it is in the public line: the kit's convert is the half-degree Euclid on (O, E) | already spent |
| §3.3 one Toffoli per rank-one term | 0 to 5% | public practice; the frontier goes further with mixed products in fused kernels | the starting point of family K |
| §3.4 lower-rank multipliers | −2% to −7%, speculative | bounds confirmed (31, 66); mixed products do not beat bilinear rank on GF(4), GF(8) or the GF(4) pair (SAT, tonight), nor on GF(16) and GF(64) (any-context); 1.85e12 and 5.8e11 flips found nothing below 42 and 99 | nearly closed; what is left is family K, a probe |
| §3.5 the Q against T trade and the failure budget | 1% to 3% | the failure budget is priced per site: 8.9 Toffolis; the public is at the rational point | mined |
| §3.6 syndrome-linear erasure through the mask | unknown | the only syndrome-linear registers in this architecture are the raw node values, and those must be restored anyway. The public's deferred corrections are the general form of the idea | nothing to take |
| §3.7 in-place BM | 260k to 300k | 105 words | closed (B1) |
| "the GF(2²⁴) detour" (§4.4) | unexplored | the extension is not a detour: a product of L at 99 does the work of four pair-steps over K at 168 | closed (B3) |
| outlook 10% to 30% (PLAN.md §5) | | 0% to 4% | corrected |

## 4. The ranking

Expected gain per week = chance × gain / effort, gain over the expected public best.

| Rank | Family | Chance × gain | Effort | Per week | Why this place |
|---:|---|---|---|---|---|
| 1 | P `exact900` | 0.9 × parity, then 0.4 × 1.5% | 2 days, then 2 weeks | the base, then ≈ 0.3% | Without it we have no DQI circuit at all (the reference is 80× worse); with it we hold the frontier, and R, C, N and E are its later milestones |
| 2 | K `kernels`, as a probe | 0.15 × 2% + 0.04 × 3% | 4 days | ≈ 0.5% | The only lever that touches most of the circuit at once and the only one that could give more than 3%. Short, decisive, independent of P. The odds are low because the search is largely done in public |
| 3 | R `return` | 0.3 × 1.5% | 1.5 weeks | ≈ 0.3% | needs P |
| 4 | N `narrow` | 0.2 × 1.3% | 1 week | ≈ 0.25% | needs P |
| 5 | C `convert` | 0.2 × 1.3% | 2 weeks | ≈ 0.13% | needs P |
| 6 | G `readable` | 0.2 × 1.5% | 3 to 4 weeks | ≈ 0.1% | the insurance if P's netlist cannot be read; a team with our tools is already on it |
| 7 | B2 blocks | ≤ 0.05 × 20% | 2 weeks | ≤ 0.5%, most likely 0 | my own count says dead, and so does any-context's; a three-day probe at most |
| | E `exact` | negative in expectation | 1 week | | built once for the safety pick if Jake wants it |

**P and K go first**: P for the whole phase, K for four days.

**This ranking is polish plus arithmetic, and PLAN.md §2 asks for a reason.** The reason is sections
2.1 and 3.3: I looked for the structural redesign and priced seven. Each one that removes a triangle
of products pays for it in stored words, and a word is 8,400 Toffolis; the public best is already
at the product counts of its own architecture on the forward pass (extract plus synthesis: 87.6k
measured against 86.8k for 595 × 99 + 663 × 42, a count that leaves out the 35 divisions). The 80×
this task has gained since October came from exactly such redesigns, and the field (4,103 teams, six
weeks, many of them agent-driven) has moved 0.006% in the twelve days since the last one. One of
those teams published its log: 51 runs of solver work on these same circuits, ending on Dec 2 with
"the rest needs a structural change ... for which no public source exists". I reach the same wall
from first principles. The one place I can see where a redesign could still hide is B2's storage
question, and I give it one chance in twenty.

**What this means for the lanes.** DQI can hold 80× with little effort and add 0% to 4% with a lot.
A 3% gain here is worth 1% of the total score. One session on DQI for the phase is right; the second
is better spent on a task with more room once the kernel probe reaches its kill date.

## 5. For Jake

1. **Is an exact replay an acceptable "own generator" to start from?** The public best exists only as
   a netlist; Tony Li's own release replays recovered assembly. Brief 1 starts with a C++ generator
   that re-emits the licensed bytes exactly and then replaces regions with our own code. CLAUDE.md
   asks that a public netlist be "first rebuilt as our own generator that emits it exactly"; a replay
   meets the letter. *My recommendation: yes.* It holds 80× from the first week, it is what the
   winners' release can reproduce (the public file by SHA-256 plus our generator), and the
   alternative, rebuilding from the kit's readable source, starts 9% behind at 344k.
2. **Score against safety on failures.** Every decoder of this architecture fails about 0.5 to 0.9
   shots per draw; the public draw and the private draw are independent. Expected price 0.3% to 0.4%;
   one draw in four to seven has two or more failed shots (0.85% or worse; computed, Poisson at 0.69 to 0.89). Removing the failures costs
   more than they do (section 1.5). *My recommendation:* the score pick carries the unguarded
   decoder; the safety pick carries either an exact variant (if family E builds one within +1%) or
   Matt Liston's 889-qubit line (Apache-2.0, 77.9×, no failed shot in our 7 draws, 2.8% behind). Decide
   at the freeze; say now whether E is worth a week.
3. **How much of Phase 2 should DQI get?** My outlook is 0% to 4% on this task (up to 1.3% of the total
   score), against the 10% to 30% the plan assumed. *My recommendation:* one session on brief 1 for the
   whole phase; the second session on brief 2 with a hard kill at day 4, then moved to another task
   unless it has a kernel in hand.
4. **Syed Asad Ali's NOTICE** asks to be named first in the credit line of any derived work; most of the
   890 to 900-qubit line descends from his decoders, the Tony Li file through ThemBones included.
   *My recommendation:* comply in `credits/` and in the release notice. No cost.
5. **Re-rolls.** The field picks among equal-cost files by the public draw (a swapped gate pair makes a
   new hash and a new draw). The private draw is independent of it, so this buys nothing for the final
   score. *My recommendation:* never spend a submission on it.

## 6. Kit requests

In order of need for Phase 2.

1. **Every failing shot, not the first.** `vqk verify dqi --failures-out <dir>`: one repro per failed
   shot with its weight, positions and values. The failure census of brief 1 needs it. (public.md §9
   item 3.)
2. **State snapshots at given instructions.** `vqk trace --snapshot-at k1,k2,... --input f.json`: the
   value of every qubit (or of named ranges) just before those instructions, for one input. With it a
   failure is located by comparing the bank at mirror seams of the forward and reverse passes; without
   it the tracer can only name the first deferred measurement (section 1.5).
3. **A SAT solver and a place for solver drivers.** PLAN.md §3 chose CaDiCaL and kissat; neither is
   installed, nor is python-sat (tonight's probe ran in a scratch environment). Wanted: `kissat` or
   `cadical` on the PATH, python-sat in `.venv`, and a `kit/solve/` convention for drivers.
4. **Profiles of unmarked files by an external region file**, and a windowed timeline. `vqk profile
   --regions regions.json` (instruction ranges with names). Brief 1 labels the netlist from outside.
   (public.md §9 item 1.)
5. **Failure rate as a result of `./ev run dqi`.** `--shots 2048000`, reported as failed shots per
   102,400 with an interval and the expected cost. A decoder here is ranked by its rate. (public.md §9
   item 4.)
6. **A replay helper in the generator harness**: read a `.kmb` and re-emit a range of it through
   `Gen`, with a callback per instruction so a region can be replaced. If the kit owner prefers, brief
   1 adds it as a file of its own under `kit/`.
7. **`./ev run` on big files**: `--no-trace`, the official verifier's peak memory in the result, and the
   rung-3 slot sized from the instruction count (132M instructions needed 16 GB). (public.md §9 item 5.)
8. **A long, low-priority queue lane** for solver searches (hours on 2 to 4 threads) that does not
   block the short verifies of the other sessions.
