# Validation run protocol prepared (not run)

- **When:** 2026-10-09 16:25
- **Who:** Walker + agent
- **Task:** W2-25
- **Commits:** this session; `02d1fc4` was pushed first (on Walker's say-so); the commits for this entry are NOT pushed and the tag `validation-protocol` does not exist yet

## What changed
- `docs/VALIDATION_RUN_PROTOCOL.md` (new): what is run, input checksums (PnL parquet, validation deny-list, seed registry hash only), the frozen design restated, a mechanical outcome classification fixed in advance (cell classes excess, deficit, equivalent within 25%, inconclusive; tiers strong, partial, none; robust or grid-dependent), wording rules, conditional stages, single-run mechanics, verification, and a disclosure that the dev primary cell was a deficit.
- `scripts/threshold_sweep.py` now has `--window val`: it needs `--go RUN-VALIDATION-ONCE`, refuses a second logged run and refuses to overwrite `results/validation_run.md`; it logs only to `results/validation_run_log.csv` (windows `val` only, `explog.VAL_RUN_LOG_PATH`); and it prints and logs the protocol classification for either window. `scripts/verify_sweep.py --window val` and an independent recomputation of the classification added. `tests/test_validation_guard.py` (the run refuses without the go string, without `--no-log` too).
- `PREREGISTRATION.md` pointer, D33 in `PHASES.md`, W2-25 in `TASKS.md`, `CLAUDE.md` map. `results/threshold_sweep.md` regenerated (identical numbers plus the classification section: dev primary cell deficit, tier none, robust over 18 cells).

## How it was verified
- `pytest` passes (61 with the guard test). A dev replay of the generalised sweep reproduced the committed dev tables exactly and added no log rows. `verify_sweep.py` (dev) passes; its independent recomputation of the classification agrees with the script's (primary deficit, tier none, 18 of 18 cells deficit).
- The guards were exercised: `--window val` without the go string, with a wrong string, and with `--no-log` all refuse; no validation output or intermediate exists (`results/validation_run*`, `data/derived/verify_sweep_val_*` absent; `verify_sweep.py --window val` fails for lack of intermediates, as it should).
- NO validation KOL-versus-placebo number has been computed.

## NOT verified / boundaries
- The validation path of `threshold_sweep.py` has not been executed (by design); it shares the code path with dev apart from the window, file suffix, log path and guards. A fault there would be a technical fault handled under section 6 of the protocol.
- The classification thresholds (Delta = log 1.25, tier definitions over the 18 cells) are fixed here but are my formalisation of D21 and H1_WORDING; Walker should read section 3 before the tag.

## State left behind
- Protocol committed locally; awaiting: Walker's read of `VALIDATION_RUN_PROTOCOL.md` section 3, push and tag `validation-protocol`, then Walker's explicit go.

## Handoff
- Walker: read the protocol (sections 3 and 4 especially); say push and tag; say go. The run is then one command followed by `verify_sweep.py --window val`.
- Then: locked-test preparation and protocol (placebo-only first), unless H1 tier is strong or partial (then the conditional stages need their own protocol).

## Do not redo
- Do not run `--window val` without Walker's explicit go. Do not edit the protocol after the tag; any change is a dated deviation.
