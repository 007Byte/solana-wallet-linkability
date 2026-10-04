# Plan documents (Word)

The team's original plan documents, shared here so both of us can open and update them. **From now on the copies in this
folder are the master.** The files in Walker's OneDrive (`...CS6983/Research Proposal/Initial/`) are the starting point and should
not be edited any more, so there is only one live version.

| File | What it is | Maintainer | Notes |
|---|---|---|---|
| `Transparency_Shadow_Detailed_Plan_v2.docx` | The working document: research design, evidence tiers, methods, architecture, phases, budget, risks, ethics, decisions log | Walker (either of us may update) | Dated 2 Oct 2026 |
| `Wallet_Identity_Project_Overview_v1.docx` | The 6-page project overview, companion to the detailed plan | Walker (either of us may update) | Dated 2 Oct 2026 |

How these relate to the rest of `docs/`: `PLAN_v3.md` records what changed after 2 Oct (compute default, KOL decisions D12-D15,
what we learned from the data). Where plan v2 and `PLAN_v3.md` differ, the decisions log in `docs/PHASES.md` and `PLAN_v3.md`
are current. Update the Word documents when a change should live in the plan itself, and add a row to the change log below.

## How to edit a Word file in git (read this once)

Word files are binary, so git cannot merge two people's edits to the same file.

1. `git pull` before you open the file.
2. Say in your chat or sync which file you are editing. **One editor per file at a time.**
3. Turn on Track Changes for substantive edits, so the other person can see what changed.
4. Keep the file name unchanged (git history keeps the old versions). Do not add `_final`, `_new` or your initials to the name.
5. Commit and push soon after you finish, with a message that says what changed
   (for example `Detailed plan: update budget table`). Add a row to the change log below.
6. If you both edited the same file by accident, do not try to merge in git. Open both copies in Word, use
   Review, then Compare, to combine them into one file, and commit that.

## What must never go in these documents

No names or handles of influencers, no wallet-to-person mappings, no API keys or credentials (see the ethics rules in
`docs/WORKING_AGREEMENT.md`). The documents may name the team and the course.

## Change log

| Date | File | Who | What changed |
|---|---|---|---|
| 4 Oct 2026 | both | Walker | Copied into the repo unchanged from OneDrive (identical bytes) |
