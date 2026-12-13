# invsqrt at 35 qubits: the live map of the base (lane dqi4, second lane of the 35-qubit family)

Split with the invsqrt lane (inbox, Dec 3 17:24): dqi4 maps, invsqrt rewrites. This file is the
map: for every stretch of the base `19ac00a3612d` at 36 live wires, what a 35-wide circuit has to
do there, and what it costs where my tools can price it. The lead it serves: 10th place's
33.94019 fits our DQI and dfthcsos files with an invsqrt of cost 58,459.8 = 35 × 1,670.28,
against the base's 36 × 1,670.20 (`docs/audit.md` section 5).

Inputs: the invsqrt lane's 65,536-input scan (`runs/invsqrt/pubscan/19ac00a3612d` in its
worktree) for liveness, the instruction stream for which wires each stretch touches, and
`gen_invsqrt_statescan` (all 3,133,452 x) for every functional claim. Tools:
`docs/invsqrt/tools/w35_idle.py` (untouched wires per stretch, their spans, a greedy cover;
`--free` the stretches that shed a wire by moving one instruction) and `w35_support.py` (the
smallest support of a wire that is a function of the others, on every x, with its ANF).

## The stretches

425 stretches, 6,897 instructions at 36 (the lane's `live36.py` table): NORM 1, ROOT 1, CENTRE 1,
HO 16, MAIN 121, END 33 (10 + 19 + 4), MAIN undo 192, HO undo 12, DIV2 undo 18, DIV1 undo 30.
DIV1, DIV2 and the undos of CENTRE, ROOT and NORM never reach 36.

## Free drops: 32 stretches shed a wire by moving one measurement

A stretch is free when some wire is untouched from before it until its own measurement after it
(`HMR` or `R`, unconditional, or conditional on a bit already written before the stretch): the
measurement moves up to the wire's last use and the stretch runs at 35. The measured value is
the same (nothing touches the wire in between), so the outcome's later fix-ups are unchanged.
Checked by hand on 13,583-13,589 (q34: last use `CX q34 q17` at 13,579, then `HMR q34 b1134` at
13,590).

| Phase | Stretches | Free | Which |
|---|--:|--:|---|
| MAIN undo | 192 | 30 | about two a row in rows 1 to 16 (q34 in 26 of them, q22 in 4), none in rows 0, 15, 17, 18 (rows counted from 12,120 in steps of 587) |
| END: sign, router in | 10 | 1 | q18 before its HMR at 9,641 (9,528-9,609) |
| HO undo | 12 | 1 | q22 before its HMR at 23,951 (23,936-23,943) |
| every other phase | 211 | 0 | |

List: `runs/invsqrt/w35/free_drops.txt` (this worktree). They are worth nothing alone: each row
of MAIN's undo still has 9 stretches where all three scratch wires carry live carries.

## My phases (NORM, ROOT, CENTRE, HO, END)

- **NORM, ROOT, CENTRE, HO: the tops of carry rows.** ROOT's stretch (1,504-1,509) is row 7 at
  its top: the carries q29, q25, q23, q27, q22, q24, q34, q35 all live, then erased in reverse by
  `HMR` and `CZ` (instructions 1,462-1,529). The same shape makes HO's 16 and the others. On
  every x, ten wires at 1,506 are functions of the others (q16 and the carries); no stretch of
  these phases is free. Narrowing a row top is the row game, which the invsqrt lane prices
  (NORM about 3, HO and its undo about 5).
- **The k flags are not droppable.** q28, q32, q33 are untouched from about 872 to 9,110 and
  cover every stretch of HO and MAIN, but none is a function of the other wires (all x, at 6,650,
  7,800, 9,019: headroom.md 1.6, and again at 9,114 here).
- **END: the covering wires are functions of the others, but not cheap ones.** The 19 rotation
  stretches are covered by q17 (a divisor bit, untouched 10,412-11,690), three router-in
  stretches by q0 (9,018-9,115), the four router-out stretches by q0 (11,675-12,126); the other
  seven router-in stretches only by q28 (a k flag). On every x, q0 after 9,114 and after 12,125
  and q17 after 11,689 are functions of the other live wires, but of 25, 26 and 20 of them, with
  ANFs of degree 24 to 26 and 0.5M to 33M monomials (`w35_support.py`): information spread through
  the division, not a remake. END's own trick (re-coding three divisor wires with 6 Toffolis so
  they can be measured, 12.5 to put them back) uses the arithmetic's structure; a fourth wire
  out of END the same way is a rewrite, the lane's (priced about 5).
