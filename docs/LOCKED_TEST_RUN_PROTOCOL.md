# Locked-test run protocol (H1 stage 1; frozen at the tag `locked-test-protocol`)

**Status:** approved by Walker as written (sections 3, 4 and 5, including the proposed reporting rule and precedence of section 5), 9 Oct 2026, by the instruction to push and tag it, before any locked-test KOL-versus-placebo number exists. After the tag, any change is a dated deviation, not an edit.

Written 9 Oct 2026 BEFORE any locked-test KOL-versus-placebo number exists. It follows the frozen design (`prereg-frozen`; `docs/PREREGISTRATION.md`: D28, Amendment A D29, D32, D33, D34, D35) and the validation protocol (`docs/VALIDATION_RUN_PROTOCOL.md`). It changes nothing in the design; it fixes what the locked test is run on, what its weak power implies, and how it is worded. The run is made once, on Walker's explicit go.

## 1. What is run
- Command (the only logged locked-test run): `python scripts/threshold_sweep.py --window test --go RUN-LOCKED-TEST-ONCE` (code at the commit tagged `locked-test-protocol`). The script refuses without that exact string, refuses a second logged run (`results/test_run_log.csv`) and refuses to overwrite `results/locked_test_run.md`. Replays for verification need `--no-log`, the go string and a different `--out`, and must reproduce the numeric tables bit for bit.
- Preconditions, checked immediately before the run and recorded in the ledger: `pytest` passes; `scripts/verify_sweep.py` (dev and val) and `scripts/verify_placebo_diagnostics.py --window test` pass; the working tree is clean at the tagged commit; the input checksums below match.
- Inputs (sha256): `data/derived/wallet_token_pnl_pre.parquet` b795a9bbb504a011a0edfe5337ffb290ecc59affdd3a9223d1b2a11ef2c2d7aa; `data/derived/denylist_test.parquet` 1ecf702c126ce8265015159ab8e02ef87dc9ac7c8cc6502602f4f93f60730176; `private/kol_registry.csv` e939dfb12da7c64ecef4d86a1eed64b717fda8e8d892a705db317032c52f73c4 (hash only).
- Window: locked test, event time 14 Feb to 2 Mar 2025 (starts at the $LIBRA collapse; tokens launched late in it had less time to migrate; leaderboard snapshots are dated within or after it, D23).
- Outputs: `results/locked_test_run.md` (every cell, coefficients, seeds, equivalence table, the stability table against dev and validation), `results/test_run_log.csv` (the only log of the run), git-ignored intermediates `data/derived/verify_sweep_test_*.parquet`.

## 2. The design as run
Identical to the validation run (`VALIDATION_RUN_PROTOCOL.md` section 2): anchors with >= 20 tokens, >= e events, crowd > 0; e in {10, 15, 20}, m in {4, 5, 6}; primary cell e = 15, m = 5, events arm, size-adjusted residual; arms loose, events, crowd; 4 placebos per seed anchor; canonical rank bins; **the pool fit is refit on the test window's own pool, never carrying dev or validation coefficients**; 2,000-resample percentile bootstrap with the seed recorded per cell; Delta = log 1.25.

