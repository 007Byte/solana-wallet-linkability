# Validation run protocol (H1 stage 1; frozen at the tag `validation-protocol`)

**Status:** sections 3 (classification) and 4 (wording) approved by Walker as written, 9 Oct 2026, before any validation KOL-versus-placebo number exists. After the tag, any change is a dated deviation, not an edit.

Written 9 Oct 2026 BEFORE any validation KOL-versus-placebo number exists. It fixes what is run, how every outcome is classified and how it is worded. It follows the frozen design (`prereg-frozen`; `docs/PREREGISTRATION.md`: pre-run rules D28, Amendment A D29, preparation protocol D32). Nothing here changes that design. The run is made once, on Walker's explicit go.

## 1. What is run
- Command (the only logged validation run): `python scripts/threshold_sweep.py --window val --go RUN-VALIDATION-ONCE` (code at the commit tagged `validation-protocol`). The script refuses `--window val` without that exact string, refuses a second logged run (existing `results/validation_run_log.csv`) and refuses to overwrite `results/validation_run.md`.
- Preconditions, checked immediately before the run and recorded in the ledger: `pytest` passes; `scripts/verify_sweep.py` (dev) and `scripts/verify_placebo_diagnostics.py --window val` pass; the working tree is clean at the tagged commit; the input checksums below match.
- Inputs (sha256): `data/derived/wallet_token_pnl_pre.parquet` b795a9bbb504a011a0edfe5337ffb290ecc59affdd3a9223d1b2a11ef2c2d7aa; `data/derived/denylist_val.parquet` 321202a7ae24b3dbb0991a1eaffaf95bdce494e1324b2768200b86402d50c5a1; `private/kol_registry.csv` e939dfb12da7c64ecef4d86a1eed64b717fda8e8d892a705db317032c52f73c4 (hash only; the file stays out of git).
- Window: validation, event time 15 Jan to 14 Feb 2025 (`eval/splits.py`). The locked test is not touched and has its own protocol.

## 2. The design as run (all frozen elsewhere; restated for the record)
- Anchors: seed wallets with >= 20 tokens first bought in the window (`MIN_ANCHOR_TOKENS`), >= e events, crowd > 0; pool = eligible non-seed, non-deny-listed wallets with the same floors. e in {10, 15, 20}, m in {4, 5, 6}; **primary cell e = 15, m = 5, events arm, size-adjusted residual**.
- Matching arms: loose (tokens decile), events (tokens decile x events decile x entry-rank quintile; primary), crowd (events arm plus crowd quintile; robustness); 4 placebos per seed anchor; canonical rank bins; placebo draws seeded per (e, arm, wallet).
- Statistics: primary = size-adjusted residual (Amendment A equation, OLS refit on the VALIDATION pool, never carrying dev coefficients); secondaries = per-slot rate and raw count, reported regardless and never used to override the primary.
- Intervals: percentile bootstrap over seed anchors, 2,000 resamples, seed = CRC32 of the cell name (recorded in the results file), coefficients held fixed.
- Equivalence margin Delta = log 1.25 (conventional); the equivalence sensitivity curve is produced for every primary-statistic cell. Minimum detectable effect on this window (preparation, D32): 1.154 at the primary cell, at most 1.171 in the declared grid, below Delta, so an equivalence statement is allowed for this window (rule a).
- Outputs: `results/validation_run.md` (every cell, coefficients, seeds, equivalence table), `results/validation_run_log.csv` (one row per test; the only log of the run), git-ignored intermediates `data/derived/verify_sweep_val_*.parquet`.

