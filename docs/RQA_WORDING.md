# How RQ-a results are worded (written 10 Oct 2026, D49; update whenever an RQ-a result lands)

Purpose: the RQ-a numbers (B1, B2, baselines) are easy to over-read. This file fixes the sentences that may be used in the report, the slides and conversations, and the sentences that may not, in the way `docs/H1_WORDING.md` does for H1. Numbers come from `results/` only; each sentence names its evidence (register entry) and its status.

## 1. What the positives and negatives are
- **Positives** are wallet pairs linked by a public on-chain signal (funder, transfer, bundle; swap as a small labelled case). They are a **proxy for common control**, not proven same-owner pairs. The linkable population is small (about 12% of wallets) and bot-heavy.
- **Negatives** are hard co-trader pairs (same token, first buys within 30 s, linked by no signal), 10:1 or 100:1, stratified by the activity decile of the less active wallet.
- Say "pairs linked by a public signal" or "signal-linked pairs"; never "same-owner pairs", never "linked wallets" without the qualifier.

## 2. Sentences that may be used (with evidence)
| Claim | Wording | Evidence, status |
|---|---|---|
| Label-free similarity | "Similarity of activity and typical trade size alone separates signal-linked pairs from hard co-trader negatives (AUC 0.78 to 0.91 on development for funder, transfer and bundle; swap, a labelled case only, reaches 0.98)." | E-026, exploratory |
| Co-entry | "Early-buyer co-occurrence adds nothing beyond coverage against co-trader negatives: its AUC is a coverage effect." | E-024, E-025, exploratory |
| Model gain | "A gradient-boosting model on behavioural pair features separates signal-linked pairs from hard negatives better than the best label-free baseline on development (out of fold) and on the later validation window: configuration C AUC 0.962 to 0.966 for funder, transfer and bundle against 0.739 to 0.884 for activity-and-size similarity; the gain holds in the co-trading-restricted evaluation and for pairs of wallets not seen in training." | E-028 steps 1 and 2b, exploratory hold-out (validation tuned on, X-28) |
| What carries it | "For funder and transfer the gain is spread over redundant behaviour groups (trade size, token overlap, time of day, activity); for bundle trade size carries it." | E-029, exploratory |
| Robustness | "The gain over the label-free baseline does not depend on the activity floor (1 to 10) or the template filter, nor on the 30-second bucket offset used to sample the negatives." | E-030, E-031, exploratory |
| What a score means | "A high B2 score means the two wallets behave like one script (similar activity, trade size and daily schedule); linked wallets with different roles score low and unlinked look-alike co-traders score high." | E-032, exploratory |
| Locked test (confirmatory) | "In the locked-test window, a gradient-boosting model on behavioural pair features, fixed beforehand, separated transfer-linked pairs from hard co-trader negatives better than the best label-free baseline in configuration C (AUPRC difference +0.604; Holm-adjusted p 0.021). For funder-linked and bundle-linked pairs the difference was positive but not supported by the pre-registered rule (adjusted p 0.322 and 0.275)." | E-034, confirmatory |
| Locked-test robustness | "The transfer result does not depend on the activity floor (1 to 10), the template filter or the bucket offset of the negatives (E-036). For funder and bundle the gain is positive in every variant but its size and lower bound depend on the population definition." | E-036, exploratory, after the confirmatory result |
| Size-matched negatives | "The model's gain over the label-free baselines does not come from similar median trade size: with unlinked pairs matched to the positives on trade-size gap, activity-and-size similarity falls to chance and the gain remains (development window, E-040)." | E-040, exploratory |
| Graph heuristic | "A heuristic that uses only edges of other signals (B1) is far below the label-free baseline for funder, transfer and bundle." | E-028, exploratory |

## 3. Sentences that may NOT be used
- "Wallets can be linked / identified / attributed" or any sentence about a person or an owner.
- "B2 recovers X% of linked wallets" (the metric is a ranking of pairs against hard negatives, not a recovery rate of owners).
- Any swap number as a behavioural result: swap positives share one transaction, so every behaviour group separates them by construction (X-27). Swap is reported only as a labelled case, never pooled and never in a headline.
- Any configuration A or B gain as a behavioural gain: edge features of other signals are inflated by the negative sampler (X-26). Configuration C is the clean behavioural read.
- "Confirmed" or "significant" for RQ-a funder or bundle: the locked test (E-034) did not support H2 for them. Only transfer is supported, and only in configuration C. The validation window was used for model choice (X-28).
- Comparing AUPRC levels between development (ratio about 3:1, X-25) and validation (10:1); compare differences against the baseline on the same pairs.

## 4. Mandatory qualifiers (travel with every RQ-a number)
Proxy labels in a bot-heavy population; the confirmatory result is for one window (locked test, 14 Feb to 2 Mar 2025, a regime shift at its end) and holds for transfer only (E-034); configurations A and B do not count for the verdict (X-26); hard co-trader negatives stratified on the less active wallet's activity only; one data source and period; the gain is an association with strongly self-similar (script-like) wallet pairs, not evidence about owners; dev numbers are optimistic by the grid selection; the model fitting is verified by determinism only.

## 5. When this file must be updated
After the sensitivity analyses (floor, template filter, calibration, failure analysis) and after the locked-test run for RQ-a: add the confirmatory sentence and its status, and re-check section 3. **Done 20 Oct (E-034, E-036): the locked-test and robustness sentences are in section 2.**
