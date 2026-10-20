# Team ledger

So that any person or Claude/Code agent can catch up in five minutes, build on the work, and never duplicate or overwrite it.
Four records, one job each:

| Record | Its job |
|---|---|
| `docs/TASKS.md` | The plan: tasks, owners, due dates, done-when |
| **this file** | Who is working on what **right now** (claims) and a few static facts |
| `docs/ledger/entries/` | What actually happened and what to do next: one file per piece of work, append-only |
| `docs/PHASES.md` | Gates and the decision log (D-numbers) |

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
3. Update the task status in `TASKS.md`; log any decision in `PHASES.md`; update `STATUS.md` only if the headline results, the next steps or the open decisions changed. Commit. Push only when the human says so.

## Rules
- Entries are append-only. Never edit someone else's entry; write a new one that refers to it. Fix your own mistakes in a new entry too.
- A claim older than 3 working days with no commits: ask before taking the task over.
- One ledger entry per session (not per task); results belong in the register and the milestone file, not here (D60).

## Active claims
<!-- CLAIMS START -->
| Task | Who (person + agent) | Branch | Since | Notes |
|---|---|---|---|---|
| F-01 to F-05 H1/RQ-a exploratory follow-up tests (D51; suspended 20 Oct, D56: the second session lost its memory; F-01 to F-03 stay provisional; branch not to be touched) | Walker (second session lost) | `explore/h1-followups` | 2026-10-10 | Own files only: `docs/followups/`, `followup_results/`. Main session does not touch them and does not run these tests; integration is by Walker. |
<!-- CLAIMS END -->

## Static facts (the results and the current state are in `docs/STATUS.md`; the long snapshot of 20 Oct is in `docs/archive/LEDGER_state_snapshot_2026-10-20.md`)

**Data (not in git; rebuild per `docs/GETTING_STARTED.md`):** MELT converted to Parquet: 30,833,764 launch-phase trades and 187,697,213
first-hour-after-migration trades; 7,023,839 distinct wallets. Validation: 19 checks pass, 2 explained warnings, 0 failures.
Derived tables: wallet x token PnL 11,116,218 rows; edge tables (pairs) funder 5,663,461, bundle 805,332, swap 741,479, transfer 1,498,846.

**Known limits to keep in mind:** no ground truth for "same owner"; MELT sees only the launch phase plus the first hour after migration;
the KOL label is a third-party claim; results describe the linkable, bot-heavy minority of wallets.
