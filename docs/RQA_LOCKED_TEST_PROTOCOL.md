# RQ-a locked-test protocol (M8, task W2-37): DRAFT for Walker's decisions

**Status: DRAFT, 10 Oct 2026. Not approved, not committed as frozen, not tagged.** Nothing described here has been run on the locked-test window for RQ-a. Section 2 lists six decisions that are Walker's; each has a recommendation and a reason. Once Walker has decided, this file is edited to say so, committed, pushed and tagged `rqa-locked-test-protocol`; after the tag any change is a dated deviation (`docs/DEVIATIONS.md`), never an edit. Written in the shape of `docs/LOCKED_TEST_RUN_PROTOCOL.md` (H1) so the two protocols read the same way.

## 1. What is being tested
**H2 (RQ-a, method validation; `docs/PREREGISTRATION.md`, `docs/PAIR_FEATURES_SPEC.md` section 7):** on signal-linked pairs, the gradient-boosting model B2 ranks them above hard co-trader negatives better than the best label-free baseline (the best of A0, S0, AS0), in the locked-test window, using a model that was fixed before that window was read.
- Positives are pairs linked by a public on-chain signal (funder, transfer, bundle). They are a **proxy** for common control, not proven same-owner pairs (`docs/RQA_WORDING.md` section 1).
- The claim that may be made if H2 passes is the one sentence in section 7, nothing broader. It is not a claim about people, owners or recovery rates.

## 2. Decisions for Walker, with recommendations
| # | Decision | Recommendation | Reason |
|---|---|---|---|
| 1 | **Open decision 4:** must B2 beat the best of A0, S0, AS0 (not only the naive count)? | **Yes**, confirm. | Already treated as yes since D41 (X-17); B0 and the naive count were shown to be coverage effects (E-025), and the label-free baselines reach AUC 0.74 to 0.88 on validation, so a weaker bar would overstate. The bar is the best of the three on the same test pairs, chosen after the fact by AUPRC, which is conservative for B2. |
| 2 | **Holm family** | Keep the spec's **nine primary comparisons** (funder, transfer, bundle by configurations A, B, C), one-sided at 0.05 with Holm; swap is never in the family. The **headline** is restricted to the three configuration C cells (decision 3). | The spec already fixes nine (section 7); changing it is a new departure. Validation effects are about +0.3 AUPRC with intervals about 0.1 wide, so correcting over nine costs nothing in power; it only removes any question of picking cells. |
| 3 | **Negative-sampler artefact (X-26):** should negatives be allowed to be linked by other signals? | **No: keep the sampler exactly as used for dev and validation.** Report configurations A and B with the caveat; the headline is configuration C. | Changing the sampler changes the pair sets, so everything chosen on dev and validation would no longer describe what is tested. Configuration C has no edge features and is unaffected by the artefact. An exploratory check with mixed negatives for A and B can be run on dev afterwards (not part of the locked test). |
| 4 | **Is swap reported?** | **Yes, descriptively, in its own table**, never in the family, never in a headline, never pooled, with the X-27 sentence next to it. | Swap positives share one transaction, so every behaviour group separates them by construction (X-27). Dropping it would hide a known case; reporting it with the caveat is the honest option, and it costs no inference. |
| 5 | **Framing of positives** | "Signal-linked pairs, a proxy for common control in a bot-heavy population"; B2 "measures same-script similarity" (E-032). | Matches `docs/RQA_WORDING.md`; the positives are small (about 12% of wallets) and script-like, and the failure analysis showed look-alike unlinked co-traders score high. |
| 6 | **Bootstrap unit** | Use the **component bootstrap** already implemented and verified for dev and validation (positive pairs resampled by connected component of the positive-pair graph, negatives resampled, paired), **2,000** repetitions; add a **token-cluster bootstrap for the negatives as a pre-declared check** (reported, not a gate). | `EVAL_SPEC.md` section 7 says "resample tokens, 1,000 repetitions"; the implemented component bootstrap matches the dependence structure of the positives (wallets), and positives are not tied to one token. Stating this departure now, before the run, is a recorded deviation (to be added when the protocol is frozen). |

