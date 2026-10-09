# Amendment A: size-adjusted primary statistic, equivalence curve, push

- **When:** 2026-10-09 15:40
- **Who:** Walker + agent
- **Task:** W2-19, W2-22
- **Commits:** see `git log`; `main` pushed with tag `prereg-frozen` after the diff checks, on Walker's say-so

## What changed
- `PREREGISTRATION.md` Amendment A (committed BEFORE the new statistic was run, commit 7a5196c): sole primary = size-adjusted residual (equation written out; OLS on the pool only; refit per window; coefficients recorded; stability rule 0.15); per-slot and raw count are secondaries; Delta = log 1.25 kept with a conventional basis stated; equivalence sensitivity curve; dev window declared unable to support confirmatory claims; dev result disclosed.
- `scripts/threshold_sweep.py` v2.1 (adjusted statistic, fitted coefficients in the results and log, equivalence table), `scripts/placebo_diagnostics.py` (null contrast and MDE for the adjusted statistic), `scripts/verify_sweep.py` (independent refit and recomputation).
- `docs/H1_WORDING.md` updated; D29 in `PHASES.md`.

## How it was verified
- `verify_sweep.py`: ALL CHECKS PASSED (117 logged fits, cells and balance rows, including the new coefficients, recomputed with an independent bootstrap and the recorded seeds). Adjusted null contrast: mean within +-0.006 of 0, false-positive rate 3% to 9%, MDE 1.125 at the primary cell (grid max 1.148).
- Result (dev, events arm, primary cell): adjusted -0.181 (-0.251, -0.113); crowd arm -0.182; grid -0.115 to -0.218, all intervals below 0; rho_min 1.285.
- The 7 anchors with no earlier buyer stay excluded (log crowd undefined); the effective N is unchanged.

## NOT verified / honest caveats
- The review's premise that the negative per-slot number was a normalisation artefact did not hold: the adjusted statistic gives the same sign and size. The decomposition (raw -0.010 = adjusted -0.181 + 1.38 x 0.059 + 0.76 x 0.12) says KOL anchors are slightly larger than bin-matched placebos and do not have more recurrers, so at equal size they have fewer. The cause is open (real, log-linear misspecification, or coarse matching).
- Dev cannot support a confirmatory claim. Ninad has not reviewed the design (halves, pooled before-share, bins, Amendment A); verify scripts check the code against its specification, not the specification.

## Handoff
- Ninad: review `PREREGISTRATION.md` (rules + Amendment A), `eval/matching.py`, the sweep and verify scripts; initial G0.
- Walker: whether to examine the cause of the negative gap on dev before validation (any new dev analysis is logged and cannot change the frozen design); RQ-a floor `MIN_WALLET_ACTIVITY`.
- Before validation: recompute placebo-only diagnostics, the fit and the MDE on the validation window first; then one run.

## Do not redo
- Do not change Delta, e, m, the statistic or the stability rule after any validation number is seen. Do not rerun the sweep or diagnostics logged just to refresh files (use `--no-log`).
