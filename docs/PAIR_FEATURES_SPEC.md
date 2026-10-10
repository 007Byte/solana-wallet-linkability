# Pair-feature and model specification for RQ-a (B1 and B2)

Written 9 Oct 2026 BEFORE any pair feature or model is implemented (decision D44; roadmap milestone M7, hypothesis H2). It freezes what the models may see, what each feature is for, which features are contaminated by which label signal and therefore removed in each held-out configuration, how models are trained, tuned and compared, and which construction artefacts must be controlled. Anything not in this file is not allowed in B1 or B2 without a dated amendment (`docs/DEVIATIONS.md`). Companion documents: `docs/EVAL_SPEC.md` (sections 3 to 7), `docs/METHODS_AND_STATISTICS.md` (formulas of the baselines), `docs/RESEARCH_PLAN.md` (H2), `docs/ROADMAP.md` (M7, M8).

## 1. What this specification is for
H2 asks whether a model that sees pair features recovers signal-linked wallet pairs better than the naive baseline AND better than the label-free baselines of activity and size (AS0 AUC 0.78 to 0.98 on dev, `results/baselines_dev_read.md`). So the specification has two aims: (a) let B2 use every kind of behavioural evidence the literature and our proxy tests suggest (activity, trade size, holding behaviour, token overlap, co-entry timing, same-slot activity, early co-occurrence, time of day, and, where allowed, edges of other signals); (b) make it impossible for B2 to win by reading its own labels (leakage) or by exploiting how the negatives are built (construction artefacts). Features that merely re-express AS0 are included on purpose, so that any gain of B2 over AS0 is attributable to the other groups (measured by group ablation, section 8).

## 2. Objects and conventions
- **Window and point-in-time rule:** every feature of a pair in window W uses only swap trades with first buy and trades inside W (`after_ts < timestamp <= until_ts`); token creators' rows are excluded; transfers and non-swap rows are never used for behaviour features.
- **Eligible wallets, deny-list and template filter:** as in `EVAL_SPEC.md` section 4 (primary floor `MIN_WALLET_ACTIVITY` 5; deny-list always; template filter as a declared sensitivity).
- **Pairs and labels:** as in `docs/METHODS_AND_STATISTICS.md` section 4 (`eval/pairsets.py`): positives per signal (funder, transfer, bundle; swap the labelled case), hard co-trader negatives 10:1 and 100:1 stratified by the activity decile of the less active wallet.
- **Symmetry:** a pair is unordered. Every feature is a symmetric function of the two wallets (absolute differences, min, max, sums, similarities, shares) or uses the canonical orientation "wallet with the lower id first" only through symmetric summaries. No wallet identifier, address or id is a feature (the model cannot memorise wallets).
- **Wallet profile:** the style profile of `baselines/pseudopair.behaviour_features` (already implemented and input-verified by `scripts/verify_pseudopair_inputs.py`): median and IQR of ln SOL spent, median entry percentile, share of tokens entered in the first ten, median and IQR of ln(1 + entry delay), share of tokens sold, median ln(1 + holding time), median swaps per token, median ROI, win share, plus activity a_w (swap trades), tokens_w (distinct tokens bought) and the 24-bin hour-of-day histogram h_w (UTC, normalised).
- **Shared tokens:** S = tokens both wallets bought in the window; T_w = tokens wallet w bought. First-buy time of w on token t: tau_w(t) (seconds); first-buy slot: sigma_w(t); both from the window's wallet-token table. Trade slots of w: Sigma_w = set of block slots in which w made a swap trade in the window.
- **Missing values:** a feature that needs shared tokens is undefined (NaN) when |S| is below its minimum; the models handle NaN natively; `P13` (|S|) is always present so the model can condition on it. No imputation.

