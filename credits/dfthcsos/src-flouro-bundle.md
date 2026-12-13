# src-flouro-bundle — "VQCC 33.62172 bundle": a whole submission, released Apache-2.0

- **File**: `data/public/_src/dataset/aaronflouro/vqcc-33-62172-bundle/vqcc-33-62172-bundle.zip.d/submission_zip.bin`
  (a zip of `invsqrt.kmb`, `dqi.kmb` and `dfthcsos/`), 78,043,054 bytes; `NOTICE.txt`, 1,717 bytes
- **SHA-256**: `submission_zip.bin` `8ad8ecbd7ce0f61abeaaae849d93c7ce86a9a7ac509bf2d6f2321f3eca1a5d01` (the value its NOTICE states for
  `submission.zip`); `NOTICE.txt` `5180d86561d996cbd5fcaca7e6a9968f03a1aea1a3a245cee823d0e54715c29f`
- **Author**: Aaron Flouro and team (Kaggle `aaronflouro`). The NOTICE credits, for chemistry: goodpjw2008 (the dead-word block
  synthesis they re-implemented) and a ThemBones-lineage parent table
- **Source**: https://www.kaggle.com/datasets/aaronflouro/vqcc-33-62172-bundle (files dated 2026-12-02 17:24 UTC), retrieved
  2026-12-02. Also in: the notebook https://www.kaggle.com/code/aaronflouro/pushing-the-limits-bundle-apache-2-0 (not opened)
- **License**: Apache-2.0, stated in the dataset's Kaggle licence field (the CLI prints `License(s): apache-2.0`) and in `NOTICE.txt`
  ("released under Apache-2.0 ... Third-party components keep their original Apache-2.0 notices and attributions")
- **Use**: its `dfthcsos/` is candidate `a6f864cf6dea` (`credits/dfthcsos/a6f864cf6dea.md`), which `gen/dfthcsos/base.cc` builds on: the dfthcsos base since 2026-12-03. The invsqrt and dqi files: not used by the dfthcsos lanes
- **Measured**: chemistry only: cost 244,318,102.78, 13.7346x the reference (rung 3, ledger id 20261202-233946-dfa7); the NOTICE
  claims 244,318,102.78, lambda_eff 46.865644, Q 405, T 12,872. The invsqrt and dqi files were not touched by this agent
- **What it is**: the team's 33.62172 board submission. For chemistry: their own (9,127,45) 7-bit table ("69 relations") and 15
  loaders at 3,225 Toffolis a pass, built with "piggybacked-hi4 / d=3 three-point / progressive loader compilers, a D_pts-window
  invariance search, and a native-W re-solve at frozen words" (NOTICE). Netlists and weights only; no generator code.
