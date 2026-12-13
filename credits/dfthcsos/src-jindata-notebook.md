# src-jindata-notebook — "VQCC | LB 33.62317 | Slack-Tightened Chem + Audit": the claimed public best and a history of Dec 2-3

- **File**: `data/public/_src/kernel/jinusun/vqcc-lb-33-62317-slack-tightened-chem-audit/source/vqcc-lb-33-62317-slack-tightened-chem-audit.ipynb`,
  61,905 bytes (the notebook source; fetched by another agent through `kfetch`). Its output (`submission.zip`) could not be downloaded
- **SHA-256**: `2434bde5e34f216cadc84fea913474f2c52f6fe89d72433ad763336792440795`
- **Author**: jindata (Kaggle `jinusun`)
- **Source**: https://www.kaggle.com/code/jinusun/vqcc-lb-33-62317-slack-tightened-chem-audit (run 2026-12-03 00:20 UTC), retrieved
  2026-12-02 (local). Also in: none
- **License**: Apache-2.0, stated in the notebook's own Credits cell ("Licence: Apache-2.0, like the circuits it carries"). The page
  footer was not read
- **Use**: read as text only (never executed), reference only
- **Measured**: nothing of its own. It claims lambda_eff 46.862628693 and chemistry cost 244,302,381.40 on Aaron Flouro's 15 loaders
  (1.84 ppm under `7961b0d6d9ae`, which we measured at 244,302,831.70, rung 3)
- **What it is**: the weights `a15f8e88` moved up to the accuracy gates (margins 2e-10) by linearised steps, each checked with the
  official metric code; and audits whose chemistry results are: no feasible local step lowers lambda_eff at fixed words, no gauge
  rotation lowers the L1 term, and C = 44 is infeasible on this table (best error_2 20.55 mHa).
