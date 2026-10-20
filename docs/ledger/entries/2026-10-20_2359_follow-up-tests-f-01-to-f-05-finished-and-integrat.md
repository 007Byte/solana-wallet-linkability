# Follow-up tests F-01 to F-05 finished and integrated (E-037 to E-041, D61)

- **When:** 2026-10-20_2359
- **Who:** Walker Yturbides + Claude
- **Task:** W2-46
- **Commits:** the commit recording this entry (main); branch `explore/h1-followups` commits e5c3269 to 108ef36 (F-05 and F-04 opened, run, verified)

## What changed
- Walker asked to finish the follow-up tests the second session did not finish. Its worktree was clean and its intermediates intact after the crash; its three verifiers (F-01, F-02, F-03) were re-run read-only: all pass.
- F-05 (planted-effect check on the H1 statistic) and F-04 (size-matched negatives for RQ-a) were opened as `proposed` with declared rules, run once each with logging, verified by independent scripts with a corruption mode, and recorded on the branch (`docs/followups/FOLLOWUP_REGISTER.md`, `HANDOFF_F-04.md`, `HANDOFF_F-05.md`).
- Integration on main (copy of the branch files unchanged plus new records): E-037 to E-041 in `docs/EXPERIMENT_REGISTER.md`, X-34 to X-39 (the six branch deviations FX-01 to FX-06), D61, the MX milestone file, the headline row in STATUS, claims C22 to C24 in PAPER_OUTLINE, sentences in H1_WORDING and RQA_WORDING, ROADMAP (MX), TASKS (W2-46 done), the docs index and the results README pointer.

## Results (all exploratory, development window only; none changes a confirmatory result)
- H1: not an artefact of address-level counting (E-037: group -0.180 against address -0.181), not a general shortage of repeat wallets (E-038: followers +0.032, contains 0), not dilution by a transient crowd (E-039: first-time share 9.3% against 10.8%). The frozen statistic sees about 20 planted recurring wallets (94% of draws), is blind to rotating ones, and modest rotation of the already-early crowd (10% of slots) gives -0.151, near the measured -0.181 (E-041). Not evidence that rotation occurs.
- RQ-a: B2's gain over the label-free baselines survives size-matched negatives (E-040: funder +0.331, transfer +0.332, bundle +0.274 against +0.165, +0.204, +0.207).

## How it was verified
- `verify_followup_group_recurrence.py` (84 logged cells), `verify_followup_followers.py` (22), `verify_followup_turnover.py`, `verify_followup_planted_effect.py` (32 levels x 300 draws rebuilt at candidate level) and `verify_followup_size_matched.py` (17 checks): all ALL CHECKS PASSED; the last two also fail under `--corrupt`. `pytest` 93 passed on main after the integration. A scan of the 12 branch commits found no seed address.

## Not verified
- Ninad has not read any follow-up script (X-21). The F-01 to F-03 numbers were produced by the second session and re-verified by its own verifiers (independent recomputation) but not re-derived by the main session. The branch itself is not pushed to GitHub (the push was blocked by the permission classifier on 20 Oct; a bundle copy is in the OneDrive backup); main holds the same files.

## State left behind
- Committed on main, not pushed unless Walker says so. The follow-up branch is unchanged by the integration.

## Later the same day (replay check, W2-42)
- With Walker's go the locked-test run (E-034) and the secondary analyses (E-036) were replayed with `--no-log` and scratch `--out` files: every result file and artefact equals the original (jsons and scores identical, pair tables within 5.3e-15); the originals had been set aside and were restored and re-hashed (22 of 22 recorded sha256 match). The first E-036 attempt refused because the guard requires a different `--out` for every part, not only the report; nothing was computed and nothing was overwritten (the stability json that the report step rewrote was restored from the copy).

## Later the same day (report wording, W2-41)
- Walker asked to start the RQ-a report wording. A draft (sections 7.1 to 7.7, Table 5 three windows side by side, Table 6 family of nine, Figure 8 data, limits, discussion sentences, traceability) was written into the M8 milestone file using only the sentences of `docs/RQA_WORDING.md`; the tables are verbatim copies of `results/rqa_locked_test_run.md` and `results/rqa_test_secondary.md`. It is a DRAFT until Walker reviews it. The figure itself is not drawn.

## Handoff: next steps for whoever picks this up
- Remaining pre-M9 items on the board (the replay check, W2-42, is done): report wording (W2-41), hours log and prompt archive (W2-31, W2-32), Ninad's read (W2-30, not blocking), the technical document and team brief (W2-40, W2-38; tools missing), the branch push to GitHub (Walker).

## Do not redo
- Do not rerun F-01 to F-05 to refresh files; a change is a dated deviation. Do not merge the follow-up branch wholesale into main.

## Open questions
- Whether to examine rotation through unlinked wallets directly (not measurable with the signals used here); whether to phrase E-041 in the paper as a limit of the H1 null (recommended) or leave it to the technical appendix.
