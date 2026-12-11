## 3 Threat Model, Data and Evaluation Design

### 3.1 Threat model

The observer is an ordinary person with a laptop, public chain data and public leaderboards: no insider data, no real-time access, no private keys. We study wallet-to-wallet links only. We never ask who owns a wallet, and the study releases a method, not a lookup tool. The question is how much of common control public behavior recovers, and how much cheap evasion practices change that. It is a measurement, not an attribution service.

### 3.2 Data

We use the public MELT dataset of Pump.fun trades (CC BY-NC) [7]. It has 30,833,764 launch-phase trades on the bonding curve (9 December 2024 to 28 February 2025, UTC) and 187,697,213 trades from the first hour after each token's migration. Together they cover 45,609 tokens with launch-phase data and 7,023,839 distinct wallets (E-001, E-011). Only tokens that migrated are present, so the data are survivorship-filtered, and late-launched tokens are right-censored. MELT adds a first-signer file (the funder signal), an exchange-account list and Jito bundle files.

Our Parquet conversion matches the raw files (per-token row counts exactly, 6,000 sampled records field by field), and the validation script reports 19 checks passed, 2 warnings (duplicate rows) and no failures (E-001). We deduplicate one duplicated token and order trades by block slot and index, breaking entry-order ties explicitly. SOL is conserved per token over the 45,589 tokens that have at least one SOL-moving (swap) row, recomputed independently from raw files for 14 sampled tokens with no mismatch; the other 20 tokens contain only zero-amount rows (207 rows), four of them also token transfers (22 rows), so no SOL moves in them (E-001). Over the whole data, 54.7% of wallets traded exactly one token, and the median token has 233 trades and 130 distinct traders (E-011).

### 3.3 Labels and population

**What the labels are.** There is no ground truth for common control. Our positives are wallet pairs linked by a public on-chain signal: a shared non-exchange first funder, a shared token-transfer row, or a shared Jito bundle. Such a link is a proxy for common control, not proof of it. The signals agree with each other far above chance (cross-signal lifts of 1,520 to 7,172 for all six signal pairs). Same-funder pairs are linked by another signal 15.6% of the time, against 0.010% for same-exchange pairs (known to be unrelated) and 0.001% for random pairs; against a random sample of co-trader pairs the rate is 3.75%, about four times lower (E-002; the rate is from a random sample, so a rerun can differ in the second decimal). Random negatives are therefore far too easy, which is why we use co-traders as negatives. Over the whole data the signal gate counts 5,663,461 funder, 1,498,846 transfer and 805,332 bundle pairs, and 865,900 wallets (12.3%) have a bundle, swap or transfer link (E-002). The linkable population is small and bot-heavy, so results describe that slice and not Solana as a whole.

**Population filters.** A wallet is eligible in a window if it made at least five swap trades there (the primary floor; 1, 3 and 10 are sensitivities, E-030). We remove a deny-list of MELT's exchange accounts and hubs, defined as accounts paired with more than 100 distinct wallets in the window's edge tables; the limit was not tuned (E-008). On validation the deny-list holds 518 accounts and removes 30% of swap, 20% of transfer and 5% of bundle pairs. A template-bot filter, which flags the densest 10% of wallets by distance to their tenth nearest unlinked neighbor, is a declared sensitivity. A first version flagged 95.1% of development wallets and was abandoned; the retained version flags 10% by design but unevenly, 4.5% of wallets with 40 to 79 tokens and 30.7% of wallets with 200 or more on development (E-009).

### 3.4 KOL seeds

Seed wallets come from four public KOL leaderboard lists: one current page and three archived snapshots dated February to March 2025. They give 175 distinct seed wallets, of which 142 appear in MELT and 80 meet an activity rule of 100 or more swaps and 50 or more tokens (E-004). Seeds are pseudonymized as KOL_nnn and never reproduced. All lists post-date the development and validation windows, so the anchors were chosen with hindsight and may have behaved differently at the time (X-18). A seed wallet is an anchor in a window if it first bought at least 20 tokens there, which gives 71, 84 and 50 anchors in the three windows; the H1 primary cell keeps 70, 83 and 49 of them (Table 2).

