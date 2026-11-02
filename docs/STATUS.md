# Project status (live document: keep it to one page)

**Read this right after `CLAUDE.md`.** Last updated: 2 Nov 2026 (M9 RQ-c simulation run and closed, E-042; LLM stretch go, D66; before that M9 protocol drafted, D62; sync with Ninad's Explorer commit, X-40; before that the follow-ups F-01 to F-05, D61, and the document tree, D60). Whoever changes the headline results, the next steps or the open decisions updates it; nothing else belongs here. Detail lives elsewhere: results in `docs/EXPERIMENT_REGISTER.md` and `results/`, one file per milestone in `docs/milestones/`, decisions in `docs/PHASES.md`, deviations in `docs/DEVIATIONS.md`, the map of all documents in `docs/README.md`. The long status text of 20 Oct is kept verbatim in `docs/archive/STATUS_2026-10-20.md`.

## 1. The project in five lines
- Question: do separate Solana wallets mean separate identities? We **measure** how well public on-chain behaviour recovers wallets under common control (RQ-a), whether the same wallets enter before documented KOL wallets beyond chance (RQ-b, hypothesis H1), and how well simple evasion practices work (RQ-c, a simulation). Never a tool for identifying people (see the hard rules in `CLAUDE.md`).
- Course CS 6983, Fall 2026. Walker leads; Ninad is the engineer. Presentation 1 Dec 2026, code freeze 20 Nov, report 15 Dec. The 3-page proposal is **complete and not to be touched** (Walker, 9 Oct).
- Data: the public MELT dataset (not in git). Evaluation windows: development (1 Dec to 15 Jan), validation (15 Jan to 14 Feb), locked test (14 Feb to 2 Mar 2025).
- The H1 outcome is the protected result; the language-model comparison and the collector checks are stretch work (D22).
- Current headline (confirmatory, one window): see section 3.

## 2. Headline results (the only summary; evidence and caveats are in the register entries named)
| Question | Result | Class | Evidence | Caveat that travels with it |
|---|---|---|---|---|
| **H1 / RQ-b** (primary): do KOL anchors have more recurring early wallets than size-matched placebos? | **No support; the opposite.** Deficit at the primary cell: validation -0.193 (95% -0.265 to -0.125), locked test -0.230 (-0.421 to -0.056), development -0.181. An excess above 25% is ruled out on validation. Tier none, robust. | confirmatory (validation, test) | E-021, E-023 (E-016 dev) | validation window inspected earlier (X-01); test window underpowered (MDE 1.325); KOLs chosen with hindsight; the cause of the deficit is open |
| **H2 / RQ-a**, locked test: does B2 beat the best label-free baseline? | **Supported for transfer only:** configuration C AUPRC +0.604, Holm-adjusted p 0.021. **Not supported** for funder (+0.278, adjusted p 0.322) or bundle (+0.168, adjusted p 0.275). 4 of 9 family cells pass. | confirmatory (single run) | E-034 | labels are public-signal links (a proxy), bot-heavy population (about 12% of wallets); A and B inflated (X-26), only C counts; Ninad has not read the code (X-21) |
| H2 robustness | Transfer stable across floor 1 to 10, template filter and sampler offset. Funder and bundle positive everywhere but fragile; their test gains are smaller than on validation. | exploratory, after E-034 | E-036 | cannot change a class of E-034 |
| **H3 / RQ-c**: do simple evasion practices lower recovery? (simulation, transfer, configuration C) | **Not supported for 3 of 4 practices;** size jitter is supported but tiny; delayed entry reverses (recovery rises: a construction artefact, E-043). The model is hurt far more when negatives are perturbed too. | exploratory simulation | E-042 | frozen model, assumed practices, already-exposed validation window (X-28), proxy labels; says nothing about real evasion |
| Follow-up diagnostics of H1 and RQ-a (E-037 to E-041, dev only) | The H1 deficit is not an artefact of address-level counting (E-037), not a general shortage of repeat wallets (E-038), not dilution by a transient crowd (E-039); the H1 statistic sees about 20 planted recurring wallets and is blind to rotating ones, and modest rotation of the already-early crowd can produce a deficit of the measured size (E-041); B2's gain survives size-matched negatives (E-040) | exploratory | E-037 to E-041 | none of them changes a confirmatory result; the cause of the H1 deficit is still open |
| The bar for any model | Label-free similarity of activity and trade size already gives AUC 0.78 to 0.98 against hard co-trader negatives; early-buyer co-occurrence (B0) adds nothing beyond coverage | exploratory (dev) | E-024 to E-026 | proxy labels |
| What a high B2 score means | Same-script similarity (activity, trade size, daily schedule), not common control; errors are near-twins among negatives and coverage gaps among positives | exploratory | E-029, E-032, E-036 | group-level statistics only |
| Construction artefacts | dev folds drop 2/3 of negatives (X-25); edge features inflated in A and B (X-26); swap contaminated (X-27); validation tuned on (X-28) | disclosed | `docs/DEVIATIONS.md` | quote numbers with them |

**How to say the H1 result:** `docs/H1_WORDING.md`. **How to say the RQ-a result:** `docs/RQA_WORDING.md`. RQ-c (H3): the wording is in E-042 and `docs/milestones/M09_rqc_simulation.md` (no separate wording file).

## 3. Where we are
Milestones M0 to M4 and M7 are done; MX (optional work) is partly done, with the exploratory follow-ups E-037 to E-041 finished (D61); the LLM stretch (H4) is a GO (Walker, 2 Nov, D66): working GPU environment on Northeastern Explorer (Ninad, 25 Oct, `docs/ENVIRONMENT_GPU.md`, X-40: LoRA in fp16 instead of QLoRA), Ninad is setting it up, not run yet; M8's results are obtained and verified (20 Oct) but M8 is **not closed** (see section 4); M5 (record infrastructure) is in progress; M6 (reviews, ethics, terms of use) is open; M9 (RQ-c simulation) is **done** (2 Nov, E-042; replay not completed, X-42); M10 (freeze, 20 Nov) and M11 (paper) have not started. Status per milestone: `docs/ROADMAP.md`; detail: `docs/milestones/`. Research questions: RQ-b is nearly answered (negative); RQ-a is answered in a narrower form than hoped (transfer yes; funder and bundle not shown); RQ-c is answered as a simulation (E-042).

## 4. Next, in order
**Before M9 starts (Walker, 20 Oct: M8 is not closed and nothing proceeds until these are done):** (a) back up what git does not hold, W2-45: **offline copy done 20 Oct** (OneDrive, hashes verified); **the follow-up branch is on GitHub as a branch (Walker pushed it 2 Nov, `108ef36`)**; the locked-test artefacts and `private/` never go to GitHub except the hand-off folder (D65); (b) replay check of E-034 and E-036, W2-42: **done 20 Oct, both replays identical to the logged results**; (c) RQ-a report wording and tables, W2-41: **done 2 Nov** (approved by Walker); (d) hours log and the prompt-archive decision, W2-31, W2-32. **Done 20 Oct:** the follow-ups F-01 to F-05 (W2-46, D61). **Not blocking for now (Walker, 20 Oct):** Ninad's independent read, W2-30 and X-21; it stays tracked.
1. **LLM stretch (H4), W2-48: write the H4 protocol first** (definition of the ambiguous pairs, windows and the already-used locked test, metrics, licence and cutoff check; nothing is scored before it is accepted and tagged); meanwhile Ninad sets up the environment on Explorer; Walker shares the GPU access details (no credentials in the repository). The delayed-entry reversal of E-042 is diagnosed (E-043, an artefact); optional follow-ups are listed in `docs/milestones/M09_rqc_simulation.md`.
2. (see the list above for the RQ-a close-out items)
3. The hours log (W2-31).
4. M10 freeze: clean-checkout regeneration on a second machine (20 Nov); technical document and team brief to regenerate when pandoc, LibreOffice and Graphviz are available (W2-38, W2-43).
5. Board items still open: W2-10 terms of use, W2-17 human-subjects determination, W2-13 earlier leaderboard snapshots, W2-03 null model (reconcile with the H1 design).

## 5. Open decisions and caveats
- **Open (Walker):** how to describe the H1 deficit (unexplained; `docs/H1_WORDING.md`); how to word the funder and bundle non-support in the report; whether to examine the cause of the H1 deficit (optional, labelled exploratory); what to do with the follow-up branch `explore/h1-followups` (untouched; its results F-01 to F-03 are provisional and the second Claude session lost its memory, D56).
- **Approvals on Walker's word, not documented by Ninad:** the H1 and RQ-a protocol decisions and the RQ-a protocol freeze (X-21).
- **Scope, to be stated with every result (Walker, 20 Oct: "something we 100% need to keep in mind"):** all results describe one platform (Pump.fun memecoins that migrated), one period (Dec 2024 to Mar 2025, ending in a market collapse), and a small bot-heavy linkable subset (about 12% of wallets); labels are public-signal links, a proxy for common control, and KOLs were chosen with hindsight. They are measurements of this slice and an existence result for the phenomenon, not evidence about the Solana blockchain as a whole or about wallets with no public link; bias could run either way.
- **Hard-rule override (Walker, 2 Nov, D65, X-41):** the seed files and the locked-test artefacts are tracked in `docs/ninad_handoff/` of the PRIVATE repository so that Ninad can start; the repository must stay private with two collaborators; tell the ethics determination (W2-17) about it; remove the folder from the tip once Ninad has his copies.
- **Rule:** never rerun a confirmatory run to "refresh" a file; a change after a tag is a dated deviation.

## 6. Check the state yourself
```
git pull --rebase && pytest                                   # must pass
python -m wallet_linking.ledger recent 3 ; python -m wallet_linking.ledger claims
python scripts/verify_rqa_locked_test_run.py --window test    # E-034 (needs the git-ignored data/derived/verify_rqa_run_*_test.parquet)
python scripts/verify_rqa_test_secondary.py --quick           # E-036
```
Every result has its own `verify_*` script (named in its register entry); they read git-ignored intermediates in `data/derived/`, so on a fresh machine rebuild the data first (`docs/GETTING_STARTED.md`).
