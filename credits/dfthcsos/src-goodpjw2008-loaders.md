# src-goodpjw2008-loaders — "QCC | Shorter Chemistry Loaders": the loader design stage A follows (and maoxin123's layout and method)

- **File**: `data/public/_src/kernel/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285/source/qcc-shorter-chemistry-loaders-lb-33-62285.ipynb`,
  947,991 bytes (the notebook source, fetched through `kfetch`)
- **SHA-256**: `f1352a6cbb214797a57bcc55cc6f2cc8e4ede4bcc8b84914ab85750210e51e6e`
- **Author**: goodpjw2008 (Kaggle `goodpjw2008`). The notebook credits maoxin123 (Kaggle) for the loader layout it keeps
  ("feature cache, 4-bit low split, special columns, measured uncomputation") and for a short note on the method (matroid
  parity, a Walsh-Hadamard transform over fan-outs), which we have not read
- **Source**: https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285 (version 50), retrieved
  2026-12-03 (local; 2026-12-04 UTC)
- **License**: Apache-2.0, as for this notebook's output in `2464e562c0c9.md` (the catalogue's evidence: notebook public,
  page footer "released under the Apache 2.0 open source license"); Kaggle releases public notebooks under Apache-2.0
- **Use**: read as text only (never executed; `python -I` to print cells 1 and 5's markdown and strings). Built on its
  *description*, in our own code: lane dqi2's stage A at 14 low points (`gen/dfthcsos/solve/stagea.h`,
  `gen/dfthcsos/sat_stagea.cc`, `docs/dfthcsos/tools/stagea_dump.py`, `gen_dfthcsos_sat_kills --order`) takes its layout:
  two special low columns left to a point stage, the other 14 covered by blocks of 8 outputs, and a zero low column in
  block 2 made from block 1's products and dead words (cell 1, "Dead words", item 2), which our kills between groups
  (`gen/dfthcsos/solve/kills.h`) reach with dead cells as free unknowns. The fan-outs of a relation space are found here
  by kernels over the low vectors, the same count the credited Walsh-Hadamard note makes. Nothing of its code is used
- **Use (lane dfthcsos2, the point stage; Dec 4)**: its *data* and its *description*, in our own code. Cell 5's compact
  loaders (the base85 block with SHA-256 `112333d2d868d360876d9c31367cbccb61bf6926f7267849b760ee9f3923fa98`, their
  relation loaders 2, 3, 4, 6, 8, 9, 10, 12, 13, 14) are read as data by our reader `docs/dfthcsos/tools/gpj_decode.py`,
  written from the format the cell's text describes (maoxin123's layout: 99 features, 68 bank, 6 low and 8 mixed ANDs);
  decoded, all ten reproduce the batch differences of their table (`a4db36c3dbf7.md`) at every address. Their special
  columns are then instances for our point-stage solver (`docs/dfthcsos/tools/point_column.py`,
  `gen/dfthcsos/point_stage.cc`, `docs/dfthcsos/tools/point_check.py`), which follows cells 0 and 1's description of
  their search (bank groups sharing one shift, lists of groups seeded with easy banks, disjoint triples with an odd bank
  at the XOR of three, the last groups by label) with our own algebra and algorithms; their known answers test it and
  nothing of theirs is emitted
- **Measured with it** (lane-dqi2.md, "STAGE A"): on dfthcsos's dealt table `flouro_dealt_k8l7_s34_rel.npy`, loader 8 at
  14 points, 130 products (46 + 42 + 42) against our group law's 138; on Flouro's own words 134
