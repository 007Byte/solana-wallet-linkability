"""KOL overlap check: how many wallets from a public KOL list appear in our MELT data, and how active are they?

Reads a seed file of wallet addresses (one per line, in page rank order; lines starting with # are ignored) from the
git-ignored private/ folder. Writes results/kol_overlap.md with COUNTS AND PSEUDONYMOUS IDS ONLY (KOL_001 = first line).
No addresses and no names are ever written to results/.

Rule being tested (gate G-KOL in docs/PHASES.md): at least 30 seed wallets, each with 100+ swaps and 50+ tokens in the data.
This script counts launch-phase (pre-migration) activity only.

Usage: python scripts/kol_overlap.py [--seeds private/kolscan_leaderboard_wallets_2026-10-07.txt]
"""
import argparse
import re
from pathlib import Path

import duckdb
import pandas as pd

from wallet_linking import config

B58 = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")
MIN_SWAPS, MIN_TOKENS, GATE = 100, 50, 30


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", type=Path, default=config.REPO_ROOT / "private" / "kolscan_leaderboard_wallets_2026-10-07.txt")
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "results" / "kol_overlap.md")
    args = ap.parse_args()

    wallets = [x.strip() for x in args.seeds.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")]
    valid = [bool(B58.match(w)) for w in wallets]
    derived = config.REPO_ROOT / "data" / "derived"
    con = duckdb.connect()
    con.execute("set memory_limit='6GB'; set threads=4")
    con.register("k", pd.DataFrame({"rank": range(1, len(wallets) + 1), "wallet": wallets}))
    wid = (derived / "wallet_ids.parquet").as_posix()
    pnl = (derived / "wallet_token_pnl_pre.parquet").as_posix()
    total = con.execute(f"select count(*) from read_parquet('{wid}')").fetchone()[0]
    hit = con.execute(f"select count(*) from k join read_parquet('{wid}') using (wallet)").fetchone()[0]
    rows = con.execute(f"""
        select 'KOL_' || lpad(k.rank::varchar, 3, '0') kid,
               count(*) filter (where p.n_swaps > 0) tokens, sum(p.n_swaps) swaps, round(sum(p.sol_spent)) spent,
               round(sum(p.swap_pnl_sol)) pnl, round(median(p.entry_rank)) med_rank,
               strftime(to_timestamp(min(p.first_buy_ts)), '%Y-%m-%d') first_buy,
               strftime(to_timestamp(max(p.first_buy_ts)), '%Y-%m-%d') last_buy
        from k join read_parquet('{pnl}') p using (wallet) group by k.rank order by k.rank""").fetchall()
    ok = [r for r in rows if r[1] >= MIN_TOKENS and r[2] >= MIN_SWAPS]

    lines = [
        "# KOL overlap check (counts and pseudonymous ids only)", "",
        f"Seed file: {len(wallets)} addresses from a public KOL leaderboard page, in page rank order "
        f"({sum(valid)} pass the base58 format check). Addresses and names are not stored here.", "",
        f"- Seed wallets that appear in our MELT data: **{hit} of {len(wallets)}** (our data has {total:,} wallets).",
        f"- Seed wallets with launch-phase trading activity in the PnL table: {len(rows)}.",
        f"- Meeting the G-KOL per-wallet rule ({MIN_SWAPS}+ swaps and {MIN_TOKENS}+ tokens, launch phase only): "
        f"**{len(ok)}**. The gate needs {GATE}.", "",
        "| id (page rank) | tokens | swaps | SOL spent | swap PnL (SOL) | median entry rank | first buy | last buy |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(f"| {r[0]} | {r[1]:,} | {r[2]:,} | {r[3]:,.0f} | {r[4]:,.0f} | {r[5]:.0f} | {r[6]} | {r[7]} |")
    lines += ["", "## What this does and does not show", "",
              "- Shows: KOL-labelled wallets exist in our data and many traded heavily across the whole Dec 2024 to Feb 2025 window.",
              "- Does not show: that they were on a leaderboard during that window. The list is a current page; a historical period "
              "query (for example the Solana Tracker period endpoint) is needed for that.",
              "- The addresses were read from the page by a summarising tool. A match is self-verifying (a mis-copied address would "
              "not exist among 7M wallets); an unmatched address may be absent from MELT or mis-copied."]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:8]))
    print(f"written to {args.out}")


if __name__ == "__main__":
    main()
