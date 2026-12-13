# a6f864cf6dea — Aaron Flouro's 33.62172 bundle: the (9,127,45) table and the 3,225-Toffoli loaders

- **File**: `data/public/dfthcsos/a6f864cf6dea/` (15 loaders `angle_k_0..14.kmb` and `submission.npz`), 6,584,277 bytes
- **SHA-256**: candidate id `a6f864cf6deaab760c9be10a41c2db5d5491ef94c37533ded4dfbc3f37d232dc` (SHA-256 of the lines "<file name>\t<file SHA-256>\n", sorted by name; equals the catalogue's family hash).
  `vqk verify dfthcsos` prints `family_sha256` `e0fba87a5f5fa098f51d793883efa12c522c0a92b86d6751bcfaad7a1969a564` (the loader circuits only; shared by every candidate with these loaders).
  `submission.npz`: `9868aa694cf6d3145ddeb2a1976e61725595bfbf69957fc1a2d5d1aed2020f2c`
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
- **Author**: Aaron Flouro and team (Kaggle `aaronflouro`): the bundle dataset (2026-12-02 17:24 UTC) is the first public copy. The catalogue credits Ertuğrul Özer's notebook (17:35 UTC), which republished the same bytes
- **Source**: https://www.kaggle.com/datasets/aaronflouro/vqcc-33-62172-bundle (`submission_zip.bin:dfthcsos/`, dataset version of 2026-12-02 17:24 UTC), retrieved 2026-12-02 (local; 2026-12-03 UTC).
  Also in: https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-62172-sota-apex (notebook version 97, 2026-12-02 17:35; output path `submission.zip:dfthcsos`), as recorded by the catalogue; https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits (`circuits/chemistry/a6f864cf6dea/`, dataset files dated 2026-12-03 03:37 UTC); https://www.kaggle.com/code/kozykappa/vqcc-33-6217-bundle-dqi-3fb3bafb-swap-try
- **License**: Apache-2.0, stated by the dataset aaronflouro/vqcc-33-62172-bundle (Kaggle licence field `apache-2.0`, and its NOTICE.txt); Apache-2.0 per the catalogue (dataset licence field `apache-2.0`; its evidence for this entry: "https://www.kaggle.com/code/ozertuu/google-quantum-ai-vqcc-33-62172-sota-apex: notebook public; page footer read 2026-12-02: released under the Apache 2.0 open source license (confirmed per notebook by the owner flag)"). We did not read the notebook page ourselves
- **Use**: built on by `gen/dfthcsos/base.cc`. Its 15 loaders are the generator's input, pinned by SHA-256, and are emitted again instruction by instruction (`gen/dfthcsos/replay.h`); every later change to our dfthcsos loaders replaces a range of these instructions. Its table, tree and words are the base's. The whole directory was the first base (ledger id 20261203-104834-8bba: parity, rung 2) and is still emitted by `--base a6f864cf6dea`; since the re-base of 2026-12-03 the weights come from `2b50c5450c6a`
- **Measured**: Q 405, Toffoli 12,872 per shot (6,450 loaders, 4137 inner, 1950 Givens, 335 outer), lambda_eff 46.865644,
  cost 244,318,102.78, 13.7346x the reference (rung 3, ledger id 20261202-233946-dfa7); the catalogue claims 244,318,102.78
- **What it is**: Own 7-bit table (R,B,C) = (9,127,45), 1,219 addresses, J = 5, 15 loaders of 128 qubits. Bilinear GF(2) loaders: an address-feature cache (1,543 Toffolis a pass, erased by HMR) and 1,682 output products; five loaders split the address 3|8 with a measured-and-recomputed cache, ten split it 4|7 with exactly 82 cache products; 5 wire bits per batch. The NOTICE says: own table (69 relations, ThemBones-lineage parent) and own re-implementation of goodpjw2008's dead-word block synthesis. Netlists only, no generator. Shape (N,R,B,C) = (76,9,127,45), 7-bit words, J = 5, 15 loaders of at most 128 qubits, 1219 addresses.
