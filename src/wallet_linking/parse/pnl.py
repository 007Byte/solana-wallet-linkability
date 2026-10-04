"""Per-wallet, per-token PnL from MELT trade rows (Parquet).

Definitions (fixed before looking at results; see docs/DATA_NOTES.md for the data rules):

- Only `swap` and `mint&swap` rows move SOL. A row's `sol_amount` belongs to the whole row. With one wallet it is
  exact; with several wallets (all move in the same direction) it is split in proportion to each wallet's
  |token delta|. `alloc_legs` counts how many of a wallet's rows needed that allocation.
- sol_spent / sol_received: negative / positive SOL flows of the wallet's swap rows.
- holdings_end: sum of the wallet's token deltas over ALL row types (swaps, transfers, mint).
- last_price: volume-weighted price, sum|sol| / sum|tokens|, over the token's last `mark_window` (default 20) swap
  rows by (block_slot, block_index). A single last trade is unsafe: dust trades carry quantized prices (for example
  exactly 0.001 for a few millionths of a token) that were ~10,000x the real price on about 10% of tokens.
- is_dev: the wallet is in a `mint&swap` row of the token (MELT's definition of the dev / creator initial buy).
- PRIMARY metric, swap_pnl_sol = sol_received - sol_spent + max(tokens_bought - tokens_sold, 0) * last_price: what the
  wallet earned from its own swaps. Transfers are deliberately ignored here. They move tokens between wallets
  (often one wallet sweeping many), which would credit a receiver with tokens other wallets paid for; they are carried
  as xfer_in / xfer_out token amounts so consolidation is visible and filterable (and is itself a linking signal).
- total_pnl_sol is the same with holdings_end (all row types, transfers included) marked instead. Use it only as a
  cross-check. roi = swap_pnl_sol / sol_spent (null when nothing was spent). The mark is the last observed price, not
  a price the wallet could necessarily have sold at.
- Tokens listed in DUP_TOKENS have every row duplicated in the source; they are deduplicated on exact row equality.
- entry_rank: rank of the wallet's first buy among all wallets in the token, by (block_slot, block_index).
"""
import argparse
from pathlib import Path

import duckdb

from wallet_linking import config

DUP_TOKENS = ("EhNSouzjvzSsBWut2MKgecmRKXZNv7Uwjk6TTYX7pump",)
KEY = "(block_slot * 100000 + block_index)"
SWAP_TYPES = "('swap', 'mint&swap')"


