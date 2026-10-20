# CLAUDE.md: read this first (people and agents)

Project: **Do Separate Wallets Mean Separate Identities? Evidence from Solana** (CS 6983, Fall 2026; Walker Yturbides lead, Ninad Rao
engineer). We measure how well public on-chain behaviour recovers Solana wallets under common control, using the public MELT dataset.
It is a **measurement**, never a tool for identifying people. Presentation 1 Dec 2026, report 15 Dec. The primary result (protected, never cut):
the outcome of hypothesis H1 (RQ-b: do the same wallets or groups enter before documented KOLs beyond a base-rate null, and how far ahead), with RQ-a link-recovery numbers validating the method. The language-model comparison and the collector checks are stretch work. Full plan: `docs/PLAN_v3.md`; the submitted 3-page proposal and the detailed v7: `docs/proposal/`; two-page summary:
`docs/TEAM_BRIEF.pdf`.

## Start of every session (do this before writing anything)
00. The record-keeping standard (`docs/RECORD_KEEPING_STANDARD.md`) applies to every test: open an experiment record (`docs/EXPERIMENT_REGISTER.md`, status proposed) BEFORE running, say why and what each outcome would mean, label exploratory or confirmatory, and complete the record the same day. Deviations go in `docs/DEVIATIONS.md` when they happen.
0. **Read `docs/STATUS.md`** (where we are, what was done, results and their status, what is next) and skim `results/README.md` (index of every result file).
1. `git pull --rebase`, then `pytest` (must pass before you change anything).
2. `python -m wallet_linking.ledger recent 5` (what others did and what to do next) and `python -m wallet_linking.ledger claims`
   (who is working on what right now). Read `docs/TASKS.md` for your task.
3. **Check for existing work before building.** Use the reuse map below and `docs/LEDGER.md` "State snapshot". Do not rebuild
   something that exists; extend it.
4. Claim your task (row in `docs/LEDGER.md` "Active claims"; commit it). If a claim overlaps yours or is older than 3 working days with
   no commits, ask the human before taking over.

## After every task (not only at the end of a session; Walker's instruction, 10 Oct)
A task (a run, a script, a verification, a decision) is NOT finished until its documentation is. Before you report it done, in this order:
1. The experiment record in `docs/EXPERIMENT_REGISTER.md` is complete (result with numbers and intervals, meaning, what it does NOT show, verification, files) and its status row is updated.
2. Any deviation, error, limitation or artefact found is a row in `docs/DEVIATIONS.md` (next number is written at its end).
3. `results/README.md` lists every new result file; `docs/STATUS.md` (sections 2, 3, 5, 6 and the "last updated" line), `docs/ROADMAP.md` (milestone status and evidence), `docs/PAPER_OUTLINE.md` (claims and caveats), `docs/TASKS.md` and `docs/PHASES.md` (a decision line) are updated; the narrative documents that state numbers (`RESEARCH_PLAN.md`, `METHODS_AND_STATISTICS.md`, `docs/LEDGER.md` state snapshot, `docs/RQA_WORDING.md`) are re-read and corrected, not just appended to.
4. A ledger entry exists (`python -m wallet_linking.ledger new ...`) with what was verified and what was not.
5. `pytest` passes, including `tests/test_docs_in_sync.py` (it fails when status date, decision, deviation or experiment numbers disagree).
Never report a result to Walker before the register entry exists. If a document cannot be updated, say which and why.

## End of every session
0. **Complete the experiment record(s)** (`docs/EXPERIMENT_REGISTER.md`), add any deviation (`docs/DEVIATIONS.md`), update the claim map (`docs/PAPER_OUTLINE.md`) and the milestone status (`docs/ROADMAP.md`), refresh `results/provenance.md` (`python scripts/capture_provenance.py`) at freezes and confirmatory runs, then **update `docs/STATUS.md`** (sections 2, 3, 5, 6: what was done, the results register, what is next, open decisions) and `results/README.md` if a result file was added or changed. A reader who was not in the session must be able to continue from these two files and the ledger entry.
1. Remove your claim; write a ledger entry (`python -m wallet_linking.ledger new --who "<person> + <agent>" --task <ID> --title "..."`)
   and fill every section honestly: what changed, how it was verified (commands and numbers), what was NOT verified, next steps.
