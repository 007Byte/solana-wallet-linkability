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

## Fixed parameters (starting points)

Hub limit 100 distinct partners; template filter K = 10 and densest 10%; KOL anchor: 20+ tokens first bought per window; `MIN_ACTIVITY` 5 trades per window; co-trader window 30 s; negatives 10:1 and 100:1; funder cluster size 2-100; swap and
transfer rows 2-20 wallets; bundles at most 20 wallets; bootstrap 1,000 repetitions, 95% intervals; BH alpha 0.05.

## To settle together at G0 (open decisions)

1. The swap tier's role (task W2-12): **decided by Walker, 9 Oct (D24): keep as a labelled case.** Write it into `EVAL_SPEC.md`.
2. Whether the confirmatory runs use `MIN_ACTIVITY` = 5 or a stricter activity floor (the exploratory tests needed 40+ tokens). *Walker will raise this; the threshold sweep (D25) would show the curve.*
3. Whether the template filter applies to every confirmatory run or only to behaviour-only (configuration C) runs. *Suggested, not agreed: every confirmatory run, plus the unfiltered result as a sensitivity row.*
4. Whether B2 must beat a trade-size-only baseline to count as using more than size. *Suggested, not agreed: yes, add the size-only baseline.*
5. The terms-of-use review of the leaderboard source (W2-10) and the human-subjects confirmation with Prof. Singhal, both before any further collection.
6. The numeric margin for H1 and the minimum events per candidate: chosen on the development window, written here before the validation run. *Suggested rule, not agreed: minimum events = the smallest count at which placebo anchors show a false-positive rate of 5% or less; margin = the smallest excess that stays above placebo across the neighbouring thresholds of the sweep (D25), so it is not a knife-edge.*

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
