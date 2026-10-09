# Locked-test preparation (placebo-only): underpowered, MDE above margin, fit instability

- **When:** 2026-10-09 16:47
- **Who:** Walker + agent
- **Task:** W2-26
- **Commits:** this session; `f184005` (validation results) was pushed first; these commits are NOT pushed

## What changed
- Protocol committed BEFORE any locked-test number (45d4000, `PREREGISTRATION.md` "Locked-test preparation protocol", D35): same as D32 for the test window, one-time test deny-list, no seed recurrence, rules (a) to (c) with the added clause that if the MDE exceeds Delta the test may be classified as excess or deficit only if the interval excludes 0, else "no difference detected, not powered for equivalence".
- `scripts/build_denylist.py --window test --go BUILD-TEST-DENYLIST-ONCE` (built once, refuses to overwrite): `results/denylist_summary_test.md` (296 accounts: 36 exchange, 29 + 7 + 242 hubs; counts only).
- `scripts/placebo_diagnostics.py --window test --go PREP-TEST-PLACEBO-ONLY`; `results/test_prep.md`; log `results/test_prep_log.csv` (window `test` only, `explog.TEST_PREP_LOG_PATH`, tests added); `scripts/verify_placebo_diagnostics.py` takes `--window test`. Both guarded scripts refuse without their go string (exercised). Dev replay of the patched diagnostics identical; the validation replay differs only by the extra information column in the stability table (numbers identical), regenerated.
- `PREREGISTRATION.md` outcome paragraph, D35 in `PHASES.md`, W2-26 in `TASKS.md`, `LEDGER.md` snapshot, `CLAUDE.md` map.

## Result (placebo-only and size-only; no seed recurrence, no contrast)
- Seed anchors eligible: 49 at e = 15 (50 at e = 5, 48 at e = 20) against 70 (dev) and 83 (validation): rule (c) triggered, underpowered. Pool 2,087 anchors at e = 15 (16-day window).
- Null contrast unbiased; false-positive rate 2% to 9%. MDE of the adjusted primary at the primary cell **1.325** (SE 0.1005), above Delta = 1.25; 1.24 to 1.42 across the grid, above Delta in 8 of 9 cells. Equivalence is not allowed for the test claim. At SE 0.10 a true deficit of -0.19 would sit about 1.9 SE from 0.
- Pool-fit stability vs dev: all 9 grid cells FLAGGED (b_events +0.20 to +0.25; b_crowd -0.18 to -0.48; primary cell b_events 1.637 vs 1.383, b_crowd 0.411 vs 0.759; validation 1.428 and 0.690). Both fits to be reported; the test claim uses the test fit.
- Size balance (cell-matched): events -0.031, tokens -0.128 (-0.220, -0.044), crowd +0.072 (-0.020, +0.166).

## How it was verified
- `verify_placebo_diagnostics.py --window test`: ALL CHECKS PASSED (recount of 3,598 pool and 50 seed anchors; no seed in the pool; the seed table has no recurrence column; R(m) and crowd event by event for 12 pool anchors and crowd for 12 seed anchors, 879 events; 42 logged table-1, fit and balance rows; SE and MDE of all 30 null cells; the 300 draws of the primary cell regenerated and equal). `pytest` passes.

## NOT verified / boundaries
- As for the validation preparation: bootstrap false-positive rates are not recomputed; only sampled anchors are checked event by event.
- The cause of the fit instability is not established (regime shift at the $LIBRA collapse, short window, small pool, or both).

## State left behind
- The locked test has not been run and no seed recurrence exists for it. The test deny-list exists (built once).

## Handoff
- Walker: the locked-test RUN protocol (`docs/LOCKED_TEST_RUN_PROTOCOL.md`) is next: same single-run mechanics as the validation protocol, with the test-specific consequences fixed in advance (underpowered, no equivalence claim, both fits reported, classification of a possible deficit given SE ~0.10). Needs `threshold_sweep.py --window test` (guarded, to be added) and Walker's go after the tag.
- Decision for Walker: whether the locked test is still worth running once as planned given the power (it is a stress test in a regime shift; a null there would be uninformative), or to run it and report it as underpowered, as the protocol anticipates.

## Do not redo
- Do not rebuild the test deny-list (it refuses). Do not rerun the test preparation logged; use `--no-log`.
