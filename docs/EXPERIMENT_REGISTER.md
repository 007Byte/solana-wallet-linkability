# Experiment register

One record per test, in order. This is the paper's source of truth for "what did we run, why, how, and what did it show". Fields follow `docs/RECORD_KEEPING_STANDARD.md` section 2. Backfilled on 9 Oct 2026 (D43) for E-001 to E-026 from the ledger, results files and logs; from now on a record is opened (status `proposed`) before an experiment runs and completed the same day it finishes. Numbers are copied from the named results files; if a record and a results file disagree, the results file wins and the record is corrected in a dated note.

**Class:** C confirmatory (pre-registered, run once), E exploratory (a hypothesis, never evidence), A audit or calibration, P preparation (placebo-only and size-only: no KOL contrast), D descriptive. **Reviewed by:** the second reader; `pending` for all backfilled records until Ninad reads them (DEVIATIONS X-21).
Record fields: **Q** question and hypothesis served; **Why** the reason for running it; **Method** script, data window, parameters; **Result** numbers; **Meaning** interpretation and limits; **Verified** by; **Files**; **Commit/tag**; **Related** decisions and deviations.

## Index
| ID | Date | Title | Class | Serves | Window | Status |
|---|---|---|---|---|---|---|
| E-001 | 4 Oct | MELT data layer validation | A | all | full data | done |
| E-002 | 4 Oct | Signal gate | E | H2, design | full data | done |
| E-003 | 4 Oct | Whale pilot (premise test) | E | H1 | full | done |
| E-004 | 7 Oct | KOL seed overlap with MELT (G-KOL) | D | H1 | dev, val, test counts | done |
| E-005 | 7 Oct | KOL-anchored test, old H3 | E | H1 | dev, val | done (superseded) |
| E-006 | 7 Oct | Pseudo-pair linkability | E | H2 | dev train, val eval | done |
| E-007 | 8 to 9 Oct | Pseudo-pair transfer to cross-wallet pairs | E | H2 | val | done |
| E-008 | 9 Oct | Deny-list v1 | P | H2, H1 | dev, val | done |
| E-009 | 9 Oct | Template-bot filter v1 (failed) and v2 | P | H2 | dev, val | done |
| E-010 | 9 Oct | Feature ablation | E | H2 | dev train, val eval | done |
| E-011 | 9 Oct | Dataset summary, early-entry profile, power check | D | H1 | dev | done |
| E-012 | 9 Oct | Threshold sweep v1 | E | H1 | dev | superseded (biased) |
| E-013 | 9 Oct | Event-matched placebos and stage 2b v1 | E | H1 | dev, val | superseded |
| E-014 | 9 Oct | Placebo-only diagnostics, parameter selection, calibration | P/A | H1 | dev | done |
| E-015 | 9 Oct | Placebo-only scaling check | P | H1 | dev | done |
| E-016 | 9 Oct | H1 stage 1 on the declared grid (dev) | E | H1 | dev | done |
| E-017 | 9 Oct | Gap diagnostics (timing, residuals, linearity) | E | H1 | dev | done |
| E-018 | 9 Oct | Stage 2b specificity v2 | E | H1 | dev | done |
| E-019 | 9 Oct | Lookahead audit on real data (G1) | A | all | dev, val | done |
| E-020 | 9 Oct | Validation-window preparation | P | H1 | val | done |
| E-021 | 9 Oct | **H1 stage 1, validation, single run** | **C** | H1 | val | done |
| E-022 | 9 Oct | Locked-test preparation | P | H1 | test | done |
| E-023 | 9 Oct | **H1 stage 1, locked test, single run** | **C** | H1 | test | done |
| E-024 | 9 Oct | B0 first development read | E | H2 | dev | done |
| E-025 | 9 Oct | B0 coverage diagnostic | E | H2 | dev | done |
| E-026 | 9 Oct | Activity-only and size-only baselines | E | H2 | dev | done |
| E-027 | 9 Oct | Pair-feature computation and its independent verification (spec `PAIR_FEATURES_SPEC.md`) | P | H2 | dev | done |
| E-028 | 9 Oct | B1 and B2 development reads (grouped CV on dev, hold-out on validation), group ablation, restricted evaluation | E | H2 | dev, val | running (step 1: dev) |
| E-029 | 9 Oct | B2 group ablation on dev (leave-one-group-out and one-group-only; tests whether OVERLAP is contaminated by swap and bundle) | E | H2 | dev | done |

