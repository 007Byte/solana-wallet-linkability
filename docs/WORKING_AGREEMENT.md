# Working agreement (Walker and Ninad)

Purpose: no overlapping work, no surprises. Roles come from detailed plan v2 (section 7.3), which both of us already
accepted. The interfaces and rules below are proposals; settle them in the first sync, then they are the rule. Change them
only by editing this file and logging the change in `docs/PHASES.md`.

## 1. Ownership: one owner per area, the other reviews

The owner writes and maintains it. The reviewer reads every change before it reaches `main`. If you need to change something
in the other person's area, say so first (a PR comment or a task on the board); do not edit it silently.

| Area | Owner | Reviewer | State |
|---|---|---|---|
| `ingest/`, `config.py`, data layer, provenance, `docs/DATA_NOTES.md`, `docs/GETTING_STARTED.md` | Ninad | Walker | built; Ninad takes over maintenance |
| `parse/pnl.py`, `signals/` | Ninad | Walker | built; Ninad takes over maintenance |
| `parse/denylist.py`, `parse/templates.py` (account hygiene) | Ninad | Walker | drafted 9 Oct by Walker + agent; Ninad reviews and takes over (W2-01, W2-08). Trade parser: to do |
| `baselines/b0_*`, `b1_*` (candidate generation, graph heuristics) | Ninad | Walker | to do |
| `baselines/b2_classifier.py`, `llm/` (WalletLM, MLX, serialisation) | Ninad | Walker | to do |
| `scripts/validate_data.py`, `verify_pnl.py`, `verify_edges.py`, `reproduce_melt_features.py` | Ninad | Walker | built |
| `baselines/null_model.py` (permutation null, matched controls, multiple-testing correction) | Walker | Ninad | to do |
| `eval/` (`splits`, `lookahead_audit` built; `heldout`, `metrics` to do), `baselines/pseudopair.py`, `baselines/kol_stats.py` and the exploratory scripts (`pseudopair_*`, `feature_ablation`, `kol_anchored_test`, `build_denylist`, `build_template_filter`) | Walker | Ninad | partly built; exploratory scripts built, Ninad has not reviewed them (W2-09) |
| `seeds/` (KOL pull, pseudonymisation), `scripts/signal_gate.py`, `scripts/whale_case_studies.py` | Walker | Ninad | seeds to do |
| `docs/PLAN_v3.md`, `EVAL_SPEC.md`, `PREREGISTRATION.md`, `KOL_SEEDS.md`, paper, presentation | Walker | Ninad | drafted |
| `docs/PHASES.md`, `docs/TASKS.md` | shared | each other | see section 4 |
| `docs/plan-documents/*.docx` (detailed plan v2, overview v1) | shared, one editor per file at a time | each other | see that folder's README |

Ethics and the agent security boundary are Walker's; compute operations (Mac, Explorer or rented GPU) are Ninad's.

## 2. Interfaces where our work meets (agree these in the first sync)

1. **B0 to null model.** Ninad's B0 produces a table `candidates` with columns `anchor_wallet`, `candidate_wallet`,
   `events` (anchor events preceded by the candidate), `anchor_events`, `candidate_early_rate`, `window`. Walker's
   `null_model.score(candidates)` returns p-values and Benjamini-Hochberg q-values. Neither of us edits the other's side.
2. **Held-out protocol to every model.** Models read edges only through Walker's `eval.heldout.allowed_edges(config, window)`,
   which returns what the configuration (A leave-one-signal-out, B leave-tier-out, C behaviour-only) permits. This is how nothing leaks.
3. **Windows.** Everyone uses `eval.splits`. No ad hoc date filters.
4. **Signals.** Everyone uses `signals.edges` builders. No new edge logic in notebooks or one-off scripts.
5. **Results.** Numbers in `results/` and in the paper come only from scripts. No hand-edited numbers.

## 3. Git workflow

- `main` always passes `pytest`. Work on a branch named after the task id (`w2-01-denylist`) and open a pull request.
- The other person reads the diff and approves before merge (plan v2 rule: a human reads the diff before anything reaches `main`).
  Squash-merge. Commit under your own name. Never force-push `main`.
- Tiny docs fixes in your own files may go straight to `main`; tell the other person.
- Word files (`docs/plan-documents/`) cannot be merged by git: one editor per file at a time, Track Changes on, and follow the
  steps in `docs/plan-documents/README.md`.
- `git pull --rebase` before you start and before you push.
- Never commit data, the `private/` folder, API keys, or names (see the ethics rules below).
- A new table or data finding needs an independent verify script (pattern: `verify_pnl.py`, `verify_edges.py`) and, if it is a
  trap, a line in `docs/DATA_NOTES.md`.
- Optional: turn on branch protection in GitHub (Settings, Branches: require a pull request and 1 approval) so this is enforced.

## 4. Task board and communication

- `docs/TASKS.md` is the single task board. Nothing is started unless it is on the board. Claim a task by setting its status to
  `In progress` and committing; one owner per task. If you are blocked, set `Blocked` and say on what.
- **Weekly 30-minute sync** (proposed: Mondays; pick the slot and write it here: ______). Agenda: gate status, hours spent,
  cuts made, blockers. Log the outcome in the session's ledger entry (the weekly log of `docs/PHASES.md` was retired, D60).
- **Decisions** go in the decisions log in `docs/PHASES.md` (next is D24). Technical questions go on the pull request or a GitHub issue.
- **Hours:** each of us logs hours per week in `docs/PHASES.md`. At the end of Week 2 we compare against the 10-20 h/week plan
  and decide cuts (stretch work first, then RQ-c; the H1 outcome is never cut).
- No result enters the paper without a second reader.

## 5. Ledger and coding agents (so nothing is duplicated and anyone can pick up where the other left off)

- Anyone working here, human or Claude/Code agent, starts by reading `CLAUDE.md`, then `python -m wallet_linking.ledger recent 5` and
  `python -m wallet_linking.ledger claims`. Agents read `CLAUDE.md` automatically.
- Before starting a task: check the task board and the claims, then add a claim row in `docs/LEDGER.md` and commit it. When you finish:
  remove the claim and write a ledger entry (what changed, how it was verified, what was not, handoff, do not redo, open questions).
- Ledger entries are one file each in `docs/ledger/entries/` and append-only, so two people never edit the same file.
- An agent commits as its human, adds no Claude or co-author lines, and pushes only when that human says so.

## 6. Ethics rules (non-negotiable)

Wallet-to-wallet only, never real-world identity. No names or handles anywhere in the repo, docs, results, prompts or agents;
KOLs appear only as `KOL_001`-style ids and the name table stays in the git-ignored `private/` folder on one machine.
No private keys. No real-time output. We release the method, not a lookup tool. We believe the study is not human-subjects research and confirm that with Prof. Singhal before any further collection. Results are statistical relationships between
wallets at a stated evidence tier, never a verdict about a person.
