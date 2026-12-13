# fb9f8e5aa5ce — maoxin123's best 37-qubit inverse square root

- **File**: `data/public/invsqrt/fb9f8e5aa5ce.kmb`, 321,130 bytes
- **SHA-256**: `fb9f8e5aa5cee8b1f65dfd0e3c30e134478f411d3f4ac01158152000ac02cda0`
- **Author**: maoxin123 (Kaggle `maoxin123`); same credits as `c52e0b94`
- **Source**: https://www.kaggle.com/code/maoxin123/qcc-33-314-37-qubit-invsqrt-at-60-639 (version 7, 2026-11-29 13:35 UTC; inside it: `submission.zip:invsqrt.kmb`), retrieved 2026-12-03.
  Also in: https://www.kaggle.com/code/alexchilton/33-31-lb-which-circuits-survive-private-salt; https://www.kaggle.com/code/areebbb/qai-trim-the-loader-tune-the-circuit-33-31094; https://www.kaggle.com/code/atakanaldemir/qcc-cost-surface-and-phase-checks; https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-3278; https://www.kaggle.com/code/lestep/vqcc-hybrid-v36; https://www.kaggle.com/datasets/manwithacat/vqcc-apache-public-circuits (`circuits/invsqrt/fb9f8e5aa5ce.kmb`, our copy)
- **License**: Apache-2.0, stated in the notebook text (read Dec 3)
- **Use**: studied and measured, reference only
- **Measured**: Q 37, Toffoli 1,401.88 per shot, 33 rotations at 28.66 T, cost 60,639.94,
  34.2476x the reference (rung 3, ledger id `20261202-235609-6d40`); worst error 0.998988 of the tolerance;
  the catalogue's official-verifier run at the default salt gives 60,639.93
- **What it is**: the 37-qubit family-C netlist (36,521 instructions, 2,023 Toffolis as written of which 785 conditional, 1,401.9 run; rotations on 4 wires). Stage list from the notebook: shift normalisation, a short square root, two correction divisions, a higher-order stage, the main divider, an end router into 33 Z rotations.