## 3. Exposure statement (what the windows have been used for in RQ-a)
| Window | RQ-a use so far | Standing |
|---|---|---|
| Development | all exploratory reads (E-024 to E-032); training of every model; grouped-CV selection of the 3 best configurations | exploratory |
| Validation | exploratory pseudo-pair tests scored on it (X-01); **one of the 3 best configurations per cell chosen on it (E-028 step 2b, X-28)**; E-029 to E-032 reads | tuned on; cannot confirm |
| Locked test | **never read for RQ-a.** The exploration log has only development rows and the validation log only validation rows; `eval/pairsets.py` refuses the test window. For H1 the same window was used once (D37) at the level of wallets and anchors; no pair, pair label or score was built from it | untouched for RQ-a |
The paper states this table. The locked test is therefore the only window that can confirm H2, and it is used once.

## 4. What is run
- **Models (frozen before the window is read):** B2 trained on all development pairs of each cell with the grid configuration chosen on validation in E-028 step 2b (ids in `results/model_val_read.md`, "choice among the 3 best"); the fit is deterministic (seeds from the cell name, `eval/heldout.py`, `baselines/b2.py`). **No refit on validation or test, no change of features, grid or configuration after this protocol is tagged.** The saved development scores are compared with the model's scores on the validation pairs at run time as a determinism check (the replay in E-031 already reproduces them).
- **Pairs:** built for the test window by the same code as dev and validation (`eval/pairsets.py` with its test-window refusal replaced by a refusal without the go string), floor 5, deny-list `denylist_test` (checksum from the H1 protocol), template filter v2 built point-in-time for the test window, signal edges from the existing tables cut by the test window's `after_ts`/`until_ts`, hard co-trader negatives (30 s bucket, offsets 0 and 15) at 10:1, positives capped at 10,000 per signal with the existing seed, qualifying-token exclusion, restricted evaluation (co-trading positives against all negatives), wallet-disjoint row (no wallet among the cell's development training wallets).
- **Baselines:** A0, S0, AS0 scored on the same pairs with the window's own standardisation (nothing fitted).
- **Command (the only logged run):** `python scripts/rqa_locked_test_run.py --go RUN-RQA-LOCKED-TEST-ONCE` (new script, written after approval, code at the tagged commit). It refuses without that string, refuses a second logged run (`results/rqa_test_run_log.csv`) and refuses to overwrite `results/rqa_locked_test_run.md`. Replays for verification use `--no-log`, the go string and a different `--out` and must reproduce the numeric tables bit for bit.
- **Preparation (no model score, no baseline score is computed before the run; labels and counts only):** (i) build the test-window template filter and pair sets; (ii) count positives and negatives per signal; (iii) apply the small-cell rule (section 5); (iv) record the input checksums (`data/derived/wallet_token_pnl_pre.parquet`, `denylist_test.parquet`, the three edge tables, `templates_test.parquet`, the validation-chosen configuration table); (v) write `results/rqa_test_prep.md` and log it in `results/rqa_test_prep_log.csv`. Preparation is committed and tagged with the protocol so the run's population is fixed in advance.
- **Preconditions, checked immediately before the run and recorded in the ledger:** `pytest` passes; the verify scripts of the model and pair features pass on dev and validation; a new `verify_rqa_locked_test_run.py` has been shown to fail on corrupted scores (on a synthetic stand-in, not on test data); clean working tree at the tagged commit; checksums match.

## 5. Statistic, decision rule, small cells
- **Statistic per cell:** Delta = AUPRC(B2) minus AUPRC(best of A0, S0, AS0) at 10:1 on the same pairs; secondaries AUC, recall at 1% and 5% false-positive rate, the 100:1 negatives, each baseline separately.
- **Inference:** paired component bootstrap, 2,000 repetitions, seed from the cell name (recorded); one-sided p = share of resamples with Delta <= 0; **Holm over the cells still in the family at alpha = 0.05**; 95% two-sided intervals reported for every cell whatever the outcome.
- **A cell passes** if its Holm-adjusted test rejects "Delta <= 0" in BOTH the full evaluation and the restricted evaluation (`PAIR_FEATURES_SPEC.md` section 6 item 1 (iii): otherwise the restricted result governs and a pass in the full set only is reported as a construction artefact). **H2 is supported for a signal** if configuration C passes for that signal; A and B passes are reported with the X-26 caveat and do not by themselves support H2.
- **Small-cell rule (fixed now, applied mechanically from the preparation counts):** a cell with fewer than **1,000 positives** in the full evaluation or fewer than **500** in the restricted evaluation is reported descriptively as "underpowered, no test" and leaves the Holm family (the family shrinks). The test window is short (about 16 days against 45 for development), so this may bite for transfer or bundle; it is decided from counts before any score exists.
- **Outcome classes (no "equivalent" class: this is a superiority test):** *supported* (passes), *not supported* (adjusted test does not reject, interval reported), *reversed* (full-evaluation upper bound of Delta below 0), *underpowered* (small-cell rule).

