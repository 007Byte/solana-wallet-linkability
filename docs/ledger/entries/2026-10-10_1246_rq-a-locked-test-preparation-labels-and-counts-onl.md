# RQ-a locked-test preparation, labels and counts only (E-033, D54)

- **When:** 2026-10-10 13:20
- **Who:** Walker + agent
- **Task:** W2-37
- **Commits:** local commit of this entry; not pushed

## What changed
- E-033 opened (proposed) before any test-window pair existed, then completed. New: `scripts/rqa_test_prep.py`, `scripts/verify_rqa_test_prep.py`, `tests/test_pairsets_test_window_guard.py`; `explog.RQA_TEST_PREP_LOG_PATH`. Extended (defaults unchanged): `build_template_filter.py --window test`, `pseudopair_linkability.prepare/load_rows(allow_test=False)`, `eval/pairsets.py` (`PairSets("test")` refuses unless the preparation token is passed).
- Results: `results/rqa_test_prep.md`, `results/rqa_test_prep_log.csv` (35 lines), `results/template_filter_v2_summary_test.md`; git-ignored intermediates `data/derived/verify_rqa_test_prep_*.parquet`, `templates_test.parquet`.
- Documents: protocol (steps 2 and 3 done, section 4a, exposure row), register E-033, PHASES D54, STATUS item 18, ROADMAP M8 in progress, TASKS, RESEARCH_PLAN exposure table, results README, CLAUDE.md (next decision D55).

## Results (counts only)
- Test window primary variant: 118,161 eligible wallets, negative pool 825,200; positives used / co-trading: funder 10,000 / 6,868, transfer 5,468 / 2,916, bundle 9,994 / 8,800, swap 2,397 / 2,146; 10:1 negatives complete. Small-cell rule: all pass, family 9 of 9. Test template filter: 302 of 3,015 flagged.

## How it was verified
- `verify_rqa_test_prep.py`: 10 checks PASS; `--selftest`: 4 corruptions detected. Replay `rqa_test_prep.py --no-log` equals the results file byte for byte. `pytest`: 88 passed.

## Not verified
- Window edge construction (own verifiers), seeded draws beyond stated properties, negatives of the seven non-primary variants. Ninad has not read the protocol or the model code.

## State left behind
- The protocol is not tagged. Nothing is scored on the test window. The second session works only in `docs/followups/` and `followup_results/` (its F-01 files exist in the shared `data/derived/` under the `followup_` prefix; no collision).

## Handoff: next steps for whoever picks this up
- Write `scripts/rqa_locked_test_run.py` (guarded, go string `RUN-RQA-LOCKED-TEST-ONCE`) and `verify_rqa_locked_test_run.py`; dress rehearsal on the validation window with the same code and a different go string, compared with E-028 step 2b; Ninad's read; tag `rqa-locked-test-protocol` (commit, push first); Walker's go.

## Do not redo
- Do not rebuild the test pair sets for anything but the verified preparation; do not compute any feature or score on the test window before the tag and Walker's go.

## Open questions
- Whether Ninad can read the model code and protocol before the run (otherwise the missing second reader is recorded).
