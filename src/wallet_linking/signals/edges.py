"""Wallet-pair edges for the four linking signals, built point-in-time.

Signals (see docs/EVAL_SPEC.md):
  funder    same first signer (first_sig_signer.jsonl), excluding exchange signers, clusters of 2..max_tight wallets
  bundle    wallets that trade in the same MELT bundle (bundles with <= max_wallets wallets)
  swap      wallets in the same multi-wallet swap row (2..max_row wallets)
  transfer  wallets in the same token-transfer row (2..max_row wallets)

Point-in-time rule: swap, transfer and bundle edges use only rows with after_ts < timestamp <= until_ts (Unix seconds,
event time; either bound may be None). The funder link has no timestamp of its own; it is known once both wallets exist,
so with until_ts it is restricted to wallets first seen at or before until_ts (needs the `first_seen` table).

Each builder creates a temp table e_<name>(a, b, k) of distinct pairs with a < b and k = a * 2^32 + b, where a and b are
ids from the wallet dictionary (ordered by wallet string, so ids are deterministic).
"""
from __future__ import annotations

import duckdb
import pandas as pd

SHIFT = 4294967296
SWAP_TYPES = "('swap', 'mint&swap')"


def _tf(after_ts, until_ts, col: str = "timestamp") -> str:
    parts = []
    if after_ts is not None:
        parts.append(f"{col} > {int(after_ts)}")
    if until_ts is not None:
        parts.append(f"{col} <= {int(until_ts)}")
    return " and ".join(parts) or "true"


def _q(path: str) -> str:
    return path.replace("\\", "/").replace("'", "''")


def wallet_dictionary(con: duckdb.DuckDBPyConnection, globs: list[str], name: str = "wal") -> int:
    """temp table `name`(wallet, id): every wallet in the given Parquet globs, ids ordered by wallet string."""
    union = " union ".join(
        f"select distinct wallet from (select unnest(map_keys(trader_map)) wallet from read_parquet('{_q(g)}'))" for g in globs)
    con.execute(f"create or replace temp table {name} as select wallet, row_number() over (order by wallet) id from ({union})")
    return con.execute(f"select count(*) from {name}").fetchone()[0]


def first_seen(con: duckdb.DuckDBPyConnection, globs: list[str], wal: str = "wal", name: str = "first_seen") -> None:
    """temp table `name`(id, first_ts): the first trade timestamp of each wallet across the globs."""
    union = " union all ".join(
        f"select unnest(map_keys(trader_map)) wallet, timestamp from read_parquet('{_q(g)}')" for g in globs)
    con.execute(f"""create or replace temp table {name} as
        select w.id, min(t.timestamp) first_ts from ({union}) t join {wal} w on w.wallet = t.wallet group by w.id""")


def _pairs(con, name: str, legs: str) -> None:
    con.execute(f"""create or replace temp table e_{name} as
        select distinct a.id a, b.id b, a.id * {SHIFT} + b.id k from {legs} a join {legs} b on a.rid = b.rid and a.id < b.id""")


def _legs(con, name: str, rows_sql: str, wal: str) -> str:
    """rows_sql yields (trader_map); builds temp table legs_<name>(rid, id)."""
    con.execute(f"""create or replace temp table legs_{name} as select t.rid, w.id from (
        select rid, unnest(map_keys(trader_map)) wallet from (select row_number() over () rid, trader_map from ({rows_sql}))) t
        join {wal} w on w.wallet = t.wallet""")
    return f"legs_{name}"


def swap_edges(con, pre: str, post: str | None = None, after_ts=None, until_ts=None, max_row: int = 20, wal: str = "wal") -> None:
    tf = _tf(after_ts, until_ts)
    sql = f"select trader_map from read_parquet('{_q(pre)}') where type in {SWAP_TYPES} and cardinality(trader_map) between 2 and {max_row} and {tf}"
    if post:
        sql += f" union all select trader_map from read_parquet('{_q(post)}') where cardinality(trader_map) between 2 and {max_row} and {tf}"
    _pairs(con, "swap", _legs(con, "swap", sql, wal))


