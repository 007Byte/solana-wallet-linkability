# RQ-a locked-test protocol draft (M8, D52)

- **When:** 2026-10-10 12:26
- **Who:** Walker + agent
- **Task:** W2-37
- **Commits:** local commit of this entry; not pushed

## What changed
- New `docs/RQA_LOCKED_TEST_PROTOCOL.md`, status DRAFT (not frozen, not tagged): hypothesis and claim, six decisions for Walker each with a recommendation, exposure table, what is run (frozen validation-chosen models, guarded single run, preparation with labels and counts only), statistic and Holm rule, small-cell rule, wording, single-run mechanics, work order and time.
- `docs/TASKS.md` (W2-37 in progress), `docs/PHASES.md` (D52), `docs/STATUS.md` (item 18), `CLAUDE.md` (next decision D53).

## How it was verified
- Source facts checked against the repository: spec section 7 (nine comparisons, Holm, one-sided, restricted-set rule), section 6 item 1(iii), `results/model_val_read.md` (full, restricted, wallet-disjoint tables; effects about +0.2 to +0.5 with intervals about 0.1 wide), X-17, X-26, X-27, X-28, `eval/pairsets.py` (refuses the test window; component bootstrap, 200 repetitions in the exploratory code), `LOCKED_TEST_RUN_PROTOCOL.md` (structure; deny-list checksum), exploration log (1,920 dev rows, no test rows) and validation log (validation only). `pytest`: 87 passed.

## Not verified
- Whether `scripts/build_template_filter.py` supports the test window (no `templates_test.parquet` exists); test-window pair-set size (the small-cell rule depends on it); the 2,000-repetition runtime; the claim that the test window has about 16 days (from the window bounds, not recounted). The recommendations are mine and unapproved. Ninad has not read the draft.

## State left behind
- No code written, nothing run on the test window, no register entry opened (the run's entry is opened when the protocol is frozen).

## Handoff: next steps for whoever picks this up
- Walker answers the six decisions (section 2). Then: edit the file to record them, add the bootstrap-unit deviation, do implementation steps 2 to 6 (section 9), tag `rqa-locked-test-protocol`.

## Do not redo
- Do not run anything on the locked test; do not build test pair sets before the protocol is frozen.

## Open questions
- The six decisions; whether Ninad reads the model code before the run.
