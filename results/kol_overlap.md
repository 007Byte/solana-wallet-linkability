# KOL overlap check (counts and pseudonymous ids only)

Seed file: 50 addresses from a public KOL leaderboard page, in page rank order (50 pass the base58 format check). Addresses and names are not stored here.

- Seed wallets that appear in our MELT data: **23 of 50** (our data has 7,023,839 wallets).
- Seed wallets with launch-phase trading activity in the PnL table: 23.
- Meeting the G-KOL per-wallet rule (100+ swaps and 50+ tokens, launch phase only): **19**. The gate needs 30.

| id (page rank) | tokens | swaps | SOL spent | swap PnL (SOL) | median entry rank | first buy | last buy |
|---|---|---|---|---|---|---|---|
| KOL_001 | 92 | 158 | 357 | 319 | 77 | 2024-12-11 | 2025-02-26 |
| KOL_002 | 252 | 464 | 914 | 772 | 52 | 2025-01-18 | 2025-02-27 |
| KOL_003 | 29 | 63 | 23 | 15 | 158 | 2025-02-20 | 2025-02-28 |
| KOL_004 | 69 | 100 | 417 | 275 | 193 | 2024-12-09 | 2025-02-27 |
| KOL_005 | 165 | 354 | 5,007 | 1,096 | 20 | 2025-01-01 | 2025-02-21 |
| KOL_006 | 415 | 920 | 1,873 | 1,401 | 58 | 2024-12-09 | 2025-02-28 |
| KOL_010 | 32 | 56 | 61 | 149 | 18 | 2024-12-10 | 2025-01-29 |
| KOL_012 | 123 | 234 | 309 | 293 | 136 | 2024-12-09 | 2025-02-24 |
| KOL_015 | 257 | 1,195 | 926 | 288 | 190 | 2024-12-09 | 2025-02-28 |
| KOL_016 | 409 | 988 | 1,314 | 832 | 48 | 2024-12-25 | 2025-02-25 |
| KOL_017 | 46 | 67 | 10 | 9 | 48 | 2024-12-17 | 2025-02-27 |
| KOL_018 | 285 | 488 | 572 | 760 | 93 | 2024-12-09 | 2025-02-27 |
| KOL_019 | 238 | 837 | 622 | 368 | 254 | 2024-12-09 | 2025-02-28 |
| KOL_020 | 74 | 512 | 2,136 | 5,386 | 12 | 2024-12-10 | 2025-02-22 |
| KOL_021 | 483 | 845 | 1,872 | 2,071 | 45 | 2024-12-09 | 2025-02-28 |
| KOL_022 | 231 | 550 | 795 | 734 | 127 | 2024-12-09 | 2025-02-27 |
| KOL_029 | 113 | 190 | 460 | 504 | 199 | 2024-12-12 | 2025-02-19 |
| KOL_037 | 35 | 84 | 37 | 83 | 8 | 2025-02-11 | 2025-02-19 |
| KOL_039 | 761 | 1,766 | 2,557 | 2,780 | 57 | 2024-12-09 | 2025-02-27 |
| KOL_041 | 359 | 610 | 1,319 | 936 | 105 | 2024-12-09 | 2025-02-28 |
| KOL_042 | 127 | 168 | 172 | 496 | 187 | 2024-12-10 | 2025-02-26 |
| KOL_047 | 345 | 602 | 843 | 1,550 | 65 | 2024-12-10 | 2025-02-27 |
| KOL_048 | 213 | 323 | 428 | 930 | 108 | 2025-01-02 | 2025-02-21 |

## What this does and does not show

- Shows: KOL-labelled wallets exist in our data and many traded heavily across the whole Dec 2024 to Feb 2025 window.
- Does not show: that they were on a leaderboard during that window. The list is a current page; a historical period query (for example the Solana Tracker period endpoint) is needed for that.
- The addresses were read from the page by a summarising tool. A match is self-verifying (a mis-copied address would not exist among 7M wallets); an unmatched address may be absent from MELT or mis-copied.