def build(parquet_glob: str, out_path: Path, dup_tokens: tuple[str, ...] = DUP_TOKENS,
          mark_window: int = 20, con: duckdb.DuckDBPyConnection | None = None) -> int:
    """Write the wallet x token PnL table to out_path (Parquet); return its row count."""
    con = con or duckdb.connect()
    con.execute("set preserve_insertion_order=false")
    glob = parquet_glob.replace("\\", "/").replace("'", "''")
    dup = ", ".join("'" + m.replace("'", "''") + "'" for m in dup_tokens) or "''"
    cols = "mint, signature, block_slot, block_index, timestamp, type, sol_amount, token_amount, price, trader_map"

    con.execute(f"""
        create or replace temp table rows as
        select {cols} from read_parquet('{glob}') where mint not in ({dup})
        union all
        select distinct {cols} from read_parquet('{glob}') where mint in ({dup})""")
    con.execute("""
        create or replace temp table legs as
        select mint, signature, block_slot, block_index, timestamp, type, sol_amount, price,
               unnest(map_keys(trader_map)) wallet, unnest(map_values(trader_map)) d
        from rows""")
    con.execute(f"""
        create or replace temp table swap_legs as
        select *, coalesce(sol_amount * abs(d) / nullif(sum(abs(d)) over w, 0), 0) flow, count(*) over w n_legs
        from legs where type in {SWAP_TYPES} and sol_amount is not null
        window w as (partition by mint, signature, block_index)""")
    con.execute(f"""
        create or replace temp table wt_swaps as
        select mint, wallet, count(*) n_swaps, count(*) filter (where d > 0) n_buys, count(*) filter (where d < 0) n_sells,
               coalesce(sum(d) filter (where d > 0), 0) tokens_bought, coalesce(-sum(d) filter (where d < 0), 0) tokens_sold,
               coalesce(-sum(flow) filter (where flow < 0), 0) sol_spent, coalesce(sum(flow) filter (where flow > 0), 0) sol_received,
               min({KEY}) filter (where d > 0) first_buy_key, min(timestamp) filter (where d > 0) first_buy_ts,
               max(timestamp) filter (where d < 0) last_sell_ts, count(*) filter (where n_legs > 1) alloc_legs,
               bool_or(type = 'mint&swap') is_dev
        from swap_legs group by 1, 2""")
    con.execute(f"""
        create or replace temp table last_price as
        select mint, sum(abs(sol_amount)) / nullif(sum(abs(token_amount)), 0) last_price
        from (select mint, sol_amount, token_amount from rows
              where type in {SWAP_TYPES} and sol_amount is not null and token_amount is not null
              qualify row_number() over (partition by mint order by {KEY} desc) <= {int(mark_window)})
        group by 1""")

    out = str(out_path).replace("\\", "/").replace("'", "''")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    con.execute(f"""
        copy (
          select *, swap_pnl_sol / nullif(sol_spent, 0) roi,
                 case when first_buy_key is not null
                      then rank() over (partition by mint order by first_buy_key nulls last) end entry_rank
          from (
            select b.mint, b.wallet, coalesce(s.n_swaps, 0) n_swaps, coalesce(s.n_buys, 0) n_buys, coalesce(s.n_sells, 0) n_sells,
                   coalesce(s.tokens_bought, 0) tokens_bought, coalesce(s.tokens_sold, 0) tokens_sold,
                   coalesce(s.sol_spent, 0) sol_spent, coalesce(s.sol_received, 0) sol_received,
                   b.holdings_end, b.xfer_in, b.xfer_out, lp.last_price, greatest(b.holdings_end, 0) * coalesce(lp.last_price, 0) mark_value,
                   coalesce(s.sol_received, 0) - coalesce(s.sol_spent, 0) cash_pnl_sol,
                   coalesce(s.sol_received, 0) - coalesce(s.sol_spent, 0) + greatest(b.holdings_end, 0) * coalesce(lp.last_price, 0) total_pnl_sol,
                   coalesce(s.sol_received, 0) - coalesce(s.sol_spent, 0)
                       + greatest(coalesce(s.tokens_bought, 0) - coalesce(s.tokens_sold, 0), 0) * coalesce(lp.last_price, 0) swap_pnl_sol,
                   s.first_buy_key, s.first_buy_ts, s.last_sell_ts, coalesce(s.alloc_legs, 0) alloc_legs,
                   coalesce(s.is_dev, false) is_dev
            from (select mint, wallet, sum(d) holdings_end,
                         coalesce(sum(d) filter (where type not in {SWAP_TYPES} and d > 0), 0) xfer_in,
                         coalesce(-sum(d) filter (where type not in {SWAP_TYPES} and d < 0), 0) xfer_out
                  from legs group by 1, 2) b
            left join wt_swaps s using (mint, wallet)
            left join last_price lp on lp.mint = b.mint
          )
        ) to '{out}' (format parquet, compression zstd)""")
    return con.execute(f"select count(*) from read_parquet('{out}')").fetchone()[0]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "data" / "derived" / "wallet_token_pnl_pre.parquet")
    ap.add_argument("--mark-window", type=int, default=20)
    args = ap.parse_args()
    glob = (config.parquet_dir() / "pre_migration_tx").as_posix() + "/*.parquet"
    con = duckdb.connect()
    tmp = config.REPO_ROOT / "data" / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    con.execute(f"set memory_limit='8GB'; set temp_directory='{tmp.as_posix()}'; set threads=4")
    n = build(glob, args.out, mark_window=args.mark_window, con=con)
    print(f"{n:,} wallet x token rows -> {args.out}")


if __name__ == "__main__":
    main()
