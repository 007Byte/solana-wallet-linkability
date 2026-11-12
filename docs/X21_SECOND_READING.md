# X-21: second reading of the RQ-a protocol and code

Ninad, 3 Nov 2026. Closes the open item in `STATUS.md` section 5 ("approvals on
Walker's word, not documented by Ninad") and the "Ninad's second reading" entry
under reviews and approvals.

Read on a clean checkout of `main` on my own machine, with the derived tables
and locked-test artefacts received 2 Nov and hash-checked against
`MANIFEST_data_sha256.txt`. The content digest of `verify_pf_pairs.parquet`
recomputes to `352b6425c555`, matching `FROZEN_DIGESTS` in
`rqa_locked_test_run.py`.

## 1. What I ran

`python scripts/verify_rqa_locked_test_run.py --window test`

All eight checks pass, including the two that matter most for an independent
reading: metrics, best baselines, recalls and differences recomputed with
sklearn for 36 rows with no mismatches, and the bootstrap intervals and
one-sided p-values re-implemented and recomputed for 33 rows with no
mismatches. The Holm adjustment over 9 cells and the H2-by-signal verdict also
recompute. The logged rows equal the result rows.

`python scripts/verify_rqa_test_prep.py`

Nine of ten checks pass: the wallet dictionary, the positives and negatives per
cell, the 10:1 stratification by activity decile, the negative sampling rule,
the small-cell rule and family size. The tenth fails and the cause is
established below; it is not a result error.

`pytest`: 96 passed, no skips (the seed-leak guard now runs here).

## 2. The one failing check, diagnosed

`verify_rqa_test_prep.py` reports FAIL on "the logged sha256 checksums of the
inputs equal freshly computed values". Six of the seven hashed inputs are
parquet tables and match. The seventh is `results/model_val_read.md`, a tracked
text file.

- logged in `results/rqa_test_prep_log.csv`: `7761be3d71be...`
- computed from the file as checked out here: `adee9095a98e...`
- computed after restoring CRLF line endings: `7761be3d71be...`, an exact match

`.gitattributes` sets `* text=auto eol=lf`, so git stores and checks out LF
while the logged value was taken from a CRLF copy. The check therefore cannot
pass on macOS or Linux. The content itself is fine: check 1 of
`verify_rqa_locked_test_run.py` compares the *content* of the same file against
the saved E-028 step 2b choice and passes.

Two other instances of the same bug, found while setting up:

- `docs/ninad_handoff/MANIFEST_sha256.txt`: four of the five seed files fail,
  and all four match after restoring CRLF. The eight binary artefacts pass.
- `MANIFEST_data_sha256.txt` itself has CRLF line endings, so `shasum -c`
  cannot parse it without `tr -d '\r'` first.

Suggested fix, one change covering all three: hash the LF content that git
actually stores, or mark those paths `-text` in `.gitattributes`. Worth
settling before M10, since a clean-checkout regeneration on a second machine is
exactly this scenario.

## 3. Also found while verifying

- **Rebuilt parquet files fail byte-hash comparison even when the data is
  identical.** My own October `wallet_token_pnl_pre.parquet` and the four edge
  tables matched your row counts exactly but hash differently; the verifiers
  passed once I used your copies. `digest()` in `rqa_locked_test_run.py`
  already does the right thing by hashing sorted dataframe content instead.
  The M10 regeneration check should compare recomputed numbers or content
  digests, never file hashes.
- **`pyarrow` is missing from `requirements.txt`** although `rqa_locked_test_run.py`
  calls `pd.read_parquet`. It is presumably pulled in indirectly on your
  machine.

## 4. Code read

`src/wallet_linking/baselines/b2.py`, `src/wallet_linking/eval/pairfeatures.py`,
`src/wallet_linking/eval/heldout.py`, `src/wallet_linking/eval/matching.py`,
and the fold handling in `scripts/model_dev_read.py`, against
`docs/PAIR_FEATURES_SPEC.md` sections 5 and 7.

Checked and correct as described:

- The leakage matrix. `feature_set("C", s)` returns behaviour features only,
  and for `transfer` and `funder` `CONTAMINATED_BY` is empty, so all thirty
  P features are available; for `swap` and `bundle` the TIMING, LEADLAG, SLOT
  and EARLY groups are dropped. `allowed_signals` returns nothing for C, so no
  G feature can reach a C model.
- **Folds are strictly wallet-disjoint.** `wallet_folds` puts positive-linked
  wallets in one fold through connected components; `model_dev_read.py` marks a
  pair with `fold = -1` when its two wallets fall in different folds, trains on
  `(fa != k) & (fb != k)` and tests only on `fold == k`. Straddling pairs are
  excluded from testing rather than leaking, and the coverage is logged.
- The qualifying-token exclusion is applied to every pair, positives included,
  so S-based features are not inflated for negatives by the token that created
  the pair.
- Seeds are derived from the cell name via CRC32, so folds, the B2 fits and the
  bootstraps are reproducible rather than ambient.

## 5. Three questions before I sign off without conditions

1. **P09's standard-deviation pool for configuration C.** `compute()` documents
   `sd` as the standard deviations "over the eligible wallets of the variant",
   but `cells()` sets `variant: None` for every C cell. Which pool supplies the
   two numbers there, and is it the same pool as for the A cells? If not, P09
   is not comparable across configurations, and H4 inherits whichever pool C
   uses.
2. **B2's early stopping is not wallet-disjoint.** `b2.fit` passes
   `early_stopping=True, validation_fraction=0.1`, which sklearn splits at
   random over rows, so the stopping criterion can see rows sharing wallets
   with the training rows inside a fold. The outer folds are clean, so this is
   a small optimism in B2 rather than a leak into the test set, and it makes
   H4's comparison harder rather than easier. Is it already disclosed
   somewhere I have not read?
3. **The qualifying-token exclusion removes exactly one token per pair**
   (`row_number() ... = 1` over tokens with a gap under 30 s). For a negative
   that is the token that created the pair. For a positive with several
   near-simultaneous tokens the others remain. Symmetric in count, but the
   removed token means something different on each side. I assume this is
   deliberate and matches spec section 6.1; please confirm.

## 6. Sign-off

On what I have read and run, the RQ-a locked-test result reproduces
independently and the protocol decisions are sound as implemented. I am content
to be recorded as the second reader once the three questions in section 5 are
answered, and I do not expect any of them to change the result.

The checksum issue in section 2 should be fixed before M10 but is a
reproducibility defect in the verification chain, not an error in the RQ-a
numbers.


## 7. Reply to the three questions (12 Nov, drafted by Walker's agent from the code; awaiting Ninad's confirmation)

Read from `scripts/pair_features_dev_read.py`, `scripts/rqa_locked_test_run.py`, `scripts/rqa_test_secondary.py`, `src/wallet_linking/eval/pairfeatures.py`, `src/wallet_linking/baselines/b2.py`, `docs/PAIR_FEATURES_SPEC.md` and `docs/DEVIATIONS.md`. Nothing was run.

1. **P09's standard deviations.** One pair of constants serves every configuration, signal and window: ln activity 0.985 and median ln spend 1.728 (`results/pair_features_dev.md` line 5 and `pair_features_val.md` line 5). They are computed once from the primary development variant (`pair_features_dev_read.py`, lines 69 and 70: all eligible development wallets with activity above 0, floor 5, no template filter) and saved as `verify_pf_sd.parquet`. Every other run reads that file: the other development variants (line 72), validation (spec section 7, "no window-specific constants"), the locked-test run (`rqa_locked_test_run.py` line 197, with the file's digest frozen in `FROZEN_DIGESTS`, so the run refuses to start if it differs) and the secondary variants of E-036 (`rqa_test_secondary.py` lines 113 and 114). The A, B and C cells therefore share one P09, and so do AS0 and B2, because AS0 is `-P09`. The docstring of `compute()` ("over the eligible wallets of the variant") is stale, and `variant: None` in `heldout.cells()` describes the evaluation cells, not the constants. The only comparability limit is that the constants come from the development window, so P09 on validation and test is measured against development spread, by design.
2. **Early stopping.** Partly disclosed, and the frozen spec and the code disagree. The spec (section 7, B2) says "early stopping on a development hold-out fold"; the code (`b2.fit`) uses scikit-learn's internal early stopping (`validation_fraction=0.1`, 10 rounds of patience, at most 300 iterations), which splits the training rows at random, so rows sharing a wallet can sit on both sides of that split. `docs/METHODS_AND_STATISTICS.md` line 52 says "a random 10% of the training pairs". The outer folds and the test pairs are untouched by it; it only chooses the number of boosting rounds. A leaky stopping split would tend to stop later, not earlier, so it should lower held-out scores rather than raise B2's advantage, but this was not measured. Now logged as X-54, and the paper's Sections 4.2 and 10 say the direction is unmeasured. A fixed-iteration rerun on development would quantify it.
3. **One qualifying token per pair.** Deliberate, and a symmetric rule, but the removed token is not always the token that created a negative pair. The spec first said "negatives: the sampled token; positives: the earliest shared token within 30 s". Amendment 1 (X-23, 9 Oct, before any feature was computed) replaced that with one rule for every pair, because the pair pool does not keep the sampled token: the earliest shared token with an entry gap under 30 s (`pairfeatures.py` lines 146 to 148, `row_number() ... = 1`). For a negative that is the sampled token only if it is also the earliest of its near-simultaneous shared tokens; any other near-simultaneous tokens stay in the shared set. For a positive with no near-simultaneous token nothing is removed (the 57.8%, 73.8% and 76.8% in `pair_features_dev.md`). The count is symmetric (at most one token), the meaning is not, which is why the restricted evaluation (co-trading positives against all negatives) is mandatory and governs (spec 6.1, E-028, E-034). The same rule is what the delayed-entry artifact exploits (X-43).

Ninad's sign-off is still his to give; none of the three changes a result.
