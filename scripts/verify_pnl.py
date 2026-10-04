"""Independent check of data/derived/wallet_token_pnl_pre.parquet.

Recomputes per-wallet PnL for sampled tokens in plain Python straight from the raw JSONL (no shared code with the
SQL in wallet_linking.parse.pnl) and compares every wallet x token cell. Also checks SOL conservation for every
token and that mark prices are not outliers against each token's own price history.

Usage: python scripts/verify_pnl.py [--random 8] [--top 5] [--window 20]
"""
import argparse
import json
import random

import duckdb

from wallet_linking import config
from wallet_linking.parse.pnl import DUP_TOKENS

SWAP = ("swap", "mint&swap")


def recompute(path, window):
    rows = [json.loads(line) for line in open(path, encoding="utf-8")]
    if path.stem in DUP_TOKENS:
        rows = [json.loads(s) for s in dict.fromkeys(json.dumps(r, sort_keys=True) for r in rows)]
    hold, spent, recv, dev, bought, sold, xin, xout = {}, {}, {}, set(), {}, {}, {}, {}
    for r in rows:
        for w, d in r["trader_map"].items():
            hold[w] = hold.get(w, 0.0) + d
            if r["type"] in SWAP:
                if d > 0:
                    bought[w] = bought.get(w, 0.0) + d
                elif d < 0:
                    sold[w] = sold.get(w, 0.0) - d
            elif d > 0:
                xin[w] = xin.get(w, 0.0) + d
            elif d < 0:
                xout[w] = xout.get(w, 0.0) - d
        if r["type"] in SWAP and r["sol_amount"] is not None:
            tot = sum(abs(d) for d in r["trader_map"].values())
            for w, d in r["trader_map"].items():
                flow = r["sol_amount"] * abs(d) / tot if tot else 0.0
                if flow < 0:
                    spent[w] = spent.get(w, 0.0) - flow
                else:
                    recv[w] = recv.get(w, 0.0) + flow
                if r["type"] == "mint&swap":
                    dev.add(w)
    priced = sorted((r for r in rows if r["type"] in SWAP and r["sol_amount"] is not None and r["token_amount"] is not None),
                    key=lambda r: (r["block_slot"], r["block_index"]))[-window:]
    tokens = sum(abs(r["token_amount"]) for r in priced)
    price = sum(abs(r["sol_amount"]) for r in priced) / tokens if tokens else 0.0
    return {w: (spent.get(w, 0.0), recv.get(w, 0.0), hold[w],
                recv.get(w, 0.0) - spent.get(w, 0.0) + max(hold[w], 0.0) * price, w in dev,
                recv.get(w, 0.0) - spent.get(w, 0.0) + max(bought.get(w, 0.0) - sold.get(w, 0.0), 0.0) * price,
                xin.get(w, 0.0), xout.get(w, 0.0)) for w in hold}


def close(a, b):
    return abs(a - b) <= 1e-7 + 1e-9 * max(abs(a), abs(b))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--random", type=int, default=8)
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--window", type=int, default=20)
    ap.add_argument("--table", default=str(config.REPO_ROOT / "data" / "derived" / "wallet_token_pnl_pre.parquet"))
    args = ap.parse_args()
    raw = config.raw_dir() / "tx" / "pre_migration_tx"
    src = (config.parquet_dir() / "pre_migration_tx").as_posix() + "/*.parquet"
    con = duckdb.connect()
    con.execute("set memory_limit='8GB'; set preserve_insertion_order=false; set threads=4")
    T = f"read_parquet('{args.table.replace(chr(92), '/')}')"
    dup = ", ".join(f"'{m}'" for m in DUP_TOKENS)

    # 1. SOL conservation for every token
    con.execute(f"""create or replace table a as select mint, sum(sol_amount) s from (
        select mint, sol_amount, type from read_parquet('{src}') where mint not in ({dup})
        union all
        select mint, sol_amount, type from (select distinct * from read_parquet('{src}') where mint in ({dup})))
        where type in ('swap','mint&swap') and sol_amount is not null group by 1""")
    con.execute(f"create or replace table b as select mint, sum(sol_received - sol_spent) s from {T} group by 1")
    n, bad, worst = con.execute("select count(*), count(*) filter (where abs(a.s - coalesce(b.s,0)) > 1e-6), "
                                "max(abs(a.s - coalesce(b.s,0))) from a left join b using (mint)").fetchone()
    print(f"[{'PASS' if bad == 0 else 'FAIL'}] SOL conservation: {n:,} tokens, {bad} off by >1e-6 SOL, worst gap {worst:.2e}")

    # 2. mark price sanity against each token's own median |price|
    con.execute(f"""create or replace table m as select mint, quantile_cont(abs(price), 0.5) med from read_parquet('{src}')
                    where type in ('swap','mint&swap') and price is not null group by 1""")
    con.execute(f"create or replace table lp as select mint, any_value(last_price) lp from {T} group by 1")
    far, tot = con.execute("select count(*) filter (where lp > 5*med or lp < med/5), count(*) from lp join m using (mint)").fetchone()
    print(f"[INFO] tokens whose mark price is >5x or <1/5 of the token's median |price|: {far:,} of {tot:,} ({far / tot:.1%})")

    # 3. independent recompute for random tokens and for the tokens of the top cells
    top = [r[0] for r in con.execute(f"select mint from {T} where sol_spent > 1 order by swap_pnl_sol desc limit {args.top}").fetchall()]
    rng = random.Random(5)
    mints = sorted({p.stem for p in raw.glob("*.jsonl")})
    sample = list(dict.fromkeys(top + rng.sample(mints, args.random) + list(DUP_TOKENS)))
    cells = bad_cells = 0
    for m in sample:
        got = {r[0]: r[1:] for r in con.execute(
            f"select wallet, sol_spent, sol_received, holdings_end, total_pnl_sol, is_dev, swap_pnl_sol, xfer_in, xfer_out from {T} where mint = '{m}'").fetchall()}
        want = recompute(raw / f"{m}.jsonl", args.window)
        problems = [w for w in set(got) | set(want)
                    if w not in got or w not in want
                    or not all(close(a, b) for a, b in zip((*got[w][:4], *got[w][5:]), (*want[w][:4], *want[w][5:])))
                    or got[w][4] != want[w][4]]
        cells += len(want)
        bad_cells += len(problems)
        if problems:
            print(f"   mismatch in {m[:10]}: {len(problems)} wallets, e.g. {problems[:2]}")
    print(f"[{'PASS' if bad_cells == 0 else 'FAIL'}] independent recompute from raw JSONL: {len(sample)} tokens, "
          f"{cells:,} wallet cells, {bad_cells} mismatches")


if __name__ == "__main__":
    main()
