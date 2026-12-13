# src-thembones-generators — Team ThemBones' milestone generators: the chemistry fit and loader tools, released Apache-2.0

- **File**: `data/public/_src/dataset/danishlynxthembones/vqcc-thembones-milestone-generators/vqcc-thembones-milestone-generators.zip`,
  8,844,280 bytes (unpacked beside it as `.zip.d/`; chemistry is `chem/`: `tools/`, `table/`, `record/`, `loaders_kmx/`)
- **SHA-256**: the zip `9a66ed2c18c1317ed328ea2ae63da046584619c5eefa98d3c3f5401e52c0cb2b`. Files read for this lane:
  `chem/tools/chem_factor_fit.py` `c5c264b8c41c7c24f0b43f8d420f6027aa345d074d1c56fd28fb99e20f60a809`,
  `chem/tools/chem_factor_als.py` `bf5afe160e70f4a092710c0f0e41aac7f9146830d7159d7b6a3f3fd372705f53`,
  `chem/tools/chem_factor_lib.py` `aae87efe13a46641b1fea6669bd27e97e7d96b04f5312dfbf68fb7d8ee08b4b6`,
  `chem/table/fin.log` `479e2582834bf06b147c80133810147fe2c5c6b0ed2ff756da1101fea3760301`,
  `chem/tools/sh/chem_t11_races.txt` `9a4dc08d0d674dad13ea970db469211952a9dbf3fdcab710ce859476b38d824e`,
  `chem/tools/chem_cd7_round.py` `4bf8c13565b3a1ed377e4692566d17f435091c68cca4159e736b275d7ad30acf` (its header, option list and
  shared-code decoder, read by `dfthcsos3`), `chem/tools/chem_cd7_obcoset.py`
  `472bd953b0d67c2dd4e7cd7a7225fc92824e02ddf5f00be9d88279e0b4c0c728`, `chem/tools/r49_chem_free_obround.py`
  `91dd83da81d4e079b192ef78ed7fa36f3937551960b1d9c3eeaf1909472e537e`, `chem/tools/r48_chem_q7c_onebody.py`
  `884e27aa97db9a48dd14f680f872957e3253f22c7a87b69292731172a4fab2b1` (ported by `dfthcsos3` as `tb_onebody.py`),
  `chem/tools/chem_lens_gauge.py` `571b5c79ebe88495d126ebcbd81a67ccf719c06afd0c297b8b14ca6d83b31963` (ported by `dfthcsos3` as `tb_gauge.py`),
  `chem/tools/r66_chem_plan244_mask3.py` `7a517bc19eb4d882c3833ed9599c04a8d558ff09e0eb420eb3f2bd78b1f8acac` (its header, which carries
  r62's and r58's: the three-point stage, read for `docs/dfthcsos/lane-dfthcsos2.md`; nothing built on it yet),
  `chem/tools/chem_c4_build.py` `3808746c87f35ea8432ed09fb871b3c9fb43863288552ff20c0ddd8a0a6dc38c` (its header: the 68-AND
  cache "C-4", credited by them to Syed Asad Ali; read for the dfthcsos2 lane's pricing, `docs/dfthcsos/tools/c4_check.py`),
  `chem/tools/chem_ld2_c4.py` `8f80e970d06cd98b454bc52ecda2f142e6f39bc5e312db5fa30e53a2b42b6975` (its docstring and
  `pad_table`: the C-4 closure's second condition, tau = kappa on every output; read for `docs/dfthcsos/tools/c4_price.py`)
- **Author**: Team ThemBones (Kaggle `danishlynxthembones`). Its NOTICE credits, for chemistry: Syed Asad Ali (loader plans read
  as data), Lera / marculera (`marculera/dfthc-compact-pipeline`, the fitting objective first rebuilt from it), maoxin, the hosts'
  starter kit, and for the channel gauge Kirill Tymchishin, Alex Chilton, Agniv Banerjee / SomeJoint, Isabe11aM00re and
  James Barlow / manwithacat
- **Source**: https://www.kaggle.com/datasets/danishlynxthembones/vqcc-thembones-milestone-generators (files dated 2026-11-20 16:02
  UTC, the dataset's version 2 by its README), retrieved 2026-12-03 04:21 UTC through `tools/kfetch`
- **License**: Apache-2.0, stated in the dataset's `LICENSE` and `NOTICE` ("Copyright 2026 team ThemBones. Licensed under the Apache
  License, Version 2.0") and its README
- **Use**: read as text, nothing run. Built on by `docs/dfthcsos/tools/fit_gpu.py`: one idea taken from `chem_factor_fit.py` (its
  `dlbfgs` phase), a float32 fit whose loss is written as a difference from a float64 reference point that is refreshed every few
  hundred steps; our code is written from scratch in torch and shares no line with theirs. Its logs are also this lane's
  calibration, as we read them: the parent points of their (9,127,46) fit races end at 147.55 to 149.18 mHa² (12.15 to 12.21
  mHa), and the 7-bit table `t11_r10ag2ca` made from the parent at 148.45 mHa² ends at error_2 19.996 mHa
  (`chem/tools/sh/chem_t11_races.txt`, `chem/table/fin.log`)
  Also built on by `gen/dfthcsos/compile.cc` (the `dfthcsos2` lane, 2026-12-03): the group step of the output decomposition (outputs in
  groups, a relation space inside the group's W⊥, a plane per fan-out, the law ⌈max(dim W, N − e)/2⌉) is their `Decomp.solve_group`
  (`chem/tools/chem_loaders_core.py:518-702`, as mapped in `docs/dfthcsos/toolchains.md`) written again in C++ on our own data
  structures, and wires as low-cache qubits are their "carriers". For the loader compiler the NOTICE's chemistry credits to carry are
  Syed Asad Ali (the 68-AND cache form and "sector closure") and L. Lovász (the matroid parity test); neither is in our code yet
  Also built on by the `dfthcsos3` lane (2026-12-03), ideas only, read as text in `chem/tools/chem_cd7_round.py`
  (SHA-256 below) and in `docs/dfthcsos/toolchains.md` §3: the 32 cumulative frozen shares of their FULL schedule, taken as data
  into `docs/dfthcsos/tools/six_round.py --schedule full`; dealing the rows of a group over its addresses for the codes (their
  "rows of a group placed on addresses by an assignment", `chem_rk7_relplace.py`, not read), written from that sentence as
  `six_place.py` and `six_round.py --redeal-every`; and twin vectors with split weights ("antithetic split copies"), which
  `six_twin.py` had reached on its own the same day. No line of their code is in ours.
  Ported (dfthcsos3, 2026-12-03 evening, the integrator's instruction of 20:30: "port faithfully, credited"):
  `docs/dfthcsos/tools/tb_onebody.py` is their one-body rounding under the bit-0 coset code, written again from
  `chem/tools/chem_cd7_obcoset.py` (`progressive_cosetdp`, `coset_targets`, `heavy5`, `check_coset_full`),
  `r49_chem_free_obround.py` (`polish_coded`, `CW`, `near_par`), `r48_chem_q7c_onebody.py` (`STAGES`, `angles_and_mass`,
  `decode_jac`, `error1`) and `chem_cd7_round.py` (`shared_coset_bits` and `_shared_checks` for code 11), function for
  function, read as text, never run; our numerics underneath (`dfthc_ref.py`). `docs/dfthcsos/tools/tb_gauge.py` is
  their exact re-gauge (`chem/tools/chem_lens_gauge.py`: `neighbour_matrix`, `negatable`, `regauge`), ported the same way
  for the two-body port of `dfthcsos`
  Also built on by the `dfthcsos` lane (2026-12-03 evening, the port of their rounding the integrator asked for), read as text,
  nothing run: `chem/tools/chem_cd7_round.py` (SHA-256 below; its main loop) for the FULL and LONG schedules (data, now
  `docs/dfthcsos/tools/schedules.py`, with their fineK cut) and the stage refit in blocks with a float64 recentering, its stop
  rule (a block that gains less than 2e-9 Ha ends the stage) and its guard (a block that raised error_2 is undone), written
  into `docs/dfthcsos/tools/round_gpu.py --schedule`; `chem/tools/r48_chem_q7c_sdiag.py`
  `021b07bff3ab47ae231c64cdcdf8d11ad39c7e258a0c6f6288e60d0bec50ee75` (the weight-compensated stiffness S_kk) and
  `chem/tools/r67_chem_path_cond.py` `9c5812899eb0d4e95dbc4487c9516781a52d9f872b7c81437b3aede1775849b1` (the conditional
  stiffness, the one-group linear model of an order, nearest-plane pivots), whose formulas are re-derived and written again in
  our conventions as `docs/dfthcsos/tools/order_model.py` (numpy) and `round_gpu.group_stiffness` (torch; `--order sdiag`,
  `--order cond`); `order_model.py --decode` (exact decoding, stage blocks, K-best) is ours. Read for the recipe and not yet
  built on: `chem/tools/chem_t10_frelgcjl.py` `d9cc3c7d8a35cfe7afce73d418f949f84d1b07b963480225af6a6483b53c6ff8` (the tool
  that made their published table), `chem/tools/chem_t10_mkfrelgcjl.py`
  `e37e10fd05c10830bb7e189692c5659bf3c6ff3f90eb66f891b408e340716ab8`, `chem/tools/chem_t10_mkfrelgc.py`
  `b36866ae98c028639666867b60ccb2ba176290d1ff2f2b9ec6831963d22cd7fc`, `chem/tools/sh/chem_t10_s5tick.sh`
  `177d40c814c9f15822b13fb0a3dc321892ac830354de07455b7dbc87ab658e7a` (the options of their final runs),
  `chem/tools/chem_own2_lmstage.py` `ce637170464ace82d8c1984dc6bd7275c5bf506c7858f2287ad802688a2717a9` (the in-stage
  Levenberg-Marquardt refit), `chem/table/t7.log` `ac15cb6fd0c406bfca603ed1bdbb6768873b9fc2aaa6bff9b9b6ebee751554ee`, and the
  tree of `chem/table/all_c.npz` `ec8d85e01103f81bebcc6372903d30191e1b38ba86d3027852f332f231355216` (arrays only, no pickle),
  priced in `order_model.py --tree-npz`
- **Measured**: not a circuit. Their (9,127,46) family is candidate `a4db36c3dbf7`'s lineage (`credits/dfthcsos/a4db36c3dbf7.md`)
- **What it is**: the code behind the team's s108 set of Nov 20. For chemistry: continuous fits on the GPU (JAX and optax: L-BFGS,
  Adam, shrink steps that fade and remove a group's weakest vectors or squares), exact weight solves at fixed vectors, rounding to
  7-bit words with refit, a search for the one-body rows, loader engines with planted relations, and the dead-word emitters. The
  search seeds and the fit dumps are not included; the table and the loaders are carried as files.