Table: Dataset and population counts by window: development (1 December 2024 to 14 January 2025), validation (15 January to 13 February 2025) and locked test (14 February to 1 March 2025) (E-004, E-008, E-009, E-011, E-033).
| Measure | Dev. | Val. | Test |
| Tokens first traded | 18,625 | 22,630 | 4,354 |
| Wallets with 40+ tokens after the deny-list | 15,011 | 14,806 | 3,015 |
| Deny-list accounts | 580 | 518 | 296 |
| Flagged by the template filter | 1,502 | 1,481 | 302 |
| Seed anchors (20+ tokens first bought) | 71 | 84 | 50 |
| Seed anchors at the H1 primary cell | 70 | 83 | 49 |
| Funder positives used (cap 10,000) | 10,000 | 10,000 | 10,000 |
| Transfer positives used | 10,000 | 10,000 | 5,468 |
| Bundle positives used | 10,000 | 10,000 | 9,994 |

### 3.5 Windows, pre-registration and verification

**Windows.** The three windows are set on event time and fixed in code. Every edge and feature uses only events in the half-open interval up to the window end, and a lookahead audit passes on real data for development and validation while a deliberately peeking builder fails it (E-019). The locked test opens with a market collapse, so it is also a regime-shift stress test.

**Freeze means tag.** Hypotheses, parameters, statistics and decision rules were committed and tagged before each confirmatory run; a later change is a dated deviation, never an edit under a tag (tags in Appendix A). The run scripts of the single H1, H2 and H3 runs refuse to start without a go string; the H2 and H3 scripts also require a clean working tree and a commit equal to the tag. All refuse a second logged run, and each result file is written once.

**Exposure of each window.** Figure 1 states what each window was used for. Two exposures shape every reading below. The validation window was inspected by exploratory tests before the H1 design was frozen, so the H1 validation run is pre-registered but not blind (X-01). It was later used to choose among three B2 configurations, so H2 validation numbers are hold-out reads that were tuned on (X-28). The locked test is the only window never inspected for H1, and it was used once for H2. Development was explored extensively: 1,921 logged exploratory tests by 10 October 2026, plus an unknown number before the log existed (X-20).

Figure*: figures/fig1_design.png | How each window was used, per hypothesis. Blue: the single guarded confirmatory runs. The validation window was inspected before the H1 freeze (X-01) and tuned on for H2 (X-28), so only the locked test is clean for both.

**Independent verification and the deviation log.** Every confirmatory result and most exploratory ones have a verification script that recomputes their quantities from the profit-and-loss rows or raw sources without the producing code, and each confirmatory verifier was shown to fail on corrupted input (Appendix A). The verifiers check features and scores, not model fitting, which rests on determinism and replay. The deviation log has 58 entries, each recording whether results had been seen when it was made; Appendix D summarizes them.

## 4 Methods

### 4.1 H1 design: recurring early wallets around KOL anchors

**Objects.** An *event* of anchor *a* on token *t* means that *a* first bought *t*, was not its first buyer, and spent at least 1 SOL. A candidate is a non-creator, non-deny-listed wallet that is not a seed. A *recurrer at level m* is a candidate that bought before *a* (strictly earlier, ties dropped) on at least *m* of its events. R_a(m) counts recurrers, and the crowd c_a is the mean number of earlier buyers per event.

**Placebos.** The placebo pool holds eligible non-seed wallets under the same floors. Each anchor receives up to four placebos from its cell of tokens decile, events decile and median-entry-rank quintile (the *events* arm, primary); a robustness arm adds a crowd quintile. Bins break ties by sorting on value and then wallet address, never by chance (X-07).

**Parameters.** The minimum number of events *e* and the recurrence level *m* were chosen by a rule applied to placebo-only diagnostics, without the KOL contrast: *e* = 15 and *m* = 5 (E-014). The declared grid is *e* in {10, 15, 20} by *m* in {4, 5, 6} in the events and crowd arms (18 cells). The development KOL contrast had already been seen when the rule was written, so the choice is blind procedurally but not epistemically (X-09). It was not revisited later, although the same rule applied to validation would have picked *e* = 10 (E-020).