## 6. Pre-declared secondary analyses (reported, none gates the result)
Floor sensitivity 1 / 3 / 5 / 10 and the template filter on and off (E-030's eight variants) on the test pairs; bucket-offset check (offsets 7 and 22 never used in training, E-031); component versus token-cluster bootstrap for the negatives; stability table (Delta on dev, validation and test side by side, descriptive, no pooled inference); failure analysis (counts only) as in E-032; the group ablation is not rerun on the test.

## 7. Wording (applied mechanically; extends `docs/RQA_WORDING.md`)
- **Supported (configuration C):** "In the locked-test window, a gradient-boosting model on behavioural pair features, fixed beforehand, separated [funder / transfer / bundle]-linked pairs from hard co-trader negatives better than the best label-free baseline (AUPRC difference [x], 95% interval [..], Holm-adjusted p [..]). The positives are pairs linked by a public signal, a proxy for common control in a bot-heavy population; the model measures same-script similarity, not ownership."
- **Not supported:** "In the locked-test window the model did not separate [..] better than activity-and-size similarity (difference [x], interval [..])." Never "no effect"; the interval is reported.
- **Underpowered cell:** "too few pairs in the window to test; descriptive only."
- Always: the exposure table (validation tuned on), the proxy-label sentence, the X-26 caveat for A and B, the X-27 caveat for swap, one data source and period, a short window.

## 8. Single-run mechanics, deviations, verification
- **Done once.** A run that writes `results/rqa_locked_test_run.md` is the run. If it aborts before writing it (a technical fault), the partial log is removed, the cause is written in `docs/DEVIATIONS.md` before restarting, and nothing but the fault is changed. Any change to a parameter, rule or class after seeing a test number is a reported deviation.
- **Verification:** `scripts/verify_rqa_locked_test_run.py` recomputes the metrics from the saved scores with sklearn, rebuilds the negatives from the PnL rows, recomputes the bootstrap with the recorded seeds and Holm and the classes by the rules above; it must pass before a number is quoted.
- **Who may run it:** only with Walker's explicit go in the session, after this protocol is approved, committed, pushed and tagged.

## 9. Before the run: tasks and time
| Step | What | Rough effort |
|---|---|---|
| 1 | Walker's decisions (section 2); edit this file to say so; deviation rows for the bootstrap unit | Walker, short |
| 2 | Test-window support: template filter for `test`, pair sets and the feature script behind a window argument that cannot score without the go string (a guarded wrapper; the test-window refusal in `eval/pairsets.py` stays for every other caller) | 1 to 2 days |
| 3 | Preparation run (labels and counts only), `rqa_test_prep.md`, small-cell rule applied | 0.5 day |
| 4 | `rqa_locked_test_run.py` and `verify_rqa_locked_test_run.py`; shown to fail on corruption; dress rehearsal on the **validation** window with the same code and a different go string, compared with E-028 step 2b | 2 days |
| 5 | Ninad reads the model code and this protocol (X-21 open; the rule "no number without a second reader") | Ninad |
| 6 | Commit, push, tag `rqa-locked-test-protocol`; Walker's go; run once; verify; record (register entry, status documents, ledger) | 1 day |
Due date 8 Nov (M8); with these steps the run fits by about 5 Nov if the decisions arrive this week. If Ninad's review cannot happen in time the run is not delayed silently: it is recorded that the second reader is missing.

## 10. Not decided here
The RQ-a paper section's structure; whether a language-model comparison (M1) is added (stretch, not part of H2); responsible-release wording; anything about H1 (the H1 outcome is fixed, D37).
