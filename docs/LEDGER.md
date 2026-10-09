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
An exploratory KOL-anchored test (development and validation windows only; locked test not run) found no support for H3: wallets linked to KOL anchors do not enter before them more often than matched controls, and KOL anchors look no different from placebo anchors (`results/kol_anchored_test.md`).
KOL seeds: 175 distinct wallets from four public leaderboard lists (one current page, three archived pages from Feb-Mar 2025); 142 are in
MELT; 80 meet the per-wallet activity rule (gate G-KOL needs 30). KOL anchor counts at the 20+ tokens-per-window rule: 71 development,
84 validation, 50 locked test. Detail: `results/kol_overlap.md`, `docs/KOL_SEEDS.md`.

**Not built yet:** B0, null model and matched controls, B1, B2 (a pair-feature gradient-boosting model exists only inside the pseudo-pair script), held-out-signal protocol code, metrics, WalletLM,
RQ-c simulation, a one-command pipeline, a lookahead audit on real data.

**Waiting on Ninad (review, not yet done):** `parse/denylist.py` (W2-01), `parse/templates.py` (W2-08), `scripts/feature_ablation.py` (W2-09); the
KOL seed files (W1-09); initialling `docs/EVAL_SPEC.md` and `docs/PREREGISTRATION.md` (G0).

**Next actions, in order:** (1) decide the swap tier's role in the evaluation spec (draft D17: 748 validation pairs fall to 10 after the deny-list);
(2) test whether the spend similarity that carries the transfer is just similar funding amounts (needs funded or transferred amounts; check what the data records);
(3) null model and matched controls (W2-03), then the proper KOL-anchored test; (4) one run of the whole chain on the locked test, under the protocol. Also open: terms-of-use review of the leaderboard source (W2-10), real-data lookahead audit (W2-11), the swap tier (W2-12), the hours log.

**Framing (D18):** this project proves the building blocks (`docs/PLAN_v3.md` section 0); live blockchain and live leaderboard connection are roadmap.

**Official course proposal:** the Word proposal (`Project_Proposal_draft.docx`, working copy with tracked changes) lives in Walker's OneDrive, not in this repo; it is
being finalised for submission. Once final, a copy goes in `docs/plan-documents/`.

**Pending decisions:** evaluation spec and pre-registration agreed by both of us (G0); confirm the G-KOL "go"; weekly sync slot;
how Ninad gets the KOL seed files (they are not in git); optional Explorer request (gate G5 about 2 Nov).

**Known limits to keep in mind:** no ground truth for "same owner"; MELT sees only the launch phase plus the first hour after migration;
the KOL label is a third-party claim; results describe the linkable, bot-heavy minority of wallets.
