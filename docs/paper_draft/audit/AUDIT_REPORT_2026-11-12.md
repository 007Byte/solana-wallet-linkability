# Independent audit of the paper draft (revision 183), 12 Nov 2026

Auditor: fresh Claude session, read-only. Source of the paper text: `paper_draft_rev183.txt` and the six embedded figure images in `paper_draft_rev183.docx` (the live Claude Doc was reachable only for metadata, not re-read in full, so revisions after 183 were not checked). Repository: `C:\Users\yturb\Documents\Solana-Blockchain`. No wallet address or KOL name is quoted here.

## 1. Verdict and counts

Every headline number, interval, count and table cell I traced agrees with the results files. I found no wrong number in the Abstract, Introduction, Tables 1, 4, 5, 6, 6.1b, 6b, 8.1 or Figures 2, 3, 4 (calibration), the grid figure, 7 and 8. The problems found are (a) three stale items caused by material that appeared after revision 183 (the deviation log now has 54 entries, X-54), (b) one wording that conflicts with the later record (direction of the early-stopping effect), (c) one omission that makes the E-036 robustness statement for transfer look stronger than the confirmatory rule would support, and (d) minor wording and figure details. No sentence was found that presents an exploratory, validation-exposed or simulation result as confirmatory, generalizes H3 beyond transfer-linked pairs, claims equivalence on the locked test, or implies owner identification.

Counts (the ledger in the appendix groups related numbers, so these are counts of grouped items, not of single digits; roughly 600 individual numbers were compared): items checked 71 ledger groups; verified 64 (of which 6 carry a minor note); contradicted by a source 0; stale or conflicting with a later record 4 (L07, L24, L26, L70); misleading by omission 1 (L56); could not verify 1 group (L71, external references) plus the items listed in section 5.

Verifiers and tests: all that finished passed; the E-034 verifier was still running (section 4).

## 2. Problems, most serious first

