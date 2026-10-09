# Template-bot filter v1 (fails: flags 95 percent)

- **When:** 2026-10-09 01:00
- **Who:** Walker + agent
- **Task:** W2-08
- **Commits:** (none yet)

## What changed
- New `src/wallet_linking/parse/templates.py` (radius, unlinked-neighbour counts, flag), `scripts/build_template_filter.py`, `tests/test_templates.py` (5 tests),
  `results/template_filter_summary.md`. `scripts/pseudopair_transfer.py` gained `--templates` (use with `--denylist`); it has NOT been run.
- Rule v1, fixed before any result: a wallet is TEMPLATED if, in either half profile, 10 or more other wallets within a radius (median distance between a wallet's own two
  halves) have a near-identical profile and are not linked to it by any edge. The "not linked" clause protects one operator's own wallets.

## How it was verified
- `pytest`: clones of one template flagged, distinct wallets not; linked clones not flagged; the neighbour count subtracts only linked clones (hand-checked 9 and 29);
  radius is the median own-half distance; threshold inclusive. Counting code was not checked against a second independent implementation.

## State left behind
- RESULT: v1 FAILS. It flags 94.8% of validation wallets (14,030 of 14,806) and 95.1% of development wallets (14,271 of 15,011), at every activity level (92 to 96%) and with or
  without edges (92% vs 95%). Unusable as a filter. The transfer test was therefore not rerun with it.
- Cause: the own-half radius (about 2.4 standardised units) is wide because half profiles are noisy, so nearly every wallet has 10+ neighbours inside it. The sensitivity table
  shows a knife edge: 0.5x radius flags 2 to 3%, 1x flags 95%. Most wallets' style is not distinctive at half-profile noise, consistent with 28% top-1 in the same-wallet matcher.
- Derived files `data/derived/templates_dev.parquet` and `templates_val.parquet` hold the v1 flags (not in git).

## Handoff: next steps for whoever picks this up
- Proposed v2 (not built; needs the human's go): flag the densest 10% of wallets by distance to their 10th unlinked neighbour (no absolute radius, non-degenerate by
  construction); fix 10% in advance and report 5% and 20% as sensitivities; then run `pseudopair_transfer.py --denylist --templates`.
- Do not choose v2's parameters from the AUC outcome. Record v1's failure alongside v2 in the evaluation spec.

## Do not redo
- Do not shrink the v1 radius until the share looks reasonable; that is tuning on the filter's own output.

## Open questions
- Whether any distance-based "template" notion is meaningful when most profiles are not distinctive. A bot filter built from non-behavioural evidence (same program, same fee pattern) may be cleaner.
