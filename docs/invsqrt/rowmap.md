# The row map of the base (`19ac00a3612d`)

What every forward stage of the base does, row by row, read from its instructions. Made
for two uses: the model lane (`invsqrt2`) gets each row's operands, order and bits without
reading 35,426 instructions; and a patch on the base (`gen/invsqrt/base.cc`) can name a
row by its instruction range.

    scripts/build.sh clang
    build/clang-release/gen_invsqrt_pubscan data/public/invsqrt/19ac00a3612d.kmb runs/invsqrt/xscan/19ac00a3612d --steps 32 --inputs common
    .venv/bin/python -I docs/invsqrt/tools/rowmap.py runs/invsqrt/xscan/19ac00a3612d docs/invsqrt/tools/cuts_19ac00a3612d.json [--phase NAME] [--tsv]

The listings below are that command's output for the forward phases, unedited. `--tsv`
gives one line per Toffoli for other tools; the undo phases print as well (an undo row
comes out as several clusters, one per stretch in which a carry is held).

## How to read a row

`q15 q6 > q22` is a Toffoli with controls q15, q6 onto q22. A target in `[brackets]` is a
data wire (it is not measured again in the phase); any other target is a scratch wire
holding a carry until its measurement. `ctl` is the wire that conditionally complements
the row's window just before the row (the previous quotient digit: add or subtract).
`bits` are the measurement bits the row writes: the debts its undo row repays.

A plain row of a division by the 7-wire divisor d (q15 low to q21 high) is

    q15 b0 > c1;  q16 b1 > c2;  ...  q21 b6 > c7;  c7 h > [t]

seven full-adder stages (each: `CX c a; CX c b; CCX a b c'; CX c b; CX c a; CX c c';
CX a b; CX c b`, then `HMR c` once c' exists, with the carry-in of stage 0 on a data
wire) and one Toffoli that carries into the top wire t, which becomes the next quotient
digit. The carries alternate on two scratch wires. Before and after the adder every
window wire w gets `CX ctl w; X w`. Each row's window sits one wire lower than the row
before: the wire order of the field, low to high in the last full row, is q24, q29, q25,
q31, q0, q1, ..., q14, q26, q23, q30, q35, q34.

## What the stages are

| Stage | Rows | Toffolis | What the rows show |
|---|---:|---:|---|
| ROOT | 7 | 35 | a digit recurrence whose subtrahend grows by one wire a row (2, 3, 4, 5, 6, 8, 7 Toffolis): the square root, one Toffoli a carry |
| CENTRE | 1 | 9 | one row of 9 |
| DIV1 | 17 | 150 | rows 1 to 6 (10, 11, 10, 10, 11, 11): the root continued, the subtrahend still growing (it reaches q12 to q21 and the carry-in wire). Rows 7 to 17 (13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 2): a **truncation triangle**: each row loses the lowest wire of the subtrahend, and in rows 7 to 16 the first Toffoli is a product of the previous digit and a subtrahend wire the row no longer adds, one or two below the lowest it keeps (`q8 q10`, `q7 q10`, `q6 q11`, `q5 q12`, ...); the product goes in as the carry |
| DIV2 | 19 | 139 | rows 1 to 10: ten full rows of 8 on d. Row 11: 7 (d without q15). Rows 12 to 18 (8, 7, 6, 5, 4, 3, 2): a triangle with product carries (`q4 q15`, `q3 q15`, `q2 q16`, `q1 q17`, `q0 q18`, `q31 q19`, `q25 q20`). Row 19: 17 Toffolis that are not a division row: products of pairs of digit wires (`q5 q6`, `q8 q9`) and two short additions; the first of the higher-order terms |
| HO | 8 | 57 | row 1: 23 Toffolis, additions of 6-wire terms with two products of adjacent wires (`q9 q10`, `q14 q13`): squares. Rows 2 to 4: three additions of 5 or 6. Rows 5 to 8 (5, 3, 6, 3): products of divisor wires written onto the top wires of the field (`q26 q16 > [q23]`, `q15 q17 > [q30]`, `q16 q18 > [q35]`, `q17 q19 > [q34]`), two 3-Toffoli chains ending on q24, one row of 6 on d: the main division's first digits made from the divisor directly, which is why q34 and q35 are functions of the divisor and q30 (headroom.md 1.6) |
| MAIN | 24 | 171 | rows 1 to 4 (7, 3, 9, 3 = 22): two rows of the division with two 3-Toffoli chains ending on q24 between them. Rows 5 to 19: **fifteen full rows of 8**. Rows 20 to 24 (7, 7, 6, 5, 4): a triangle; rows 21 to 23 start with the product of the last digit and the divisor wire the row has just lost (`q3 q16`, `q2 q17`, `q1 q18`); row 24 writes two digits |

