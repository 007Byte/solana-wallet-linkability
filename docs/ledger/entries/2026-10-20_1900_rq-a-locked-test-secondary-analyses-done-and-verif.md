# RQ-a locked-test secondary analyses done and verified (E-036, D58)

- **When:** 2026-10-20_1900
- **Who:** Walker Yturbides + Claude
- **Task:** W2-37
- **Commits:** the commit recording this entry; script and verifier commits 6545810, b9c2135, 09fce44 (after the pushed daf831e)

## What changed
- On Walker's go ("start the secondary analyses", 20 Oct), pushed `daf831e` (primary result and records), then opened E-036 (proposed) and ran protocol section 6 with `scripts/rqa_test_secondary.py --go RUN-RQA-SECONDARY-ANALYSES`: parts failure, offset, variants, report. New: `results/rqa_test_secondary.md`, `results/rqa_test_secondary_log.csv` (233 rows), `scripts/rqa_test_secondary.py`, `scripts/verify_rqa_test_secondary.py` (22 checks and a self-test), `tests/test_rqa_secondary_guard.py`, a log path in `eval/explog.py`.
- Records: E-036 done, X-33 (stopped first attempt of two parts), D58, STATUS, ROADMAP, TASKS, PAPER_OUTLINE (C14), RQA_WORDING (robustness sentence), results/README, LEDGER snapshot, CLAUDE.md (next decision D59).

## Results
- Variants (eight floor and template settings, configuration C, full evaluation): transfer STABLE (+0.541 to +0.655); funder FRAGILE (+0.162 to +0.565; lower bound -0.070 at floor 10); bundle FRAGILE (+0.112 to +0.348; lower bound -0.001 at floor 5 with the template filter). All point estimates positive. Offset: OFFSET-FREE in every cell (AUC differences -0.001 to -0.004, KS at most 0.014). Failure analysis repeats E-032. Stability across windows: funder and bundle test gains smaller than validation, transfer larger. No class of E-034 changes.

## How it was verified
- `python scripts/verify_rqa_test_secondary.py`: ALL CHECKS PASSED (22 checks, 0 mismatches). `--selftest`: all 3 corruptions detected. `pytest` run before the commit (see the commit).

## Not verified
- Replay determinism of the three computing parts was not run. Ninad has not read the secondary scripts (X-21 stays open). Variant intervals use 500 repetitions, not 2,000.

## State left behind
- All of this committed locally; the push of `daf831e` is done, nothing after it is pushed. The follow-up branch and worktree were not touched. The locked-test window is now used up for RQ-a: no further confirmatory claim is possible on it.

## Handoff: next steps for whoever picks this up
- Walker decides when to push. Report wording for RQ-a per `docs/RQA_WORDING.md` (funder and bundle not supported; fragility stated as a limit, not a rescue). Remaining board items: W2-30 Ninad review of E-001..E-036, M9 RQ-c, M10 regeneration from a clean checkout, W2-38 TEAM_BRIEF refresh, hours log, prompt archive decision.
- The follow-up results (F-01 to F-03) still need re-verification on main before E-, X- and D- numbers (D56).

## Do not redo
- Do not rerun any part of E-034 or E-036 on the locked test to look for a different answer; a change is a dated deviation.

## Open questions
- Whether to push now. Whether Ninad reviews the secondary scripts with the rest of the RQ-a code (W2-30).
