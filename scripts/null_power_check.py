"""Power check for the base-rate null model (development window only): how many tests, and what survives multiple-testing correction?

Supports decision D1 in the proposal (how to reduce the number of tests). DESCRIPTIVE and DEV ONLY: no hypothesis is tested here.
Counts are for (anchor, candidate) pairs where the candidate was before the anchor at least once (definitions as in
`scripts/early_entry_profile.py`; deny-listed accounts and token creators removed). 'Linked' means the candidate has at least one
funder, bundle, swap or transfer link in the window (point-in-time, after the deny-list filter).

Benjamini-Hochberg at q < 0.05 with m tests can only flag a p-value of at most 0.05 / m. If every one of n events is 'before' and the expected
rate is r0, p = r0 ** n; the minimum n that can ever be flagged is n >= log(m / 0.05) / log(1 / r0).

    python scripts/null_power_check.py
"""
import math
import sys
from pathlib import Path

import duckdb
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_data import load_pickle   # noqa: E402

from wallet_linking import config       # noqa: E402
from wallet_linking.eval import splits  # noqa: E402
from wallet_linking.seeds import registry   # noqa: E402
from wallet_linking.signals import edges    # noqa: E402

OUT = config.REPO_ROOT / "results" / "null_power_check.md"
DER = config.REPO_ROOT / "data" / "derived"
PNL = (DER / "wallet_token_pnl_pre.parquet").as_posix()


