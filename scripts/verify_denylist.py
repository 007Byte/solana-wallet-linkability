"""Independent check of the deny-list: recompute the swap and transfer hub sets for the validation window from RAW trade rows
(plain SQL, not signals/edges.py or parse/denylist.py) and compare with data/derived/denylist_val.parquet.
Bundle hubs need the bundle pickle and are not recomputed here.

    python scripts/verify_denylist.py
"""
import sys

import duckdb

from wallet_linking import config
from wallet_linking.eval import splits

RAW = (config.parquet_dir() / "pre_migration_tx" / "*.parquet").as_posix()
DENY = (config.REPO_ROOT / "data" / "derived" / "denylist_val.parquet").as_posix()


def main():
    a, b = splits.bounds("val")
    con = duckdb.connect()
    con.execute("set memory_limit='8GB'; set preserve_insertion_order=false")
    ok = True
    for sig, cond in (("swap", "type in ('swap','mint&swap')"), ("transfer", "type = 'transfer'")):
        mine = {r[0] for r in con.execute(f"""
            with r as (select row_number() over () rid, trader_map from '{RAW}'
                       where {cond} and cardinality(trader_map) between 2 and 20 and timestamp > {a - 1} and timestamp <= {b - 1}),
            l as (select rid, unnest(map_keys(trader_map)) w from r)
            select x.w from l x join l y on x.rid = y.rid and x.w <> y.w group by x.w having count(distinct y.w) > 100""").fetchall()}
        saved = {r[0] for r in con.execute(f"select wallet from '{DENY}' where reason = 'hub_{sig}'").fetchall()}
        print(f"{sig}: independent {len(mine):,} hubs, saved {len(saved):,}, only-independent {len(mine - saved)}, only-saved {len(saved - mine)}")
        ok &= mine == saved
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
