# Task board

Single source of truth for who is doing what. Rules are in `docs/WORKING_AGREEMENT.md`. Owners follow the roles in detailed
plan v2; **dates and the sync slot are proposals, adjust them in the first sync, then this is the rule.** Nothing is started
unless it is on this board. Status: `Todo`, `In progress`, `Blocked`, `Done`. Gate names are in `docs/PHASES.md`.

Today's date when written: Sun 4 Oct 2026. Week 1 starts Mon 5 Oct. **Status review 9 Oct: all Week 1 tasks except the ones noted below are still `Todo`; they need Ninad and both of us in a sync.**

## Week 1 (5-11 Oct)

| ID | Task | Owner | Reviewer | Due | Done when | Status |
|---|---|---|---|---|---|---|
| W1-01 | Agree `EVAL_SPEC.md` and `PREREGISTRATION.md`: walk through together, settle the "starting point" parameters, fill in the agreement tables (gate G0) | Walker | Ninad | Fri 9 Oct | Both initialled and dated; any change logged in the deviations table | Treated as agreed informally (D24); initials blank; the H1 design is frozen in tags (D28 to D37); Ninad approved the decisions per Walker (D31) |
| W1-02 | Onboard: clone, install, `pytest` shows 17 passed, get the data (`docs/GETTING_STARTED.md` Route A or B), reproduce the expected numbers | Ninad | Walker | Wed 7 Oct | Ninad confirms the expected numbers match, or lists the differences; he has read `CLAUDE.md` and `docs/LEDGER.md` and tried `python -m wallet_linking.ledger recent 5` | Todo |
| W1-03 | Pair-review `signals/`, `parse/pnl.py`, the verify scripts and `DATA_NOTES.md` | Ninad | Walker | Fri 9 Oct | Every concern is a PR comment or GitHub issue; Walker answers; "reviewed" noted here | Todo |
| W1-04 | Get a Solana Tracker API key; store it only in `private/` (no longer blocking: the archived leaderboard snapshots already cover Feb-Mar 2025; the key is only needed for other dates) | Walker | Ninad | Fri 9 Oct | One test call works; nothing committed | Todo |
| W1-05 | Fix the weekly sync slot and start the hours log | Both | | Mon 5 Oct | Slot written in `WORKING_AGREEMENT.md`; first hours entered in `PHASES.md` | Todo |
| W1-06 | Decide whether to file the optional Explorer request (free GPUs via the course) | Both | | Fri 9 Oct | Decision logged in `docs/PHASES.md` | Todo |
| W1-07 | Confirm the hand-off interfaces in `WORKING_AGREEMENT.md` section 2 | Both | | Mon 5 Oct | Confirmed or amended in that file | Todo |
| W1-08 | Move plan edits to the repo copies in `docs/plan-documents/`: Ninad confirms he can open and edit them; Walker stops editing the OneDrive originals | Both | | Wed 7 Oct | Ninad has opened both files from a fresh pull; first edit (if any) logged in that folder's change log | Todo |
| W1-09 | Decide how Ninad gets the KOL seed files (the `private/` lists and `kol_registry.csv`, outside git) and share them | Walker | Ninad | Fri 9 Oct | Ninad has the files in his own `private/`; `pytest` runs the seed-leak guard on his machine | Todo |

## Week 2 (12-18 Oct)

