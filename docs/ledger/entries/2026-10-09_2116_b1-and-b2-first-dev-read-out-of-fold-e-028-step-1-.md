# B1 and B2 first dev read out of fold (E-028 step 1, D46)

- **When:** 2026-10-09 21:16
- **Who:** Walker + agent
- **Task:** W2-35
- **Commits:** local commit of this entry; pushed on Walker's instruction

## What changed
- New: `eval/heldout.py` (ten cells, wallet-disjoint folds), `baselines/b1.py`, `baselines/b2.py`, `scripts/model_dev_read.py`, `scripts/verify_model_dev_read.py`, `results/model_dev_read.md`; spec Amendment 2 (section 11), deviations X-25 (3 wallet-disjoint folds, straddling pairs dropped, evaluated ratio about 3:1) and X-26 (edge features inflated by the negative sampler); E-028 record, D46, STATUS, results index, W2-35.

## How it was verified
- `python scripts/verify_model_dev_read.py`: folds disjoint (0 shared wallets), positive pairs never straddle folds, leakage matrix identical to an independent one, 24 logged cells recomputed with sklearn (0 mismatches), grid log (0 mismatches). Negative controls: corrupted scores fail the value check; rows moved between folds fail the fold checks.
- The fitting itself is verified only by determinism of the seeded script, not independently re-implemented.

## State left behind
- B2 beats the best of A0/S0/AS0 (always AS0) in all 12 rows, full and restricted; configuration C AUC funder 0.966, transfer 0.959, bundle 0.871, swap case 0.999. B1 is weak. The numbers are optimistic (grid chosen on the same folds) and the swap and bundle gains are suspect: the OVERLAP group may be contaminated by swap and bundle by construction.

## Handoff: next steps for whoever picks this up
- Run the group ablation on dev (spec 8.1) BEFORE reading any gain as behavioural; if OVERLAP carries the swap and bundle gain, amend the leakage matrix (new deviation) and re-run C for those labels. Then validation hold-out choice among the best 3, wallet-disjoint and floor robustness.

## Do not redo
- Do not read the dev AUPRC differences as clean results; they are exploration with a grid selected on the reported folds.

## Open questions
- Confirm open decision 4 (B2 must beat the best of A0/S0/AS0) and the nine-comparison Holm family; decide whether negatives should be allowed to be linked by other signals (X-26).
