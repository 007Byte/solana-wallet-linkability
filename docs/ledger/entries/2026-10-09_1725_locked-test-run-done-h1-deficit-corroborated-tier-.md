# Locked-test run done: H1 deficit corroborated, tier none, verified

- **When:** 2026-10-09 17:25
- **Who:** Walker + agent
- **Task:** W2-27
- **Commits:** the run was made at `0e23556` (tag `locked-test-protocol`); the commit with the results and documentation is NOT pushed

## What happened
- Walker said "go". Preconditions were checked first and recorded here: `pytest` 66 passed; `verify_sweep.py` (dev and val) and `verify_placebo_diagnostics.py --window test` passed; working tree clean at the tag (`0e23556`); the three input checksums matched the protocol (PnL parquet b795a9bb..., test deny-list 1ecf702c..., seed registry e939dfb1...).
- One logged run: `python scripts/threshold_sweep.py --window test --go RUN-LOCKED-TEST-ONCE` (5 seconds, exit 0). It wrote `results/locked_test_run.md` and `results/test_run_log.csv` (118 rows). No deviation, no fault, no restart.

## Result (protocol classification, mechanical)
- Primary cell (e = 15, m = 5, events arm, size-adjusted residual, 49 seed anchors, test-window refit): **-0.230 (-0.421, -0.056)**; class **deficit** (not beyond 25%); tier **none**; grid agreement **grid-dependent**: 14 of 18 events-arm and crowd-arm cells deficit, the four m = 4 cells (e = 10 crowd arm, e = 15 events and crowd arms, e = 20 crowd arm) have intervals including 0 and are classed "no difference detected, not powered for equivalence". Equivalence was not allowed (MDE 1.325 above Delta); the smallest margin the primary interval supports is 1.523.
- Secondaries (reported regardless): per-slot -0.299 (-0.514, -0.096); raw count -0.145 (-0.352, +0.054); crowd arm at the primary cell -0.213 (-0.405, -0.029) with 42 anchors having placebos. The deficit grows with m, as on dev and validation (primary-cell e = 15: m = 4 -0.108, m = 5 -0.230, m = 6 -0.312).
- Size balance (events arm, e = 15): tokens -0.083 (-0.149, -0.026), events +0.016 (-0.020, +0.056), crowd +0.134 (-0.008, +0.290).
- Pool-fit stability: flagged in every grid cell against dev (primary cell b_events 1.637 vs 1.383 dev and 1.428 validation; b_crowd 0.411 vs 0.759 and 0.690), printed in the results with both reference fits. The claim uses the test fit (protocol).
- Stages 2, 3 and 2b not run (tier none). Reporting rule (protocol section 5): the project's H1 outcome stays the validation outcome (deficit, tier none, robust); the locked test corroborates the sign and class at the primary cell and does not replace it.

## How it was verified
- `python scripts/verify_sweep.py --window test`: ALL CHECKS PASSED (2,748 anchors recounted; histograms and crowd recomputed event by event for 24 sampled anchors, 1,281 events; 2 anchors dropped for crowd = 0 really have no earlier buyer; saved columns recomputed for all anchors; 1,624 placebo assignments in their cells with no reuse; 117 logged fits, cells and balance rows recomputed with an independent bootstrap and the recorded seeds; the rule-(a)-aware protocol classification recomputed from the independently recomputed intervals equals the logged one). No replay needed: the run wrote the intermediates.

## NOT verified / boundaries
- Same boundaries as the dev and validation sweeps (unsampled anchors rely on the SQL histogram, covered by the recount and the cell-level recomputation; the PnL table by `verify_pnl.py`).
- The cause of the deficit is not established, and neither is the cause of the pool-fit instability in this window (regime shift at the $LIBRA collapse, short window, small pool, or both).
- One short window, 49 seed anchors, wide intervals: it cannot support equivalence and is grid-dependent.

## State left behind
- H1 stage 1 is finished for all three windows: dev (exploratory) -0.181, validation (confirmatory) -0.193, locked test (confirmatory stress test) -0.230, all deficit at the primary cell. Gate G-H1, H1 part, is recorded as done in `PHASES.md`; the RQ-a part is open.

## Handoff
- Nothing more is run for H1 stage 1. Do not rerun `--window val` or `--window test` (logged).
- Walker: push the results commit; next work is the Week 2 board and RQ-a (see `docs/STATUS.md` section 5): G-KOL go decision, W2-10, W2-17, W2-13, W2-05, B0 to B2 and the held-out protocol, the RQ-a locked-test protocol, the `MIN_WALLET_ACTIVITY` sensitivity 1 / 3 / 5 / 10. Optional exploratory work on the cause of the deficit (trade size, token type), clearly labelled.
- Writing: wording in `docs/H1_WORDING.md` 4b and 4c; the report must say that dev cannot support a confirmatory claim and that the locked test is underpowered.

## Do not redo
- Do not rerun the confirmatory runs. A replay (`--no-log --go ... --out <tmp>`) is only for verification.