## 3. Classification, fixed now
Let L = log 1.25 and (lo, hi) the 95% bootstrap interval of the mean log-ratio of a cell (0 = no difference between seed anchors and matched placebos at equal size).
**Cell class.** (i) *Excess*: lo > 0 (an *excess beyond 25%* if lo > L). (ii) *Deficit*: hi < 0 (a *deficit beyond 25%* if hi < -L). (iii) *Equivalent within 25%*: lo <= 0 <= hi, lo > -L and hi < L. (iv) *Inconclusive*: lo <= 0 <= hi and the interval is not inside (-L, L). Precedence is the order written (an interval excluding 0 is excess or deficit).
**Primary cell.** The single confirmatory test of the window is the primary cell: e = 15, m = 5, events arm, size-adjusted residual.
**H1 outcome tiers (D21).** *Strong*: the primary cell is Excess and so are all 9 events-arm cells and all 9 crowd-arm cells of the declared grid (e x m). *Partial*: the primary cell is Excess but not all of those 18 cells are. *None*: otherwise; reported with its sub-class from the primary cell (deficit, equivalent within 25%, inconclusive) and with whether the other 17 cells agree ("robust": all 18 cells in the same class) or not ("grid-dependent": reported as such, no claim beyond the primary cell and the disagreement).
**Secondaries and arms.** Per-slot and raw-count cells, the loose arm and the crowd arm are descriptive: their classes are reported next to the primary's, divergence is reported as a finding (rule 3), and none of them changes the tier.
**Multiplicity.** One primary test; the other cells are robustness, not separate tests, and carry no multiplicity correction; the number of cells shown is stated.

## 4. Wording (from `docs/H1_WORDING.md`, applied mechanically)
- Tier strong or partial: "entering before the KOL happens more often than for matched placebos at equal size: [estimate] (95% interval [..]) at the primary cell; [robust / grid-dependent]." Scope sentence attached.
- None, deficit: "at equal size, KOL anchors have [fewer] recurrers than matched placebos ([estimate], interval [..]); excess recurrence above 25% is ruled out [only if hi < L and the MDE condition holds]; the cause is not established." Never "KOLs recur significantly less" without that qualifier and never a claim about coordination.
- None, equivalent within 25%: "excess and deficit above 25% are ruled out at the primary cell (MDE 1.154)."
- None, inconclusive: "the design could not rule out an effect of 25%."
- Always: dev cannot support a confirmatory claim; dev results are context, not evidence; the scope sentence; the observation that the sweep and stage 2b share dev data is not an argument.
- Expectation disclosed in advance: on the development window the primary cell was a deficit (-0.181, -0.251 to -0.113). The validation outcome may differ; this sentence is here so that a repeat is not presented as a surprise and a difference is not presented as a failure.

## 5. Conditional stages
Stages 2 and 3 of H1 (group consistency, lead time) and stage 2b run only if the tier is strong or partial (`EVAL_SPEC.md` 8.1), under a separate pre-registered protocol written before they are run. If the tier is none, they are not run; the project reports the stage 1 result and moves to the locked test under its own protocol.

## 6. Single-run mechanics and deviations
- **Done once.** A run that writes `results/validation_run.md` is the run. A *deterministic replay* (`--no-log --go RUN-VALIDATION-ONCE --out <tmp>`) is allowed only to produce the intermediates the verify script needs and must reproduce the numeric tables bit for bit; any difference is reported.
- **Faults.** If the run aborts without writing `results/validation_run.md` (a technical fault), the partial log is removed, the cause is written in the deviations log of `PREREGISTRATION.md` before restarting, and nothing but the fault is changed. A change to any parameter, grid, statistic or class after seeing any validation number is a deviation reported in the paper and never silently applied.
- **Verification.** After the run: `python scripts/verify_sweep.py --window val` (independent recount, fits, placebo cells, bootstrap with the recorded seeds); both must pass before the result is quoted. The result is reported whatever it is.
- **Who may run it.** Only with Walker's explicit go in the session, after the protocol is committed, pushed and tagged `validation-protocol`.

## 7. After the run
Ledger entry with the numbers and the verification; `PHASES.md` decision; the locked test gets its own preparation and protocol (placebo-only first, as in D32) before its single run. No analysis of the development window changes anything.
