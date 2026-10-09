"""Independent check of the transfer test's labels: recompute swap and transfer linked-pair counts among eligible validation
wallets directly from raw trade rows (plain SQL, not signals/edges.py) and compare with results/pseudopair_transfer.md.

    python scripts/verify_pseudopair_transfer.py
"""
import re
import sys

import duckdb

from wallet_linking import config
from wallet_linking.eval import splits

PNL = (config.REPO_ROOT / "data" / "derived" / "wallet_token_pnl_pre.parquet").as_posix()
RAW = (config.parquet_dir() / "pre_migration_tx" / "*.parquet").as_posix()
REPORT = (config.REPO_ROOT / "results" / "pseudopair_transfer.md").read_text(encoding="utf-8")


def main():
    a, b = splits.bounds("val")
    con = duckdb.connect()
    con.execute(f"""create temp table elig as select wallet from '{PNL}' where not is_dev and n_swaps>0
        and first_buy_ts>={a} and first_buy_ts<{b} group by 1 having count(*)>=40""")
    ok = True
    for name, cond in (("swap", "type in ('swap','mint&swap')"), ("transfer", "type = 'transfer'")):
        n = con.execute(f"""with r as (select row_number() over () rid, trader_map from '{RAW}'
              where {cond} and cardinality(trader_map) between 2 and 20 and timestamp > {a - 1} and timestamp <= {b - 1}),
            l as (select rid, unnest(map_keys(trader_map)) w from r),
            le as (select rid, w from l where w in (select wallet from elig))
            select count(*) from (select distinct least(x.w, y.w), greatest(x.w, y.w) from le x join le y on x.rid = y.rid and x.w < y.w)""").fetchone()[0]
        m = re.search(rf"{name} \(T1\): ([\d,]+) linked pairs", REPORT) or re.search(rf"## {name} \(T1\)\s+Linked pairs: ([\d,]+)", REPORT)
        rep = int(m.group(1).replace(",", ""))
        print(f"{name}: independent {n:,} vs report {rep:,}")
        ok &= n == rep
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
