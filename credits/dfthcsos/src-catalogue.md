# src-catalogue — "VQCC public circuits (Apache-2.0)": the catalogue of public circuits and its manifest

- **File**: `data/public/_src/dataset/manwithacat/vqcc-apache-public-circuits/` (fetched in part: `manifest.csv`, 988,182 bytes;
  `NOTICE`; `vqcc_picks.py` (not run); `parts/*.csv`, `parts/assembly_best.json`; `structure/index.csv`;
  `leaderboard/leaderboard_summary.csv`; 22 of its 523 `circuits/chemistry/<sha12>/` families)
- **SHA-256**: `manifest.csv` `8b87d88d1be0ee0a73c498e46c0b341b0973e492d6b305387e56bc7e96bed651`
- **Author**: manwithacat (Kaggle `manwithacat`); its description says it was assembled with Claude under the author's direction.
  Each circuit in it belongs to the author its manifest row names
- **Source**: https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits (dataset files dated 2026-12-03 03:35 to 03:37 UTC),
  retrieved 2026-12-02 (local; 2026-12-03 UTC). Also in: none
- **License**: Apache-2.0, stated in the dataset's Kaggle licence field (`apache-2.0`, read with `kaggle datasets metadata`) and its
  `NOTICE`. Per circuit, `licence_evidence` in `manifest.csv` quotes the source notebook's page footer; we did not open those pages
- **Use**: studied and measured, reference only. Its family hash definition is the candidate id used in `data/public/dfthcsos/`
- **Measured**: the 22 chemistry families we scored reproduce its `local_task_score` to 1e-12 relative (rungs 1 and 3, ledger ids in
  `docs/dfthcsos/public.md` section 3). The other 501 are its numbers, not ours
- **What it is**: every `dfthcsos` family, `dqi.kmb` and `invsqrt.kmb` found in the output of a public Apache-2.0 notebook since
  Oct 26, unchanged, with shape, cost, source notebook and first-seen date per family, and for chemistry the loaders, word tables and
  factorizations as separate parts. It scans notebooks only: files first published in a dataset (Aaron Flouro's bundle) are credited
  to the first notebook that republished them. One date in it is inconsistent (`4f6de86b7d57`, `docs/dfthcsos/public.md` section 4).
