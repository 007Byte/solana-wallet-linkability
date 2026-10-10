# B1 and B2 validation hold-out (E-028 step 2b, D48)

- **When:** 2026-10-10 07:44
- **Who:** Walker + agent
- **Task:** W2-35
- **Commits:** local commit of this entry; not pushed until Walker says so

## What changed
- `scripts/pair_features_dev_read.py` and `scripts/verify_pair_features.py` take `--window dev|val` (validation outputs carry a `_val` suffix; P09 uses the development window's standard deviations); `eval/explog.py` has `RQA_VAL_LOG_PATH` (validation window only); new `scripts/model_val_read.py`, `scripts/verify_model_val_read.py`, `results/pair_features_val.md`, `results/model_val_read.md`, `results/rqa_validation_log.csv`; register E-028 step 2b recorded BEFORE the run; deviation X-28 (validation used for model choice); D48; STATUS, results index, W2-35, ROADMAP.

## How it was verified
- `python scripts/verify_pair_features.py --window val`: 5 checks pass (480 sampled validation pairs recomputed from raw trades, 0 mismatches).
- `python scripts/verify_model_val_read.py`: the 3 configurations are the dev rank 1 to 3, the chosen one is the best by validation AUPRC, 36 logged cells recomputed with sklearn including the wallet-disjoint subset rebuilt from wallet addresses (0 mismatches); fails when a score column is corrupted. Replay with `--no-log` equals the logged result file.
- Not covered: the fitting itself (determinism only).

## State left behind
- B2 beats the best of A0/S0/AS0 in every cell, full, restricted and wallet-disjoint (config C: AUPRC +0.334 funder, +0.406 transfer, +0.306 bundle at 10:1; AUC 0.965, 0.966, 0.962 vs 0.884, 0.739, 0.873). B1 is weak. The validation window is now used for a 3-way choice, so it is no longer clean for RQ-a; swap is construction (X-27); bundle rests on SIZE (E-029); A and B edge features are inflated by the sampler (X-26).

## Handoff: next steps for whoever picks this up
- Floor (1/3/5/10) and template-filter sensitivity, calibration check (bucket offset), failure analysis (spec 8.4 to 8.6); then the RQ-a confirmatory protocol for the locked test (M8). That protocol needs Walker's decisions: open decision 4 (B2 must beat the best of A0/S0/AS0), the nine-comparison Holm family, whether negatives may be linked by other signals (X-26), and whether the swap case is reported.

## Do not redo
- Do not run anything on the locked test window; it needs its own go-guarded protocol. Do not choose configurations again on validation.

## Open questions
- Ninad has not reviewed the model code (X-21). Positives remain a proxy for common control in a bot-heavy population; an honest framing for the paper is needed (what a gain over activity and size similarity means for privacy).
