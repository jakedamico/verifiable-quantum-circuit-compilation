# a4db36c3dbf7 — the best (9,127,46) family: goodpjw2008's 3,304-Toffoli loaders with the last weight refit before the bundle

- **File**: `data/public/dfthcsos/a4db36c3dbf7/` (15 loaders `angle_k_0..14.kmb` and `submission.npz`), 7,175,515 bytes
- **SHA-256**: candidate id `a4db36c3dbf7bb9edb7e0bb20ae0a5e3f7a440732a5ad18b9566b0a3a5f73177` (SHA-256 of the lines "<file name>\t<file SHA-256>\n", sorted by name; equals the catalogue's family hash).
  `vqk verify dfthcsos` prints `family_sha256` `df378663cdd4b79baf3eeadc736a6a3fff8f3e9154e25716b5ab01aa616b8f9e` (the loader circuits only; shared by every candidate with these loaders).
  `submission.npz`: `8a40735ef78cb05421aafdfa8624a7fb5e66a1d446a7b049d701c840039b5742`
  `angle_k_0.kmb`: `f2004c1f1d12f4a0028252aa3febd713856d246ff21134ca91a92348c4bf2994`
  `angle_k_1.kmb`: `58a6872daeae102b530d617fbbebfcec01ab9de7ec75247eb9e301e707c940c3`
  `angle_k_2.kmb`: `29904affa1722a771ef2e8aa79c1942549c4457dbf8856d94c7103a518f66619`
  `angle_k_3.kmb`: `3b9bc818dbeeb4b6bed16430e8169c4f9ac6211bb8861365320cd8ce40ec5c97`
  `angle_k_4.kmb`: `7b1603c75b5a59794a7bb93cd125a7b57b0c3e6a425924e7d7a32bbec31d9d66`
  `angle_k_5.kmb`: `2f5bb73672dca9c6bd9b9a2704150125a7699d11f614fbb73476f3dbc36b13b9`
  `angle_k_6.kmb`: `f6b73d41c2e9b5138d53534861d26dbb83d9f3cb6d1781f112f7bc419b0f5109`
  `angle_k_7.kmb`: `fccbd626570dbce081d62032b98d0b3bef2a860e803fa4ce9e7530f1c3cacd71`
  `angle_k_8.kmb`: `d9b184e454b7e80dde499de5f526a6505819cc819bc1cc2fdc3c6f2813287595`
  `angle_k_9.kmb`: `c19dcdeb1284cb00fa7b3f38efd8ff87d1f1f4ecbc03f688c98740221d8ff7fe`
  `angle_k_10.kmb`: `e779ca18acaf2c7e00853d2957f3d8284d6f89ecf4a38b8f0e0740a1d1a5d56a`
  `angle_k_11.kmb`: `a3e64e5547c79c48e11b26757a2361cff4a05c23a491bcbd6a5aa8bc2582f2ae`
  `angle_k_12.kmb`: `edf8ba4028da728179528ddac5c84823d223f7304069fdad6c07a8eef9138061`
  `angle_k_13.kmb`: `7d66ccb79fae746629c432ba4de9bd54161ac68019f26717c2223cde97525aa9`
  `angle_k_14.kmb`: `a3310559e88ed16e7a88fc7241b35342276b9603731d7ed2694034f58729b301`
- **Author**: jindata
- **Source**: https://www.kaggle.com/code/jinusun/vqcc-lb-33-40551-frontier-headroom-audit (notebook version 5, 2026-12-02 17:51; output path `submission.zip:dfthcsos`), as recorded by the catalogue, retrieved 2026-12-02 (local; 2026-12-03 UTC).
  Also in: https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits (`circuits/chemistry/a4db36c3dbf7/`, dataset files dated 2026-12-03 03:37 UTC)
- **License**: Apache-2.0 per the catalogue (dataset licence field `apache-2.0`; its evidence for this entry: "https://www.kaggle.com/code/jinusun/vqcc-lb-33-40551-frontier-headroom-audit: notebook public; page footer read 2026-12-02: released under the Apache 2.0 open source license (confirmed per notebook by the owner flag)"). We did not read the notebook page ourselves
- **Use**: studied and measured, reference only
- **Measured**: Q 405, Toffoli 13,108 per shot (6,608 loaders, 4213 inner, 1950 Givens, 337 outer), lambda_eff 46.910272,
  cost 249,034,435.52, 13.4744x the reference (rung 3, ledger id 20261202-235440-3c49); the catalogue claims 249,034,435.52
- **What it is**: ThemBones-lineage (9,127,46) 7-bit table; loaders 3,304 a pass (same cache as the bundle, 79 more output products in the ten 4|7 loaders). Shape (N,R,B,C) = (76,9,127,46), 7-bit words, J = 5, 15 loaders of at most 128 qubits, 1219 addresses.
