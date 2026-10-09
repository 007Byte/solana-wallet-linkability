# Proposal cut to 3 pages (requirement is 2 to 3 pages)

- **When:** 2026-10-09 12:41
- **Who:** Walker + agent
- **Task:** SUBMISSION-3P
- **Commits:** (none yet)

## What changed
Walker corrected the length requirement: the proposal must be **2 to 3 pages**, not 3 to 5. The 5-page submission version (v8) was rebuilt as `Project_Proposal_submission_v9_3pages.docx` and `.pdf`
(proposal folder): exactly 3 pages including references, the third about 87% full; 10.5 pt body, 8.5 pt tables, 0.8 in side margins. v8 (5 pages) and v7 (9 pages) remain as the longer versions.

- **Kept:** every section of Walker's original draft (Introduction / Research Questions with the hypothesis, What Is New, General Approach in five steps, Design Commitments, Scope Limits, Evaluation Metrics, Timeline, Division of Work, Ethics and Data Handling) plus the AI disclosure and five references.
  The key numbers are inline: 45,609 tokens, 218.5 million trades, 7.0 million wallets, 175 seeds, 142 in MELT, 71, 84 and 50 anchors, 518 deny-listed accounts, 823,953 pairs.
- **Cut from v8:** Table 1 (dataset at a glance) and its later-sources row (numbers folded into the text); design commitments shortened; the fuller null-model and early-entry wording; most of the preliminary observations (kept: 4,716 wallets on 5+ events, median lead time 148 s and 81 s, the overlap of about 4.5 KOLs per recurring wallet and what it implies; dropped: 15,069 and 1,161, the 156 and 97% figures, and the first-ten-buyer share);
  the metrics table went from six rows to five; ethics merged into one paragraph; the first AI prompt shortened with an ellipsis (both quotes are exact substrings of Walker's messages).

## How it was verified
- Page count and layout in Word, page images viewed; numbers cross-checked against the result files; scan for leftover brackets, repo paths and UK spellings (none). NOT verified: the professor's guide, reference [3] on the ACM page, and whether the professor requires a minimum font size (this version is dense).

## State left behind
- If a larger font or wider margins are required, the next cuts in order are: Design Commitments, the preliminary-observations paragraph, the detail of the five Statistical analysis sentences, and the URLs in reference [5].
- Still open: the LLM component is stretch only (the course slides say projects should experiment with LLMs); the repo documents are not yet aligned with the proposal; nothing is pushed.

## Handoff: next steps for whoever picks this up
- After Walker's review: align PLAN_v3, PHASES, TASKS, PREREGISTRATION and the team brief with the submitted proposal; copy the final proposal into `docs/plan-documents/`; decide on pushing.

## Do not redo
- Do not add content back without removing something; the page budget is 3. Longer detail lives in `docs/LIVE_ARCHITECTURE.md`, `docs/DATA_SOURCES.md`, `docs/PRIOR_WORK.md` and the 9-page v7.

## Open questions
- Is 10.5 pt acceptable to the professor? Does the LLM comparison stay stretch?
