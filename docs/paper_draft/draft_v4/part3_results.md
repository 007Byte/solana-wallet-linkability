## 5 Results: H1, Recurring Early Wallets Around KOLs

H1 is not supported in the predicted direction. At equal size, KOL anchors have fewer recurring early wallets than matched placebos in all three windows, and the outcome tier is *none* in both confirmatory windows (E-021, E-023). Two limits apply to every number in this section: the validation window had been inspected before the H1 design was frozen (X-01), and the seeds are hindsight-selected survivors (X-18).

### 5.1 Primary cell by window

Figure 2 shows the primary cell (*e* = 15, *m* = 5, events arm). On development the estimate is -0.181 (95% interval -0.251 to -0.113), about 17% fewer recurrers at equal size; this window is exploratory, because its contrast had been seen when the parameters were chosen (E-016). The single validation run gives -0.193 (-0.265 to -0.125), about 18% fewer (E-021). The single locked-test run, in the only window never inspected for H1, gives -0.230 (-0.421 to -0.056), about 21% fewer (E-023). The three windows agree in sign and class; we report them side by side and do not pool them (X-03).

Figure: figures/fig2_h1_primary.png | H1 primary cell by window: size-adjusted log-ratio of recurrers, anchors minus matched placebos, with 95% interval (E-016, E-021, E-023). Below 0 means fewer recurring early wallets than placebos. MDE: placebo-only minimum detectable effect (E-014, E-020, E-022).

**Why adjust for size.** Seed anchors are bigger than ordinary wallets, and the three ways of comparing them disagree (Table 4). Matched only on token count, anchors have about 50% more events than their placebos on development and validation (log-ratio of events +0.422 and +0.429; +0.270 on the test) and show an apparent excess of raw recurrers on development and validation. Matching on events and entry rank removes that imbalance and the raw count becomes flat, but the anchors then have a larger early crowd than their placebos (log-ratio +0.120, +0.259 and +0.134). The fitted residual adjusts for both and gives a deficit in all three windows. A reader who looked only at a raw count would see an excess, no difference or a deficit depending on the matching, which is why the statistic was settled on placebo data before any confirmatory run (E-015, X-10).

Table*: The same data, three comparisons (*e* = 15, *m* = 5; log-ratio of anchors minus matched placebos, 95% interval) (E-016, E-021, E-023).
| Window | Token count only, raw count | Events-matched, raw count | Events-matched, size-adjusted (primary) |
| Development | +0.371 (+0.168, +0.566) | -0.010 (-0.125, +0.112) | -0.181 (-0.251, -0.113) |
| Validation | +0.318 (+0.143, +0.497) | -0.029 (-0.148, +0.082) | -0.193 (-0.265, -0.125) |
| Locked test | -0.048 (-0.317, +0.217) | -0.145 (-0.352, +0.054) | -0.230 (-0.421, -0.056) |

### 5.2 Equivalence, the grid and calibration

**What is ruled out.** On validation the MDE (1.154) is below the margin, so the equivalence rule applies. An excess of recurrers above 25% is ruled out, but two-sided equivalence within 25% is not met: the lower end of the interval (-0.265) lies beyond the margin (-0.223), and the smallest margin the interval supports is 1.304 (E-021). On the locked test the MDE (1.325) exceeds the margin, so the protocol allows no equivalence statement (E-023). We therefore make the "excess above 25% ruled out" statement for validation only. The margin has no principled derivation (X-13); across the 27 validation cells the smallest supported margin runs from 1.151 to 1.558 (Figure 5 in Appendix B).

**The grid.** All 18 cells of the declared grid show a deficit on development and on validation, and 14 of 18 on the locked test, where the four cells whose intervals include 0 are all at *m* = 4 (Figure 3). "18 of 18 cells" is a statement about sign: across cells and windows, the smallest ratio margin that contains a cell's interval runs from 1.151 to 2.297, that is, from within about 15% to about a factor of two (E-016, E-021, E-023). The secondary statistics on validation point the same way or are flat: the per-slot rate gives -0.276, the crowd-matched arm -0.177, and the raw count -0.029 (E-021). The locked-test pool fit differs from development in every cell (for example, the crowd coefficient is 0.25 to 0.62 against 0.72 to 0.80 on development), which we report as an instability of the regime, not something to correct (E-022, E-023).

