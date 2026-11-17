# KOL seed track (decision D12, gate G-KOL)

Purpose: obtain a small set of wallets that third parties or the KOLs themselves publicly label as KOL wallets, so RQ-b can
use them as anchors. We do not identify the owner of any wallet ourselves. A seed label is an unverified third-party claim.

## Hard rules

1. No names, handles or links to people in the repo, docs, results, prompts or agents. Only `KOL_001`-style ids.
2. The name table and raw API responses live in a git-ignored private folder on one machine, never in git, never on rented hosts.
3. Raw third-party API data is never redistributed (Solana Tracker terms forbid it without written authorization). We publish
   aggregates only, phrased as statistical relationships between wallets.
4. Seed rows record source, label date and rank.
5. Seed wallet addresses are not stored in git, only in `private/` (see below). Results are reported by source (leaderboard winners are a biased sample).

## Sources reviewed (4 Oct 2026; re-check before use)

| Source | What it offers | Terms and gaps |
|---|---|---|
| Wallets KOLs publish themselves | Highest provenance | No terms issue; manual collection; coverage unknown |
| Solana Tracker KOL API (`/v2/pnl/leaderboard/kols`, `/period`, `/calendar`, `/date`) | Wallet address, `identity.name`, `identity.twitter`, PnL, win rate; period endpoint takes `start` and `end` dates | Needs an API key (`x-api-key`). ToS does not explicitly allow academic use; prohibits scraping outside the API and redistribution of raw data without written authorization. Plan pricing, number of KOLs and Dec 2024 to Feb 2025 coverage are not documented; we find out when we pull. |
| GMGN KOL tags, Kolscan | Labels and leaderboards | **Terms read 17 Nov 2026 (W2-10, D68): see the terms-of-use review below.** We already use saved copies of a Kolscan leaderboard page: the current page and three Wayback Machine snapshots (20 Feb, 8 Mar, 19 Mar 2025). Only addresses are extracted; names and saved pages stay out of git. The review must say what we may use, whether archived copies change that, and what a live capture would need |

**Dating caveat (found 9 Oct in the proposal review):** all three snapshots and the current page POST-DATE the development (ends 15 Jan) and validation (ends 14 Feb) windows; the 20 Feb snapshot falls inside the locked-test window (14 Feb to 2 Mar) and the 8 and 19 Mar snapshots fall after the data ends (1 Mar). Leaderboards rank by recent success, so using a snapshot to pick anchors for an earlier window selects wallets on later performance (look-ahead). **Decision D23:** collect snapshots dated before each window where they exist; otherwise use the available snapshots, report results separately by snapshot date and state the limitation. Task W2-13 collects earlier snapshots.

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

## Results so far (7 Oct 2026), `scripts/kol_overlap.py`, details in `results/kol_overlap.md`

Four public leaderboard lists: today's page (50 wallets) and three archived pages from 20 Feb, 8 Mar and 19 Mar 2025 (115, 115 and
123 wallets, read exactly from the saved pages' links). 175 distinct wallets in total.

- **The 20 Feb 2025 board, inside our data window:** 114 of its 115 wallets are in our MELT data. 112 had traded in the launch-phase
  data before that day; 74 had traded 20+ tokens, 62 had 50+ and 47 had 100+ (median 68 tokens).
- **All lists together:** 142 of 175 wallets are in MELT and **80 meet the G-KOL per-wallet rule** (100+ swaps and 50+ tokens);
  60 of those are on the 20 Feb 2025 board alone. The gate needs 30, so the criterion is met on the data (confirm the go decision
  in the weekly sync).
- **The lists are consistent:** 109 of 115 wallets are shared between the 20 Feb and 8 Mar snapshots and 104 are on all three, which
  also confirms the extraction is exact. Only 8 of today's 50 were on the Feb 2025 board, so today's page is a poor stand-in for
  the window and the archived pages are the right seed source.
- **Today's page alone:** 23 of 50 in MELT, 19 meeting the rule.
- **The earlier whale case study** (`results/whale_case_studies.md`, chosen purely by profit) already included KOL wallets: three of
  its nine analysed wallets (KOL_020, KOL_051, KOL_055) are on these boards. None showed a recurring group of identical wallets
  before it (low power, 5 events each), so that earlier null result partly concerns KOL wallets too.

Limits: the board label is an unverified third-party claim; the timeframe selected on each archived page (daily, weekly or monthly)
is not recorded; MELT sees only the launch phase and the first hour after migration; the 8 and 19 Mar boards are after our data
ends. The saved pages contain KOL names, so they stay out of git; only addresses (git-ignored `private/`) and pseudonymous
ids are used.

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

## Where the seed addresses live, and how a teammate gets them (decision pending)

The seed wallet addresses are **not in git** (7 Oct 2026: the automated safety check blocked committing them, and we keep to that).
They live in the git-ignored `private/` folder on Walker's machine: one list file per public page (`kolscan_*wallets*.txt`) and the
id registry `kol_registry.csv`, which maps each address to its `KOL_nnn` id. Without the registry, ids would differ between
machines. `tests/test_no_seed_leak.py` fails if any seed address, full or 8-character prefix, appears in a tracked file.

To work on KOL tasks, Ninad needs those files. Proposed: Walker sends the files in `private/` to Ninad directly, outside GitHub, and
Ninad puts them in his own git-ignored `private/` folder. Walker decides (task W1-09). Saved leaderboard pages contain names and
must not be shared at all; the lists and registry are enough.

## Open questions

- Does the Solana Tracker API return Dec 2024 to Feb 2025 period data, and on which plan?
- Do the GMGN and Kolscan terms allow research use?
- Roughly how many KOL wallets exist in these sources, and how many trade on the Pump.fun curve?

## Terms-of-use review (task W2-10, done 17 Nov 2026, D68)

Read from saved copies in the untracked folder `Terms_of_use/` (Kolscan terms last updated 17 Jan 2025; Internet Archive terms of 31 Dec 2014; GMGN terms last updated 2 Oct 2026). This is a reading of the terms by the authors, not legal advice.

| Source | What the terms say | Our use | Reading |
|---|---|---|---|
| Kolscan (current page and the boards shown in the three archived snapshots) | Informational use; users are responsible for "accessing only wallets they legitimately own or have permission to track" and for not using "bots, automation"; prohibited: "scraping, data mining, or excessive querying that may degrade site performance" | One current page and three archived pages saved by hand in a browser; addresses extracted offline from the saved files; no bots, no repeated queries, no load on the site; names never kept | No automation and no load, so the scraping clause (aimed at loads that degrade the site) is not engaged. The "own or have permission to track" clause is the open tension: we analyzed wallets we do not own. The paper states this as a limitation. |
| Internet Archive (Wayback Machine) | Access "for scholarship and research purposes only"; users agree "(d) not to collect or store personal data about anyone"; research that results in a publication should list the Archive in the bibliography | Three archived leaderboard pages, research use only; only wallet addresses kept, under pseudonymous ids, names discarded | Research use fits. Clause (d): an address taken from a page that named its owner can be argued to be personal data; we keep addresses only, pseudonymized, never published, never linked to names. The paper cites the Internet Archive. |
| GMGN | License only for "personal or internal business purposes" (2.1); prohibits robots, scrapers and other automated extraction (8.8) | Not used: no GMGN data entered the study | Stays unused; nothing to report. |

Further collection from Kolscan or GMGN (stretch task S2, live capture) would need written permission first.