def transfer_edges(con, pre: str, after_ts=None, until_ts=None, max_row: int = 20, wal: str = "wal") -> None:
    tf = _tf(after_ts, until_ts)
    sql = f"select trader_map from read_parquet('{_q(pre)}') where type = 'transfer' and cardinality(trader_map) between 2 and {max_row} and {tf}"
    _pairs(con, "transfer", _legs(con, "transfer", sql, wal))


def bundle_edges(con, bundle2sig: pd.DataFrame, pre: str, post: str | None = None, after_ts=None, until_ts=None,
                 max_wallets: int = 20, wal: str = "wal") -> None:
    """bundle2sig has columns bundle, sig."""
    tf = _tf(after_ts, until_ts)
    con.register("b2s", bundle2sig)
    src = f"select signature, unnest(map_keys(trader_map)) wallet from read_parquet('{_q(pre)}') where signature in (select sig from b2s) and {tf}"
    if post:
        src += f" union all select signature, unnest(map_keys(trader_map)) from read_parquet('{_q(post)}') where signature in (select sig from b2s) and {tf}"
    con.execute(f"""create or replace temp table bw as select distinct b.bundle, w.id from ({src}) t
        join b2s b on b.sig = t.signature join {wal} w on w.wallet = t.wallet""")
    con.execute(f"""create or replace temp table e_bundle as select distinct a.id a, b.id b, a.id * {SHIFT} + b.id k
        from bw a join bw b on a.bundle = b.bundle and a.id < b.id
        where a.bundle not in (select bundle from bw group by 1 having count(*) > {max_wallets})""")


def funder_edges(con, first_sig_signer_path: str, exchange_signers: list[str], until_ts=None, max_tight: int = 100,
                 wal: str = "wal", first_seen_table: str = "first_seen") -> None:
    """Needs the first_seen table when until_ts is given. Also creates temp tables fw(id, signer) and fsize(signer, n, is_exchange)."""
    con.register("ex", pd.DataFrame({"signer": exchange_signers}))
    seen = f"join {first_seen_table} fsn on fsn.id = w.id and fsn.first_ts <= {int(until_ts)}" if until_ts is not None else ""
    con.execute(f"""create or replace temp table fw as select distinct w.id, f.signer
        from (select distinct account, signer from read_json('{_q(first_sig_signer_path)}', format='newline_delimited')
              where account is not null and signer is not null) f join {wal} w on w.wallet = f.account {seen}""")
    con.execute("create or replace temp table fsize as select signer, count(*) n, signer in (select signer from ex) is_exchange from fw group by signer")
    con.execute(f"""create or replace temp table e_funder as select distinct least(a.id, b.id) a, greatest(a.id, b.id) b,
            least(a.id, b.id) * {SHIFT} + greatest(a.id, b.id) k
        from fw a join fw b on a.signer = b.signer and a.id < b.id
        where a.signer in (select signer from fsize where n between 2 and {max_tight} and not is_exchange)""")


def build_window_edges(con, pre: str, bundle2sig: pd.DataFrame, exchange_signers: list[str], first_sig_signer_path: str,
                       after_ts, until_ts, max_row: int = 20, max_tight: int = 100) -> None:
    """Dictionary plus all four edge tables (e_swap, e_transfer, e_bundle, e_funder) for one window, point-in-time, pre-migration rows only."""
    wallet_dictionary(con, [pre])
    first_seen(con, [pre])
    swap_edges(con, pre, None, after_ts, until_ts, max_row)
    transfer_edges(con, pre, after_ts, until_ts, max_row)
    bundle_edges(con, bundle2sig, pre, None, after_ts, until_ts, max_row)
    funder_edges(con, first_sig_signer_path, exchange_signers, until_ts, max_tight)
