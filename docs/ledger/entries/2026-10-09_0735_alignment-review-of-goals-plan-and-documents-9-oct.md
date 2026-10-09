# Alignment review of goals, plan and documents (9 Oct)

- **When:** 2026-10-09 07:35
- **Who:** Walker + agent
- **Task:** REVIEW
- **Commits:** (none yet)

## What changed
Walker asked for a review of every planning document against the goals, what is doable, and the framing that this project proves the building blocks for a later
live phase, so that nothing is lost before the course proposal is finalised. Documents read in full: PLAN_v3, PHASES, TASKS, EVAL_SPEC, PREREGISTRATION,
WORKING_AGREEMENT, detailed plan v2 (all sections), KOL_SEEDS, README, TEAM_BRIEF source, and the proposal.

**Consistent across documents (no change needed):** the title, umbrella question and RQ-a/b/c; the floor as the protected result; the ethics rules (wallets only, pseudonymised
KOLs, no names, method not tool); gates G0 to G-FREEZE and the schedule to 1 Dec and 15 Dec; WalletLM as a gated comparison; the compute default (Mac, decided at G5).

**Found lost, stale or contradictory, and fixed in this commit:**
1. No document stated the building-blocks framing or what the live phase still has to do. Added `PLAN_v3.md` section 0 (nine blocks with status, plus what is NOT proven), decision D18,
   README scope paragraph, a Detailed Plan v2 amendment block (tracked changes), and a line in the team brief and proposal.
2. Plan v2's bake-off tests 1, 2, 3, 5, 6 and 8 (live and outside-MELT data) were on no task list. Recorded as a "Live-phase prerequisites" table in `TASKS.md`; deliberately not run.
3. Bake-off test 7 (terms of use of Kolscan and GMGN) was never done although we use a Kolscan page and its Wayback copies. New task W2-10; `KOL_SEEDS.md` states it plainly.
4. G1 passes only on synthetic data: new task W2-11 (real-data lookahead audit).
5. The swap tier collapses after the deny-list (D17): new task W2-12 and an open item in the spec.
6. Phase status was dated 4 Oct; weekly log empty; hours never logged, so the tempo check (W2-05) has no data. Updated `PHASES.md`; the hours gap is stated as a blocker.
7. Decision numbering clashed (D16 reused in W1-06, "next is D16" in the working agreement). Fixed (next is D19).
8. EVAL_SPEC did not mention the deny-list, template filter, the features actually built, or the exploratory proxy tests; PREREGISTRATION did not disclose them. Both updated to v0.2; an "open decisions for G0" list added.
9. Working agreement ownership table did not list the new modules or scripts. Updated.
10. Proposal: the importer claim now says "subject to its terms of use"; AUPRC added to the metrics row.
11. Team brief rebuilt (still exactly 2 pages) with the 9 Oct status, framing and new findings. The Overview v1 Word document was NOT changed: it is a 6-page document and one added sentence makes it 7.

## How it was verified
- `pytest`: 52 pass (the seed-leak guard ran). Word documents validated with the docx validator against the previous version; amended Detailed Plan opens in Word (29 to 30 pages) with the new paragraphs tracked.
- Proposal clean copy: 5 pages, no tracked changes. Brief: 2 pages (Word page count) and checked visually.
- NOT verified: that every statement in the older Word plan still matches the code (the plan is long; only the amendment block and the sections named above were reviewed against the repo).

## State left behind
- All document edits are committed locally and not pushed. The OneDrive "Project_Proposal_clean.docx" could not be overwritten (it was locked, probably open in Word); the update is saved as `Project_Proposal_clean_v2.docx`.

## Handoff: next steps for whoever picks this up
- Decisions Walker still owes (see `PREREGISTRATION.md` "To settle together at G0"): the swap tier, the confirmatory activity floor, whether the template filter applies to every confirmatory run, a size-only comparison for B2, and the terms-of-use outcome.
- Ninad: onboarding, review of the deny-list, template filter and ablation scripts, sign G0.
- Week 1 tasks W1-01 to W1-09 are all still `Todo` on the day Week 1 ends; start the hours log now.

## Do not redo
- Do not re-read the whole plan to rediscover these gaps; this entry lists them. Do not add the live-phase tests to this project's scope without a decision (D18).

## Open questions
- Does the course proposal need the live-phase roadmap in more detail than one paragraph? Not asked of the professor.