## Records

### E-001 MELT data layer validation
- **Q:** is the data layer correct enough to build on? **Why:** every later number depends on it; MELT has documented traps (duplicated token, dust prices, transfers distorting PnL).
- **Method:** `scripts/validate_data.py` (19 integrity and alignment checks), `scripts/reproduce_melt_features.py` (MELT's own feature code on sampled tokens), `scripts/verify_pnl.py` (independent PnL recompute from raw JSONL).
- **Result:** 30,833,764 launch-phase and 187,697,213 post-migration rows in Parquet; 19 checks pass, 2 explained warnings, 0 failures; MELT's features reproduced for 282 of 311 sampled tokens; PnL recomputed for 14 tokens with 0 mismatches, SOL conserved for all 45,589 tokens.
- **Meaning:** the data layer is sound; traps documented in `docs/DATA_NOTES.md`. **Verified:** `verify_pnl.py` (rerun 9 Oct). **Files:** `results/data_validation.txt`. **Commit:** 66987a9. **Related:** ledger 4 Oct 14:46.

### E-002 Signal gate
- **Q:** are the four linking signals (funder, transfer, swap, bundle) large, mutually consistent and non-degenerate? **Why:** defines which labels RQ-a can use. **Class:** E (fixed criteria, no hypothesis test).
- **Method:** `scripts/signal_gate.py` on the full data: size, agreement between signals, known-negative rates; point-in-time edge tables (`signals/edges.py`).
- **Result:** funder 5,663,461 pairs, bundle 805,332, swap 741,479, transfer 1,498,846; the gate passes its fixed criteria, but against a fair baseline (co-traders) same-funder pairs are linked by other signals only about 4x as often; about 12% of wallets have any bundle, swap or transfer link.
- **Meaning:** the linkable population is small and bot-heavy; co-trader negatives are the fair test. **Verified:** `verify_edges.py`. **Files:** `results/signal_gate.md`. **Commit:** 6275d29. **Related:** D17.

### E-003 Whale pilot
- **Q:** (premise test for H1) do identical wallets recur before the nine highest-gain wallets? **Why:** cheap check that the premise is not trivially true before designing H1. **Method:** `scripts/whale_case_studies.py` (method fixed before looking; 5 largest gains per wallet with predecessors; 1,000 null draws per event).
- **Result:** no wallet precedes any of them in 3 or more of 5 events; two nominal p < 0.05 do not survive correction; low power. **Meaning:** no evidence of recurrence, uninformative about power. **Files:** `results/whale_case_studies.md`. **Commit:** 6275d29.

### E-004 KOL seed overlap with MELT (gate G-KOL)
- **Q:** are there enough seed wallets with enough activity in MELT to test H1? **Method:** `scripts/kol_import` and `scripts/kol_overlap.py` on four public leaderboard lists (one current page, three archived pages Feb to Mar 2025), pseudonymised.
- **Result:** 175 distinct wallets, 142 in MELT, 80 meet 100+ swaps and 50+ tokens (G-KOL needs 30: met, go recorded D38); anchors at 20+ tokens per window: 71 dev, 84 validation, 50 locked test. **Meaning:** feasible; snapshots post-date dev and validation (limitation X-18). **Files:** `results/kol_overlap.md`; `docs/KOL_SEEDS.md`. **Commit:** c0ce3d2.

### E-005 KOL-anchored test (old H3), dev and validation
- **Q:** do wallets linked to a KOL anchor enter before it more often than matched controls? **Class:** E. **Why:** first probe of H1. **Method:** `scripts/kol_anchored_test.py`, `baselines/kol_stats.py` (excess before-share, permutation within strata, BH, bootstrap); controls matched on tokens decile and entry quintile; dev and validation.
- **Result:** no support; KOL anchors look no different from placebo anchors. **Meaning:** exploratory only; **this test inspected the validation window** (DEVIATIONS X-01). Superseded by the pre-registered design. **Files:** `results/kol_anchored_test.md`. **Commit:** 79ecc4a.

### E-006 Pseudo-pair linkability (same-wallet halves)
- **Q:** is a wallet's behaviour distinctive and stable enough that its later half is identifiable among others? **Why:** a proxy for the behavioural fingerprint underlying RQ-a. **Method:** `scripts/pseudopair_linkability.py`; wallets with 40+ tokens split into halves (time split); behaviour features only; gradient boosting trained on dev, evaluated on validation among 3,000 candidates.
- **Result:** top-1 0.279 (chance 0.0003), top-10 0.601, rising with activity (23% for 40 to 79 tokens, 48% for 200+). **Meaning:** a fingerprint exists; proxy for same-wallet, not cross-wallet linking. **Verified:** `verify_pseudopair_inputs.py`. **Files:** `results/pseudopair_linkability.md`. **Commit:** 1310176.

### E-007 Pseudo-pair transfer (cross-wallet linked pairs)
- **Q:** does the same-wallet model score signal-linked pairs of different wallets above co-trader pairs? **Method:** `scripts/pseudopair_transfer.py`, variants with deny-list and with template filter; validation wallets with 40+ tokens; AUC with component bootstrap.
- **Result:** AUC funder 0.94, transfer 0.79, swap 0.68, bundle 0.66 (activity-only 0.69, 0.53, 0.37, 0.39); with deny-list and template filter 0.92 / 0.80 / 0.78 (funder / transfer / bundle). **Meaning:** behavioural similarity transfers to linked pairs, partly via activity and size (see E-010, E-026); proxy labels; swap collapses after the deny-list (748 pairs to 10) so it is a labelled case (D24). **Verified:** `verify_pseudopair_transfer.py`. **Files:** `results/pseudopair_transfer*.md`. **Commit:** eb00e6e, 4729225, a07cff2.

### E-008 Deny-list v1
- **Q:** which accounts (exchanges, hubs) would otherwise dominate pair evaluations? **Method:** `parse/denylist.py`, `scripts/build_denylist.py`: exchange list plus accounts paired with more than 100 distinct wallets in a window's swap, transfer or bundle edges; per window; (test window built once, E-022).
- **Result:** 518 accounts in validation; removes 30% of validation swap pairs, 20% of transfer, 5% of bundle. **Meaning:** necessary filter; effect on dev and validation was seen before it was frozen (disclosed). **Verified:** `verify_denylist.py`. **Files:** `results/denylist_summary.md`. **Commit:** 4729225. **Related:** D17.

### E-009 Template-bot filter v1 (failed) and v2
- **Q:** can bots running one template be flagged so behaviour-only runs are not just template matching? **Method:** `parse/templates.py`. v1: a fixed radius with at least 10 unlinked near-duplicates. v2: densest 10% by distance to the 10th nearest unlinked neighbour averaged over two half-profiles (K = 10 and 10% fixed in advance).
- **Result:** v1 flagged 95.1% of wallets and was abandoned; v2 flags a sensible minority; the transfer result holds with it (E-007). **Files:** `results/template_filter_summary.md`, `results/template_filter_v2_summary.md`. **Commit:** 8e5cb50, a07cff2. **Meaning:** the filter changes AS0 by less than 0.005 (E-026).

### E-010 Feature ablation
- **Q:** which feature groups carry the behaviour-only signal? **Method:** `scripts/feature_ablation.py`, seven groups, leave-one-out and one-only, design fixed in advance, report-only.
- **Result:** full model funder AUC 0.921, transfer 0.798, bundle 0.783; trade size (SOL per token) carries most (without it transfer AUC falls 0.105 and same-wallet top-1 from 38% to 23%; spend alone: funder 0.88, transfer 0.83, bundle 0.76). **Meaning:** similar spend may just be similar funding amounts (untested); led to the size-only baseline (E-026). **Files:** `results/feature_ablation.md`. **Commit:** 316be7a.

### E-011 Dataset summary, early-entry profile, power check
- **Q/Why:** describe the data and the raw scale of early entry; determine the number of tests a per-candidate analysis would require (decision D1). **Method:** `scripts/dataset_summary.py`, `early_entry_profile.py`, `null_power_check.py`.
- **Result:** 7,023,839 wallets; dev: 71 anchors, 8,405 events, 217,657 candidate wallets before an anchor at least once; 823,953 (anchor, candidate) pairs with at least one event, so BH at q < 0.05 can flag a candidate only if it was before the anchor on at least 24 shared events (r0 = 0.5); the same wallets recur before many anchors (about 4.5 on average). **Meaning:** per-candidate testing is badly underpowered; led to the hierarchical design (D21) and the aggregate placebo comparison. **Files:** `results/dataset_summary.md`, `early_entry_profile.md`, `null_power_check.md`. **Commit:** 47a8349, 1cadf85.

### E-012 Threshold sweep v1 (superseded)
- **Q:** does the choice of cutoffs (minimum events, anchor activity, matching) hide an effect in H1? **Method:** `scripts/threshold_sweep.py` v1 (64 cells), raw recurrer-count log-ratio against the arithmetic mean of placebos. **Result:** KOL anchors showed more recurrers (+0.3 to +0.6) but also more events. **Meaning:** a size effect; **the statistic was biased negative under the null (DEVIATIONS X-04) and its numbers are superseded**. **Commit:** 1f42412. **Related:** D25, D26.

### E-013 Event-matched placebos and stage 2b v1 (superseded)
- **Q:** is the recurrer excess a size effect, and is the recurring group KOL-specific? **Method:** placebos matched on events; first stage 2b (halves design). **Result:** no more recurrers than size-matched placebos; the recurring group as early before placebos as before its own anchor. **Meaning:** first signs of the deficit and of a general early-buyer pool; numbers superseded by E-016 and E-018 (bins and bootstrap rules changed, X-07). **Commit:** 1399b5d. **Related:** D27.

### E-014 Placebo-only diagnostics, parameter selection and calibration
- **Q:** which anchor and recurrer thresholds are well-behaved, is the placebo-versus-placebo null contrast unbiased, and what is the minimum detectable effect? **Why:** to choose parameters without looking at the KOL contrast (procedurally blind, X-09) and to know whether a null could be claimed. **Method:** `scripts/placebo_diagnostics.py` (pool-only recurrence; pseudo-seed null draws); rules written first (D28).
- **Result:** selection e = 15, m = 5; null contrast centred on 0 (within +-0.006), bootstrap false-positive rate 3% to 9%; MDE 1.125 (dev). Two errors found and fixed (X-05, X-06). **Verified:** `verify_placebo_diagnostics.py`. **Files:** `results/placebo_diagnostics.md`. **Commit:** ea3c175, c2d3fdb. **Related:** D28, D29.

### E-015 Placebo-only scaling check
- **Q:** does the recurrer count scale proportionally with events and crowd (the per-slot assumption)? **Method:** `scripts/placebo_scaling.py`, OLS of log(R + 0.5) on log events and log crowd over the pool. **Result:** slopes 1.34 to 1.42 (events) and 0.73 to 0.79 (crowd). **Meaning:** per-slot is not size-proof; basis of Amendment A (D29, X-10). **Files:** `results/placebo_scaling.md`. **Commit:** ff9b47c.

### E-016 H1 stage 1 on the declared grid, development window
- **Q:** (H1, exploratory on dev) do seed anchors have more recurrers than matched placebos at equal size? **Method:** `scripts/threshold_sweep.py` v2.1; 3 e x 3 m x 3 arms x 3 statistics; adjusted statistic primary; seeds recorded.
- **Result:** primary cell -0.181 (-0.251, -0.113); all 18 grid cells deficit (-0.115 to -0.218); raw count -0.010 (-0.125, +0.112); per-slot -0.187. Class deficit, tier none, robust. **Meaning:** no support for H1; fewer recurrers at equal size (about 17%); dev cannot support a confirmatory claim (X-09). **Verified:** `verify_sweep.py`. **Files:** `results/threshold_sweep.md`. **Commit:** 4b822cb, c2d3fdb. **Related:** D28, D29.

### E-017 Gap diagnostics
- **Q:** is the deficit caused by entry timing or by the log-linear form? **Method:** `scripts/gap_diagnostics.py` (diagnose only): entry percentile and age, residual-on-timing regression on the pool, quadratic fit. **Result:** KOL anchors enter at the same percentile (-0.002) and slightly earlier in age (-0.21, interval includes 0); the timing imbalance predicts a gap of -0.001 against -0.181; the quadratic fit gives -0.184. **Meaning:** neither explains it; cause open (trade size and token type untested). **Verified:** `verify_gap_diagnostics.py`. **Files:** `results/gap_diagnostics.md`. **Commit:** 49ac11f. **Related:** D30.

### E-018 Stage 2b specificity v2
- **Q:** is the recurring group KOL-specific? **Method:** `scripts/specificity_2b.py`, halves design, e = 15, m in {4, 5, 6}. **Result:** own minus placebo -0.001 to +0.007 (intervals include 0); own minus other KOLs +0.016 to +0.030 (include 0); Jaccard overlap KOL-KOL 0.13 to 0.14 below KOL-placebo 0.19 to 0.22. **Meaning:** a general early-buyer pool, no KOL-specific group (dev, exploratory). **Verified:** `verify_specificity_2b.py`. **Files:** `results/specificity_2b.md`. **Commit:** 1399b5d, ff9b47c.

### E-019 Lookahead audit on real data (gate G1)
- **Q:** do the point-in-time edge builders change when later data changes? **Method:** `scripts/lookahead_audit_real.py`: clean (rows after the cutoff removed) vs dirty (full data plus injected future rows); a peeking builder as positive control. **Result:** PASS on dev and val (identical edges; the peeking control differs for every signal). **Meaning:** the builders do not leak the future; tables downstream (PnL, RQ-b scripts) are covered by their own checks. **Files:** `results/lookahead_audit_real.md`. **Commit:** 60c7d84.

### E-020 Validation-window preparation
- **Q:** can the validation claim be sized and kept stable before its contrast exists? **Method:** `scripts/placebo_diagnostics.py --window val` under a protocol written first (D32): seed counts, pool-fit stability vs dev (0.15 rule), null contrast and MDE, size balance. No seed recurrence.
- **Result:** 83 seed anchors; fit stable (max change 0.08); MDE 1.154 (grid max 1.171, below Delta); crowd imbalance +0.18; the selection rule would pick e = 10 on validation (reported, not acted on). **Verified:** `verify_placebo_diagnostics.py --window val`. **Files:** `results/validation_prep.md`, `validation_prep_log.csv`. **Commit:** b463631, 02d1fc4. **Related:** D32.

### E-021 H1 stage 1, validation, single confirmatory run
- **Q:** H1 on the validation window (pre-registered; the window had been inspected, X-01). **Method:** `scripts/threshold_sweep.py --window val --go ...` at the commit tagged `validation-protocol` (fe918bf); input checksums recorded; run once.
- **Result:** primary cell **-0.193 (-0.265, -0.125)**, 83 seed anchors, class deficit (not beyond 25%), tier none, robust (18 of 18 cells deficit); excess above 25% ruled out (MDE 1.154); two-sided 25% equivalence not met (smallest supported margin 1.304); per-slot -0.276; raw count -0.029 (-0.148, +0.082); crowd arm -0.177. **Meaning:** H1 not supported; at equal size KOL anchors have fewer recurrers; the cause is open. **Verified:** `verify_sweep.py --window val`. **Files:** `results/validation_run.md`, `validation_run_log.csv`. **Tag:** `validation-protocol`. **Related:** D33, D34, X-01.

### E-022 Locked-test preparation
- **Q:** is the locked test powered, and are the fits stable? **Method:** test-window deny-list built once; `placebo_diagnostics.py --window test` (D35). **Result:** 49 seed anchors (underpowered); MDE 1.325 above Delta (no equivalence statement allowed); pool fit flagged in every grid cell against dev (b_crowd 0.25 to 0.62 vs 0.69 to 0.80). **Verified:** `verify_placebo_diagnostics.py --window test`. **Files:** `results/test_prep.md`, `test_prep_log.csv`, `denylist_summary_test.md`. **Commit:** 45d4000, bac6b30.

### E-023 H1 stage 1, locked test, single confirmatory run
- **Q:** H1 on the locked test (never inspected for H1; underpowered; a regime shift). **Method:** `threshold_sweep.py --window test --go ...` at tag `locked-test-protocol` (0e23556); rule (a) classification (equivalence not allowed).
- **Result:** primary cell **-0.230 (-0.421, -0.056)**, 49 seed anchors, class deficit, tier none, grid-dependent (14 of 18 deficit; the m = 4 cells include 0); pool fit differs from dev in every cell (reported as a finding). **Meaning:** corroborates the sign and class of validation in the only never-inspected window; cannot support equivalence. **Verified:** `verify_sweep.py --window test`. **Files:** `results/locked_test_run.md`, `test_run_log.csv`. **Tag:** `locked-test-protocol`. **Related:** D36, D37, X-03.

### E-024 B0 first development read
- **Q:** (H2, baseline) does early-buyer co-occurrence beyond a permutation null separate signal-linked pairs from hard co-trader negatives? **Why:** B0 is the tier-3 baseline of the spec. **Method:** `scripts/b0_dev_read.py` (definition `EVAL_SPEC.md` 6.1 written first, D39); K = 10, minimum 3 shared tokens; sensitivities K, s_min, floors, template filter.
- **Result:** AUC funder 0.610 (0.564, 0.645), transfer 0.622 (0.515, 0.682), bundle 0.562 (0.524, 0.584), swap 0.586; above the naive count for funder and bundle only; recall at 1% FPR 0.01 to 0.11; coverage 26% to 72% of positives. **Meaning:** weak; see E-025. **Verified:** `verify_b0_dev_read.py`. **Files:** `results/b0_dev_read.md`. **Commit:** f70309a, bbf874e. **Related:** D38, D39, X-14.

### E-025 B0 coverage diagnostic
- **Q:** where does B0's AUC come from? **Method:** `scripts/b0_covered_only.py`. **Result:** the bare indicator "score defined" has AUC 0.57 to 0.65; among covered pairs B0 is at or below chance (funder 0.25, transfer 0.42, bundle 0.46, swap 0.47) while the naive count is 0.52 to 0.70; median shared tokens 1 for funder, bundle, swap. **Meaning:** B0's AUC is a coverage effect; co-entry does not separate linked pairs from co-traders (co-early by construction); not a sample-size problem. **Verified:** `verify_b0_dev_read.py` section 5. **Files:** `results/b0_covered_only.md`. **Commit:** 2213d82. **Related:** X-15.

### E-026 Activity-only and size-only baselines
- **Q:** what does label-free similarity of activity and trade size achieve (the bar for models)? **Method:** `scripts/baselines_dev_read.py` on `eval/pairsets.py` (same pairs as E-024; definitions written first, D41): A0, S0, AS0; paired bootstrap differences. **Result:** AS0 AUC funder 0.909, transfer 0.812, bundle 0.781, swap 0.977 (B0 0.56 to 0.62); AS0 minus B0 +0.19 to +0.39; AS0 minus the better single baseline +0.013 to +0.027 (transfer vs S0 +0.017, interval includes 0); recall at 1% FPR 0.15 to 0.33; stable across floors and the template filter. **Meaning:** linked wallets are alike in activity and order size (one operator, one script); a proxy for common control in a bot-heavy population; the bar for B1 and B2. **Verified:** `verify_baselines_dev_read.py`. **Files:** `results/baselines_dev_read.md`. **Commit:** e1cb92f, c88e6e7. **Related:** D41, D42.

### E-027 Pair-feature computation and verification (done)
- **Class:** P (preparation: no hypothesis test). **Serves:** H2, milestone M7. **Window:** dev (validation features are computed in E-028 at hold-out). **Status:** done 9 Oct.
- **Q:** can the 30 behaviour features and 6 edge features of `docs/PAIR_FEATURES_SPEC.md` be computed for the baseline pair sets, point in time, with the qualifying-token exclusion and the leakage removal per configuration, and do they match an independent recomputation? **Why:** a model result is only as trustworthy as its features; leakage and construction artefacts must be excluded before any model is read.
- **Pre-registered / defined at:** `PAIR_FEATURES_SPEC.md` (this commit; D44). **Method:** `eval/pairfeatures.py` over `eval/pairsets.py`; verify script `scripts/verify_pair_features.py` (sampled pairs recomputed in plain Python; qualifying-token exclusion; leakage matrix; grouped folds).
- **Result:** features P01 to P30 and G01 to G06 computed for 440,000 pair rows (405,737 distinct pairs, 210,563 wallets; floor 5, deny-list, 10:1 hard co-trader negatives, same sets as E-024 to E-026). The qualifying token is excluded for 100% of negatives and for 57.8% (funder), 73.8% (transfer), 76.8% (bundle), 98.9% (swap) of positives; timing features are defined for 33.8/69.8/30.1/19.1% of positives against 10.1/34.7/16.0/4.2% of negatives; P16 is undefined for 25.6% of positives (wallets whose only token was the qualifying token) against 1.9% of negatives. **Meaning:** the co-trade qualification artefact is real and large, so the restricted evaluation of spec section 6.1 is required in E-028, and coverage differences (as in B0) must be checked before any model gain is read. Preparation only: no model, no AUC. **Verified:** `scripts/verify_pair_features.py` recomputes P01 to P30 for 480 sampled pairs from PnL rows and raw trades, the leakage matrix, edge indicators, G05 and G06 and the exclusion rule: 0 mismatches; shown to fail (2 checks) on a corrupted feature table; 5 unit tests with a planted copier pair. Not covered: pairs outside the sample; the PnL and edge tables themselves (their own verify scripts). **Files:** `results/pair_features_dev.md`; logged `artefact_counts` and `nan_share`. **Related:** D44, D45, X-23, X-24, W2-34.

### E-028 B1 and B2 development reads (running)
- **Class:** E. **Serves:** H2, milestone M7. **Window:** dev (grouped CV) and val (hold-out). **Status:** running 9 Oct. Step 1 (dev, out-of-fold, no validation): `scripts/model_dev_read.py`, 3 wallet-disjoint folds (Amendment 2, X-25), 16-configuration grid, best 3 by mean AUPRC, B1, per-cell comparison with the best of A0/S0/AS0 in the full and restricted evaluations. Step 2 (validation hold-out choice, ablation, wallet-disjoint/floor robustness) opens after step 1 is reviewed.
- **Q:** does a gradient-boosting model on the pair features beat the best label-free baseline (AS0) per signal and configuration (A, B, C), in the full and the co-trading-restricted evaluation, and which feature groups carry the gain? **Why:** to learn, before the confirmatory protocol, whether the pipeline works, how large the gain is, and whether construction artefacts bite; outcomes and their meaning are in spec section 9.
- **Pre-registered / defined at:** `PAIR_FEATURES_SPEC.md` sections 7 to 9 (exploratory: no p-values). **Method:** `scripts/pair_features_dev_read.py` (to be written); declared grid of 16 hyperparameter configurations, grouped CV, validation chooses among the best 3; group ablation; restricted evaluation; wallet-disjoint robustness.
- **Result (step 1, dev, out of fold, 3 wallet-disjoint folds, evaluated ratio about 3:1; optimistic by the grid selection):** B2 exceeds the best of A0/S0/AS0 (always AS0) in all 12 cell-by-signal rows, in the full and the restricted evaluation, with paired 95% intervals above 0. AUPRC difference, full: funder +0.165 [0.130, 0.211], transfer +0.204 [0.103, 0.343], bundle +0.207 [0.170, 0.271], swap case +0.120; AUC 0.966, 0.959, 0.871, 0.999 against AS0 0.908, 0.806, 0.778, 0.978 (configuration C, behaviour only). Restricted evaluation (co-trading positives): +0.146, +0.127 [0.012, 0.276], +0.209, +0.120, so the gain is not the co-trade artefact. Configurations A and B add little over C (their edge features are inflated by the sampler, X-26). B1 (graph heuristic) AUPRC 0.22 to 0.74, far below AS0 on funder, transfer, bundle. **Meaning:** behaviour beyond activity and size separates signal-linked pairs from co-traders in this proxy population, but **the swap and bundle results (AUC 0.999 and 0.871 with timing features removed) are suspect**: a shared swap row or bundle makes shared tokens near-certain, so the OVERLAP group (P13 to P16), which the leakage matrix lists as clean, may be contaminated by swap and bundle; the group ablation (next) must test this before any gain is read as behavioural. Proxy labels (bot-heavy population); nothing here is confirmatory. **Verified:** `scripts/verify_model_dev_read.py` (folds disjoint, leakage matrix, 24 logged cells recomputed with sklearn, grid log; 0 mismatches; fails on corrupted scores and folds). **Files:** `results/model_dev_read.md`. **Related:** D44, D46, E-024 to E-027, E-029, X-25, X-26. The suspicion about OVERLAP raised here was tested in E-029 and did not hold; swap is contaminated in every behaviour group (X-27).

### E-029 B2 group ablation (done)
- **Class:** E (exploratory, no p-values). **Serves:** H2, milestone M7; spec section 8.1 and the leakage matrix (section 5). **Window:** dev only. **Status:** done 9 Oct.
- **Q:** which feature groups carry B2's gain, and does a group that the leakage matrix lists as clean for swap and bundle (OVERLAP: P13 to P16) carry the swap and bundle gain? **Why:** E-028 step 1 gave AUC 0.999 for swap and 0.871 for bundle in configuration C with TIMING, LEADLAG, SLOT and EARLY removed; a shared swap row or bundle makes shared tokens near-certain, so OVERLAP may be contaminated by construction. **What each outcome means:** if one-group-only OVERLAP reproduces most of the swap or bundle score and leaving it out collapses the score towards AS0, the matrix must be amended (new deviation; OVERLAP contaminated by swap and bundle; swap and bundle C re-run without it) and those gains are leakage by construction; if the gain is spread over ACT, SIZE, STYLE and TOD it is behavioural; funder and transfer are the label-free test of the same groups.
- **Pre-registered / defined at:** `PAIR_FEATURES_SPEC.md` section 8.1. **Method:** `scripts/ablation_dev_read.py`: the same ten cells and folds as E-028, the best hyperparameters of each cell from E-028, for each group present in the cell: leave-one-group-out and one-group-only (groups ACT, SIZE, STYLE, OVERLAP, TIMING, LEADLAG, SLOT, EARLY, TOD, EDGE); out-of-fold AUPRC and AUC (full and restricted) per evaluated signal; every fit logged.
- **Result:** OVERLAP is NOT the carrier: without OVERLAP the swap AUC is 0.998 (all 0.999) and the bundle AUC 0.855 (all 0.871). **Bundle:** SIZE carries the gain (only SIZE 0.855; without SIZE 0.783, level with AS0 0.778); funder positives show the same near-identical-script profile (same IQR of spend 33.5% funder, 30.8% bundle vs 0.7 to 0.8% of negatives), so this is not shown to be construction. **Swap:** every group alone gives AUC at least 0.985 and 96.4% of swap positives have a near-identical hour-of-day profile (negatives 1.5%; funder 46.5%, bundle 42.0%, transfer 35.1%): swap positives share one transaction, so ACT, SIZE, STYLE and TOD are contaminated by swap by construction (X-27). **Funder and transfer** (labels with no shared-trade construction): the gain is spread over groups, redundant (leave-one-out costs at most 0.03 AUC; one-group-only SIZE 0.933 and 0.910, OVERLAP 0.918 and 0.891, TOD 0.895 and 0.779, ACT 0.895 and 0.893); TIMING, LEADLAG, SLOT and EARLY alone are weak (0.38 to 0.71). **Meaning:** for the labels without construction links B2's gain over AS0 is plausibly behavioural but it is an association with strongly self-similar (script-like) wallet pairs, in a bot-heavy proxy population. **Verified:** `scripts/verify_ablation_dev_read.py` (356 logged fits recomputed with sklearn, all variants score the same pairs, `all` reproduces E-028 exactly; fails on corrupted scores). Not covered: which columns each variant used. **Files:** `results/ablation_dev_read.md`, `results/ablation_mechanism.md` (counts, `scripts/ablation_mechanism_check.py`). **Related:** E-028, D47, X-27.

## Template for new records
Copy this block, assign the next ID, set status `proposed` before running, and complete every field on the day it finishes.
```
### E-0nn <title>
- **Class:** C / E / A / P / D.  **Serves:** H# or milestone M#.  **Window:** dev / val / test.  **Status:** proposed | running | done | superseded.
- **Q:** the question and the hypothesis it serves.  **Why:** why this test, what each outcome would mean.
- **Pre-registered / defined at:** commit or tag (confirmatory) or "exploratory".
- **Method:** script and version, data, parameters, seeds, guards, log file.
- **Result:** numbers with intervals (copied from the results file).  **Meaning:** interpretation, limits, what it does NOT show.
- **Verified:** independent script and what it does not cover.  **Files:** results file(s).  **Commit/tag:** where it was run.
- **Related:** decisions (D-nn), deviations (X-nn), tasks (W-nn), ledger entry.  **Reviewed by:** name and date, or pending.
```
