# Task board

Single source of truth for who is doing what. Rules are in `docs/WORKING_AGREEMENT.md`. Owners follow the roles in detailed
plan v2; **dates and the sync slot are proposals, adjust them in the first sync, then this is the rule.** Nothing is started
unless it is on this board. Status: `Todo`, `In progress`, `Blocked`, `Done`. Gate names are in `docs/PHASES.md`.

Today's date when written: Sun 4 Oct 2026. Week 1 starts Mon 5 Oct.

## Week 1 (5-11 Oct)

| ID | Task | Owner | Reviewer | Due | Done when | Status |
|---|---|---|---|---|---|---|
| W1-01 | Agree `EVAL_SPEC.md` and `PREREGISTRATION.md`: walk through together, settle the "starting point" parameters, fill in the agreement tables (gate G0) | Walker | Ninad | Fri 9 Oct | Both initialled and dated; any change logged in the deviations table | Todo |
| W1-02 | Onboard: clone, install, `pytest` shows 17 passed, get the data (`docs/GETTING_STARTED.md` Route A or B), reproduce the expected numbers | Ninad | Walker | Wed 7 Oct | Ninad confirms the expected numbers match, or lists the differences; he has read `CLAUDE.md` and `docs/LEDGER.md` and tried `python -m wallet_linking.ledger recent 5` | Todo |
| W1-03 | Pair-review `signals/`, `parse/pnl.py`, the verify scripts and `DATA_NOTES.md` | Ninad | Walker | Fri 9 Oct | Every concern is a PR comment or GitHub issue; Walker answers; "reviewed" noted here | Todo |
| W1-04 | Get a Solana Tracker API key; store it only in `private/` (no longer blocking: the archived leaderboard snapshots already cover Feb-Mar 2025; the key is only needed for other dates) | Walker | Ninad | Fri 9 Oct | One test call works; nothing committed | Todo |
| W1-05 | Fix the weekly sync slot and start the hours log | Both | | Mon 5 Oct | Slot written in `WORKING_AGREEMENT.md`; first hours entered in `PHASES.md` | Todo |
| W1-06 | Decide whether to file the optional Explorer request (free GPUs via the course) | Both | | Fri 9 Oct | Decision logged as D16 | Todo |
| W1-07 | Confirm the hand-off interfaces in `WORKING_AGREEMENT.md` section 2 | Both | | Mon 5 Oct | Confirmed or amended in that file | Todo |
| W1-08 | Move plan edits to the repo copies in `docs/plan-documents/`: Ninad confirms he can open and edit them; Walker stops editing the OneDrive originals | Both | | Wed 7 Oct | Ninad has opened both files from a fresh pull; first edit (if any) logged in that folder's change log | Todo |
| W1-09 | Decide how Ninad gets the KOL seed files (the `private/` lists and `kol_registry.csv`, outside git) and share them | Walker | Ninad | Fri 9 Oct | Ninad has the files in his own `private/`; `pytest` runs the seed-leak guard on his machine | Todo |

## Week 2 (12-18 Oct)

| ID | Task | Owner | Reviewer | Due | Done when | Status |
|---|---|---|---|---|---|---|
| W2-01 | `parse/denylist.py`: exchange accounts, Jito tip accounts, program and pool accounts, with tests | Ninad | Walker | Fri 16 Oct | Merged; tests pass; sources of each list documented | Todo |
| W2-02 | B0 candidate generation: per anchor, the wallets that entered earlier, per token, as of a window; output the `candidates` table | Ninad | Walker | Fri 16 Oct | Reproduces plausible early-buyer sets on a known token from a clean checkout; verify script added | Todo |
| W2-03 | `baselines/null_model.py`: permutation null, matched controls, Benjamini-Hochberg, with synthetic-data tests | Walker | Ninad | Fri 16 Oct | Merged; tests pass; planted-recurrence test is detected | Todo |
| W2-04 | KOL track: pull seeds, pseudonymise into `seeds/kol_seed.parquet`, overlap test against MELT, apply the G-KOL rule | Walker | Ninad | Sun 18 Oct | G-KOL go or no-go recorded in `PHASES.md` with the counts | In progress: lists imported and cross-referenced 7 Oct, criterion met; exploratory anchored test run on dev and validation 7 Oct (no support for H3); the go decision and the proper null-model version remain |
| W2-05 | Tempo check: compare logged hours with 10-20 h/week and decide cuts | Both | | Sun 18 Oct | Decision logged as D17 | Todo |

## Weeks 3-8 (detail added each Friday for the next week)

| Week | Planned deliverable (see `PLAN_v3.md` section 8) | Lead | Gate |
|---|---|---|---|
| 3 (19-25 Oct) | B1 graph heuristic; matched controls; validation numbers v1 | Ninad (B1), Walker (controls) | |
| 4 (26 Oct-1 Nov) | B2 classifier; held-out-signal protocol (`eval/heldout.py`); floor numbers on validation; WalletLM spike on the Mac | Ninad (B2, spike), Walker (protocol) | |
| 5 (2-8 Nov) | Floor on the locked test, once; WalletLM serialisation design | Walker, Ninad | G-FLOOR, G5 |
| 6 (9-15 Nov) | WalletLM train and score; RQ-c simulation; RQ-b if G-KOL passed | Ninad (M1), Walker (RQ-b, RQ-c) | |
| 7 (16-22 Nov) | Comparisons, cost per attribution, writing; code freeze Fri 20 Nov | Both | G-FREEZE |
| 8 (23-30 Nov) | Presentation prep (no work Thu 26 Nov); present Tue 1 Dec; report due Tue 15 Dec | Both | |

## Parked ideas and notes (not tasks; nothing here is started)

| Date | Idea or note | When to revisit |
|---|---|---|
| 4 Oct | **Project database.** A single DuckDB file (`data/melt.duckdb`) with named tables (tokens, wallets, pnl, the four edge tables, and a wallet-sorted `legs` table for instant wallet lookups), a one-page cheat sheet of queries, and a point-and-click front end (DBeaver, the DuckDB browser UI, or Tad). Estimated 1-2 hours. Not needed now: the Parquet files already answer lookups and filters through DuckDB in under a second for most questions (8 s for a wallet lookup across the 187.7M post-migration rows). A GUI can be pointed at the existing Parquet files today with no build. KOL seeds would stay out of it. | If we find ourselves running the same lookups often, or wallet lookups on the post-migration data become a bottleneck |
| 4 Oct | **Offensive vanity addresses.** A few wallet addresses contain offensive text. Results files show only 8-character prefixes of selected wallets, but check slides, screenshots and tables before showing any wallet address. | Before the 1 Dec presentation and any figure that lists wallets |
