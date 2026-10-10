# RQ-a sensitivity, calibration and failure analysis (E-030 to E-032, D50)

- **When:** 2026-10-10 10:11
- **Who:** Walker + agent
- **Task:** W2-36
- **Commits:** local commit of this entry, pushed on Walker's instruction

## What changed
- New scripts: `rqa_sensitivity_read.py`, `rqa_offset_check.py`, `rqa_failure_analysis.py` and their verifiers `verify_rqa_sensitivity.py`, `verify_rqa_offset_check.py`, `verify_rqa_failure_analysis.py`; results `results/rqa_sensitivity_read.md`, `results/rqa_offset_check.md`, `results/rqa_failure_analysis.md`; rows in `results/rqa_validation_log.csv` (now 337).
- Extended: `scripts/pair_features_dev_read.py` (`--floor`, `--template`; variant runs are intermediates, `--no-log`, P09 with the primary dev standard deviations), `scripts/verify_pair_features.py` (same arguments), `eval/pairsets.py` (`variant(..., offsets=(0, 15))`, default unchanged).
- Documents: register E-030 to E-032 opened BEFORE each run with the verdict rules written first, then completed; deviation X-30; D50; STATUS (item 16, results rows, M7), ROADMAP (M7 done), RESEARCH_PLAN, METHODS_AND_STATISTICS, PAPER_OUTLINE (C17 to C19), RQA_WORDING, LEDGER snapshot, TASKS (W2-36 done), results index, CLAUDE.md map (next decision D51).

## Results (exploratory, validation hold-out; nothing re-chosen)
- **E-030 sensitivity:** 8 population variants (floor 1 / 3 / 5 / 10 x template filter off / on). B2 minus the best label-free baseline (AUPRC at 10:1, full evaluation, configuration C) is +0.274 to +0.524 (funder), +0.334 to +0.549 (transfer), +0.289 to +0.385 (bundle); every 95% interval above 0 (lowest bound +0.083). Verdict by the rule written before the run: STABLE for all three. Largest at floor 1, smallest at floor 10; the template filter changes the gain by about 0.01.
- **E-031 offset calibration:** negatives redrawn at offsets 0, 15, 7 and 22 s (7 and 22 never used in training): AUC differences at most 0.001, KS distance 0.003 to 0.008 (limit 0.05): OFFSET-FREE in every cell.
- **E-032 failure analysis (counts only):** highest-scoring negatives are near-twins of linked pairs (activity ratio about 0.1, hour-of-day cosine above 0.999 in 27 to 89%); lowest-scoring positives are asymmetric or uncovered (activity ratio 1.3 to 2.4, shared tokens 0 to 2). B2 measures same-script similarity, not common control.

## How it was verified
- `scripts/verify_rqa_sensitivity.py`: floors, deny-list and template filter respected in all 8 variants and both windows; 192 logged cells recomputed with sklearn; the primary variant reproduces 24 logged cells of E-028 step 2b; verdicts recomputed; fails on corrupted scores.
- `scripts/verify_rqa_offset_check.py`: 20 cells recomputed (AUC, AUPRC, KS, flags), 8,000 negatives rebuilt from the PnL rows (co-traders at the offset, unlinked, eligible), the positives and primary negatives equal the saved pair table, and the scores of 370,931 primary pairs equal the saved E-028 step 2b hold-out scores.
- `scripts/verify_rqa_failure_analysis.py`: groups rebuilt in numpy, every logged statistic recomputed, no identifier-like string; fails on corrupted scores.
- Replays: `rqa_offset_check.py --no-log` equals the logged result file byte for byte (after the fix below); the sensitivity primary equals `results/model_val_read.md`.
- `pytest`: 87 passed.

## Error found and fixed (X-30)
The first logged offset run was not reproducible: the training pairs were read through the pair-sets DuckDB connection (`preserve_insertion_order=false`), so row order and B2's early-stopping split varied; scores differed in the second decimal (verdict unchanged). Fixed (fresh connection), rerun; the 20 rows of the first logged run stay in the log, the reference run is the last.

## Not verified / limits
- The pair features of each sensitivity variant were not independently re-verified one by one (`verify_pair_features.py --window val --floor F [--template]` supports it; the floor, deny-list and template filter were checked for every variant). The model fitting is verified by determinism only. Ninad has not reviewed the RQ-a code (X-21).
- Everything is exploratory and the validation window is tuned on (X-28).

## State left behind and next steps
- Milestone M7 exit criteria are met. Next: M8, the RQ-a confirmatory protocol (W2-37), which needs Walker's decisions (open decision 4, the Holm family, the negative-sampler artefact X-26, whether swap is reported); then RQ-c (M9); the clean-checkout regeneration test (M10).

## Do not redo
- Do not re-choose configurations on the validation window; do not run anything on the locked test without its protocol and Walker's go.

## Open questions
- The decisions listed in `docs/STATUS.md` section 6.
