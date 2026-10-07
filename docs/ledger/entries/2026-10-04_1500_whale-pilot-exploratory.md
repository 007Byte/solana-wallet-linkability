# Whale pilot (exploratory)

- **When:** 2026-10-04 15:00
- **Who:** Walker + Claude Code
- **Task:** P2 pilot
- **Commits:** 6275d29, c0ce3d2

## What changed
- `scripts/whale_case_studies.py`: nine wallets (top 5 by total swap gain, and top 5 among wallets with 10-300 tokens; one had no usable events). For each, its 5 largest gains where it was not the first buyer; who entered earlier; compared with 1,000 redraws of tokens (global and within plus or minus 3 days).
- Result: no wallet precedes any of them in 3 or more of 5 events; at most 2; two nominal p<0.05 do not survive correction. Low power (events at entry order 2-5 have only 1-4 predecessors). Three of the nine are KOL wallets (KOL_020, KOL_051, KOL_055).

## How it was verified
- Entry order and predecessors recomputed from raw files for 5 events: all match. After fixes (ties ranked with `rank()`, deterministic tie-breaks) three runs are byte-identical; conclusions unchanged.

## State left behind
- `results/whale_case_studies.md` regenerated; KOL wallets appear only as `KOL_nnn`.

## Handoff: next steps for whoever picks this up
- Superseded by the proper B0 pipeline with the null model and deny-list; reuse its permutation logic when writing `baselines/null_model.py`.

## Do not redo
- Re-running it for new conclusions (it is exploratory and low-powered).

## Open questions
- none
