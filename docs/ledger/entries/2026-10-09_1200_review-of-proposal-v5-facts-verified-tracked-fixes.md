# Review of proposal v5: facts verified, tracked fixes, decisions D1 to D3

- **When:** 2026-10-09 12:00
- **Who:** Walker + agent
- **Task:** V5-REVIEW
- **Commits:** (none yet)

## What changed
Walker produced `Project_Proposal_clean_v5.docx` (restructured: hypothesis and decision criteria, power analysis, snapshot-dating issue, references, appendices) and asked for a final review.
Walker also decided: **hourly leaderboard snapshots as the starting point** and **a small always-on machine** for the collector (recorded in `docs/LIVE_ARCHITECTURE.md` section 9); **do not push yet**.

- **Verified against our data and the web:** MELT reference [1] (title and authors correct); reference [3] is *Matching Accounts on Blockchain via Pseudo Fine-tuning of Language Models*, Hu, Huang, Ilhan, Tekin, Eisenhauer, Loper, Liu, ACM TIST 17(1), 2026
  (identified through a secondary web index; confirm on the ACM page); the three Wayback URLs; the "156" figure is the MEDIAN number of wallets recurring on 5+ events per anchor (not distinct wallets divided by anchors); the "12%" is the share of all swap wallets with any of the four links (11.9%), but among the candidates it is 23.7%.
- **New script and result:** `scripts/null_power_check.py`, `results/null_power_check.md` (development window, descriptive): 823,953 (anchor, candidate) pairs; Benjamini-Hochberg can flag a pair only with 24 shared events all 'before' at r0 = 0.5 (14 at 0.3, 8 at 0.1); median 77 events per anchor; options a, b, c for D1 sized.
- **Tracked fixes on top of v5** (`Project_Proposal_v5_reviewed.docx`, author Claude, validated): anchor definition (20+ tokens first bought and 5+ events, not "20 such tokens"), the 156 wording, template-filter similarity measure, reference [3] and [5] filled, ethics wording (professor's approval; no human subjects), two real prompts proposed,
  a sentence that all snapshots post-date the development and validation windows, the real power numbers, hourly collector. D1, D2 and D3 are untouched.
- **Repo fixes:** the claim that snapshots were "documented during the data's period" was wrong for two reasons: 8 and 19 Mar are after the data ends and 20 Feb is inside the locked-test window; and all of them post-date the development and validation windows, so anchors picked from them are selected on later success. Corrected in `DATA_SOURCES.md`, `PLAN_v3.md`, `KOL_SEEDS.md`; W2-13 now asks for snapshots dated BEFORE each window. New open items in `PREREGISTRATION.md` (D1, D2, D3, naming and priority). `PRIOR_WORK.md` title fixed. `EVAL_SPEC.md` section 8.3a added.

## How it was verified
- Power numbers come from the script on development data (anchors: seed wallets with 20+ tokens first bought in the window, 5+ events; candidates: before an anchor at least once, deny-listed accounts and creators removed). Reference [1] checked against arXiv; [3] only through a web index; URLs from the original conversation.
- NOT verified: that the authors read the cited papers (a statement for Walker to confirm; this agent read Luo et al. only through a summarising fetch); the TIST title and author list against the ACM page; Luo et al.'s numbers.

## State left behind
- v5 changes two things the repo still says otherwise: (1) RQ-b is the primary result and "the H1 decision is never cut", while the repo protects the RQ-a floor above everything and uses "H1" for the floor; (2) the four feasibility checks and the live architecture, data-source and LLM tables are stretch or dropped in v5, while decision D20 puts the checks in scope. The repo has NOT been changed to match v5 until Walker confirms.
- Not pushed. Local commits ahead of origin.

## Handoff: next steps for whoever picks this up
- Walker decides D1, D2, D3 and the two realignment questions; then update PREREGISTRATION, PLAN_v3, PHASES, TASKS, TEAM_BRIEF to the chosen framing.
- Walker saves earlier Wayback snapshots (W2-13); Ninad reviews EVAL_SPEC sections 8.3 to 8.3a.

## Do not redo
- Do not re-derive the 156, 12% and 23.7% figures; they are explained above. Do not choose D1 to D3 from validation or locked-test results.

## Open questions
- Which result is the protected one: the RQ-b hypothesis (v5) or the RQ-a floor (repo)? Are the live-architecture material and the feasibility checks kept as appendices or dropped from the proposal?
