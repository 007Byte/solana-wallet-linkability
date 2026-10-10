# Team ledger

So that any person or Claude/Code agent can catch up in five minutes, build on the work, and never duplicate or overwrite it.
Four records, one job each:

| Record | Its job |
|---|---|
| `docs/TASKS.md` | The plan: tasks, owners, due dates, done-when |
| **this file** | Who is working on what **right now** (claims) and the current-state snapshot |
| `docs/ledger/entries/` | What actually happened and what to do next: one file per piece of work, append-only |
| `docs/PHASES.md` | Gates, decisions (D-numbers), weekly log and hours |

Read recent entries with `python -m wallet_linking.ledger recent 5`; see the claims with `python -m wallet_linking.ledger claims`.

**New here? Read `docs/STATUS.md` first** (where we are, results and their status, what is next); `results/README.md` indexes every result file.

## Start of a session
1. `git pull --rebase`, then `pytest` (it must pass before you change anything).
2. Read the recent entries and the claims; read your task in `docs/TASKS.md`. Check that nothing already exists or is claimed.
3. Add a row to **Active claims** below (task, who = person + agent, branch, date) and commit it.

## End of a session
1. Remove your claim row.
2. `python -m wallet_linking.ledger new --who "Ninad + Claude" --task W2-01 --title "Deny-list v1"` and fill every section: what changed,
   how it was verified (commands and numbers), the state left behind, the handoff, what not to redo, open questions. Say plainly what
   you did **not** verify.
3. Update the task status in `TASKS.md`; log any decision in `PHASES.md`. Commit. Push only when the human says so.

## Rules
- Entries are append-only. Never edit someone else's entry; write a new one that refers to it. Fix your own mistakes in a new entry too.
- A claim older than 3 working days with no commits: ask before taking the task over.
- If your work changes a number in the snapshot below, update the snapshot in the same commit.

## Active claims
<!-- CLAIMS START -->
| Task | Who (person + agent) | Branch | Since | Notes |
|---|---|---|---|---|
| (none) | | | | |
<!-- CLAIMS END -->

## State snapshot (9 Oct 2026; keep current)

**Data (not in git; rebuild per `docs/GETTING_STARTED.md`):** MELT converted to Parquet: 30,833,764 launch-phase trades and 187,697,213
first-hour-after-migration trades; 7,023,839 distinct wallets. Validation: 19 checks pass, 2 explained warnings, 0 failures.
Derived tables: wallet x token PnL 11,116,218 rows; edge tables (pairs) funder 5,663,461, bundle 805,332, swap 741,479, transfer 1,498,846.

**Built and tested (pytest):** ingest, `parse/pnl.py`, `signals/edges.py`, `eval/splits.py`, `eval/lookahead_audit.py`, `seeds/`, `ledger.py`,
and the scripts for validation, verification, the signal gate, the whale pilot and the KOL overlap.

**Findings so far:** the signal gate passes its fixed criteria but, against a fair baseline (wallets that bought the same token within 30 s),
same-funder pairs are linked by other signals only about 4x as often; only about 12% of wallets have any bundle, swap or transfer link.
A pilot on nine top-gain wallets (three of them KOL wallets) found no group of identical wallets recurring before them (low power).
A pseudo-pair test (same wallet split into two halves, behaviour only, development train, validation evaluation) matches a wallet's later half among 3,000 candidates at 27.9% top-1 (chance 0.03%), rising with activity (23% for 40-79 tokens, 48% for 200+); it is a proxy for the behavioural fingerprint, not cross-wallet linking (`results/pseudopair_linkability.md`).
Transfer test (validation window): the same-wallet model ranks cross-wallet linked pairs above co-trader pairs with AUC 0.94 (funder), 0.79 (transfer), 0.68 (swap), 0.66 (bundle) against activity-only 0.69, 0.53, 0.37, 0.39 (chance 0.5); wide intervals for swap and bundle, no bot filter yet (`results/pseudopair_transfer.md`).
Deny-list v1 (exchange accounts and hubs with more than 100 partners; 518 accounts in validation) built and verified; it removes 30% of validation swap pairs, 20% of transfer and 5% of bundle. With it, the transfer result holds (AUC funder 0.94, transfer 0.81, bundle 0.77), but the swap tier almost vanishes (748 pairs to 10), so its role in the evaluation needs deciding (`results/denylist_summary.md`, `results/pseudopair_transfer_denylist.md`).
Template-bot filter: v1 (10+ unlinked near-duplicates within the own-half radius) failed, flagging 95% of wallets; v2 (densest 10% by distance to the 10th unlinked neighbour) works. With deny-list and v2 both applied the transfer result holds: AUC funder 0.92, transfer 0.80, bundle 0.78 against co-trader pairs (`results/template_filter_v2_summary.md`, `results/pseudopair_transfer_templates.md`).
Feature ablation (deny-list and template filter applied): trade size (SOL spent per token) carries most of the behaviour-only transfer: without it transfer AUC falls 0.105 and same-wallet top-1 from 38% to 23%; spend alone gives funder 0.88, transfer 0.83, bundle 0.76. Whether similar spend is just similar funding is untested (`results/feature_ablation.md`).
An exploratory KOL-anchored test (development and validation windows only; locked test not run) found no support for the old H3 (now H1): wallets linked to KOL anchors do not enter before them more often than matched controls, and KOL anchors look no different from placebo anchors (`results/kol_anchored_test.md`).
KOL seeds: 175 distinct wallets from four public leaderboard lists (one current page, three archived pages from Feb-Mar 2025); 142 are in
MELT; 80 meet the per-wallet activity rule (gate G-KOL needs 30). KOL anchor counts at the 20+ tokens-per-window rule: 71 development,
84 validation, 50 locked test. Detail: `results/kol_overlap.md`, `docs/KOL_SEEDS.md`.