Figure: figures/fig3_h1_grid.png | H1 across the declared grid (events and crowd arms, *e* × *m*), per window, with 95% intervals. Filled: interval below 0; hollow: interval includes 0; blue: the primary cell (E-016, E-021, E-023).

**Calibration.** Under a placebo-versus-placebo null, built from pseudo-seeds drawn from the real KOL bins, the mean contrast lies within ±0.006 of 0 on development and validation and within ±0.011 on the test window. The bootstrap false-positive rate over the nine cells of each window is 3% to 10% (9%, 9% and 4% at the primary cell), against 5% expected; each rate comes from 100 draws, so it is coarse (E-014, E-020, E-022; Figure 6 in Appendix B). A first statistic that divided by the arithmetic mean of the placebos was biased negative under this null and is superseded (X-04, E-012). The null is calibrated for a log-linear model; a quadratic fit in the same covariates gives -0.184 against -0.181 on development, so the functional form does not drive the result (E-017).

### 5.3 Diagnostics that look for the cause

All diagnostics are exploratory, on the development window, after the H1 contrast had been seen; none changes a class. They rule out several explanations and leave the cause open.

- **Timing.** KOL anchors enter at the same entry percentile as placebos (-0.002). The timing imbalance predicts a gap of -0.001 against the measured -0.181, and adding timing terms to the placebo fit moves the estimate to -0.133 (-0.204 to -0.067), still a deficit (E-017).
- **Specificity.** The before-share of an anchor's own recurring group minus that of placebos is -0.001 to +0.007, and the overlap between KOLs' recurring groups (Jaccard 0.13 to 0.14) is below the KOL-to-placebo overlap (0.19 to 0.22). The recurring wallets look like a general early-buyer pool, not a KOL-specific group (E-018).
- **Counting groups.** Counting recurrers as signal-linked groups rather than addresses gives -0.180 (-0.247 to -0.116), a difference of +0.000 from the address count, which gives no sign that rotation among wallets linked by funder, bundle or transfer explains the deficit; the pre-declared group-size flag was raised, so this reading is harder to interpret (E-037).
- **Followers and crowd turnover.** Repeat wallets that enter after the anchor are at placebo level (+0.032, -0.101 to +0.171), so the shortfall concerns wallets entering before the anchor only (E-038). A more transient earlier crowd does not explain it either: refitting with turnover covariates deepens the deficit to -0.214 (E-039).

Trade size and token type were not examined. Two earlier designs were also null: a premise pilot on nine high-gain wallets (low power, E-003) and a test of signal-linked wallets of KOL anchors, which also exposed the validation window (E-005, X-01). The planned per-candidate test was not pursued: with 823,953 tests, a candidate could be flagged at a false-discovery rate of 0.05 only if it preceded the anchor on at least 24 shared events (E-011).

### 5.4 What the statistic can see

A planted-effect check (exploratory; development; placebo anchors only) asks how large a real recurring group must be for the frozen statistic to report it (E-041). The median pseudo-seed has 158 recurrers. Twenty planted recurrers, each present on 40% of events, are detected in 94% of draws (mean contrast +0.144); 12 in 66% and 5 in 21%. Detection is not monotone in the planted share: at 80% of events, 20 planted wallets are detected in only 61% of draws, which we cannot explain. The H1 result therefore speaks to large recurring groups of about 20 wallets entering on 40% of events, and says little about smaller groups or other patterns.

Rotation acts in the other direction. If a recurring group sits behind rotating addresses, the count of recurrers does not change, so the statistic cannot see it. If 10% of the already-early slots move to fresh addresses, the contrast falls to -0.151, and 25% gives -0.421, against the measured -0.181 (E-041). A deficit of the measured size is therefore compatible with modest rotation of the early crowd. It is not evidence that rotation occurs: E-039 found a lower share of new wallets before seed anchors, which points away from dilution but does not test rotation of established wallets, and planted wallets are independent of tokens and timing while real ones are not.

