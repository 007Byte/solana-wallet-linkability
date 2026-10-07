# KOL-anchored test (EXPLORATORY)

Hypothesis H3 of `docs/PREREGISTRATION.md`, run **before** gate G0, the shared null model and the full deny-list exist, so it is exploratory. **Development and validation windows only; the locked test was not run.** Counts and pseudonymous ids only.

Question: do wallets linked to a KOL anchor enter a token before the anchor more often than matched control wallets that traded the same tokens? 'Excess' = linked before-share minus the stratum-matched control before-share (ties dropped). Anchor = 20+ tokens first bought in the window and at least 5 events (not the first buyer, 1+ SOL spent). Controls are matched on tokens-traded decile and usual entry-rank quintile; 1000 permutations within strata; Benjamini-Hochberg across anchors; placebo anchors are ordinary wallets with the same eligibility.

## dev window

71 KOL anchors, 213 placebo anchors, share of co-presences that were ties (same transaction position): 0.0%.

| linked by | group | anchors with linked co-traders | median linked wallets | mean excess (95% CI) | anchors with excess > 0 | BH q < 0.05 |
|---|---|---|---|---|---|---|
| funder | KOL | 5 | 1 | -0.342 (-0.508, -0.176) | 0 of 5 | 0 |
| funder | placebo | 13 | 1 | -0.120 (-0.287, +0.058) | 5 of 13 | 0 |
| transfer | KOL | 61 | 5 | +0.012 (-0.055, +0.079) | 31 of 61 | 0 |
| transfer | placebo | 29 | 3 | -0.072 (-0.178, +0.030) | 9 of 29 | 0 |
| bundle | KOL | 44 | 7 | -0.070 (-0.135, -0.002) | 16 of 44 | 0 |
| bundle | placebo | 47 | 4 | +0.037 (-0.047, +0.115) | 25 of 47 | 0 |
| swap | KOL | 0 | | | | |
| swap | placebo | 0 | | | | |
| any signal | KOL | 67 | 8 | -0.020 (-0.062, +0.024) | 30 of 67 | 0 |
| any signal | placebo | 73 | 3 | +0.008 (-0.057, +0.072) | 36 of 73 | 0 |

## val window

83 KOL anchors, 249 placebo anchors, share of co-presences that were ties (same transaction position): 0.0%.

| linked by | group | anchors with linked co-traders | median linked wallets | mean excess (95% CI) | anchors with excess > 0 | BH q < 0.05 |
|---|---|---|---|---|---|---|
| funder | KOL | 3 | 1 | -0.203 (-0.601, +0.168) | 1 of 3 | 0 |
| funder | placebo | 13 | 2 | -0.170 (-0.331, -0.025) | 5 of 13 | 0 |
| transfer | KOL | 66 | 4 | -0.082 (-0.128, -0.037) | 20 of 66 | 0 |
| transfer | placebo | 42 | 2 | -0.053 (-0.148, +0.041) | 18 of 42 | 0 |
| bundle | KOL | 49 | 5 | -0.038 (-0.099, +0.030) | 17 of 49 | 0 |
| bundle | placebo | 43 | 2 | -0.060 (-0.149, +0.027) | 13 of 43 | 0 |
| swap | KOL | 0 | | | | |
| swap | placebo | 0 | | | | |
| any signal | KOL | 73 | 8 | -0.069 (-0.110, -0.026) | 23 of 73 | 0 |
| any signal | placebo | 79 | 2 | -0.068 (-0.135, -0.006) | 26 of 79 | 0 |

## How to read this

- A positive mean excess with an interval above zero, clearly larger than the placebo row, would support H3 for that evidence type. Intervals that include zero, or KOL rows no different from placebo rows, mean no support.
- **Swap and bundle links put the linked wallet in the same transaction or slot as the anchor**, so their entries are mostly ties and cannot show 'before'; read the funder and transfer rows. **Transfer links** can be mechanically 'before' (a sender must have held the tokens).
- Exploratory: no gate G0, no shared null model, minimal deny-list, matching on only two features. Linked-wallet counts are small for funder links (few KOL wallets have one). Do not quote these as confirmatory results.