| # | Severity | Section | Exact quote | What the source says | Proposed wording | Other places |
|---|---|---|---|---|---|---|
| 1 | stale | 1 (Contributions), 5, Appendix A | "a deviation log of 53 entries"; "The deviation log has 53 entries (X-01 to X-53). By our count they are 22 protocol changes ..."; "the next entry is X-54"; Appendix list "Protocol changes (P, 22)" | `docs/DEVIATIONS.md` line 63 now holds X-54 (12 Nov, type P: B2 early stopping differs from the frozen specification). Parsing the table gives 54 entries: E 7, L 12, P 23 (X-54 added), R 1, S 11. | "54 entries (X-01 to X-54) ... 23 protocol changes"; Appendix A: add X-54 to the P list, "the next entry is X-55". | Intro contributions bullet, Section 5 deviation paragraph, Appendix A heading text and P list |
| 2 | misleading (conflicts with later record) | 4.2 and 10 (Ninad question 2) | "a possible small optimism in B2 that leaves the outer folds and the locked test unaffected" | `docs/DEVIATIONS.md` X-54 and `docs/X21_SECOND_READING.md` line 139: the stopping split only chooses the number of boosting rounds; "A leaky stopping split would tend to stop later, not earlier, so it should lower held-out scores rather than raise B2's advantage, but this was not measured"; the record says the paper should state that the direction is unmeasured. The "small optimism" wording is Ninad's original question (X21 line 108-113), later superseded. | "B2's early stopping uses a random 10% of training rows, not a wallet-disjoint split, which differs from the frozen specification (X-54). It only sets the number of boosting rounds; the direction of any effect is not measured, and a leaky split would if anything stop later and lower held-out scores." Cite X-54. | Section 4.2 (B2 paragraph) and Section 10 (second-author reading, question 2). Note: the other process answering X-21 may change this; check the final wording against X-54. |
| 3 | misleading by omission | 7.4 and Figure 8 | "transfer's difference ranges from +0.541 to +0.655 and the rule gives STABLE (smallest lower bound +0.048)"; Figure 8 title "Transfer holds in every variant" | `results/rqa_test_secondary.md` (restricted evaluation, configuration C, transfer row): lower bounds are -0.007 (floor 3) and -0.004 (floor 10, template filter on), +0.007 (floor 3 with filter), +0.009 (floor 5 with filter), +0.024-0.030 at the primary. The confirmatory pass rule uses the larger of the full and restricted p, so under that rule transfer would not pass in 2 of 8 variants. The E-030 STABLE rule uses the full evaluation only. | Add: "STABLE refers to the full evaluation; the co-trading-restricted interval includes 0 in 2 of the 8 variants (floor 3, and floor 10 with the template filter), so transfer support is also thin on the restricted evaluation." Change the figure title to "Transfer is positive in every variant (full evaluation)". | 7.3 already says the interval is wide and skewed; Section 9 and the Abstract do not repeat STABLE, so no further change |
| 4 | overclaim (minor) | Appendix A, E-001 | "parsed data reproduce the dataset's own features" | `docs/DATA_NOTES.md` lines 62-70 and E-001 register: MELT's feature code reproduced exactly for 282 of 311 sampled tokens; the 29 mismatches are all top-N holder PnL features (probably tie ordering), not used by the paper. | "parsed data reproduce the dataset's own features for 282 of 311 sampled tokens (the 29 mismatches are in top-N holder PnL features the paper does not use)". | `docs/paper_evidence_table.csv` has the same phrase |
| 5 | minor (chart) | 7.5, Figure 7 | Title/text: "weak (0.38 to 0.71)" | Figure 7 axis starts near 0.55, so the transfer "EARLY alone" point (0.375, `ablation_dev_read.md`) is not drawn; the other rows match the table cell by cell. | Extend the axis to 0.35 or add a note "transfer EARLY alone is 0.375, off the axis". | none |
| 6 | minor (figures) | 6.3 and figure list | Figure order in the document is 2, 3, 5, 4, 8, 7. Figure 5 legend says validation null contrast "within 0.005"; the text says "+-0.006 on development and validation". | `validation_prep.md`: largest absolute mean null contrast on the declared grid is 0.0055 (development 0.0054, test 0.0110). | Number figures in order of appearance, or reorder; use 0.006 in the legend (or 0.0055). Figure 4 caption cites "equivalence sensitivity tables" but plots the cell estimates; cite the cell tables. | Appendix A cites "Fig 5" for E-014 |
| 7 | minor (rounding/label) | 3 and 8.2 | "development (580 accounts) removes 35%, 15% and 8%"; Table 8.1 "control AUPRC 0.826" for all rows | `denylist_summary.md`: development swap share 35.5%; `rqc_simulation.md` section 1: fresh-wallet control AUPRC is 0.824 (kept pairs), the other three 0.826. | "35.5%" or "36%"; add "(0.824 for the fresh-wallet row, which scores only the pairs that remain)". | none |
| 8 | under-weighted (minor) | 4.3, 8.4 | rotation described only by the mean-over-addresses primary | `rqc_simulation.md` section 6: scored by the maximum over the evader's addresses (observer's best case) the transfer drop is -0.074 [-0.159, -0.032], funder -0.002, bundle -0.012 [-0.018, -0.005], so an observer who takes the best address loses nothing. Declared as "biased upward by construction, not a finding". | One sentence in 8.2 or 8.5 giving these three values, labeled as the observer's best case, would stop readers from reading bundle rotation (+0.028) as a general weakness. | Abstract and Sections 8.5, 9, 11 state the bundle rotation drop without this context |

Items I checked specifically against the known-open list and did not re-report: the `[TODO]` and `[CHECK]` markers, the 45,609 vs 45,589 token gap, Ninad's three questions (read only; the other process owns them), Figures 1 and 6 not built, the E-037 group-size flag.

## 3. Verified groups (summary; the full ledger is in the appendix)

All of the following were opened in the named file and agree with the paper.