**Size-adjusted statistic.** Recurrer counts do not scale in proportion to activity: on placebo data they grow roughly as events to the power 1.34 to 1.42 and crowd to the power 0.73 to 0.79 (E-015). A raw or per-slot comparison is therefore size-confounded, and the first primary statistic was replaced before any confirmatory run (X-10). In each window we fit, by ordinary least squares on the placebo pool only,

@eq: log(R + 0.5) = a_m + b1_m · log(events) + b2_m · log(crowd)

and take each anchor's residual minus the mean residual of its placebos. The statistic D is the mean of these differences over anchors: D = 0 means no difference at equal size, and D < 0 means fewer recurrers than expected. No seed anchor enters the fit, so a real excess is not absorbed, and the fit is redone in every window. Intervals are percentile bootstraps over anchors (2,000 resamples, coefficients held fixed). The raw count and a per-slot rate are secondaries that never override D.

**Calibration and power.** Before any confirmatory run we drew pseudo-seed anchors from the placebo pool, matched four placebos each and computed D, 300 times, with no KOL information (E-014). The minimum detectable effect is MDE = 2.8 × SE, shown as a ratio; at the primary cell it is 1.125 on development, 1.154 on validation and 1.325 on the locked test (E-014, E-020, E-022).

**Equivalence and classes.** The equivalence margin is log 1.25. It is conventional, because no model of adversary gain exists (X-13). Equivalence within 25% needs a window MDE at or below the margin and a 95% interval inside it; otherwise the class is "no difference detected, not powered for equivalence". Each cell is classed *excess*, *deficit*, *equivalent* or *inconclusive* by its interval. The tier is *strong* if the primary cell and all 18 grid cells are excess, *partial* if only the primary is, and *none* otherwise. One primary test runs per window. A test of the group's specificity and of lead times was planned to run only if this stage passed (X-22).

### 4.2 H2 design: held-out-signal link recovery

**Positives.** For each signal, the positives are the pairs with an edge of that signal built as of the window end: funder pairs share a non-exchange first signer in a cluster of 2 to 100 wallets, transfer pairs share a token-transfer row of 2 to 20 wallets, and bundle pairs share a MELT bundle of at most 20 wallets (E-027). Positives are capped at 10,000 per signal with a seeded draw. Swap-linked pairs (one multi-wallet swap row) are excluded from every headline: wallets that share one transaction share its timestamps, so every behavior feature separates them by construction (X-27).

**Hard co-trader negatives.** A negative is a pair of wallets that first bought the same token in the same 30-second bucket (offsets 0 and 15 s) and share no edge of any signal. Negatives are drawn at 10:1 against positives, stratified by the activity decile of the less active wallet (E-024). Because negatives are co-active by construction, early co-occurrence is uninformative against them.

**Baselines.** The naive baseline is the shared-token count. B0 scores early-buyer co-occurrence against a permutation null. The label-free baselines are A0 (similarity of activity), S0 (similarity of median trade size) and AS0 (both), with nothing fitted (E-026). B1 is a graph heuristic of logistic weights on edges of other signals and common neighbors (E-028).

**The model B2.** B2 is a histogram gradient-boosting classifier with native handling of missing values. Its grid has 16 configurations (learning rate, depth, minimum leaf size, L2 penalty), with up to 300 iterations and early stopping. The early-stopping split is random over rows rather than the development hold-out fold of the frozen specification; it only sets the number of boosting rounds, and its effect was not measured (X-54). A stopping split that shares wallets with the training rows tends to stop later, which should lower held-out scores rather than raise them; if so, B2 is understated, which would make the H2 gain over the label-free baselines conservative and tilt the H4 comparison toward the language model. [CHECK (Ninad): direction stated as in the deviation log, X-54; your suggested wording had it the other way round. Confirm or correct, and keep Section 10 consistent.] Development uses three wallet-disjoint folds. The specified folds of connected components were infeasible, because hard negatives link 45% to 89% of wallets into one component, so pairs that straddle folds are dropped and the development ratio is about 3:1 (X-25). The three best configurations by out-of-fold AUPRC go forward, and validation picks one per cell (X-28).