### 5.5 How far ahead (descriptive)

RQ-b also asked how far ahead of a KOL the recurring wallets enter. The analysis plan had three stages (recurrence, specificity of the recurring group, lead time), and stages 2 and 3 were conditional on stage 1, so they were not run on the confirmatory windows (X-22). For orientation only, the raw early-entry profile on development has 71 anchors with a median of 156 recurrer wallets each. The median anchor has at least one recurrer before it in 97% of its events (at least three in 91%), and the median lead of the recurrers' before-events is 81 s, with 45% within 60 s, against 148 s over the before-events of all candidates; on validation the two medians are 53 s and 100 s (E-011). These profiles are raw and not size-adjusted, so the size effect of Table 4 applies to them, and no lead time was compared with placebos.

### 5.6 By leaderboard list and snapshot date (exploratory)

The seeds come from four lists, all dated after the development window: archived boards of 20 February, 8 March and 19 March 2025 [8] and the current page, saved in October 2026. Splitting the development primary cell by list (E-046; the split reproduces the full-sample estimate exactly), the deficit appears for the seeds of every list: -0.202 (-0.287 to -0.123) for the 53 anchors on the 20 February board, -0.193 for the 54 on the 8 March board, -0.173 for the 55 on the 19 March board and -0.157 (-0.253 to -0.059) for the 18 on the current page; the groups overlap heavily. Seeds on the board dated inside the data period show, if anything, a larger deficit than the 17 seeds found only on later lists (-0.202 against -0.115; difference -0.087, interval -0.219 to +0.043). There is therefore no sign that seeds found only in hindsight produce the deficit, although every list post-dates the window and the groups are small.

## 6 Results: H2, Behavior-Based Link Recovery

H2 is supported for transfer-linked pairs only. In the locked test, a behavior model fixed beforehand beat the best label-free baseline for transfer and did not for funder or bundle (E-034). Positives are proxy labels in a bot-heavy population, and configuration C (behavior only) is the only configuration that counts.

### 6.1 The bar: label-free baselines

Early-buyer co-occurrence is weak. B0's development AUC is 0.610, 0.622 and 0.562 for funder, transfer and bundle, the bare indicator "score defined" already reaches 0.57 to 0.65, and among covered pairs B0 is at or below chance: its AUC is a coverage effect (E-024, E-025). Label-free similarity of activity and trade size is a much stronger bar. AS0 reaches development AUC 0.909 (funder), 0.812 (transfer) and 0.781 (bundle), 0.19 to 0.30 above B0 (E-026). Linked wallets are alike in activity and order size, as if one script ran them. AS0 is the best baseline in every full evaluation on development, validation and the locked test. The graph heuristic B1, which uses only edges of other signals, is far below AS0 (development AUPRC 0.22 to 0.40) even though its inputs are inflated in its favor (E-028, X-26).

### 6.2 Development and validation (exploratory)

B2 in configuration C beats AS0 for every signal on development (out of fold, optimistic by grid selection) and on the later validation window (tuned on), with every interval above 0 and with the restricted evaluation close behind (Table 5). On validation its AUC is 0.965, 0.966 and 0.962 against 0.884, 0.739 and 0.873 for AS0, and on wallet-disjoint pairs the difference is +0.326, +0.471 and +0.279 (E-028).

Table: B2 minus AS0, AUPRC, configuration C, exploratory windows: full evaluation [95% interval]; restricted evaluation (E-028). Development is scored at about 3:1 and validation at 10:1, so only differences are comparable.
| Signal | Development (out of fold) | Validation (tuned on, X-28) |
| funder | +0.165 [+0.130, +0.211]; +0.146 | +0.334 [+0.277, +0.388]; +0.319 |
| transfer | +0.204 [+0.103, +0.343]; +0.127 | +0.406 [+0.184, +0.491]; +0.296 |
| bundle | +0.207 [+0.170, +0.271]; +0.209 | +0.306 [+0.275, +0.336]; +0.308 |

