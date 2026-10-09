# Pre-registration (DRAFT v0.3, 9 Oct, aligned with the submitted proposal; needs agreement by Walker and Ninad: internal gate G0)

Written before any confirmatory run. Numbers marked "starting point" can be changed before we agree it and not after; any
later change goes in the deviations log with the reason and the date.

## Already seen before this was written (exploratory, disclosed)

- Data validation, PnL layer and signal gate on the full data: size, agreement (lift 1,520-7,172 versus random pairs, about
  4x versus co-trader pairs) and known-negative rates were seen. They informed the choice of the co-trader pairs as the
  primary negative class and are not confirmatory evidence.
- Whale pilot (9 wallets): no group of identical wallets recurred beyond chance, low power. Exploratory.
- **Exploratory KOL-anchored test (7 Oct), development and validation windows only** (`scripts/kol_anchored_test.py`, `results/kol_anchored_test.md`): no support for the old H3 (now H1, see the numbering note below). Linked wallets do not enter before KOL anchors more often than matched controls, and KOL anchors look no different from placebo anchors. The locked test window was not run. Because these two windows have now been looked at, any confirmatory H3 claim rests on the locked test only, and the matching, deny-list and statistic must be frozen before it is run.
- **Exploratory behaviour-only proxy tests (7 to 9 Oct), development and validation windows only; the locked test was not run** (`results/pseudopair_*.md`, `results/feature_ablation.md`): a same-wallet matcher (27.9% top-1 among 3,000 candidates), its transfer to cross-wallet linked pairs (AUC 0.92 funder, 0.80 transfer, 0.78 bundle against co-trader pairs), and a feature ablation (trade size carries most of it). Because these windows were used, confirmatory H1 under configuration C rests on the locked test, and the pair features, filters and statistic must be frozen before it is run.
- **Deny-list and template filter (9 Oct):** the hub limit (100 partners) and the template rule (densest 10%, K = 10) were fixed before their results, but their effect on the dev and validation windows has been seen (deny-list removes 30% of validation swap pairs, 20% of transfer, 5% of bundle; the swap tier almost vanishes). They are now frozen as starting points; changing them later goes in the deviations log.
- Split sizes were computed (dev 18,625 tokens, validation 22,630, test 4,354). The behaviour-only proxy models above were trained on development and scored on validation; no confirmatory model has been run.
- KOL seed overlap (175 distinct wallets from four public leaderboard lists; 142 in our data) and per-window activity counts were
  seen before the anchor rule below was fixed. The 20+ tokens threshold was chosen because 50+ leaves only 20 anchors in the locked
  test window; it was not chosen by looking at any outcome.

## Confirmatory hypotheses and decision rules

*Numbering note (9 Oct, decision D22):* the submitted proposal calls the RQ-b hypothesis **H1**, so this document now does too. Old to new: H1 (RQ-a floor) is now **H2**, old H2 (M1 versus B2) is now **H4**,
old H3 (RQ-b) is now **H1**, old H4 (RQ-c) is now **H3**. Ledger entries and result files written before 9 Oct, which are append-only or script-generated, use the old numbers.

**H1 (RQ-b, the primary hypothesis).** For documented KOLs, some wallets or groups of wallets enter the KOL's tokens before the KOL's public wallet more often than matched control wallets predict, and the same groups
recur across time windows. H0: they enter at the rate expected from their general activity and entry position, and apparent groups neither persist nor beat placebo (matched non-KOL) anchors.
Three stages, each run only if the previous one passes: recurrence, group consistency (including persistence between windows), lead time (`EVAL_SPEC.md` section 8).
**Anchor rule (starting point):** a seed wallet is an anchor in a window if it first bought **at least 20 tokens in that window** (sensitivity: 10 and 50), and an event counts only if the anchor was not the first buyer
and spent at least 1 SOL; at least 5 events per anchor. Measured on 7 Oct (counts only): 71 anchors in development, 84 in validation, 50 in the locked test.
**Decision form (D21):** outcomes are tiered (strong, partial, none). The margin by which KOL anchors must beat placebo anchors, and the minimum events per candidate, are chosen on the development window and written down here
before the validation and locked-test runs; they may be refined during development, never after those results are seen. Tests are hierarchical (one aggregate test per anchor against placebo anchors, then wallet-level
tests inside passing anchors; `EVAL_SPEC.md` section 8.3a) with Benjamini-Hochberg q < 0.05. **Snapshot policy (D23):** collect leaderboard snapshots dated before each window where they exist; otherwise report results by
snapshot date and state the limitation. If G-KOL fails the study is exploratory and labelled so. If H1 is not supported, that is reported as a finding about wallet separation.