RQ-b stage 1 on the declared grid (dev window, D28; `results/threshold_sweep.md`, `results/placebo_diagnostics.md`, `results/placebo_scaling.md`, `docs/H1_WORDING.md`): the first sweep (9 Oct, earlier results) was biased negative (arithmetic placebo mean) and is superseded. Parameters were chosen by a pre-registered placebo-only rule: MIN_ANCHOR_EVENTS 15, MIN_RECURRER_EVENTS 5, grid 10/15/20 x 4/5/6; MIN_ACTIVITY was split (MIN_WALLET_ACTIVITY stays 5 for RQ-a). Null contrast is centred on 0 (bootstrap false-positive rate 4% to 8%); minimum detectable effect 1.14 (grid max 1.16) against the declared margin 1.25. Amendment A (D29): the sole primary is the size-adjusted residual (placebo-fitted log-log regression on events and crowd, refit per window). Dry run (dev, events arm, 70 KOL anchors, primary cell): adjusted -0.181 (-0.251, -0.113); per-slot -0.187; raw -0.010 (-0.125, +0.112): at equal size KOL anchors have FEWER recurrers than matched placebos (about 17%), the same in every grid cell and the crowd arm; the cause is not established: entry timing and the log-linear form were examined and do not explain it (`results/gap_diagnostics.md`, D30). Minimum detectable effect 1.125 (grid max 1.148) against the declared margin 1.25; equivalence rho_min 1.285 at the primary cell (excess above 25% is ruled out; the two-sided 25% band is not met). No cell shows more recurrers for KOL anchors. Stage 2b (dev, e = 15): the recurrer group is as early on placebo anchors' events as on its own (own minus placebo -0.001 to +0.007, intervals include 0) and slightly more so than on other KOLs' (+0.016 to +0.030, intervals include 0), so no KOL-specific group (`results/specificity_2b.md`). Exploration log: 939 tests; validation preparation (placebo-only, D32): `results/validation_prep.md` (83 seed anchors, fit stability ok, MDE 1.154 at the primary cell, grid max 1.171), logged separately in `results/validation_prep_log.csv`, verified by `scripts/verify_placebo_diagnostics.py` (the dev-window correction family). Independent verify scripts pass for the sweep and stage 2b (`scripts/verify_sweep.py`, `scripts/verify_specificity_2b.py`); known verification boundary: anchors not in the random sample are covered through eligibility recount, saved-column recomputation from the SQL histogram, placebo-cell checks and the logged cells, and trust the SQL histogram itself.

H1 stage 1 CONFIRMATORY on the validation window (single run, protocol tag `validation-protocol`, `results/validation_run.md`): primary cell deficit -0.193 (-0.265, -0.125) at 83 seed anchors, tier none, robust over 18 cells; excess above 25% ruled out (MDE 1.154); the dev result is replicated; the deficit is unexplained; stages 2, 3, 2b not run. Verified by `scripts/verify_sweep.py --window val`.