2. Update the task status in `docs/TASKS.md`; log decisions in `docs/PHASES.md` (next is D60).
3. Commit under the human's own git identity. **Do not add Claude or Co-Authored-By lines to commits** (owner's instruction).
   **Push only when the human says so.** Never force-push, never change the remote, repo settings or collaborators unasked.

## Hard rules (ethics and safety; non-negotiable)
- Wallet-to-wallet links only, **never real-world identities**. Never search for who owns a wallet or for a person's associates.
- **No names or handles** of influencers anywhere: repo, docs, results, prompts, commit messages, slides. KOLs appear only as `KOL_nnn`.
- **KOL seed wallet addresses are NOT stored in git** (decision 7 Oct 2026; the automated safety check blocked committing them).
  They live in the git-ignored `private/` folder on Walker's machine. Never commit seed addresses, saved leaderboard pages (they
  contain names), API keys or the `private/` folder. Results show seed wallets only as `KOL_nnn` (and 8-char prefixes of ordinary
  wallets are fine). `tests/test_no_seed_leak.py` fails if a seed address appears in tracked files (it needs `private/`).
- Data (`data/`) is never committed. No private keys anywhere. No real-time output. We release the method, not a lookup tool.
- Never unpickle a MELT `.pkl` with plain `pickle.load`; use `load_pickle` in `scripts/validate_data.py` (allow-list).
- Some wallet addresses are vanity strings with offensive text; do not print or paste them into docs or slides.
- Results are statistical relationships between wallets at a stated evidence tier, never a verdict about a person.
- Numbers in `results/` and docs come only from scripts. Report failures and unverified items plainly; never invent a number.

## Method rules (so results stay valid)
- Windows come only from `wallet_linking.eval.splits` (dev, validation, locked test; locked test is run once).
- Everything is point-in-time: use `after_ts`/`until_ts` in `signals.edges`; the lookahead audit must keep passing.
- Row key is `(signature, mint, block_index)`; order by `block_slot, block_index`; "before" means strictly earlier (use `rank()`,
  break ties explicitly). Details and more traps: `docs/DATA_NOTES.md` (read it before writing a parser).
- New tables need an independent verify script (pattern: `scripts/verify_pnl.py`, `scripts/verify_edges.py`).
- Build code, never decide results by tuning until a metric looks good. Interfaces between Walker's and Ninad's areas:
  `docs/WORKING_AGREEMENT.md`.

## Repo map and reuse map (import these, do not duplicate)
- `config.py`: `REPO_ROOT`, `raw_dir()`, `parquet_dir()` (paths from `.env`). `ingest/to_parquet.py`: JSONL to Parquet.
- `parse/pnl.py`: per-wallet, per-token PnL and entry order (`build`, CLI). `signals/edges.py`: funder, bundle, swap, transfer edges,
  point-in-time (`wallet_dictionary`, `first_seen`, `swap_edges`, `transfer_edges`, `bundle_edges`, `funder_edges`).
