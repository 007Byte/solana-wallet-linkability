# Handoff: F-01 group-level recurrence (branch `explore/h1-followups`, 10 Oct 2026)

Provisional ID; the final `E-` number is assigned on `main` at integration. Full record: `docs/followups/FOLLOWUP_REGISTER.md` F-01; deviations FX-01, FX-02.

## What changed
- New `scripts/followup_group_recurrence.py`: reruns the frozen dev H1 sweep (same anchors, events, placebos, pool fit, bootstrap seeds; imports
  `eval/matching.py`, `signals/edges.py`, `eval/splits.py`) with recurrers counted as groups of wallets linked by funder, bundle or transfer after the
  deny-list. `--gate-only` runs the identity grouping only and writes nothing. Log rows are buffered and written after the report (protects the log from a crash).
- New `scripts/verify_followup_group_recurrence.py`: independent union-find, event-by-event recount from the PnL table, independent bootstrap; `--corrupt`.
- New `followup_results/followup_group_recurrence.md`, `followup_results/followup_log.csv` (104 rows). Git-ignored: `data/derived/followup_f01_*.parquet`,
  spill folder `data/tmp/followup_f01/`.
- No existing script, result file or shared document was modified.

## Commands run
```
.venv/Scripts/python scripts/followup_group_recurrence.py --gate-only      # 18/18 frozen cells reproduced, nothing logged
.venv/Scripts/python scripts/followup_group_recurrence.py                  # first try crashed (FX-01, nothing logged); rerun at 31ff18e completed
.venv/Scripts/python scripts/verify_followup_group_recurrence.py           # ALL CHECKS PASSED (201)
.venv/Scripts/python scripts/verify_followup_group_recurrence.py --corrupt # 13 failures, exit 1 (FX-02 before this)
.venv/Scripts/python -m pytest -q                                          # 87 passed
```
Note: the system `python` on PATH cannot import the package; use the worktree's `.venv`. The venv has no pyarrow, so Parquet I/O goes through DuckDB.

## Numbers (dev, exploratory; multiplicity denominator 104; no significance claim)
- Deciding variant (e = 15, m = 5, events arm; cap 100, own group kept, group crowd): address -0.181 (-0.251, -0.113); group -0.180 (-0.247, -0.116);
  difference +0.000 (-0.010, +0.010): **unchanged within the margin** (log 1.10).
- Group-size flag **raised** by the declared rule: earlier groups of seed anchors about 0.4% smaller than placebos', -0.004 (-0.008, -0.001).
- All 18 grid cells remain a deficit at group level; own group excluded, per signal, no cap, address crowd: no material change.
- Top-10 most-recurring groups (nine single wallets and one pair, each ahead of 6,558 to 9,474 of 12,300 anchors) dropped: deficit deeper, -0.240
  (-0.341, -0.146), difference -0.059 (-0.108, -0.023). Chosen on all anchors including seed anchors; a sensitivity check, not a result.

## What was not verified
- Edge builders and PnL table (covered by their own verify scripts on main, not rerun here).
- Event-by-event recount covers 20 sampled anchors and three variants (identity, main, own_excl); the other variants are checked through their saved histograms.
- Whether the universal early wallets are bots or services: not examined (would need its own record; no attempt to identify anyone).

## What the main register entry should say
"E-0xx (exploratory, dev; branch F-01). Group-level recurrence: counting recurrers as groups of wallets linked by funder, bundle or transfer (after the
deny-list, components capped at 100) leaves the H1 dev deficit unchanged: -0.180 (-0.247, -0.116) against -0.181 address level, paired difference +0.000
(-0.010, +0.010), inside the declared 10% margin; robust to excluding the anchor's own group, per signal, no cap and across the declared grid. Group-size
flag raised (seed anchors' earlier groups 0.4% smaller). Rotation among signal-linked wallets does not explain the deficit; rotation through unlinked
wallets is not measured. Not confirmatory; does not change the H1 outcome." Deviations FX-01 (crash, nothing logged) and FX-02 (weak first corruption test)
become `X-` rows. Suggested `docs/H1_WORDING.md` addition: "The deficit is not an artefact of counting addresses instead of signal-linked groups (dev,
exploratory)." Possible new record: universal early wallets (a few single wallets ahead of most anchors) and their role in the deficit; fits with F-03.
