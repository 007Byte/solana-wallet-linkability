# Live architecture designed top-down; building blocks derived from it

- **When:** 2026-10-09 11:39
- **Who:** Walker + agent
- **Task:** LIVE-ARCH
- **Commits:** (none yet)

## What changed
Walker pointed out that we never designed the live architecture, so we could not know which building blocks are critical; the earlier "nine blocks" table had been written backwards from what was already built.
Designed top-down together, in three answers from Walker:
1. The product needs a **collection and scraping component**, one storage structure and CPU analysis, because powerful GPUs are not available long-term; collection is live, analysis is lagged.
2. The semester must still be valuable research: **prove the phenomenon exists** (the motivation for live collection), plus small feasibility checks that the collector can feed the pipeline.
3. Coverage should **follow the KOL leaderboards all day** (they already filter the big movers) instead of tracking individual coins, then analyse afterwards.

- **New:** `docs/LIVE_ARCHITECTURE.md` (product definition, coverage strategy, components C1 to C15, storage layout, blocks B1 to B15 with criticality and how each is proven, proof plan P1 to P4, cut rules, risks, open decisions).
- **Changed:** `PLAN_v3.md` section 0 replaced; `PHASES.md` D18 reworded, D19 (live design principles) and D20 (four feasibility checks in scope) added, next is D21; `TASKS.md` gained W2-15 and a feasibility-check table (S1 parser fidelity, S2 leaderboard capture, S3 intake completeness, E1 collector-view sufficiency);
  `EVAL_SPEC.md` section 8.5a (E1); `README.md` scope.
- **Proposal v4** (`Project_Proposal_clean_v4.docx`, 12 pages): scope paragraph, live-architecture paragraph, Table 3 rebuilt as 15 blocks derived from the architecture, coverage strategy, P1 to P4, timeline and division updated.

## How it was verified
- Design only plus documentation; no new numbers. The proposal validates and has no tracked changes in the clean copy. Counts in the architecture ("about 4 of 15 built") are my own tally from the ledger and `docs/LEDGER.md`, not a script.
- NOT verified: that the free tiers can support S1 to S3 (Helius availability is unconfirmed), that any leaderboard permits scraping, and that a control sample is enough for the base rates; E1 is the test for the last.

## State left behind
- The three blocks that decide whether the product can exist are unproven: B4 parser, B3 collector completeness, B7 base-rate store. B7 can be proven on MELT; B3 and B4 need the live route.
- Important design consequence: because the collector follows leaderboards instead of the whole market, the null model needs a control sample and on-demand backfill. E1 tests whether that restricted view reproduces full-market results on MELT.

## Handoff: next steps for whoever picks this up
- Ninad: read `docs/LIVE_ARCHITECTURE.md`, challenge the blocks, criticality and pass criteria (W2-15). Walker: terms-of-use review (W2-10) before any scraper; save more Wayback snapshots (W2-13).
- Decide the open items in section 9 of the architecture (snapshot interval, control-sample size, free tier versus a paid month, where the collector runs).

## Do not redo
- Do not rebuild the blocks list from what exists; extend `LIVE_ARCHITECTURE.md` instead. Do not start a scraper before the terms-of-use review.

## Open questions
- Is a leaderboard-driven collector enough to estimate base rates? That is the E1 question and may need a larger control sample.
- Who runs the long-term collector, and on what machine?
