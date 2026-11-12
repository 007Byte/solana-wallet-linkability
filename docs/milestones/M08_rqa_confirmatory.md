# M8: RQ-a confirmatory evaluation: protocol, locked test once, secondary analyses

- **Status (20 Oct 2026):** **Results obtained and verified 20 Oct; milestone NOT closed (Walker, 20 Oct)** until W2-42, W2-45 and W2-41 are done: protocol decisions accepted (D53), preparation done (E-033), run script and rehearsal done (E-035), protocol frozen and tagged `rqa-locked-test-protocol` 20 Oct (D56); locked test run once and verified 20 Oct (E-034, D57): H2 supported for transfer only, not for funder or bundle; secondary analyses done and verified 20 Oct (E-036, D58); M8 exit: report wording left
- **Serves:** H2. **Due:** 8 Nov.

> A milestone file holds everything about its milestone: purpose, work, results, findings, limits, open items. While the milestone is open, update THIS file (plus the experiment register and, if needed, the deviation log); at close-out follow the checklist in `docs/milestones/README.md`. Created 20 Oct 2026 (D60) from the long STATUS and ROADMAP text, which are kept verbatim in `docs/archive/`.

## Purpose, exit criteria and status (from the roadmap)

- **Tests H2:** pre-registered, on validation (choose) and the locked test (once). **Entry:** a protocol written and tagged first (as for H1), the activity floor sensitivity 1 / 3 / 5 / 10, the token-cluster bootstrap, a window-exposure statement for RQ-a (validation is now used for model choice, X-28, and for proxy reads before that), Walker's decisions on open decision 4, the Holm family, the negative-sampler artefact (X-26) and whether swap is reported (task W2-37). **Exit:** gate G-H1 (RQ-a part), results per tier and configuration with intervals.
- **Status 20 Oct: done; exit criteria met except the report wording.** **Done and verified:** protocol drafted with recommendations (D52) and accepted by Walker (D53, X-31); preparation, labels and counts only (E-033, D54: family of nine cells, no small cell); guarded run script, independent verifier with self-test and validation dress rehearsal (E-035, D55, X-32); protocol frozen and tagged `rqa-locked-test-protocol` (D56; Ninad's approval on Walker's word, X-21); locked test run once and verified (E-034, D57); secondary analyses (E-036, D58, X-33).
- **Result (confirmatory, E-034):** H2 is supported for **transfer only**: configuration C AUPRC +0.604 over the best label-free baseline, Holm-adjusted p 0.021. Funder (+0.278, adjusted p 0.322) and bundle (+0.168, adjusted p 0.275) are not supported (the restricted interval includes 0); 4 of 9 family cells pass. **Secondary (E-036, exploratory):** transfer stable across the eight floor and template variants and the sampler offset; funder and bundle positive but fragile; failure pattern as on validation. **Left:** report wording and tables (W2-41), replay determinism (W2-42), Ninad's read of the RQ-a code (W2-30, X-21).
- **Risk (realised):** locked-test power for funder and bundle in the restricted evaluation; the RQ-a claim is narrower than the exploratory validation reads suggested (funder and bundle gains are smaller on the test than on validation).

## Findings and what they mean

**H2 is supported for transfer only (E-034, confirmatory, run once 20 Oct at tag `rqa-locked-test-protocol`).** Configuration C AUPRC difference over the best label-free baseline: transfer +0.604 (Holm-adjusted p 0.021); funder +0.278 (adjusted p 0.322) and bundle +0.168 (adjusted p 0.275) are not supported because the restricted evaluation's interval includes 0 and the rule takes the larger of the two p-values; 4 of 9 family cells pass. **Secondary analyses (E-036, exploratory):** transfer is stable across the eight floor and template variants and the negative-sampler offset; funder and bundle are positive in every variant but fragile; the failure pattern repeats validation; funder and bundle gains are smaller on the test than on validation, transfer's is larger. **What it means:** public behaviour separates transfer-linked pairs from look-alike co-traders far better than activity-and-size similarity does; for funder and bundle the added value is not demonstrated at the pre-registered bar. A high score means same-script similarity, not common control. Labels are public-signal links (a proxy) in a bot-heavy population of about 12% of wallets.

