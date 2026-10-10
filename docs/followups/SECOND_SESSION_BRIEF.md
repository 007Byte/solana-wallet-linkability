# Brief for the second session: H1 and RQ-a follow-up tests

Written 10 Oct 2026 at Walker's request. Branch: `explore/h1-followups` (cut from `main` at `82fbf88`).
You are the **second** Claude Code session on this project. Another session (the "main session") is working on `main` in the
original folder at the same time and is in the middle of its own tasks. Your job is the follow-up tests below, without slowing it down.

## 0. Read first, in this order

1. `CLAUDE.md` (project rules; the hard rules and method rules apply to you in full).
2. `docs/STATUS.md` and `results/README.md` (where the project stands).
3. `docs/technical_document/RESEARCH_ASSESSMENT_AND_NEXT_TESTS.md` (why these tests exist, what each outcome would mean).
4. `docs/PREREGISTRATION.md` sections on the H1 statistic and matching, `docs/H1_WORDING.md`, `docs/RQA_WORDING.md`.
5. `docs/DATA_NOTES.md` before touching trade rows.

## 1. How this branch differs from the normal session rules (Walker's instruction for this branch only)

`CLAUDE.md` tells every session to write into the shared numbered records. On this branch you **do not**, because the main session is
writing them at the same time and the numbers would collide. Instead:

| Normal rule | On this branch |
|---|---|
| Open a record in `docs/EXPERIMENT_REGISTER.md` | Open it in `docs/followups/FOLLOWUP_REGISTER.md` with a provisional ID `F-01`, `F-02`, ... (same fields, status `proposed` **before** running) |
| Add deviations to `docs/DEVIATIONS.md` | Add them to the "Deviations and errors" table in `docs/followups/FOLLOWUP_REGISTER.md` (`FX-01`, ...) |
| Log development tests to `results/exploration_log.csv` | Log to `followup_results/followup_log.csv` (`explog.log_test(..., path=...)`); its row count is the correction family for these tests |
| Write result files in `results/` | Write them in the top-level `followup_results/` folder (not under `results/`: the record-keeping tests index every entry there) |
| Update `STATUS.md`, `ROADMAP.md`, `PAPER_OUTLINE.md`, `TASKS.md`, `PHASES.md`, `LEDGER.md`, `results/README.md`, `CLAUDE.md` | **Do not edit these.** Write a handoff note per finished test in `docs/followups/` instead |
| Ledger entry with `python -m wallet_linking.ledger new` | Not on this branch; the handoff note replaces it until integration |

Final `E-`, `X-` and `D-` numbers are assigned on `main` when Walker integrates a finished test. Never cite an `F-` ID as if it
were a register number.

**Files you must not modify:** anything listed in the last two rows above; `docs/PREREGISTRATION.md`; anything under a git tag;
existing files in `results/`; the existing scripts' default behaviour (add new scripts or new optional arguments, do not change
what an existing command produces). New code goes in new files where possible (`scripts/followup_*.py`, with a `verify_followup_*.py`
for each, following the repository's verify-script pattern).

## 2. Limits that do not move

- **Exploratory only, development window first.** All three windows have been seen for H1. Nothing here is confirmatory.
- **Never run** `threshold_sweep.py --window val` or `--window test`, or anything on the locked test window. Do not use a go string.
  If a test seems to need the validation window, stop and ask Walker.
- Wallet-to-wallet relationships only; KOL wallets appear only as `KOL_nnn`; no addresses of seed wallets in any file; nothing from
  `private/` is copied into tracked files.
- Numbers come only from scripts. Report nulls and failures plainly.
- Commit under Walker's git identity, with no Claude or Co-Authored-By lines. **Do not push** unless Walker says so. Never push to `main`.
- `pytest` must pass before you change anything and before every commit.

## 3. The tests, in order

Each needs an `F-` record (question, why, what each outcome would mean, method, guards) before any number is computed.

| ID | Test | Core question | Reuse |
|---|---|---|---|
| F-01 | Group-level recurrence | Does the H1 deficit shrink or flip when recurrers are counted as linked groups, not addresses? | `signals/edges.py`, `scripts/threshold_sweep.py` logic, `eval/matching.py`, deny-list |
| F-02 | Mirror of H1 (repeat followers) | Do the same wallets repeatedly enter **after** seed anchors more than after matched placebos? | sweep logic with the order reversed |
| F-03 | Crowd turnover | Is the share of first-time or one-off wallets among earlier buyers higher for seed anchors than placebos? | `first_seen`, sweep anchors |
| F-04 | Size-matched negatives (RQ-a) | Does B2's gain over AS0 survive when unlinked pairs are matched to positives on trade-size profile? | `eval/pairsets.py`, `baselines/b2.py`, `eval/heldout.py` |
| F-05 | Planted-effect check | What does the primary statistic report when synthetic repeat entrants of known strength are planted, with and without rotation? | sweep logic, placebo anchors only |

Notes that must be in the records:
- **F-01:** groups come from on-chain signals (funder, bundle, transfer) after the deny-list, never from B2 scores. Placebo anchors
  get the identical collapse. Report the group-size distribution; a service wallet that slips the deny-list inflates recurrence.
  Use the same primary cell (e = 15, m = 5), the same residual, the same matching and bootstrap seeds rule as the frozen design, and
  report the address-level number from the same code path beside it as a check that it reproduces the published development value.
- **F-02:** same anchors, same placebos, same residual; only the direction changes. State in advance that an excess here is not
  evidence about any person and is not H1.
- **F-03:** define "first-time" and "one-off" before computing; point-in-time only.
- **F-04:** development window; the validation window is already tuned on for RQ-a (X-28), so do not read it without asking.
- **F-05:** placebo anchors only; no seed-anchor contrast is computed.

## 4. Talking to the main session

Prefer the repository over questions: almost everything is written down. Message the main session only for something that is not
in the documents, keep it to one specific question, and never ask it to run, approve or change anything. If the two sessions
cannot see each other (`/list-agents`), write the question in `docs/followups/QUESTIONS.md` and tell Walker.

## 5. When a test is finished

1. Complete its `F-` record the same day: result with intervals, meaning, what it does **not** show, verification, files.
2. Write `docs/followups/HANDOFF_F-0n.md`: what changed, commands run, numbers, what was not verified, what the main register entry
   should say.
3. `pytest` passes. Commit on this branch. Tell Walker; he decides when to push and when to integrate.
