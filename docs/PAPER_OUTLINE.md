# Paper outline and claim-to-evidence map

The paper is written from the record, not from memory. Every claim below names the experiment-register entries that support it, the strength of the evidence (confirmatory, exploratory, audit), and the caveat that must travel with it. A claim without an entry here, or whose entries are not finished, does not go in the paper. Written 9 Oct 2026 (D43); updated at milestone close-out (D60), not mid-milestone. Venue not chosen (task for Walker); structure follows the usual empirical security/privacy paper (introduction, background, threat model and data, methods, pre-registration, results, discussion, limitations, ethics and availability).

## Structure and sources
| Section | Content | Source documents |
|---|---|---|
| Abstract | one paragraph: question, design, headline findings with numbers, limits | written last, from the claim table |
| 1 Introduction | pseudonymity on public ledgers; why behaviour-based clustering matters; the two questions (H1, H2); contributions | `RESEARCH_PLAN.md` 1 to 3; `PRIOR_WORK.md` |
| 2 Background and related work | wallet clustering, copy-trading and insider-ring claims, address-linking heuristics, hard negatives and evaluation pitfalls | `PRIOR_WORK.md`, `ONLINE_RESOURCES.md` (to be turned into a reference list) |
| 3 Threat model and data | adversary (laptop, public data); MELT; windows; KOL seeds and their dating; population filters | `RESEARCH_PLAN.md` 2, 4; `DATA_SOURCES.md`; `DATA_NOTES.md` |
| 4 Methods | H1 design (anchors, placebos, size-adjusted statistic, calibration, equivalence); RQ-a design (labels, hard negatives, baselines, held-out configurations) | `METHODS_AND_STATISTICS.md` |
| 5 Pre-registration and record-keeping | what was frozen when (tags), the single-run protocols, the deviation log, the exposure of each window | `PREREGISTRATION.md`, `DEVIATIONS.md`, `RESEARCH_PLAN.md` 6 |
| 6 Results: H1 | primary cell by window, grid, equivalence curve, secondaries, calibration, diagnostics | E-014 to E-023 |
| 7 Results: RQ-a | baselines (naive, B0, A0, S0, AS0), B1, B2 per tier and configuration, ablation, filters, construction artefacts | E-006 to E-010, E-024 to E-036, M7, M8; wording in `RQA_WORDING.md` |
| 8 Results: RQ-c | simulation of evasion practices | M9 |
| 9 Discussion | what behaviour reveals and what it does not; privacy implications; the unexplained deficit; the strong activity-and-size baseline | claim table |
| 10 Limitations | exposure table, proxy labels, survivorship in the KOL seeds, one source and period, underpowered test window, optimistic intervals | `RESEARCH_PLAN.md` 6; `DEVIATIONS.md` |
| 11 Ethics, dual use, availability | no identification of persons, pseudonymised seeds, no lookup tool, code and aggregates released, data licence | `RESEARCH_PLAN.md` 8, 9 |
| 12 Conclusion | | |
| Appendices | full grids; equivalence tables; deviations log; experiment register (as supplementary material); provenance | `results/`, `DEVIATIONS.md`, `EXPERIMENT_REGISTER.md`, `results/provenance.md` |

