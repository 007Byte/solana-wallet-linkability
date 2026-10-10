# B2 group ablation on dev (E-029, D47)

- **When:** 2026-10-09 21:35
- **Who:** Walker + agent
- **Task:** W2-35
- **Commits:** local commit of this entry; not pushed until Walker says so

## What changed
- New: `scripts/ablation_dev_read.py` (leave-one-group-out and one-group-only for the ten E-028 cells, same folds, best hyperparameters fixed), `scripts/ablation_mechanism_check.py` (counts of near-identical wallet pairs), `scripts/verify_ablation_dev_read.py`, `results/ablation_dev_read.md`, `results/ablation_mechanism.md`; register E-029 (done), deviation X-27, D47, STATUS, results index, W2-35.

## How it was verified
- `python scripts/verify_ablation_dev_read.py`: all variants of a cell score the same pairs, the `all` variant reproduces the E-028 out-of-fold scores exactly, 356 logged fits recomputed with sklearn (0 mismatches). Negative control: negated scores of one variant make the recompute fail.
- Not covered: which columns each variant actually used (only saved scores are checked); the mechanism counts have no separate verifier (plain counts from the saved pair table).

## State left behind
- The step 1 worry (OVERLAP contaminated by swap and bundle) did not hold. Bundle: SIZE carries the gain (without SIZE the AUC falls to the AS0 level). Swap: every behaviour group alone separates the classes (AUC at least 0.985) and 96.4% of swap positives have a near-identical hour-of-day profile: contaminated by construction in ACT, SIZE, STYLE, TOD (X-27); swap is never a headline. Funder and transfer: gains spread over redundant groups.

## Handoff: next steps for whoever picks this up
- Validation hold-out step of E-028: compute the pair features on the validation window (the dev read script takes `WINDOW`), pick one of the best 3 B2 configurations per cell by AUPRC at 10:1, report B2 minus the best of A0/S0/AS0; then wallet-disjoint and floor robustness. The spec's validation choice is the first use of the validation window for RQ-a models: note exposure in the register before running.

## Do not redo
- Do not amend the leakage matrix for bundle on this evidence; funder shows the same script-like profile without a shared-trade construction.

## Open questions
- Open decision 4 (B2 must beat the best of A0/S0/AS0) and the Holm family still need Walker's confirmation; Ninad has not reviewed the model code (second-reader rule, X-21).
