# src-thembones-generators — the public generator of the 39-qubit family-C circuit

- **File**: `data/public/_src/dataset/danishlynxthembones/vqcc-thembones-milestone-generators/vqcc-thembones-milestone-generators.zip.d/` (`invsqrt/src_dq18c/`: 29 Python modules, 19,049 lines; `invsqrt/cfg/`, `invsqrt/prog/`, `invsqrt/record/`)
- **SHA-256**: the dataset's own `GENERATORS_MANIFEST.sha256` lists every file; not re-computed by us
- **Author**: Danish Ali and team ThemBones (Kaggle `danishlynxthembones`); a fork of Syed Asad Ali's public generator (their `NOTICE`)
- **Source**: https://www.kaggle.com/datasets/danishlynxthembones/vqcc-thembones-milestone-generators (files dated 2026-11-20 16:02 UTC), retrieved 2026-12-03
- **License**: Apache-2.0, stated in the `LICENSE` and `NOTICE` files of the dataset (read Dec 3: "Copyright 2026 team ThemBones. Licensed under the Apache License, Version 2.0") and its license field; the `NOTICE` reproduces Syed Asad Ali's ("Copyright 2026 Syed Asad Ali. Licensed under Apache-2.0")
- **Use**: read as a specification, never run. `docs/invsqrt/tools/scanlib.py` restates four of its reference functions (`ref_norm`, `ref_root`, the definition of δ in `st_centre`, the exact rows of `ref_div`) as plain integer code, to match wire values in public circuits against
- **Measured**: nothing of its own; its output `c639a045edc8` is measured in `credits/invsqrt/c639a045edc8.md`
- **What it is**: the family-C generator (normalize, in-place root, centre, two correction divisions, higher-order stage, main divider, routed rotations), an exact integer model of the whole chain with the angle LP (`invsqrt_sw_model.py`), the router model and the build log.
