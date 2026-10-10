# Activity-only and size-only baselines A0, S0, AS0 (RQ-a bars): first dev read, verified

- **When:** 2026-10-09 20:26
- **Who:** Walker + agent
- **Task:** W2-28
- **Commits:** `2213d82` (B0 diagnostic) was pushed first; the commits of this entry are NOT pushed

## What changed
- Walker said "write the baselines first". The definitions were written and committed BEFORE any run (commit `e1cb92f`, `docs/EVAL_SPEC.md` 6.2, `docs/PREREGISTRATION.md`, D41): A0 = -|ln a_a - ln a_b| (activity = swap trades in the window), S0 = -|m_a - m_b| (m = median ln SOL spent per bought token), AS0 = standardised Euclidean distance of both; no fitted parameters; same pair sets, negatives and metrics as B0; the bar for B1, B2 and M1 (a model must beat the best of them with a paired-bootstrap interval above zero; open decision 4 treated as answered yes by Walker's instruction, to be confirmed).
- New: `src/wallet_linking/eval/pairsets.py` (the pair sets, hard co-trader negatives, B0 statistics and metrics, shared by the RQ-a baseline reads; includes a paired AUC-difference bootstrap), `scripts/baselines_dev_read.py`, `scripts/verify_baselines_dev_read.py`, `results/baselines_dev_read.md`. `scripts/b0_dev_read.py` was refactored onto the shared module.
- Documents: `PREREGISTRATION.md` outcome paragraph, `PHASES.md` (D41, D42), `TASKS.md` (W2-28), `STATUS.md`, `results/README.md`, `CLAUDE.md`, `LEDGER.md`.

## Result (exploratory, development window only; proxy: linked by a public signal, not proven same-owner)
- Primary variant (floor 5, 10:1; 100:1 agrees), AUC against hard co-trader negatives: funder A0 0.885, S0 0.819, **AS0 0.909** (B0 0.610); transfer 0.785, 0.795, **0.812** (0.622); bundle 0.765, 0.705, **0.781** (0.562); swap (labelled case) 0.964, 0.879, **0.977** (0.586). AS0 minus B0: +0.298, +0.189, +0.218, +0.391, all paired intervals above zero. AS0 minus the better single baseline: +0.024, +0.027, +0.015, +0.013 (above zero), except transfer vs S0 +0.017 (-0.018, +0.042). Recall at 1% false-positive rate (AS0): 0.23, 0.33, 0.15, 0.31.
- Sensitivities: floors 1, 3, 10 and the template filter move AS0 between 0.73 and 0.98; the template filter changes it by less than 0.005.
- Reading: linked wallets look alike in activity and order size far more than co-traders do (one operator, one script); this is a proxy for common control in a bot-heavy population, not proof and not transferable to other wallets. The bars for B1 and B2 on this read: AS0 0.909, 0.812, 0.781, 0.977.

## How it was verified
- `scripts/verify_baselines_dev_read.py`: ALL CHECKS PASSED (standard deviations recomputed over 260,599 eligible wallets: ln activity 0.9848, median ln spend 1.7279; 4,487 sampled wallets eligible; A0, S0 and AS0 recomputed from the PnL rows for 2,400 sampled pairs; the positive and 10:1 negative pair sets are IDENTICAL to those of the B0 read; the 12 primary rows recomputed with an independent AUC, average precision and recall). Corrupting the saved pair table makes it fail.
- Refactor safety: after moving B0 onto `pairsets.py`, a replay of `b0_dev_read.py` reproduced the committed results file exactly, including the pair-set fingerprints. `pytest` passes.
- Reproducibility: the no-log run and the logged run give identical results.

## NOT verified / boundaries
- Labels and the negatives' properties are verified for the same pairs by `verify_b0_dev_read.py`; the 100:1, sensitivity and paired-difference rows are not recomputed by `verify_baselines_dev_read.py`; only sampled pairs are recomputed pair by pair.
- Negatives are co-trader pairs matched inside 30-second buckets (not uniform over all co-trader pairs); intervals resample positive clusters only; the best baseline per signal is picked on this read (descriptive).
- Exploratory: development window only; the confirmatory evaluation of RQ-a (choose on validation, locked test once) needs its own protocol written first.

## State left behind
- The bars for B1 and B2 exist. The exploration log holds 1,335 dev tests.

## Handoff
- Walker: confirm open decision 4 (a model must beat the best of A0, S0, AS0 with a paired interval above zero); decide the next RQ-a step: B1 (graph heuristic, uses only allowed edges per configuration) and B2 (gradient boosting on pair features: token overlap, co-entry timing, lead-lag, same-slot activity, size and hold-time similarity), the held-out-signal protocol code, the RQ-a confirmatory protocol. Ninad to review B0 and these baselines.
- Push the commits when ready.

## Do not redo
- Do not rerun the baselines read logged (use `--no-log`); do not tune A0, S0, AS0 on the read.