**Amendment 1 (9 Oct, before any feature was computed; DEVIATIONS X-23).** (a) The wallet profile is computed by `eval/pairfeatures.py` over the whole window with natural logarithms (the same definitions as the baselines A0 and S0), not by calling `baselines/pseudopair.behaviour_features` (which is built for half-window profiles and log10); quantities: activity a_w, tokens_w, m_w (median ln SOL spent over tokens with spend above zero), iqr_w (IQR of the same), sold_share_w, median ln(1 + holding time) over tokens sold (0 if none), median entry percentile (entry rank - 1) / n over the wallet's tokens (rank among non-creator buyers), and the 24-bin histogram of the UTC hour of each token's first buy. (b) **The qualifying token is defined by one symmetric rule for every pair:** the shared token with the earliest min(tau_a, tau_b) among those with abs(Delta tau) < 30 s (ties by token id); it is excluded from S and from both token sets for all S-based features (P13 to P23, P26 to P28), for positives and negatives alike (section 6, item 1 said "the sampled token" for negatives; the pair pool does not keep it, and a single rule for all pairs is cleaner). (c) Entry rank is the rank among non-creator buyers by first-buy key, ties by wallet address (as B0). (d) P22 uses the strictly-first indicator over tokens with abs(Delta tau) > 0. (e) P16 is undefined when a wallet's token set is empty after the qualifying-token exclusion (a wallet whose only token was the qualifying token); 25.6% of the dev positives at floor 5 are in that case (bots that trade few tokens many times).

## 3. Pair features (behaviour; allowed in every configuration unless contaminated, section 5)
Columns: **ID**, **group**, **definition** (a symmetric function), **undefined when**, **why it is included** (the hypothesis it carries). The leakage matrix of section 5 refers to these IDs.

| ID | Group | Definition | Undefined when | Why (hypothesis) |
|---|---|---|---|---|
| P01 | ACT | abs(ln a_a - ln a_b) (= A0) | never | operators run bots with similar activity levels |
| P02 | ACT | min(ln a_a, ln a_b) | never | linkage is easier among active wallets |
| P03 | ACT | max(ln a_a, ln a_b) | never | as P02 |
| P04 | ACT | abs(ln tokens_a - ln tokens_b) | never | similar breadth of tokens |
| P05 | SIZE | abs(m_a - m_b), m = median ln SOL spent per token (= S0) | never | similar order sizes (scripted sizing) |
| P06 | SIZE | min(m_a, m_b) | never | level of size |
| P07 | SIZE | max(m_a, m_b) | never | level of size |
| P08 | SIZE | abs(iqr_a - iqr_b), iqr = IQR of ln SOL spent | never | similar size dispersion (fixed vs variable sizing) |
| P09 | SIZE | sqrt(((ln a_a - ln a_b) / sd_ln a)^2 + ((m_a - m_b) / sd_m)^2) (= AS0 distance) | never | the label-free bar as a feature, so gains over it are attributable |
| P10 | STYLE | abs(medians of ln(1 + holding time)) | never (0 for wallets that never sell, with P11) | similar holding behaviour |
| P11 | STYLE | abs(sold_share_a - sold_share_b) | never | bots that never sell vs traders that do |
| P12 | STYLE | abs(median entry percentile_a - median entry percentile_b) | never | similar position in the buyer sequence |
| P13 | OVERLAP | abs(S) | never | tokens in common |
| P14 | OVERLAP | Jaccard = abs(S) / (abs(T_a) + abs(T_b) - abs(S)) | never | relative overlap |
| P15 | OVERLAP | overlap coefficient abs(S) / min(abs(T_a), abs(T_b)) | never | containment |
| P16 | OVERLAP | hypergeometric z of abs(S): (abs(S) - E) / sqrt(Var), E = abs(T_a) abs(T_b) / N, N = tokens bought by any eligible wallet in the window | never | overlap beyond what activity predicts |
| P17 | TIMING | share of S with abs(tau_a(t) - tau_b(t)) <= 1 s | abs(S) < 3 | near-simultaneous entry (scripted copies) |
| P18 | TIMING | share of S with abs(Delta tau) <= 5 s | abs(S) < 3 | as P17 |
| P19 | TIMING | share of S with abs(Delta tau) <= 30 s | abs(S) < 3 | as P17 (see construction artefact, section 6) |
| P20 | TIMING | median abs(Delta tau) over S | abs(S) < 3 | typical entry gap |
| P21 | TIMING | median ln(1 + abs(Delta tau)) over S | abs(S) < 3 | scale-free entry gap |
| P22 | LEADLAG | max(f, 1 - f), f = share of S where wallet with the lower id enters first | abs(S) < 3 | one wallet consistently leads (a follower or copier) |
| P23 | LEADLAG | median abs(Delta tau) over the tokens where the majority leader enters first | abs(S) < 3 or P22 = 0.5 | lead size when a leader exists |
| P24 | SLOT | abs(Sigma_a intersect Sigma_b) / min(abs(Sigma_a), abs(Sigma_b)) | never | trading in the same block |
| P25 | SLOT | mean over the two wallets of the share of its slots with a trade by the other wallet within 2 slots | never | trading in adjacent blocks |
| P26 | EARLY | B0 z (K = 10, as `docs/METHODS_AND_STATISTICS.md`) | abs(S) < 3 | early co-occurrence beyond the permutation null |
| P27 | EARLY | number of tokens in S where both are among the first 10 buyers | never | raw early co-occurrence |
| P28 | EARLY | expected value E under the permutation null | never | the null that P26 uses, so the model can recalibrate |
| P29 | TOD | cosine similarity of the hour-of-day histograms h_a, h_b | never | same active hours (one operator, one schedule) |
| P30 | TOD | Jensen-Shannon divergence of h_a, h_b | never | as P29, a divergence form |

