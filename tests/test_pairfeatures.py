import duckdb
import numpy as np
import pandas as pd
import pytest

from wallet_linking.eval import pairfeatures as pf


def _con(rows, slots, edges=None, elig=None):
    con = duckdb.connect()
    con.register("wtx_df", pd.DataFrame(rows, columns=["wid", "mint", "ts", "slot", "ss", "ls", "er", "n"]))
    con.execute("create table wtx as select * from wtx_df")
    con.register("slots_df", pd.DataFrame(slots, columns=["wid", "slot"]))
    con.execute("create table slots as select * from slots_df")
    for s in pf.SIGNALS:
        e = (edges or {}).get(s, [])
        con.register(f"e_{s}", pd.DataFrame(e, columns=["ia", "ib"]).astype("int64"))
        con.execute(f"create table ee_{s} as select * from e_{s}")
    con.register("el", pd.DataFrame({"wid": elig if elig is not None else [1, 2, 3, 4, 5, 6]}))
    con.execute("create table elig as select * from el")
    return con


def _world():
    rng = np.random.default_rng(1)
    rows, slots = [], []
    # wallets 1 and 2: planted copier pair, 8 shared tokens, wallet 1 enters first by 0 to 1 s, both early (rank <= 10) in tokens of 100 buyers
    for t in range(8):
        t0 = 1_000_000 + 10_000 * t
        rows += [(1, f"m{t}", t0, 5_000 + 100 * t, 1.0, t0 + 600, 3, 100), (2, f"m{t}", t0 + 1, 5_000 + 100 * t, 1.0, t0 + 601, 4, 100)]
        slots += [(1, 5_000 + 100 * t), (2, 5_000 + 100 * t)]
    # wallets 3 and 4: share 8 tokens at independent times and late ranks
    for t in range(8):
        t0 = 2_000_000 + 10_000 * t
        rows += [(3, f"n{t}", t0 + int(rng.integers(0, 5000)), 9_000 + 100 * t, 0.2, None, 60, 100), (4, f"n{t}", t0 + int(rng.integers(0, 5000)), 9_050 + 100 * t, 5.0, None, 70, 100)]
        slots += [(3, 9_000 + 100 * t), (4, 9_050 + 100 * t)]
    # wallets 5 and 6: no shared token
    for t in range(4):
        rows += [(5, f"p{t}", 3_000_000 + t, 20_000 + t, 1.0, None, 20, 100), (6, f"q{t}", 3_100_000 + t, 30_000 + t, 1.0, None, 20, 100)]
        slots += [(5, 20_000 + t), (6, 30_000 + t)]
    return rows, slots


def test_feature_set_follows_the_leakage_matrix():
    timing = {f for g in ("TIMING", "LEADLAG", "SLOT", "EARLY") for f in pf.GROUPS[g]}
    for sig in ("swap", "bundle"):
        for cfg in ("A", "C"):
            assert not timing & set(pf.feature_set(cfg, sig))
    for sig in ("transfer", "funder"):
        assert timing <= set(pf.feature_set("C", sig))                    # nothing is contaminated by transfer or funder
    assert not any(f.startswith("G") for f in pf.feature_set("C", "funder"))
    a = pf.feature_set("A", "transfer")
    assert "G02" not in a and {"G01", "G03", "G04", "G05", "G06"} <= set(a)   # the label signal's own edge is never a feature
    b1 = pf.feature_set("B_tier1", "x")
    assert "G03" in b1 and not {"G01", "G02", "G04"} & set(b1) and not timing & set(b1)
    b2 = pf.feature_set("B_bundle", "x")
    assert not any(f.startswith("G") for f in b2) and not timing & set(b2)


def test_planted_copier_pair_scores_high_on_timing_and_slot_and_qualifying_token_is_excluded():
    rows, slots = _world()
    con = _con(rows, slots, edges={"funder": [(1, 2)]})
    pairs = np.array([[1, 2], [3, 4], [5, 6]])
    act = np.array([0, 8.0, 8.0, 8.0, 8.0, 4.0, 4.0])
    F = pf.compute(con, pairs, act, sd=(1.0, 1.0))
    cop, rnd, dis = F.iloc[0], F.iloc[1], F.iloc[2]
    assert cop["qualifying_excluded"] == 1 and cop["P13"] == 7           # 8 shared tokens, one (the earliest near token) excluded
    assert cop["P17"] == 1.0 and cop["P18"] == 1.0 and cop["P22"] == 1.0   # every remaining token within 1 s, wallet 1 always first
    assert cop["P23"] == 1.0 and cop["P24"] == 1.0 and cop["P25"] == 1.0
    assert cop["P27"] == 7 and cop["P26"] > 5                             # both early on every remaining token, far above the permutation null
    assert cop["G01"] == 1 and cop["G02"] == 0
    assert rnd["qualifying_excluded"] == 0 and rnd["P13"] == 8 and rnd["P17"] < 0.5 and rnd["P27"] == 0 and rnd["P26"] < 0
    assert dis["P13"] == 0 and np.isnan(dis["P17"]) and np.isnan(dis["P22"]) and np.isnan(dis["P26"]) and dis["P24"] == 0
    assert dis["P27"] == 0 and dis["G01"] == 0


def test_features_are_symmetric_in_the_pair_orientation():
    rows, slots = _world()
    con = _con(rows, slots)
    act = np.array([0, 8.0, 9.0, 8.0, 12.0, 4.0, 4.0])
    F = pf.compute(con, np.array([[1, 2], [3, 4], [5, 6]]), act, sd=(1.0, 1.0))
    G = pf.compute(con, np.array([[2, 1], [4, 3], [6, 5]]), act, sd=(1.0, 1.0))
    np.testing.assert_allclose(F[pf.P_IDS].to_numpy(float), G[pf.P_IDS].to_numpy(float), equal_nan=True, atol=1e-9)


def test_edge_graph_features_use_only_allowed_signals():
    rows, slots = _world()
    edges = {"funder": [(1, 3), (2, 3)], "bundle": [(1, 2)], "swap": [(1, 4), (2, 4)]}
    con = _con(rows, slots, edges=edges)
    pairs = np.array([[1, 2], [3, 4]])
    g_f = pf.edge_graph_features(con, pairs, ["funder"])
    assert g_f.loc[0, "G05"] == 1 and g_f.loc[0, "G06"] == 2           # 1 and 2 share neighbour 3 in the funder graph, no direct funder edge
    g_b = pf.edge_graph_features(con, pairs, ["bundle"])
    assert g_b.loc[0, "G06"] == 1 and g_b.loc[1, "G06"] == 3            # directly bundled; 3 and 4 not connected through bundle
    assert pf.edge_graph_features(con, pairs, []).isna().all().all()


def test_time_of_day_helpers():
    h1 = np.array([[1.0] + [0.0] * 23])
    assert pf._cos(h1, h1)[0] == pytest.approx(1.0) and pf._js(h1, h1)[0] == pytest.approx(0.0)
    h2 = np.array([[0.0] * 23 + [1.0]])
    assert pf._cos(h1, h2)[0] == pytest.approx(0.0) and pf._js(h1, h2)[0] == pytest.approx(1.0)
