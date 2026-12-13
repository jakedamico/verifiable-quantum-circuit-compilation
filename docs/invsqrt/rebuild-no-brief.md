# invsqrt: no full-rebuild brief (Dec 3)

Jake asked for full-rebuild briefs to launch when his usage resets (Dec 3, evening), and for
invsqrt "a brief only if you can name a mechanism that beats the 36-qubit record's floor; if you
can't, a short 'no brief' note with the reasons". I cannot name one. This is the note.

## The number a rebuild would have to beat

The base is the public record `19ac00a3612d`, held by our generator (`gen/invsqrt/base.cc`):
**60,127.78** = Q 36 × C 1,670.2 (1,433.24 Toffolis a shot + 33 rotations at 28.59 T each, /4),
34.54× the reference (rung 3, ledger `20261202-232454-4298`). One qubit is worth 46.4 Toffolis;
one Toffoli a shot is 0.06% of the cost. A 3% gain on invsqrt is 1% on the board.

## Why no design outside the family can win

`docs/invsqrt/headroom.md` §3.3 priced six redesigns from first principles, each at its most
generous: Newton on a seed (+95%), table + Horner (+56%, measured at 62 qubits), a direct digit
recurrence for 1/√n (+77%), the root to full precision then a division (+53%), the long root as
the divisor (+53%), an out-of-place word with a measured undo (+6% on an erasure price that does
not hold; in practice the 62-qubit line). research.md's list (Newton, Horner, wide tables,
CORDIC, digit recurrences) is closed by the same arithmetic: **the cost is Q × C, and any design
that holds a second wide register must save 46.4 Toffolis for every wire of it, while the whole
forward pass of the record is 607.** The floors (§2) say what is left at 36 wires: the record
consumes x in place (Q ≥ 48 for anything that keeps x), its 36 = 7 (divisor) + 3 (exponent) + 24
(field) + 2 (carries), and each term has an argued floor at this precision.

A mechanism that beat the record would have to compute and apply a 26-bit phase word while
holding less than divisor + exponent + whole quotient at once, without a second register. None
of the known ways to do that exists for this function: a digit recurrence needs its quotient
digits to undo itself (the remainder that would determine them is overwritten); the phase is
not a low-degree function of x's bits (it would need of the order of 2^22 rotations without
Toffolis, §2.3); kickmix has no H gate, so phase-gradient additions are out (research.md).

## Why the family is closed too (Dec 3, with evidence)

Two lanes spent Dec 3 on every in-family lever the map priced. Each closure is in the lane notes
with its measurement:

| Lever | Priced at | Closed by | Where |
|---|---|---|---|
| The undo's rows (86-Toffoli premium) | up to −5.2% | the exact pebbling game: the base's rows are its optimum on 3 scratch wires; forward rows at one Toffoli a carry | `docs/invsqrt/lane-invsqrt.md`, "What is closed" |
| Transplants from the 37- and 39-qubit public files | | every cheaper stretch holds more wires | same |
| The higher-order block, forward and undo | −3 to −9 Toffoli-eq | pairs to 13 is not injective (73 collisions); pairs to 14 costs +13.5 against −5 to −9 | `lane-invsqrt.md` (13:52, 13:56); `docs/invsqrt/model.md` §7, §9 |
| The arithmetic's settings (rows, guard bits, m, window) | 1 to 3% | the exact integer model on every x: no step removes a row, a rotation or a wire with the record's block | `docs/invsqrt/lane-invsqrt2.md`; `model.md` §6 to §8 |
| DIV1 and MAIN's carry rules | up to 3.5 Toffoli-eq | the record's one-AND rule is the best of 3,152 at its price | `lane-invsqrt2.md`; `model.md` §9 to §10 |
| END and NORM | | fused designs at their wire budgets; paying END's stage 1 once needs 5 more wires | `lane-invsqrt2.md` |
| Rotations | 1.1% at most | the record's angles are optimal for its word (the LP); window 35 dead with the record's block | `lane-invsqrt2.md` M2, `model.md` |
| 35 qubits (the 10th team's 33.94019 fits our files plus 35 × 1,670.28) | +2.7% | remaking the field's top bit at least about 45 Toffolis a shot (MAIN alone), a second fold of k over 38, against a break-even of 47.7 and a kill line of +20; the map of every 36-live stretch | `lane-invsqrt.md`, "35 qubits, re-checked"; `docs/invsqrt/w35-map.md` |

The 10th team's number is weaker evidence than it looks: a re-draw of the public DQI best moves a
team's score by up to about 0.85%, which moves the implied invsqrt cost by about ±30 (the
invsqrt lane, Dec 3 17:50). It is consistent with a 35-qubit circuit and with other things.

## What would change this

- A public invsqrt file under the base (the daily sweep, `tools/pubnew --task invsqrt`, which the
  integrator runs): it becomes the base and the family reopens on it at once.
- A concrete mechanism for any of the four terms of 36 = 7 + 3 + 24 + 2 that does not hold a
  second register, priced on the model (`gen/invsqrt/imodel.h`, `docs/invsqrt/tools/hoscore.py`,
  `rowprice.py`) before anything is built. The tools to test one in a day are on `main`: the
  base generator (`gen/invsqrt/base.cc`, patches on `kit/replay.h`), the integer model of the
  record on every x, the block prover (`gen_invsqrt_blockcheck`), the pebbling game table, the
  live-wire map (`w35_idle.py`).

Until then a lane on invsqrt buys nothing a lane elsewhere would not buy more of.
