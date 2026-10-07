# KOL seed lists cross-referenced with MELT

- **When:** 2026-10-07 14:35
- **Who:** Walker + Claude Code
- **Task:** W2-04 (partial)
- **Commits:** c0ce3d2, f325250, 8ab72c4, 4c35b83

## What changed
- Seed lists: today's public leaderboard page (50 wallets) and three archived snapshots (20 Feb, 8 Mar, 19 Mar 2025; 115, 115, 123 wallets), saved by Walker to OneDrive `Initial/LeadershipBoard_History` (those pages contain names: never put them in git). Addresses were read exactly from the saved pages' `/account/` links with a regular expression (`seeds/kol_import.py`).
- 175 distinct wallets; 142 are in MELT; 80 meet the per-wallet rule (100+ swaps and 50+ tokens); gate G-KOL needs 30. The 20 Feb 2025 board: 114 of 115 in MELT, 62 had 50+ tokens before that day. 104 wallets are on all three archived pages. Only 8 of today's 50 were on the Feb 2025 board.
- KOL anchor rule registered: 20+ tokens first bought per window (71 development, 84 validation, 50 locked test).
- Pseudonymous ids `KOL_001` to `KOL_175` in `private/kol_registry.csv`; `scripts/kol_overlap.py` writes `results/kol_overlap.md` (ids and counts only).

## How it was verified
- The overlap script reproduced the earlier numbers exactly; the archived lists agree with each other; a guard test confirms no seed address is in tracked files.

## State left behind
- **Seed addresses are only in `private/` on Walker's machine (git-ignored).** An attempt to save them in a tracked file was blocked by the automated safety check (7 Oct), so Ninad does not have them yet.

## Handoff: next steps for whoever picks this up
- Decide how Ninad gets the seed files (outside git). Confirm the G-KOL "go" in the weekly sync. Then deny-list, null model and B0, then the KOL-anchored pilot under H3 (exploratory until confirmed).

## Do not redo
- Do not search for a named KOL's wallet or for people associated with a KOL: out of bounds under D12. The assistant's web tool cannot reach archive.org; save pages by hand and import them locally.

## Open questions
- The timeframe (daily, weekly, monthly) shown on each archived page is not recorded.
