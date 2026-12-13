# b7ca9bce749d — SomeJoint's q26 892-qubit decoder (Nov 1)

- **File**: `data/public/dqi/b7ca9bce749d.kmb`, 579,585,816 bytes
- **SHA-256**: `b7ca9bce749dcd049f94326446e90cad474b51e6e0abf81561fc37f261abf69b`
- **Author**: Agniv Banerjee (Kaggle `somejoint`). Core design, per the catalogue: SomeJoint (Agniv Banerjee): GPT-6 Astra Pro's q26 decoder round, with Claude putting SomeJoint's flag carry (after Ali Haydar Ozdag) on it and lowering the width ceiling to 892
- **Source**: https://www.kaggle.com/code/somejoint/quantum-circuits-23-85-local-gm-892-qubit-dqi (version 26, published 2026-11-01 16:58; path `submission.zip:dqi.kmb`), as credited by the catalogue. Our bytes: https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits, `circuits/dqi/b7ca9bce749d.kmb` (dataset updated 2026-12-03 03:35 UTC), retrieved 2026-12-03 UTC through `tools/kfetch`.
  Also in: https://www.kaggle.com/code/isabe11am00re/qcc-v49-submission
- **License**: Apache-2.0. Stated where: The catalogue's `licence_evidence` for the source it credits: "https://www.kaggle.com/code/somejoint/quantum-circuits-23-85-local-gm-892-qubit-dqi: notebook public; page footer read 2026-11-01: released under the Apache 2.0 open source license (confirmed per notebook by the owner flag)". We did not open that page ourselves (the Kaggle API returns no licence for a notebook); the catalogue dataset we took the bytes from has licence field `apache-2.0` (Kaggle API, read by us 2026-12-03) and admits only circuits whose source it confirmed as Apache 2.0.
- **Use**: studied and measured, reference only
- **Measured**: Q 892, Toffoli 402,771.9 per shot (457,906 as written), 0 failed shots (0 value, 0 phase), cost 381,764,586,858, 64.017x the reference (rung 1: `vqk verify dqi`, 102,400 shots of our draw, default salt; `runs/dqi/public/b7ca9bce749d/verify.json`, no ledger entry); the catalogue lists 381,764,565,911 at zero failures and 382,020,234,789 expected over its salt sweep (48-draw sweep)
- **What it is**: Completed coefficient return in the reverse extraction, matched normalization, shared trace repayment, flag carry.
