# bca4e3aba705 — Aaron Flouro's table and loaders with a slack-tightened refit of the HW-32 weights (dennis6886's notebook)

- **File**: `data/public/dfthcsos/bca4e3aba705/` (15 loaders `angle_k_0..14.kmb` and `submission.npz`), 6,551,809 bytes
- **SHA-256**: candidate id `bca4e3aba705da7ad12660d0eee9175f6426e616e66aa31ded0f71f649947762` (SHA-256 of the lines "<file name>\t<file SHA-256>\n", sorted by name; equals the catalogue's family hash).
  `vqk verify dfthcsos` prints `family_sha256` `e0fba87a5f5fa098f51d793883efa12c522c0a92b86d6751bcfaad7a1969a564` (the loader circuits only; shared by every candidate with these loaders).
  `submission.npz`: `aa79aabdf0e6d8663ea3c3b33063cd2576fb8712534dfc3925d6d6f754aac455`
  `angle_k_0.kmb`: `f5edd89038c4a6a7871c1fe86ff33242e147ad1b2a840758e503f27c6c7de7ea`
  `angle_k_1.kmb`: `0022d6b17fa7d8d0189194926e2d602ae2a14f4ce13fe41086969822d878b0b5`
  `angle_k_2.kmb`: `e6b62ad9444b7f0a16e2e76d1f79961ed1b8a78ab8c4ff5fc85902bffa5e3107`
  `angle_k_3.kmb`: `6621eac21cddfff6b4e86e788a9e8feef1c59b2760df5e3a7b14a4f5aa3f10c1`
  `angle_k_4.kmb`: `15a2330bf1c0cc04a708c3f01c909ff63eb5841fed7e73b83d59163052b155a2`
  `angle_k_5.kmb`: `7807ab5702bc1f41444e355cebcd41abf7a28ac7f5ae3d1213775f5b2ccb2373`
  `angle_k_6.kmb`: `29bf1b51036385e7d99ed81113912c29630f2aff7c8afeefec4fdf1a93f5ed9a`
  `angle_k_7.kmb`: `b7724a543b5c462f8287d6fa9e1ec2e77ddd0806ef341aaeb15bb1b556e3a4cf`
  `angle_k_8.kmb`: `7d534d5933291ba6d32cc2972b9f50f45d8b6b590f6ee0498781b9879812a03b`
  `angle_k_9.kmb`: `9d40a82c915fffaefa8ea27ec80958451f560897d5f9a389d5da268add4ce176`
  `angle_k_10.kmb`: `4ad6d88632e14af9146c3e895b52f54646a4b89c02567b4a5e1e26dd4ca0e4a2`
  `angle_k_11.kmb`: `3ace884bffd5159058789b58301950bccda4235952a6b88499995d44c7272c7f`
  `angle_k_12.kmb`: `21c479b4f8dbd4cd1fac4c8bc67b1b600207e06eefe6947eef06b76bd1b7445e`
  `angle_k_13.kmb`: `88502ccdbb2195003a6440a5f906e8293270a0875954212d7469362086060e15`
  `angle_k_14.kmb`: `0c795ad2435783b5279f2bbc912b6a6b58358a8067d9738f11fed8b6ad8866c4`
- **Author**: table and loaders: Aaron Flouro and team (Kaggle `aaronflouro`). Weights: 奶龙 (Kaggle `dennis6886`) per the catalogue, from the HW-32 weights `a15f8e88` (author disputed, see `7961b0d6d9ae`)
- **Source**: https://www.kaggle.com/code/dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction (notebook version 59, 2026-12-03 04:19; output path `submission.zip:dfthcsos`), as recorded by the catalogue, retrieved 2026-12-03.
  Also in: https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits (`circuits/chemistry/bca4e3aba705/submission.npz (the 15 loaders were not downloaded again: the candidate id equals the catalogue's with the loaders of a6f864cf6dea, so they are byte-identical)`, dataset files dated 2026-12-03 12:38 UTC)
- **License**: Apache-2.0 per the catalogue (dataset licence field `apache-2.0`; its evidence for this entry: "https://www.kaggle.com/code/dennis6886/quantum-circuits-21-37712-fused-dqi-reproduction: notebook public; page footer read 2026-12-03: released under the Apache 2.0 open source license (confirmed per notebook by the owner flag)"). We did not read the notebook page ourselves
- **Use**: studied and measured, reference only (its weights descend from `a15f8e88`)
- **Measured**: Q 405, Toffoli 12,872 per shot (6,450 loaders, 4137 inner, 1950 Givens, 335 outer), lambda_eff 46.862630,
  cost 244,302,386.40, 13.7354x the reference (rung 3, ledger id 20261203-104507-9358); the catalogue claims 244,302,386.40
- **What it is**: Same words and loaders as `a6f864cf6dea`; weights only, 5,175 exact zeros against 5,188 in `a15f8e88`: a small refit of those weights, 0.02 ppm above `1c3550fe83cd`. Shape (N,R,B,C) = (76,9,127,45), 7-bit words, J = 5, 15 loaders of at most 128 qubits, 1219 addresses.