- `eval/splits.py`: `WINDOWS`, `bounds`, `split_of`, `as_builder_args`. `eval/lookahead_audit.py`: `audit`; `scripts/lookahead_audit_real.py` (G1 on real data, edge builders, dev and val).
- `seeds/`: `kol_import.extract_wallets` (addresses from a saved page), `registry` (stable `KOL_nnn` ids, in `private/`).
- `eval/pairfeatures.py` (pair features P01 to P30, G01 to G06 per `docs/PAIR_FEATURES_SPEC.md`, D45; `scripts/pair_features_dev_read.py`, checked by `scripts/verify_pair_features.py`), `eval/pairsets.py` (pair sets, hard co-trader negatives and metrics shared by the RQ-a baseline reads), `scripts/baselines_dev_read.py` (activity-only, size-only and combined baselines A0, S0, AS0, the bar for B1 and B2, D41; checked by `scripts/verify_baselines_dev_read.py`), `baselines/b0.py` (early-buyer co-occurrence pair score, D39) + `scripts/b0_dev_read.py` (RQ-a first dev read, checked by `scripts/verify_b0_dev_read.py`); `baselines/pseudopair.py` + `scripts/pseudopair_linkability.py`: behaviour-only same-wallet matching (proxy test) and `scripts/pseudopair_transfer.py` (does it score cross-wallet linked pairs); `scripts/feature_ablation.py` (which feature groups carry it); `scripts/gap_diagnostics.py` (why the H1 gap is negative; diagnose only; checked by `scripts/verify_gap_diagnostics.py`), `scripts/placebo_diagnostics.py` (`--window dev|val|test`; test needs a go string, D35; checked by `scripts/verify_placebo_diagnostics.py`; validation preparation in `results/validation_prep.md`, logged in `results/validation_prep_log.csv`) and `scripts/placebo_scaling.py` (placebo-only, blind choice of the H1 parameters, D28), `scripts/threshold_sweep.py` (RQ-b stage 1 on the declared grid; `--window val` and `--window test` are the single guarded confirmatory runs, never run without Walker's go: `docs/VALIDATION_RUN_PROTOCOL.md` (done) and `docs/LOCKED_TEST_RUN_PROTOCOL.md` (both done once; do not rerun)) and `scripts/specificity_2b.py` (stage 2b, dev only, every test logged by `eval/explog.py`, bins and bootstrap seeds from `eval/matching.py`; checked by `scripts/verify_sweep.py` and `scripts/verify_specificity_2b.py`; replay with `--no-log`); `scripts/dataset_summary.py` and `scripts/early_entry_profile.py` (counts for the proposal; the second is descriptive and needs `private/`); data sources: `docs/DATA_SOURCES.md`; lessons from prior work: `docs/PRIOR_WORK.md`; `baselines/kol_stats.py`: H3 statistics.
- `ledger.py`: the ledger helper. Scripts: `validate_data`, `verify_pnl`, `verify_edges`, `reproduce_melt_features`, `signal_gate`,
  `whale_case_studies`, `kol_overlap` (all documented in their docstrings and in `docs/GETTING_STARTED.md`).
- `parse/denylist.py` (hubs and exchange accounts; `scripts/build_denylist.py`, per window); `parse/templates.py` (template-bot filter; v2 density rule is the default, v1 failed, see ledger; `scripts/build_template_filter.py`). Built (RQ-a): `baselines/b1.py` (graph heuristic), `baselines/b2.py` (gradient boosting, 16-configuration grid), `eval/heldout.py` (ten modelling cells by configuration and wallet-disjoint folds), `eval/pairfeatures.py`; scripts `pair_features_dev_read.py [--window val]`, `model_dev_read.py`, `ablation_dev_read.py`, `ablation_mechanism_check.py`, `model_val_read.py`, `rqa_sensitivity_read.py`, `rqa_offset_check.py`, `rqa_failure_analysis.py`, `rqa_test_prep.py` (locked-test preparation, labels and counts only, E-033), `rqa_locked_test_run.py` (the guarded single locked-test run, E-034, done once 20 Oct and not to be rerun; `--window val` is its rehearsal, E-035), `rqa_test_secondary.py` (the locked-test secondary analyses, E-036, done once, go-guarded), each with a `verify_*` script (`rqa_validation_log.csv` logs the validation reads; spec and wording: `docs/PAIR_FEATURES_SPEC.md`, `docs/RQA_WORDING.md`). Planned, not built yet: the per-candidate null model, `eval/metrics.py` (metrics live in `eval/pairsets.py`), `llm/`.
- Docs: `docs/TASKS.md` (plan), `docs/LEDGER.md` + `docs/ledger/entries/` (what happened and handoffs), `docs/PHASES.md` (gates,
  decisions, weekly log), `docs/EVAL_SPEC.md` and `docs/PREREGISTRATION.md` (evaluation design), `docs/KOL_SEEDS.md`,
  `docs/plan-documents/` (Word plan, one editor at a time; read its README).

## Setup and commands
`python -m venv .venv`, `pip install -r requirements.txt`, `pip install -e .`, `cp .env.example .env` and edit paths; full steps and the
expected numbers to check against are in `docs/GETTING_STARTED.md`. Python 3.11+. DuckDB over Parquet is the database (no server).