### 6.3 Confirmatory locked test

The pre-registered family has nine cells (configurations A, B and C for funder, transfer and bundle). B2 was trained on development, its configuration chosen on validation, and it was run once on the locked test (14 February to 1 March 2025). A cell passes only if Holm correction of the larger of its full and restricted p-values gives p below 0.05 (Table 6).

Table*: The confirmatory family of nine cells on the locked test: AUPRC difference of B2 minus the best label-free baseline at 10:1 [95% interval] (E-034). Only configuration C counts for the verdict; A and B carry edge features inflated by the negative sampler (X-26).
| Cell | Full evaluation | Restricted evaluation | p (larger of two) | Holm-adjusted p | Class |
| **C: funder** | +0.278 [+0.155, +0.432] | +0.140 [-0.052, +0.311] | 0.0805 | 0.3218 | not supported |
| **C: transfer** | **+0.604 [+0.228, +0.627]** | **+0.569 [+0.024, +0.625]** | 0.0035 | **0.0210** | **supported** |
| **C: bundle** | +0.168 [+0.005, +0.537] | +0.164 [-0.016, +0.554] | 0.0550 | 0.2749 | not supported |
| A: funder | +0.253 [+0.121, +0.419] | +0.117 [-0.093, +0.290] | 0.1224 | 0.3223 | not supported |
| A: transfer | +0.617 [+0.325, +0.648] | +0.604 [+0.218, +0.661] | 0.0005 | 0.0045 | supported |
| A: bundle | +0.314 [+0.174, +0.559] | +0.310 [+0.163, +0.571] | 0.0005 | 0.0045 | supported |
| B (tier 1): funder | +0.256 [+0.067, +0.438] | +0.130 [-0.165, +0.358] | 0.1779 | 0.3223 | not supported |
| B (tier 1): transfer | +0.473 [+0.306, +0.508] | +0.357 [+0.106, +0.412] | 0.0005 | 0.0045 | supported |
| B: bundle | +0.143 [-0.031, +0.527] | +0.139 [-0.055, +0.540] | 0.1074 | 0.3223 | not supported |

**H2 is supported for transfer only: in configuration C, a model fixed beforehand separated transfer-linked pairs from hard co-trader negatives better than the best label-free baseline (AUPRC difference +0.604, Holm-adjusted p 0.021).** It is not supported for funder (adjusted p 0.322) or bundle (0.275). Both fail because the restricted evaluation's interval includes 0 and the rule takes the larger of the two p-values; no cell was rerun. Four of nine cells pass, but the A and B passes are not behavioral gains (X-26). Every point estimate of the difference is positive in the full, restricted and wallet-disjoint evaluations, and a token-cluster bootstrap agrees for funder and transfer (E-034).

Table*: Locked test, configuration C, full evaluation at 10:1: levels and operating points (E-034). Recall is a ranking measure on proxy labels, not a recovery rate of owners.
| Signal | Positives | AUPRC B2 / AS0 | AUC B2 / best baseline | B2 recall at 1% / 5% FPR |
| funder | 10,000 | 0.738 / 0.460 | 0.954 / 0.869 | 0.401 / 0.805 |
| transfer | 5,468 | 0.860 / 0.256 | 0.974 / 0.691 | 0.665 / 0.909 |
| bundle | 9,994 | 0.608 / 0.440 | 0.894 / 0.898 | 0.358 / 0.573 |

Differences hide levels (Table 7). For bundle, B2's AUC (0.894) is slightly below the best baseline's (0.898) although its AUPRC is higher. Part of the transfer difference is the baseline falling: AS0's transfer AUPRC is 0.420 on validation and 0.256 on the test, against B2's 0.860 on the test. The transfer interval is wide and skewed, resting on 5,468 positives of which 2,916 co-trade (E-033, E-034). The result is for one window with a regime shift, and the score ranks pairs; it is not a recovery rate of owners.