## 3. What the preparation fixes in advance (D35; `results/test_prep.md`)
- **Power.** 49 seed anchors at the primary cell (rule c: underpowered); the placebo-only minimum detectable effect of the primary statistic is **1.325** (SE 0.1005), above Delta = 1.25 (above it in 8 of the 9 grid cells).
- **Consequence (rule a):** an equivalence statement is NOT allowed for the locked test. Cell classes for this window: *excess* (lo > 0; *beyond 25%* if lo > log 1.25), *deficit* (hi < 0; *beyond 25%* if hi < -log 1.25), and otherwise **no difference detected, not powered for equivalence** (a single class replacing "equivalent" and "inconclusive"). The script applies this mechanically from the preparation log (`equivalence_allowed` is logged).
- **Tiers (D21)** as in the validation protocol: strong = primary and all 18 events-arm and crowd-arm cells excess; partial = primary excess only; none otherwise; with robust (all 18 cells in one class) or grid-dependent.
- **Stability (rule b):** against dev every grid cell was flagged in the preparation (b_crowd 0.25 to 0.62 against 0.69 to 0.80; b_events +0.20 to +0.25). The run's own fit is used for the claim; both fits (dev, validation, test) are printed in the results and the instability is reported as a finding.
- **What the power means for reading the result.** At SE about 0.10, a true deficit of the size seen on dev (-0.181) and validation (-0.193) would give an interval that excludes 0 about half the time (power roughly 50%). A "no difference, not powered" outcome is therefore expected to be common and is not evidence against the dev and validation deficit; an excess would be a surprise and would be reported with the stability flags as a regime-dependent finding.

## 4. Wording (applied mechanically)
- **Excess (tier strong or partial):** "In the locked test window (a regime-shift stress test), seed anchors had more recurrers than matched placebos at equal size: [estimate] (95% interval [..]) at the primary cell; [robust / grid-dependent]; the pool fit differed from dev and validation (flagged)."
- **Deficit:** "In the locked test window, at equal size, seed anchors had fewer recurrers than matched placebos ([estimate], interval [..]), consistent with the dev and validation windows; the window is underpowered (49 seed anchors, minimum detectable effect 1.325)."
- **No difference, not powered for equivalence:** "The locked test window could not distinguish seed anchors from matched placebos (interval [..]); with 49 seed anchors and a minimum detectable effect of 1.325 it cannot rule out an effect of 25% in either direction and does not support equivalence." Never "no effect".
- Always: the scope sentence; the fit-instability finding; the right-censoring and regime caveats; never a claim about coordination or unlinkability.

## 5. How the windows are reported together (approved by Walker with the tag)
- **No pooled inference.** The design has no combined estimate or combined p-value across windows. A side-by-side table of the primary cell on dev (exploratory), validation (confirmatory) and the locked test (confirmatory stress test) is reported descriptively, with each window's seed-anchor count and minimum detectable effect.
- **Precedence.** The project's H1 outcome is the **validation window** (adequately powered: 83 seed anchors, MDE 1.154), tier none (deficit, robust). The locked test is a pre-declared single run in a different, short, underpowered regime; it can corroborate (same class), be uninformative (no difference), or contradict (excess), and in no case replaces or upgrades the validation outcome; a contradiction would be reported as regime dependence with the stability flags. (This departs from the earlier plan wording that the locked test carries G-H1; the departure is stated here, before the run, because the preparation showed the window cannot support an equivalence claim.)

## 6. Conditional stages
Stages 2 and 3 and stage 2b are not run on the locked test: they run only if the H1 tier is strong or partial (`EVAL_SPEC.md` 8.1), and the validation tier was none.

## 7. Single-run mechanics, deviations, verification
- **Done once.** A run that writes `results/locked_test_run.md` is the run. If it aborts without writing it (a technical fault), the partial log is removed, the cause is written in the deviations log before restarting, and nothing but the fault is changed. Any change to a parameter, grid, statistic or class after seeing a locked-test number is a deviation reported in the paper.
- **Verification.** After the run: `python scripts/verify_sweep.py --window test` (independent recount, fits, placebo cells, bootstrap with the recorded seeds, rule-(a)-aware classification) must pass before the result is quoted. The result is reported whatever it is.
- **Who may run it.** Only with Walker's explicit go in the session, after this protocol is approved, committed, pushed and tagged `locked-test-protocol`.

## 8. After the run
Ledger entry with the numbers and the verification; `PHASES.md` decision; gate G-H1 recorded with the sentence in section 5. The locked test for RQ-a (link recovery) is a separate evaluation with its own protocol and is not covered here.
