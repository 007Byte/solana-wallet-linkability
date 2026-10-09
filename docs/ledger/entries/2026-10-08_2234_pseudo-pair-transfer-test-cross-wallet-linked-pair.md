# Pseudo-pair transfer test (cross-wallet linked pairs)

- **When:** 2026-10-08 22:34
- **Who:** Walker + agent
- **Task:** W2-PT
- **Commits:** (none yet)

## What changed
- New `scripts/pseudopair_transfer.py`, `scripts/verify_pseudopair_transfer.py`, `results/pseudopair_transfer.md`.
- The test: the model trained only on development-window SAME-WALLET halves (behaviour only, see W2-PP entry) scores pairs of DIFFERENT validation-window
  wallets (40+ tokens, 14,973 wallets). Positives: pairs linked by funder (987), swap (748), transfer (2,596) or bundle (3,978), edges rebuilt
  point-in-time for the validation window. Negatives: co-trader pairs (first buys of one token within 30 s, in no edge; 11.7M available, 300k sampled)
  and random pairs. Edge signals are labels only, never model input.

## How it was verified
- Swap and transfer pair counts among eligible wallets recomputed from raw rows with separate SQL: 748 and 2,596, exact match
  (`scripts/verify_pseudopair_transfer.py`). Funder and bundle counts were not independently recomputed.
- Same model, standardiser and feature code as W2-PP (tests pass). Seeds fixed; AUC with cluster bootstrap over components of the positive pairs.

## State left behind
- AUC against co-trader pairs (0.5 = chance), trained model vs activity-only baseline: funder 0.940 (CI 0.913 to 0.957) vs 0.688; transfer 0.790
  (0.770 to 0.922) vs 0.534; swap 0.681 (0.530 to 0.999, 19 clusters) vs 0.372; bundle 0.659 (0.585 to 0.952) vs 0.389.
- Untrained distance is at or below chance for swap, transfer and bundle (0.36 to 0.50): raw closeness does not find linked pairs; the trained model does.
- Reading: a model that only ever saw one wallet's two halves ranks wallets linked by funding (and, less sharply, by transfers, swaps, bundles) above
  co-traders. This is evidence that linked wallets share a behavioural style, and that the same-wallet fingerprint transfers in direction.
  It is NOT evidence that the style identifies a person: linked wallets are often bots running one template.

## Handoff: next steps for whoever picks this up
- Deny-list and a bot/template filter, then repeat; check whether the signal survives when template bots are removed (the key risk).
- Feature ablation (hour of day, spend, entry timing) to see what carries the transfer.
- Repeat on the locked test once under the protocol; add a second training run for model variance.
- Fold into the held-out-signal protocol as configuration C (behaviour-only).

## Do not redo
- Do not train on the linked pairs and call it transfer; the point is that training never saw an edge.

## Open questions
- How much of funder AUC is template bots? Not checked. Intervals for swap are very wide (19 clusters).
- Profile mismatch (whole-window profiles vs half-window training) not quantified.
