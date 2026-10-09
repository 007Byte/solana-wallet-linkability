# Submission version of the proposal (5 pages)

- **When:** 2026-10-09 12:32
- **Who:** Walker + agent
- **Task:** SUBMISSION
- **Commits:** (none yet)

## What changed
Walker asked for the fine-tuned version for the professor only: 3 to 5 pages total, readable, with every section the guide requires, not a research paper. Built fresh (not by trimming v7) as
`Project_Proposal_submission_v8.docx` and `.pdf` in the proposal folder (v7 already existed as the full-detail 9-page version, so this is v8). 5 pages including references, the last about half full; 11 pt body, 9 pt tables, 0.9 in margins.

- **Sections** follow the section names of Walker's original draft (the professor's guide itself could not be read): 1 Introduction / Research Questions (with the hypothesis and decision approach), 2 What Is New, 3 General Approach (literature review, obtain, filter, extract the metadata, statistical analysis, Table 1 dataset at a glance), 4 Design Commitments (7), 5 Scope Limits, 6 Evaluation Metrics (table, early-entry measurement, base-rate null model, preliminary observations, proxy), 7 Timeline, 8 Division of Work, 9 Ethics and Data Handling, 10 AI Use Disclosure, References.
- **Kept out of the document, still in the repo:** the live architecture and the 15 building blocks (`docs/LIVE_ARCHITECTURE.md`), the long now-and-later sources table (`docs/DATA_SOURCES.md`, one row left in Table 1), the WalletLM design table (`docs/PLAN_v3.md`), the appendix of stretch checks (two lines in 3 and 7), the ten commitments (seven kept).
- Source of the generator: `C:\Users\yturb\AppData\Local\Temp\team_brief\proposal_submission.js` (docx-js); it is outside the repo on purpose.

## How it was verified
- Page count and layout checked in Word and by viewing every page; every number cross-checked against `results/dataset_summary.md`, `early_entry_profile.md`, `denylist_summary.md`, `null_power_check.md`; scanned for leftover brackets, repo paths and UK spellings (none).
- NOT verified: the professor's guide (unreadable here), that reference [3] matches the ACM page, and that the structure satisfies every guide requirement.

## State left behind
- Open risk: the course slides say projects "should also experiment with LLMs"; in this version the language-model comparison is stretch only (as in Walker's v5), so the LLM requirement rests on stretch work. Walker to decide whether a minimal LLM experiment moves into the core.
- The repo still differs from the proposal on the protected result (RQ-b versus the RQ-a floor) and on the status of the collector checks; not yet aligned.

## Handoff: next steps for whoever picks this up
- After Walker's review: align PLAN_v3, PHASES, TASKS, PREREGISTRATION and the team brief with the submitted proposal; copy the final proposal into `docs/plan-documents/`; decide on pushing.

## Do not redo
- Do not grow the submission past 5 pages; add detail to the repo documents instead.

## Open questions
- Does the LLM component stay stretch? Is "As of 9 October" the right date at submission?
