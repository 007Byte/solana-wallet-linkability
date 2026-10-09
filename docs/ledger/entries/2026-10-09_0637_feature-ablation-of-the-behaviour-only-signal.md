# Feature ablation of the behaviour-only signal

- **When:** 2026-10-09 06:37
- **Who:** Walker + agent
- **Task:** W2-09
- **Commits:** (none yet)

## What changed
- New `scripts/feature_ablation.py` and `results/feature_ablation.md`. Design fixed in advance and report-only: 7 feature groups (spend, entry position, entry delay, exit and holding,
  swaps per token, outcome, hour of day); full model, leave-one-group-out, one-group-only. Population: deny-list and template filter applied, development train, validation test (13,325 wallets).
  Measures: AUC vs co-trader pairs (funder, transfer, bundle; drop vs the full model with a paired cluster bootstrap) and same-wallet top-1 among 1,000 candidates.

## How it was verified
- Feature groups checked to cover all 17 features exactly once. The label construction mirrors `scripts/pseudopair_transfer.py`; the full-model row reproduces that script's numbers
  (funder 0.921, transfer 0.798, bundle 0.783). The same-wallet top-1 uses 1,000 candidates, so it is not comparable to the 3,000-candidate figure (27.9%) elsewhere.
- Not independently recomputed by a second implementation. One training run per row.

## State left behind
- Full model: funder 0.921, transfer 0.798, bundle 0.783, same-wallet top-1 38.5% (CI 35.5 to 41.3), top-10 72.0%.
- Without spend: transfer AUC drops 0.105 (CI 0.044 to 0.115), funder 0.032, bundle 0.025; same-wallet top-1 falls to 22.7%. No other group costs more than 0.011 AUC.
- Spend alone: funder 0.876, transfer 0.827 (above the full model), bundle 0.763; same-wallet top-1 10.2%. Every other group alone gives 0.59 to 0.74 AUC and under 5% same-wallet top-1.
- Exit and holding (top-1 down to 32.3%) and hour of day (31.7%) matter modestly for same-wallet matching; hour of day adds little to the transfer.
- Reading: the behaviour-only transfer is mostly "linked wallets size their buys alike". That is a low-dimensional, easily changed behaviour (relevant to RQ-c).

## Handoff: next steps for whoever picks this up
- Test whether similar spend is just similar funding: wallets funded or topped up with the same SOL amount will size trades alike. Needs funded or transferred amounts; check what the data records.
  Compare pairs whose funding amounts differ with pairs whose amounts match.
- Ninad: review `feature_ablation.py`. Consider a transfer-specific model (trained on pairs) as a separate, clearly labelled baseline; the same-wallet model was not trained for this task.
- Include the ablation framing (spend dominates) in the evaluation spec and the presentation.

## Do not redo
- Do not read the leave-one-out and one-only tables as a ranking of importance; groups are correlated. Do not prune features from them without a pre-registered plan.

## Open questions
- Is spend similarity style or a funding artefact? Not tested.
- Why does spend alone beat the full model on transfer? Probably the extra features add noise for that task; not tested.
