"""Deny-list: accounts that are not independent wallets, so they must not create or inflate wallet-pair links.

Two reasons, kept separate in the output (`reason` column):

  exchange   the wallet is in MELT's exchange account list (exchange_account.txt). Many unrelated wallets deal with an exchange.
  hub_<sig>  HUB: in the window's edge table for that signal (swap, transfer, bundle) the account is paired with MORE THAN
             `max_partners` distinct other wallets. The limit is the project's existing "tight cluster" size (100, the funder
             limit), not a number tuned on results. One owner rarely runs 100+ linked wallets inside a launch window; pools,
             routers and program accounts sit in rows with thousands of strangers. A hub is a STRUCTURAL label ("links to
             too many wallets to mean common control"), not a claim about what the account is.

Hubs are computed from point-in-time edge tables (build them with the window's `after_ts`/`until_ts`), so a window's deny-list
uses only that window's events. The deny-list is applied to pairs: `filter_pairs` drops every pair that has a deny-listed end.

The funder signal needs no hub step: its clusters are already capped at `max_tight` and exchange signers are excluded.

Not covered: template bots (many wallets running one script). They look like ordinary wallets and need their own filter.
"""
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

HUB_SIGNALS = {"swap": "e_swap", "transfer": "e_transfer", "bundle": "e_bundle"}
MAX_PARTNERS = 100


def load_exchange_accounts(path: Path) -> list[str]:
    """One address per line (MELT bundle/exchange_account.txt)."""
    return [x.strip() for x in Path(path).read_text().splitlines() if x.strip()]


def hub_table(con: duckdb.DuckDBPyConnection, signals: dict[str, str] | None = None, max_partners: int = MAX_PARTNERS) -> pd.DataFrame:
    """Accounts with more than `max_partners` distinct partners, per signal. Edge tables e_<name>(a, b) must exist.

    Returns columns id, signal, partners (one row per account and signal).
    """
    signals = signals if signals is not None else HUB_SIGNALS
    frames = []
    for sig, table in signals.items():
        df = con.execute(f"""select id, '{sig}' as signal, count(*) as partners
            from (select a id from {table} union all select b from {table}) group by id having count(*) > {int(max_partners)}""").df()
        frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["id", "signal", "partners"])


def denylist(con: duckdb.DuckDBPyConnection, exchange_wallets: list[str], signals: dict[str, str] | None = None,
             max_partners: int = MAX_PARTNERS, wal: str = "wal") -> pd.DataFrame:
    """One row per (wallet, reason): columns wallet, id, reason ('exchange' or 'hub_<signal>'), partners (NaN for exchange)."""
    hubs = hub_table(con, signals, max_partners)
    names = con.execute(f"select id, wallet from {wal}").df()
    out = hubs.merge(names, on="id")
    out["reason"] = "hub_" + out["signal"]
    out = out[["wallet", "id", "reason", "partners"]]
    ex = names[names["wallet"].isin(set(exchange_wallets))].assign(reason="exchange", partners=float("nan"))[["wallet", "id", "reason", "partners"]]
    return pd.concat([out, ex], ignore_index=True).sort_values(["reason", "id"]).reset_index(drop=True)


def filter_pairs(con: duckdb.DuckDBPyConnection, table: str, deny_ids: pd.Series | list[int], name: str | None = None) -> str:
    """Create temp table `name` (default `<table>_nd`) with the pairs of `table` that have no deny-listed end; return its name."""
    name = name or f"{table}_nd"
    ids = pd.DataFrame({"id": list(dict.fromkeys(int(i) for i in deny_ids))})
    con.register("deny_ids_tmp", ids)
    con.execute(f"""create or replace temp table {name} as select * from {table}
        where a not in (select id from deny_ids_tmp) and b not in (select id from deny_ids_tmp)""")
    con.unregister("deny_ids_tmp")
    return name
