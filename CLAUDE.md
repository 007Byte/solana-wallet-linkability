# CLAUDE.md: read this first (people and agents)

Project: **Do Separate Wallets Mean Separate Identities? Evidence from Solana** (CS 6983, Fall 2026; Walker Yturbides lead, Ninad Rao
engineer). We measure how well public on-chain behaviour recovers Solana wallets under common control, using the public MELT dataset.
It is a **measurement**, never a tool for identifying people. Presentation 1 Dec 2026, report 15 Dec. The primary result (protected, never cut):
the outcome of hypothesis H1 (RQ-b: do the same wallets or groups enter before documented KOLs beyond a base-rate null, and how far ahead), with RQ-a link-recovery numbers validating the method. The language-model comparison and the collector checks are stretch work. Full plan: `docs/PLAN_v3.md`; the submitted 3-page proposal and the detailed v7: `docs/proposal/`; two-page summary:
`docs/TEAM_BRIEF.pdf`.

## Start of every session (do this before writing anything)
0. **Read `docs/STATUS.md`** (one page: headline results, where we are, next, open decisions) and the milestone file you work on (`docs/milestones/`). `docs/README.md` maps every document; `results/README.md` indexes every result file.
1. `git pull --rebase`, then `pytest` (must pass before you change anything).
2. `python -m wallet_linking.ledger recent 3` and `python -m wallet_linking.ledger claims`; read your task in `docs/TASKS.md`.
3. **Check for existing work before building** (reuse map below, `docs/LEDGER.md`). Do not rebuild something that exists.
4. Claim your task (row in `docs/LEDGER.md` "Active claims"; commit it). If a claim overlaps yours or is older than 3 working days with no commits, ask the human.

## While working (D60: minimal documentation, one place per fact)
- **Before running a test:** open its record in `docs/EXPERIMENT_REGISTER.md` (status proposed): why, what each outcome would mean, exploratory or confirmatory (`docs/RECORD_KEEPING_STANDARD.md`). Nothing runs on locked data without the protocol, the tag and Walker's go.
- **When it is done, update only these:** the register entry (result with numbers and intervals, meaning, what it does not show, verification, files; status row), `docs/DEVIATIONS.md` for any departure, error or limitation (the next number is at its end), `docs/PHASES.md` for a decision (next number at the end of its log), `results/README.md` for a new result file, and the narrative of the **current milestone file** (`docs/milestones/`). **Do not copy numbers into any other document**; cite the register ID.
- `pytest` passes, including `tests/test_docs_in_sync.py` (status date, next numbers, existing references) and `tests/test_record_keeping.py` (register format).
- Never report a result to Walker before its register entry exists, and say plainly what was not verified.

## At milestone close-out (when the exit criteria are met)
Four files, listed in `docs/milestones/README.md`: the milestone file (findings and meaning), the status cell in `docs/ROADMAP.md`, the headline row in `docs/STATUS.md` (and its next steps and open decisions), the claim rows in `docs/PAPER_OUTLINE.md`. Refresh `results/provenance.md` (`python scripts/capture_provenance.py`) at freezes and confirmatory runs.

## End of every session
1. Remove your claim; write **one** ledger entry for the session (`python -m wallet_linking.ledger new --who "<person> + <agent>" --task <ID> --title "..."`) with what changed, how it was verified (commands and numbers), what was NOT verified, next steps.
2. Update `docs/TASKS.md` (task status). Update `docs/STATUS.md` only if the headline results, the next steps or the open decisions changed.
3. Commit under the human's own git identity. **Do not add Claude or Co-Authored-By lines to commits** (owner's instruction).
   **Push only when the human says so.** Never force-push, never change the remote, repo settings or collaborators unasked.

## Hard rules (ethics and safety; non-negotiable)
- Wallet-to-wallet links only, **never real-world identities**. Never search for who owns a wallet or for a person's associates.
- **No names or handles** of influencers anywhere: repo, docs, results, prompts, commit messages, slides. KOLs appear only as `KOL_nnn`.
- **KOL seed wallet addresses are NOT stored in git** (decision 7 Oct 2026; the automated safety check blocked committing them). **One exception, by Walker's explicit override of 2 Nov 2026 (D65, X-41):** the hand-off folder `docs/ninad_handoff/` (the 5 seed files and the 8 locked-test artefacts of E-033 and E-034) was tracked in the then-private repository so that Ninad could start his part; it was removed from the tip on 17 Nov 2026 (D68) but stays in the git history. **The repository was made public on 11 Dec 2026 by Walker's decision (D69, X-59), history included**, so those files are public in commit `258d24f`. Never add anything else from `private/` or `data/`, and treat every commit as published.
  They live in the git-ignored `private/` folder on Walker's machine. Never commit seed addresses, saved leaderboard pages (they
  contain names), API keys or the `private/` folder. Results show seed wallets only as `KOL_nnn` (and 8-char prefixes of ordinary
  wallets are fine). `tests/test_no_seed_leak.py` fails if a seed address appears in tracked files (it needs `private/`).
- Data (`data/`) is never committed (exception: the hand-off folder above). No private keys anywhere. No real-time output. We release the method, not a lookup tool.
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
- `parse/denylist.py` (hubs and exchange accounts; `scripts/build_denylist.py`, per window); `parse/templates.py` (template-bot filter; v2 density rule is the default, v1 failed, see ledger; `scripts/build_template_filter.py`). Built (RQ-a): `baselines/b1.py` (graph heuristic), `baselines/b2.py` (gradient boosting, 16-configuration grid), `eval/heldout.py` (ten modelling cells by configuration and wallet-disjoint folds), `eval/pairfeatures.py`; scripts `pair_features_dev_read.py [--window val]`, `model_dev_read.py`, `ablation_dev_read.py`, `ablation_mechanism_check.py`, `model_val_read.py`, `rqa_sensitivity_read.py`, `rqa_offset_check.py`, `rqa_failure_analysis.py`, `rqa_test_prep.py` (locked-test preparation, labels and counts only, E-033), `rqa_locked_test_run.py` (the guarded single locked-test run, E-034, done once 20 Oct and not to be rerun; `--window val` is its rehearsal, E-035), `rqa_test_secondary.py` (the locked-test secondary analyses, E-036, done once, go-guarded), `rqc_simulation.py` (RQ-c evasion simulation, E-042, done once, go-guarded; protocol `docs/RQC_SIMULATION_PROTOCOL.md`), `rqc_delay_diagnosis.py` and `rqc_artefact_check.py` (E-043, E-044, diagnoses from its saved artefacts), each with a `verify_*` script (`rqa_validation_log.csv` logs the validation reads; spec and wording: `docs/PAIR_FEATURES_SPEC.md`, `docs/RQA_WORDING.md`). Planned, not built yet: the per-candidate null model, `eval/metrics.py` (metrics live in `eval/pairsets.py`), `llm/`.
- Docs: `docs/TASKS.md` (plan), `docs/LEDGER.md` + `docs/ledger/entries/` (what happened and handoffs), `docs/PHASES.md` (gates and the
  decision log), `docs/README.md` (map of all documents), `docs/milestones/` (one file per milestone), `docs/EVAL_SPEC.md` and `docs/PREREGISTRATION.md` (evaluation design), `docs/KOL_SEEDS.md`,
  `docs/plan-documents/` (Word plan, one editor at a time; read its README).

## Setup and commands
`python -m venv .venv`, `pip install -r requirements.txt`, `pip install -e .`, `cp .env.example .env` and edit paths; full steps and the
expected numbers to check against are in `docs/GETTING_STARTED.md`. Python 3.11+. DuckDB over Parquet is the database (no server).