Locked-test preparation (placebo-only and size-only, D35, `results/test_prep.md`): 49 seed anchors at the primary cell (underpowered), minimum detectable effect 1.325 (above the declared margin 1.25, so no equivalence statement is allowed for the test), pool fit moved more than 0.15 versus dev in every grid cell (instability reported as a finding); verified; the test run protocol is not yet written.

H1 stage 1 on the LOCKED TEST window (single run, protocol tag `locked-test-protocol`, `results/locked_test_run.md`): primary cell deficit -0.230 (-0.421, -0.056) at 49 seed anchors, tier none, grid-dependent (14 of 18 cells deficit; equivalence not allowed, MDE 1.325; pool fit flagged in every cell); corroborates the validation outcome, which remains the project's H1 outcome (protocol section 5). Verified by `scripts/verify_sweep.py --window test`.

RQ-a: B0 first development read (D39, D40, `results/b0_dev_read.md`, exploratory): AUC 0.56 to 0.62 against hard co-trader negatives, activity level alone 0.77 to 0.96, coverage 26% to 72%; verified by `scripts/verify_b0_dev_read.py`. Gate G-KOL: GO recorded (D38).

RQ-a baselines (D41, D42, `results/baselines_dev_read.md`, exploratory): activity-only, size-only and combined (AS0) baselines on the same pair sets as B0: AS0 AUC 0.909 funder, 0.812 transfer, 0.781 bundle, 0.977 swap case, against B0 0.56 to 0.62; these are the bars for B1 and B2; verified by `scripts/verify_baselines_dev_read.py`.

**Not built yet:** the per-candidate null model (W2-03; matched controls exist in the H1 design), B1, B2 (a pair-feature gradient-boosting model exists only inside the pseudo-pair script), held-out-signal protocol code, metrics, WalletLM,
RQ-c simulation, a one-command pipeline. (The lookahead audit on real data passes for the edge builders on dev and val, `results/lookahead_audit_real.md`; the PnL table and the downstream RQ-b scripts are not covered by it.)

**Waiting on Ninad (review, not yet done):** (the H1 design decisions are approved by Ninad per Walker, D31; W2-23 request kept in `docs/NINAD_REVIEW_REQUEST.md`) the submitted 3-page proposal and the detailed v7 in `docs/proposal/` (W2-16, sent 9 Oct); `parse/denylist.py` (W2-01), `parse/templates.py` (W2-08), `scripts/feature_ablation.py` (W2-09); the KOL seed files (W1-09); initialling `docs/EVAL_SPEC.md` and `docs/PREREGISTRATION.md` (G0).

**Next actions, in order:** (1) Ninad reviews the proposal (W2-16); Walker submits it. (2) Agree the spec and pre-registration (G0) and decide the swap tier (W2-12). (3) Null model, matched controls and placebo anchors (W2-03, W2-14); choose the H1 margin and the minimum events on the development window and write them in `PREREGISTRATION.md`; then RQ-b stage 1 on validation. (4) Earlier leaderboard snapshots (W2-13), the terms-of-use review (W2-10), the human-subjects confirmation with Prof. Singhal (W2-17), the real-data lookahead audit (W2-11), the hours log. (5) The locked test, once. Stretch work (WalletLM, collector checks) only if weeks 1 to 6 are on time.

**Framing (D18, D22):** this project proves the phenomenon (H1, RQ-b) and the building blocks of a later live system (`docs/PLAN_v3.md` section 0); the H1 outcome is primary and never cut; RQ-a validates the method; the language-model comparison, the collector checks and live collection are stretch work or roadmap.

**Official course proposal:** the 3-page version for Prof. Singhal and the detailed 9-page v7 are in `docs/proposal/` (see its README). The 3-page version was sent to Ninad for review on 9 Oct and is not yet submitted; v7 is the reference for the repo documents. **Length caveat:** at 12 pt the 3-page version measures 4 pages (W2-18).

**Pending decisions:** Ninad's review of the proposal; evaluation spec and pre-registration agreed by both of us (G0); the swap tier (W2-12); the H1 margin and minimum events (on the development window); confirm the G-KOL "go"; weekly sync slot; how Ninad gets the KOL seed files (they are not in git); the terms-of-use review and the human-subjects confirmation before further collection.

**Known limits to keep in mind:** no ground truth for "same owner"; MELT sees only the launch phase plus the first hour after migration;
the KOL label is a third-party claim; results describe the linkable, bot-heavy minority of wallets.