### 6.4 Robustness

**Population and sampler (validation).** Across the activity floors 1, 3, 5 and 10, each with the template filter off and on, the configuration C gain stays between +0.274 and +0.549 with every interval above 0, which a rule written before the run classes as stable for all three signals (E-030). The score does not depend on the 30-second bucket offset used to draw negatives, including offsets of 7 s and 22 s never used in training (AUC differences of -0.001 to +0.000; Kolmogorov-Smirnov distance 0.003 to 0.008) (E-031).

**Locked-test secondaries (exploratory; they cannot change a class).** Across the same eight variants, the transfer difference ranges from +0.541 to +0.655 and is stable, although its restricted interval includes 0 in 2 of the 8 variants. Funder (+0.162 to +0.565) and bundle (+0.112 to +0.348) are positive in every variant but fragile: in some variants the interval includes 0 (Figure 7 in Appendix B) (E-036). Their non-support should therefore be read as "not shown at floor 5 in this window", a limit on that non-support and not a rescue of it.

**Size-matched negatives (development).** With unlinked negatives matched to the positives on trade-size gap, S0 falls to chance (AUC 0.489 to 0.514) and the gain remains: +0.331, +0.332 and +0.274 for funder, transfer and bundle (E-040). Transfer loses the most AUC (0.959 to 0.917), so part of its separation did lean on size.

### 6.5 What the score measures

**Group ablation (development).** For funder and transfer the gain is spread over redundant groups of behavior (Figure 4). Leaving out any single group costs at most about 0.03 AUC; alone, trade size gives AUC 0.933 (funder) and 0.910 (transfer), shared-token overlap 0.918 and 0.891, and activity 0.895 and 0.893. Timing, lead-lag, same-slot and early-entry features alone are weak. For bundle, trade size carries the gain: without it AUC falls to 0.783, level with AS0 (E-029).

Figure: figures/fig4_ablation.png | B2 group ablation, configuration C, development out of fold. Filled: the group alone; hollow: all groups except it; dashed line: the full model (E-029). Bundle omits groups contaminated by its label construction.

**Failure analysis (validation, group-level statistics only).** The 100 highest-scoring negatives per signal are near-twins of linked pairs: their median absolute log activity ratio is 0.087, 0.096 and 0.000 (funder, transfer, bundle) against 1.674, 1.372 and 1.744 for all negatives, and their hour-of-day profiles are near-identical (cosine above 0.999) in 64%, 27% and 89% of them against under 1% of all negatives. The 100 lowest-scoring positives are asymmetric or uncovered: their median absolute log activity ratio is 2.435, 1.298 and 2.035 against 0.231, 0.258 and 0.182 for all positives, and their median number of shared tokens left is 0, 2 and 0 (E-032). The locked test repeats the pattern (E-036). A high B2 score therefore means that the two wallets behave like one script: similar activity, trade size and daily schedule. Linked wallets with different roles score low, and unlinked look-alike co-traders score high. B2 measures same-script similarity, not common control or ownership.

### 6.6 Construction artifacts found and disclosed

The evaluation had artifacts that we found after designing it; all but the swap contamination, which the first model's swap result revealed (X-27), were found before any model was fitted.

- **Co-trade qualification.** The qualifying token is excluded for every negative but only for 57.8%, 73.8% and 76.8% of funder, transfer and bundle positives on development, so shared-token and timing features are defined unevenly (E-027, X-23, X-24). The restricted evaluation controls this; on the locked test it is where funder and bundle fail.
- **Edge-feature inflation.** Negatives are unlinked under every signal, so edge indicators are 0 for all of them, which inflates configurations A and B (X-26).
- **Swap positives.** Pairs from one shared swap transaction are separated by every behavior group (one-group AUC at least 0.985), so swap is a labeled case only (E-029, X-27).
- **Development folds.** The connected-component folds cannot exist, and wallet-disjoint folds lose about two thirds of the negatives (X-25), so development AUPRC levels are never compared with later windows.

### 6.7 Is behavior distinctive at all? (exploratory)

