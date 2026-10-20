# Follow-up register (branch `explore/h1-followups`)

Provisional records for the exploratory follow-up tests. Same standard as `docs/EXPERIMENT_REGISTER.md`
(`docs/RECORD_KEEPING_STANDARD.md`): a record is opened with status `proposed` **before** the test runs and completed the day it
finishes. `F-` and `FX-` IDs are provisional; final `E-` and `X-` numbers are assigned on `main` at integration.
Rules for this branch: `docs/followups/SECOND_SESSION_BRIEF.md`.

## Index

| ID | Title | Class | Window | Status | Final ID on main |
|---|---|---|---|---|---|
| F-01 | Group-level recurrence | E | dev | done (unchanged within the margin; size flag raised) | |
| F-02 | Mirror of H1: repeat followers | E | dev | done (no difference detected; deficit is direction-specific) | |
| F-03 | Crowd turnover among earlier buyers | E | dev | done (lower turnover; dilution does not explain the deficit) | |
| F-04 | Size-matched negatives for RQ-a | E | dev | done (the gain survives size matching in all three signals) | |
| F-05 | Planted-effect check on the H1 statistic | E | dev | done (about 20 planted wallets needed; rotation hides insiders; 10% rotation of the existing crowd reproduces a deficit of the measured size) | |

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
- **Class:** E.  **Serves:** H1 (RQ-b), and the bridge from RQ-a signals to RQ-b.  **Window:** dev only.  **Status:** done (opened as proposed 10 Oct 2026 at d3bc3a2; run and verified 10 Oct).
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
- **Result** (10 Oct 2026; copied from `followup_results/followup_group_recurrence.md`; 104 logged tests in `followup_results/followup_log.csv`, the
  multiplicity denominator; no significance claim):
  - Reproduction gate: PASS, 18 of 18 frozen dev `adj` cells reproduced exactly through the same code path (primary -0.181 (-0.251, -0.113), seed 15550784);
    70 seed and 12,230 pool anchors, 7 dropped for no earlier buyer, as in the frozen sweep.
  - **Deciding variant (e = 15, m = 5, events arm): A = -0.181 (-0.251, -0.113); G = -0.180 (-0.247, -0.116); D = +0.000 (-0.010, +0.010).
    Classification by the declared rules: UNCHANGED WITHIN THE MARGIN** (D interval inside +-0.0953).
  - **Group-size control: flag RAISED by the declared rule.** Mean log size of earlier groups, seed minus placebos, -0.004 (-0.008, -0.001) (seed anchors'
    earlier groups about 0.4% smaller); share of recurring groups with >= 2 wallets +0.000 (-0.009, +0.009). The flag is mechanical and travels with the
    result; its size is very small and points to slightly smaller, not larger, groups for seed anchors.
  - Grid: group-level deficit in all 18 cells (-0.116 to -0.213); differences -0.004 to +0.012; three m = 6 cells have a difference interval just above 0
    (largest +0.012 (+0.003, +0.022)), all far inside the margin. Secondaries at group level: per-slot -0.189 (-0.264, -0.122); raw -0.002 (-0.116, +0.121).
  - Sensitivity (e = 15, m = 5, events arm; difference vs address): own group excluded -0.001 (-0.011, +0.009), group level -0.182 (12 pool anchors dropped,
    all their earlier buyers were in their own group; no seed anchor dropped); no cap -0.025 (-0.056, +0.004); address crowd +0.003 (-0.004, +0.011);
    funder only +0.009 (-0.008, +0.028); bundle only +0.003 (-0.000, +0.006); transfer only +0.002 (-0.002, +0.007); crowd arm similar throughout.
    **Top-10 groups dropped: -0.059 (-0.108, -0.023), group level -0.240 (-0.341, -0.146).**
  - Groups: 19.0% of 724,860 candidate wallets are in a multi-wallet group (cap 100; median size 2, 99th percentile 68); without the cap 24.7%, with one
    component of 48,228 wallets (242 components above 100, mostly bundle and transfer chains). Earlier buyers of seed anchors: 15.1% in multi-wallet groups,
    placebos 16.5%. **The ten most-recurring "groups" are nine single wallets and one pair, each recurring (m = 5) ahead of 6,558 to 9,474 of the 12,300
    anchors.**
- **Meaning:** Counting recurrers as groups linked by funder, bundle or transfer leaves the dev deficit where it was: rotation among wallets that public
  signals link does not explain it, at this resolution, on this window. The negative H1 result is therefore not an artefact of address-level counting of
  signal-linked groups. Holds with the anchor's own group excluded, per signal, without the cap and across the grid. **Hypothesis for later, not a finding:**
  a handful of single wallets enter before most anchors of every kind (universal early buyers that the hub-based deny-list does not catch, since they need
  not be linked to anyone); removing them makes the seed-anchor deficit larger, so they contribute recurrers to seed anchors at least as much as to
  placebos. Caveat on that sensitivity: the ten were chosen on all e = 15 anchors, seed anchors included. This bears on F-03 (crowd turnover) and the
  cause of the deficit, and would need its own record.
- **What it does NOT show:** nothing about rotation through wallets that no public signal links (fresh, unfunded-by-shared-signer wallets); nothing
  about any person or about coordination; not confirmatory (dev window, contrast seen before); it does not change the H1 outcome (validation, locked test).
  Groups are a proxy for common control.
