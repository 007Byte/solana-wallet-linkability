# Plan documents (Word)

The team's original plan documents, shared here so both of us can open and update them. **From now on the copies in this
folder are the master.** The originals in Walker's OneDrive
(`...CS6983/Research Proposal/Initial/`) are not live and must not be edited, so there is only one live version. Moving them
into an `Archived` subfolder there is pending (Windows currently blocks moves in that folder).

| File | What it is | Maintainer | Notes |
|---|---|---|---|
| `Transparency_Shadow_Detailed_Plan_v2.docx` | The working document: research design, evidence tiers, methods, architecture, phases, budget, risks, ethics, decisions log | Walker (either of us may update) | Dated 2 Oct 2026 |
| `Wallet_Identity_Project_Overview_v1.docx` | The 6-page project overview, companion to the detailed plan | Walker (either of us may update) | Dated 2 Oct 2026 |

## Archive (history only, do not edit)

| File | What it is |
|---|---|
| `archive/Transparency_Shadow_Project_Plan_v1.docx` | The earlier team plan from the morning of 2 Oct 2026 ("Wallet linking and early-entry co-movement around Solana influencers"). Superseded by detailed plan v2, which also lists the corrections made to the original proposal. Kept so the history is not lost. |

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
| 4 Oct 2026 | archive/Project_Plan_v1 | Walker | Earlier plan added as a read-only archive copy. OneDrive originals are frozen; moving them to `Initial/Archived/` is pending |
| 7 Oct 2026 | both | Claude Code (for Walker), tracked changes | Amendments since 2 Oct: an update block (plan v2 front matter; overview top), and inline corrections of outdated statements (compute default, MELT schema risk R1, schema open item). **Pending review**: accept or reject each change in Word (Review, Track Changes). Rejecting all restores the 2 Oct text exactly (verified). Current plan: `docs/PLAN_v3.md` |
| 9 Oct 2026 | Detailed_Plan_v2 | Claude Code (for Walker), tracked changes | New amendment block (9 Oct) after the 7 Oct block: project framing as building blocks for a later live system (D18), what is not proven here, deny-list and template filter, the swap-tier finding (D17), early exploratory results, items still open. The Overview was not changed: it is a 6-page document and one more sentence makes it 7 |
| 9 Oct 2026 | Detailed_Plan_v2 | Claude Code (for Walker), tracked changes | Second 9 Oct amendment: alignment with the submitted proposal (H1 primary, stretch work and cut order, flexible criteria and snapshot policy, pointer to `docs/proposal/`) |
