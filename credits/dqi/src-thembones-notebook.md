# src-thembones-notebook — team ThemBones' description of their 901-qubit decoder

- **File**: `data/public/_src/kernel/danishlynxthembones/gift-from-thembones-vqcc-31-67924/source/gift-from-thembones-vqcc-31-67924.ipynb`
- **SHA-256**: not recorded (notebook text; its circuit is `2c043a9afc55`)
- **Author**: Danish Ali and team ThemBones (Kaggle `danishlynxthembones`)
- **Source**: https://www.kaggle.com/code/danishlynxthembones/gift-from-thembones-vqcc-31-67924, fetched 2026-12-03 by another research agent into the shared cache
- **License**: Apache-2.0, stated in the notebook's text (it offers its generators to the sponsor "under Apache-2.0") and by Kaggle's notebook footer per the catalogue; not opened by us
- **Use**: studied, reference only
- **Measured**: its claims for file A (901 qubits, 343,998.0 Toffolis a shot, at most 371,577, cost 3.326690e11, zero errors on two salts) match our rung 1 on `2c043a9afc55`: 343,998.0, 371,577, 332,668,891,648, zero errors
- **What it is**: section 8.2 describes the decoder (projective finish with CRT closing, cached 12-bit inverses, one product serving two terms, direct-product kernels from flip-graph searches, measured quotient heads, wires re-assigned through proved-zero intervals) and section 5 the "re-roll tickets": the same gates with one trailing INFO_TAG, to change the hash and so the verifier's draw.
