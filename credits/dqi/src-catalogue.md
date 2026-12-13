# src-catalogue — the catalogue of public circuits (manwithacat/vqcc-apache-public-circuits)

- **File**: `data/public/_src/dataset/manwithacat/vqcc-apache-public-circuits/` (`manifest.csv`, 988,182 bytes; `structure/`, `regions/index.csv`; the DQI circuits we took are listed one by one in `credits/dqi/<sha12>.md`)
- **SHA-256**: not a single file; each circuit's SHA-256 is in its own entry and in `data/public/dqi/index.tsv`
- **Author**: James Barlow (Kaggle `manwithacat`), "assembled with Claude (Anthropic) under the author's direction"; every circuit belongs to the author its manifest row names
- **Source**: https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits (updated 2026-12-03 03:35 UTC), retrieved 2026-12-03 04:12 to 04:25 UTC through `tools/kfetch`
- **License**: Apache-2.0, stated in the dataset's licence field (Kaggle API `datasets metadata`, read by us) and its title. Its NOTICE reproduces Syed Asad Ali's notice. It admits a circuit only if its curator read "released under the Apache 2.0 open source license" on the source notebook's page; that reading is recorded per row in `licence_evidence`
- **Use**: studied and measured, reference only. Source of 29 of our 32 DQI files, of the frontier history in `docs/dqi/public.md` section 4, and of the lineage notes quoted there
- **Measured**: every zero-failure DQI cost in its manifest that we re-measured (31 files, rung 1) agrees with ours to 1.1 parts in 100,000
- **What it is**: one row per distinct public circuit: SHA-256, source notebook, licence evidence, cost on the official verifier at the default salt, expected DQI cost over 48 or 96 salts, lineage and "what changed" notes; region sidecars and structure cards for files that carry tags. 166 DQI rows, the last dated Nov 30.
