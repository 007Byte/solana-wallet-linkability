# Validation-window preparation for H1 (placebo-only), verify script

- **When:** 2026-10-09 16:17
- **Who:** Walker + agent
- **Task:** W2-24
- **Commits:** this session; `main` was pushed (60c7d84) before this work; these commits are NOT pushed

## What changed
- Protocol written and committed BEFORE any validation number (commit b463631, `PREREGISTRATION.md` "Validation-window preparation protocol", D32): what is computed (placebo-only and size-only), what is not (any seed recurrence, any KOL-versus-placebo contrast, stage 2b), no re-selection of e and m, decision rules (a) to (c), separate log.
- `scripts/placebo_diagnostics.py` now takes `--window dev|val` (never the locked test); validation output `results/validation_prep.md`, log `results/validation_prep_log.csv` (102 tests; the dev exploration log stays at 940). A fourth section compares the pool fit with the dev fit under the 0.15 rule. Seed anchors with no earlier buyer are dropped from the seed table too (none on dev or val).
- `src/wallet_linking/eval/explog.py`: the validation-preparation log takes windows dev and val, never test (tests added). `scripts/verify_placebo_diagnostics.py` (new, both windows).
- `PREREGISTRATION.md` outcome paragraph, D32 in `PHASES.md`, W2-24 in `TASKS.md`, snapshot in `LEDGER.md`, `CLAUDE.md` map.

## How it was verified
- `verify_placebo_diagnostics.py`: ALL CHECKS PASSED on val and on dev (recount of tokens, events and median entry rank for all saved pool and seed anchors; no seed in the pool; the seed table carries no recurrence column; crowd and R(m) recomputed event by event for 12 pool anchors and crowd for 12 seed anchors; table-1 rows, the validation fits, the seeded size-balance rows with an independent bootstrap; SE and MDE of all 30 null-contrast cells from the saved draws; the 300 null draws of the primary cell regenerated from algorithm and seed). Corrupting the saved pool table makes it fail. A dev replay of the patched script reproduced the committed dev results exactly.
- Validation results: 83 seed anchors eligible (e = 5 to 20; 74 at e = 30); pool fit stable (largest coefficient change 0.080, primary cell b_events +0.044, b_crowd -0.069; limit 0.15); null contrast unbiased with false-positive rate 2% to 10%; MDE of the adjusted primary 1.154 at (e = 15, m = 5), at most 1.171 in the declared grid, below Delta = 1.25: an equivalence statement is allowed for the validation claim (rule a); size balance: events +0.010, tokens -0.100 (-0.186, -0.020), crowd +0.181 (+0.082, +0.283); selection rule on validation would pick e = 10 (reported, not acted on).

## NOT verified / boundaries
- Bootstrap false-positive rates of the null draws are not recomputed; only the sampled anchors are recomputed event by event (the rest relies on the eligibility recount and the table-level recomputation, which trust the SQL histogram); the null-draw regeneration shares its algorithm with the script (it checks determinism and the residuals, not the design).
- No seed anchor has a recurrence number on validation, by protocol; the confirmatory contrast does not exist yet. The locked test window has had no preparation.

## State left behind
- Everything needed for rule (a) to (c) on validation is in place and verified; nothing in the frozen design changed.

## Handoff
- Next on the H1 line: the confirmatory validation run itself (the sweep v2.1 on `--window val`, which does not exist yet: `scripts/threshold_sweep.py` is dev-only by construction and must be generalised and pre-registered as the single validation run, with its seeds and outputs), then the locked test once. That step needs Walker's explicit go.
- Also open: Week 2 board (null model W2-03, B0 W2-02, G-KOL go decision, W2-10, W2-17, W2-13, W2-05).

## Do not redo
- Do not rerun the validation preparation logged; use `--no-log`. Do not re-select e and m.
