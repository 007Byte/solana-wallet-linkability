# Locked-test run protocol drafted (not run)

- **When:** 2026-10-09 16:53
- **Who:** Walker + agent
- **Task:** W2-27
- **Commits:** this session; `bac6b30` (test preparation) was pushed first; the commit with this work is NOT pushed and the tag `locked-test-protocol` does not exist yet

## What changed
- `docs/LOCKED_TEST_RUN_PROTOCOL.md` (new, DRAFT): the one logged run (`scripts/threshold_sweep.py --window test --go RUN-LOCKED-TEST-ONCE`), input checksums (PnL parquet, test deny-list 1ecf702c..., seed registry hash), the design as run (identical to validation; fit refit on the test pool), what the preparation fixes in advance (49 seed anchors, MDE 1.325 above Delta: no equivalence statement, one class "no difference detected, not powered for equivalence", both fits reported), wording, **a proposed rule for reporting the windows together** (side by side, no pooling; the validation window is the H1 outcome; the locked test can corroborate, be uninformative or contradict but never replaces it; this departs from the earlier plan wording and needs Walker's approval), stages 2, 3, 2b not run, single-run mechanics.
- `scripts/threshold_sweep.py --window test` (guarded; log `results/test_run_log.csv`, `explog.TEST_RUN_LOG_PATH`; intermediates `_test`; classification applies rule (a) from the test preparation log and logs `equivalence_allowed`; a stability table against dev and validation is printed for the test window); `--rehearse-test-render` (dev data, `--no-log` only) exercises those test-specific parts without touching the test window. `scripts/verify_sweep.py` takes `--window test` and is rule-(a)-aware. Tests: guard (`--window test` refuses without or with a wrong go string and with `--no-log`), `explog` test-run log.
- `PREREGISTRATION.md` pointer, D36 in `PHASES.md`, W2-27 in `TASKS.md`, `CLAUDE.md` map.

## How it was verified
- `pytest` 65 passed. A dev replay of the modified sweep reproduces the committed dev tables exactly (only the classification section gained a line about equivalence being allowed); `verify_sweep.py` passes for dev and for val (the validation run row predates the `equivalence_allowed` field, handled in the comparison). The guard was exercised: `--window test` refuses and no `locked_test_run*` or `verify_sweep_test_*` file exists.
- The rehearsal on dev data rendered the test-specific parts: with the test preparation log's MDE (1.325) equivalence is reported as not allowed, and the stability table against dev and validation prints (dev values trivially equal on dev data).
- NO locked-test KOL-versus-placebo number has been computed.

## NOT verified / boundaries
- The test code path has not been run on test data (by design); it shares the code with dev and validation apart from the window, suffix, log path, guards, the rule-(a) lookup and the stability table, which the rehearsal exercised on dev data. A fault would be a technical fault under section 7.
- Section 5 (reporting rule and precedence) is my proposal; the classification and wording (sections 3 and 4) restate D35 and the validation protocol. Walker approved sections 3, 4 and 5 as written (by the instruction to push and tag), 9 Oct, before the tag.

## State left behind
- Protocol approved by Walker (sections 3, 4 and 5 as written), pushed and tagged `locked-test-protocol`. The locked test has not been run; it needs Walker's explicit go.

## Handoff
- Walker: read sections 3, 4 and 5 of `docs/LOCKED_TEST_RUN_PROTOCOL.md` (section 5 is the one that needs a decision: whether the validation window is the project's H1 outcome and the locked test a stress test); say push and tag `locked-test-protocol`; say go.
- Other open items: Week 2 board (null model W2-03, B0 W2-02, G-KOL go decision, W2-10, W2-17, W2-13, W2-05), the RQ-a locked-test protocol (separate).

## Do not redo
- Do not run `--window test` without Walker's explicit go. Do not edit the protocol after the tag; any change is a dated deviation.
