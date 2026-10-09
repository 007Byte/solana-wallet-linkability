# Threshold sweep and exploration log built; raw KOL excess is a size effect

- **When:** 2026-10-09 14:38
- **Who:** Walker + agent
- **Task:** W2-19, W2-20
- **Commits:** (this session; not pushed)

## What changed
- Walker approved W2-19 and W2-20 and put W2-21 on hold (D26). W2-22 still waits.
- `src/wallet_linking/eval/explog.py` + `tests/test_explog.py`: the exploration log. One CSV row per test (script, params, aggregate result); it refuses any window but `dev`; `count()` is the correction family. File: `results/exploration_log.csv` (tracked; no addresses).
- `scripts/threshold_sweep.py`: RQ-b stage 1 sweep on the development window. Per anchor, R(m) = candidates before the anchor on at least m events; KOL anchors compared with matched placebo anchors. Swept m in 3,4,5,6,8,10,15,20; anchor tokens T in 5,10,20,40; loose vs strict control matching (64 cells). Plus size diagnostics. Output `results/threshold_sweep.md`.

## How it was verified
- `pytest` 52 passed before; the new `test_explog.py` adds 4 (run alone: 4 passed).
- The script is deterministic (anchors sorted; two consecutive runs gave identical tables apart from the log count line). A first run showed different numbers because anchor order was not fixed; that was fixed before the final runs.
- Numbers (T = 20, strict): KOL anchors 71; median events 77 vs 43 for matched placebos (mean log-ratio +0.46, CI +0.33 to +0.59); raw recurrer excess +0.3 to +0.6 in 47 to 57 of 64 cells; per earlier-buyer slot (R / events x crowd) the excess is +0.10 at m = 3 and 4 (CI just above 0), and indistinguishable from 0 for m >= 5 (e.g. m = 10: +0.07, CI -0.06 to +0.19; m = 20: -0.03).
- NOT verified: no independent re-computation of the sweep (the per-table verification pattern, a verify script, is not written); the size-normalised statistic is my own choice, not agreed; placebos are matched on tokens (and entry rank) only, not on events.

## State left behind
- Interpretation: the raw excess is mostly that KOL anchors have more events, not evidence for H1 (consistent with the earlier exploratory test, which found no support). No threshold has been chosen for validation, and none should be until Walker decides MIN_ACTIVITY and the rule in `PREREGISTRATION.md` item 6.
- The log holds 286 tests: four runs of the sweep (the first three included a size-confound fix and a reproducibility fix) plus diagnostics. Do not delete rows; they count.
- Validation and the locked test were not touched.

## Handoff: next steps for whoever picks this up
- Walker: decide MIN_ACTIVITY and whether the size-normalised statistic (or event-matched placebos) should be the stage 1 statistic; then thresholds for validation are chosen from the curve and written in `PREREGISTRATION.md` item 6.
- Add a verify script for the sweep (independent recomputation of R for a few anchors from raw trades).
- W2-22 (specificity KOL-a vs KOL-e, size-only baseline) after Walker's go. W2-21 stays on hold.

## Do not redo
- Do not rerun the sweep casually: every run adds 64+ rows to the correction family.
- Do not quote the raw log-ratio cells as support for H1.

## Open questions
- Should placebo matching include event count (and crowd), so the size effect is removed by design rather than by a diagnostic?
