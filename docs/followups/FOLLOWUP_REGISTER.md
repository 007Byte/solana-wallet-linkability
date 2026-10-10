# Follow-up register (branch `explore/h1-followups`)

Provisional records for the exploratory follow-up tests. Same standard as `docs/EXPERIMENT_REGISTER.md`
(`docs/RECORD_KEEPING_STANDARD.md`): a record is opened with status `proposed` **before** the test runs and completed the day it
finishes. `F-` and `FX-` IDs are provisional; final `E-` and `X-` numbers are assigned on `main` at integration.
Rules for this branch: `docs/followups/SECOND_SESSION_BRIEF.md`.

## Index

| ID | Title | Class | Window | Status | Final ID on main |
|---|---|---|---|---|---|
| F-01 | Group-level recurrence | E | dev | proposed | |
| F-02 | Mirror of H1: repeat followers | E | dev | not opened | |
| F-03 | Crowd turnover among earlier buyers | E | dev | not opened | |
| F-04 | Size-matched negatives for RQ-a | E | dev | not opened | |
| F-05 | Planted-effect check on the H1 statistic | E | dev | not opened | |

## Records

Copy this block for each test, set status `proposed` before running, and complete every field on the day it finishes.

```
### F-0n <title>
- **Class:** E.  **Serves:** H1 / H2.  **Window:** dev.  **Status:** proposed | running | done | superseded.
- **Q:** the question and the hypothesis it serves.  **Why:** why this test, what each outcome would mean.
- **Pre-registered / defined at:** exploratory (commit where this record was opened).
- **Method:** script and version, data, parameters, seeds, guards, log file (`followup_results/followup_log.csv`).
- **Result:** numbers with intervals (copied from the results file).  **Meaning:** interpretation, limits, what it does NOT show.
- **Verified:** independent script and what it does not cover.  **Files:** results file(s).  **Commit:** where it was run.
- **Related:** decisions, deviations, the assessment note section.  **Reviewed by:** name and date, or pending.
```

### F-01 Group-level recurrence
- **Class:** E.  **Serves:** H1 (RQ-b), and the bridge from RQ-a signals to RQ-b.  **Window:** dev only.  **Status:** proposed (10 Oct 2026; no number computed yet).
- **Q:** H1 speaks of "wallets or groups of wallets", but the primary statistic counts addresses. If the wallets that enter early are rotated across addresses
  that share a funder, a bundle or a transfer, address-level counting splits one recurring group into several non-recurring addresses. Does the dev deficit of the
  size-adjusted residual (-0.181, 95% -0.251 to -0.113 at e = 15, m = 5, events arm; `results/threshold_sweep.md`) shrink, vanish or flip when recurrers are
  counted as linked groups, with the identical collapse applied to the placebo anchors?
- **Deciding variant (one, declared now; added 10 Oct after review, before any number):** e = 15, m = 5, events arm, size-adjusted residual,
  **anchor's own group included, 100-wallet cap, group-level crowd**. This is the variant that runs through the same code path as the reproduction gate
  (method step 6: identity grouping must reproduce the published dev cells first). Only this variant classifies the outcome. Everything else (own group
  excluded, no cap, address-level crowd, per-signal groups, top-10 groups dropped, the rest of the grid, the crowd arm) is a **sensitivity check**: reported,
  never used to reclassify. The own-group-excluded variant is reported right beside the deciding one, because that is where a seed wallet's own linked
  wallets would otherwise be counted as "rotation".
