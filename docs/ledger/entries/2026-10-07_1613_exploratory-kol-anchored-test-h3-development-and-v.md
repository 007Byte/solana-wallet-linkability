# Exploratory KOL-anchored test (H3), development and validation windows

- **When:** 2026-10-07 16:13
- **Who:** Walker + Claude Code
- **Task:** W2-04 / H3 (exploratory)
- **Commits:** committed locally with this entry (see `git log`); not pushed at the time of writing

## What changed
- `scripts/kol_anchored_test.py` and `src/wallet_linking/baselines/kol_stats.py` (excess early-entry rate, permutation test within strata, Benjamini-Hochberg, bootstrap). `tests/test_kol_stats.py` (6 tests on synthetic data with known answers).
- `results/kol_anchored_test.md` (counts and pseudonymous ids only). Intermediate tables `data/derived/kol_rel_dev.parquet` and `kol_rel_val.parquet` (contain addresses; git-ignored).
- `docs/PREREGISTRATION.md`: disclosure that the development and validation windows were looked at (exploratory), locked test untouched.

## How it was verified
- Statistic: synthetic tests (detects a planted effect, calibrated under the null, matching removes a pure wallet-type difference, ties, BH by hand).
- Pipeline: 24 anchor-wallet before/same/after counts recomputed from the raw trade files in plain Python: 0 mismatches. The relation SQL was also checked on a tiny known example.
- **Not verified:** control-balance diagnostics beyond the stratum matching; no shared null model; minimal deny-list (572 wallets: MELT exchange accounts and hubs with degree over 200); the linked-wallet sets come from edge tables that were verified separately.

## Result (exploratory, not confirmatory)
- Anchors: development 71 KOL and 213 placebo; validation 83 KOL and 249 placebo (20+ tokens in the window, 5+ usable events). Locked test not run.
- No support for H3. Mean excess early-entry rate (linked minus matched controls), KOL anchors: funder -0.34 (5 anchors) dev, -0.20 (3 anchors) val; transfer +0.01 dev, -0.08 val (interval excludes zero on the negative side); bundle -0.07 dev, -0.04 val; any signal -0.02 dev, -0.07 val. Placebo anchors look the same (any signal: +0.01 dev, -0.07 val). No anchor has Benjamini-Hochberg q below 0.05 in any row. Swap links gave no usable anchors.
- Reading: linked wallets, if anything, enter slightly after the KOL. Funder links exist for only a handful of KOL anchors. This tests wallets that have on-chain link evidence; it does not test coordination without such links (that is B0 with the null model).

## State left behind
- Results and docs updated; changes committed locally and not pushed.

## Handoff: next steps for whoever picks this up
- Build the deny-list (W2-01), B0 candidate generation (W2-02) and the shared null model (W2-03); then re-run the KOL-anchored test properly (richer matching, lead-time windows) and, only after G0 is agreed and the code is frozen, run the locked test once.
- Consider whether the negative excess for transfer links is mechanical (links that exist because tokens were passed on after the anchor bought) before interpreting it.

## Do not redo
- Do not run the locked test window with this script (it refuses); do not re-tune this exploratory version against the validation window.

## Open questions
- Should the anchor rule add a minimum number of linked wallets per anchor? Should lead-time windows (for example entries within 60 seconds before) be pre-registered?