- **Verified:** `scripts/verify_followup_group_recurrence.py`: ALL CHECKS PASSED (201): union-find partitions and sizes equal the saved labels for main,
  nocap and each signal; no edge has a deny-listed end; placebo sets identical to the frozen sweep's; R(m) and crowd follow from the saved histograms for
  all 12,300 anchors in all nine variants; 20 sampled anchors (10 seed, 10 pool) recomputed event by event from the PnL table for identity, main and own_excl;
  every logged cell, difference, fit, size control and the classification recomputed with an independent bootstrap. `--corrupt` (one seed anchor's R5 + 1,
  all edges of one wallet removed) gives 13 failures, exit 1 (a first version that removed one edge was not caught, because one edge on a cycle does not
  change the partition; strengthened before the final check). Not covered: the edge builders and PnL table (their own verify scripts); event-by-event
  recount for the other six variants (covered only through the saved histograms); the design choices.
- **Files:** `followup_results/followup_group_recurrence.md`, `followup_results/followup_log.csv` (104 rows); intermediates `data/derived/followup_f01_*.parquet`
  (git-ignored).  **Commit:** run at 31ff18e (after FX-01); results committed with the handoff note.
- **Related:** `docs/technical_document/RESEARCH_ASSESSMENT_AND_NEXT_TESTS.md` T1; D28, D29 (frozen design); `docs/H1_WORDING.md`; FX-01;
  `docs/followups/HANDOFF_F-01.md`.  **Reviewed by:** pending (Walker).

### F-02 Mirror of H1: repeat followers
- **Class:** E.  **Serves:** H1 (RQ-b), as a mirror and a would-be positive control.  **Window:** dev only.  **Status:** done (opened as proposed 10 Oct 2026 at 513736a; run and verified 10 Oct).
- **Q:** Do the same wallets repeatedly enter seed anchors' tokens **after** the anchor more often than they do after matched placebo anchors, at equal
  size? H1 asked about entering before; the deficit there (-0.181 on dev) leaves open whether the specific relationship runs the other way.
- **Stated in advance:** an excess of repeat followers is **not evidence about any person, not evidence of copy trading or coordination, and not H1**.
  Later entry by the same wallets is what any public visibility of a wallet's buys would produce (trackers, alerts, leaderboards), among other mechanisms;
  this test cannot tell them apart. It is an exploratory observation on a window whose H1 contrast has been seen; any pattern is a hypothesis, not a finding.
- **Deciding cell (one, declared now):** e = 15, m = 5, events arm, size-adjusted residual with followers, unbounded horizon within the window.
  Notation: F = mean over seed anchors of the follower log-ratio, 95% percentile bootstrap interval [F_lo, F_hi] (2,000 resamples, seed
  `cell_seed("sweep", 15, "events", "adj", 5)` as in the frozen design, so it resamples the same anchors as A).
- **Outcome rules, as numbers** (first match wins): **follower excess** if F_lo > 0; **follower deficit** if F_hi < 0; otherwise **no difference
  detected**, with the descriptive note "interval inside +-log 1.25" if -0.2231 < F_lo and F_hi < +0.2231. No equivalence claim is made: no placebo-only
  minimum detectable effect is computed for this statistic. Reported beside it, descriptive only: the per-anchor paired difference follower minus
  predecessor log-ratio (F - A, seed `cell_seed("f02_diff", 15, "events", "adj", 5)`), so an asymmetry is stated with its own interval.
- **Positive-control reading:** a follower excess would show the statistic and matching can register an excess on these anchors; no excess says nothing
  about power (F-05 addresses power).
