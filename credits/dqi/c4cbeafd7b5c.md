# c4cbeafd7b5c — Almond Labs' rewrites of ThemBones' file A (901 qubits)

- **File**: `data/public/dqi/c4cbeafd7b5c.kmb`, 672,573,560 bytes
- **SHA-256**: `c4cbeafd7b5ccb1febd0b77b9942d6e8800a628d2afe1bcee0f1083c1cff44ba`
- **Author**: Almond Labs (Kaggle `almondlabs`)
- **Source**: https://www.kaggle.com/code/almondlabs/almond-labs-qcc-31-70105-demonstrable-advantage (version 1, published 2026-11-20 23:57; path `submission.zip:dqi.kmb`), as credited by the catalogue. Our bytes: https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits, `circuits/dqi/c4cbeafd7b5c.kmb` (dataset updated 2026-12-03 03:35 UTC), retrieved 2026-12-03 UTC through `tools/kfetch`.
- **License**: Apache-2.0. Stated where: The catalogue's `licence_evidence` for the source it credits: "https://www.kaggle.com/code/almondlabs/almond-labs-qcc-31-70105-demonstrable-advantage: notebook public; page footer read 2026-11-21: released under the Apache 2.0 open source license (confirmed per notebook by the owner flag)". We did not open that page ourselves (the Kaggle API returns no licence for a notebook); the catalogue dataset we took the bytes from has licence field `apache-2.0` (Kaggle API, read by us 2026-12-03) and admits only circuits whose source it confirmed as Apache 2.0.
- **Use**: studied and measured, reference only
- **Measured**: Q 901, Toffoli 343,806.3 per shot (373,287 as written), 0 failed shots (0 value, 0 phase), cost 332,483,520,236, 73.506x the reference (rung 1: `vqk verify dqi`, 102,400 shots of our draw, default salt; `runs/dqi/public/c4cbeafd7b5c/verify.json`, no ledger entry); the catalogue lists 332,483,756,261 at zero failures and 332,801,791,237 expected over its salt sweep (48-draw sweep)
- **What it is**: ThemBones' decoder with a liveness and value-numbering rewriter: products held on proved-zero idle wires, CCX pairs merged. Same tagged stages as 2c043a9afc55; 192 fewer Toffolis a shot.
