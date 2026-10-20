# RQ-a locked test run once and verified: H2 supported for transfer only (E-034, D57)

- **When:** 2026-10-20_1500
- **Who:** Walker Yturbides + Claude
- **Task:** W2-37
- **Commits:** the commit recording this entry (after 651e990, the tagged protocol commit at which the run was made)

## What changed
- On Walker's explicit go (20 Oct) ran `python scripts/rqa_locked_test_run.py --go RUN-RQA-LOCKED-TEST-ONCE` once at `651e990` (tag `rqa-locked-test-protocol`, clean tree, pushed beforehand). 1,985 s, exit 0. New files `results/rqa_locked_test_run.md`, `results/rqa_test_run_log.csv` (36 logged rows).
- Records completed: E-034 (done, with numbers, meaning, verification), D57, STATUS (item 19, results register row, next steps), ROADMAP and TASKS (M8, W2-37), PAPER_OUTLINE (claim C13), RQA_WORDING (locked-test sentence; the "confirmed" ban narrowed to funder and bundle), RESEARCH_PLAN (exposure row), results/README, LEDGER state snapshot and the follow-up claim row (suspended, D56), CLAUDE.md (next decision D58).

## Results
- **H2 supported for transfer only.** Configuration C AUPRC difference over the best of A0, S0, AS0: transfer +0.604 (Holm-adjusted p 0.021, supported); funder +0.278 (adjusted p 0.322, not supported); bundle +0.168 (adjusted p 0.275, not supported). 4 of 9 family cells pass (transfer A, B, C; bundle A). Funder and bundle fail because the restricted evaluation interval includes 0 and the rule takes the larger of the two p-values. All point estimates are positive in every evaluation. Token-cluster check: bundle C borderline (p 0.028).

## How it was verified
- `python scripts/verify_rqa_locked_test_run.py --window test`: ALL CHECKS PASSED, 0 mismatches (frozen grid choice, pair set equal to E-033's 306,449 pairs, no NaN scores, 36 rows recomputed with sklearn, bootstrap re-implemented for 33 rows, token-cluster check, Holm and classes, logged rows equal result rows).
- `pytest` passed before the run (91 tests); it is run again before the commit recording this entry (see the commit).

## Not verified
- Ninad's independent read of the model code (X-21 stays open; his approval of the protocol is on Walker's word). The run is not reproducible from the logged file alone without the git-ignored data (replay needs `--no-log`-style checks; the replay of the test run was not done). Secondary analyses (floor and template variants, offset check, failure analysis, stability table) are not run.

## State left behind
- Result files and records committed locally; NOT pushed (Walker pushes on his word). The follow-up branch `explore/h1-followups` and the `solana-followups` worktree were not touched.

## Handoff: next steps for whoever picks this up
- Walker decides whether to push. Then the secondary analyses of protocol section 6 (separate scripts, after the primary result; they cannot change the classes). Report wording must follow `docs/RQA_WORDING.md`.
- Do not rerun the locked test. A second logged run is refused by the script; any problem found now is a dated deviation.

## Do not redo
- The locked-test run. Do not re-describe funder or bundle as supported; the rule was fixed in advance.

## Open questions
- How to present the funder and bundle non-support in the report (as written in `docs/RQA_WORDING.md`); whether Ninad documents his read (X-21).