**H2 (RQ-a, method validation).** Under configurations A, B and C, B2 recovers held-out signal groups better than the naive baseline.
Decision rule (starting point): the paired-bootstrap 95% interval for the AUPRC difference B2 minus naive excludes 0 in B2's
favour on validation and again on the locked test. Reported per tier and configuration. A null result is reported as a
finding, not hidden. Effect sizes are reported either way.

**H3 (RQ-c).** Each simulated practice lowers recovery under configuration C; the effect size per practice is the result.
It is labelled a simulation.

**H4 (M1 versus B2; stretch work only).** On ambiguous pairs (no tier-1 evidence), WalletLM beats B2 if the paired-bootstrap 95% interval for the
AUPRC difference excludes 0 in M1's favour on validation and the locked test agrees in sign. Otherwise it is reported as
not beating B2. Cost per attribution is reported either way. Run only if weeks 1 to 6 are on time.

## Gate rules (restated)

| Gate | Rule |
|---|---|
| G0 | this document and `EVAL_SPEC.md` agreed by both of us |
| G1 | `eval/lookahead_audit.py` passes: injected future data is caught |
| G-KOL | at least 30 distinct seed wallets, each with 100+ swaps and 50+ tokens in the window; else RQ-b is exploratory on-chain-only |
| G-H1 (formerly G-FLOOR) | locked test run once; the H1 outcome (strong, partial or none) and the H2 recovery numbers with intervals reported |
| G5 | only if the stretch language-model work runs: measured seconds per pair times planned passes fits the Mac budget; else file Explorer or rent a GPU |
| G-FREEZE | code frozen 20 Nov; every reported number regenerates from a clean checkout |

## Cut rules

- Stretch work (the language-model comparison and the collector checks S1, S2, S3, E1) is cut first, then RQ-c. The H1 outcome is never cut (decision D22).
- At the end of Week 2, if measured weekly hours imply the stretch work cannot run, say so in the report.
- If G-KOL fails, RQ-b is exploratory.

## Pre-run rules for the H1 parameters (decision D28, 9 Oct; written BEFORE the placebo diagnostics were run; tag `pre-minactivity` marks the state before)

**What is and is not blind.** The development-window KOL versus placebo contrast was already seen (`results/threshold_sweep.md`, `results/specificity_2b.md`). So the choices below are *procedurally* blind: made from placebo-only and size-only diagnostics, never from the contrast, and written here before they are computed. What stays genuinely untouched is the validation window and the locked test; the confirmatory result is judged there.

**1. `MIN_ACTIVITY` is split because it did two jobs.**
- `MIN_WALLET_ACTIVITY` = 5 trades per window: the RQ-a population floor (pairs, B2, pseudo-pair tests). Unchanged by this section; whether RQ-a needs a stricter floor stays an open item (2 below), decided separately and not from any H1 result.
- `MIN_ANCHOR_TOKENS` = 20: tokens first bought in the window for a seed wallet to be an anchor (as in the proposal). Fixed.
- `MIN_ANCHOR_EVENTS` (was 5 in the sweep and 10 in stage 2b): events an anchor needs to be eligible. Chosen below.
- `MIN_RECURRER_EVENTS` (m in the sweep): events before the anchor for a candidate to count as a recurrer. Chosen below.
All of them are applied identically to KOL and placebo anchors and BEFORE matching (bin edges are computed on the eligible pool). *Added 9 Oct after the first full run (disclosed):* an anchor must also have at least one earlier buyer on its events (crowd > 0); otherwise the per-slot rate is undefined (7 of 12,237 pool anchors at e = 10 failed this; none of the 70 seed anchors).

**2. Selection rule (from placebo-only diagnostics, `scripts/placebo_diagnostics.py`).** Pool = eligible non-seed, non-deny-listed wallets (no KOL information used). Grid for `MIN_ANCHOR_EVENTS` e in {5, 10, 15, 20, 30}; for m in {3, 4, 5, 6, 8, 10}. Primary m = 5 (the spec default for a recurrer) unless it fails the well-behaved test below, then the next value toward 3. Primary e = the smallest grid value for which all of: (a) at primary m, at most 5% of pool anchors have zero recurrers (estimator not degenerate); (b) the standard deviation of log(R per earlier-buyer slot) across pool anchors changes by at most 10% (relative) when moving to the next larger e (variance has stabilised); (c) at least 50 KOL anchors are eligible at e (a power floor from counts only, no outcomes). **Declared grid for the confirmatory run: the primary value, one grid step down and one step up, for both e and m. The H1 conclusion must hold across the grid; if it holds only at one setting, that is the finding and is reported as such.**

