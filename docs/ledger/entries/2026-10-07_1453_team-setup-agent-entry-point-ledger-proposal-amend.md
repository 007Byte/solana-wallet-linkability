# Team setup: agent entry point, ledger, proposal amendments, brief refresh

- **When:** 2026-10-07 14:53
- **Who:** Walker + Claude Code
- **Task:** team-setup
- **Commits:** committed locally together with this entry (see `git log`); not pushed at the time of writing

## What changed
- `CLAUDE.md` (read automatically by Claude Code) and `AGENTS.md`: start and end of session routine, hard rules, method rules, repo map and reuse map.
- `docs/LEDGER.md` (claims table and state snapshot), `docs/ledger/entries/` (six backfilled entries covering 4-7 Oct), `src/wallet_linking/ledger.py` (`recent`, `claims`, `new`).
- `tests/test_no_seed_leak.py`: fails if any KOL seed address (full or 8-char prefix) is in a tracked text file; `tests/test_ledger.py`.
- Docs updated: `README.md`, `docs/KOL_SEEDS.md` (where the seeds live, sharing proposal), `docs/WORKING_AGREEMENT.md` (section 5, ledger and agents), `docs/TASKS.md` (new task W1-09), `docs/GETTING_STARTED.md`, `docs/PHASES.md` (decision D16).
- Proposal documents amended with **tracked changes** (author "Claude Code (for Walker)"): detailed plan v2 (25 revisions) and project overview v1 (8): an update block, plus inline corrections (compute default, MELT schema risk R1, schema open item). `docs/plan-documents/README.md` change log updated.
- Team brief refreshed to 7 Oct (KOL seed numbers, 26 tests, D16, next steps tied to task ids); still exactly 2 pages.

## How it was verified
- `pytest`: 26 passed (the seed-leak guard ran, it was not skipped).
- In Word: rejecting all tracked changes in a scratch copy restores the original plan and overview text exactly (47,387 and 11,340 characters); both files are valid Word files; every revision has the assistant as author.
- Brief rendered through Word: 2 pages. Ledger helper reads the entries and prints handoffs.
- **Not verified:** the Word files have not been reviewed by a person yet; the amended wording has not been checked by Ninad.

## State left behind
- Changes are committed locally and **not pushed**. KOL seed addresses exist only in `private/` on Walker's machine (git-ignored); an attempt to save them in a tracked file was blocked by the automated safety check, so decision D16 keeps them out of git.

## Handoff: next steps for whoever picks this up
- Walker: review the tracked changes in the two Word files (accept or reject each); decide how to give Ninad the seed files outside git (W1-09: the `private/` lists and `kol_registry.csv`); tell the assistant when to push.
- Ninad: read `CLAUDE.md` and `docs/LEDGER.md`, run `python -m wallet_linking.ledger recent 5`, then onboard (W1-02) and review the built code (W1-03).
- Both: agree the evaluation spec and pre-registration (G0), fix the weekly sync slot, then deny-list, null model and B0 (Week 2).

## Do not redo
- Do not try to commit seed wallet addresses or saved leaderboard pages; do not search for who owns a KOL wallet or for their associates.
- The proposal amendments are already in the Word files; do not re-run them (it would duplicate the tracked changes).

## Open questions
- How will the seed files be shared with Ninad (direct file transfer is proposed)?
- Should the accepted amendments later be folded into the plan text, or kept as tracked changes until review?
