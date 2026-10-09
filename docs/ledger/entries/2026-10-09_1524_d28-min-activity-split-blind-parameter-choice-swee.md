# D28: MIN_ACTIVITY split, blind parameter choice, sweep v2, verify scripts, H1 wording

- **When:** 2026-10-09 15:24
- **Who:** Walker + agent
- **Task:** W2-19, W2-22
- **Commits:** (this session; `main` NOT pushed; only the tag `pre-minactivity` (at 10aaa78) was pushed, on Walker's say-so)

## What changed
- Tag `pre-minactivity` pushed: the state before any threshold was touched.
- `MIN_ACTIVITY` did several jobs and is split (`PREREGISTRATION.md` "Pre-run rules", `EVAL_SPEC.md` 4 and 8.2): `MIN_WALLET_ACTIVITY` = 5 (RQ-a population, unchanged), `MIN_ANCHOR_TOKENS` = 20, `MIN_ANCHOR_EVENTS`, `MIN_RECURRER_EVENTS`. Floors apply identically to KOL and placebo anchors before matching.
- The rules were committed BEFORE the diagnostics ran (commit 8f8fc33): selection rule for e and m, grid, crowd rule, canonical bins, seeded bootstrap, equivalence form with Delta = log 1.25 and an MDE condition.
- New: `scripts/placebo_diagnostics.py` (placebo-only and size-only; null contrast and MDE; no KOL recurrence number is ever computed), `scripts/placebo_scaling.py`, `src/wallet_linking/eval/matching.py` (+ `tests/test_matching.py`: canonical rank bins, lowest-bin rule, seeded bootstrap).
- `scripts/threshold_sweep.py` rewritten (v2): declared grid, per-slot (primary) and raw statistics, events and crowd arms, geometric log-ratios, canonical bins, seeded bootstrap, floors before matching. `scripts/specificity_2b.py` moved to the same rules (e = 15, m in 4/5/6). Both verify scripts rewritten and extended (independent bootstrap with the recorded seeds; exact placebo-cell checks; crowd recomputation; negative controls fail as they should).
- `docs/H1_WORDING.md`: draft wording for a null / equivalence / inconclusive outcome, scope sentence and privacy framing.

## How it was verified
- `pytest`: 59 passed. `verify_sweep.py` and `verify_specificity_2b.py`: ALL CHECKS PASSED (12,300 anchors recounted; histograms and crowd for 24 sampled anchors; 2,494 placebo assignments in their cells, no tolerance; 81 logged cells with independent bootstrap and seeds; stage 2b 70 KOL anchors, 280 placebos, 27 sampled anchors). Corrupting the saved tables made both fail.
- Selection (placebo-only, `results/placebo_diagnostics.md`): primary e = 15, m = 5 (zero-recurrer share 0.5%; sd change to the next e 8.2%; 70 seed anchors). Null contrast mean within +-0.006 of 0; bootstrap false-positive rate 4% to 8%; MDE 1.141 at the primary cell (largest in the grid 1.163) < Delta 1.25.
- Dry-run contrast (dev, events arm, e = 15, m = 5): per-slot -0.187 (-0.267, -0.116); raw -0.010 (-0.125, +0.112); crowd arm -0.176 (-0.245, -0.112) and -0.028 (-0.151, +0.105). Scaling in the placebo pool: R grows with events^1.38 and crowd^0.76.
- Stage 2b (dev, e = 15): own minus placebo -0.001 to +0.007; own minus other KOLs +0.016 to +0.030; all intervals include 0.

## Errors found and corrected (disclosed in `PREREGISTRATION.md`)
1. First sweep: raw log-ratio against the ARITHMETIC placebo mean is biased negative under the null (seen when the null contrast was centred at -0.05 to -0.17). All earlier sweep numbers (including the "-0.45 at m = 20" and the "+0.3 to +0.6" cells) are superseded.
2. Size-balance log-ratios used the same arithmetic mean (crowd imbalance first looked like +0.03, is +0.06 to +0.12).
3. Seven pool anchors had no earlier buyer (per-slot rate undefined); they inflated the null SE (MDE looked like 1.26 > Delta). Now excluded by rule 1.
4. `pd.qcut` and the plain rank rule disagreed at bin edges; one canonical rule now, no tolerance in the verify scripts.

## What was NOT verified / known boundaries
- Anchors not in the random sample are covered through the eligibility recount, saved-column recomputation from the SQL histogram, placebo-cell checks and the logged cells; the SQL histogram itself is trusted for them. The PnL table is covered by `verify_pnl.py`.
- Nothing here is confirmatory. The KOL-placebo contrast on dev had already been seen before the thresholds were chosen, so the choice is procedurally blind (placebo-only and size-only inputs, rules committed first), not epistemically blind; validation and the locked test were not touched and remain the confirmatory ground.
- The exploration log holds 684 tests (the dev-window correction family).

## State left behind
- Claims empty. `main` is 10+ commits ahead of `origin/main`, unpushed.

## Handoff: next steps for whoever picks this up
- Walker: (1) read `docs/H1_WORDING.md` and decide Delta and the open points; (2) decide whether to pre-register a placebo-fitted size-adjusted statistic (the per-slot rate is shown not to be size-proof); (3) RQ-a floor `MIN_WALLET_ACTIVITY` (5 or stricter), separate from RQ-b; (4) say when to push `main`.
- Ninad: review `eval/matching.py`, the two verify scripts, the D28 rules; initial G0.
- Before the validation run: recompute the placebo-only diagnostics and the MDE on the validation window first (rule 6 (i)), then run once.

## Do not redo
- Do not rerun the diagnostics or sweep without `--no-log` just to refresh intermediates; each logged run grows the correction family.
- Do not change Delta or the primary values after seeing a validation result.

## Open questions
- Size-adjusted statistic (above). Whether the stage 2b design should be re-expressed on the declared statistic or left descriptive.
