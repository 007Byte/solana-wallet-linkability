import duckdb
import pandas as pd

from wallet_linking.parse import denylist as dl


def _con(pairs, wallets):
    con = duckdb.connect()
    con.register("wal_df", pd.DataFrame({"wallet": wallets, "id": range(1, len(wallets) + 1)}))
    con.execute("create temp table wal as select * from wal_df")
    con.register("p", pd.DataFrame(pairs, columns=["a", "b"]))
    con.execute("create temp table e_swap as select least(a, b) a, greatest(a, b) b from p")
    con.execute("create temp table e_transfer as select * from e_swap where false")
    con.execute("create temp table e_bundle as select * from e_swap where false")
    return con


def _star(n_leaves, hub=1):
    return [(hub, 1 + hub + i) for i in range(n_leaves)]


def test_hub_threshold_is_strictly_more_than_the_limit():
    wallets = [f"w{i}" for i in range(1, 400)]
    con = _con(_star(100, hub=1) + _star(101, hub=150), wallets)
    hubs = dl.hub_table(con, max_partners=100)
    assert hubs["id"].tolist() == [150] and hubs["partners"].tolist() == [101]      # 100 partners is allowed, 101 is a hub


def test_small_clusters_are_never_hubs():
    wallets = [f"w{i}" for i in range(1, 30)]
    pairs = [(a, b) for a in range(1, 8) for b in range(a + 1, 8)]                 # a clique of 7 wallets, degree 6
    assert dl.hub_table(_con(pairs, wallets)).empty


def test_denylist_reports_reason_and_exchange_accounts():
    wallets = [f"w{i}" for i in range(1, 300)]
    con = _con(_star(120, hub=1), wallets)
    d = dl.denylist(con, exchange_wallets=["w200", "not_in_data"])
    assert set(d["reason"]) == {"hub_swap", "exchange"}
    assert d[d["reason"] == "hub_swap"]["wallet"].tolist() == ["w1"]
    assert d[d["reason"] == "exchange"]["wallet"].tolist() == ["w200"]


def test_filter_pairs_drops_only_pairs_with_a_denied_end():
    wallets = [f"w{i}" for i in range(1, 300)]
    con = _con(_star(120, hub=1) + [(200, 201), (202, 203)], wallets)
    name = dl.filter_pairs(con, "e_swap", [1])
    left = con.execute(f"select a, b from {name} order by a").fetchall()
    assert left == [(200, 201), (202, 203)]
    assert con.execute("select count(*) from e_swap").fetchone()[0] == 122         # original table untouched