- Abstract and Table 4/Table 6/Table 6b: all nine cells, full, restricted and wallet-disjoint, Holm p, token-cluster bootstrap, recall at 1% and 5% FPR (`results/rqa_locked_test_run.md` lines 9-86). Count of Holm passes (four of nine) recomputed.
- Table 5 development (`model_dev_read.md`), validation (`model_val_read.md`), test; AUC pairs; AS0 AUPRC 0.688 / 0.420 / 0.256; configuration spread at most 0.010.
- H1: Table 6.1 and 6.1b every cell (`threshold_sweep.md`, `validation_run.md`, `locked_test_run.md`), size balance +0.422, +0.429, +0.270 and crowd +0.120, +0.259, +0.134, percent conversions (17%, 18%, 21%), 18 of 18 / 14 of 18 with the four test cells that include 0 all at m = 4 (recomputed from the table), rho_min ranges (1.151 to 1.558 validation, 1.289 to 2.297 test, 1.285 and 1.200 to 1.214 development), pool-fit slopes and the test instability (b_crowd 0.25 to 0.62 vs 0.72 to 0.80).
- Calibration: null means (within 0.0054 development, 0.0055 validation, 0.0110 test), false-positive range 3% to 9% development and 3% to 10% overall with 9%, 9%, 4% at the primary cell, MDE 1.125 / 1.154 / 1.325 (`placebo_diagnostics.md`, `validation_prep.md`, `test_prep.md`); slopes 1.34 to 1.42 and 0.73 to 0.79 (`placebo_scaling.md`).
- Diagnostics: E-017 (`gap_diagnostics.md`), E-018 (`specificity_2b.md`), E-037, E-038, E-039, E-040 and E-041 numbers (`followup_results/`).
- Data section and Table 1: dataset counts, window tokens and wallet counts, seed counts, deny-list and template-filter counts and shares, positives per window, signal-gate counts, lifts 1,520 to 7,172, 15.6% / 0.010% / 0.001% / 3.75%, 12.3%, validation script 19 PASS / 2 WARN / 0 FAIL, duplicate counts, 4,383 of 22,668,222, 6,000 sampled records (3,000 per source), tags and commit hashes (`git tag`), log row counts 1,921 / 102 / 118 / 102 / 118, software versions (`provenance.md`).
- RQ-a secondary: baselines (E-024 to E-026), B0 coverage, B1 ranges, floor and template sensitivity (E-030), offset checks (E-031, E-036, KS 0.003 to 0.008 includes the swap row), failure analysis (E-032 and the locked-test version in E-036), ablation (E-029) and its near-identical-script shares, pseudo-pair linkability and transfer (E-006, E-007), construction-artifact percentages (E-027 development and validation).
- RQ-c: Table 8.1, dose grids, symmetric sensitivity, funder and bundle rows, pairs dropped (1,345 / 4,434 / 3,947, i.e. 13%, 44%, 39%), undefined-feature range 37% to 83% (`rqc_simulation.md`); E-043 numbers (22.6% / 73.2% subsets, group attributions, median change +1); E-044 numbers (5+ addresses 11.2%, -0.0210; fresh wallet no increase; 200 resamples).
- Figures: Figure 2 points and intervals; Figure 3 title range 1.15 to 2.30 and 27 cells per window; Figure 5 (false-positive rates, all 27 points checked); grid figure (18 of 18, 18 of 18, 14 of 18, hollow cells identified); Figure 8 (2, 0, 1 of 8 variants include 0, matching the lower bounds); Figure 7 values for funder, transfer, bundle.
- Appendix A: all 44 entries exist; classes equal the `paper_evidence_table.csv` classes; "Reported in" sections point to text that cites each ID. Deviation type counts (E 7, L 12, R 1, S 11, P 22 excluding X-54) equal the log apart from item 1.
- Scope and evidence class: Abstract, Introduction, 4, 6.2, 7.3, 8, 9, 10, 11, 12 keep transfer-only H2, exploratory H3, descriptive funder and bundle rows, no equivalence claim for the test, and the proxy-label wording; no owner-identification or owner-recovery language found (the 7.3 recall percentages are explicitly labeled ranking measures on proxy labels).

## 4. Verifiers and tests run (all read-only, `.venv\Scripts\python.exe`)

