# MELT data notes

Findings from validating the Parquet conversion against the raw files (`scripts/validate_data.py`,
report in `results/data_validation.txt`). The conversion itself is faithful: per-token row counts match the raw
files exactly and 6,000 sampled raw records match field by field. The items below are properties of the
source data, not conversion errors. Parsers should respect them.

## Sizes

| Stage | Files (tokens) | Rows | Raw JSONL | Parquet |
|---|---|---|---|---|
| pre-migration | 45,609 | 30,833,764 | 13.15 GB | 3.0 GB |
| post-migration (1 hour slice) | 45,792 | 187,697,213 | 82.5 GB | 20 GB |

45,494 tokens appear in both stages (115 pre-only, 298 post-only).

## Rules for parsers

1. **Row key.** `signature` alone is not unique. One transaction can touch two tokens: 12,312 signatures appear
   in both stages under different tokens, and 22,285 (pre) and 123,327 (post) appear under more than one token
   within a stage. Use `(signature, mint, block_index)`.
2. **Nulls are structural.** `token_amount`, `sol_amount` and `price` are null together on `zero`, `transfer`
   and `mint` rows (8,124,354 pre rows). They are never null on `swap` or `mint&swap` rows. Post-migration is all swaps.
3. **`zero` rows have an empty `trader_map`** (6,599,095 pre rows): no wallet signal.
4. **Duplicate token `EhNSouzjvzSsBWut2MKgecmRKXZNv7Uwjk6TTYX7pump`.** Every row of this token is doubled in the
   source (pre: 1,043 signatures x 2; post: 3,750 x 2). All other tokens have no duplicates. Deduplicate it on
   exact full-row equality. MELT's own `group3_tx_num` for this token (2,086) counts the copies, so its
   feature row is inflated. It carries label `high`.
5. **`token_amount` vs wallet amounts.** `token_amount` equals the sum of `trader_map` values on all but 4,383 of
   22.7M pre swaps (1,597 tokens) and 3 of 187.7M post swaps. Median relative gap 0.9%, but a few are large
   (up to 140x). Cause unknown. The plan derives trades from net balance change, so prefer `trader_map` and
   treat `token_amount` as secondary; flag these rows in sensitivity analysis.

6. **Row order.** Raw pre-migration files are strictly sorted by `(block_slot, block_index)` (1,500 of 1,500
   sampled files). Raw post-migration files are not sorted at all (0 of 400 sampled). Parquet does not
   guarantee physical row order, so always `ORDER BY block_slot, block_index`; never rely on file order.
   Ties in that key occur only in the duplicated token (identical rows).

7. **Entry-order ties.** Wallets in the same multi-wallet swap share one `(block_slot, block_index)`, so they entered at the
   same moment. "Entered before X" means a strictly earlier position. Use `rank()`, not `row_number()`, and break any remaining
   tie explicitly (for example by wallet id), otherwise results change slightly from run to run. `parse/pnl.py` already uses
   `rank()`; `scripts/whale_case_studies.py` was fixed on 7 Oct and is now reproducible.

## What `bundle/` contains (from reading MELT's `feat_gen.py`)

- `first_sig_signer.jsonl`: `account` is a trader wallet and `signer` is the wallet that first signed for it
  (a funder). MELT clusters wallets that share a `signer`. This is the shared-funder signal. Verified: all
  1,718,208 distinct `account` values appear as trader wallets in the trades (100%); 41% of distinct `signer`s
  (272,664 of 656,973) are themselves traders. The file has one fully duplicated row (1,718,209 rows, 1,718,208
  distinct). `first_sig` values mostly do not appear in the trades (they are funding transactions).
- `exchange_account.txt`: exchange addresses used as `signer`s are excluded from that clustering, because
  funding from an exchange is not evidence of common control.
- `bundle2sig_filtered.pkl`: bundle id to the set of signatures in that bundle. 95.6% of its signatures appear
  in the trade data. MELT clusters wallets that trade in the same bundle.
- A trade row with more than one wallet in a swap (`len(trader_map) > 1`) is also treated as a cluster.

## End-to-end check against the authors' features

`scripts/reproduce_melt_features.py` runs MELT's own `feature_generation` on 311 tokens (300 random, the 10
largest, the duplicated token), from the raw JSONL and from our Parquet, and compares with the published
`feature.pkl` (126 columns).

- **282 of 311 reproduce exactly**, from both sources, with the same 29 mismatches and identical details
  from raw and from Parquet. So the conversion adds no error, and the 118 non-PnL feature columns never differ.
- All 29 mismatches are in the `group2_top{5,10,20,100}_{realized,unrealized}_pnl_mean` features. They are
  independent of the Python hash seed. They are sensitive to the sort algorithm used on holder amounts
  (`sort_values` default is not stable, so ties at the top-N cutoff pick different wallets): a stable sort flips
  7 of the 29 to match and breaks 2 others. No setting reproduced the published values exactly, so the exact cause
  (probably a pandas/NumPy version difference in tie ordering) is not proven.
- 3,906 pre-migration tokens have no feature row because MELT skips tokens whose first row is not a `mint`
  row (about 8.5% of files).
- Tokens flagged by this check are not a data problem, but do not treat the top-N PnL features as exact.

## Corrections and traps found while building PnL (`wallet_linking/parse/pnl.py`)

- **`memecoin_list.jsonl` `creator` is NOT per token.** All 46,138 rows carry the same single creator address, so
  it cannot anchor a creator analysis. (An earlier note in this project said otherwise; that was wrong.) The usable
  stand-in is MELT's own dev definition: the wallet in a token's `mint&swap` row (the creator's initial buy), 41,187
  tokens have one.
- **Dust trades have meaningless prices.** Swaps of a few millionths of a token carry quantized prices (for example
  exactly 0.001 SOL/token, about 10,000x the real price). Using the last trade's price as a mark was wrong for
  about 10% of tokens. Use a volume-weighted price over the last 20 swaps.
- **Transfers distort per-wallet PnL, and they are a linking signal.** `transfer` rows move tokens between wallets
  with no SOL. One top wallet bought 34.6M tokens for 1 SOL but held 760M after receiving about 725M through
  108 transfers. Rank on swap-only PnL (`swap_pnl_sol`) and keep `xfer_in` / `xfer_out` as separate columns.
- SOL is conserved exactly: per token, the wallets' net SOL flows equal the sum of the swap rows' `sol_amount`
  (45,589 tokens, worst gap about 1e-11, floating-point noise). Independently recomputed from raw JSONL in plain Python on sampled tokens
  with 0 mismatches (`scripts/verify_pnl.py`).

## Still open

- 36 of the 100 listed exchange accounts appear as trader wallets in pre-migration trades, 0 in post-migration.
  Probably irrelevant (they are used as signers), but not checked.
- 233 feature rows have no label.
- Our trade total (30,833,764 pre + 187,697,213 post = 218,530,977) is 261 rows above the 218,530,716 in the MELT paper.
  Not explained by the duplicated token (4,793 rows), by unique signatures (218.4M), or by any single token. At 0.0001%
  it is immaterial; treat the published figure as approximate.
- MELT publishes no checksums, so the downloads cannot be compared against the authors' originals. Zip CRCs,
  per-file sizes against the zip manifests, per-token row counts and 6,000 sampled records all match.
- The end-to-end feature check covers pre-migration only (MELT's features do not use post-migration data).