- **Method** (new script `scripts/followup_followers.py`; imports the F-01 helpers for matching and the residual; `scripts/threshold_sweep.py` unchanged):
  1. Anchors, events, eligibility (address-level earlier crowd > 0), placebo sets (events and crowd arms, exactly the frozen sweep's), candidate exclusions
     (token creators, dev deny-list, seed wallets, the anchor itself), bins and bootstrap seeds: identical to the frozen dev sweep. Only the direction changes.
  2. **Follower** of anchor A on event (A, token): an eligible candidate whose first buy of the token is **strictly later** than A's first buy (key
     (block_slot, block_index), ties excluded in both directions) **and inside the dev window** (first_buy_ts < 15 Jan 2025 00:00 UTC), so nothing from the
     validation window is read. R_after(m) = number of wallets that follow A on at least m of A's events. Follower crowd = mean number of followers per event.
  3. Size-adjusted residual: pool-only OLS of log(R_after + 0.5) on log events and log follower crowd, refit per (e, m); seed anchor residual minus the mean
     residual of its matched placebos. Anchors with follower crowd 0 are dropped from the cells (seed anchor with its placebos; placebo from its seed anchor's
     mean) and counted. Secondaries at the deciding cell: per-slot and raw count.
  4. **Reproduction gate:** the same code with the direction set to "before" must reproduce the 18 frozen dev `adj` cells exactly; otherwise stop, deviation.
  5. **Sensitivity checks** (reported, never reclassify): (a) the full declared grid and the crowd arm; (b) a 1-hour horizon (followers within 3,600 s after
     A's first buy, follower crowd counted the same way; also removes most end-of-window censoring); (c) size balance of the follower crowd, seed minus
     placebos (log ratio, interval), because placebos are matched on the earlier crowd, not the later one, and seed anchors entering later in the window have
     less time for followers (the residual adjusts for follower crowd; the balance shows how much it has to).
  - **Guards:** dev only; no validation or locked-test rows (the window bound in step 2); no go string; no addresses or seed identities in any output;
    every cell logged to `followup_results/followup_log.csv` (104 rows before F-02; the total after the run is the multiplicity denominator); no
    significance claim; intervals not corrected for the number of cells.
- **Verification (planned):** `scripts/verify_followup_followers.py`: (a) placebo sets equal the frozen sweep's; (b) for sampled seed and pool anchors,
  followers, R_after(m) and follower crowd recomputed event by event from the PnL table in pandas, for both horizons, including the window bound;
  (c) R(m) and crowd from the saved histograms for all anchors; (d) pool fits, every logged cell, the F - A difference and the classification recomputed with an
  independent bootstrap; (e) `--corrupt` must fail.
- **Result** (10 Oct 2026; copied from `followup_results/followup_followers.md`; the log holds 141 tests after F-02, the multiplicity denominator; 37 of
  them are F-02's; no significance claim):
  - Reproduction gate: PASS (direction "before", 18 of 18 frozen dev cells, primary -0.181 (-0.251, -0.113)).
  - **Deciding cell (e = 15, m = 5, events arm): F = +0.032 (-0.101, +0.171), 70 seed anchors, 51% above 0. Classification: NO DIFFERENCE DETECTED**
    (interval inside +-log 1.25, descriptive only; no equivalence claim).
  - Descriptive: paired F - A = +0.213 (+0.095, +0.336): per seed anchor, the follower log-ratio is higher than the predecessor log-ratio.
  - Grid: followers -0.001 to +0.092 in all 18 cells, every interval contains 0. Secondaries: per-slot +0.076 (-0.050, +0.208); raw +0.151 (-0.030, +0.332).
  - 1-hour horizon: events arm +0.131 (-0.001, +0.266), crowd arm +0.088 (-0.033, +0.207).
  - Follower-crowd balance (seed minus placebos, log): any time +0.016 (-0.087, +0.122); **1 hour +0.111 (+0.019, +0.201)**: seed anchors draw about 12% more
    later buyers in the first hour than their placebos (the residual adjusts for it).
  - Pool fit for followers: b_events 1.79, b_crowd 0.69 (predecessors 1.38, 0.76). 12 pool anchors had no follower in the window (dropped); no seed anchor.
- **Meaning:** Seed anchors are not distinguishable from matched placebos in repeat followers, while they have fewer repeat predecessors (the H1 deficit).
  The deficit is therefore direction-specific on dev: it is not a general shortage of repeat wallets around seed anchors' tokens. The H1 mirror gives no
  excess, so it does not serve as a positive control (says nothing about the statistic's power; F-05). The 1-hour sensitivity leans positive with an
  interval touching 0, alongside a real first-hour crowd imbalance; it is a possible lead for a later test, not a result.
- **What it does NOT show:** nothing about any person, copy trading or coordination; no equivalence (no placebo-only MDE for this statistic); the F - A
  difference compares two statistics with different pool fits and crowds, so it is descriptive; not confirmatory (dev, contrast seen); does not change H1.
  Followers after the window's end are not counted (window bound), which shortens the horizon for late anchors.
- **Verified:** `scripts/verify_followup_followers.py`: ALL CHECKS PASSED (123): placebo sets identical to the frozen sweep's; R(m) and crowd from the saved
  histograms for all 12,300 anchors in the three variants; 20 sampled anchors (10 seed, 10 pool) recomputed event by event from the PnL table for before,
  after and after_1h, including the window bound (158 later first buys after the window's end seen and excluded) and the horizon; pool fits, every logged
  cell, F - A, both balances and the classification recomputed with an independent bootstrap. `--corrupt` (seed anchor R5 + 1 in after, one histogram row
  removed in after_1h): fails, exit 1. Not covered: PnL table and deny-list (own verify scripts), design choices.
- **Files:** `followup_results/followup_followers.md`, `followup_results/followup_log.csv`; intermediates `data/derived/followup_f02_*.parquet` (git-ignored).
  **Commit:** run at b8bca4e; results committed with the handoff note.
- **Related:** `docs/technical_document/RESEARCH_ASSESSMENT_AND_NEXT_TESTS.md` T2; D28, D29; F-01; `docs/followups/HANDOFF_F-02.md`.  **Reviewed by:** pending (Walker).

### F-03 Crowd turnover among earlier buyers
- **Class:** E.  **Serves:** H1 (RQ-b), cause of the deficit.  **Window:** dev only.  **Status:** done (opened as proposed 10 Oct 2026 at 8b13dab; run and verified 10 Oct).
- **Q:** Is the crowd of wallets that buy a seed anchor's tokens before it more transient (a larger share of brand-new or nearly new wallets) than the
  crowd before matched placebo anchors? If so, the H1 deficit could be plain dilution: fewer earlier buyers are around long enough to recur. F-01 found no
  group-level recovery and F-02 found the deficit is specific to the "before" side, so dilution of the earlier crowd is the next candidate.
- **Definitions (declared now; point-in-time only, nothing after the earlier buyer's own buy is used):**
  - **Earlier-buyer slot:** (event of anchor A, eligible candidate w) with w's first buy of the token strictly before A's, the same candidates and
    exclusions as the frozen sweep (creators, dev deny-list, seed wallets, the anchor itself).
  - **Prior tokens of w at that slot:** the number of other tokens w had first-bought strictly before its first buy of this token (ordering by first-buy key
    (block_slot, block_index); ties count as not before), over the whole pre-migration PnL table (MELT has no earlier data).
  - **First-time** (deciding): prior tokens = 0, i.e. this buy is the wallet's first in the data.
  - **One-off, point-in-time stand-in** (sensitivity): prior tokens <= 2. A literal one-off ("never buys again") needs the wallet's future and is
    excluded by the point-in-time rule; it is not computed.
  - **Burn-in:** the data begin on a fixed day, so every wallet looks first-time at the start. Only events whose anchor first buy is at least 7 days after
    the earliest first buy in the PnL table enter the shares (the script prints that date). Anchors with no event after the burn-in are dropped and counted.
  - **Anchor turnover share** = first-time slots / all earlier-buyer slots over its events after the burn-in (slot-weighted).
- **Statistic (deciding):** e = 15, events arm, the frozen placebo sets. **Time-adjusted residual:** pool-only OLS of the anchor's first-time share on log
  events, log crowd (after burn-in) and the mean day of its events (the share is expected to drift with time and placebos are not matched on time), then
  T = mean over seed anchors of (seed residual minus the mean residual of its placebos), in share units; 95% percentile bootstrap, 2,000 resamples, seed
  `cell_seed("f03", 15, "events", "first_time", "adj")`.
- **Outcome rules, as numbers** (first match wins; margin 0.02 = 2 percentage points of share, declared now):
  **higher turnover** if T_lo > 0; **lower turnover** if T_hi < 0; otherwise **no difference detected**, noted "within 2 points" if -0.02 < T_lo and T_hi < +0.02.
  Reading: higher turnover alongside F-01 (no group recovery) is consistent with dilution as part of the deficit's cause, a **hypothesis** only; lower or no
  difference means a more transient earlier crowd does not explain it. Whatever the outcome: about wallets' trading histories only, nothing about any person;
  not confirmatory (dev, H1 contrast seen); does not change the H1 outcome.
- **Secondary, does turnover account for the deficit (reported, does not classify):** the H1 size-adjusted residual (e = 15, m = 5, events arm) refit with
  the anchor's first-time share and mean event day as extra pool covariates, on the anchors that survive the burn-in; reported with the plain H1 residual on
  the same anchors and their paired difference (seed `cell_seed("f03_h1", 15, "events", 5)`).
- **Sensitivity checks** (reported, never reclassify): raw matched difference of shares (no adjustment); the <= 2 prior-tokens definition; no burn-in;
  crowd arm; e = 10 and 20.
- **Reproduction gate:** the same code path's plain H1 residual on all anchors (no burn-in) must reproduce the frozen primary cell -0.181 (-0.251, -0.113).
- **Method:** new `scripts/followup_turnover.py` (frozen anchors, events, candidates and placebo sets via the F-01/F-02 helpers; `scripts/threshold_sweep.py`
  unchanged); every cell logged to `followup_results/followup_log.csv` (141 rows before F-03; the total after is the multiplicity denominator; no
  significance claim). Guards: dev only, no validation or locked-test rows (shares use first buys before the earlier buyer's own buy, which lies inside the
  dev window), no go string, no addresses or seed identities in outputs.
- **Verification (planned):** `scripts/verify_followup_turnover.py`: placebo sets equal the frozen sweep's; for sampled seed and pool anchors, every earlier
  buyer's prior-token count recomputed in pandas from all of its first buys in the PnL table, and the shares and crowd recomputed event by event; pool fits,
  every logged cell and the classification recomputed with an independent bootstrap; `--corrupt` must fail.
- **Result** (10 Oct 2026; copied from `followup_results/followup_turnover.md`; the log holds 160 tests after F-03, 19 of them F-03's; the multiplicity
  denominator; no significance claim):
  - Reproduction gate: PASS (plain H1 residual through this code -0.1807 (-0.2505, -0.1128), 70 seed anchors).
  - Burn-in from 16 Dec 2024 (7 days after the earliest first buy in the PnL table); no seed anchor dropped at e = 15 (one at e = 20).
  - **Deciding statistic (e = 15, events arm, first-time share, time-adjusted residual): T = -0.0115 (-0.0168, -0.0062), 27% of seed anchors above 0.
    Classification by the declared rules: LOWER TURNOVER** (the interval also lies inside the 2-point margin, so the difference is small).
  - Descriptive means after burn-in: first-time share of earlier buyers 0.093 for seed anchors, 0.108 for pool anchors; <= 2 prior tokens 0.195 and 0.217.
  - Sensitivity (all below 0): raw share difference -0.0132 (-0.0190, -0.0073); <= 2 prior tokens -0.0150 (-0.0247, -0.0065); no burn-in -0.0091
    (-0.0158, -0.0025); crowd arm -0.0078 (-0.0119, -0.0033); e = 10 -0.0162 (-0.0245, -0.0092); e = 20 -0.0128 (-0.0180, -0.0078).
  - **Secondary:** H1 residual on the same anchors -0.1801 (-0.2505, -0.1146); with the first-time share and event day as pool covariates -0.2143
    (-0.2835, -0.1492) (share coefficient -2.37: a more transient crowd predicts fewer recurrers); paired difference -0.0342 (-0.0493, -0.0186).
- **Meaning:** The dilution explanation does not hold on dev. The crowd that buys before seed anchors is slightly LESS transient than before matched
  placebos (about 1.2 points fewer first-time wallets, roughly 11% fewer in relative terms), and a less transient crowd predicts MORE recurrers among
  ordinary anchors. Accounting for it therefore deepens the deficit (-0.181 to -0.214): seed anchors have fewer repeat predecessors even though their
  earlier crowd is more established. With F-01 (not rotation among linked wallets) and F-02 (only the "before" side), the deficit has now resisted three
  candidate artefacts; its cause remains open.
- **What it does NOT show:** nothing about any person; "first-time" means first in MELT's pre-migration data (no wallet history before 9 Dec 2024 or
  outside pump.fun pre-migration trades); a literal one-off was not computed (point-in-time rule); placebos are not matched on time (the day covariate
  adjusts linearly); not confirmatory (dev, H1 contrast seen); does not change the H1 outcome.
- **Verified:** `scripts/verify_followup_turnover.py`: ALL CHECKS PASSED (59): placebo sets identical to the frozen sweep's; burn-in date recomputed; 20
  sampled anchors (10 seed, 10 pool; 258,782 earlier-buyer slots) recomputed event by event with each earlier buyer's prior-token count from all of its
  first buys in the PnL table, with and without burn-in; pool fits, every logged cell, the H1 secondary and the classification recomputed with an
  independent bootstrap. `--corrupt`: fails, exit 1, after FX-04 (the first corruption was below the log's resolution and did not fail). Limit: for
  anchors outside the sample, only errors that move a 4-decimal logged value are detectable. Not covered: PnL table, deny-list, design choices.
- **Files:** `followup_results/followup_turnover.md`, `followup_results/followup_log.csv`; intermediates `data/derived/followup_f03_*.parquet` (git-ignored).
  **Commit:** run at 379e08a (after FX-03); results committed with the handoff note.
- **Related:** assessment note T1b; F-01, F-02; FX-03, FX-04, FX-05; `docs/followups/HANDOFF_F-03.md`.  **Reviewed by:** pending (Walker).

### F-05 Planted-effect check on the H1 statistic
- **Class:** E.  **Serves:** H1 (RQ-b), the meaning of its null.  **Window:** dev only, placebo (non-seed) anchors only.  **Status:** done (opened as proposed 20 Oct 2026 at e5c3269 by the main session, after the second session lost its memory; run and verified 20 Oct).
- **Q:** (1) How large must a real group of recurring early wallets be before the frozen primary statistic (size-adjusted residual, e = 15, m = 5, events arm) reports it? (2) Can wallet rotation alone, by hiding the same activity behind many addresses, produce a deficit like the one measured (-0.181 on dev, -0.193 validation, -0.230 locked test)?
  **Why:** the H1 null and the deficit are only interpretable if we know what the statistic can see. The minimum detectable effect (dev exp(MDE) = 1.125, validation 1.154, test 1.325) says how large a ratio is detectable; it does not say how many hidden recurring wallets that is, nor what a rotating insider group looks like to a statistic that counts addresses. The assessment note (T4) asked for exactly this.
- **Pre-registered / defined at:** exploratory; this record is committed before any F-05 number is computed.
- **Design (everything placebo-only; no seed anchor gets a recurrence number; no seed-anchor contrast is computed):**
  - **Pseudo-seed draws:** the null-contrast machinery of `scripts/placebo_diagnostics.py` reproduced exactly: 300 draws; each draw takes pseudo-seed anchors from the real seed anchors' (tokens decile x events decile x entry-rank quintile) bins at e = 15 and matches 4 placebos each, from the saved dev pool and histogram (`data/derived/verify_pd_dev_*.parquet`; only the seed anchors' bin columns are read, never their addresses). Draws use the same seed (`cell_seed("null", 15, 5)`), so every planted level is a paired comparison with the same pseudo-seeds and placebos.
  - **Statistic:** the frozen primary: residual r = log(R5 + 0.5) - (a + b1 log events + b2 log crowd), coefficients fitted on the pool as in the frozen design and held fixed; D = mean over pseudo-seeds of (r minus the mean r of its 4 placebos). Per-draw 95% percentile bootstrap over pseudo-seeds, 500 resamples, seed `cell_seed("f05_boot", level, draw)`.
  - **Intervention A, plant (no rotation):** G planted wallets, each first-buying before the pseudo-seed on a share s of its events (k = ceil(s x events), so k >= 5 and each counts as a recurrer): R5 -> R5 + G, crowd -> crowd + G k / events. Grid G in {1, 2, 3, 5, 8, 12, 20} x s in {0.4, 0.8}.
  - **Intervention B, plant with rotation:** the same G k early slots, but spread over fresh addresses each used on at most 3 events (below m = 5): R5 unchanged, crowd -> crowd + G k / events. Same grid. This is the pure effect of rotation on an unchanged amount of insider activity.
  - **Intervention C, rotate the existing crowd:** each early slot of the pseudo-seed's existing earlier buyers is moved to a fresh address with probability rho in {0.1, 0.25, 0.5} (an existing candidate with k events keeps Binomial(k, 1 - rho) of them), seed `cell_seed("f05_rot", rho, draw)`: R5 falls, crowd unchanged. This asks whether address rotation by the people who are already early can lower the count.
  - **Reported per cell:** mean D (and exp(D)), SD over draws, share of draws whose interval is wholly above 0 ("detected excess") and wholly below 0 ("detected deficit"); the smallest G with detected excess in at least 80% of draws, per s; the median R5 and crowd of the pseudo-seeds for scale.
- **Gates (stop if they fail):** (a) with no intervention the mean and SD of D over the 300 draws reproduce the logged `null_contrast_adjusted` row of the development placebo diagnostics for e = 15, m = 5 to 4 decimals; (b) the false-positive rate of the no-intervention draws is reported next to it (expected near 5% each way).
- **Outcome rules, as numbers (declared now; first match wins, per intervention family):**
  - **A:** "the statistic sees G planted recurrers" at the smallest G with detected excess in >= 80% of draws; if none in the grid: "not detectable within G = 20".
  - **B:** "rotation hides the insiders" if for every cell of the grid R5 is unchanged and the detected-excess share is <= 10%; "rotation alone produces a deficit" if mean D < 0 in the cell with the largest G and detected deficit >= 50% of draws there.
  - **C:** "rotation of the existing crowd can reproduce the measured deficit" if mean D <= -0.181 for some rho in the grid; otherwise "not at the rho values tried" and the mean D per rho is reported.
  - Whatever the outcome: a statement about what a count of addresses can see, nothing about any person or any KOL; not confirmatory; it does not change the H1 outcome or any class. The size of an undetected effect is limited by the independence assumption (planted wallets are added at the histogram level, independent of tokens).
- **Method:** new `scripts/followup_planted_effect.py` (no change to any existing script) and `scripts/verify_followup_planted_effect.py`; every cell logged to `followup_results/followup_log.csv` (160 rows before F-05; no significance claim). Guards: dev only, placebo pool only, no seed recurrence number is read or computed, no validation or locked-test file is opened.
- **Result** (dev, 300 paired draws of 70 pseudo-seed anchors, median pseudo-seed R5 = 158 recurrers and crowd 155.2; `followup_results/followup_planted_effect.md`):
  **Gate passed:** no intervention mean +0.0018, SD 0.0420 = the logged null contrast; bootstrap false-positive rate 5.0% (excess 1.3%, deficit 3.7%).
  **A (plant G recurrers):** mean D rises with G: s = 0.4: +0.009 (G = 1), +0.044 (5), +0.095 (12), +0.144 (20); detected excess 2%, 21%, 66%, 94%. **The statistic sees G = 20 planted recurrers** (94% of draws), about 13% of the median R5; at G = 12 it sees them in 66%. s = 0.8: +0.093 and 61% at G = 20, **not detectable within G = 20** (a planted wallet present on more events also raises the crowd, which the adjustment reads as more chance to recur).
  **B (same slots behind rotating addresses):** R5 is unchanged and detected excess is at most 1% in every cell: **rotation hides the insiders**. The added early slots lower the reading: s = 0.8, G = 20 (16 extra early slots per event): mean D -0.126 (exp 0.881), detected deficit 71% of draws: **rotation alone produces a deficit** there; s = 0.4, G = 20: -0.075, 30%.
  **C (existing crowd rotates):** rho = 0.1: mean D -0.151 (exp 0.860), deficit detected in 92% of draws; rho = 0.25: -0.421, 100%; rho = 0.5: -1.045, 100%. **Rotation of the existing crowd can reproduce the measured deficit (-0.181) at rho = 0.25 and 0.5; at rho = 0.1 it reaches -0.151.**
- **Meaning:** (1) The H1 null is informative only about large recurring groups: about 20 wallets recurring on at least 40% of a KOL's events (a 13% rise in the recurrer count) would have been seen in nearly every draw, a group of 5 in about one in five, a group of 1 to 3 not at all; this matches the dev minimum detectable effect (exp 1.125). A small recurring circle behind a KOL would not have been found, and the null does not exclude one. (2) A count of addresses is blind to rotating insiders by construction, and their presence pushes the reading down. (3) The statistic is very sensitive to address churn among the wallets that are already early: moving 10% of early slots to fresh addresses lowers the reading by -0.151, close to the measured deficit (-0.181 dev, -0.193 validation, -0.230 locked test), so a deficit of that size is compatible with modest rotation. This is a statement about what the statistic can do, **not evidence that any rotation happens**; F-03 found a lower share of brand-new wallets before seed anchors, which points away from dilution by transient new wallets but does not test rotation of established wallets. It does not change the H1 outcome or any class. Not shown: anything about a person or a KOL; real insiders are not independent of tokens and timing as the planted wallets are; only e = 15, m = 5.
- **Verified:** `scripts/verify_followup_planted_effect.py` ALL CHECKS PASSED: the pool OLS from the normal equations; the saved histogram reproduces R5 and crowd of 3,000 anchors at candidate level; every per-draw reading of 32 levels x 300 draws rebuilt at candidate level (explicit planted entries, explicit thinning) equals the saved one (largest difference 1.5e-14); the gate; 32 logged cells equal the recomputed mean, SD and detection shares; the outcome rules re-derived; no identifier in the report. `--corrupt` (one draw value, one planted count, one logged share) fails (2 checks). Not covered: the saved pool and histogram (`scripts/verify_placebo_diagnostics.py`).
  A dry run of the same code with `--no-log` (output to scratch) was made before the verifier existed; no rule, grid or code line was changed afterwards.
- **Files:** `followup_results/followup_planted_effect.md`; 33 rows in `followup_results/followup_log.csv` (194 lines after F-05 incl. header: the multiplicity denominator is 193 tests); git-ignored `data/derived/followup_f05_draws.parquet`.  **Commit:** run at e5684f8.
- **Related:** assessment note T4; decisions D28 to D31 (the frozen statistic and the null contrast).  **Reviewed by:** pending.

### F-04 Size-matched negatives for RQ-a
- **Class:** E.  **Serves:** H2 (RQ-a), what the behaviour-only gain is made of.  **Window:** development only (the validation window is tuned on for RQ-a, X-28; the locked test is used up).  **Status:** done (opened as proposed 20 Oct 2026 at 20fa852 by the main session, after the second session lost its memory; run at 73bdf50 and verified 20 Oct).
- **Q:** Does B2's gain over the best label-free baseline (A0, S0, AS0) survive when the unlinked co-trader pairs are matched to the positives on trade-size profile?
  **Why:** trade size carries most of the behaviour-only signal and the SIZE group carries the bundle gain (E-029). Two wallets running the same trading bot with the same preset amounts have similar trade sizes without common control: shared software, not shared ownership. The primary negatives are matched to the positives on co-trading time and on the activity decile of the less active wallet, not on size, so a model that reads size similarity separates positives from negatives for a reason that may be tooling. This is assessment note T3. **What each outcome would mean:** the gain survives = the signal is more than similar trade size; it collapses = the RQ-a gain is detecting tool or size fingerprints, which must then be stated next to every RQ-a number; attenuated = part of it.
- **Pre-registered / defined at:** exploratory; this record is committed before any F-04 number is computed.
- **Design:**
  - **Population:** the primary development variant (floor 5, deny-list, no template filter); positives per signal exactly those of the primary pair sets (capped at 10,000, same seed); the same co-trader negative pool (same token, 30-second buckets, offsets 0 and 15, linked by no signal).
  - **Size-matched negatives:** the size profile of a wallet is its median ln(SOL spent) over the tokens it bought (the quantity behind P05 and S0); the size gap of a pair is the absolute difference. Per signal the gap bins are the deciles of the positives' gap (an extra bin for pairs whose gap is undefined, if any positives have one). Negatives are drawn at 10:1 from the pool within each (activity decile of the less active wallet) x (gap bin) cell, in proportion to the positives in that cell, seeded `cell_seed("f04neg", signal, 10)`. Cells where the pool is short contribute what exists; the shortfall and the achieved ratio are reported per signal.
  - **Features and models:** the pair features of `docs/PAIR_FEATURES_SPEC.md` for the new pair set by the same code path (`eval/pairfeatures.py`, P09 with the primary development standard deviations); the ten modelling cells of `eval/heldout.py`; B2 at the configuration that ranked first in the development grid of E-028 step 1 for each cell (`verify_model_grid.json`; no selection is made here), trained and scored out of fold on the same three wallet-disjoint folds as the control: the folds of the positive wallets are those of E-028 (computed with the control's wallet count; wallets beyond it get a seeded extension).
  - **Control arm:** the saved out-of-fold scores of E-028 step 1 on the primary negatives (`verify_model_oof.parquet`), evaluated by the same code and the same bootstrap as the matched arm.
  - **Statistic:** B2 minus the best of A0, S0, AS0 (chosen by AUPRC on the same pairs) in AUPRC and AUC, full and restricted evaluation (as in E-028), paired component bootstrap, 500 resamples, seed `cell_seed("f04_boot", arm, cell, signal, subset)`.
- **Gates (stop or flag if they fail):** (a) the positives' feature rows of the matched pair set equal those of the saved primary pair table (1e-9, NaN where NaN): the new pipeline is the old one; (b) the control refit of one cell (C:bundle) from the saved table reproduces the saved out-of-fold scores (1e-9): the fixed-grid training is the E-028 training; (c) size balance: the Kolmogorov-Smirnov distance between positives and matched negatives on the size gap is at most 0.05 per signal and the S0 AUC on the matched arm is at most 0.60 (S0 is size gap alone); if (c) fails the matching did not neutralise size and the result is reported as "size not neutralised", not classified.
- **Outcome rules, as numbers (declared now; per signal, configuration C, full evaluation; first match wins):**
  **collapses** if the matched-arm AUPRC difference has its lower bound at or below 0; **survives** if the lower bound is above 0 and the difference is at least half of the control difference; otherwise **attenuated**. Configurations A and B, swap (labelled case, X-27) and the restricted evaluation are reported, not classified (A and B carry the X-26 inflation).
  Reading: survives = B2's gain is not explained by similar trade-size profile; collapses = it is; attenuated = partly. Whatever the outcome: about trade-size profiles of wallets, nothing about owners or any person; not confirmatory; dev only; matching on the median size only (the IQR and other size features stay free, so a residual size signal can remain: a limit stated with the result).
- **Method:** new `scripts/followup_size_matched.py` and `scripts/verify_followup_size_matched.py` (no change to `eval/pairsets.py` or any existing script); every cell logged to `followup_results/followup_log.csv` (193 tests before F-04; no significance claim). Guards: dev only, no validation or locked-test file is opened.
- **Result** (dev, 3 wallet-disjoint folds out of fold, `followup_results/followup_size_matched.md`; the dev folds drop two thirds of the negatives, X-25, so about 33,000 negatives remain per cell):
  **Gates passed:** positives' feature rows equal the primary table (largest difference 1.3e-15); the control refit of C:bundle equals the saved out-of-fold scores (difference 0); the folds of the positive pairs equal E-028's.
  **Size balance:** size-gap KS distance between positives and matched negatives 0.036 funder, 0.022 transfer, 0.028 bundle, 0.057 swap (labelled case, above 0.05, not classified); matched negatives 97,714 (short by 2,286), 100,000, 100,000 and 95,119 (short by 4,881). On the matched arm S0 (size gap alone) has AUC 0.514, 0.489, 0.506 and 0.509 against 0.820, 0.789, 0.705 and 0.879 on the primary negatives: **matching neutralised the size gap**.
  **Configuration C, full evaluation, B2 minus the best label-free baseline in AUPRC (control on the primary negatives, then matched):** funder +0.165 [+0.127, +0.219] then **+0.331 [+0.279, +0.385]**; transfer +0.204 [+0.084, +0.368] then **+0.332 [+0.181, +0.474]**; bundle +0.207 [+0.164, +0.269] then **+0.274 [+0.220, +0.337]**. **Outcome by the declared rules: survives for funder, transfer and bundle.** B2's AUC on matched against primary negatives: funder 0.956 (0.966), transfer 0.917 (0.959), bundle 0.871 (0.871). The best baseline on the matched arm is A0 (activity) with AUPRC 0.563, 0.424 and 0.499. Restricted evaluation: funder +0.336 (control +0.146), transfer +0.255 (+0.127), bundle +0.271 (+0.209). Swap, labelled case: +0.253 (control +0.120).
- **Meaning:** matching the unlinked pairs to the positives on trade-size gap removes the size baseline (S0 falls to chance) and B2 keeps most of its discrimination: AUC loses 0.010 (funder), 0.042 (transfer) and 0.000 (bundle), AUPRC stays 0.76 to 0.89. So **B2's gain over the label-free baselines is not produced by similar median trade size**; it rests on the other behaviour features (activity, timing, token overlap, hour-of-day profile). The AUPRC difference is larger on the matched arm mainly because the best baseline collapses (AS0 and S0 lose the size axis, A0 remains), not because B2 improves; transfer is the cell where B2 itself loses most (AUC 0.959 to 0.917), so part of its transfer separation did lean on size. This does not support the shared-tooling reading for trade size, and it does not remove it for other features. Limits: only the median trade size was matched, the spread of sizes (IQR) and other size features stay free, so a residual size signal can remain; one fixed configuration per cell (the development winner of E-028); development window with the X-25 fold artefact; configurations A and B and swap are reported but not classified; positives are a proxy for common control. It changes no RQ-a result on validation or the locked test.
- **Verified:** `scripts/verify_followup_size_matched.py` ALL CHECKS PASSED (17 checks): positives equal the primary positives; no negative is a duplicate, a positive of its signal or an edge of any signal (0 of 392,833); positives' features equal the saved rows; the size-gap KS recomputed from the saved P05 equals the logged one; negatives are exactly 10 per positive in every activity decile where the pool was not short (deciles recomputed independently from the PnL table), and the missing ones add up to the logged shortfall otherwise; folds equal E-028's; 48 logged cells (both arms) recomputed with sklearn (0 mismatches); the control arm equals the logged E-028 development rows; bootstrap intervals of the six configuration C full cells re-implemented; an independent refit of the matched C:bundle cell equals the saved scores; the classification re-derived; no identifier in the report. `--corrupt` (200 matched scores, a logged difference, a negative turned duplicate) fails (3 checks). FX-06 records a flaw in the first version of one verifier check. Not covered: the pair-feature code (`scripts/verify_pair_features.py`), the pool of co-trader negatives, the E-028 grid selection.
- **Files:** `followup_results/followup_size_matched.md`; 50 rows in `followup_results/followup_log.csv` (48 cells, the balance, the verdict; 243 tests in the log after F-04 is the multiplicity denominator); git-ignored `data/derived/followup_f04_*.parquet`.  **Commit:** run at 73bdf50.
- **Related:** assessment note T3; E-028, E-029, X-26, X-27.  **Reviewed by:** pending.

## Deviations and errors on this branch

| ID | Date | What happened | Effect | What was done |
|---|---|---|---|---|
| FX-01 | 10 Oct 2026 | The first logged F-01 run (commit 9b46ee2) crashed with a segmentation fault (exit 139) while computing the `own_excl` variant, after `identity` and `main`; the query joined the group-label table twice inside one large join, with DuckDB spilling to `data/tmp`, which the main session also uses. | None on the record: log rows are buffered until the report is written, so nothing reached `followup_results/followup_log.csv` and no result file was written. Intermediate parquet files of `identity` and `main` were written and are overwritten by the rerun. No group-level number was read from them. | `group_hist` now materialises the candidates' and anchors' groups once (same definitions, one join); DuckDB spills to its own folder `data/tmp/followup_f01`, memory limit 8 GB. The rerun checks the reproduction gate again through the changed code path. |
| FX-02 | 10 Oct 2026 | The first `--corrupt` mode of `scripts/verify_followup_group_recurrence.py` removed one edge; on a cycle that leaves the partition unchanged, so the group check (a) did not fail (the R5 corruption was caught). | The verifier's ability to fail on a wrong grouping was not shown by that run. | Corruption changed to remove every edge of one wallet; (a) then fails for four groupings (13 failures in total, exit 1). The clean check passes (201). |
| FX-03 | 10 Oct 2026 | The first logged F-03 run (commit a81f165) stopped with a DuckDB parser error: `prior` is a reserved word, used as a table and column name, after the reproduction gate had passed and before any turnover number was computed. | None: nothing was logged (rows are buffered) and no result file was written. | Renamed to `prior_tok` / `n_prior` (same definition). The rerun (a54c957) stopped the same way on the alias `day` (also reserved), again before any turnover number and with nothing logged; renamed to `day_mean`, then one `--no-log` dry run checked that the whole script runs (its report was written to a scratch file, not read, and deleted) before the logged run. |
| FX-04 | 10 Oct 2026 | The first `--corrupt` mode of `scripts/verify_followup_turnover.py` added 1 to the first-time count of an anchor outside the event-by-event sample; the verifier PASSED, because a change of one slot in thousands moves the logged means by about 5e-6, below the 4-decimal resolution of the log. | The verifier's ability to fail was not shown by that run. Limit found: for anchors outside the sample, only errors that move a 4-decimal logged value are detectable (the same limit applies to the F-01 and F-02 verifiers). | Corruption changed to +1 on a sampled anchor (caught exactly by the event-by-event recount) and a zeroed count on an unsampled seed anchor (a broken-join error; caught in 7 cells); exit 1. Limit stated in the verifier's docstring and the F-03 record. |
| FX-05 | 10 Oct 2026 | The three follow-up verifiers printed an 8-character address prefix for every sampled anchor, seed anchors included, against the rule that seed wallets appear only as `KOL_nnn`. Found in the F-03 corruption output. | Console output and scratch logs outside the repository only; no tracked file, result file or log row contains a prefix (result files print counts only). | Verifiers now print `KOL_nnn` for seed anchors (from the registry in `private/`) and prefixes only for ordinary wallets; scratch logs deleted; all three verifiers rerun and pass (201, 123, 59). |
| FX-06 | 20 Oct 2026 | The first version of `scripts/verify_followup_size_matched.py` compared the matched negatives with the positives' OWN deciles of the saved activity feature (P02) and failed that check (1 of 17) on the finished run. The check was mis-specified: the sampler stratifies on activity deciles whose cut points come from all eligible wallets, not from the positives. | None on any result: the failure was in the check, not in the numbers (all other checks passed on that run). | The check was replaced by an exact one: the sampler's decile cuts are recomputed independently from the PnL table and the matched negatives must be exactly 10 per positive in every decile where the pool was not short (and the missing ones must sum to the logged shortfall otherwise); the rule was not loosened; the verifier then passed (17 of 17) and `--corrupt` still fails. |