## 4. Edge-derived features (allowed only in configurations A and B, and only from signals that are not held out)
| ID | Definition | Why |
|---|---|---|
| G01 | 1 if the pair is in a funder edge (same non-exchange first signer, cluster 2 to 100) | evidence from another signal |
| G02 | 1 if the pair is in a transfer edge | as G01 |
| G03 | 1 if the pair is in a bundle edge | as G01 |
| G04 | 1 if the pair is in a swap edge | as G01 |
| G05 | number of common neighbours in the union graph of the ALLOWED signals (the pair's own edge excluded) | transitive evidence |
| G06 | shortest-path length in that graph, capped at 3 (3 = none) | as G05 |
In configuration C no G feature is used. A G feature built from the label signal is never used (it would be the label).

## 5. Configurations and the leakage matrix
**Held-out configurations (`EVAL_SPEC.md` section 5):** **A** leave-one-signal-out: the label is signal s; every feature contaminated by s and every edge feature of s is removed. **B** leave-tier-out: the label is tier 1 (swap, transfer, funder) with all tier-1 contaminated features and all tier-1 edge features removed (bundle edges and behaviour remain); or the label is bundle with all tier-1 edge features and tier-1-contaminated features removed. **C** behaviour only: no G feature, and no behaviour feature contaminated by the label signal.
**Contamination rule (by construction):** a behaviour feature is *contaminated by* signal s if it is computed from the same raw fact that defines s or from a quantity that s's definition makes near-deterministic. The swap signal is defined by wallets sharing one multi-wallet swap row (one signature); the bundle signal by wallets sharing a MELT bundle (one atomic block-level unit). Both make sub-block and same-block co-activity near-deterministic for their positives. The transfer signal is defined by token-transfer rows, which no behaviour feature uses (swap trades only). The funder signal is defined by the first-funding signer, which no behaviour feature uses. Hence:

| Feature group | Contaminated by swap | by bundle | by transfer | by funder |
|---|---|---|---|---|
| ACT (P01 to P04), SIZE (P05 to P09), STYLE (P10 to P12), OVERLAP (P13 to P16), TOD (P29, P30) | no | no | no | no |
| TIMING (P17 to P21), LEADLAG (P22, P23), SLOT (P24, P25), EARLY (P26 to P28) | **yes** | **yes** | no | no |

Consequences: label swap or bundle in A or C: TIMING, LEADLAG, SLOT, EARLY are removed; label transfer or funder in A or C: all behaviour features stay; B (tier 1 including swap): TIMING, LEADLAG, SLOT, EARLY removed; B with bundle labels: the same removal. The matrix is conservative (it removes whole groups) and is verified empirically: for each held-out run the ablation of the removed groups on a configuration where they are allowed must change the result (reported, section 8); a feature that behaves as if it were contaminated outside the matrix (a large jump when a supposedly clean group is added for a label that should not share its facts) is a finding and triggers an amendment. `tests/test_pair_features_spec.py` checks that every feature ID has exactly one leakage row.

## 6. Construction artefacts that the evaluation must control (written before they can bite)
1. **Co-trade qualification.** A negative pair is a co-trader pair by construction: both wallets bought the same token in the same 30-second bucket. TIMING and OVERLAP features of negatives are therefore conditioned (|S| >= 1 and a token with |Delta tau| < 30 s exists), while positives carry no such condition. A model could learn "no near-simultaneous co-entry means positive" and appear to detect linkage. Controls: (i) **for every pair, the token that qualified it (negatives: the sampled token; positives: the earliest shared token with |Delta tau| <= 30 s if one exists) is excluded from S before any S-based feature is computed**; (ii) a mandatory second evaluation restricted to **co-trading positives** (positives that also have a shared token with |Delta tau| < 30 s) against the negatives, where the condition is symmetric; (iii) the primary claim is stated on the evaluation where B2 beats the best baseline in BOTH the full and the restricted set, otherwise the restricted result governs. This is also the reason B0's AUC was a coverage effect (E-025).
2. **Activity stratification.** Negatives are matched on the activity decile of the LESS active wallet only, so similarity of activity is free to separate classes (that is what A0 uses). Reported, not removed; the stratification is not changed to favour any model.
3. **Capped positives and clusters.** Positives are capped at 10,000 per signal (seeded); pairs inside one funder or bundle cluster are dependent; all folds and all intervals are cluster-aware (section 7).
4. **Same wallets across windows.** The model is trained on the development window and evaluated on validation and the locked test; wallets recur across windows, but no wallet identifier enters the features; a wallet-disjoint check (pairs whose wallets never appeared in the development training pairs) is reported as a robustness row.
5. **Label-source reuse.** A model that sees edges of other signals (configurations A and B) may exploit the strong correlation between signals (one operator makes several kinds of link); that is why configuration C exists and is reported first.

## 7. Models and procedures
**Naive baseline:** shared-token count (P13). **Label-free baselines:** A0, S0, AS0, B0 (`docs/METHODS_AND_STATISTICS.md`).
**B1 (graph heuristic).** Nodes are eligible wallets; for a pair the evidence is the set of allowed edge signals linking them directly or through common neighbours. Score = sum over allowed signals s' of w_s' x indicator(edge s') + w_n x log(1 + common neighbours), where each weight is the log-odds of the label given that evidence on the development window, estimated separately for each configuration from allowed signals only (four numbers at most; no tuning on validation). Purpose: how far plain graph evidence goes before behaviour is added. Undefined (score 0) for pairs with no allowed evidence; not available in configuration C.
**B2 (gradient boosting on pair features).** `sklearn.ensemble.HistGradientBoostingClassifier`; inputs: the features allowed in the configuration (sections 3 to 5); NaN handled natively; no feature scaling; no class weights (ranking metrics). **Training data:** development-window pairs of the label signal(s): the capped positives and 10:1 stratified negatives (the 100:1 set is evaluation only). **Hyperparameters, declared grid:** learning_rate in {0.05, 0.1}, max_depth in {3, 5}, max_iter 300 with early stopping on a development hold-out fold, min_samples_leaf in {20, 100}, l2_regularization in {0, 1}: 16 configurations. **Tuning:** wallet-disjoint grouped cross-validation on development (folds are unions of connected components of the wallet graph over all training pairs, 5 folds) selects the 3 best configurations by mean AUPRC; **choice:** the validation window picks one of those 3 per configuration and signal by AUPRC at 10:1; the locked test is not used for any choice. Seeds fixed from the cell name. Feature scaling, wallet ids and any window-specific constants are not used.
**Evaluation (frozen in the RQ-a run protocol before M8; this section fixes its shape):** per signal in {funder, transfer, bundle} and configuration in {A, B, C} (nine primary comparisons; swap is the labelled case and is never pooled), the difference in AUPRC at 10:1 between B2 and the best label-free baseline of A0, S0, AS0, with a paired cluster bootstrap on the same pairs (the token-cluster bootstrap of `EVAL_SPEC.md` section 7 replaces the exploratory component bootstrap); family-wise error across the nine comparisons by Holm-Bonferroni at 0.05 (one-sided: B2 better); H2 is supported for a cell if the validation-chosen model passes on the locked test; effect sizes and intervals are reported for all cells whatever the outcome. AUC, recall at 1% and 5% false-positive rate, and the 100:1 negatives are secondaries.
**Dev reads (M7, exploratory):** the same procedure on development (grouped CV) and validation (as a hold-out), reported without p-values, to see before the confirmatory protocol whether the pipeline works, how large the gains over AS0 are and whether the construction artefacts of section 6 bite.

## 8. Pre-declared analyses (all exploratory unless the M8 protocol says otherwise)
1. **Group ablation:** leave-one-group-out and one-group-only over ACT, SIZE, STYLE, OVERLAP, TIMING, LEADLAG, SLOT, EARLY, TOD, edges; the AUPRC change is the evidence for what carries the signal.
2. **Restricted evaluation (section 6, control ii)** for every reported cell.
3. **Wallet-disjoint robustness (section 6, item 4).**
4. **Floor sensitivity** (`MIN_WALLET_ACTIVITY` 1 / 3 / 5 / 10) and the template filter on and off, as declared in D31.
5. **Calibration check:** the score distribution on negatives from a different bucket offset to show that no score depends on the sampling offset.
6. **Failure analysis:** the 100 highest-scoring negatives and 100 lowest-scoring positives characterised by group-level statistics only (counts, no wallet addresses).

## 9. What each outcome would mean
- **B2 beats AS0 in the restricted and full evaluations, in several cells:** behaviour beyond activity and size recovers signal-linked pairs; the group ablation says which kinds (token overlap, timing, hold style, time of day). A privacy-relevant result: an observer gains from richer behaviour.
- **B2 does not beat AS0 (intervals include 0):** activity and size similarity already carry the signal; a null with its interval is the finding (and the strong baseline is itself a contribution).
- **B2 beats AS0 only through TIMING, LEADLAG, SLOT or EARLY features in configurations that allow them, and not in C for swap and bundle labels:** the gain is label leakage by construction; reported as such.
- **B2 beats AS0 in the full set but not in the restricted set:** the gain is a construction artefact (section 6.1); the restricted result governs.

## 10. Implementation and verification plan (to be done after this file is committed)
`src/wallet_linking/eval/pairfeatures.py` (feature computation in DuckDB over `PairSets`), `src/wallet_linking/baselines/b1.py`, `b2.py`, `eval/heldout.py` (configurations A, B, C by the matrix), `eval/metrics.py`; unit tests with synthetic planted pairs (a planted copier pair must score high on TIMING/SLOT, a planted same-schedule pair on TOD); `scripts/pair_features_dev_read.py`; **independent verification** `scripts/verify_pair_features.py` (recompute every feature for sampled pairs in plain Python from the PnL rows and trades, check the qualifying-token exclusion, the leakage removal per configuration, the cluster-disjoint folds, and the logged metrics). Register entries E-027 (feature computation and verification) and E-028 (B1 and B2 dev reads) are opened as `proposed` now (`docs/EXPERIMENT_REGISTER.md`).

## 11. Amendment 2 (9 Oct 2026, before any model was fitted; deviations X-25, X-26)
Found while implementing E-028, from pair-set structure only (no model output seen):
(a) **Folds.** Section 7's five folds as unions of connected components over all training pairs are infeasible: the hard-negative pairs connect 45 to 89% of the wallets into one component (dev, floor 5: funder 54%, transfer 65%, bundle 64%, swap 45%, tier 1 pooled 89%). Replacement: **3 wallet-disjoint folds.** Each wallet gets one fold (wallets joined by any positive pair share a fold: connected components of the positive pairs; every other wallet by a seeded hash of its id). In fold f the test pairs are those with both wallets in f, the training pairs those with both wallets outside f; **pairs that straddle are dropped** (about 2/3 of the negatives; positives are all kept because the wallets of a positive pair share a fold, so the evaluated class ratio is about 3:1 rather than 10:1 and AUPRC values are higher than at 10:1 prevalence; baselines are scored on the same pairs). Early stopping inside a fit uses a random 10% of the training pairs (it chooses the number of trees only).
(b) **Configuration B per signal.** Tier-1 B (swap, transfer, funder held out together) is ONE model trained on the pooled tier-1 pairs and evaluated separately on funder and transfer (and on swap, as the labelled case); B for bundle is a separate model with no edge features. The nine primary cells are funder, transfer, bundle x A, B, C.
(c) **Artefact 6, edge-indicator construction.** Negatives are drawn from pairs linked by NO signal (`anyk`), so every allowed-signal edge indicator and the neighbour counts are 0 for every negative by construction, while positives of one signal are often linked by another. Edge features (G01 to G06) therefore separate classes more than they would in a population where non-label pairs are sometimes linked by other signals. Configurations A and B are reported with this caveat; configuration C (no edge features) is the clean behavioural read and is reported first.
(d) **B1 weights** are the coefficients of an unpenalised logistic regression of the label on the allowed-signal indicators and log(1 + common neighbours), fitted on the training pairs of each fold (it is the log-odds estimate of section 7 made precise).
(e) **Tuning optimism.** The dev read picks the 3 best of the 16 configurations by mean out-of-fold AUPRC on the same folds it reports; the reported value is the mean of those 3, and is optimistic by the selection. The clean number is the validation hold-out (next step of E-028).
