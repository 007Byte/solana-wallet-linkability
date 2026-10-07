"""Independent check of the pseudo-pair test's inputs: recompute per-wallet token sets and first-buy times from the RAW trade
Parquet (not from wallet_token_pnl_pre) for a random sample of validation wallets and compare.

    python scripts/verify_pseudopair_inputs.py [--sample 30]
"""
import argparse
import sys

import duckdb

from wallet_linking import config
from wallet_linking.eval import splits

PNL = (config.REPO_ROOT / "data" / "derived" / "wallet_token_pnl_pre.parquet").as_posix()
RAW = (config.parquet_dir() / "pre_migration_tx" / "*.parquet").as_posix()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample", type=int, default=30)
    args = ap.parse_args()
    a, b = splits.bounds("val")
    con = duckdb.connect()
    con.execute(f"create temp table elig as select wallet from '{PNL}' where not is_dev and n_swaps>0 and first_buy_ts>={a} and first_buy_ts<{b} group by 1 having count(*)>=40")
    con.execute("create temp table smp as select wallet from elig order by hash(wallet || 'v1') limit " + str(args.sample))
    table = con.sql(f"select wallet, mint, first_buy_ts from '{PNL}' where not is_dev and n_swaps>0 and first_buy_ts>={a} and first_buy_ts<{b} and wallet in (select wallet from smp)").df()
    raw = con.sql(f"""
        with e as (select mint, signature, type, timestamp ts, block_slot, block_index, unnest(map_keys(trader_map)) wallet, unnest(map_values(trader_map)) d from '{RAW}'),
        s as (select * from e where wallet in (select wallet from smp)),
        dev as (select distinct mint, wallet from s where type = 'mint&swap'),
        fb as (select mint, wallet, min(ts) first_buy_ts from s where type in ('swap','mint&swap') and d > 0 group by 1, 2)
        select fb.wallet, fb.mint, fb.first_buy_ts from fb left join dev using (mint, wallet) where dev.wallet is null and fb.first_buy_ts >= {a} and fb.first_buy_ts < {b}""").df()
    t = set(map(tuple, table.to_numpy())); r = set(map(tuple, raw.to_numpy()))
    only_t, only_r = t - r, r - t
    print(f"sample wallets {args.sample}; table rows {len(t):,}; raw rows {len(r):,}; only in table {len(only_t)}; only in raw {len(only_r)}")
    if only_t or only_r:
        print("examples (wallet prefix only):", [(w[:8], m[:8], x) for w, m, x in list(only_t)[:3]], [(w[:8], m[:8], x) for w, m, x in list(only_r)[:3]])
        sys.exit(1)
    print("PASS: token sets and first-buy times agree exactly with the raw trades")


if __name__ == "__main__":
    main()
