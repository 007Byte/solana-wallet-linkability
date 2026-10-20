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

## Open items (M8 is not closed until these are done; W2 numbers are on the board)

- W2-42 replay determinism of E-034 and E-036: **done 20 Oct (Walker's go)**: result text, jsons and scores identical, pair tables within 5.3e-15; originals restored and re-hashed.
- W2-30 Ninad's independent read of the RQ-a code, the run scripts and the protocol (X-21): not blocking for now (Walker, 20 Oct), still tracked.
- W2-41 report wording and tables (Table 5, Table 6, Fig 8).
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