**3. Statistic and crowd.** Primary statistic: recurrers per earlier-buyer slot, (R(m) + 0.5) / (events x crowd) (R(m) is the recurrer count; the 0.5 keeps zero counts defined), where crowd = mean number of earlier buyers per event (robust to crowd by construction). The log-ratio for an anchor is log S* of the anchor minus the mean of log S* over its matched placebos (geometric mean; a first test run of the diagnostics showed that dividing by the arithmetic mean of the placebos is biased negative under the null, Jensen's inequality, so that form is not used; the same applies to the raw count: log(R + 1) minus the mean of log(R + 1) over placebos). Secondary: raw recurrer count R(m). Matching: primary = tokens decile x events decile x entry-rank quintile; robustness arm = the same plus a crowd quintile. Rule: the crowd arm is run if the blind size diagnostic (KOL versus matched placebos, mean log crowd ratio) has a 95% interval that excludes 0; it is also reported, whatever the diagnostic says, as a robustness arm if at least 80% of KOL anchors still get 4 placebos. Both are reported; if they diverge, the divergence is a finding (the raw count was crowd-driven).

**4. Bins.** One canonical rule: sort the pool by (value, wallet address), rank 0..n-1, bin = rank x q // n (q = 10 for tokens and events, 5 for entry rank). A KOL anchor takes the lowest bin whose maximum value is at least its own. Ties are therefore broken by wallet address, not by chance. (`pd.qcut` is no longer used.)

**5. Bootstrap.** Percentile bootstrap over anchors, 2,000 repetitions, a seed derived from the cell's name and parameters (CRC32) and recorded in the results file, so intervals are reproducible and verifiable.

**6. How a null is stated (H1 equivalence form).** The claim is not "no excess found" but "excess recurrence above Delta is ruled out", where Delta = log(1.25) (25% more recurrers per earlier-buyer slot than matched placebos), declared now. It is claimed only if (i) the minimum detectable effect, computed from the placebo-versus-placebo null contrast (`scripts/placebo_diagnostics.py`) and the real anchor counts, is at most Delta, and (ii) the 95% interval of the mean log-ratio lies entirely below Delta (and, for the two-sided statement, above -Delta). If the minimum detectable effect exceeds Delta the result is reported as inconclusive, not as a null. Scope of any statement: this bin definition, these anchor rules, this statistic, this window; never "KOLs do not coordinate".

**Outcome of the selection rule (applied 9 Oct to `results/placebo_diagnostics.md`, development window, after the rules above were committed).** At m = 5 the zero-recurrer share is 5.8% at e = 5 (fails the 5% limit), 0.7% at e = 10 (passes) but the sd of log S* still changes by 11.4% to e = 15 (fails the 10% limit), and at e = 15 it passes both (0.5% zero; 8.2% change); at least 50 seed anchors are eligible at every e (70 at e = 15). **Primary: `MIN_ANCHOR_EVENTS` = 15, `MIN_RECURRER_EVENTS` = 5. Declared grid: e in {10, 15, 20}, m in {4, 5, 6}.** `MIN_ANCHOR_TOKENS` = 20 fixed. The selection did not change when the two errors below were corrected.
**Crowd.** Diagnostic (seed versus bin-matched placebos, geometric mean log crowd ratio, e >= 5): +0.058 (95% interval -0.021 to +0.141), which includes 0, so the first crowd trigger is not met; the crowd arm is run anyway as the declared robustness arm (second clause: 96% of seed anchors, 67 of 70, get 4 placebos at e = 15). At the primary cell (e = 15, arm = events) the residual crowd imbalance is +0.12 (+0.03 to +0.25), so the crowd arm is informative.
**Null contrast and the equivalence margin.** The placebo-versus-placebo null contrast is unbiased (mean over draws within +-0.006 of 0 in the grid cells) and its bootstrap interval excludes 0 in 4% to 8% of draws (5% expected). The minimum detectable effect at the primary cell is 1.141 as a ratio (SE 0.047; 70 seed anchors), at most Delta = log 1.25 = 1.25 in every grid cell (largest 1.163), so by rule 6 (i) a null statement is allowed on the development window. *Clarification added after seeing numbers (disclosed; no confirmatory run has happened):* condition (i) is evaluated on the window in which the claim is made, with placebo-only data and that window's own seed-anchor count, before that window's contrast is computed.
**Two errors found and corrected after the first run of the diagnostics (disclosed; both found by checking the null contrast and the balance table, not by looking at the KOL contrast):** (1) the size-balance log-ratios divided by the arithmetic mean of the placebos, which is biased negative (Jensen); they now use the mean of logs, like the main statistic (the first-run crowd value +0.026 (-0.040, +0.087) was therefore too low). (2) Seven pool anchors (of 12,237 at e = 10) had no earlier buyer, so their per-slot rate was undefined and inflated the null SE (it made the MDE look like 1.262, above Delta); the eligibility rule now excludes anchors with crowd = 0 (rule 1). Their effect on the KOL anchors was nil (all 70 have crowd above 42).

## Amendment A (decision D29, 9 Oct; written BEFORE any run of the new statistic): size-adjusted primary statistic

**Why.** The placebo-only scaling check (`results/placebo_scaling.md`, pool anchors only, no KOL-versus-placebo contrast) shows recurrers grow as events^1.38 and crowd^0.76. The pre-registered per-slot rate S* = (R + 0.5) / (events x crowd) therefore scales as events^0.38 x crowd^-0.24: it is not size-proof, and a strongly negative per-slot number for the larger-crowd KOL anchors is a symptom of that, not a finding. Keeping a primary statistic shown to be mis-specified would be worse practice than a documented switch whose motivating evidence contains no KOL-versus-placebo contrast. The dev KOL-versus-placebo contrast had been seen before this amendment (stated above); the switch is motivated by the placebo-only fit.
**Primary statistic (sole primary; supersedes the primary designation in rule 3).** For a window W: the pool P_W = eligible non-seed, non-deny-listed anchors (floors of rule 1, crowd > 0). For each m, fit by ordinary least squares on P_W only:
`y_i = log(R_i(m) + 0.5) = a_m + b1_m * log(events_i) + b2_m * log(crowd_i) + e_i`, with R_i(m) the recurrer count, events_i the anchor's events and crowd_i its mean earlier buyers per event.
Residual `r_i = y_i - (a_m + b1_m log(events_i) + b2_m log(crowd_i))`. For a seed anchor k with matched placebos M(k) (rule 3 matching, events arm), `d_k = r_k - mean over j in M(k) of r_j`. The statistic is the mean of d_k over seed anchors (a log ratio of recurrers relative to the size-expected count, against matched placebos; reported also as exp(.)). Interval: percentile bootstrap over anchors with the fitted coefficients held fixed (they come from 10,000+ pool anchors; their uncertainty is negligible against the anchor-level spread), seed per cell, seed recorded. Secondaries, reported regardless of how they land and never used to override the primary: the per-slot rate and the raw count log(R + 1) (both as defined in rule 3).
**Refit per window.** The coefficients are refit within each window on that window's pool with this identical procedure; dev coefficients are NEVER carried into validation or the locked test. The fitted coefficients (a_m, b1_m, b2_m) and their pool size are recorded in the results file and the log next to the bootstrap seeds, so the verify scripts recompute them.
**Stability rule (declared now).** If a validation coefficient differs from its dev value by more than 0.15 (b1_m or b2_m; the bootstrap half-width of a coefficient is about 0.02), both fits are reported and the instability is reported as a finding; the validation claim still uses the validation fit.
**Anchors for which it is defined.** log(crowd) needs crowd > 0, so the 7 anchors with no earlier buyer stay excluded (rule 1); the adjusted statistic does not recover them. The effective number of seed anchors is unchanged (70 at e = 15 on dev).
**Why it keeps its power under H1.** The fit assumes the size-to-recurrence relationship of the placebo universe; it uses no seed anchor. A genuine excess for KOL anchors is therefore not absorbed by the placebo exponents: it shows up as a positive mean d_k.
**Minimum detectable effect and the margin.** Rule 6 applies to this statistic: the null contrast (pseudo-seed anchors against matched placebos, same fit) gives its SE and MDE, evaluated on the claim's own window before its contrast is computed. Delta = log 1.25 is kept unchanged. Its basis is conventional: no principled derivation from an adversary's linkage gain exists in this project, and 25% more recurrers than matched ordinary wallets is declared in advance as the smallest excess treated as practically relevant. Because a single margin is arbitrary, the report also gives an **equivalence sensitivity curve**: for each cell, the smallest margin rho (as a ratio) such that the 95% interval of the mean d_k lies inside (-log rho, +log rho), and a pass/fail table at rho in {1.10, 1.15, 1.20, 1.25, 1.30, 1.40, 1.50}. The interval and the curve are the evidence; Delta = 1.25 is a summary of them.
**Status of the development window.** The dev window can no longer support a confirmatory claim (its contrast was seen before the rules were fixed). Validation is used for the coefficient stability check and the first confirmatory estimate; the locked test is run once. Two designs agree on the dev window (the stage-1 sweep shows no cell with more recurrers for KOL anchors; stage 2b shows the recurring group is no earlier before KOL anchors than before placebos); they share the same dev placebo data, so they are two views of one window, not independent replications.

**Outcome of the first run of the adjusted statistic (development window; disclosed).** The null contrast of the adjusted statistic is unbiased (mean within +-0.006 of 0), its bootstrap false-positive rate is 3% to 9%, and its minimum detectable effect is 1.125 at the primary cell (largest in the grid 1.148), below Delta. At the primary cell (e = 15, m = 5, events arm) the adjusted statistic is -0.181 (95% interval -0.251 to -0.113), i.e. about 17% FEWER recurrers than size-expected placebos; across the grid and the crowd arm it ranges from -0.115 to -0.218 with every interval below 0. The review's expectation that the per-slot number was a normalisation artefact did not hold: the adjusted statistic gives the same sign and size. Decomposition: raw count -0.010 = adjusted -0.181 + 1.38 x (geometric events excess +0.059) + 0.76 x (crowd excess +0.12); KOL anchors sit slightly higher in events and crowd within their bins, their raw recurrer count is not higher, so at equal size they have fewer recurrers. The equivalence curve gives rho_min = 1.285 at the primary cell (the interval lies below +log 1.25, so "excess above 25% is ruled out" holds, but it does not lie inside (-log 1.25, +log 1.25)). The cause of the shortfall is not established (a genuine property of KOL entry, a log-linear misspecification, or a feature that is matched too coarsely, such as timing of entry); it is a development-window observation to be checked on validation with the pre-declared procedure.

**Diagnostics of the negative gap (development window, decision D30; diagnose only, frozen design unchanged; `results/gap_diagnostics.md`).** Entry timing does not explain it: KOL anchors enter at the same percentile of the token's buyer sequence as their matched placebos (difference -0.002, interval -0.022 to +0.019) and slightly earlier in token age (log age -0.21, interval -0.45 to +0.03); among ordinary anchors the placebo-only residual slopes predict a timing-driven gap of -0.001 against the observed -0.181. Adding the timing terms to the placebo fit leaves the contrast negative (-0.133, -0.204 to -0.067). The log-linear form is not the cause either: a quadratic extension gains 0.004 of R-squared and gives -0.184 (-0.255 to -0.122). Entry-matching is therefore NOT warranted by these diagnostics and no entry-timing amendment is proposed. The cause stays open; candidate features not yet examined (trade size of the anchor's own buys, token type) would be new dev analyses, logged, and could change the frozen matching only by a pre-registered amendment before the validation window is opened.
**`MIN_WALLET_ACTIVITY` (RQ-a floor), decision D30.** Primary 5 trades per window; declared sensitivity 1 / 3 / 5 / 10 (D31 supersedes the 5 / 10 / 20 first written here, and the earlier 3 / 10; 20 is dropped at Walker's request to capture more low-activity wallets), reported in full as a curve; same logic as the H1 grids. Each floor is a full RQ-a run and counts toward the correction family; a floor below the minimum a test itself needs (for example the halves of the pseudo-pair test) is reported as 'not defined', not silently raised. No blind evidence motivates moving the primary. If RQ-a results are floor-sensitive, that is reported.

## Validation-window preparation protocol (decision D32, 9 Oct; written BEFORE any validation number is computed)

Purpose: evaluate rule 6 (i) and the stability rule of Amendment A on the window in which the claim will be made, before that window's KOL contrast exists.
**What is computed on the validation window (placebo-only and size-only):** (1) the counts of seed anchors eligible at each e of the frozen grid (tokens >= 20, events >= e, crowd > 0), with no recurrence number for any seed anchor; (2) the placebo-pool fit of the primary statistic (a_m, b1_m, b2_m for m in {4, 5, 6} at each e), compared with the dev fit under the 0.15 stability rule; (3) the null contrast (pseudo-seed anchors against matched placebos, drawn from the pool) giving the SE, the minimum detectable effect and the bootstrap false-positive rate of the primary, per-slot and raw statistics; (4) the size balance of seed anchors against their bin-matched placebos (tokens, events, crowd; no recurrence); (5) the well-behavedness table (zero-recurrer share, sd of log per-slot rate) for information.
**What is NOT computed:** any recurrence statistic for a seed anchor, any KOL-versus-placebo contrast, stage 2b, on the validation window or the locked test, before the confirmatory run.
**No re-selection.** The primary (e = 15, m = 5) and the grid (e in {10, 15, 20}, m in {4, 5, 6}) stay as frozen at `prereg-frozen`; the well-behavedness table on validation is reported, and if its criteria fail there the design is NOT changed (it is recorded as a finding and, if a change is wanted, as a documented amendment before the confirmatory run).
**Decision rules fixed now.** (a) If the validation MDE of the primary statistic at the primary cell is at most Delta = log 1.25 (and in the grid cells the claim relies on), an equivalence statement is allowed for the validation claim; otherwise only a supported or inconclusive outcome can be stated. (b) If a validation coefficient b1_m or b2_m differs from its dev value by more than 0.15 at the primary m, both fits are reported and the instability is reported as a finding; the validation claim uses the validation fit. (c) If fewer than 50 seed anchors are eligible at the primary cell, the window is described as underpowered and the claim is limited to what (a) supports.
**Logging.** Validation preparation tests are logged in a separate file, `results/validation_prep_log.csv` (windows `val` only; the locked test gets the same preparation before its single run, logged in the same file); the development exploration log and its count are unchanged. Deterministic replays use `--no-log`.

## Fixed parameters (starting points)

Hub limit 100 distinct partners; template filter K = 10 and densest 10%; KOL anchor: 20+ tokens first bought per window; `MIN_WALLET_ACTIVITY` 5 trades per window (RQ-a population; was `MIN_ACTIVITY`); `MIN_ANCHOR_EVENTS` and `MIN_RECURRER_EVENTS` set by the rule above (D28); co-trader window 30 s; negatives 10:1 and 100:1; funder cluster size 2-100; swap and
transfer rows 2-20 wallets; bundles at most 20 wallets; bootstrap 1,000 repetitions, 95% intervals; BH alpha 0.05.

## To settle together at G0 (open decisions)

1. The swap tier's role (task W2-12): **decided by Walker, 9 Oct (D24): keep as a labelled case.** Write it into `EVAL_SPEC.md`.
2. `MIN_WALLET_ACTIVITY` (RQ-a floor): **decided (D30, grid revised by D31): primary 5, declared sensitivity 1 / 3 / 5 / 10.** The exploratory pseudo-pair tests used a 40+ token population as a separate proxy.
3. Whether the template filter applies to every confirmatory run or only to behaviour-only (configuration C) runs. *Suggested, not agreed: every confirmatory run, plus the unfiltered result as a sensitivity row.*
4. Whether B2 must beat a trade-size-only baseline to count as using more than size. *Suggested, not agreed: yes, add the size-only baseline.*
5. The terms-of-use review of the leaderboard source (W2-10) and the human-subjects confirmation with Prof. Singhal, both before any further collection.
6. The numeric margin for H1 and the minimum events per candidate: **now set by the pre-run rules section above (D28)**; the older suggestion below is superseded for the aggregate test and kept only for the wallet-level step. *Suggested rule, not agreed: minimum events = the smallest count at which placebo anchors show a false-positive rate of 5% or less; margin = the smallest excess that stays above placebo across the neighbouring thresholds of the sweep (D25), so it is not a knife-edge.*

*Decided on 9 Oct:* snapshot policy (D23); the hierarchical test reduction and the form of the support rule (D21); hypothesis numbering and priority, with the H1 outcome primary and the stretch work cut first (D22).

## Deviations log

| Date | What changed | Why | Before or after seeing results |
|---|---|---|---|
| | | | |

## Agreed by (internal gate G0; no outside approval needed)

| Name | Role | Date | Initials |
|---|---|---|---|
| Walker Yturbides | Project Lead | | |
| Ninad Rao | Project Engineer | | |
