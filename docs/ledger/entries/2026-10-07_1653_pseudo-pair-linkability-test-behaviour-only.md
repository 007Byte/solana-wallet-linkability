# Pseudo-pair linkability test (behaviour only)

- **When:** 2026-10-07 16:53
- **Who:** Walker + agent
- **Task:** W2-PP
- **Commits:** (none yet)

## What changed
- New `src/wallet_linking/baselines/pseudopair.py` (split, behaviour features, rank metrics, bootstrap), `scripts/pseudopair_linkability.py`
  (train on development, evaluate on validation; refuses the locked test), `scripts/verify_pseudopair_inputs.py`, `tests/test_pseudopair.py`
  (8 tests), `results/pseudopair_linkability.md`. scikit-learn added to requirements.
- The test: each wallet with 40+ tokens in a window is split into two halves (time, or interleaved). Behaviour only (spend, entry position,
  entry delay, holding time, swaps per token, ROI, hour of day; no edge signal, no token identity, no activity count). Question: is half A
  matched to half B among 3,000 random validation wallets? Gradient boosting on pair features is trained on development wallets (15,098).

## How it was verified
- `pytest`: all pass. Synthetic wallets with known styles are matched far above chance; identical styles give chance; ranks checked by hand.
- Two bugs found and fixed before reporting: (1) the pair grid for scoring used `np.hstack` on 3-D arrays and scrambled features (model scored
  at chance); now `pair_design_grid`, tested against row-by-row `pair_design`. (2) `log_n_tokens` identified wallets for free because the
  halves have equal size by construction; removed, with a test. Numbers before that removal (52% top-1) must not be quoted.
- `scripts/verify_pseudopair_inputs.py --sample 30`: wallet x token sets and first-buy times for 30 validation wallets recomputed from raw
  trades agree exactly (2,796 of 2,796 rows).
- Final run is reproducible: two runs gave identical tables.

## State left behind
- Result (time halves, 3,000 validation candidates, chance top-1 0.0003): untrained distance 12.1% top-1 (CI 10.9 to 13.3); gradient boosting
  27.9% top-1 (26.3 to 29.6), 60.1% top-10, 43.4% of true pairs above the 0.1% false-pair threshold. With 500 candidates 51.6% top-1.
  By activity: 40-79 tokens 23.0%, 80-199 33.3%, 200+ 48.4% top-1. Interleaved halves (easy bound): 77.4% top-1.
- Reading: behaviour alone carries a strong, activity-dependent fingerprint for a single wallet. This is a PROXY: it is not proof that two
  different wallets of one owner share it.

## Handoff: next steps for whoever picks this up
- Apply the same matcher to cross-wallet pairs (funder, swap, transfer tiers) as configuration C of the held-out-signal protocol: how well
  does a model trained on same-wallet halves score pairs known to be linked? That is the real transfer question (risk R6).
- Add the deny-list and a bot/template filter, then repeat: the clearest failures are probably template bots.
- Add held-out-token matching (halves with no shared tokens are already used; add a feature ablation to see which features carry the signal).
- Not yet run on the locked test; do that once under the protocol.

## Do not redo
- Do not add an activity-count feature, or any feature that the split makes equal in both halves. Do not tune features until the number rises.

## Open questions
- Is the signal mostly template bots running at different intensities, or varied behaviour? Not checked.
- Hour-of-day features may encode machine schedules; ablation not run.
- Bootstrap intervals ignore model-training variance (one training run).
