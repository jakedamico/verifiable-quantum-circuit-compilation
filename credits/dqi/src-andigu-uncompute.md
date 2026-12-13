# src-andigu-uncompute — Gu, Kemeny, Yelin, Lukin: the BM decoder repository

- **File**: `data/public/_src/github/andigu/uncompute/` (322 MB clone; `tasks/dqi-reed-solomon/circuits/discovered/`)
- **SHA-256**: git commit `64b5a13aa249f1360846657392e6c66817b26d0f` (2026-10-15)
- **Author**: Andi Gu, Alek Kemeny, Susanne Yelin, Mikhail Lukin (arXiv 2610.22367)
- **Source**: https://github.com/andigu/uncompute, cloned 2026-12-03 (`git clone --depth 1`)
- **License**: Apache-2.0, `LICENSE` file at the repository root
- **Use**: fetched for reference; not run, nothing measured: the DQI circuit is `circuit.ops.xz` in the authors' own format, not kickmix
- **Measured**: nothing. research.md quotes Q 1,837 and 442,397 Toffolis from the repository
- **What it is**: the documented source of the two-bank Berlekamp-Massey decoder and its arithmetic kernels (research.md section 5).
- **Use (lane dqi2, Dec 3)**: the 42 as 14 products over GF(4) (5 rational places and 3 quadratic places of the line, 3 Toffolis a product) is the construction of its `tasks/dqi-reed-solomon/circuits/discovered/gen_constants.py`; `gen/dqi/kernels/k42_gf4.tbl` is the same construction computed by `docs/dqi/tools/kern_tables.py`, proved by `gen_dqi_kern check`. No table of theirs is copied
