# src-alexchilton-salt-notebook — "33.62 LB | Which Circuits Survive Private Salt?"

- **File**: `data/public/_src/kernel/alexchilton/33-62-lb-which-circuits-survive-private-salt/source/` (the notebook)
- **SHA-256**: not recorded (notebook text)
- **Author**: Alex Chilton (Kaggle `alexchilton`)
- **Source**: https://www.kaggle.com/code/alexchilton/33-62-lb-which-circuits-survive-private-salt (run 2026-12-03 02:19 UTC), retrieved 2026-12-03
- **License**: Apache-2.0 by Kaggle's notebook footer per the catalogue's practice; not opened by us
- **Use**: studied, reference only
- **Measured**: its statement that `3fb3bafb43fe` has one failed shot at the default salt and none on the public board (board cost 305,022,958,244) is consistent with our rung 3 (0, 1, 1 failed shots on three salts)
- **What it is**: a running log of which public file is best per task, with board costs read back from public scores, and the observation that near-identical DQI files are re-published with a new hash to get a new draw.