## Results register rows

| What | Window | Status | Number | Verified by |
|---|---|---|---|---|
| **RQ-a locked test (E-034): B2 minus best label-free baseline, configuration C** | locked test | **C** | **transfer +0.604 (adj. p 0.021, supported); funder +0.278 (adj. p 0.322, not supported); bundle +0.168 (adj. p 0.275, not supported)**; 4 of 9 cells pass Holm; swap labelled case only | `verify_rqa_locked_test_run.py --window test` |
| **RQ-a locked-test secondary analyses** (E-036: floor and template variants, offset, failure, stability) | locked test | E | transfer STABLE; funder and bundle FRAGILE (rule of E-030; every point estimate positive); OFFSET-FREE in every cell; funder and bundle smaller than on validation (+0.278 vs +0.334, +0.168 vs +0.306), transfer larger (+0.604 vs +0.406) | `verify_rqa_test_secondary.py` |

## Work done, in order, with decisions (from the status log of 20 Oct)

18. **RQ-a locked-test protocol (W2-37, D52, D53, D54; M8 done 20 Oct, see item 19):** `docs/RQA_LOCKED_TEST_PROTOCOL.md` has all six decisions accepted by Walker (X-31 records the bootstrap-unit departure). **Preparation E-033 is done (labels and counts only; register runs E-001 to E-036 (E-034 the locked-test run, done 20 Oct; E-035 its validation rehearsal, done; E-036 the secondary analyses, done 20 Oct)):** the test window yields funder 10,000, transfer 5,468, bundle 9,994 positives (swap 2,397, labelled case), 10:1 negatives complete; the small-cell rule passes for all three signals, family = 9 of 9 cells; inputs checksummed; `verify_rqa_test_prep.py` and its selftest pass. No feature, model or score exists for the locked test; the protocol is NOT yet tagged. The guarded run script (`scripts/rqa_locked_test_run.py`, E-034, with go string and tag guards), its verifier and a validation-window dress rehearsal (E-035) are written and the validation rehearsal (E-035, done) reproduces E-028 step 2b; the verifier and its self-test pass (D55); four protocol text corrections are X-32 (made before any test score existed). E-034 (the run) is proposed. **20 Oct (D56): Ninad approved the protocol (Walker's word), the protocol is committed and tagged `rqa-locked-test-protocol`; the follow-up branch `explore/h1-followups` is left untouched (Walker) and the second Claude session lost its memory, so F-01 to F-03 stay provisional.** The run was done and verified on 20 Oct (item 19, D57). Next: the secondary analyses.

19. **RQ-a locked test run (E-034, D57; 20 Oct):** run once at the tagged commit on Walker's go and verified by `scripts/verify_rqa_locked_test_run.py --window test` (0 mismatches). **H2 is supported for transfer only** (configuration C +0.604 AUPRC over the best label-free baseline, Holm-adjusted p 0.021). Funder (+0.278, adjusted p 0.322) and bundle (+0.168, adjusted p 0.275) are not supported: positive in the full evaluation but the restricted interval includes 0. 4 of 9 family cells pass. Reported as the protocol gives it; no rerun. **Secondary analyses (E-036, D58, X-33; done and verified 20 Oct):** transfer stable across the eight floor and template variants, funder and bundle fragile by E-030's rule (positive everywhere), the sampler offset does not matter (offset-free), the failure pattern repeats validation; funder and bundle gains are smaller on the test than on validation, transfer larger. No class changes.

## Paper text and tables for RQ-a (W2-41; written 20 Oct 2026, approved by Walker with the default choices on 2 Nov 2026)

Uses only the sentences of `docs/RQA_WORDING.md` (section 2) and carries its mandatory qualifiers (section 4). Table numbers are copied from `results/rqa_locked_test_run.md` and `results/rqa_test_secondary.md`; nothing is retyped. Placement: `docs/PAPER_OUTLINE.md` section 7 (Results: RQ-a), claims C20 and C21. Approved by Walker (2 Nov).

### 7.1 Design (methods sentences)
Positives are wallet pairs linked by a public on-chain signal (shared funder, token transfer, shared bundle; pairs that share a multi-wallet swap are reported only as a small labelled case). They are a proxy for common control, not proven same-owner pairs; the linkable population is small (about 12% of wallets) and bot-heavy. Negatives are hard co-trader pairs: both wallets first bought the same token within the same 30-second bucket and no signal links them; they are drawn at 10:1 and stratified by the activity decile of the less active wallet. Three held-out configurations are evaluated: A (the labelling signal's edges removed), B (the whole evidence tier removed) and C (behaviour only, no edge feature). Only configuration C counts as a behavioural result, because the edge features of the other signals are inflated by the negative sampler (X-26). The metric is a ranking of pairs against hard negatives (AUPRC and AUC), not a recovery rate of owners.

### 7.2 Baselines (exploratory, development window)
"Similarity of activity and typical trade size alone separates signal-linked pairs from hard co-trader negatives (AUC 0.78 to 0.91 on development for funder, transfer and bundle; swap, a labelled case only, reaches 0.98)." (E-026)
"Early-buyer co-occurrence adds nothing beyond coverage against co-trader negatives: its AUC is a coverage effect." (E-024, E-025)
"A heuristic that uses only edges of other signals (B1) is far below the label-free baseline for funder, transfer and bundle." (E-028)

### 7.3 Development and validation reads (exploratory; the validation window was tuned on, X-28)
"A gradient-boosting model on behavioural pair features separates signal-linked pairs from hard negatives better than the best label-free baseline on development (out of fold) and on the later validation window: configuration C AUC 0.962 to 0.966 for funder, transfer and bundle against 0.739 to 0.884 for activity-and-size similarity; the gain holds in the co-trading-restricted evaluation and for pairs of wallets not seen in training." (E-028)
"For funder and transfer the gain is spread over redundant behaviour groups (trade size, token overlap, time of day, activity); for bundle trade size carries it." (E-029)
"The gain over the label-free baseline does not depend on the activity floor (1 to 10) or the template filter, nor on the 30-second bucket offset used to sample the negatives." (E-030, E-031)
"The model's gain over the label-free baselines does not come from similar median trade size: with unlinked pairs matched to the positives on trade-size gap, activity-and-size similarity falls to chance and the gain remains (development window, E-040)."
"A high B2 score means the two wallets behave like one script (similar activity, trade size and daily schedule); linked wallets with different roles score low and unlinked look-alike co-traders score high." (E-032)

### 7.4 Confirmatory result (locked test, run once; E-034)
The protocol (statistic, the family of nine cells, the Holm rule, the frozen model choices) was committed and tagged (`rqa-locked-test-protocol`, commit 651e990) before any locked-test score existed; the run was made once; an independent script recomputed every metric and the bootstrap intervals of all nine family cells (and a sample of the other intervals), and a later replay reproduced the result file and the scores exactly (the pair table to floating-point precision).
"In the locked-test window, a gradient-boosting model on behavioural pair features, fixed beforehand, separated transfer-linked pairs from hard co-trader negatives better than the best label-free baseline in configuration C (AUPRC difference +0.604; Holm-adjusted p 0.021). For funder-linked and bundle-linked pairs the difference was positive but not supported by the pre-registered rule (adjusted p 0.322 and 0.275)."
In words for readers: the model is clearly better than the simple activity-and-size check for transfer-linked pairs; for funder- and bundle-linked pairs it also separates well in absolute terms, but the restricted evaluation (co-trading pairs only) leaves the interval of the gain including zero, and the pre-registered rule takes the weaker of the two evaluations, so H2 is not supported for them. Four of the nine cells pass (transfer in configurations A, B and C; bundle in configuration A, which is not a behavioural result).

**Table 6. The confirmatory family of nine cells** (copied from `results/rqa_locked_test_run.md`; AUPRC difference of the model over the best of the three label-free baselines at 10:1; one-sided p is the larger of the full and restricted p; Holm at 0.05):

| cell | signal | Delta AUPRC full [95% CI] | Delta AUPRC restricted [95% CI] | p (larger of the two) | Holm-adjusted p | class |
|---|---|---|---|---|---|---|
| C:funder | funder | +0.278 [+0.155, +0.432] | +0.140 [-0.052, +0.311] | 0.0805 | 0.3218 | **not supported** |
| C:transfer | transfer | +0.604 [+0.228, +0.627] | +0.569 [+0.024, +0.625] | 0.0035 | 0.0210 | **supported** |
| C:bundle | bundle | +0.168 [+0.005, +0.537] | +0.164 [-0.016, +0.554] | 0.0550 | 0.2749 | **not supported** |
| A:funder | funder | +0.253 [+0.121, +0.419] | +0.117 [-0.093, +0.290] | 0.1224 | 0.3223 | **not supported** |
| A:transfer | transfer | +0.617 [+0.325, +0.648] | +0.604 [+0.218, +0.661] | 0.0005 | 0.0045 | **supported** |
| A:bundle | bundle | +0.314 [+0.174, +0.559] | +0.310 [+0.163, +0.571] | 0.0005 | 0.0045 | **supported** |
| B:tier1 | funder | +0.256 [+0.067, +0.438] | +0.130 [-0.165, +0.358] | 0.1779 | 0.3223 | **not supported** |
| B:tier1 | transfer | +0.473 [+0.306, +0.508] | +0.357 [+0.106, +0.412] | 0.0005 | 0.0045 | **supported** |
| B:bundle | bundle | +0.143 [-0.031, +0.527] | +0.139 [-0.055, +0.540] | 0.1074 | 0.3223 | **not supported** |

*Footnote to Table 6:* the table shows the full pre-registered family of nine cells. Configurations A and B are not behavioural results (their edge features are inflated by the negative sampler, X-26); only the configuration C cells decide H2.

**Table 5. The same difference in the three windows, configuration C** (copied from `results/rqa_test_secondary.md`, section 4; development is out of fold at about 3:1, X-25, validation and locked test are 10:1, so compare differences only, never AUPRC levels across windows; positives in brackets; the swap rows are in the appendix note below):

| cell, evaluated on, subset | development | validation | locked test |
|---|---|---|---|
| C:bundle, bundle, full | +0.206 [+0.170, +0.271] (10,000) | +0.306 [+0.275, +0.336] (10,000) | +0.168 [+0.005, +0.537] (9,994) |
| C:bundle, bundle, restricted | +0.209 [+0.170, +0.268] (7,677) | +0.308 [+0.282, +0.343] (8,615) | +0.164 [-0.016, +0.554] (8,800) |
| C:funder, funder, full | +0.165 [+0.130, +0.211] (10,000) | +0.334 [+0.278, +0.388] (10,000) | +0.278 [+0.155, +0.432] (10,000) |
| C:funder, funder, restricted | +0.146 [+0.097, +0.213] (5,780) | +0.319 [+0.254, +0.389] (4,951) | +0.140 [-0.052, +0.311] (6,868) |
| C:transfer, transfer, full | +0.204 [+0.103, +0.343] (10,000) | +0.406 [+0.184, +0.491] (10,000) | +0.604 [+0.228, +0.627] (5,468) |
| C:transfer, transfer, restricted | +0.127 [+0.012, +0.276] (7,383) | +0.296 [+0.140, +0.428] (6,085) | +0.569 [+0.024, +0.625] (2,916) |

*Appendix note to Table 5 (labelled case, not a result):* pairs that share a multi-wallet swap share one transaction, so every behaviour group separates them by construction (X-27). They are shown for completeness only and are never pooled or used in a headline.

| cell, evaluated on, subset | development | validation | locked test |
|---|---|---|---|
| C:swap, swap, full | +0.120 [+0.105, +0.134] (10,000) | +0.228 [+0.199, +0.256] (3,721) | +0.177 [+0.063, +0.581] (2,397) |
| C:swap, swap, restricted | +0.119 [+0.105, +0.134] (9,885) | +0.223 [+0.194, +0.245] (3,592) | +0.176 [+0.045, +0.568] (2,146) |

The funder and bundle differences are smaller on the locked test than on validation and the transfer difference is larger; this is descriptive, with no pooled inference.

### 7.5 Robustness of the locked-test result (exploratory, after the confirmatory result; E-036)
"The transfer result does not depend on the activity floor (1 to 10), the template filter or the bucket offset of the negatives (E-036). For funder and bundle the gain is positive in every variant but its size and lower bound depend on the population definition."

**Figure 8 (data). Locked test, configuration C, full evaluation: AUPRC difference [95% interval] (AUC of the model) across the eight population variants** (copied from `results/rqa_test_secondary.md`; to be drawn as one panel per signal with the primary variant marked):

| cell, evaluated on | floor 5 (primary) | floor 1 | floor 3 | floor 10 | floor 1, template filter on | floor 3, template filter on | floor 5, template filter on | floor 10, template filter on |
|---|---|---|---|---|---|---|---|---|
| C:funder, funder | +0.278 [+0.148, +0.436] (0.954) | +0.458 [+0.417, +0.501] (0.984) | +0.565 [+0.496, +0.623] (0.955) | +0.162 [-0.070, +0.390] (0.948) | +0.472 [+0.429, +0.520] (0.987) | +0.558 [+0.466, +0.632] (0.954) | +0.238 [+0.074, +0.422] (0.951) | +0.186 [-0.070, +0.381] (0.960) |
| C:transfer, transfer | +0.604 [+0.228, +0.625] (0.974) | +0.655 [+0.594, +0.674] (0.980) | +0.640 [+0.339, +0.654] (0.965) | +0.541 [+0.141, +0.610] (0.973) | +0.650 [+0.571, +0.668] (0.980) | +0.643 [+0.375, +0.660] (0.966) | +0.577 [+0.224, +0.618] (0.972) | +0.550 [+0.048, +0.609] (0.973) |
| C:bundle, bundle | +0.168 [+0.013, +0.540] (0.894) | +0.265 [+0.178, +0.456] (0.912) | +0.112 [+0.022, +0.516] (0.807) | +0.348 [+0.284, +0.405] (0.944) | +0.268 [+0.177, +0.468] (0.908) | +0.129 [+0.034, +0.568] (0.817) | +0.167 [-0.001, +0.525] (0.892) | +0.342 [+0.280, +0.396] (0.940) |
| C:swap, swap | +0.177 [+0.065, +0.577] (0.941) | +0.359 [+0.238, +0.545] (0.940) | +0.164 [+0.072, +0.695] (0.836) | +0.194 [+0.107, +0.315] (0.993) | +0.334 [+0.204, +0.529] (0.926) | +0.130 [+0.043, +0.630] (0.818) | +0.131 [+0.016, +0.553] (0.927) | +0.233 [+0.132, +0.367] (0.995) |

**Verdict by the rule written beforehand (an interval above 0 in every variant and each estimate within a factor of two of the primary):**

| cell | primary difference | smallest lower bound | smallest and largest ratio to the primary | verdict |
|---|---|---|---|---|
| C:funder | +0.278 | -0.070 | 0.58 and 2.03 | FRAGILE |
| C:transfer | +0.604 | +0.048 | 0.90 and 1.09 | STABLE |
| C:bundle | +0.168 | -0.001 | 0.67 and 2.07 | FRAGILE |

Offset check: every cell and offset set passed the rule written beforehand (AUC differences -0.001 to -0.004), including offsets 7 s and 22 s that the model never saw in training.

### 7.6 Limits that must accompany these results
Proxy labels in a bot-heavy population; the confirmatory result is for one window (the locked test, 14 Feb to 2 Mar 2025, a regime shift at its end) and holds for transfer only; configurations A and B do not count for the verdict; hard co-trader negatives stratified on the less active wallet's activity only; one data source and period; the gain is an association with strongly self-similar (script-like) wallet pairs, not evidence about owners; development numbers are optimistic by the grid selection; the model fit is verified by determinism and replay, not re-implemented; Ninad's independent read of the code is still open (X-21). The validation window was used for model choice (X-28), so only the locked-test result is confirmatory.

### 7.7 Discussion sentences (draft)
- The model identifies transfer-linked wallet pairs much better than a check on similar activity and trade size, so behaviour alone leaks a measurable link signal for wallets that move tokens between each other. For wallets that share a funder or a bundle we could not show a gain over the simple check at our pre-registered bar.
- A high score means two wallets behave like one script (E-032). The score cannot tell common ownership from shared tooling; the size-matched check (E-040) rules out similar median trade size as the cause of the gain but not other shared behaviour.
- Do not write: that wallets can be identified or attributed; that the model recovers X% of linked wallets; any swap number as a result; any configuration A or B gain as a behavioural gain; "confirmed" or "significant" for funder or bundle.

### Traceability
7.2 to 7.3 sentences: `docs/RQA_WORDING.md` section 2 (E-024 to E-032, E-040). 7.4: E-034 (`results/rqa_locked_test_run.md`, log `results/rqa_test_run_log.csv`, verifier `scripts/verify_rqa_locked_test_run.py --window test`, replay 20 Oct). 7.5: E-036 (`results/rqa_test_secondary.md`, `scripts/verify_rqa_test_secondary.py`). Tables 5 and 6 and the Figure 8 data are verbatim copies of those files.

## Open items (M8 is not closed until these are done; W2 numbers are on the board)

- W2-42 replay determinism of E-034 and E-036: **done 20 Oct (Walker's go)**: result text, jsons and scores identical, pair tables within 5.3e-15; originals restored and re-hashed.
- W2-30 Ninad's independent read of the RQ-a code, the run scripts and the protocol (X-21): not blocking for now (Walker, 20 Oct), still tracked.
- W2-41 report wording and tables: **done 2 Nov** (Walker reviewed the draft and chose the defaults: Table 6 kept in full with a footnote, swap rows moved to an appendix note, the plain-words paragraph and the first discussion bullet kept, Figure 8 left as data until paper time).
- W2-45 backup: **offline copy made 20 Oct 2026** in `OneDrive - Northeastern University/Documents/School/MS_CyberSecurity/Fall 2026/CS6983/Solana_Project_Backup/2026-10-20/` (22 locked-test artefacts, `private/`, and a git bundle of every ref including `explore/h1-followups`; 27 files compared by sha256 against their sources, 0 mismatches, the 22 artefact hashes equal to the table below; `MANIFEST_sha256.txt` and `README.txt` there). This is OneDrive (Walker's Northeastern account, cloud-synced): the wallet-level artefacts and the seed lists must stay in that private location. **Still open:** the follow-up branch on GitHub (the push was blocked by the permission classifier; Walker to run `git push origin explore/h1-followups` or approve it). Original wording: the unversioned artefacts listed at the end of this file: they hold wallet-level locked-test data and must NOT go to GitHub (hard rule: data is never committed); copy offline and compare the hashes. `private/` (KOL seeds) likewise offline only. The follow-up branch goes to GitHub as a branch, never merged to `main`.
- Open questions of wording: how to word the funder and bundle non-support (`docs/RQA_WORDING.md`).

## Unversioned artefacts of the locked-test run and its secondary analyses (checksums recorded 20 Oct 2026)

These files are git-ignored (data derived from the locked-test window) but are the only source for the independent verification (`scripts/verify_rqa_locked_test_run.py --window test`, `scripts/verify_rqa_test_secondary.py`) and for the failure analysis. The locked test is run once, so they cannot be regenerated by rerunning it as a new result; if they are lost, the logged numbers in `results/rqa_test_run_log.csv` and `results/rqa_test_secondary_log.csv` remain, but the recomputation checks cannot be repeated. Keep a copy outside the repository (about 610 MB) and compare against these hashes.

| file | bytes | sha256 |
|---|---|---|
| `verify_rqa_run_pairs_test.parquet` | 35,013,458 | 2b09ab8c3408583593f1577d378e87c8e479a9502b69cddc758afceb8facb29a |
| `verify_rqa_run_results_test.json` | 54,475 | bd467316ac3bcde86741ffabfb11b9da9e4c646c89b70d622d34556c1c13d378 |
| `verify_rqa_run_scores_test.parquet` | 14,280,787 | 1dcc14fdb327562140c35925553d609b2ecca5ad124a63279bddc6385afaba5e |
| `verify_rqa_run_tokens_test.parquet` | 3,348,347 | 30950d825d5913447cd60eefa0ac1ebcb5827c7c59db571e13b585fedb8d1aef |
| `verify_rqa_run_wallets_test.parquet` | 17,269,669 | 5be3fbfcbe1aa70288dfeeafda438bfe7ffc8d13afd84ae71717be6e34dcaaab |
| `verify_rqa_sec_failure.json` | 11,440 | 83b438427b18965ab5535a0cef7e05e4d0ea5536e368f6362541f65005e84957 |
| `verify_rqa_sec_offset.json` | 6,657 | 2fdaf19ce97e993a30a06bd9cf9538e91d4e93f10ee3e7aa227d0ca7413af320 |
| `verify_rqa_sec_offset_scores.parquet` | 23,372,101 | d652807a7bf56d8e463e66f23f5bb53652aaee5efb7a76f06952a34e75b9e34d |
| `verify_rqa_sec_stability.json` | 6,016 | 9819950b2690872930b92fbd1c08ea16c190d152070eb313915b834a454db632 |
| `verify_rqa_sec_variant_pairs_1.parquet` | 38,959,354 | 620a3af3f4d1b6916d1fa72018c174d14110c0fb8099af350af93ba7a8b384ba |
| `verify_rqa_sec_variant_pairs_10.parquet` | 23,103,006 | c50f92afa7d2751cb59c79f196bd1014d7e8537d11ef633f2828a16cd0751464 |
| `verify_rqa_sec_variant_pairs_10t.parquet` | 22,821,758 | 1bd002fb773d68d41442235ee13573d84b46d6c28264be64cb58411b682a3888 |
| `verify_rqa_sec_variant_pairs_1t.parquet` | 38,712,124 | 64ad1fee4bd5706732f15802eeb8547db987ad3c700efe90e948661d84f8ed13 |
| `verify_rqa_sec_variant_pairs_3.parquet` | 36,904,427 | fda66d103b8fe8420544fc201c363663454e4d91e1921e28d7ac9fef5b9683ee |
| `verify_rqa_sec_variant_pairs_3t.parquet` | 36,481,913 | 8fde0f36536b28a02d4666075da40390a0ae9bc618ba2b8c8d9ad8639b73cc8a |
| `verify_rqa_sec_variant_pairs_5.parquet` | 35,013,293 | a05ada38bb4abe07ce6ab20aa0434a22638757884167028bb8bfea722227fec8 |
| `verify_rqa_sec_variant_pairs_5t.parquet` | 34,482,293 | b9ffa06dc1e55575890214b4f5e11db2c767fe152be54810bf0b52dee375557f |
| `verify_rqa_sec_variant_scores.parquet` | 117,378,438 | 3934ae233548de36922a7eb9820683426c60551a332253bb255efc08d64ed6a3 |
| `verify_rqa_sec_variants.json` | 74,010 | 2829749a01b8a5709b443226b32e07bd851d18573e07e6c91ae95df8622726e2 |
| `verify_rqa_test_prep_edges.parquet` | 2,801,090 | a07ab2f5f0025a9ec4ecb1b6747baf0c2007f6f31cce4ea0098de2ef655f8da4 |
| `verify_rqa_test_prep_pairs.parquet` | 2,659,168 | b9eb2a983ced67db8035f443f0821f1ba83459e987432568353039c14311121c |
| `verify_rqa_test_prep_wallets.parquet` | 17,262,362 | 6975a1de0318a00c8d21a0f29ce3f8253d2c439a1ae6829d3fcee2ea4b5690f3 |
