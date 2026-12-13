# The parent kit's production converter (convert / unconvert), word level

> Written Dec 3 by a reader for lane dqi3 (sources read as text, nothing run). Checked against the base on the wires afterwards (dqi3, lane-dqi3.md): the base's scan numerator is NOT K = M C mod Lambda with M the product of the base's 17 node quadratics and C = A / Lambda' mod Lambda (base_model), so section 5 describes the line, not the base, in that detail.

Reader for lane dqi3, Dec 3. Everything here was read as text; nothing was run, imported or built. It completes
`docs/dqi/kit-algebra.md` section 5.5 (the base algorithm, sections 5.0-5.4 there, is not repeated). Every statement
carries `file:line`; my own algebra and arithmetic are marked **[derived]**.

Paths (all under `/home/jake/code/vqcc/data/public/_src/dataset/danishlynxthembones/vqcc-thembones-milestone-generators/vqcc-thembones-milestone-generators.zip.d/dqi/`):
`K5/` = `kit/kv_unfused5/`; `PB/` = `K5/playbook/kit/decoder/`; `NW/` = `K5/exp/r-main/narrow240/`;
`RA/` = `K5/research/agents/`; `Q7` = `K5/prior/decode_backhalf_q7.py`; `CV` = `PB/final_decoder/conversion.py`;
`SS` = `PB/exp/safe_scalar/converter.py`; `XS` = `NW/exact_subs.py`; `T/` = `tools/`; `SH/` = `tools/sh/`.

