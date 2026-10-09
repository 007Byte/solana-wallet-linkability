# G-KOL go recorded; B0 defined and first development read (RQ-a), verified

- **When:** 2026-10-09 19:15
- **Who:** Walker + agent
- **Task:** W2-02, W2-04
- **Commits:** `db57db1` (audit fixes) was pushed first; the commits of this entry are NOT pushed

## What changed
- **G-KOL: GO recorded by Walker (D38).** `PHASES.md` gate row, `TASKS.md` W2-04, `STATUS.md`, the team brief. The criterion was met (80 seed wallets against 30 needed); the KOL track had already run as H1 on all three windows.
- **RQ-a starts with B0.** The B0 definition was written and committed before the first run (commit `f70309a`, `docs/EVAL_SPEC.md` 6.1, `docs/PREREGISTRATION.md` "B0 first development read", D39): K = 10 first buyers, minimum 3 shared tokens, Poisson-binomial permutation null, no fitted parameters; first read on the development window against hard co-trader negatives (10:1 and 100:1), naive shared-token count as the bar, declared sensitivities (K, s_min, activity floor 1/3/5/10, template filter). W2-02 ("B0 candidate generation") is reinterpreted as this RQ-a pair baseline; the per-anchor candidate table of the original wording was replaced by the H1 matched-placebo design.
- New code: `src/wallet_linking/baselines/b0.py` (+ `tests/test_b0.py`, including a null-calibration test), `scripts/b0_dev_read.py`, `scripts/verify_b0_dev_read.py`, `results/b0_dev_read.md`. Entry-rank ties (same transaction) are broken by wallet address (written into the spec).
- Documents updated: `PREREGISTRATION.md` outcome paragraph, `PHASES.md` (D38 to D40), `TASKS.md`, `STATUS.md`, `results/README.md`, `CLAUDE.md`, `LEDGER.md`, `docs/TEAM_BRIEF.docx` and `.pdf` (rebuilt, two pages; body font reduced from 9 to 8.5 pt to fit).

## Result (exploratory, development window only)
- B0 AUC against hard co-trader negatives (10:1; 100:1 agrees): funder 0.610 (0.564, 0.645), transfer 0.622 (0.515, 0.682), bundle 0.562 (0.524, 0.584), swap (labelled case) 0.586 (0.570, 0.608). Naive shared-token count: 0.554, 0.645, 0.524, 0.618: B0 is above it for funder and bundle only. **Activity level alone is much stronger: 0.885, 0.785, 0.765, 0.964.** Recall at 1% FPR 0.01 to 0.11. B0 is defined for 40% (funder), 72% (transfer), 35% (bundle), 26% (swap) of positives, against 15% to 42% of negatives; undefined pairs rank last.
- Sensitivities (K = 5 and 20, s_min = 2 and 5, floors 1, 3, 10, template filter on) move AUCs by a few hundredths; lower floors lower it as coverage collapses. No parameter was changed by this read.
- Reading: B0 is a weak tier-3 baseline; most of what separates linked pairs from co-traders is activity level, which is also what the earlier proxy and ablation results suggested. The bar for B1 and B2 is the activity-only and size-only baselines.
- **Follow-up (same day, `scripts/b0_covered_only.py`, `results/b0_covered_only.md`, logged, checked by `verify_b0_dev_read.py` section 5): B0's AUC is a coverage effect.** The bare indicator 'score defined' has AUC 0.57 to 0.65 (linked pairs more often share at least 3 tokens); among pairs where B0 is defined its AUC is 0.25 (funder), 0.42 (transfer), 0.46 (bundle), 0.47 (swap), i.e. at or BELOW chance, while the naive count among those pairs is 0.52 to 0.70. The negatives are co-traders (co-early by construction) and most linked pairs share one or two tokens in the 45-day window. Not a sample-size problem (tens of thousands of positive pairs). My first summary above and in the pre-registration paragraph ("a small signal about linkage") was too generous and is corrected there.

## How it was verified
- `scripts/verify_b0_dev_read.py`: ALL CHECKS PASSED (s, c, E and V recomputed from the PnL rows for 1,200 sampled pairs; all 2,333 sampled wallets eligible; 600 sampled positives linked by their signal in the raw sources, swap and transfer rows, bundle membership, funder signer clusters; 600 sampled negatives in no relationship and sharing a token in the same 30-second bucket; the 10:1 primary rows recomputed with an independent AUC, average precision and recall). Corrupting the saved pair table makes it fail. `pytest` passes.
- Reproducibility: two replays are identical and equal the final logged run (pair-set fingerprints are printed in the results file).

## Incident (disclosed)
- The first logged run (120 tests, 17:30) was NOT reproducible: the order of SQL results fed the seeded sampling, and floating-point sums in a thread-dependent order created artificial ties in the B0 score. Fixed (sorted pair arrays, rank ties broken by wallet address, scores rounded to 1e-9) and re-run; the reference run is the last logged one. The 120 rows of the first run stay in `results/exploration_log.csv` (they count toward the family: 1,179 dev tests in total after the B0 read).

## NOT verified / boundaries
- The 100:1 and sensitivity rows share the code path but are not recomputed by the verify script (only the primary 10:1 rows are); negatives are not uniform over all co-trader pairs (rows are matched inside 30-second buckets, two offsets); funder shortage at 100:1 (868,727 negatives available against 1,000,000 wanted) is visible in the pair counts; bootstrap intervals resample positive clusters only (the token-cluster bootstrap is for the confirmatory run). The label sources are checked against the raw rows only for sampled pairs.
- Exploratory: dev window only; validation and the locked test were not touched; a confirmatory RQ-a evaluation needs its own protocol written first.

## Handoff
- Walker: the next RQ-a steps are B1 (graph heuristic) and B2 (gradient boosting on pair features) with the activity-only and size-only baselines as the bar, the held-out-signal protocol code, and the RQ-a confirmatory protocol (validation to choose, locked test once). Ninad is to review B0, the deny-list, the template filter and the ablation.
- Push the commits when ready.

## Do not redo
- Do not rerun `b0_dev_read.py` logged (use `--no-log`); do not change K, s_min or the primary floor because of this read.
