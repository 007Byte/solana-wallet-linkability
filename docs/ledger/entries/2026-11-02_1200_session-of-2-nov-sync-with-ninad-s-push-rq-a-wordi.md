# Session of 2 Nov: sync with Ninad's push, RQ-a wording approved, M9 protocol drafted

- **When:** 2026-11-02_1200
- **Who:** Walker Yturbides + Claude
- **Task:** W2-47
- **Commits:** the commit recording this entry; earlier today a6f40c5 and c0ca03d (wording fixes) were pushed

## What changed
- After an interruption the repo was checked: Ninad had pushed on 31 Oct (`93ef82d`: `docs/ENVIRONMENT_GPU.md`, `envs/walletlm_requirements.txt`, deviation X-40: LoRA in fp16 instead of QLoRA on Explorer's P100 and V100 cards, H4 not run). My one local commit was rebased on it without conflict; 93 tests pass; next deviation number X-41. STATUS and the MX milestone file now record his work.
- The RQ-a report wording (W2-41) was reviewed with a self-check (two overclaims fixed: "every number recomputed" and "most of what separates linked from unlinked pairs") and approved by Walker with the default choices: Table 6 kept in full with a footnote, swap rows moved to an appendix note, the plain-words paragraph and first discussion bullet kept, Figure 8 left as data. W2-41 is done.
- M9 (RQ-c): `docs/RQC_SIMULATION_PROTOCOL.md` drafted with eight decisions and recommendations (validation window, configuration C with transfer as the primary cell, four practices at declared strengths with dose grids, one evader per positive pair, drop in AUPRC with Holm over four practices, maximum score over rotated addresses, single guarded run). Decision line D62; task W2-47; the M9 milestone file and STATUS point to it. DRAFT, not frozen, nothing run.

## How it was verified
- `pytest` 93 passed after the rebase; `tests/test_docs_in_sync.py` passes after each edit. The protocol contains no number from any new run; the figures it quotes (validation window dates, pair counts, the status of H2) come from existing records.

## Not verified
- The perturbation harness does not exist yet: feasibility of the four practices (above all delayed entry, which needs entry ranks and block slots recomputed) is an engineering estimate, not a test. The primary strengths are assumptions declared before any run.

## State left behind
- Committed locally; pushed only on Walker's word. The follow-up branch is still not on GitHub (a bundle copy is on OneDrive).

## Later the same day (Ninad hand-off, W1-09)
- Walker asked to upload the KOL seed files and the locked-test intermediates into a folder inside `docs/` so Ninad can access them. That would put seed addresses and wallet-level locked-test data into the pushed repository (hard rules; the leak-guard test would fail; not reversible once pushed), so it was not done. Instead a hand-off folder was created outside the repository, `OneDrive - Northeastern University/Documents/School/MS_CyberSecurity/Fall 2026/CS6983/Ninad_Handoff_2026-11-02/`: `private/` (5 seed files), `locked_test_artifacts/` (8 files of E-033 and E-034, 89 MB in all), `MANIFEST_sha256.txt` (13 files, all equal to their sources) and `README_for_Ninad.txt`. Walker still has to share the folder with Ninad in OneDrive. The rest of `data/derived`, `data/parquet/pre_migration_tx` and the E-036 artefacts are not included (Route B in `docs/GETTING_STARTED.md`).
- M9 script `scripts/rqc_simulation.py` written and rehearsed with `--smoke` on the transfer cell (not committed yet; gates G1 pass; the maximum-over-addresses rotation score is biased upward by construction, raised to Walker as a pre-tag amendment); verifier and guard tests still to do.

## Later the same day (hard-rule override, D65, X-41)
- After being told twice why the seed files and locked-test artefacts are kept out of git, Walker explicitly chose option 3: override the rule. Done: the 13 files (5 seed files in `seed_files/`, 8 artefacts in `locked_test_artifacts/`) copied from the sources with hashes equal, `docs/ninad_handoff/README.md` and `MANIFEST_sha256.txt`, a `.gitignore` exception (the folder is not called `private` because that name is ignored everywhere), CLAUDE.md hard rules amended, the leak-guard test excludes only that folder, X-41, D65, TASKS W1-09, STATUS caveat, docs index. Checked first: repository private, 0 forks, collaborators Walker and Ninad only, the registry holds only wallet and `kol_id`.
- Rotation scoring amended to the mean (D64).
- At Walker's instruction all of `data/derived` (188 files, 4.3 GB) and `data/parquet/pre_migration_tx` (16 files, 3.0 GB) were copied into the OneDrive hand-off folder `Ninad_Handoff_2026-11-02/data/` (204 files, 7.78 GB, every file compared by sha256 with its source, 0 mismatches; `MANIFEST_data_sha256.txt`). The instructions for Ninad were updated in OneDrive and in `docs/ninad_handoff/README.md`. Walker shares the folder with Ninad in OneDrive. A command that would have read `.env` was not run (not needed).

## Later the same day (M9 script, verifier, rehearsal, tag)
- `scripts/rqc_simulation.py`, `scripts/verify_rqc_simulation.py` and `tests/test_rqc_simulation_guard.py` written and committed. Faults found and fixed on the way: a heavy SQL entry-rank join (replaced by a sorted-array lookup); the rotation maximum biased upward (amended to the mean, D64); the output files rounded numbers and turned integer strengths into floats (seed mismatch in the verifier); the verifier's self-test corruptions were too narrow (made broad, three checks must fail); and the full-size rehearsal stopped at the identity gate because the copies had the pair in a different order (a last-bit difference in P22 flipped 8 of 10,000 pairs across a tree threshold): orientation kept, then all nine identity gates are exact.
- Full-size rehearsal (all three signals, never logged): control reproduces E-028 step 2b, identity gates exact, verifier ALL CHECKS PASSED (720 sampled evaders, 324 pairs' features, 43 result rows, 8 bootstrap cells), self-test passes. The protocol was committed and tagged `rqc-simulation-protocol`. Per Walker's Option A the run waits for his review of the rehearsal report and his explicit go. The tag has not been pushed.

## Later the same day (M9 run and close-out)
- Walker approved the rehearsal review and said "Do it": `main` and the tag `rqc-simulation-protocol` (`b22dd88`) pushed, then the single run. The first launch used the wrong Python (no duckdb) and failed before any computation; the run was paused at Walker's request (stopped, nothing written), then rerun with the project's venv and completed (about 33 minutes). The report equals the rehearsal line for line except the title; `verify_rqc_simulation.py` ALL CHECKS PASSED. The replay was killed by the system for low memory (X-42); Walker chose to close M9 without it. E-042 completed, M09 file, ROADMAP, STATUS, PAPER_OUTLINE C14, results index updated; provenance refreshed.
- Walker's decisions: LLM stretch GO (D66; Northeastern GPU access, details to be shared later, no credentials in the repo; Ninad is on the setup); ethics: the X-41 override is now noted in W2-17 so the determination is told about it.
- **Not verified:** the replay; the cause of the delayed-entry reversal.

## Later the same day (E-043: the delayed-entry reversal diagnosed)
- Walker had the close-out commit pushed (`30ae266`) and asked to diagnose the reversal. E-043 opened as proposed with four readings declared in advance (lead-lag expected), then run on the saved artefacts of E-042: gates exact, group attribution and a split by shared-token count (added after the group table, labelled). Result: the rise comes entirely from the 22.6% of pairs whose shared-token set grows when the delay stops the qualifying token being excluded (spec 6.1); lead-lag works against it; no fault in the recomputation. Recorded as X-43; E-042, M09, STATUS, outline and task rows updated. `scripts/rqc_delay_diagnosis.py`, `scripts/verify_rqc_delay_diagnosis.py` (ALL CHECKS PASSED, `--corrupt` fails).
- **Not verified:** the mechanism token by token (inferred); the other rows of E-042.

## Later the same day (E-044: rotation and fresh-wallet rows checked)
- `466d9b4` (E-043) pushed. E-044 opened as proposed with reading rules declared in advance, then run on the saved artefacts: all six cells (transfer, funder, bundle) reproduce the logged drops exactly. The artefact of E-043 does not reproduce for rotation or fresh wallet (the shared-token set can only shrink); the transfer rotation rise sits in pairs with 5 or more addresses and is unexplained; funder and bundle drops run through fewer shared tokens (intended effect). `scripts/rqc_artefact_check.py`, `scripts/verify_rqc_artefact_check.py` (ALL CHECKS PASSED, `--corrupt` fails). Two script faults (bundle model lacks some feature groups) stopped the first runs before any report; fixed.
- **Not verified:** the qualifying-token rule directly for rotation; the unexplained transfer rotation rise.

## Later the same day (hand-offs done by Walker)
- Walker shared the OneDrive folder `Ninad_Handoff_2026-11-02` with Ninad and pushed the follow-up branch himself (`c7e6f24..108ef36`, a fast-forward; confirmed with `git ls-remote`).

## Handoff: next steps for whoever picks this up
- Walker's eight decisions on the M9 protocol (due 4 Nov); then register entry, script, verifier, rehearsal, tag, one run (due 15 Nov). Remaining gating items for M8 close-out: hours log and contributions (W2-31), prompt archive decision (W2-32), the follow-up branch push. Not blocking: Ninad's read (W2-30), human-subjects and terms-of-use reviews, technical document and team brief (tools missing).

## Do not redo
- Do not rerun the M9 simulation to refresh a file: it was a single logged run (E-042). Use the project's `.venv` Python for every script.

## Open questions
- Window, strengths and the rotation scoring rule (protocol section 2); who has the second machine for the M10 clean-checkout regeneration; the go or no-go for the LLM stretch work (gate G5 is due now).