| Command | Result |
|---|---|
| `scripts/verify_sweep.py --window dev` | exit 0, ALL CHECKS PASSED (9 PASS) |
| `scripts/verify_sweep.py --window val` | exit 0, ALL CHECKS PASSED (10 PASS) |
| `scripts/verify_sweep.py --window test` | exit 0, ALL CHECKS PASSED (10 PASS) |
| `scripts/verify_rqa_test_secondary.py` | exit 0, ALL CHECKS PASSED |
| `scripts/verify_rqc_simulation.py` | exit 0, ALL CHECKS PASSED |
| `scripts/verify_rqc_delay_diagnosis.py` | exit 0, ALL CHECKS PASSED |
| `scripts/verify_rqc_artefact_check.py` | exit 0, ALL CHECKS PASSED |
| `pytest tests -q` | exit 0, 96 passed in 98.7 s |
| `scripts/verify_rqa_locked_test_run.py --window test` | still running when the report was written (3 PASS lines so far: frozen grid choice, pair set of 306,449 pairs, no NaN scores; no FAIL; the slow bootstrap re-implementation had not finished). Not counted as passed. `docs/EXPERIMENT_REGISTER.md` line 212 records an earlier ALL CHECKS PASSED, and the 12 Nov sweep report records a pass, but I did not see it finish in this session. |

## 5. Could not check

- The live Claude Doc after revision 183 (only metadata read); changes made after the export are not covered.
- External references (Section 2 and References): I did not fetch the cited papers; titles, venues and the "abstract-level only" caveats are the authors' own and remain as they state. The Ding et al. venue (taken from the URL) and the Li et al. venue are unconfirmed in the paper itself.
- The claim that the RQ-a and RQ-c scripts refuse to run without a clean tree and tagged HEAD (and that the H1 script checks the go string only): I did not read the guard code; test files for the guards exist and pytest passes.
- Section 5 verifier descriptions (480 pairs, 36 and 33 rows, 720 evaders) were matched to register text and verifier logs where available (720 evaders and the E-034 row counts confirmed); the 480-pair count was matched only to the register.
- Replay reproductions (E-034, E-036 identical text) were confirmed from the register entries, not re-run (the replays take about 45 minutes and write outputs).
- Items that rest on `private/` or `data/` content (seed overlap beyond the aggregate counts) were deliberately not opened.
- Ninad's three questions (P09 pool, early-stopping, qualifying-token rule): left to the other process; item 2 above only records the conflict with the later X-54 wording.
- I could not recompute bootstrap intervals; only point estimates, differences, ranges, counts and Holm classes were recomputed. Verifiers cover the rest.

## Appendix: claim ledger (grouped)

Status key: V verified against the cited file; S stale; M misleading by omission; m minor; U could not verify. Sources are under `results/` unless stated.

