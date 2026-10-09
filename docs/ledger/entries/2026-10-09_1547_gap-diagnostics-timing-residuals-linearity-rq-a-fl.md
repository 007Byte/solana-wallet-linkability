# Gap diagnostics (timing, residuals, linearity), RQ-a floor sensitivity, Ninad review request

- **When:** 2026-10-09 15:47
- **Who:** Walker + agent
- **Task:** W2-19, W2-23
- **Commits:** this session, on top of the pushed `prereg-frozen` (c2d3fdb); NOT pushed (no instruction to push)

## What changed
- `scripts/gap_diagnostics.py` + `results/gap_diagnostics.md`: three diagnostics of the negative H1 gap on the development window, in the reviewer's order. Diagnose only; the frozen design is unchanged.
- Decisions D30 (`PHASES.md`): (a) diagnostics; (b) Ninad reviews the counterfactual before validation (bins and matching, then halves design, then pooled before-share), request drafted in `docs/NINAD_REVIEW_REQUEST.md` (Walker sends it; task W2-23); (c) RQ-a floor `MIN_WALLET_ACTIVITY` primary 5 with declared sensitivity 5 / 10 / 20 (`PREREGISTRATION.md`, `EVAL_SPEC.md`); (d) the H1 wording no longer leans on the agreement of the sweep and stage 2b (`H1_WORDING.md`).

## How it was verified
- `pytest` 59 passed. The diagnostics were run once (logged: the exploration log holds 939 tests).
- Results (dev, e = 15, m = 5, events arm, 70 KOL anchors vs their placebos):
  1. Entry timing: percentile in the buyer sequence KOL 0.455 vs placebo 0.457, difference -0.002 (-0.022, +0.019); log age at entry difference -0.210 (-0.450, +0.032).
  2. Pool residual regressed on timing: slope +0.703 on percentile, -0.003 on log age, R-squared 0.045; predicted gap from the timing imbalance -0.001 against the observed -0.181 (-0.253, -0.115). With timing terms added to the placebo fit the contrast is -0.133 (-0.204, -0.067).
  3. Log-linearity: residual means by fitted decile within +-0.11 and non-monotone; a quadratic extension raises R-squared from 0.8642 to 0.8684 and gives a contrast of -0.184 (-0.255, -0.122).
- Conclusion: neither entry timing nor the log-linear form explains the gap; no entry-matching amendment is warranted by these diagnostics. The cause is open.

## NOT verified
- UPDATE (same day, D31): `scripts/verify_gap_diagnostics.py` written and run: ALL CHECKS PASSED (entry percentile and log age recomputed event by event for 30 sampled anchors, 2,612 events; all 15 logged diagnostics recomputed with independent fits and bootstrap seeds). Corrupting the saved timing table makes it fail. Boundary: unsampled anchors' timing trusts the SQL window functions; the PnL table is covered by `verify_pnl.py`; the check is that the diagnostics are computed as specified, not that they are the right ones.
- Floor: D31 revises the `MIN_WALLET_ACTIVITY` sensitivity grid to 1 / 3 / 5 / 10 (primary 5). Ninad approved the decisions per Walker (W2-23 treated as approved); `main` pushed.
- The cause of the gap is unexplained. Candidate features not examined: the anchor's own trade size, token type. Any further dev analysis is logged and cannot change the frozen matching except by a pre-registered amendment before validation opens.
- Nothing is confirmatory; dev cannot support a confirmatory claim.

## State left behind
- `main` has local commits ahead of `origin/main`; `prereg-frozen` (c2d3fdb) is pushed and is the frozen design. Do not move it.

## Handoff
- Walker: send `docs/NINAD_REVIEW_REQUEST.md` to Ninad; decide whether to push the new docs so he can read them (they add the D30 paragraphs and the request).
- Ninad: answer before the validation window is opened.
- Before validation: recompute the placebo-only diagnostics, the fit and the MDE on the validation window first; then one run.

## Do not redo
- Do not rerun `gap_diagnostics.py` logged just to refresh the file (use `--no-log`). Do not add entry timing to the matching without a pre-registered amendment.