def main():
    priv = config.REPO_ROOT / "private"
    files = sorted(priv.glob("kolscan_*wallets*.txt"))
    ids = registry.extend(priv, files)
    seeds = sorted({w for f in files for w in registry.read_seed_file(f)}, key=lambda w: ids[w])
    pre = (config.parquet_dir() / "pre_migration_tx").as_posix() + "/*.parquet"
    raw = config.raw_dir()
    tmp = config.REPO_ROOT / "data" / "tmp"
    b2s = load_pickle(raw / "bundle" / "bundle2sig_filtered.pkl")
    b2s_df = pd.DataFrame([(str(b), s) for b, sigs in b2s.items() for s in sigs], columns=["bundle", "sig"])
    exchange = [x.strip() for x in (raw / "bundle" / "exchange_account.txt").read_text().splitlines() if x.strip()]

    window = "dev"
    a, b = splits.bounds(window)
    args = splits.as_builder_args(window)
    con = duckdb.connect()
    con.execute(f"set memory_limit='8GB'; set temp_directory='{tmp.as_posix()}'; set preserve_insertion_order=false; set threads=4")
    edges.build_window_edges(con, pre, b2s_df, exchange, (raw / "bundle" / "first_sig_signer.jsonl").as_posix(), args["after_ts"], args["until_ts"], 20, 100)
    dl = (DER / f"denylist_{window}.parquet").as_posix()
    con.execute(f"create temp table dn as select w.id from wal w where w.wallet in (select wallet from '{dl}')")
    parts = []
    for sig in ("funder", "bundle", "swap", "transfer"):
        parts.append(f"select w.wallet, '{sig}' sig from (select a id from e_{sig} where a not in (select id from dn) and b not in (select id from dn) "
                     f"union select b from e_{sig} where a not in (select id from dn) and b not in (select id from dn)) x join wal w using (id)")
    con.execute("create temp table lw as " + " union all ".join(parts))

    con.register("seeds", pd.DataFrame({"wallet": seeds}))
    con.execute(f"""create temp table anchors as select s.wallet from seeds s join '{PNL}' p using (wallet)
        where not p.is_dev and p.n_swaps > 0 and p.first_buy_ts >= {a} and p.first_buy_ts < {b} group by 1 having count(*) >= 20""")
    con.execute(f"""create temp table ev as select p.wallet aw, p.mint, p.first_buy_key ak from '{PNL}' p join anchors using (wallet)
        where not p.is_dev and p.n_swaps > 0 and p.first_buy_ts >= {a} and p.first_buy_ts < {b} and p.entry_rank > 1 and p.sol_spent >= 1""")
    con.execute("create temp table ev5 as select * from ev where aw in (select aw from ev group by 1 having count(*) >= 5)")
    con.execute(f"""create temp table bef as select e.aw, c.wallet cw, e.mint from ev5 e join '{PNL}' c on c.mint = e.mint
        where c.n_swaps > 0 and not c.is_dev and c.first_buy_key < e.ak and c.wallet <> e.aw and c.wallet not in (select wallet from '{dl}')""")
    con.execute("create temp table pairs as select aw, cw, count(*) k from bef group by 1, 2")
    # events in which each candidate also bought (n): shared events regardless of order
    con.execute(f"""create temp table shared as select e.aw, c.wallet cw, count(*) n from ev5 e join '{PNL}' c on c.mint = e.mint
        where c.n_swaps > 0 and not c.is_dev and c.wallet <> e.aw and c.first_buy_key <> e.ak group by 1, 2""")
    n_anchor, n_ev = con.execute("select count(distinct aw), count(*) from ev5").fetchone()
    linked_all = con.execute("select count(distinct cw) from pairs where cw in (select wallet from lw)").fetchone()[0]
    cand_all = con.execute("select count(distinct cw) from pairs").fetchone()[0]
    by_sig = {s: con.execute(f"select count(distinct cw) from pairs where cw in (select wallet from lw where sig = '{s}')").fetchone()[0] for s in ("funder", "bundle", "swap", "transfer")}
    wal_total = con.execute(f"select count(distinct wallet) from '{PNL}' where n_swaps > 0 and not is_dev").fetchone()[0]
    wal_linked_any = con.execute(f"select count(distinct wallet) from lw where wallet in (select wallet from '{PNL}' where n_swaps > 0 and not is_dev)").fetchone()[0]
    opts = {
        "all pairs with at least 1 event": ("select count(*) from pairs", None),
        "(a) pairs with 5+ events": ("select count(*) from pairs where k >= 5", None),
        "(a) pairs with 10+ events": ("select count(*) from pairs where k >= 10", None),
        "(b) pairs whose candidate has any link (1+ event)": ("select count(*) from pairs where cw in (select wallet from lw)", None),
        "(b) linked candidates, 5+ events": ("select count(*) from pairs where k >= 5 and cw in (select wallet from lw)", None),
        "(b) linked candidates, 10+ events": ("select count(*) from pairs where k >= 10 and cw in (select wallet from lw)", None),
        "(c) one aggregate test per anchor": (None, n_anchor),
    }
    L = ["# Null-model power check (development window; descriptive)", "",
         "Generated by `scripts/null_power_check.py`. Development window only; no hypothesis is tested. Supports decision D1 (how to reduce the number of tests). "
         "Definitions are in the script header. Counts only.", "",
         f"{n_anchor} anchors with 5+ events; {n_ev:,} events. Candidates: {cand_all:,} distinct wallets were before an anchor at least once; **{linked_all:,} ({100 * linked_all / cand_all:.1f}%) have at least one funder, bundle, swap or transfer link** "
         f"(funder {by_sig['funder']:,}; bundle {by_sig['bundle']:,}; swap {by_sig['swap']:,}; transfer {by_sig['transfer']:,}; links overlap).",
         f"Across the whole window, {wal_linked_any:,} of {wal_total:,} wallets with a swap ({100 * wal_linked_any / wal_total:.1f}%) have any of the four links (after the deny-list).", "",
         "| Option | Tests m | Smallest p-value BH can flag (0.05 / m) | Minimum events that can ever be flagged if all are 'before', r0 = 0.5 / 0.3 / 0.1 |", "|---|---|---|---|"]
    for name, (sql, fixed) in opts.items():
        m = fixed if fixed is not None else con.execute(sql).fetchone()[0]
        if m == 0:
            continue
        thr = 0.05 / m
        need = [math.ceil(math.log(1 / thr) / math.log(1 / r0)) for r0 in (0.5, 0.3, 0.1)]
        cell = "n/a (an aggregate test uses a different statistic, not one binomial on events)" if fixed is not None else f"{need[0]} / {need[1]} / {need[2]}"
        L.append(f"| {name} | {m:,} | {thr:.1e} | {cell} |")
    L += ["", "Reading this: a candidate that is before the anchor on every one of n events can be flagged only if n is at least the last column. An anchor has a median of about "
          f"{con.execute('select median(c) from (select aw, count(*) c from ev5 group by 1)').fetchone()[0]:.0f} events, so with all pairs tested, only near-perfect early entry on 20 or more shared tokens can survive; "
          "fewer, better-chosen tests (options a to c) lower that bar. The real expected rate r0 is estimated from matched controls and is not known until the null model is built."]
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
