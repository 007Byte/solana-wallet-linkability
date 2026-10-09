# Repo aligned with the submitted proposal; v7 uploaded

- **When:** 2026-10-09 13:14
- **Who:** Walker + agent
- **Task:** ALIGN
- **Commits:** (none yet)

## What changed
Walker asked to align the repo documents with the submitted proposal (a quick snapshot for the professor), upload the detailed v7 as the reference, update the other documents, and push (explicit instruction to push).

- **Uploaded:** `docs/proposal/` with `Project_Proposal_detailed_v7.docx/.pdf` (9 pages, the reference version, not for submission), `Project_Proposal_3page.docx/.pdf` (Walker's edited version, the one sent to Ninad; PDF regenerated from the docx) and a README with status and a change log.
- **Decisions recorded** (`docs/PHASES.md`): **D22** H1 (RQ-b) is the primary hypothesis and its outcome is never cut; RQ-a validates the method; the WalletLM comparison and the collector checks S1, S2, S3, E1 are stretch work (supersedes D20 and floor-first in D15); cut order stretch first, then RQ-c. **D23** snapshot policy (collect snapshots dated before each window where they exist, else report by snapshot date). Next is D24. Gate G-FLOOR is now G-H1; G5 only if WalletLM runs.
- **Documents aligned:** `PREREGISTRATION.md` (v0.3: hypotheses renumbered to match the proposal, old to new H1 to H2, H2 to H4, H3 to H1, H4 to H3; gates; cut rules; open decisions), `EVAL_SPEC.md` (v0.4), `PLAN_v3.md` (section 0, scope, schedule, risks), `PHASES.md`, `TASKS.md` (the proposal's timeline, stretch heading, W2-16 to W2-18),
  `WORKING_AGREEMENT.md`, `LIVE_ARCHITECTURE.md` (next-phase design, checks are stretch), `KOL_SEEDS.md` and `DATA_SOURCES.md` (snapshot policy), `README.md`, `CLAUDE.md`, `LEDGER.md` snapshot, the 2-page `TEAM_BRIEF` (rebuilt, exactly 2 pages) and the Detailed Plan Word document (second tracked 9 Oct amendment).

## How it was verified
- Strict find-and-replace with assertions (no silent skips); a re-scan for leftover "floor" wording and old hypothesis labels outside the append-only ledger; the brief checked at exactly 2 pages in Word and by eye; the Word amendment validated against the previous version; `pytest` (52 pass, includes the seed-leak guard).
- NOT verified: that Ninad agrees with the alignment (the repo now follows the proposal he is reviewing); that `docs/ledger/entries/` older entries and `results/kol_anchored_test.md` still say "H3" (append-only or script-generated; the numbering note in `PREREGISTRATION.md` maps old to new).

## State left behind
- **Length problem found:** Walker's edited 3-page file sets every run to 12 pt and then measures **4 pages** in Word (the 10.5 pt build was exactly 3). The requirement is 2 to 3 pages. Task W2-18: confirm the font-size rule or cut about a quarter of the words.
- Other open items in the proposal: reference [3] to confirm on the ACM page; the "As of 9 October" date line; the LLM comparison is stretch only although the course slides ask projects to experiment with LLMs.

## Handoff: next steps for whoever picks this up
- Walker: resolve W2-18 and submit after Ninad's review (W2-16); human-subjects confirmation (W2-17); terms-of-use review (W2-10); earlier snapshots (W2-13).
- Ninad: review the proposals, then the deny-list, template filter and ablation; sign G0.

## Do not redo
- Do not renumber hypotheses again; the mapping is in `PREREGISTRATION.md`. Do not put numeric support thresholds in the proposal (D21).

## Open questions
- Is a smaller font allowed in the 3-page proposal? Does the LLM comparison stay stretch?