Two objects are described. **The kit** (`K5`, the public bundle in its final state, `kit/KIT_IDENTITY.txt:3-6`) is
fully published and is sections 1-4. **The line** (the team's submitted files, best_q31zc12..14) runs the same kit
(`SH/dqi_int_r50c.sh:55`, `R12_SOURCE=.../kv_unfused5`) plus a dozen converter overlays from `T/`, some of which are
not published; section 5 and 6 say what they change. The line, not the kit, explains three things in your netlist:
the four "shrinking" blocks, the two kept single qubits, and the non-linear scan words.

---

## 0. The algorithm in brief

- Square-root domain; B = E(z)^2 + z O(z)^2; top reduction w += top·O; E mod O; then a **half-degree Euclid on
  (O, E mod O)**, recursion levels 17 (root, monic O, cached 1/a17) .. 2, base 1, two K-payloads [u, w] carried
  along (CV:175-181, CV:128-172, SS:136-160). **Everything is in K = GF(2^12)**; nothing is an L element.
- Production changes the shape, not the algebra: no rotation at levels >= 6 (pivot cswap + "shifted" products,
  `NW/direct_converter.py:10-84`), quotient heads restored by a full product instead of the mirror
  (`NW/high_stream.py:15-29`, `NW/root_fusion.py:11-30`), inverses deferred/cached/rebuilt (`RA/a07z`, `RA/a12`,
  `exp/next/a03`), and a new closing: top dot split + compact Hankel (`RA/r06_joint_top/joint_cached.py`,
  `RA/a11/hankel_cache_even.py`).
- Count law **[derived]**: direct level m (6..15), forward = (6m+8) K-products + 3 K-inversions + 2 zero tests +
  (2m+14) word CSWAPs + 60 AND/CCX = **276m + 775 T**; reverse 276m + 799 T. Kit totals 61,756 fwd / 62,169 rev.
- Kept through the scan (kit): delta (12), one Hankel word (12), gap flags F15, F16, F17 (3 qubits). The line: delta,
  a clean placeholder word, F16, F17 (F15 parked), and probably a held finish residue (section 3).
- Output: the kit returns C = A_in / B' mod B exactly (scan linear in C). The line's **projective finish** returns
  K = M·C mod B with M a fixed degree-34 polynomial, and multiplies the scan's node polynomial by M (section 5).

---

## 1. Production forward converter (kit)

### 1.0 Installer stack (what is live), in application order

1. `Q7:323-347` make_converter: `NW/measured_heads.py:80-106` (generic levels: KEEP_FULL {}, KEEP_CHILD {2,3},
   line 82) -> `NW/direct_converter.py:135-153` (THRESHOLD 6, line 10) -> `NW/high_stream.py:89-110` (k=2,3
   truncated convolutions at 93-97; root restore from `NW/root_fusion.py`); Q7 then sets KEEP_FULL {16}, the
   Q7 q_post with one shared AND bank (`Q7:34-85`), selected_pre (`Q7:88-102`), Q7's reverse Hankel (`Q7:235-267`).
2. `Q7:1079`: install_retained_gaps (KEEP_FULL {15,16,17}, level-16 post, `Q7:441-472`), install_child_inverse
   (`Q7:571-597`), install_undo_zeros (levels 2..16, `Q7:670-716`), install_base_zero (`Q7:749-764`),
   install_dot_cache (`Q7:1071-1076`: dot_cache_core `Q7:767-798` + weighted Hankel/convolution `Q7:978-1068`).
   Composed again in `K5/research/production/selected.py:28-29` (Q7 is loaded through `ported.py`).
3. `selected.py:46` ephemeral root (`RA/a07z/ephemeral_root_block.py:52-91`); `:47` `hankel_cache_even`;
   `:48` `joint_cached(root_sources=18)`; `:49` kernel swaps `p.base.replacements` (`NW/decode_subs.py:11-22`, `NW/decode_combo.py:15-16`: inverse_zero -> `XS:522-539`, GF(64) leaves -> initialized 18, phase kernels);
   `:50` `RA/a08/scalar_compact_v3.py:206-213` (reverse pre, quotient, base); `:51` forward norm cache;
   `:52` known-zero reverse inverse; `:64` reverse caches; `:66` reverse root lifetime; `:69` a13 phase kernel.
4. `K5/research/production/final_root_v3.py:24-28`: a18 (no effect, see 1.12), a16 dot_one_word, forward cache
   levels (8,5), a22 root forward return (inactive, 1.12).
5. `K5/exp/new/a14/decode_owner.py:80` install_thickening (no effect at production shapes, 1.13).
6. `K5/exp/next/root/decode_combo6.py:18-20`: forward norm cache at level 5 only, reverse caches {11: t6, 5: t6},
   full forward inverse cache at level 8.
7. Production uses only `convert_safe` and `baseline` (scan) of this graph: `K5/decode_q8q9.py:30-33`; the
   stage order is `K5/exp/round7/root/decode_norm_deferred_flag_unsynthesis.py:17-19` (no factorized boundary).

### 1.1 Unit prices used below

K-product 42 (`mul_xor0`, PB/exp/arithmetic/field.py:486-500); in-place `scale` = 1 K-product, the old word
X-measured (SS:20-24); K-inverse with zero flag 63 = Norm6 15 + GF(64) leaf 18 + two GF(64) products 30 (XS:522-539;
stated `T/dqi_int_zcache.py:4-5`); `inverse_initialized` 64 (stated `T/dqi_int_iicache.py:4-5`); known-zero normpair
inverse 62 (stated `T/dqi_dq3_npair.py:4-6`); zero test 11 ANDs (SS:33-43); measured clear_flag 10 static / 5
expected (CV:24-34); 12-bit word CSWAP 12; `dk.selected` 12 ANDs (`NW/direct_kernels.py:50-59`); masked products:
one 12-AND bank + one K-product per payload (Q7:34-50); truncated 2/3-word products 99/153 = 11/17 GF(16) points
x 9 (`NW/truncated_small.py:1,68-70`); X-measurement phase repairs are 0 Toffolis (CZ/CCZ on classical bits).

### 1.2 Skeleton before the Euclid (`Q7:767-781`, edited by `joint_cached.py:80-93`)

Frobenius (sqrt) of both banks, free (Q7:771). E = B[0::2] (18), O = B[1::2] (17), u = A[1::2], w = A[0:34:2],
top = A[34] (Q7:772). **w[i] += top·O[i]**, 17 K (Q7:777). `_bez_monic` (CV:175-181): **E[i] += E[17]·O[i]**,
17 K, then the root (1.3), then the same 17 K again after the recursion returns.

### 1.3 Root, level 17, pre (`RA/a12/reverse_root_lifetime.py:14-38`, forward branch)

f = O + [ai] (O monic, its 1 never stored), g = E[0..16]. F17 = [g16 = 0] (11); pivot = cswap(F, g16, g15)
(`direct_converter.py:13-14`); ai = 1/a17 (63, cleared to 1 on zero); root action, pre (`direct_converter.py:87-103`,
reached through a07z `root_pre_full`, `ephemeral_root_block.py:35-37`):
- v16 <- v16·ai for u and w (2 K);
- `shifted_product` v[0..15] += g[0..15]·(v16·x^F) for each payload: 12 CSWAP + 16 rank-one K each
  (`direct_kernels.py:41-47`; N = len(g) points, the top coefficient is known zero, line 1-5);
- cross q0 += ai·sel(g15, g14; F) (12 + 1 K); q0 <- q0·ai (1 K);
- `shifted_conv` f[0..15] += g[0..15]·(q0 + q1 x)·x^F: 36 CSWAP + 17 K (`direct_kernels.py:27-38`).
Then F measured (17 not in KEEP_CHILD), aligned route cswap(F, f[i], g[i]) i<15 (180), and **ai is X-measured**
(the root inverse is not kept through the descent: `reverse_root_lifetime.py:34-37`). Pre: 53 K + 1 inversion.

### 1.4 Levels 16..6 on the way down (`direct_converter.py:63-84`, pre = `direct_converter.py:24-37`)

Frame at level m: f has m+1 words (f[-1] = q1 slot, f[-2] = q0 slot), g has m, payloads m words each.
- Fm = [g[-1] = 0] (11). pivot cswap (12).
- a = g[-1]; ai = 1/a (63; level 8: also copied out for the post, `install_full_cache.py:25-38`; level 5 below).
- v[-1] <- v[-1]·ai, both payloads (2 K): the payload head.
- shifted_product v[:-1] += g[:-1]·(v[-1]·x^F), both payloads: 2 x (12 CSWAP + (m-1) K).
- q1 <- q1·ai (1 K); cross q0 += q1·sel(g[-2], g[-3]; F) (12 + 1 K); q0 <- q0·ai (1 K).
- shifted_conv f[:-2] += g[:-1]·(q0 + q1 x)x^F at m points: 36 CSWAP + m K.
- pivot back (12); the inverse is X-measured, its phase deferred to the post (token, `PB/.../safe_scalar/kernel.py:29-33`).
- aligned: cswap(F, f[i], g[i]) for i < m-1: 12(m-1). F is X-measured (hold_flag, CV:36-37).
- child: f <- g, g <- f[:-2], payloads v[:-1]; parent = (heads, f[-1], f[-2]) (`direct_converter.py:74-75`).
Pre per level: **3m+3 K**, 1 K-inversion, 1 zero test, CSWAP words 2+2+3+(m-1), 12 ANDs. Pre(m) = 138m + 284 T
**[derived]**. No masked products, nothing in L. Level 16's pre is identical.

### 1.5 Levels 5..2 on the way down (generic, `CV:73-96` cloned, pre = `NW/measured_heads.py:34-42`)

Fm (11); rotate(g, F) = g <- x g under F, (m-1) word CSWAPs (`PB/exp/convert/repair.py:24-26`); runops (SS:26-31):
v[-1] <- v[-1]·ai (2 K), v[i] += g[i]·v[-1] for i < m-1, both payloads (2(m-1) K, the kit's K(2, m-1)),
q1 <- q1·ai, q0 += q1·g[-2], q0 <- q0·ai (3 K), f[:-2] += g[:-1]·(q0 + q1 x) truncated to m-1 words:
m=2: 1 K; m=3: truncated 2x2 (99, `high_stream.py:93-97`); m=4: GF(16)-weighted tensor (3,2) (`Q7:801-890`,
<= 16 points x 9 = 144 **[derived]**); m=5: GF(64)-weighted tensor (4,2) (`Q7:894-975`, 13 points x 15 = 195
**[derived]**), the last two through `Q7:1062-1067`. canonical_permute(f, g, F): 2m-2 word CSWAPs (SS:67-73). F
is kept live for m in {2,3} (KEEP_CHILD) else measured. Level 5: the inverse keeps t = 1/Norm6(a) (6 qubits,
`RA/a12/forward_norm_cache.py:17-33`, schedule `decode_combo6.py:18`).

### 1.6 Base, m = 1 (`Q7:719-746`, forward = the kit base `SS:123-134`)

a = g0: v0 <- v0/a (both), q <- q/a (3 K, inverse 63); q_post (1.7) at m = 1 with F2 live; v0 <- v0/a, q <- q·a
(3 K, inverse 63). 10 K (2 of them the masked products), 3 inversions, 48 CSWAP T.

### 1.7 q_post, the quotient-head step at every non-root level (`Q7:53-85`)

Run at the start of each level's post, on q = f[-1] (q1_m), with the parent's (tops, p = parent f[-1], c = parent
f[-2]): F_{m+1} recomputed as [q = 0] (11; given live for m+1 in {2,3}); cswap(F, q, p); cswap(F, v[-1], top)
both; qi = 1/q (63); v[-1] <- v[-1]·qi (2 K); masked products top += F·c·v[-1] through ONE AND bank u = F·c
(12 ANDs + 2 K); token of qi deferred; cswap(F, q, p). F is then the parent's returned gap flag. CSWAP 48 T.

### 1.8 Levels 2..5 on the way up (`NW/measured_heads.py:54-68`)

q_post; dots v[-1] += sum_{i<m-1} g[i]·v[i], both (2(m-1) K, the kit's "two dots of one vector"); ai = 1/a again
(63; level 5: from the kept t, zero flag on t 5 + two GF(64) products 30 = 35, `forward_norm_cache.py:36-51`);
v[-1] <- v[-1]·ai (2 K); heads restored by `NW/head_stream.py:5-17`: f[:-2]+[lo] += g·(q0 + q1 x) at m points
(m K; the old q0 X-measured), hi = g[-1]·q1 (1 K, old q1 X-measured); inverse-permute, un-rotate.
Post: 3m+5 K, 2 inversions, 1-2 zero tests.

### 1.9 Levels 6..15 on the way up (`NW/high_stream.py:62-75`)

aligned (12(m-1)); q_post (1.7); pivot; **two `selected_dot`** v[-1] += sum g_sel[i]·v_sel[i] (a16 one-word form,
`RA/a16/dot_one_word.py:4-37`: m-1 K + 12 CCX each); ai = 1/a (63; level 8 cached copy: 0); v[-1] <- v[-1]·ai
(2 K); ai X-measured; pivot; heads restored by `high_full_restore` (`high_stream.py:15-29`): shifted pair (36),
f[:-2]+[lo] += g·Q at m points (m K), hi = sel(g[-1], g[-2]; F)·q1 (12 + 1 K). Post: **3m+5 K**, 2 inversions,
1 zero test. Post(m) = 138m + 491 T **[derived]**; level (m) = 276m + 775.

### 1.10 Level 16 on the way up (special: `Q7:412-426`, `Q7:529-568`, `ephemeral_root_block.py:13-31`)

1. **Root inverse rebuilt** before the post (a07z restore_root): F17 = [q1_16 = 0] (11); R = q1_16·a~16 + F17·g15
   + F17·F16 (pivot cswaps, 1 K, 14 CCX); ai17 = `inverse_initialized`(R) (64) written back into the root's q1
   slot; R X-measured. [derived] q1_16 = a17/a16, so R = a17 and the rebuilt word is 1/a17.
2. q_post with **no q1 inverse**: qi = 1/q1_16 = ai17·a16 (`Q7:489-508`: one K-product + 12 CCX + 2 ANDs;
   "1/q1_16 = (1/a~_17)·a_16" in kit-algebra.md 5.3); v16 <- v16·qi (2 K); masked products (12 + 2 K); qi
   X-measured (token kept classically).
3. dots (2 x 15 K + 24); a16 clipped by F16·F15 then `inverse_initialized` (64, no zero flag); v[-1] <- v[-1]·ai
   (2 K); high_full_restore (16 K + 1 K + 48).
Level 16 total 5,332 T (54 + 51 K, 3 inversions incl. the rebuild, plus 1 product for 1/q1) **[derived]**.

### 1.11 Root post and the skeleton after (`Q7:382-395`, `root_fusion.py:11-46`, `Q7:777-784` as edited)

Root post (restore form, `root_fusion.py:33-46` inside `gap_zero_action` Q7:350-354): v16 <- v16·a (2 K);
selected dot over 16 points, both (32 K + 24); v16 <- v16·ai (2 K); `root_restore` (`root_fusion.py:11-30`):
f[0..15]+[high] += g·(q or xq) at 17 points (17 K; the monic top is a known constant), old q0 X-measured. 53 K.
ai17 X-measured, mask kept classically for the reverse (`Q7:389-391`). F17 kept live (KEEP_FULL).
Then E[i] += E17·O[i] again (17 K). Closing, as executed (`joint_cached.py:80-93` edits of `Q7:779-784`):
1. delta (fresh word) += sum_{i=9..16} E[i+1]·w[i] (8 K).
2. Pair swap A[2i] <-> A[2i+1] (free): A[2i] = u_i, A[2i+1] = w_i.
3. delta += sum_{i=1..8} O_i·u_i (8 K; `B[j+1]·A[j]`, j = 2,4,..,16).
4. Hankel/Toeplitz map on A[0..33] with B[1:] (`hankel_cache_even.py:23-48`, outer call re-bound by
   `joint_cached.py:50-77`): plan FORWARD {(34,first):18, (16):8, (8):4, (6):4, (16,first):9, (7):4,
   (7,first):5} (`hankel_cache_even.py:13-14`). Root middle product: 35 rank-one K-products at the 35 points
   zeta^i, zeta = alpha^117 (order 35), producing 18 words **plus one extra row added into delta**
   (`joint_cached.py:13-36`). Leaves: six GF(64)-thickened middle tensors (k, sources) = (15,8), (7,4), (5,4),
   (15,9), (6,4), (6,5) (`hankel_compact.py:133-145,176-180`), one 4-word leaf (153), two 3-word leaves (99 each,
   `Q7:191-217`), five 2-word leaves (42). The first 3-word leaf copies its x2 into a fresh **saved word**
   (`hankel_cache_even.py:26-28`). Words then reversed.
5. top += delta (CNOT). delta stays live (`Q7:781`, `phase['_top_dot']`).
6. Rotate A[34] -> A[0], A[k] -> A[k+1] (`Q7:784`); Frobenius back (`Q7:796`).
[derived] The extra row is sum_{i=1..17} x_i B[i+1] over the swapped, untransformed x = A: odd i give
sum_{k=0..8} E[k+1] w_k, even i give sum_{k=1..8} O_k u_k; the latter cancels step 3, so delta = sum_{i=0..16}
E[i+1] w_i exactly, the base's top dot; this is why the reverse can still repay delta's measurement with the 17
phase products E[i+1]·w[i] (`Q7:788-793`). [derived] Middle-tensor sizes = 15 x (2k + sources + outputs - 1)
points: 705, 345, 255, 705, 300, 300 = 2,610; with the root 1,470 and leaves 561 the forward Hankel is **4,641**,
exactly the line's measured figure ("a11's Hankel (4,641; one word kept through the scan)", `T/dqi_pub_a3.py:10`).

### 1.12 What does NOT fire in production

- No three-frame fusion: its trigger `pre_partial` is only called by `RA/a07/blocked_three_noscratch.py:90-145`
  and `RA/a07/root_fused_three.py`, whose look_solve is not installed (`selected.py:30-46`, comment lines 30-32).
  So a16/a22's forward returns (`RA/a22/root_forward_return_v3.py:255-259`, key `_a16_17_forward_block` never
  set), a18's and r08's payload_middle are inert. a22 only adds pass-through wrappers.
- No q1 inverse at level 16 through `q_inverse` (`Q7:449-461` branch is shadowed by `root_child_post`) **[derived]**.

### 1.13 Thickening (`K5/exp/new/a03/install_thickening.py:87-97`) is a no-op here **[derived]**

It wraps `dk.conv`/`convolution_xor` and uses a GF(64) plan only if its term count is < 42N. Its planner is the
same two-sided construction whose size I validated on the Hankel above: 15 x (2k + nx + ny - 1) terms
(`K5/exp/new/a03/tensor64.py:69-92`). Production shapes: shifted_product (k, nx, ny, N) = (m-1, m-1, 2, m-1) ->
15(3m-2) vs 42(m-1); shifted_conv (m-1, m-1, 3, m) -> 15(3m-1) vs 42m; high_full_restore (m, m, 3, m) ->
15(3m+2) vs 42m; root_restore (17,17,3,17) 795 vs 714. All lose, so every direct-level conv stays m rank-one
K-products. The generic levels' conv is intercepted earlier by Q7/high_stream (1.5), and `head_stream.full_restore12`
is imported at run time (`measured_heads.py:17-19`), outside the rebound graph.

### 1.14 GF(2^24) in the kit's converter: none

No word pair is treated as an L element: not the payload pair (u, w) (each payload has its own K-products; "pairs"
are two K-products sharing one operand), not pivot and quotient. The only 24-bit-looking units are the truncated
2x2-word products (99 = 11 GF(16) points x 9, the same shape as the kit's L product `PB/exp/mul99/kernels.py:1`):
one in the level-3 pre, two Hankel leaves; plus 153 (3x3). L arithmetic enters only with the line's finish (5.3).

---

## 2. Production reverse (unconvert)

Mirror order: skeleton undo -> root (pre-undo of its post) -> levels 16..2 (post-undo, child, pre-undo) -> base.

**Skeleton** (`Q7:785-795` as edited): Frobenius both banks; un-rotate; top ^= delta, delta X-measured, its phase
repaid by 17 phase products E[i+1]·w[i] after the Hankel undo (0 T); Hankel undo (`hankel_cache_even.py:49-84`):
cube = B34^3 into a fresh word (24 T, `Q7:141-175`, used by 4-word leaves), plan REVERSE_FIRST {34:18, 18:10, 10:6,
6:3} then `Q7:220-232` partitions (rank-one cross terms + 99/153 leaves); the n=3 first leaf **swaps the saved word
back in** instead of computing it (`hankel_cache_even.py:55-63`). [derived] cost 42 + 210 + 99 (n=6) + 378 + 153
(n=10) + 714 + 600 (n=18) + 1,386 + 1,830 (n=34) = 5,412, + 24 for the cube = 5,436. Pair swap; bez reverse:
E-reduce (17 K), root, E-reduce (17 K); w -= top·O (17 K).

**Root reverse** (`reverse_root_lifetime.py:14-59`): F17 taken live (held, no test); ai = 1/a17 (63), the forward's
mask consumed by CZ; Z = [a17 = 0] measured and repaid as F17·F16 (`reverse_root_lifetime.py:22-26`); undo of the post in the
ordinary (non-restore) form `direct_converter.py:87-103`: cross (12 + 1 K), q0 scale (1 K), shifted_conv undo
(36 + 17 K), payload scalings and two 16-point dots (2 + 32 K + 24 + 2 K): 55 K. ai is handed to the descent as the
root's q1 slot. After level 16 returns: F17 re-tested (11); **1/a17 recomputed** (63) and swapped in for the word
level 16 retired (`reverse_root_lifetime.py:46-50,68-74`); pre-undo in restore form (`root_fusion.py:33-46`
post=False, undo=True): root_restore (17 K) + two shifted products (32 K) + v16 <- v16·a (2 K) = 51 K; ai measured
and paid by `phase_inverse34` (<= 34 executed); F17 cleared (10). 2 inversions.

**Level 16 reverse**: F16 held. Post-undo (`Q7:427-438`): a16 clipped by F16·F15, `inverse_initialized` (64);
q1, cross, q0 scalings (3 K + 12); shifted_conv undo (16 K + 36); v <- v·a (2 K); dots (30 K + 24); q_post reverse
(`Q7:529-568`): qi = ai17·a16 again (1 K), masked (12 + 2 K), v <- v·q (2 K), cswaps 48; then the root's q1 slot
(ai17) is X-measured (`reverse_root_lifetime.py:68-74`). Pre-undo as 1.x below. 56 + 49 K, 2 inversions + 1 product.

**Levels 15..6 reverse** (handoff_direct_solve, `Q7:670-716`):
- Fm: held for m = 15 (KEEP_FULL), else re-tested (11) and the forward's measured flag consumed by CZ.
- post-undo (`high_stream.py:76-86`): pivot; ai = 1/a (63; levels 11 and 5 keep t, `RA/a14/reverse_caches.py:45-56`);
  q1 <- q1·ai, cross, q0 <- q0·ai (3 K + 12); head masks consumed (CZ); shifted_conv undo (m K + 36);
  v[-1] <- v[-1]·a (2 K); token deferred; two selected dots (2(m-1) K + 24); pivot;
  q_post reverse (a08, `RA/a08/scalar_compact_v3.py:161-177`): F_{m+1} given live; masked products first
  (12 + 2 K); **scale_before_inverse**: v[-1] <- v[-1]·q into a fresh word, old X-measured (2 K); qi = 1/q by norm
  pair (prefix 33 + finish 30), kept (Norm, 1/Norm) close the phase (`:49-71`); cswaps 48.
- aligned; child; F re-tested (11); the child's zero flag H is handed up: Z0 = F AND H (1 AND), H cleared against
  f[-3] (10) (`Q7:600-613`); aligned.
- pre-undo (`RA/a12/known_zero_inverse.py:70-82`): high_full_restore (m+1 K + 48); shifted products (2(m-1) K + 24);
  scale_before_inverse x2 (2 K); 1/a by the known-zero normpair (62; from the kept t at levels 11, 5: 45);
  close_heads phases (11 CSWAP + 1 AND, `scalar_compact_v3.py:80-92,111-116`); erase_normpair phase (a13
  classically selected, a few executed ANDs, `RA/a13/inverse_character_width.py:87-116`).
- Fm handed to the parent (not cleared) for m+1 <= 16.
Per level: **6m+8 K**, 3 K-inversions (post-undo 63, q 63, pre-undo 62), ~3 zero tests, = 276m + 799 T
**[derived]** (level 15: -11, level 11: -17).

**Levels 5..2 reverse**: post-undo `measured_heads.py:69-77` (3 K + the same convolution kernel as forward +
2 K; dots 2(m-1) K; a08 q_post 4 K + 63); pre-undo `known_zero_inverse.py:84-95` (head_stream restore m+1 K,
2(m-1) K, 2 K, inverse 62 or 45). Rotate/permute as forward. Base (`scalar_compact_v3.py:186-200`): undo of
`last` (inverse 63, 3 K), q_post reverse (4 K + 63), then 1/a by norm pair after scale_before_inverse of v0 (x2)
and q (3 K, 63); the bit F2 AND [a = 0] is handed to level 2 (`:55-56`). 10 K, 3 inversions.

What the reverse reads from forward state (beyond the banks): delta, the saved Hankel word, F15-F17 (quantum); the
classical tokens: root inverse mask, per-level inverse masks + zero bits (`phase['a']`, `phase['q']`), head masks
(`phase['heads']`), measured gap flags (`gap_flags`, `incoming_gap`). It recomputes every inverse (49 sites) and
every zero flag not held.

---

## 3. What the forward keeps live through the scan

Kit (quantum, beyond A and B):
1. **delta** (12): the full top dot sum_{i<17} E[i+1] w[i] (`Q7:779-781`, `joint_cached.py:85-93`).
2. **one Hankel word** (12): a copy of an original x2 of the first 3-word leaf (`hankel_cache_even.py:3-5,26-28`).
3. **F15, F16, F17** (1 qubit each): KEEP_FULL {15,16,17} (`Q7:445-446`); stored at the end of each forward level
   (`direct_converter.py:83`, `Q7:394`), popped at reverse entry (`direct_converter.py:67`, `reverse_root_lifetime.py:16`).
Not kept: the root inverse (rebuilt), the level-5/8 caches (consumed inside their level), KEEP_CHILD flags of
levels 2, 3 (live only inside their subtree). Everything else crosses as classical bits.

The line (sections 5-6): the Hankel word disappears with the finish; a3 v5 keeps **delta** (12) and allocates a
clean **placeholder** word (12) where the Hankel word was (`T/dqi_pub_a3.py:148-154`); `T/dqi_zn_kpark.py:2-12`
**parks F15** (X-measured from the end of the level-16 post to the reverse level-16 post, rebuilt by a zero
test), so only **F16, F17** cross as qubits. The line also sets `DQI_INT_FINH=1` (`SH/dqi_int_r50c.sh:58`), whose
module is not published; a3's "hold" form keeps node 0's old residue (24 qubits = 2 words) live through the scan
(`T/dqi_pub_a3.py:105-133`, `T/dqi_pub_finish.py:134-177`). delta + placeholder + held residue = **4 words and 2
qubits, which is your netlist's count** [derived; the FINH form is an inference].

---

## 4. Count table (Toffolis, static; phase kernels' classically selected Toffolis excluded)

Prices of 1.1; "x" = K-products. [derived] throughout.

| part | forward | x | reverse | x |
|---|---|---|---|---|
| skeleton (top red., 2 E-reduces, delta 16 / phases, Hankel) | 7,455 (Hankel 4,641) | 67 + 40 | 7,578 (Hankel 5,436) | 51 + Hankel |
| root 17 | 5,104 | 106 | 5,211 | 106 |
| 16 | 5,332 (incl. root rebuild 156) | 106 | 5,210 | 105 |
| 15 / 14 / 13 / 12 | 4,915 / 4,639 / 4,363 / 4,087 | 98 / 92 / 86 / 80 | 4,928 / 4,663 / 4,387 / 4,111 | same |
| 11 / 10 / 9 / 8 | 3,811 / 3,535 / 3,259 / 2,920 | 74 / 68 / 62 / 56 | 3,818 / 3,559 / 3,283 / 3,007 | same |
| 7 / 6 | 2,707 / 2,431 | 50 / 44 | 2,731 / 2,455 | same |
| 5 / 4 / 3 / 2 | 2,112 / 1,807 / 1,480 / 1,130 | 33+195 / 28+144 / 23+99 / 18+1 | 2,133 / 1,817 / 1,479 / 1,129 | 33/28/23/18 + conv |
| base | 669 | 10 | 670 | 10 |
| **total** | **61,756** | ~1,142 plain | **62,169** | |

Inversions per direction: 49 sites (root 2, level 16 2 + one product, 15..2 three each, base 3); forward level 8
saves one (0), level 5's second costs 35; reverse levels 11, 5 pre-undo 45. Zero tests: ~30 forward, ~45 reverse.
Masked products: 32 per direction (2 per level 1..16), all through shared AND banks.

Against your netlist (40,350 / 42,340): the kit is **21.4k / 19.8k higher**. The difference is almost all
K-products: the kit's forward has ~1,142 plain K-products (~815 of them at levels 6..16: dots, shifted products,
head restores), the netlist ~485 plus ~59 99-term units. The netlist's reverse-minus-forward (+1,990) is also
larger than the kit's (+413); the line's finish (17 L-divisions back for 17 L-products forward) is the obvious
source of such an asymmetry (5.3). So the netlist is not the kit's converter; it is at least the line's.

---

## 5. The output, and how the scan reads it

### 5.1 Kit

After the forward, A[k] = C_k, k = 0..34, normal domain, with C·B' = A_in (mod B), deg C < 35, B' = O(z)^2 the formal
derivative (kit-algebra.md 5.1; [derived] the skeleton in 1.11 changes only how sqrt(C_0) and the Toeplitz rows are
computed, not their values). B is returned unchanged (monic, B35 = 1 implicit).

### 5.2 Production scan (`Q7:270-320`, installed as `baseline.scan`, `K5/decode_q8q9.py:31-33`)

For every beta = alpha^j not in the 70 projected points: under the classical condition [E_j != 0] (OR of the mask
bits, classical), fold A[0] += sum A[k], B[0] += sum B[k] (the words are kept pre-scaled by alpha^k, constant maps
`Q7:313-315`), B[0] += beta^35 (the implicit monic term, `Q7:295`), hold the 11-AND zero ladder of B(beta), and apply
CCZ(ladder, A[0], m) with m = the classical bits of c·E_j, c = 1/(beta·Pscan(beta)) (`Q7:297-306`), Pscan = P/q_0
(`PB/final_decoder/decode.py:47`). So the phase at a root of B is (-1)^{<E_j, C(beta)/(beta Pscan(beta))>}: the
scan reads A **linearly**; the kit's scan words are C.

### 5.3 The line: projective finish (transplant a3), `T/dqi_pub_finish.py`, `T/dqi_pub_a3.py`

Credited in every best record ("projective finish and CRT closing after Syed Asad Ali's public DQI decoder",
`record/best_q31zc12_SOURCE.txt:35`); line environment `DQI_PUB_A3_CORE=v5 DQI_PUB_A3_DIV=dr DQI_PUB_A3_SYNC=1`
(`SH/dqi_zn_lenv.sh:13`), token `a3` in DQI_INT_P (`SH/dqi_zn_lenv.sh:10`).
- Forward core (v5, `T/dqi_pub_a3.py:135-155`): after the Euclid, pair swap; delta = sum_{j in J} B'_{j+1} X_j with
  J = 0,2,..,32, i.e. **sum_i O_i u_i** (17 K, `:35`), top += delta (top becomes the Laurent coefficient X~_34);
  then **A := K' = M'·C' mod B'** (no Hankel, no rotation, no 4,641).
- M'(z) = prod_{i<17} (z^2 + z + kappa_i), kappa_i = KX + t_i^2 + t_i, t_i = 2i, KX the kit's L constant
  (`T/dqi_pub_finish.py:57-67`, `T/dqi_pub_a3.py:220`): the minimal polynomials of the 17 decoder nodes
  gamma_g = 2g + y. K' = B' H(M')X + M' H(B')X, deg K' <= 34 (`T/dqi_pub_finish.py:8-14,199-212`).
- Circuit: free map X -> (Q(alpha_i), K'_34 = sum_j M'_j X_j), Q = H(M')X; per node i: B'(alpha_i) "viewed" into
  B[0:2] by a free linear map + constant (`:125-132`), **residue <- residue·B'(alpha_i) in L, `multiply_forward99`
  (99 T, 24 scratch, old residue's mask deferred)**, unview; free CRT^-1 (`:134-155`). **17 genuine GF(2^24)
  products forward.** Reverse: CRT, per node an **L division** (`divide_lowwidth369` <= 369, or B6's direct
  division "dr" 315 executed at width 36, `T/dqi_pub_a3.py:19,222-228`), CZ of the forward mask (`:179-196`).
  With the hold form, node 0 is multiplied into a fresh 24-qubit word (`mul24_xor99`) and kept; its reverse is a
  product, not a division (`:157-177`).
- Scan: node polynomial P -> P·M, M = coefficient-wise square of M' (`T/dqi_pub_a3.py:12-13,421-424`), so the
  classical constant becomes 1/(beta·Pscan(beta)·M(beta)); [derived] at a root of B, K(beta) = M(beta)·C(beta)
  (K = coefficient-wise square of K'), and M has no roots in K (irreducible quadratics), so the phase is unchanged.
- [derived] K = M·C mod B = M·C + Q·B with a data-dependent quotient Q (deg <= 33): **not GF(2)-linear in (C, B)**,
  which is what you observed on the netlist's scan-side words. The line also has an unpublished scan patch
  ("scanword", `SH/dqi_int_env.sh` recipe r1, `DQI_X12D_R8P=scanword`).

---

## 6. The line's other converter overlays (published docstrings; "x" = K-product)

Recipe: `DQI_INT_EXT=...,dqi_zn_pdl2,dqi_zn_kpark,dqi_zn_alias,dqi_int_aliaslog,dqi_z2_pdr,...,dqi_int_root4,
dqi_int_merge49b,dqi_int_zpk2,dqi_int_kcg,dqi_int_mhr` (`SH/dqi_int_mhr_go.sh:9`) + zcache, rinvc, iicache, npair,
w901, hflag (`SH/dqi_int_zc5b.sh:10-11`) + fdots, prek, mon1 (`record/best_q31zc13_SOURCE.txt`, REPRODUCE);
block configuration `ZN_PDL_BLOCKS=17,15,13,11 ZN_PDL2_SHIFT=16,14,12,10 ZN_ALIAS_C=16,14,12,10`
(`SH/dqi_int_r50c.sh:58`), `Z2_PDR_BLOCKS=15,13,11` (`:54`).

| overlay | word-level change | count |
|---|---|---|
| pdl2, paired descent (`T/dqi_zn_pdl2.py:2-21`; math `T/r33_dqi_conv_rp_kitform.py:12-21`) | blocks (U, L) = (17,16), (15,14), (13,12), (11,10): U does no payload op; at L the two levels' digit (D1 = v_U/a, D0) is applied as ONE N-point product with a 2-3 word digit; B = [q1' = 0] clip; carries at the bottom | **these four blocks are your "shrinking phase"** [derived] |
| pdr, paired return (`T/dqi_z2_pdr.py:2-15`) | blocks (15,14), (13,12), (11,10): U's dots dropped; U's top gets L's transposed three-output product and bottom corrections | |
| kcg (`T/dqi_int_kcg.py:1-20`) | at L in (16,14,12,10) one product q1·e2 serves both the cross and the payload products | -selected, -1 x per site |
| alias (`T/dqi_zn_alias.py:1-15`) | shifted_conv at m-1 points, the head folded by a free alias | -1 x per level 6..16 |
| mhr (`T/dqi_int_mhr.py:1-16`) | head restore at m+1 points makes hi too | -12 per call |
| root4 (`T/dqi_int_root4.py:1-12`) | root post/undo: X ^= ai·d instead of scale-dot-scale | -120 / decode |
| prek, fdots (`T/dqi_int_prek.py:2-14`, `T/dqi_int_fdots.py:8-22`) | K(2,n): two scalars x n words / two dots of one n-vector at 154 / 224 / 308 (n = 2,3,4; R81's GF(8) schemes) | -14/-28 per block |
| pub_pair (`T/dqi_pub_pair.py:1-12,884-904`) | one word x two scalars at 70: the 17 top-reduction + 17 E-reduce products (O[i] times (top, E17)), optionally the paired shifted products | 70 per word |
| mon1 (`T/dqi_int_mon1.py:1-20`, `record/best_q31zc13_SOURCE.txt`) | base level: one context of a, controlled scaling of the tops | -106 fwd / -48 rev |
| zcache, iicache, npair, rinvc | K-inverses in cached form: 58 / 58 / 57 (`T/dqi_int_zcache.py`, `T/dqi_int_iicache.py`, `T/dqi_dq3_npair.py`) | -5/-6 per call |
| kpark (`T/dqi_zn_kpark.py:2-12`) | F15 parked across the scan, rebuilt by a zero test | +11, -1 qubit |
| hflag (`T/dqi_dq3_hflag.py:2-12`) | ladder clear_flag -> measured form | |

Matching hints [derived, not verified]: 154-term units = K(2,2) (prek/fdots); 99-term "L products" in the netlist's
convert = the finish's 17 `multiply_forward99` plus 2x2-word truncated/digit products; 70 = pub_pair.

---

## 7. What I could not determine

- **The 15 GF(2^24) inversions (168 T) and 6 "two words over a third" (126) units of your netlist's convert.**
  Neither the kit's converter nor any published line overlay inverts an L element in the forward converter: the
  kit is all-K, and the finish's L work is 17 products forward / 16-17 L divisions in reverse (an L division
  contains an L-inverse-like core: Norm 42, Norm6 15, GF(64) inverse ~20, conjugate products; `T/dqi_kern_div.py:1-13`).
  126 = 3 x 42 is also the kit's Karatsuba L product (kit-algebra.md section 7). If these units are really in the
  forward, they come from something later than this dataset (Tony Li's compaction) or from the unpublished line
  modules (FINH, scanword, J's `ipjunc/nofullcache/cachelevels`, `SH/dqi_int_env.sh` r1).
- The "growing phase of seven levels" (K x(2j+1) .. j = 2..8) does not match the kit's 15 post levels; pairing
  (pdr) over (17..5) would give seven blocks, but the published pdr blocks are (15,13,11) only.
- pdl2 / pdr word programs were read only at docstring level (1,500+ lines); their exact per-block counts are not
  derived here.
- Executed Toffolis of classically selected phase kernels (a13's phase_inverse6, phase_inverse34, close_quotient_phase,
  triple_square_phase) are excluded from section 4; their static counts are large and may show up in a static netlist
  as big irregular blocks (e.g. `phase_inverse36_zero` is 168 static / <= 36 executed, `PB/exp/safe_scalar/phase.py:35-38`).
- Whether `head_stream.full_restore12`'s run-time import escapes the private rebinding (1.13) is a reading of
  Python semantics, not checked by execution.