Two early checks asked whether behavior is distinctive at all, before any signal label is used (trained on development, scored on validation) (E-006, E-007). Each eligible wallet's tokens are split into two halves, and the halves are matched among 3,000 candidates. The other half of the same wallet is the top-ranked match for 27.9% of wallets (interval 26.3% to 29.6%; chance 0.03%), is in the top 10 for 60.1%, and the mean reciprocal rank is 0.389; with 500 candidates the top-1 rate is 51.6%. It rises with activity, from 23.0% for wallets with 40 to 79 tokens to 33.3% for 80 to 199 and 48.4% for 200 or more, and interleaving the halves, an easier bound, gives 77.4%. Second, a model trained on same-wallet halves and applied to signal-linked pairs against co-trader negatives has AUC 0.940 (funder), 0.790 (transfer), 0.681 (swap) and 0.659 (bundle), against 0.689, 0.535, 0.372 and 0.389 for activity alone; with the deny-list and template filter the values are 0.921, 0.798 and 0.783 for funder, transfer and bundle. The swap row rests on 19 clusters (interval 0.530 to 0.999) and the transfer interval is 0.770 to 0.922, so the cross-wallet rows are read as direction only. These checks measure how distinctive behavior is within one slice, using matched halves of the same wallet; they identify no person.

### 6.8 Cost of linking (descriptive)

We timed the pipeline for the transfer cell of configuration C on the development window on an ordinary laptop (AMD Ryzen AI 7 350, 16 logical processors, 33 GB of memory) (E-045). Building the window's tables and pair sets, computing the 30 behavior features for 110,000 pairs, fitting B2 once and scoring every pair took 39 s in total (0.36 ms per pair) and 9.5 GB of peak memory, with no API calls and no paid service; a first run with a cold file cache took 69 s. Scoring new pairs with an already fitted model costs only the feature and scoring steps (10.4 s here). The 110,000 pairs were already selected by the pair construction (signal links and co-trading in the same 30-second bucket); scoring every possible pair among the 7.0 million wallets, about 10^13 pairs or roughly 10^8 times as many, was not measured. The one-time download and conversion of the public data were not timed and may well be the largest cost of the pipeline. For this attacker, scoring candidate pairs that have already been selected costs little computation; the cost of finding candidates among all wallets is not measured here.

### 6.9 A fine-tuned language model (H4, exploratory)

H4 asked whether a fine-tuned language model, given the same 30 behavior features written as text, separates the validation transfer pairs better than B2 (110,000 pairs at 10:1; one logged run under a tagged protocol; exploratory, because validation was exposed to model choice) (E-047, X-56). It does not. The fine-tuned 7-billion-parameter model reaches AUPRC 0.8040 against 0.8260 for B2, a difference of -0.0113 (interval -0.0480 to +0.0472; one-sided 95% lower bound -0.0441); without fine-tuning the same model reaches 0.1787 zero-shot and 0.1412 with a structured prompt. The interval includes zero, so we read the result as a tie, not a loss. A rehearsal with the same configuration and seed, which is not a logged result, gave 0.8151; that run-to-run spread is as large as the gap to B2, so one training run per cell cannot separate the gap from retraining noise. Fine-tuning, not prompting, brings the model to parity with B2.

## 7 Results: H3, Simple Evasion Practices

In this exploratory simulation, four simple evasion practices applied to one wallet of a transfer-linked pair produce no supported drop in the frozen model's recovery, apart from a tiny one for size jitter; rotation and fresh wallet are inconclusive (Table 8). Funder- and bundle-linked pairs, which were descriptive only, react more.

