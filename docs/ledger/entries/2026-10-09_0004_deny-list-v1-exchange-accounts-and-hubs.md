# Deny-list v1 (exchange accounts and hubs)

- **When:** 2026-10-09 00:04
- **Who:** Walker + agent
- **Task:** W2-01
- **Commits:** (none yet)

## What changed
- New `src/wallet_linking/parse/denylist.py` (hub rule, exchange list, pair filter), `scripts/build_denylist.py`, `scripts/verify_denylist.py`,
  `tests/test_denylist.py` (4 tests), `results/denylist_summary.md`, `results/pseudopair_transfer_denylist.md`. `signals/edges.py` gained
  `build_window_edges` (one shared recipe for a window's four edge tables; the transfer script now uses it). `scripts/pseudopair_transfer.py`
  gained `--denylist`.
- Rule (draft D17, for Ninad's review): an account is a HUB if, in the window's point-in-time swap, transfer or bundle edge table, it is paired with
  more than 100 distinct wallets (the existing tight-cluster limit, not tuned); exchange accounts come from MELT's `exchange_account.txt`.
  Reasons are kept separate. Hub is a structural label, not a claim about what the account is.
- Measured first (all-time edge tables): 156 accounts with more than 100 partners touch 67% of swap pairs; 1,295 touch 20% of transfer pairs; 65 touch 5% of bundle pairs.
  Per window (point-in-time): development 580 deny-listed accounts, validation 518 (36 exchange, 23 bundle hubs, 7 swap hubs, 477 transfer hubs). They touch 30% of
  validation swap pairs, 20% of transfer, 5% of bundle, and under 0.1% of funder pairs.

## How it was verified
- `pytest`: 43 pass. Boundary tests: exactly 100 partners is allowed, 101 is a hub; cliques are never hubs; the filter removes only pairs with a denied end.
- `scripts/verify_denylist.py`: swap and transfer hub sets for the validation window recomputed from raw rows in plain SQL: 7 and 477 accounts, exact match.
  Bundle hubs were NOT independently recomputed (needs the bundle pickle).
- Transfer test with and without the deny-list. The baseline file regenerated bit-identically across two runs after I replaced DuckDB's reservoir sample
  (not reproducible) with a hash-ordered sample; the numbers in `results/pseudopair_transfer.md` therefore moved by at most 0.001 from the earlier commit.

## State left behind
- Deny-listed validation wallets: 14,973 eligible wallets become 14,806. AUC against co-trader pairs, without vs with the deny-list:
  funder 0.940 vs 0.940 (985 pairs); transfer 0.790 vs 0.805 (2,596 vs 1,540 pairs); bundle 0.659 vs 0.771 (3,978 vs 1,017 pairs; interval narrows to 0.715 to 0.811);
  swap 0.681 on 748 pairs vs NOT EVALUATED (only 10 linked pairs left).
- Reading: the behaviour-only signal survives removal of hubs and exchanges, so it was not an artefact of infrastructure accounts. The swap tier was almost entirely hub-driven:
  as defined, it is not usable as a T1 label set in the validation window. The evaluation spec should drop it, redefine it or say so.
- Files `data/derived/denylist_dev.parquet` and `denylist_val.parquet` (not in git) are needed by `--denylist`; rebuild with `python scripts/build_denylist.py` (about 6 minutes).

## Handoff: next steps for whoever picks this up
- Ninad: review the rule and the code (W2-01 is his task); decide whether the hub limit should differ per signal.
- Decide the swap tier's fate in `EVAL_SPEC.md` / `PREREGISTRATION.md` (G0 discussion).
- Template-bot filter (the deny-list does not cover it); repeat the transfer test with it. Build the locked-test deny-list only once, under the protocol.
- Add curated lists only from documented sources (Jito tip accounts, program accounts) if wanted.

## Do not redo
- Do not tune the hub limit on results. Do not print deny-listed addresses in docs or slides (some may be vanity strings).

## Open questions
- Jito tip and program accounts: not checked whether they appear in `trader_map` at all (it holds token deltas). The hub rule catches what does appear, but no curated list was added.
- Whether hubs are routers, pools or heavy traders is not known and not asserted.
