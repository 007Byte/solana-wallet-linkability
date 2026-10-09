# Data sources: what we use now, what we may use later

Companion to `docs/ONLINE_RESOURCES.md` (a plain list of links). This file says what each source is for, how we get it, what its terms look like, and
where it stands. Verification tags follow detailed plan v2: **[V]** confirmed in primary documentation, **[S]** secondary source only, **[U]** not verified or our assumption.
Prices, limits and terms change often; anything tagged [S] or [U] must be re-checked before it is relied on or reaches the paper.

## 1. Now: this project (historical data, base)

| Source | What it gives us | How we get it | Terms and status |
|---|---|---|---|
| **MELT dataset** (GitHub `git-disl/MELT`; paper arXiv 2602.13480) | Pump.fun launch-phase trades and the first hour after migration, with a wallet and token delta per trade; first-signer file (funder), exchange account list, Jito bundle files | Public download, converted to Parquet and queried with DuckDB | CC BY-NC (non-commercial research). **Done**: 218.5M trades, 45,609 tokens, 7.0M wallets, 19 integrity checks pass [V] |
| **KOL leaderboard, current page** (Kolscan) | Wallets currently ranked as KOLs | Page saved by hand into git-ignored `private/`; addresses extracted by `seeds/kol_import.py` | Terms of use **not yet reviewed (task W2-10)**. 50 wallets; 23 appear in MELT (the rest started trading after the data ends) |
| **KOL leaderboard, Wayback Machine snapshots** (20 Feb, 8 Mar, 19 Mar 2025) | Wallets publicly ranked as KOLs on those dates (the dates are at or after the end of the data: see the dating caveat below) | Archived pages saved by hand (our fetch tool cannot reach the archive); same importer | Terms of use not yet reviewed (W2-10). 115, 115 and 123 wallets; 114 of the 115 on the 20 Feb snapshot are in MELT |
| MELT's SOL hourly price table | USD context where needed | Part of the dataset | CC BY-NC |

Together the four lists give **175 distinct seed wallets, 142 of them in MELT, 80 meeting the activity rule** (`results/dataset_summary.md`).
Seeds are pseudonymised (KOL_001 and so on) and never committed; names in saved pages never leave the private folder.

**Dating caveat (found 9 Oct in the proposal review):** all three snapshots and the current page POST-DATE the development (ends 15 Jan) and validation (ends 14 Feb) windows; the 20 Feb snapshot falls inside the locked-test window (14 Feb to 2 Mar) and the 8 and 19 Mar snapshots fall after the data ends (1 Mar). Leaderboards rank by recent success, so using a snapshot to pick anchors for an earlier window selects wallets on later performance (look-ahead). Options (decision D3): add snapshots dated before each window and use only those for that window; or use all snapshots and report results separately by snapshot date, stating the limitation. Task W2-13 collects earlier snapshots.

### Expanding the seed list inside this project (cheap, same method)
Every additional leaderboard list adds candidate anchors. The procedure is already built: save the page, run `kol_import` then `kol_overlap`, and count how many new
wallets exist in MELT and meet the activity rule *before* adding them to the study.
- **More Wayback snapshots of the same leaderboard**, dated BEFORE each window starts (early Dec 2024 for development, mid Jan 2025 for validation, mid Feb 2025 for the locked test), which fixes the dating caveat. Needs you to save the pages; the importer is ready.
- **Other KOL leaderboards or tag lists** (GMGN KOL tags; Solana Tracker KOL API: wallet, period PnL and win rate, needs an API key, terms do not explicitly allow academic use and prohibit redistribution [V]); self-disclosed KOL wallets (highest provenance, manual). Only if their terms allow it.
- The current page is already included (above); 19 of its wallets meet the activity rule (some also appear on the archived lists).

## 2. Later: the live phase (roadmap; none of this is built)

The live phase reuses the proven building blocks (`docs/PLAN_v3.md` section 0) on recent data, always with a lag of 30 days or more and no real-time output.

| Need | Candidate sources | Notes and status |
|---|---|---|
| Recent and live trades | Helius `getTransactionsForAddress` (full history per address, oldest first, up to 1,000 transactions per call) [V]; Helius webhooks and Enhanced WebSocket (Developer plan, about $49 per month) [V]; LaserStream gRPC (Business plan, about $499 per month) [V] | Plan limits are stated inconsistently across Helius pages; free-plan availability **unconfirmed [U]**. Bake-off tests 1 and 5 would settle it |
| Raw-transaction parsing (our trades come pre-parsed from MELT) | The same RPC sources; our own net-balance-change parser | **Not proven by this project**; test 2 (compare with an explorer for one token) checks it |
| Full ledger history outside MELT | Old Faithful (Triton) epoch files [V]; BigQuery public Solana dataset [S, reliability for recent data in doubt] | Heavy; decided later |
| Independent cross-check | Bitquery (GraphQL by token or signer), Solscan Pro (Lite excludes the funded-by endpoint) [V] | Optional; decision D11 open (we used recomputation from raw files instead) |
| Jito bundle evidence outside MELT | `getBundleStatuses`; inferring bundles from tip transfers | **Unproven [U]**; bake-off test 6 |
| Live leaderboards (seed wallets) | Kolscan current page, GMGN KOL tags, Solana Tracker KOL API | Terms of use first (W2-10); the importer reads saved pages today |
| Public calls (timing of KOL posts) | Telegram channels via Telethon (free API); X API (pay per use) | Needed for the stronger front-running claim. Prospective capture must be raised with Prof. Singhal first; flood limits apply [V] |
| Labels for comparison only | Bubblemaps, Nansen, GMGN wallet tags | Agreement analysis, never ground truth; terms to read first [V] |
| Market context | DexScreener, DEXTools, DefiLlama, TradingView | Context and cross-checks only; none expose wallet-level history |
| Compute for the language-model step | Mac mini (MLX, default); Northeastern Explorer (free, via the course); a rented 24 GB GPU | Decided at gate G5, about 2 Nov |

## 3. Data hygiene rules that apply to every source
- Data is never committed. Seed files and saved pages stay in `private/`.
- Public data only; no private keys; no signing or transaction-building tools anywhere near the pipeline.
- Third-party labels (leaderboards, vendors) are unverified claims and are reported by source.