Table*: H3 at the primary strength of each practice: drop in AUPRC (control minus perturbed) on the same pairs, configuration C, validation window [95% interval]. A positive drop means recovery falls. Only the transfer column carries the pre-specified Holm test; the funder and bundle columns are descriptive (E-042).
| Practice (primary strength) | Transfer: drop | Holm-adjusted p | Verdict | Funder: drop (descriptive) | Bundle: drop (descriptive) |
| Control AUPRC | 0.826 | | | 0.865 | 0.842 |
| Size jitter (sigma 0.5) | +0.006 [+0.003, +0.013] | 0.0040 | supported, tiny | +0.008 [+0.004, +0.019] | +0.016 [+0.012, +0.020] |
| Delayed entry (up to 300 s) | -0.017 [-0.061, -0.006] | 1.0000 | reversed (artifact) | -0.019 [-0.027, -0.014] | -0.031 [-0.036, -0.026] |
| Address rotation (every 10 tokens) | -0.017 [-0.066, +0.011] | 1.0000 | not supported | +0.021 [-0.006, +0.060] | +0.028 [+0.021, +0.037] |
| Fresh wallet (cut at half the window) | +0.004 [-0.069, +0.118] | 1.0000 | not supported | +0.049 [+0.013, +0.084] | +0.121 [+0.079, +0.170] |
| Pairs unscorable under fresh wallet | 1,345 of 10,000 | | | 4,434 of 10,000 | 3,947 of 10,000 |

### 7.1 Primary result

Jitter is the only practice with a supported drop for transfer-linked pairs, and it is under one percentage point of AUPRC; the dose grid moves it from +0.002 at sigma 0.25 to +0.016 at sigma 1.0. The rotation and fresh-wallet intervals are wide (rotation reaches +0.011 and fresh wallet +0.118), so for those two practices the result makes no claim either way. The fresh-wallet cell could score only 8,655 of 10,000 pairs, because the remaining 1,345 have no trades after the cut, and its control AUPRC on the kept pairs is 0.824 (E-042).

### 7.2 The delayed-entry reversal is a construction artifact

Delayed entry raised recovery (drop -0.017; -0.042 at delays of up to 3,600 s). We diagnosed this from the saved artifacts before quoting it (E-043). The rise does not come from lead-lag behavior, the hypothesis declared in advance: perturbing only the lead-lag features lowers recovery. It sits entirely in the 22.6% of pairs whose shared-token count grew (-0.0197 for those 2,261 pairs, against +0.0001 for the 73.2% whose count did not change). The likely mechanism is our qualifying-token rule: a random delay of up to 300 s usually pushes the qualifying token's entry gap beyond 30 s, so the token is no longer excluded, returns to the shared set, and the frozen model reads the larger overlap as evidence of a link. This mechanism is inferred from the split and a median change of +1 shared token, not checked token by token (X-43). Rotation and fresh wallet show no sign of the same route: under them the shared-token set can only shrink, and no feature group explains their totals, although the exclusion rule was not tested directly for rotation (E-044).

### 7.3 Funder, bundle and the symmetric run (descriptive)

The pre-specified test covers transfer only, and the statement "no supported drop" should not be read for funder or bundle (Table 8). For bundle-linked pairs, fresh wallet, rotation and jitter all lower recovery with intervals above 0; fresh wallet lowers it most (+0.121), and rotation every five tokens gives +0.073. For funder-linked pairs, fresh wallet (+0.049; +0.178 when the cut moves to 0.75 of the window) and jitter (+0.008) lower recovery, while rotation is inconclusive. Delayed entry raises recovery for all three signals; we did not test whether the qualifying-token artifact explains the funder and bundle rows. Fresh wallet also removes pairs from scoring: an evader with a fresh wallet is invisible to this pipeline for about 13%, 44% and 39% of transfer, funder and bundle pairs, which the AUPRC drop does not count (E-042). When the same practice is also applied to one wallet of every negative pair, the drops are much larger for delayed entry, rotation and fresh wallet (+0.112, +0.110 and +0.210), while jitter is unchanged (+0.005 against +0.006), which suggests that the frozen model reacts to unusual profiles in general rather than to a disguised link; the delay figure may carry the same construction caveat.

A drop measures how much the frozen model leans on the behavior a practice changes, not how hard evasion is for a real adversary. The practices, strengths and evader rule are our assumptions; the model is not re-fitted and the evader does not adapt; there is one draw in one exposed window; and the replay of the run was not completed (X-42).