| ID | Task | Owner | Reviewer | Due | Done when | Status |
|---|---|---|---|---|---|---|
| W2-01 | `parse/denylist.py`: exchange accounts, Jito tip accounts, program and pool accounts, with tests | Ninad | Walker | Fri 16 Oct | Merged; tests pass; sources of each list documented | Draft built 9 Oct by Walker + agent (hub rule + exchange list, tests, independent check); awaits Ninad's review; no curated Jito or program list yet |
| W2-02 | B0 candidate generation: per anchor, the wallets that entered earlier, per token, as of a window; output the `candidates` table | Ninad | Walker | Fri 16 Oct | Reproduces plausible early-buyer sets on a known token from a clean checkout; verify script added | Done 9 Oct (D39, D40) as the RQ-a pair baseline of `EVAL_SPEC.md` 6.1 (the per-anchor candidate table of the original wording was replaced by the H1 matched-placebo design): `baselines/b0.py`, `scripts/b0_dev_read.py`, `results/b0_dev_read.md` (dev, exploratory), independently verified; B0 is weak (AUC 0.56 to 0.62; activity-only is stronger) and its AUC is a coverage effect (`results/b0_covered_only.md`); awaits Ninad's review |
| W2-03 | `baselines/null_model.py`: permutation null, matched controls, Benjamini-Hochberg, with synthetic-data tests | Walker | Ninad | Fri 16 Oct | Merged; tests pass; planted-recurrence test is detected | Todo |
| W2-04 | KOL track: pull seeds, pseudonymise into `seeds/kol_seed.parquet`, overlap test against MELT, apply the G-KOL rule | Walker | Ninad | Sun 18 Oct | G-KOL go or no-go recorded in `PHASES.md` with the counts | G-KOL GO recorded by Walker 9 Oct (D38): criterion met (80 wallets against 30); the KOL track ran as H1 on all three windows (D34, D37). Done |
| W2-05 | Tempo check: compare logged hours with 10-20 h/week and decide cuts | Both | | Sun 18 Oct | Decision logged in `docs/PHASES.md`; needs the hours log (W1-05) | Todo |
| W2-06 | Pseudo-pair linkability test (behaviour only): same-wallet halves matched among thousands of candidates, dev train and validation evaluation | Walker | Ninad | Fri 16 Oct | Result file generated by script; inputs verified against raw trades; tests pass | Done 7 Oct (proxy result in `results/pseudopair_linkability.md`; transfer to cross-wallet pairs is the next step) |
| W2-07 | Pseudo-pair transfer test: same-wallet model scores cross-wallet linked pairs vs co-trader pairs (validation window) | Walker | Ninad | Fri 16 Oct | Result file generated by script; swap and transfer labels recomputed independently; tests pass | Done 8 Oct (`results/pseudopair_transfer.md`; bot filter and locked test pending) |
| W2-08 | Template-bot filter: flag wallets whose style is shared by many unrelated wallets; rerun the transfer test with it | Walker | Ninad | Fri 16 Oct | Filter flags a sensible minority; transfer test rerun; tests pass | Done 9 Oct: v1 failed (flags 95%); v2 (densest 10%) built; transfer result holds with it (`results/pseudopair_transfer_templates.md`); awaits Ninad's review |
| W2-09 | Feature ablation of the behaviour-only signal (7 groups; transfer AUC and same-wallet top-1) | Walker | Ninad | Fri 16 Oct | Result file generated by script; design fixed in advance | Done 9 Oct (`results/feature_ablation.md`: trade size carries most of the transfer; funding-amount confound untested) |
| W2-10 | Terms-of-use review of the leaderboard source(s) (Kolscan, GMGN) and of using archived copies; record the outcome in `docs/KOL_SEEDS.md`. Plan bake-off test 7, never done | Walker | Ninad | Fri 16 Oct | Written note per source: what we may use and how; open items listed | Todo |
| W2-11 | Real-data lookahead audit (gate G1 so far only passes on synthetic data): run `eval/lookahead_audit.py` against the real window builders | Walker | Ninad | Fri 16 Oct | Injected future events are caught on real data; result in `results/` | Done 9 Oct: PASS on dev and val (`results/lookahead_audit_real.md`, `scripts/lookahead_audit_real.py`; builders only, with a peeking control that differs) |
| W2-12 | Decide the swap tier's role (D17: 748 validation pairs fall to 10 after the deny-list): drop, redefine or keep as a labelled case in `EVAL_SPEC.md` | Both | | Fri 16 Oct | Decision written in the spec and `PHASES.md` | Done 9 Oct: decided (labelled case, D24) and written into `EVAL_SPEC.md` section 4 |
| W2-13 | Gather more leaderboard snapshots, dated BEFORE each window starts (Wayback: early Dec 2024, mid Jan 2025, mid Feb 2025; other KOL lists if terms allow), to fix the dating caveat (D3) and run each against the database with `kol_import` and `kol_overlap`; count new in-MELT wallets before adding them | Walker | Ninad | Sun 18 Oct | New wallets counted and added to the private registry; `docs/DATA_SOURCES.md` updated | Todo |
| W2-14 | Finalise the base-rate null model and the three-stage RQ-b definition (`EVAL_SPEC.md` section 8) together with Ninad; folds into W2-03 | Both | | Fri 16 Oct | Definitions agreed; synthetic-data tests planned | Todo |
| W2-15 | (Stretch, low priority) Agree `docs/LIVE_ARCHITECTURE.md` (blocks B1 to B15, coverage strategy, the four feasibility checks and their pass criteria) with Ninad | Walker | Ninad | Fri 16 Oct | Both initialled; changes logged | Todo |
| W2-16 | Ninad reviews the submitted 3-page proposal and the detailed v7 in `docs/proposal/`; comments go to Walker before submission | Ninad | Walker | Mon 12 Oct | Comments written; changes agreed | Done (Walker, 9 Oct: proposal complete; Ninad approved the decisions per Walker) |
| W2-17 | Confirm with Prof. Singhal that the study is not human-subjects research, before any further collection (stated in the proposal) | Walker | | Fri 16 Oct | Confirmation noted in `docs/PHASES.md` | Todo |
| W2-18 | Fix the length of the short proposal: it must be 2 to 3 pages. At 12 pt (current setting) it is 4 pages; either confirm that 10.5 to 11 pt is allowed or cut about a quarter of the words (candidates: design commitments, preliminary observations, detail in the statistical-analysis step, the URLs in reference [5]) | Walker | Ninad | Mon 12 Oct | Measures 3 pages or fewer in Word at the required font size | Done (Walker, 9 Oct: the proposal is complete; not to be touched) |
| W2-19 | (D25, approved D26) Threshold sweep for RQ-b stage 1 on the development window: minimum events 3 to 20, anchor activity 5 to 40+, control strictness; report the whole curve, not one cutoff | Walker | Ninad | Fri 23 Oct | Curve table in `results/`, generated by a script; thresholds for validation chosen from it and written in `PREREGISTRATION.md` | Approved 9 Oct (D26). Sweep (v2 after D28), independently verified (`scripts/verify_sweep.py`) and run on dev (`results/threshold_sweep.md`); raw excess is a size effect; thresholds for validation CHOSEN by the pre-registered placebo-only rule (D28: e = 15, m = 5, grid 10/15/20 x 4/5/6); size-adjusted statistic pre-registered as the sole primary (Amendment A, D29); dev result: fewer recurrers than size-matched placebos, cause open |
| W2-20 | (D25, approved D26) Exploration log: every test run on the development window is recorded (what, parameters, result); the count sets the correction family | Walker | | Fri 23 Oct | Log file kept by the scripts; count reported with any exploratory finding | Done 9 Oct (D26): `eval/explog.py`, `results/exploration_log.csv`, tests; 939 dev tests logged by the end of 9 Oct (the validation and locked-test logs are separate files) |
| W2-21 | (D25, stretch, on hold D26) Fenced exploration agent on the Mac mini: development window only, read-only, no network, keys or names; outputs to `exploration/` as hypothesis-generating; promising ideas pre-registered and confirmed on validation. Only after W2-19 and W2-20 exist | Walker | Ninad | After W2-19 | Fence tested (cannot read validation or test); output reviewed by a person | On hold by Walker (D26); not started |
| W2-22 | (approved D27) Add the KOL-a versus KOL-e specificity test as stage 2b of H1 (does a group's recurrence and lead time hold for one KOL's tokens but not another's, given overlap between recurring wallets); and a size-only baseline for B2 (open decision 4) | Walker | Ninad | Fri 30 Oct | Defined in `EVAL_SPEC.md` section 8 before it is run | Approved and done 9 Oct (D27): defined in `EVAL_SPEC.md` 8.1a, run on dev (`results/specificity_2b.md`), independently verified (`scripts/verify_specificity_2b.py`); the size-only baseline is defined only, built with B2 |
| W2-23 | Ninad reviews the H1 counterfactual before validation opens: bins and matching first (the dev gap lives there), then the halves design, then the pooled before-share; one question: would you have designed it this way? (`docs/NINAD_REVIEW_REQUEST.md`; frozen at tag `prereg-frozen`) | Ninad | Walker | Fri 16 Oct | Written answer; any change made as a pre-registered amendment before the validation window is opened | Approved by Ninad per Walker (D31); written request kept in `docs/NINAD_REVIEW_REQUEST.md` |
| W2-24 | Validation-window preparation for H1 (placebo-only and size-only, protocol D32): seed-anchor counts, pool-fit stability against dev, null contrast and minimum detectable effect, size balance; no seed recurrence, no contrast | Walker | Ninad | Fri 16 Oct | `results/validation_prep.md` generated by script, independently verified, decision rules (a) to (c) of the protocol applied | Done 9 Oct: 83 seed anchors; stability ok; MDE 1.154 (grid max 1.171) below Delta; crowd imbalance +0.18; verified by `scripts/verify_placebo_diagnostics.py` |
| W2-25 | Single confirmatory validation run of H1 stage 1 under `docs/VALIDATION_RUN_PROTOCOL.md`: command `scripts/threshold_sweep.py --window val --go RUN-VALIDATION-ONCE`, then `scripts/verify_sweep.py --window val` | Walker | Ninad | Fri 23 Oct | Protocol committed, pushed and tagged `validation-protocol`; Walker's explicit go; run once; verify passes; result reported whatever it is | Done 9 Oct (D34): run once with Walker's go; primary cell deficit -0.193 (-0.265, -0.125), tier none, robust; verified |
| W2-26 | Locked-test preparation for H1 (placebo-only and size-only, protocol D35): test-window deny-list once, seed-anchor counts, pool-fit stability, null contrast and MDE, size balance; no seed recurrence, no contrast | Walker | Ninad | Fri 23 Oct | `results/test_prep.md` generated by script, independently verified, rules (a) to (c) applied | Done 9 Oct: 49 seed anchors (underpowered), MDE 1.325 above Delta, stability flagged in every grid cell; verified by `scripts/verify_placebo_diagnostics.py --window test` |
| W2-27 | Single locked-test run of H1 stage 1 under `docs/LOCKED_TEST_RUN_PROTOCOL.md`: `scripts/threshold_sweep.py --window test --go RUN-LOCKED-TEST-ONCE`, then `scripts/verify_sweep.py --window test` | Walker | Ninad | Fri 6 Nov | Protocol approved (sections 3, 4, 5), committed, pushed and tagged `locked-test-protocol`; Walker's explicit go; run once; verify passes; result reported whatever it is | Done 9 Oct (D37): run once with Walker's go; primary cell deficit -0.230 (-0.421, -0.056), 49 seed anchors, tier none, grid-dependent; verified |
| W2-28 | Activity-only and size-only baselines A0, S0, AS0 (`EVAL_SPEC.md` 6.2): shared pair-set module, first development read, verify script; the bar for B1 and B2 | Walker | Ninad | Fri 16 Oct | `results/baselines_dev_read.md` generated by script, independently verified; replay of the B0 read unchanged after the refactor | Done 9 Oct (D41, D42): `eval/pairsets.py`, `scripts/baselines_dev_read.py`, `results/baselines_dev_read.md`, `scripts/verify_baselines_dev_read.py`; AS0 AUC 0.78 to 0.98, far above B0; the B0 read reproduces exactly after the refactor |
| W2-29 | Research record standard: register, plan, methods, roadmap, deviations, paper outline, provenance, lockfile, tests (milestone M5, D43) | Walker | Ninad | Mon 12 Oct | All documents exist, backfilled, tests pass, ledger entry written | Done 9 Oct (D43) |
| W2-30 | Ninad reads the experiment register (E-001 to E-026), the standard and the research plan; records `reviewed by` per entry; checks DEVIATIONS X-01 to X-03 | Ninad | Walker | Fri 16 Oct | Review notes or `reviewed by` filled | Todo |
| W2-31 | Each person fills `docs/HOURS_LOG.md` (weekly) and corrects `docs/CONTRIBUTIONS.md` (the agent cannot reconstruct hours) | Both | | Sun 18 Oct | Hours entered for week 1 to 2; roles confirmed | Todo |
| W2-32 | Decide how AI prompts are archived for the course AI-use disclosure and export them | Walker | | Fri 16 Oct | Decision in `CONTRIBUTIONS.md`; export done | Todo |

## Weeks 3-8 (detail added each Friday for the next week)

| Weeks | Planned deliverable (as in the submitted proposal; see `PLAN_v3.md` section 8) | Lead | Gate |
|---|---|---|---|
| 3-4 (19 Oct-1 Nov) | Null model, matched controls and placebo anchors (Walker); baselines B0 to B2 and `eval/heldout.py` (Ninad with Walker); RQ-b stage 1 on validation | Walker (null model, stage 1), Ninad (baselines) | |
| 5-6 (2-15 Nov) | RQ-b stages 2 and 3; RQ-a; RQ-c; then the locked test, run once with thresholds fixed | Walker (RQ-b, RQ-c), Ninad (RQ-a) | G-H1 |
| 7-8 (16-30 Nov) | Cost measurement; writing; code freeze Fri 20 Nov; presentation prep (no work Thu 26 Nov); present Tue 1 Dec; report due Tue 15 Dec | Both | G-FREEZE |
| Stretch | WalletLM comparison; collector checks S1, S2, S3, E1; only if weeks 1 to 6 are on time | Ninad (M1, S1, S3), Walker (S2, E1) | G5 (only if WalletLM runs) |

## Feasibility checks (stretch work, decision D22 which supersedes D20; small, pass criteria written before each run; only if weeks 1 to 6 are on time)

| ID | Check | Owner | Reviewer | When | Pass criterion | Status |
|---|---|---|---|---|---|---|
| S1 | Parser fidelity: rebuild MELT's trade rows for 2 or 3 tokens from raw transactions | Ninad | Walker | Week 3 | Same wallets, same order, amounts within 1% | Todo |
| S2 | Leaderboard capture: capture one source repeatedly for a day, after the terms-of-use review (W2-10) | Walker | Ninad | Week 4 | Snapshots parse; rankings match the saved-page importer on a known day | Todo (blocked by W2-10) |
| S3 | Intake completeness: collect 3 known tokens through the live route; measure cost | Ninad | Walker | Week 4 | No trades missing against an explorer; cost per token recorded | Todo |
| E1 | Collector-view sufficiency: on MELT, recompute RQ-b from only what the collector would see (KOL-traded tokens, backfilled candidates, a control sample) | Walker | Ninad | Weeks 4 to 5 | Conclusions unchanged within the intervals; otherwise state the coverage needed | Todo |

The cut order is: all stretch work first (WalletLM, then S3, S1, S2, with E1 last among them), then RQ-c; the H1 outcome is never cut (see `docs/LIVE_ARCHITECTURE.md` section 7).

## Live-phase prerequisites (roadmap; not tasks for this project, nothing here is started)

Plan v2's bake-off tests 1, 2 and 5 are now covered, in small form, by S3, S1 and S3. Tests 3, 6 and 8 stay in the live phase.

These are plan v2's Phase 1 bake-off tests that concern live or outside-MELT data. We deliberately did not run them: this project proves the
building blocks on MELT (decision D18). They are the first work when we grow into the live phase.

| Plan v2 test | What it settles | Needed for |
|---|---|---|
| 1 | `getTransactionsForAddress` cost on the free plan against the per-signature route | The data budget for live pulls |
| 2 | Our mint-address trade list against an explorer's for one known token | Whether a raw-transaction parser misses trades |
| 3 | Bitquery cross-check of one wallet's trades | An independent cross-check (open decision D11; we used independent recomputation from raw files instead) |
| 5 | Webhook completeness on three wallets for 48 hours | Streaming intake with reconciliation |
| 6 | `getBundleStatuses` retention for a historical bundle | Jito bundle evidence outside MELT's window |
| 8 | BigQuery dry run for one address over one day | The cheap historical route |
| 7 | Terms of use for Kolscan, GMGN, Bubblemaps, Nansen | **Now task W2-10**, because we already use a leaderboard source |

## Parked ideas and notes (not tasks; nothing here is started)

| Date | Idea or note | When to revisit |
|---|---|---|
| 4 Oct | **Project database.** A single DuckDB file (`data/melt.duckdb`) with named tables (tokens, wallets, pnl, the four edge tables, and a wallet-sorted `legs` table for instant wallet lookups), a one-page cheat sheet of queries, and a point-and-click front end (DBeaver, the DuckDB browser UI, or Tad). Estimated 1-2 hours. Not needed now: the Parquet files already answer lookups and filters through DuckDB in under a second for most questions (8 s for a wallet lookup across the 187.7M post-migration rows). A GUI can be pointed at the existing Parquet files today with no build. KOL seeds would stay out of it. | If we find ourselves running the same lookups often, or wallet lookups on the post-migration data become a bottleneck |
| 4 Oct | **Offensive vanity addresses.** A few wallet addresses contain offensive text. Results files show only 8-character prefixes of selected wallets, but check slides, screenshots and tables before showing any wallet address. | Before the 1 Dec presentation and any figure that lists wallets |