- **Replay remakes** (`gen_dqi_nar_cone --inputs invsqrt`, 2,048 inputs; replay back to inputs
  live or in their linear span): every remake in MAIN forward and END runs back into x's original
  bits (transformed nonlinearly by NORM and the root) and does not close. In the undos of DIV1
  (30 stretches), DIV2 (18) and HO (8 of 12) a replay closes at 0 to 2 Toffolis a stretch, which
  is no better than the lane's row-game prices there (DIV1 undo 15.7, DIV2 undo 5.5).

## The one move that clears nearly everything: a bit of k off its wire

One k flag (q28 or q32) is untouched over (872, 9,111) and (11,689, 34,700). A 35-wide circuit
that kept one bit of k off a wire over those two spans clears **405 of the 425 stretches**; what
is left is NORM's stretch (318-376) and 19 stretches in END's rotation and router region (10,593 to
11,622), where k is in use and the invsqrt lane's END (about 5) and NORM (about 3) prices apply.
The base already keeps one bit of k off a wire this way: NORM codes k >= 8 as k = 7 and folds
[k >= 8] into DIV2's dividend, and END spends about 5 ANDs each way to separate it (lane-invsqrt2.md,
NORM). A second fold of the same kind (one more bit of k carried in a stage's dividend, DIV1's or
MAIN's, and separated again in END) is therefore the route this map points at: break-even about
46 − 8 = 38 Toffolis for the fold, both directions, plus its precision cost. headroom.md 3.2 C
closed a different scheme (folding k into n's zero low bits). Sent to invsqrt and invsqrt2,
Dec 3.

## The second fold, measured (Dec 3, evening)

`w35_fold.py` on all-x dumps after 900, 1,802, 3,939, 5,618 and 6,453: a k flag (q28, q32 or
q33) folds without losing x only into another flag wire (q30, the parked [k = 9]), into a wire
that is already a function of the others there (q21, q31 at 900; q0, q11, q25, q31 at 3,939;
q0, q31 later), or, after HO, into q24, N's lowest wire, beside [k = 9]. Into q24 the precision
is free: with [k >= 4] XORed there too (16,368 more x changed), the integer model's word with
re-solved angles (`w35_foldprec.py`, `anglelp.py solve`) keeps the margin, 58,803,292 units
against the record's 58,803,256, no failure. k0 or k1 there breaks 29 or 9 x with the file's
angles. The price is taking the flag back: after MAIN, [k >= 4] is a function of the outputs on
every x, but its smallest support found is 24 of them (y3 to y25 and a remainder bit): the
whole quotient, because the flag only moves N by one unit and only the full N tells which.
The base's parked flags are cheap to take back because they cover 12 and 48 inputs. So this
route agrees with the invsqrt lane's DRY (18:03: the second fold over 38).

## What it says about the lead

The map supports the invsqrt lane's price of the 36th wire rather than a near-free 35: outside 32
free stretches, every stretch at 36 is a carry row at its top or MAIN's full field, and the only
wires that are functions of the others there are either carries (the row game) or deep
functions of the whole state (END, MAIN). A 35-wide base at the base's C to 0.08 Toffolis would
need nearly every one of the 393 other stretches free, which the instruction stream does not
offer. No public invsqrt has ever run below 36 qubits: the catalogue's 157 invsqrt circuits
(manwithacat's manifest, Dec 3) start at 36 (ten files, the base the cheapest) and our measured
set (`public_scores.tsv`) likewise. So either 10th place's score comes from another combination (their DQI or dfthcsos
differing from ours), or their circuit is not a relayout of this one. The rewrites that could
still make 35 pay (MAIN's 23-wire field with tracked carries, the undo rows on 2 scratch wires,
END's router) are the invsqrt lane's.
