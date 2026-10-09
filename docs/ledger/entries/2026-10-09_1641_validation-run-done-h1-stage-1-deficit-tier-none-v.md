# Validation run done: H1 stage 1 deficit, tier none, verified

- **When:** 2026-10-09 16:41
- **Who:** Walker + agent
- **Task:** W2-25
- **Commits:** this session; the run was made at `fe918bf` (tag `validation-protocol`); the commit with the results is NOT pushed

## What happened
- Walker said "go". Preconditions were checked first and recorded here: `pytest` 62 passed; `verify_sweep.py` (dev) and `verify_placebo_diagnostics.py --window val` passed; working tree clean at the tag (`fe918bf`); the three input checksums matched the protocol (PnL parquet b795a9bb..., validation deny-list 321202a7..., seed registry e939dfb1...).
- One logged run: `python scripts/threshold_sweep.py --window val --go RUN-VALIDATION-ONCE` (28 seconds, exit 0). It wrote `results/validation_run.md` and `results/validation_run_log.csv` (118 rows). No deviation, no fault, no restart.

## Result (protocol classification, mechanical)
- Primary cell (e = 15, m = 5, events arm, size-adjusted residual, 83 seed anchors, validation-window refit: b_events 1.428, b_crowd 0.690): **-0.193 (-0.265, -0.125)**, class **deficit** (not beyond 25%), tier **none**, grid agreement **robust**: all 18 events-arm and crowd-arm cells are deficit (-0.116 to -0.254). About 18% fewer recurrers than size-matched placebos.
- Excess above 25% is ruled out (upper end below +log 1.25; validation MDE 1.154); two-sided 25% equivalence not met (smallest supported margin 1.304).
- Secondaries (reported regardless): per-slot -0.276 (-0.359, -0.197); raw count -0.029 (-0.148, +0.082), which on its own would classify as equivalent within 25%; crowd arm -0.177 (-0.234, -0.119). Size balance at the primary cell (events arm): tokens -0.094, events -0.006, crowd +0.259 (+0.145, +0.387).
- The development-window result (-0.181) is replicated. Stages 2, 3 and 2b are NOT run (tier none).

## How it was verified
- `python scripts/verify_sweep.py --window val`: ALL CHECKS PASSED (11,855 anchors recounted; histograms and crowd recomputed event by event for 24 sampled anchors, 2,550 events; 14 anchors dropped for crowd = 0 really have no earlier buyer; saved columns recomputed for all anchors; 2,957 placebo assignments in their cells with no reuse; 117 logged fits, cells and balance rows recomputed with an independent bootstrap and the recorded seeds; the protocol classification recomputed from the independently recomputed intervals equals the logged one). No replay was needed: the run itself wrote the intermediates.

## NOT verified / boundaries
- Same boundaries as the dev sweep: unsampled anchors rely on the SQL histogram (covered by the recount, the saved-column recomputation and the placebo-cell checks); the PnL table is covered by `verify_pnl.py`.
- The cause of the deficit is not established. Not examined: the anchor's own trade size, token type. Entry timing and the log-linear form were examined on dev and do not explain it. Any such analysis is exploratory and cannot change the primary statistic or the locked-test protocol.
- This is one window. The locked test has not been touched or prepared.

## State left behind
- H1 stage 1 outcome: tier none (deficit, robust). Claims empty.

## Handoff
- Walker: push the results commit; decide the next step. Per the protocol: locked-test preparation and protocol (placebo-only first, as in D32), then its single run. Reporting uses the wording in `docs/H1_WORDING.md` 4b.
- Optional, exploratory and clearly labelled: look for the cause of the deficit (trade size, token type) on dev and validation; it would not change the confirmatory design.

## Do not redo
- Do not rerun `--window val` (logged). A replay needs `--no-log --go ... --out <tmp>` and is only for verification.
