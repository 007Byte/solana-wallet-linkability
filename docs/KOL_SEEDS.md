# KOL seed track (decision D12, gate G-KOL)

Purpose: obtain a small set of wallets that third parties or the KOLs themselves publicly label as KOL wallets, so RQ-b can
use them as anchors. We do not identify the owner of any wallet ourselves. A seed label is an unverified third-party claim.

## Hard rules

1. No names, handles or links to people in the repo, docs, results, prompts or agents. Only `KOL_001`-style ids.
2. The name table and raw API responses live in a git-ignored private folder on one machine, never in git, never on rented hosts.
3. Raw third-party API data is never redistributed (Solana Tracker terms forbid it without written authorization). We publish
   aggregates only, phrased as statistical relationships between wallets.
4. Seed rows record source, label date and rank. Results are reported by source (leaderboard winners are a biased sample).

## Sources reviewed (4 Oct 2026; re-check before use)

| Source | What it offers | Terms and gaps |
|---|---|---|
| Wallets KOLs publish themselves | Highest provenance | No terms issue; manual collection; coverage unknown |
| Solana Tracker KOL API (`/v2/pnl/leaderboard/kols`, `/period`, `/calendar`, `/date`) | Wallet address, `identity.name`, `identity.twitter`, PnL, win rate; period endpoint takes `start` and `end` dates | Needs an API key (`x-api-key`). ToS does not explicitly allow academic use; prohibits scraping outside the API and redistribution of raw data without written authorization. Plan pricing, number of KOLs and Dec 2024 to Feb 2025 coverage are not documented; we find out when we pull. |
| GMGN KOL tags, Kolscan | Labels and leaderboards | Terms not yet read; only use if they allow it (plan bake-off test 7) |

## Process

1. Setup: get a Solana Tracker API key and start the pull. KOL API seeds are in the approved proposal, so there is no
   approval or confirmation step. Handling rule that stays regardless: do not redistribute raw API data (see hard rule 3).
2. Pull into the private folder; pseudonymise at ingestion into `seeds/kol_seed.parquet` (kol_id, wallet, source, label_date, rank).
3. Overlap test against MELT: how many seed wallets appear, tokens and swaps each. MELT covers the bonding curve plus the first
   hour after migration, so partial visibility is expected.
4. Rank by in-window swap PnL from `data/derived/wallet_token_pnl_pre.parquet` (our own numbers, criteria fixed before looking),
   cross-check against the third-party period leaderboard for 9 Dec 2024 to 28 Feb 2025 if available.
5. Gate G-KOL: at least 30 distinct seed wallets, each with 100+ swaps and 50+ tokens in the window. Otherwise RQ-b is
   exploratory and on-chain-only.

## First overlap check (7 Oct 2026), `scripts/kol_overlap.py`, results in `results/kol_overlap.md`

A public KOL leaderboard page lists 50 wallets (full addresses are in the profile links). **23 of the 50 appear in our MELT data**
(out of 7.0M wallets), all with launch-phase trading, and **19 meet the G-KOL per-wallet rule** (100+ swaps and 50+ tokens);
the gate needs 30, so more seeds are needed from other timeframes or sources. Caveats: it is a current page, not a Dec 2024 to
Feb 2025 ranking (a historical period query is still needed to show who was on a leaderboard then); the addresses were read from
the page by a summarising tool (a match is self-verifying, a miss may be a mis-copy). Seed addresses are in the git-ignored
`private/` folder; results show only pseudonymous ids (KOL_001 = page rank 1). The whale case-study script now labels any known
KOL wallet with its pseudonymous id.

## Adding archived leaderboard snapshots (shows who was on a board during our window)

Save each archived page from your own browser (the web tool used by the assistant cannot reach archive.org): open the snapshot,
check that the table rows are visible, then Save as ("Webpage, HTML only") into `private/`, named like `wayback_2025-02-20.html`.
Then, from the repo root:

```
python -m wallet_linking.seeds.kol_import private/wayback_2025-02-20.html     # writes private/kolscan_wayback_2025-02-20_wallets.txt
python scripts/kol_overlap.py                                                  # cross-references every list; writes results/kol_overlap.md
```

Addresses are read exactly from the saved page's links with a regular expression (no summarising tool). Each wallet keeps one
pseudonymous id across lists via `private/kol_registry.csv` (git-ignored). Names on the page are ignored and never stored. If a
snapshot shows an empty table in the browser, the archive did not capture the data and there is nothing to import.

## Open questions

- Does the Solana Tracker API return Dec 2024 to Feb 2025 period data, and on which plan?
- Do the GMGN and Kolscan terms allow research use?
- Roughly how many KOL wallets exist in these sources, and how many trade on the Pump.fun curve?
