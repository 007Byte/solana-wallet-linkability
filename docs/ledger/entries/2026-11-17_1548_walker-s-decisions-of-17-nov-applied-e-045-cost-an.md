# Walker's decisions of 17 Nov applied: E-045 cost and E-046 by-source run, hand-off folder removed, paper draft v1 markers answered

- **When:** 2026-11-17 15:48
- **Who:** Walker + agent
- **Task:** M11
- **Commits:** (none yet; left for Walker's review)

## What changed
- `git pull --rebase` brought Ninad's four H4 commits of 16 Nov; the rebase of the draft v1 commit stopped because the PDF was open in a viewer, and was finished once it was closed (all draft files byte-identical to the original commit; a safety branch `draft-v1-safety` points at the original commit `5b6cafa`).
- Decisions recorded as D68 (Walker, 17 Nov): cost (X-45) and by-source (X-47) measured; hand-off folder removed (option B); terms of use reviewed (W2-10); not human-subjects research (W2-17); prompts not exported (W2-32); distinctiveness into the paper body.
- **E-045** (`scripts/linking_cost.py`, `results/linking_cost.md`): transfer cell of configuration C, development, 110,000 pairs: 39.1 s end to end on the laptop (0.36 ms per pair), 9.49 GB peak memory, 0 API calls; the first run (cold cache) 68.9 s. The first run printed 0.00 GB peak memory (a Windows API call without declared types); fixed and rerun; both runs are in the exploration log.
- **E-046** (`scripts/h1_by_source.py`, `results/h1_by_source.md`): the H1 deficit appears for the seeds of every list; on the 20 Feb 2025 board -0.202 (-0.283, -0.122), only on later lists -0.115 (-0.221, -0.010), difference -0.087 (-0.219, +0.043).
- **E-001 addendum** (`scripts/pnl_token_coverage.py`, `results/pnl_token_coverage.md`): the 20 tokens without a SOL-moving row (only `zero` rows, four also `transfer` rows) explain 45,609 against 45,589; the PnL table holds 45,593.
- `docs/ninad_handoff/` removed from the tip (every file had an identical copy in `private/` or `data/derived/`, sha256 checked); CLAUDE.md, `.gitignore`, STATUS and the docs index updated. The files remain in the git history.
- Terms-of-use review written into `docs/KOL_SEEDS.md` from the saved copies in `Terms_of_use/` (untracked).
- **Paper Version 2** in a new folder `docs/paper_draft/draft_v2/` (`paper_draft_v2.docx`, `paper_draft_v2.pdf`, 16 pages; draft v1 left unchanged in `draft_v1/`; Walker, 17 Nov: label it Version-2), built from draft v1 with these changes: author e-mails; the 20-token gap explained; new Sections 5.6 (by leaderboard list, E-046), 6.7 (distinctiveness, moved from Appendix E) and 6.8 (cost of linking, E-045); H4 sentence; planned-and-not-done; hindsight limitation; seed history (folder removed); terms of use with the Internet Archive cited as new reference [8] (references renumbered); ethics determination; prompts marker removed; CRediT draft; evidence index now 46 entries; the artifacts sentence corrected (X-27 was found from the first model's swap result).
- Build: `docx` 9.5.1 installed outside the repo (the earlier copy had been cleaned up); `postprocess.py` made to work when the library omits `w:defaultTabStop` (adds Word's default 720 first).

## How it was verified
- `scripts/verify_h1_by_source.py`: 9 checks pass (E-016 reproduced; every count, mean, interval and the difference recomputed independently); `--corrupt` detected.
- `scripts/verify_linking_cost.py`: 12 checks pass (table equals the run record; features equal the saved E-027 features for all 110,000 pairs, largest difference 1.6e-14); `--corrupt` detected.
- `pytest`: 96 passed (seed-leak guard included). The rebuilt `.docx` has no TODO, no British spelling, no address-like string; five CHECK markers remain.

## State left behind
- Committed as "Version-2" (Walker, 17 Nov); before that uncommitted: register, D68, TASKS, KOL_SEEDS, STATUS, CLAUDE.md, `.gitignore`, docs index, results README, three new results files, five new scripts, the hand-off folder deletion, the exploration log rows, the paper draft files. Nothing pushed.

## Handoff: next steps for whoever picks this up
- Walker reviews the draft and the changes, then commit; push only on his word.
- Remaining markers: freeze (M10), Ninad's X-21 sign-off, public-release plan (new repository without history: Walker to confirm), CRediT confirmation, evidence-table classes.

## Do not redo
- Do not rerun `linking_cost.py` or `h1_by_source.py` to refresh numbers: the logged runs are the results.

## Open questions
- Whether to tell the instructor about the X-41 override (W2-17 part).
- Whether any public release is a new repository built from a snapshot without history.