| ID | Section | Claim (abbreviated) | Source | Status |
|---|---|---|---|---|
| L01 | Abstract | AUPRC +0.604, Holm 0.021, transfer only | rqa_locked_test_run.md:10 | V |
| L02 | Abstract | funder/bundle not supported | rqa_locked_test_run.md:9,11 | V |
| L03 | Abstract | validation -0.193 (-0.265, -0.125); test -0.230 (-0.421, -0.056) | validation_run.md, locked_test_run.md | V |
| L04 | Abstract | raw flat on events match; token-count match excess dev and val | Table 6.1b files | V |
| L05 | Abstract | jitter +0.006; 44% and 39% unscorable | rqc_simulation.md s1, s3, s4 | V |
| L06 | Abstract | about 12% of wallets | signal_gate.md; dataset | V |
| L07 | Intro | 44 register entries; 53 deviation entries | EXPERIMENT_REGISTER.md; DEVIATIONS.md | S (54 entries) |
| L08 | Intro | null contrast within 0.006 / 0.011 | placebo_diagnostics, validation_prep, test_prep | V |
| L09 | 3 | 45,609 tokens; 7,023,839 wallets; 30,833,764 and 187,697,213 trades | dataset_summary.md | V |
| L10 | 3 | validation 19/2/0, 1,043 and 3,750 duplicates, 4,383 | data_validation.txt | V |
| L11 | 3 | lifts 1,520 to 7,172; 15.6%, 0.010%, 0.001%, 3.75% | signal_gate.md | V |
| L12 | 3 | 12.3% (865,900 / 7,023,839) | signal_gate.md | V (recomputed) |
| L13 | 3 | deny-list shares 30/20/5, 35/15/8, 31/28/9 | denylist_summary*.md | V; dev swap 35.5% (m) |
| L14 | 3 | template filter 4.5%, 30.7%, 25.8%, 19.6%; abandoned 95.1%, 94.8% | template_filter*_summary*.md | V |
| L15 | 3 | seeds 175 / 142 / 80; 62 of 115 | dataset_summary.md; kol_overlap.md:8 | V |
| L16 | Table 1 | all rows (tokens, wallets, anchors, deny-list, flagged, positives) | dataset_summary, denylist, template, rqa_test_prep, pair_features_val | V |
| L17 | 3 | 118,161 eligible; 825,200 pool | rqa_test_prep.md:7 | V |
| L18 | 3 | 54.7%, 344,685, 10,330, 233, 130 | dataset_summary.md | V |
| L19 | 3 | lookahead audit pass, peeking fails | lookahead_audit_real.md | V |
| L20 | Table 4 | H1 and H2 outcomes | as L03, L01 | V |
| L21 | Table 4 | H3 jitter, delay, rotation, fresh | rqc_simulation.md s1 | V |
| L22 | 4.1 | slopes events^1.38, crowd^0.76 | placebo_scaling.md | V |
| L23 | 4.1 | FPR 3% to 10%; 9%, 9%, 4% primary; MDE 1.125/1.154/1.325 | prep files | V |
| L24 | 4.2 | early stopping "possible small optimism" | DEVIATIONS.md X-54 | S/conflict |
| L25 | 5 | tags, hashes, dates | git tag; provenance.md | V |
| L26 | 5 | 53 entries; 22 P / 7 E / 12 L / 1 R / 11 S | DEVIATIONS.md | S (now 54, 23 P) |
| L27 | 5 | log rows 1,921 / 102 / 118 / 102 / 118; software versions | csv row counts; provenance.md | V |
| L28 | 5 | rehearsal 1,105,122 scores; replays | EXPERIMENT_REGISTER.md | V (register only) |
| L29 | 6.1 | primary cell rows, class, 18/18, 14/18, anchors 70/83/49 | sweep files | V |
| L30 | 6.1 | 17%, 18%, 21% fewer | recomputed exp | V |
| L31 | 6.1 | per-slot -0.276, crowd -0.177, raw -0.029 (validation) | validation_run.md | V |
| L32 | Table 6.1b | all nine cells | sweep files | V |
| L33 | 6.1b text | events +0.422/+0.429/+0.270; crowd +0.120/+0.259/+0.134 | size-balance lines | V |
| L34 | 6.1 | MDE 1.325; four of six m = 4 cells include 0 | test_prep.md; locked_test_run.md | V |
| L35 | 6.2 | rho_min 1.304; 1.151 to 1.558; 1.151 to 1.191; 1.285; 1.200 to 1.214; 1.523; 1.289 to 2.297 | equivalence tables | V |
| L36 | 6.3 | quadratic -0.184 vs -0.181 | gap_diagnostics.md | V |
| L37 | 6.4 | timing -0.002, -0.21, -0.001, -0.133 (-0.204, -0.067) | gap_diagnostics.md | V |
| L38 | 6.4 | specificity ranges, Jaccard, before-shares | specificity_2b.md | V |
| L39 | 6.4 | E-037 -0.180, +0.000, -0.240, -0.004 | followup_group_recurrence.md | V |
| L40 | 6.4 | E-038 +0.032, +0.131, +0.111, +0.213 | followup_followers.md | V |
| L41 | 6.4 | E-039 -0.0115, -0.2143 | followup_turnover.md | V |
| L42 | 6.5 | E-041 94%/66%/21%, 61% / +0.093, -0.151, -0.421, at most 1% | followup_planted_effect.md | V |
| L43 | 6 intro | early-entry profile (156, 97%, 91%, 81 s, 45%, 148 s, 53 s, 100 s, 24 events) | early_entry_profile.md; null_power_check.md | V |
| L44 | 6 intro | E-005 -0.020, -0.069, no BH q < 0.05 | kol_anchored_test.md | V |
| L45 | 7.1 | B0 AUC 0.610/0.622/0.562; naive 0.554/0.645/0.524; covered 0.25/0.42/0.46 | b0_dev_read.md; b0_covered_only.md | V |
| L46 | 7.1 | AS0 0.909/0.812/0.781; +0.19 to +0.30; +0.015 to +0.027; +0.017 includes 0; recall 0.15 to 0.33 | baselines_dev_read.md | V |
| L47 | 7.1 | B1 0.22 to 0.40 dev, 0.09 to 0.45 validation | model_dev_read.md; model_val_read.md | V |
| L48 | 7.2, Table 5 | all 18 cells of development, validation, test | model_*_read.md; rqa_locked_test_run.md | V |
| L49 | 7.3, Table 6 | nine cells x 6 columns | rqa_locked_test_run.md:9-17 | V |
| L50 | 7.3 | token-cluster p 0.001; bundle -0.000, p 0.028 | rqa_locked_test_run.md:78-80 | V |
| L51 | Table 6b | all 21 values | rqa_locked_test_run.md:27-29 | V |
| L52 | 7.3 | 2,916 co-trading; wallet-disjoint rows | rqa_locked_test_run.md | V |
| L53 | 7.4 | floor/template range +0.274 to +0.549; +0.083; +0.319 to +0.223; ~0.01 | rqa_sensitivity_read.md | V |
| L54 | 7.4 | offset -0.001 to +0.000; KS 0.003 to 0.008 | rqa_offset_check.md | V |
| L55 | 7.4 | E-036 ranges and fragile bounds -0.070, -0.001 | rqa_test_secondary.md s1 | V |
| L56 | 7.4 | transfer "STABLE" | rqa_test_secondary.md restricted rows | M |
| L57 | 7.4 | size-matched negatives values | followup_size_matched.md | V |
| L58 | 7.5 | ablation numbers and mechanism shares | ablation_dev_read.md; ablation_mechanism.md | V |
| L59 | 7.5 | failure analysis validation and test | rqa_failure_analysis.md; rqa_test_secondary.md s3 | V |
| L60 | 7.5 | pseudo-pair numbers | pseudopair_*.md | V |
| L61 | 7.6 | co-trade qualification percentages, P16 25.6% / 1.9% | pair_features_dev.md, pair_features_val.md | V |
| L62 | 8.2, Table 8.1 | four rows, p, 1,345 dropped, dose values | rqc_simulation.md | V; fresh control 0.824 (m) |
| L63 | 8.3 | -0.0119, -0.0101, -0.0099, 22.6%, 2,261, 73.2% | rqc_delay_diagnosis.md | V |
| L64 | 8.4 | -0.0172, +0.0275, 11.2%, -0.0210, +0.0038, +0.0035 | rqc_artefact_check.md | V |
| L65 | 8.5 | symmetric drops; funder and bundle rows; 13/44/39%; 37% to 83% | rqc_simulation.md s3 to s7 | V |
| L66 | 8.5 | shrinking shared-token set carries fresh-wallet drops | rqc_artefact_check.md | V |
| L67 | 9, 10, 11, 12 | restatements of the above; evidence classes and scope | checked sentence by sentence | V |
| L68 | Figures 2, 3, 5, grid, 7, 8 | all plotted rows and title statements | image files vs tables | V; figure 7 omission, numbering (m) |
| L69 | Appendix A | 44 IDs, classes, "Reported in" | paper_evidence_table.csv | V; E-001 wording (m) |
| L70 | Appendix A | deviation type lists | DEVIATIONS.md | S (X-54) |
| L71 | 2, References | related work claims and citations | not fetched | U |
