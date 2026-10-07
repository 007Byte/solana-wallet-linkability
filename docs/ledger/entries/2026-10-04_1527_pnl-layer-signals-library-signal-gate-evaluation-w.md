# PnL layer, signals library, signal gate, evaluation windows, lookahead audit

- **When:** 2026-10-04 15:27
- **Who:** Walker + Claude Code
- **Task:** P1-P2
- **Commits:** 340d043, 6275d29, 61bd65a

## What changed
- `parse/pnl.py`: per wallet and token, swap-only PnL (SOL received minus spent plus remaining tokens at a volume-weighted last price), transfer columns kept separate, dev flag, entry rank. 11,116,218 rows.
- `signals/edges.py`: funder, bundle, swap and transfer wallet-pair edges, point-in-time (`after_ts`/`until_ts`), deterministic wallet ids. Pairs: funder 5,663,461; bundle 805,332; swap 741,479; transfer 1,498,846.
- `scripts/signal_gate.py` (size, agreement, known-negative tests), `scripts/verify_edges.py`.
- `eval/splits.py` (dev 1 Dec to 15 Jan, validation to 14 Feb, locked test from 14 Feb, on event time) and `eval/lookahead_audit.py`.

## How it was verified
- SOL conserved exactly on all 45,589 tokens; independent plain-Python recompute from raw files: 0 mismatches; edge tables re-derived independently (funder exact set equality; forward and reverse spot checks pass; the slow bundle reverse check can be skipped by flag).
- Signal gate passed its fixed criteria, but against a fair baseline (wallets that bought the same token within 30 s) the signals separate only about 4x; only about 12% of wallets have any bundle, swap or transfer link.
- Lookahead audit passes on synthetic data and catches a builder that peeks. **Not run on real data.**

## State left behind
- Derived tables in `data/derived/` (not in git). Tests pass.

## Handoff: next steps for whoever picks this up
- Build `parse/denylist.py`, B0 candidate generation and the null model (tasks W2-01 to W2-03). Interfaces: `docs/WORKING_AGREEMENT.md`.

## Do not redo
- The mark price must be a volume-weighted price over several swaps, never the last trade (dust trades have absurd prices). Rank on swap-only PnL, not on holdings that include transfers.

## Open questions
- none