**Pair features.** Thirty behavior features (P01 to P30) and six edge features (G01 to G06) were fixed in writing before implementation (Table 3). Features are symmetric in the two wallets and use no identifiers. One symmetric rule removes each pair's qualifying shared token (the earliest shared token with entry times within 30 s) from every shared-token feature, for positives and negatives alike (X-23).

Table: Pair-feature groups (E-027). EDGE is used in configurations A and B only.
| Group | IDs | What it measures |
| ACT | P01-P04 | activity gap, minimum, maximum; token-breadth gap |
| SIZE | P05-P09 | median and spread of log SOL spent; P09 is the AS0 distance |
| STYLE | P10-P12 | holding time, share sold, median entry percentile |
| OVERLAP | P13-P16 | shared tokens, Jaccard, overlap coefficient, hypergeometric z |
| TIMING | P17-P21 | co-entries within 1, 5 and 30 s |
| LEADLAG | P22-P23 | consistency and size of one wallet entering first |
| SLOT | P24-P25 | trades in the same or adjacent block slots |
| EARLY | P26-P28 | B0 score, co-early count, null expectation |
| TOD | P29-P30 | hour-of-day cosine and Jensen-Shannon distance |
| EDGE | G01-G06 | edges of other signals, common neighbors, path length |

**Configurations.** Configuration A leaves the label signal out (its edge features and every behavior feature it contaminates are removed); B leaves a tier out; **C is behavior only**, with no edge feature at all. Edge features are inflated in A and B, because negatives are unlinked under every signal by construction (X-26), so **only configuration C counts for the verdict.** Every cell carries two checks: a wallet-disjoint evaluation (pairs whose wallets were never in training) and a restricted evaluation (positives that co-trade within 30 s, against all negatives), which makes the co-trade condition symmetric.

**Statistic and inference.** The primary statistic is the AUPRC of B2 minus that of the best of A0, S0 and AS0 on the same pairs at 10:1. AUPRC depends on the class ratio, so we compare differences, never levels across windows. Intervals come from a paired bootstrap that resamples connected components of positive pairs and resamples negatives independently (2,000 repetitions on the locked test). A cell's one-sided p-value is the larger of its full-evaluation and restricted-evaluation p-values, and Holm correction at 0.05 runs over nine cells (configurations A, B and C for funder, transfer and bundle). H2 holds for a signal if its configuration C cell passes.

### 4.3 H3 design: evasion simulation on the frozen model

The simulation asks how much of the frozen model's separation survives if the operator changes one wallet of a linked pair. Each practice acts on the evader's wallet-token rows at a declared primary strength (E-042): *size jitter* (multiplicative log-normal noise on trade size, sigma 0.5); *delayed entry* (an independent uniform delay of up to 300 s on each first buy); *address rotation* (a new address every 10 tokens, the pair scored by the mean over the evader's addresses; the maximum is a sensitivity); and *fresh wallet* (only trades after a cut at half of the window). Each practice also has a three-point dose grid. These practices replace the split bundles and exchange-funded fresh wallets named in the proposal, which the data cannot implement.

The models are the B2 models of the locked-test run, never re-fitted. One wallet of each positive pair, picked by a seeded coin flip, applies the practice; its partner and all negatives stay untouched, and features are recomputed by the same code path as the control. The effect is the control AUPRC minus the perturbed AUPRC on the same pairs, with a paired component bootstrap of 1,000 resamples. A practice is *supported* if its drop has a Holm-adjusted one-sided p below 0.05 over the four practices in the transfer cell of configuration C. Funder and bundle cells, dose grids and a symmetric run that also perturbs one wallet of every negative pair are descriptive. The simulation runs once on the validation window, which is already exposed (X-28), so it is exploratory by design; the locked test is not touched.
