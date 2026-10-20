# Glossary and the rules that govern the confirmatory work

Static reference, moved out of `docs/STATUS.md` on 20 Oct 2026 (D60) so that STATUS stays one page. Text is verbatim.

## The rules that govern the confirmatory work (do not skip)
- **Windows.** Dev is used for exploration (every test logged in `results/exploration_log.csv`: 1,921 rows on 10 Oct; count = correction family). Validation was used once for the H1 confirmatory run, **and from 10 Oct for the RQ-a model choice among 3 configurations (X-28), so it is no longer clean for RQ-a**; the locked test was run once for H1 (9 Oct) and has never been used for RQ-a. Neither confirmatory H1 run is rerun.
- **Frozen design.** Git tags: `pre-minactivity` (before any threshold), `prereg-frozen` (the H1 design), `validation-protocol` (the validation run). A change after a tag is a dated deviation in `PREREGISTRATION.md`, never a silent edit. Dev cannot support a confirmatory claim (its contrast was seen before the rules were fixed).
- **Guards.** `scripts/threshold_sweep.py --window val|test`, `scripts/placebo_diagnostics.py --window test` and `scripts/build_denylist.py --window test` refuse to run without a go string, refuse a second logged run and refuse to overwrite. The strings are safeguards against accidents, not secrets: **do not use them without Walker's explicit go in the session.** Replays for verification use `--no-log`.
- **Logs.** `exploration_log.csv` (dev only, 1,921 rows), `validation_prep_log.csv`, `validation_run_log.csv`, `test_prep_log.csv`, `test_run_log.csv`, `rqa_validation_log.csv` (RQ-a reads on validation, 337 rows on 10 Oct; never the locked test); one row per test; never delete rows.
- **Documentation while working (D60; this replaces the 'after every task' rule of D49).** A task ends with its register entry completed (and a deviation or decision line if there is one) and the narrative of the current milestone file; no number is copied elsewhere. The other documents are updated at milestone close-out (checklist in `docs/milestones/README.md`).
- **Verification.** Every new table or result has an independent verify script that recomputes it without the producing code; a verify script that cannot fail is not a verify script (each was shown to fail when its inputs were corrupted). Numbers in docs come only from scripts.
- **Ethics and safety** are in `CLAUDE.md` (no names, no seed addresses in git, no real-world identification, no real-time output).

## Glossary (the terms in the results)
- **Anchor**: a seed (KOL) wallet with >= 20 tokens first bought in the window, >= e events and crowd > 0; **placebo anchor**: an ordinary wallet with the same eligibility, matched on tokens, events and entry rank (crowd as a robustness arm).
- **Event**: (anchor, token) where the anchor first bought, was not the first buyer and spent >= 1 SOL. **Recurrer** of an anchor: a candidate wallet that entered the token strictly before the anchor on at least m of its events. **Crowd**: mean number of earlier buyers per event.
- **Size-adjusted residual** (primary statistic): log(recurrers + 0.5) minus its value predicted from the anchor's events and crowd by a regression fitted on non-seed anchors of the same window; the statistic compares a seed anchor's residual with its placebos'. 0 = no difference at equal size; negative = fewer recurrers.
- **Class and tier** (fixed in the run protocols): excess / deficit / equivalent within 25% / inconclusive; tier strong / partial / none; robust = all 18 grid cells in one class.
- **MDE**: minimum detectable effect from the placebo-vs-placebo null contrast (80% power, 5% two-sided), as a ratio; equivalence claims need it <= 1.25.
