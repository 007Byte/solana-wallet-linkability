# Verify scripts for the sweep and stage 2b

- **When:** 2026-10-09 14:53
- **Who:** Walker + agent
- **Task:** W2-19, W2-22
- **Commits:** (this session; not pushed)

## What changed
- `scripts/verify_sweep.py` and `scripts/verify_specificity_2b.py`: independent recomputation (plain Python and pandas, from the definitions, no shared SQL) of the sweep and of stage 2b. They need the git-ignored intermediates (`data/derived/verify_*.parquet`) that the two scripts now write.
- `scripts/threshold_sweep.py` and `scripts/specificity_2b.py`: write those intermediates, and take `--no-log` for deterministic replays so verifying does not add rows to the exploration log (use `--out <tmp>` too so the results file is not overwritten). `CLAUDE.md` repo map updated.

## How it was verified
- Replay with `--no-log`: both results files came out identical to the committed ones (apart from the log-count line); the log stayed at 363 tests.
- `verify_sweep.py`: ALL CHECKS PASSED. Eligibility and KOL anchor counts (84, 78, 71, 59 for T = 5, 10, 20, 40); all 672 placebo assignments sit in their KOL's bins; recurrence histograms of 24 sampled anchors (12 KOL, 12 placebo; 2,291 events) match event by event; all 64 logged sweep cells and the size diagnostics (events, crowd, recurrers per slot) are reproduced.
- `verify_specificity_2b.py`: ALL CHECKS PASSED. 70 KOL anchors; 280 placebo assignments in their bins (1 sits within one rank of a bin edge, where `pd.qcut` and the plain rank rule differ; accepted and reported, not hidden); first-half counts for 20 sampled anchors and second-half before/after counts for 10 sampled KOL anchors match; the 3 logged cells are reproduced.
- Negative control: corrupting the saved tables made both scripts fail (3 and 2 checks); restored, both pass again.
- NOT verified: bootstrap intervals (random, not compared); the PnL table itself is covered by `verify_pnl.py`, not here; only a sample of anchors is recomputed event by event (the rest is covered through the cell-level recomputation from the saved histograms, which trusts the SQL histogram for unsampled anchors); the design choices themselves (halves, pooled before-share, bins) are checked for implementation, not for being the right test.

## State left behind
- Nothing new on results. Claim list empty. Log unchanged (363 tests).

## Handoff: next steps for whoever picks this up
- Walker: MIN_ACTIVITY, then validation thresholds in `PREREGISTRATION.md` item 6; wording of H1 for a null outcome.
- Ninad: review the two scripts and the 8.1a definitions.

## Do not redo
- Do not run the two scripts without `--no-log` just to refresh intermediates.

## Open questions
- Whether crowd should also be matched in the placebos.