- **Outcome rules, as numbers** (declared before any number). Notation at the deciding variant: G = mean group-level statistic over seed anchors, with 95%
  percentile bootstrap interval [G_lo, G_hi]; A = mean address-level statistic from the same run (must equal -0.181); D = mean over seed anchors of
  (group-level minus address-level per-anchor log-ratio), interval [D_lo, D_hi] from the same 2,000 resamples (paired, seed `cell_seed("f01_diff", 15, "events", "adj", 5)`).
  Small-change margin: log 1.10 = 0.0953 (declared now; a change of under 10% in recurrers relative to placebos is treated as no material change).
  Applied in this order, first match wins:
  - **Flip:** G_lo > 0. Address counting hides group recurrence ahead of seed anchors on dev; the deficit is at least partly a rotation artefact.
  - **Shrink:** D_lo > 0 (and not a flip). Rotation among signal-linked wallets explains part of the deficit; the share explained is reported as D / |A|.
  - **Deeper:** D_hi < 0. Group counting makes seed anchors look even less "entered-before" than placebos; reported as found.
  - **Unchanged:** D_lo <= 0 <= D_hi. Reported as "unchanged within the margin" if also -0.0953 < D_lo and D_hi < +0.0953, otherwise "no detectable
    change, not ruled out at 10%". Rotation among wallets linked by funder, bundle or transfer does not explain the deficit at this resolution.
  - **What any outcome is:** an exploratory observation on a window whose H1 contrast has already been seen (dev). A flip or a shrink is a **hypothesis**
    for a future fresh window, not a finding, and does not change the H1 outcome (validation, locked test). No significance claim is made for any cell.
    It says nothing about any person, nothing about coordination, and nothing about rotation through wallets that no public signal links.
- **Group-size control (declared now).** Large groups make recurrence easier for seed and placebo anchors alike, so size is compared, not assumed equal:
  for each anchor, the mean size (log) of the groups with an earlier member on its events, and the share of its group recurrers that have >= 2 wallets,
  reported separately for seed anchors and their matched placebos (mean log-ratio seed minus placebos, 95% interval, same bootstrap rule). If the group-size
  interval excludes 0, the deciding result is **flagged as hard to read** (a group-level change could come from seed anchors attracting larger groups rather
  than from rotation), and that flag travels with every sentence that quotes F-01.
- **Pre-registered / defined at:** exploratory, defined in this record before any group-level number was computed (commit: the one that adds this record).
- **Method** (new script `scripts/followup_group_recurrence.py`; it imports the frozen pieces and does not modify `scripts/threshold_sweep.py`):
  1. **Anchors, events, placebos, pool, fit, bootstrap: identical to the frozen dev sweep.** Same anchor floors (>= 20 tokens, >= e events, crowd > 0), same
     candidate exclusions (token creators, the dev deny-list `data/derived/denylist_dev.parquet`, seed wallets, the anchor itself; strictly earlier first buy),
     same canonical bins and placebo draws (`eval/matching.py`, `cell_seed("placebo", e, arm, wallet)`), same pool-only OLS of log(R + 0.5) on log events and
     log crowd refit per (e, m), same bootstrap seeds (`cell_seed("sweep", e, arm, stat, m)`, 2,000 resamples). Anchors stay single addresses; only the
     candidates (the wallets counted as recurrers) are collapsed.
  2. **Groups.** Connected components of the union of the funder, bundle and transfer edge tables for the dev window, built point-in-time with
     `signals.edges.build_window_edges` and `splits.as_builder_args("dev")` (the same builder and limits as the dev deny-list: max_row 20, max_tight 100),
     **after** removing every edge with a deny-listed end. Swap edges are not used (the brief names funder, bundle, transfer). No B2 or other model score is
     used. A wallet with no remaining edge is its own group.
  3. **Giant-component guard (declared now).** A component larger than 100 wallets (the project's tight-cluster limit, not tuned) is dissolved into singletons
     in the primary run, because a chain that large is more likely a service path that slipped the deny-list than one controller. Sensitivity arm: no cap.
  4. **Group-level counts.** For anchor A and group G: k(A, G) = number of A's events on which at least one member of G (an eligible candidate) first bought the
     token strictly before A. G is a recurrer if k >= m. Group crowd = mean over A's events of the number of distinct groups with an earlier member. The
     residual uses group R and group crowd (consistent units), with the pool fit redone at group level. Secondary: group R with the address-level crowd.
     *Clarifications (10 Oct, after commit d3bc3a2, before any run):* matching uses the anchor's address-level size (tokens, events, entry rank, and the
     address-level crowd for the crowd arm), so every variant uses exactly the frozen sweep's placebo sets in both arms; only the recurrence outcome changes.
     Eligibility stays the frozen one (address crowd > 0). If a variant leaves an anchor with no earlier group (possible only when its own group is
     excluded), that anchor is dropped from that variant's cells (a seed anchor with all its placebos; a placebo from its seed anchor's mean) and the count is reported.
  5. **The anchor's own group.** Wallets linked to the anchor are candidates at address level (only the anchor itself is excluded), so they stay candidates
     here (primary). Sensitivity arm: exclude every member of the anchor's own group. The number of anchors (seed and placebo) whose own group recurs is reported.
  6. **Reproduction check, same code path.** The script is also run with the identity grouping (every wallet its own group); it must reproduce the published dev
     cells exactly (primary cell -0.181 (-0.251, -0.113), seed 15550784, and every logged `adj` cell of `results/exploration_log.csv`). If it does not, stop and
     record a deviation; no group-level number is interpreted.
  7. **Reported:** the full declared grid (e in {10, 15, 20}, m in {4, 5, 6}, events and crowd arms) for the size-adjusted residual at address and group level
     and the paired difference (same bootstrap resamples, so the interval is for the difference itself); per-slot and raw count at the primary cell only.
     The deciding variant is the one named above; the rest are sensitivity checks.
  8. **Service-wallet check:** group-size distribution among candidate wallets (count of groups, share of candidates in groups of size >= 2, quantiles,
     largest), before and after the cap, overall and separately for the earlier buyers of seed anchors and of their placebos; the 10 groups that recur on the most anchors, by size and anchor count only (no addresses); a sensitivity that drops
     those 10 groups. Per-signal decomposition (funder only, bundle only, transfer only) at the primary cell.
  - **Guards:** dev window only; no validation or locked-test data read; no go string; seed anchors appear only as counts and `KOL_nnn` if at all; no addresses in
    any output file. Every cell of every variant (sensitivity checks included) is logged to `followup_results/followup_log.csv`
    (`explog.log_test(..., path=...)`); its total row count at the time of reporting is the multiplicity denominator and is quoted with the result. Intervals
    are not corrected for the number of cells, and no significance claim is made.