## Claim-to-evidence map (status 20 Oct)
| # | Claim | Evidence (register) | Class | Caveat that must be stated |
|---|---|---|---|---|
| C1 | The data layer is internally consistent and the point-in-time builders do not leak the future | E-001, E-019 | audit | edge builders only; downstream tables have their own checks |
| C2 | Signal-linked pairs (funder, transfer, bundle, swap) exist in the tens of thousands per window and form a small, bot-heavy linkable population (about 12% of wallets) | E-002, E-007 | exploratory | labels are a proxy for common control |
| C3 | **H1:** seed (KOL) anchors do not have more recurrers (wallets entering before them on at least 5 events) than size-matched placebos; at equal size they have fewer: dev -0.181, validation -0.193 (-0.265, -0.125), locked test -0.230 (-0.421, -0.056) | E-016 (exploratory), E-021, E-023 (pre-registered single runs) | confirmatory (validation, test) | the validation window had been inspected by exploratory tests (X-01); the locked test is the only never-inspected window and is underpowered (49 anchors, MDE 1.325); grid-dependent on the test; hindsight-selected seeds (X-18) |
| C4 | An excess of recurrers above 25% is ruled out for the validation window; equivalence within 25% is not met | E-020, E-021 | confirmatory | MDE 1.154 on validation; not allowed on the test window |
| C5 | The recurring early wallets form a general early-buyer pool, not a KOL-specific group | E-018, E-013 | exploratory (dev) | not run on confirmatory windows (conditional design) |
| C6 | The deficit is not explained by entry timing or by the log-linear form; its cause is open | E-017 | exploratory | trade size and token type not examined |
| C7 | The placebo-fitted size-adjusted statistic is unbiased under a placebo-versus-placebo null (false-positive rate 2% to 10%) and a raw or per-slot comparison is size-confounded | E-014, E-015 | calibration | log-linear model; anchors share tokens |
| C8 | Label-free similarity of activity and trade size separates signal-linked pairs from hard co-trader negatives (combined AUC 0.78 to 0.98 on dev) | E-026, E-007, E-010 | exploratory (dev) | proxy labels; bot-heavy population; negatives stratified on the less active wallet's activity only; on the locked test the best label-free baseline is AS0 in every full evaluation (E-034), and C20 compares B2 with it |
| C9 | Early-buyer co-occurrence beyond a permutation null (B0) adds no linkage evidence against co-trader negatives: its AUC is a coverage effect | E-024, E-025 | exploratory (dev) | negatives are co-early by construction |
| C10 | A gradient-boosting model on behavioural pair features (B2) separates signal-linked pairs from hard co-trader negatives better than the best label-free baseline (activity and size similarity): configuration C validation AUC 0.965 funder, 0.966 transfer, 0.962 bundle against 0.884, 0.739, 0.873; AUPRC difference +0.31 to +0.41 at 10:1; the gain holds in the co-trading-restricted evaluation and for wallet-disjoint pairs; dev out of fold agrees | E-027, E-028 (steps 1 and 2b) | exploratory (dev out of fold; validation hold-out tuned on, X-28) | proxy labels in a bot-heavy population; hard negatives stratified on the less active wallet's activity only; dev read optimistic by grid selection; model fitting verified by determinism only; confirmation needs the locked test (M8, not run) |
| C11 | What carries B2's gain: for funder and transfer it is spread over redundant groups (trade size, token overlap, time of day, activity; leave-one-group-out costs at most 0.03 AUC); for bundle trade size carries it; timing, lead-lag, same-slot and early-entry features alone are weak | E-029 | exploratory (dev) | correlated groups; ablation on fixed hyperparameters; bundle SIZE finding not tested on validation |
| C12 | The RQ-a evaluation has construction artefacts that inflate some cells: co-trade qualification (controlled), edge features inflated by negatives that are unlinked under every signal (configurations A and B), swap positives separable by every behaviour group because they share one transaction (swap never a headline), dev folds dropping two thirds of negatives | E-027, E-028, E-029, X-25 to X-27 | methodological / audit | the artefacts were found by the authors after designing the evaluation; documented before any gain was interpreted |
| C13 | B1 (a graph heuristic using only edges of other signals) is far below the label-free baseline for funder, transfer and bundle | E-028 | exploratory | edge features are inflated in B1's favour (X-26), so its weakness is not an artefact of the sampler |
| C17 | B2's gain over the best label-free baseline does not depend on the activity floor (1, 3, 5, 10) or the template filter: AUPRC difference +0.27 to +0.55 in every variant, every interval above 0 (rule written before the run: STABLE) | E-030 | exploratory (validation hold-out, tuned on, X-28) | fixed primary configuration; one heuristic template filter of unknown recall; other population definitions not tested |
| C18 | The B2 score and its separation of positives from co-trader negatives do not depend on the 30-second bucket offset used to sample negatives, including offsets never used in training (AUC differences 0.001 or less; KS 0.003 to 0.008) | E-031 | exploratory (validation) | one negative construction (same token, same bucket); other negative designs not tested |
| C19 | B2 measures same-script similarity: its highest-scoring negatives are near-twins of linked pairs (activity ratio about 0.1, hour-of-day cosine above 0.999 in 27 to 89%) and its lowest-scoring positives are asymmetric or uncovered pairs (activity ratio 1.3 to 2.4, few shared tokens) | E-032 | exploratory (validation, group-level statistics) | 100 pairs per group per cell; a limit of the proxy labels as much as of the model |
| C20 | **H2, confirmatory (E-034, D57; locked test, run once 20 Oct at tag `rqa-locked-test-protocol`):** the pre-registered family of nine cells gives support for **transfer only**: configuration C AUPRC +0.604 over the best label-free baseline (full interval +0.228 to +0.627; restricted +0.569, +0.024 to +0.625), Holm-adjusted p 0.021. Funder (+0.278, adjusted p 0.322) and bundle (+0.168, adjusted p 0.275) are NOT supported: the restricted evaluation's interval includes 0 and the rule takes the larger of the two p-values. 4 of 9 cells pass (transfer A, B, C; bundle A). Swap is a labelled case only. | E-034; `results/rqa_locked_test_run.md` | confirmatory (single run) | proxy labels in a bot-heavy population; one window with a regime shift at its end; configurations A and B carry the X-26 inflation, so only configuration C counts for the verdict; the model code and the run scripts have not been read by Ninad (X-21); report funder and bundle as not supported, never as a near miss |
| C21 | **Locked-test robustness (E-036, D58; exploratory, after the confirmatory result):** transfer's gain is stable across the eight floor and template variants (+0.541 to +0.655) and across the negative-sampler offset (offset-free in every cell, unseen offsets 7 s and 22 s included); funder (+0.162 to +0.565) and bundle (+0.112 to +0.348) are positive in every variant but fragile by the E-030 rule (an interval includes 0 in some variant, and the size moves by more than a factor of two); the failure pattern repeats validation; funder and bundle gains are smaller on the test than on validation (+0.278 vs +0.334; +0.168 vs +0.306) and transfer's is larger (+0.604 vs +0.406) | E-036; `results/rqa_test_secondary.md` | exploratory | cannot change a class of E-034; a limit on the funder and bundle non-support, never a rescue of it; variant intervals use 500 repetitions (X-33) |
| C14 | Effect sizes of evasion practices under behaviour-only linking | M9 (not yet) | pending | simulation |
| C15 (method) | Pre-registered, single-run, guarded confirmatory protocols with a placebo-fitted adjustment and a calibrated minimum detectable effect make a null result interpretable | E-014 to E-023, `DEVIATIONS.md` | methodological | the process had flaws that are disclosed (X-01 to X-11) |
| C16 (method) | A written-first specification with a leakage matrix, independent verify scripts shown to fail on corrupted input, and a deviation log let the authors find and disclose feature and evaluation artefacts before reading gains | E-027 to E-029, `PAIR_FEATURES_SPEC.md`, X-23 to X-28 | methodological | the verify scripts check scores and features, not the model fitting |

