# Handoff: F-02 repeat followers, the mirror of H1 (branch `explore/h1-followups`, 10 Oct 2026)

Provisional ID; the final `E-` number is assigned on `main` at integration. Full record: `docs/followups/FOLLOWUP_REGISTER.md` F-02. No deviation.

## What changed
- New `scripts/followup_followers.py` (imports the matching and residual helpers of `scripts/followup_group_recurrence.py`; `--gate-only`; log rows
  buffered until the report is written) and `scripts/verify_followup_followers.py` (`--corrupt`).
- New `followup_results/followup_followers.md`; 37 rows added to `followup_results/followup_log.csv` (141 in total). Git-ignored:
  `data/derived/followup_f02_*.parquet`, spill folder `data/tmp/followup_f02/`.
- No existing script, result file or shared document was modified.

## Commands run
```
.venv/Scripts/python scripts/followup_followers.py --gate-only        # direction "before": 18/18 frozen cells, nothing logged
.venv/Scripts/python scripts/followup_followers.py                    # at b8bca4e
.venv/Scripts/python scripts/verify_followup_followers.py             # ALL CHECKS PASSED (123)
.venv/Scripts/python scripts/verify_followup_followers.py --corrupt   # fails, exit 1
.venv/Scripts/python -m pytest -q                                     # 87 passed
```

## Numbers (dev, exploratory; multiplicity denominator 141; no significance claim)
- Deciding cell (e = 15, m = 5, events arm): followers +0.032 (-0.101, +0.171), **no difference detected** (interval inside +-log 1.25, descriptive).
- Predecessors (frozen H1 dev cell) -0.181 (-0.251, -0.113); paired F - A +0.213 (+0.095, +0.336), descriptive.
- Grid: all 18 follower cells contain 0 (-0.001 to +0.092). 1-hour horizon +0.131 (-0.001, +0.266); first-hour follower crowd of seed anchors about 12%
  above placebos, +0.111 (+0.019, +0.201).

## What was not verified
- PnL table and deny-list (their own verify scripts on main). The event-by-event recount covers 20 sampled anchors.
- No placebo-only MDE for the follower statistic, so no equivalence statement is possible.

## What the main register entry should say
"E-0xx (exploratory, dev; branch F-02). Mirror of H1: seed anchors have as many repeat followers as matched placebos at equal size (+0.032, -0.101 to
+0.171, no difference detected; all 18 grid cells contain 0), while they have fewer repeat predecessors (-0.181); paired difference +0.213 (+0.095,
+0.336). The H1 deficit is direction-specific on dev, not a general shortage of repeat wallets around seed anchors' tokens. Not a positive control (no
excess). Says nothing about any person, copy trading or coordination; not confirmatory; does not change the H1 outcome."
Suggested `docs/H1_WORDING.md` addition (exploratory): "On the development window the shortfall concerns wallets entering before the KOL wallet only;
repeat entry after it is at the placebo level."
Possible later record: the 1-hour follower sensitivity (leans positive, interval touches 0) together with the first-hour crowd imbalance.
