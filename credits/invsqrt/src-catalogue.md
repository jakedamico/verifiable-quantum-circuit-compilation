# src-catalogue — the public circuit catalogue (every public invsqrt file, with lineage)

- **File**: `data/public/_src/dataset/manwithacat/vqcc-apache-public-circuits/` (`manifest.csv`, 988,182 bytes; `structure/index.csv`; `circuits/invsqrt/*.kmb`, 156 files)
- **SHA-256**: not a single file; each circuit's SHA-256 is its row in `manifest.csv` and was re-computed here (`docs/invsqrt/tools/collect.py` reports any mismatch; there was none)
- **Author**: James Barlow (Kaggle `manwithacat`); every circuit keeps its own author, named per row
- **Source**: https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits (dataset as updated 2026-12-03 03:35 UTC), retrieved 2026-12-03 04:12 UTC
- **License**: Apache-2.0, stated in the dataset's license field (`License(s): apache-2.0` from the Kaggle CLI) and in its `NOTICE` ("Unchanged copies of public Apache-2.0 competition circuits"); per circuit the `licence` and `licence_evidence` columns
- **Use**: studied and measured, reference only. Our copies of all 156 invsqrt files, their first-seen times, the claimed costs and the lineage notes in `docs/invsqrt/public.md` come from here
- **Measured**: all 156 invsqrt files pass our verifier on every x (rung 1); our costs agree with the catalogue's official-verifier costs to within 0.6 cost units (the shot noise of the Toffoli mean); see `docs/invsqrt/public_scores.tsv`
- **What it is**: a census of public circuits for the three tasks: SHA-256, author, source notebook and version, release time, the maintainer's own official-verifier cost, license evidence, and for each file its parent and the kind of change. Not a design.