## Planned figures and tables
| Item | Content | Source |
|---|---|---|
| Fig 1 | Pipeline and windows timeline with what was looked at when (exposure) | `RESEARCH_PLAN.md` 6 |
| Fig 2 | H1 primary cell by window with intervals and the minimum detectable effect, side by side | `validation_run.md`, `locked_test_run.md`, `threshold_sweep.md` |
| Fig 3 | Equivalence sensitivity curve for validation and the test | `validation_run.md`, `locked_test_run.md` |
| Fig 4 | Grid (e x m x arm) of the adjusted statistic, one panel per window | same |
| Fig 5 | Null contrast calibration (mean, SE, false-positive rate) | `placebo_diagnostics.md`, `validation_prep.md`, `test_prep.md` |
| Fig 6 | Baselines: AUC and recall at 1% FPR per signal for naive, B0, A0, S0, AS0 (and B1, B2) | `baselines_dev_read.md`, `b0_dev_read.md`, `model_dev_read.md`, `model_val_read.md` |
| Fig 7 | B2 group ablation per cell (one-group-only and leave-one-group-out AUC) | `ablation_dev_read.md`, `ablation_mechanism.md` |
| Table 5 | B2 minus best baseline per cell: full, restricted, wallet-disjoint, with intervals, development, validation and locked test side by side | `model_val_read.md`, `model_dev_read.md`, `rqa_locked_test_run.md`, `rqa_test_secondary.md` |
| Table 6 | The confirmatory family of nine cells: difference, interval, larger-of-two p, Holm-adjusted p, class | `rqa_locked_test_run.md` |
| Fig 8 | Locked-test sensitivity: B2 minus best baseline across the eight floor and template variants, per signal (configuration C) | `rqa_test_secondary.md` |
| Table 1 | Dataset and population counts | `dataset_summary.md` |
| Table 2 | Window exposure | `RESEARCH_PLAN.md` 6 |
| Table 3 | Deviations (summary) | `DEVIATIONS.md` |
| Table 4 | Hypotheses, tests, decision rules, outcomes | `RESEARCH_PLAN.md` 3 |

## Reporting checklist (must be true before submission)
- [ ] Hypotheses, parameters and decision rules existed before each confirmatory run (tags cited with commit hashes).
- [ ] Every window's exposure is stated; no claim of blindness that the record contradicts.
- [ ] Every analysis that was run is reported or listed (the register is supplementary material); the number of exploratory tests is stated.
- [ ] Effect sizes with intervals; minimum detectable effects with every null; equivalence margin justified or stated as conventional.
- [ ] Deviations and corrected errors are listed (including those found by the authors late).
- [ ] Software versions, seeds, data checksums and the clean-checkout regeneration are documented (`results/provenance.md`, milestone M10).
- [ ] Ethics: no individuals identified; seed handling; human-subjects determination; terms of use; dual-use discussion; AI-assistance disclosure (`docs/CONTRIBUTIONS.md`).
- [ ] Contributions statement (CRediT) and hours consistent with the record.
- [ ] A second reader has checked each number against its register entry.
