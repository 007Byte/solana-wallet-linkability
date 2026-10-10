# Pair features implemented and independently verified (E-027, D45)

- **When:** 2026-10-09 21:03
- **Who:** Walker + agent
- **Task:** W2-34
- **Commits:** local commit of this entry; NOT pushed

## What changed
- `src/wallet_linking/eval/pairfeatures.py` (new): features P01 to P30 and G01 to G06 of `docs/PAIR_FEATURES_SPEC.md` (Amendment 1), symmetric, point in time, with one qualifying-token exclusion rule for every pair and the leakage matrix per configuration (A, B_tier1, B_bundle, C).
- `scripts/pair_features_dev_read.py` (new): computes the features for the same dev pair sets as E-024 to E-026 (floor 5, deny-list; 440,000 rows, 405,737 distinct pairs, 210,563 wallets) and writes `results/pair_features_dev.md` (counts only; logged `artefact_counts` and `nan_share`). Intermediates in `data/derived/verify_pf_*.parquet` (git-ignored).
- `scripts/verify_pair_features.py` (new), `tests/test_pairfeatures.py` (new, 5 tests), spec Amendment 1(e) (P16 undefined without tokens; X-24), E-027 record completed, D45, W2-34 done, M7 in progress, STATUS, results index, CLAUDE map.

## How it was verified
- `python scripts/verify_pair_features.py`: 5 checks pass: leakage matrix identical to an independently written one; edge indicators; P01 to P30 recomputed from PnL rows and raw trades for 480 sampled pairs (0 mismatches); qualifying-token exclusion rule (0 disagreements); G05 and G06 for 5 variants (0 mismatches).
- Negative control: a corrupted copy of the feature table (P13 + 1, G03 zeroed) makes 2 checks fail; restored file passes.
- `pytest`: unit tests pass; the `--no-log` replay of the dev read equals the logged result file except for the exploration-log count line.

## State left behind
- Dev features exist; no model, no AUC, no validation features. Key descriptive finding: the qualifying token is excluded for 100% of negatives and 58 to 99% of positives (co-trade artefact), timing features are defined for 19 to 70% of positives vs 4 to 35% of negatives, P16 undefined for 25.6% of positives vs 1.9% of negatives.

## Handoff: next steps for whoever picks this up
- E-028 (W2-35): B1 and B2 dev reads, only on Walker's go; the restricted evaluation and a coverage check per feature group are mandatory before reading any gain over AS0.

## Do not redo
- Do not recompute features with a different exclusion rule; changes need a spec amendment and a deviation entry.

## Open questions
- Verification covers a 480-pair sample, not all pairs; the PnL and edge tables rely on their own verify scripts.
- Open decision 4 (B2 must beat the best of A0, S0, AS0) still awaits Walker's confirmation (X-17).