- **Verification (planned):** `scripts/verify_followup_group_recurrence.py`, independent of the producing SQL: (a) rebuilds the components from the saved
  deny-filtered edge list with a plain union-find and compares every label; (b) for a random sample of anchors recomputes group k(A, G), group R(m) and group
  crowd event by event from the PnL table in pandas; (c) recomputes the pool fit, residuals and every logged cell (incl. paired differences) with an independent
  bootstrap; (d) checks that the placebo sets equal the frozen sweep's (`data/derived/verify_sweep_plc.parquet`); (e) is shown to fail on a corrupted input.
- **Result:** pending.  **Meaning:** pending.  **Verified:** pending.
- **Files (planned):** `followup_results/followup_group_recurrence.md`, `followup_results/followup_log.csv`; intermediates `data/derived/followup_f01_*.parquet`
  (git-ignored).  **Commit:** pending.
- **Related:** `docs/technical_document/RESEARCH_ASSESSMENT_AND_NEXT_TESTS.md` T1; D28, D29 (frozen design); `docs/H1_WORDING.md`.  **Reviewed by:** pending (Walker).

## Deviations and errors on this branch

| ID | Date | What happened | Effect | What was done |
|---|---|---|---|---|
| FX-01 | 10 Oct 2026 | The first logged F-01 run (commit 9b46ee2) crashed with a segmentation fault (exit 139) while computing the `own_excl` variant, after `identity` and `main`; the query joined the group-label table twice inside one large join, with DuckDB spilling to `data/tmp`, which the main session also uses. | None on the record: log rows are buffered until the report is written, so nothing reached `followup_results/followup_log.csv` and no result file was written. Intermediate parquet files of `identity` and `main` were written and are overwritten by the rerun. No group-level number was read from them. | `group_hist` now materialises the candidates' and anchors' groups once (same definitions, one join); DuckDB spills to its own folder `data/tmp/followup_f01`, memory limit 8 GB. The rerun checks the reproduction gate again through the changed code path. |