Three things follow for anyone changing the arithmetic:

- **A triangle is what a division does when the field has no wire left below its
  window.** In MAIN's rows 5 to 19 the window slides down one wire a row; from row 20 the
  lowest window wire stays q24 and the divisor loses a wire instead. The number of full
  rows is the number of wires the field has below the first window, so it is tied to Q.
- **Each product carry is one Toffoli forward** (and one carry more in the row's undo).
  There are 10 in DIV1, 7 in DIV2 and 3 in MAIN. They are natural single steps of a
  search over the arithmetic: each is worth about 2.5 Toffolis with its undo.
- **Every forward row pays exactly one Toffoli a carry**, with each carry measured as
  soon as the next exists. What the undo pays per row is in
  `docs/invsqrt/lane-invsqrt.md` (the row game).

A row and its undo row can be proved as a pair, on every input and every outcome pattern:

    build/clang-release/gen_invsqrt_blockcheck identity data/public/invsqrt/19ac00a3612d.kmb 8274:8386,14078:14665 --zero q22,q27,q34

(MAIN's row 17 with both complement layers, and its undo: 262,144 inputs, 9 outcomes
that steer control flow, 27 that only set a phase; identity, 18.25 expected Toffolis,
between 16 and 20.)

## The listings

```
## ROOT: instructions 860 to 1569, 7 rows, 35.00 Toffolis a shot
1	881	892	2 / 2.00	ctl -	bits b1630..b1631	q19 q18 > q31; q20 q31 > q29
2	914	946	3 / 3.00	ctl q21	bits b1632..b1634	q31 q17 > q29; q21 q18 > q25; q19 q25 > q23
3	982	1029	4 / 4.00	ctl q20	bits b1635..b1638	q31 q15 > q29; q20 q16 > q25; q21 q17 > q23; q18 q23 > q27
4	1071	1133	5 / 5.00	ctl q19	bits b1639..b1643	q31 q13 > q29; q19 q14 > q25; q20 q15 > q23; q21 q16 > q27; q17 q27 > q22
5	1181	1258	6 / 6.00	ctl q18	bits b1644..b1649	q31 q11 > q29; q18 q12 > q25; q19 q13 > q23; q20 q14 > q27; q21 q15 > q22; q16 q22 > q24
6	1312	1464	8 / 8.00	ctl q17	bits b1650..b1656	q31 q9 > q29; q17 q10 > q25; q18 q11 > q23; q19 q12 > q27; q20 q13 > q22; q21 q14 > q24; q15 q24 > q34; q31 q7 > [q29]
7	1470	1562	7 / 7.00	ctl q16	bits b1657..b1663	q16 q8 > q25; q17 q9 > q23; q18 q10 > q27; q19 q11 > q22; q20 q12 > q24; q21 q13 > q34; q14 q34 > q35
```

```
## CENTRE: instructions 1570 to 1809, 1 rows, 9.00 Toffolis a shot
1	1635	1761	9 / 9.00	ctl q15	bits b1665..b1673	q15 q5 > q31; q15 q6 > q29; q16 q7 > q25; q17 q8 > q23; q18 q9 > q27; q19 q10 > q22; q20 q11 > q24; q21 q12 > q34; q13 q34 > q35
```

```
## DIV1: instructions 1810 to 3929, 17 rows, 150.00 Toffolis a shot
1	1831	1918	10 / 10.00	ctl q14	bits b19..b27	q31 q3 > q29; q14 q4 > q25; q15 q5 > q29; q16 q6 > q25; q17 q7 > q29; q18 q8 > q25; q19 q9 > q29; q20 q10 > q25; q21 q11 > q29; q29 q12 > [q13]
2	1976	2072	11 / 11.00	ctl q13	bits b28..b37	q31 q1 > q29; q13 q2 > q25; q14 q3 > q29; q15 q4 > q25; q16 q5 > q29; q17 q6 > q25; q18 q7 > q29; q19 q8 > q25; q20 q9 > q29; q21 q10 > q25; q25 q11 > [q12]
3	2131	2217	10 / 10.00	ctl q12	bits b38..b46	q13 q1 > q29; q14 q2 > q23; q15 q3 > q29; q16 q4 > q23; q17 q5 > q29; q18 q6 > q23; q19 q7 > q29; q20 q8 > q23; q21 q9 > q29; q29 q10 > [q11]
4	2274	2360	10 / 10.00	ctl q11	bits b47..b55	q13 q0 > q27; q14 q1 > q22; q15 q2 > q27; q16 q3 > q22; q17 q4 > q27; q18 q5 > q22; q19 q6 > q27; q20 q7 > q22; q21 q8 > q27; q27 q9 > [q10]
5	2419	2514	11 / 11.00	ctl q10	bits b56..b65	q12 q25 > q22; q13 q31 > q24; q14 q0 > q22; q15 q1 > q24; q16 q2 > q22; q17 q3 > q24; q18 q4 > q22; q19 q5 > q24; q20 q6 > q22; q21 q7 > q24; q24 q8 > [q9]
6	2578	2673	11 / 11.00	ctl q9	bits b66..b75	q12 q29 > q24; q13 q25 > q22; q14 q31 > q24; q15 q0 > q22; q16 q1 > q24; q17 q2 > q22; q18 q3 > q24; q19 q4 > q22; q20 q5 > q24; q21 q6 > q22; q22 q7 > [q8]
7	2703	2879	13 / 13.00	ctl q9	bits b76..b1674	q8 q10 > q22; q11 q27 > q24; q12 q23 > q34; q13 q29 > q24; q14 q25 > q34; q15 q31 > q24; q16 q0 > q34; q17 q1 > q24; q18 q2 > q34; q19 q3 > q24; q20 q4 > q34; q21 q5 > q24; q24 q6 > [q7]
8	2885	3046	12 / 12.00	ctl q8	bits b87..b1675	q7 q10 > q22; q12 q27 > q24; q13 q23 > q34; q14 q29 > q24; q15 q25 > q34; q16 q31 > q24; q17 q0 > q34; q18 q1 > q24; q19 q2 > q34; q20 q3 > q24; q21 q4 > q34; q34 q5 > [q6]
9	3052	3198	11 / 11.00	ctl q7	bits b97..b1676	q6 q11 > q22; q13 q27 > q34; q14 q23 > q24; q15 q29 > q34; q16 q25 > q24; q17 q31 > q34; q18 q0 > q24; q19 q1 > q34; q20 q2 > q24; q21 q3 > q34; q34 q4 > [q5]
10	3204	3335	10 / 10.00	ctl q6	bits b106..b1677	q5 q12 > q22; q14 q27 > q34; q15 q23 > q24; q16 q29 > q34; q17 q25 > q24; q18 q31 > q34; q19 q0 > q24; q20 q1 > q34; q21 q2 > q24; q24 q3 > [q4]
11	3341	3457	9 / 9.00	ctl q5	bits b114..b1678	q4 q13 > q22; q15 q27 > q24; q16 q23 > q34; q17 q29 > q24; q18 q25 > q34; q19 q31 > q24; q20 q0 > q34; q21 q1 > q24; q24 q2 > [q3]
12	3464	3569	8 / 8.00	ctl q4	bits b121..b1679	q3 q14 > q22; q16 q27 > q24; q17 q23 > q34; q18 q29 > q24; q19 q25 > q34; q20 q31 > q24; q21 q0 > q34; q34 q1 > [q2]
13	3576	3664	7 / 7.00	ctl q3	bits b127..b1680	q2 q15 > q22; q17 q27 > q34; q18 q23 > q24; q19 q29 > q34; q20 q25 > q24; q21 q31 > q34; q34 q0 > [q1]
14	3670	3745	6 / 6.00	ctl q2	bits b132..b1681	q1 q16 > q22; q18 q27 > q34; q19 q23 > q24; q20 q29 > q34; q21 q25 > q24; q24 q31 > [q0]
15	3751	3813	5 / 5.00	ctl q1	bits b136..b1682	q0 q17 > q22; q19 q27 > q24; q20 q23 > q34; q21 q29 > q24; q24 q25 > [q31]
16	3819	3868	4 / 4.00	ctl q0	bits b139..b1683	q9 q18 > q22; q20 q27 > q24; q21 q23 > q34; q34 q29 > [q25]
17	3880	3894	2 / 2.00	ctl -	bits b141..b141	q21 q27 > q22; q22 q23 > [q29]
```

```
## DIV2: instructions 3930 to 5919, 19 rows, 139.00 Toffolis a shot
1	3963	4032	8 / 8.00	ctl q26	bits b145..b151	q15 q6 > q27; q16 q7 > q23; q17 q8 > q27; q18 q9 > q23; q19 q10 > q27; q20 q11 > q23; q21 q12 > q27; q27 q13 > [q14]
2	4075	4144	8 / 8.00	ctl q14	bits b152..b158	q15 q5 > q27; q16 q6 > q23; q17 q7 > q27; q18 q8 > q23; q19 q9 > q27; q20 q10 > q23; q21 q11 > q27; q27 q12 > [q13]
3	4187	4256	8 / 8.00	ctl q13	bits b159..b165	q15 q4 > q27; q16 q5 > q23; q17 q6 > q27; q18 q7 > q23; q19 q8 > q27; q20 q9 > q23; q21 q10 > q27; q27 q11 > [q12]
4	4299	4368	8 / 8.00	ctl q12	bits b166..b172	q15 q3 > q27; q16 q4 > q23; q17 q5 > q27; q18 q6 > q23; q19 q7 > q27; q20 q8 > q23; q21 q9 > q27; q27 q10 > [q11]
5	4411	4480	8 / 8.00	ctl q11	bits b173..b179	q15 q2 > q27; q16 q3 > q23; q17 q4 > q27; q18 q5 > q23; q19 q6 > q27; q20 q7 > q23; q21 q8 > q27; q27 q9 > [q10]
6	4523	4592	8 / 8.00	ctl q10	bits b180..b186	q15 q1 > q27; q16 q2 > q23; q17 q3 > q27; q18 q4 > q23; q19 q5 > q27; q20 q6 > q23; q21 q7 > q27; q27 q8 > [q9]
7	4635	4704	8 / 8.00	ctl q9	bits b187..b193	q15 q0 > q27; q16 q1 > q23; q17 q2 > q27; q18 q3 > q23; q19 q4 > q27; q20 q5 > q23; q21 q6 > q27; q27 q7 > [q8]
8	4747	4816	8 / 8.00	ctl q8	bits b194..b200	q15 q31 > q27; q16 q0 > q23; q17 q1 > q27; q18 q2 > q23; q19 q3 > q27; q20 q4 > q23; q21 q5 > q27; q27 q6 > [q7]
9	4859	4928	8 / 8.00	ctl q7	bits b201..b207	q15 q25 > q27; q16 q31 > q23; q17 q0 > q27; q18 q1 > q23; q19 q2 > q27; q20 q3 > q23; q21 q4 > q27; q27 q5 > [q6]
10	4969	5037	8 / 8.00	ctl q6	bits b208..b214	q15 q29 > q23; q16 q25 > q22; q17 q31 > q23; q18 q0 > q22; q19 q1 > q23; q20 q2 > q22; q21 q3 > q23; q23 q4 > [q5]
11	5076	5135	7 / 7.00	ctl q5	bits b215..b220	q16 q29 > q23; q17 q25 > q22; q18 q31 > q23; q19 q0 > q22; q20 q1 > q23; q21 q2 > q22; q22 q3 > [q4]
12	5153	5252	8 / 8.00	ctl q5	bits b221..b1684	q4 q15 > q22; q16 q27 > q23; q17 q29 > q34; q18 q25 > q23; q19 q31 > q34; q20 q0 > q23; q21 q1 > q34; q34 q2 > [q3]
13	5256	5342	7 / 7.00	ctl q4	bits b227..b1685	q3 q15 > q22; q17 q27 > q34; q18 q29 > q23; q19 q25 > q34; q20 q31 > q23; q21 q0 > q34; q34 q1 > [q2]
14	5346	5419	6 / 6.00	ctl q3	bits b232..b1686	q2 q16 > q22; q18 q27 > q34; q19 q29 > q23; q20 q25 > q34; q21 q31 > q23; q23 q0 > [q1]
15	5423	5483	5 / 5.00	ctl q2	bits b236..b1687	q1 q17 > q22; q19 q27 > q23; q20 q29 > q34; q21 q25 > q23; q23 q31 > [q0]
16	5487	5534	4 / 4.00	ctl q1	bits b239..b1688	q0 q18 > q22; q20 q27 > q23; q21 q29 > q34; q34 q25 > [q31]
17	5538	5572	3 / 3.00	ctl q34	bits b241..b1689	q31 q19 > q22; q21 q27 > q34; q34 q29 > [q25]
18	5576	5597	2 / 2.00	ctl q34	bits b1690..b1690	q25 q20 > q22; q22 q27 > [q29]
19	5646	5901	17 / 17.00	ctl q14	bits b243..b1692	q5 q6 > q27; q5 q29 > q34; q6 q25 > q23; q7 q31 > q34; q8 q0 > q23; q9 q1 > q34; q10 q2 > q22; q8 q9 > q34; q6 q29 > q23; q7 q25 > q24; q8 q31 > q23; q9 q0 > q24; q10 q1 > q23; q11 q2 > q24; q22 q3 > [q27]; q5 q6 > [q34]; q22 q34 > [q23]
```

```
## HO: instructions 5920 to 6649, 8 rows, 57.00 Toffolis a shot
1	5940	6254	23 / 23.00	ctl q13	bits b255..b1698	q7 q29 > q24; q8 q25 > q35; q9 q31 > q24; q10 q0 > q35; q11 q1 > q24; q12 q2 > q22; q9 q10 > q23; q10 q23 > q34; q9 q29 > q24; q23 q25 > q35; q10 q31 > q24; q11 q0 > q35; q34 q1 > q24; q14 q13 > q23; q23 q12 > q34; q34 q29 > q35; q23 q25 > q34; q26 q31 > q35; q35 q0 > q34; q34 q1 > q35; q24 q2 > q34; q22 q3 > q35; q27 q4 > [q24]
2	6291	6334	5 / 5.00	ctl q14	bits b274..b278	q11 q3 > q35; q12 q4 > q34; q13 q5 > q35; q14 q6 > q34; q34 q7 > q35
3	6344	6393	6 / 6.00	ctl q34	bits b279..b1699	q13 q24 > q35; q12 q3 > q34; q13 q4 > q27; q24 q5 > q34; q35 q6 > q27; q35 q7 > q34
4	6412	6447	6 / 6.00	ctl q14	bits b284..b289	q23 q8 > q35; q35 q9 > q34; q34 q10 > q35; q35 q11 > q34; q34 q12 > q35; q35 q13 > q34
5	6456	6502	5 / 5.00	ctl -	bits b1700..b1700	q14 q15 > q34; q26 q16 > [q23]; q15 q17 > [q30]; q16 q18 > [q35]; q17 q19 > [q34]
6	6522	6543	3 / 3.00	ctl -	bits b1701..b1702	q18 q34 > q27; q27 q19 > q22; q22 q20 > [q24]
7	6554	6606	6 / 6.00	ctl q24	bits b322..b326	q15 q13 > q27; q16 q14 > q22; q17 q26 > q27; q18 q23 > q22; q19 q30 > q27; q20 q35 > [q34]
8	6618	6644	3 / 3.00	ctl -	bits b1703..b1704	q18 q34 > q27; q19 q27 > q22; q20 q22 > [q24]
```

```
## MAIN: instructions 6650 to 9019, 24 rows, 171.00 Toffolis a shot
1	6660	6721	7 / 7.00	ctl q24	bits b327..b332	q15 q12 > q27; q16 q13 > q22; q17 q14 > q27; q18 q26 > q22; q19 q23 > q27; q20 q30 > q22; q21 q35 > [q34]
2	6730	6757	3 / 3.00	ctl -	bits b1705..b1706	q20 q19 > q22; q18 q34 > q27; q22 q27 > [q24]
3	6770	6861	9 / 9.00	ctl q24	bits b333..b339	q15 q11 > q22; q16 q12 > q27; q17 q13 > q22; q18 q14 > q27; q19 q26 > q22; q20 q23 > q27; q21 q30 > q22; q22 q35 > [q34]; q17 q19 > [q24]
4	6874	6911	3 / 3.00	ctl q21	bits b1707..b1708	q18 q17 > q22; q20 q17 > q27; q27 q22 > [q24]
5	6952	7021	8 / 8.00	ctl q34	bits b340..b346	q15 q10 > q22; q16 q11 > q27; q17 q12 > q22; q18 q13 > q27; q19 q14 > q22; q20 q26 > q27; q21 q23 > q22; q22 q30 > [q35]
6	7064	7133	8 / 8.00	ctl q35	bits b347..b353	q15 q9 > q22; q16 q10 > q27; q17 q11 > q22; q18 q12 > q27; q19 q13 > q22; q20 q14 > q27; q21 q26 > q22; q22 q23 > [q30]
7	7176	7245	8 / 8.00	ctl q30	bits b354..b360	q15 q8 > q22; q16 q9 > q27; q17 q10 > q22; q18 q11 > q27; q19 q12 > q22; q20 q13 > q27; q21 q14 > q22; q22 q26 > [q23]
8	7288	7357	8 / 8.00	ctl q23	bits b361..b367	q15 q7 > q22; q16 q8 > q27; q17 q9 > q22; q18 q10 > q27; q19 q11 > q22; q20 q12 > q27; q21 q13 > q22; q22 q14 > [q26]
9	7400	7469	8 / 8.00	ctl q26	bits b368..b374	q15 q6 > q22; q16 q7 > q27; q17 q8 > q22; q18 q9 > q27; q19 q10 > q22; q20 q11 > q27; q21 q12 > q22; q22 q13 > [q14]
10	7512	7581	8 / 8.00	ctl q14	bits b375..b381	q15 q5 > q22; q16 q6 > q27; q17 q7 > q22; q18 q8 > q27; q19 q9 > q22; q20 q10 > q27; q21 q11 > q22; q22 q12 > [q13]
11	7624	7693	8 / 8.00	ctl q13	bits b382..b388	q15 q4 > q22; q16 q5 > q27; q17 q6 > q22; q18 q7 > q27; q19 q8 > q22; q20 q9 > q27; q21 q10 > q22; q22 q11 > [q12]
12	7736	7805	8 / 8.00	ctl q12	bits b389..b395	q15 q3 > q22; q16 q4 > q27; q17 q5 > q22; q18 q6 > q27; q19 q7 > q22; q20 q8 > q27; q21 q9 > q22; q22 q10 > [q11]
13	7848	7917	8 / 8.00	ctl q11	bits b396..b402	q15 q2 > q22; q16 q3 > q27; q17 q4 > q22; q18 q5 > q27; q19 q6 > q22; q20 q7 > q27; q21 q8 > q22; q22 q9 > [q10]
14	7960	8029	8 / 8.00	ctl q10	bits b403..b409	q15 q1 > q22; q16 q2 > q27; q17 q3 > q22; q18 q4 > q27; q19 q5 > q22; q20 q6 > q27; q21 q7 > q22; q22 q8 > [q9]
15	8072	8141	8 / 8.00	ctl q9	bits b410..b416	q15 q0 > q22; q16 q1 > q27; q17 q2 > q22; q18 q3 > q27; q19 q4 > q22; q20 q5 > q27; q21 q6 > q22; q22 q7 > [q8]
16	8184	8253	8 / 8.00	ctl q8	bits b417..b423	q15 q31 > q22; q16 q0 > q27; q17 q1 > q22; q18 q2 > q27; q19 q3 > q22; q20 q4 > q27; q21 q5 > q22; q22 q6 > [q7]
17	8296	8365	8 / 8.00	ctl q7	bits b424..b430	q15 q25 > q22; q16 q31 > q27; q17 q0 > q22; q18 q1 > q27; q19 q2 > q22; q20 q3 > q27; q21 q4 > q22; q22 q5 > [q6]
18	8408	8477	8 / 8.00	ctl q6	bits b431..b437	q15 q29 > q22; q16 q25 > q27; q17 q31 > q22; q18 q0 > q27; q19 q1 > q22; q20 q2 > q27; q21 q3 > q22; q22 q4 > [q5]
19	8518	8586	8 / 8.00	ctl q5	bits b438..b444	q15 q24 > q22; q16 q29 > q27; q17 q25 > q22; q18 q31 > q27; q19 q0 > q22; q20 q1 > q27; q21 q2 > q22; q22 q3 > [q4]
20	8624	8683	7 / 7.00	ctl q4	bits b445..b450	q16 q24 > q22; q17 q29 > q27; q18 q25 > q22; q19 q31 > q27; q20 q0 > q22; q21 q1 > q27; q27 q2 > [q3]
21	8718	8782	7 / 7.00	ctl q3	bits b1709..b455	q3 q16 > q27; q17 q24 > q22; q18 q29 > q27; q19 q25 > q22; q20 q31 > q27; q21 q0 > q22; q22 q1 > [q2]
22	8812	8868	6 / 6.00	ctl q2	bits b1710..b459	q2 q17 > q22; q18 q24 > q27; q19 q29 > q22; q20 q25 > q27; q21 q31 > q22; q22 q0 > [q1]
23	8895	8945	5 / 5.00	ctl q2	bits b1711..b462	q1 q18 > q22; q19 q24 > q27; q20 q29 > q22; q21 q25 > q27; q27 q31 > [q0]
24	8966	9005	4 / 4.00	ctl q1	bits b463..b464	q20 q24 > q27; q21 q29 > q22; q22 q25 > [q31]; q21 q29 > [q25]
```

