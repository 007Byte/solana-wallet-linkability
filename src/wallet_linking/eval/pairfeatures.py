"""Pair features for RQ-a (docs/PAIR_FEATURES_SPEC.md, decision D44, amendment 1). Behaviour features P01 to P30 and edge features G01 to G06 for unordered wallet pairs.

Computation is in DuckDB over four support tables (built from a PairSets object by `build_support`, or from synthetic data in the unit tests):
  wtx(wid, mint, ts, slot, ss, ls, er, n)   one row per wallet-token bought in the window: first-buy timestamp and block slot, SOL spent, last-sell timestamp (null if none),
                                              entry rank among non-creator buyers (ties by wallet id) and the number n of such buyers
  slots(wid, slot)                          distinct block slots of the wallet's swap trades in the window
  elig(wid)                                 eligible wallets of the variant (used for the standard deviations of AS0 and the graph of G05, G06)
  ee_swap / ee_transfer / ee_bundle / ee_funder (ia, ib)   point-in-time edge pairs, ia < ib
Every feature is a symmetric function of the pair (pairs are given with ia < ib). The qualifying token of a pair (the shared token with the earliest min(first-buy time) among those
with |delta tau| < 30 s) is excluded from every S-based feature for ALL pairs (spec section 6.1). Features that need at least `S_MIN` shared tokens are NaN otherwise.
`feature_set(config, label_signal)` returns the feature IDs a model may use (the leakage matrix of spec section 5).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

K_EARLY, S_MIN, NEAR_SECONDS = 10, 3, 30
SIGNALS = ["funder", "transfer", "bundle", "swap"]
TIER1 = {"swap", "transfer", "funder"}
GROUPS = {
    "ACT": ["P01", "P02", "P03", "P04"], "SIZE": ["P05", "P06", "P07", "P08", "P09"], "STYLE": ["P10", "P11", "P12"], "OVERLAP": ["P13", "P14", "P15", "P16"],
    "TIMING": ["P17", "P18", "P19", "P20", "P21"], "LEADLAG": ["P22", "P23"], "SLOT": ["P24", "P25"], "EARLY": ["P26", "P27", "P28"], "TOD": ["P29", "P30"],
}
CONTAMINATED_BY = {"swap": {"TIMING", "LEADLAG", "SLOT", "EARLY"}, "bundle": {"TIMING", "LEADLAG", "SLOT", "EARLY"}, "transfer": set(), "funder": set()}
P_IDS = [f"P{i:02d}" for i in range(1, 31)]
G_IDS = [f"G{i:02d}" for i in range(1, 7)]
G_OF = {"funder": "G01", "transfer": "G02", "bundle": "G03", "swap": "G04"}


def feature_set(config: str, label_signal: str) -> list[str]:
    """Feature IDs allowed in a held-out configuration (spec section 5). config: 'A' (leave one signal out; label_signal is the signal), 'B_tier1' (labels from tier 1;
    label_signal ignored), 'B_bundle' (labels from bundle), 'C' (behaviour only; label_signal the signal). G05 and G06 are computed over the allowed signals (see allowed_signals)."""
    if config == "A":
        labels = {label_signal}
    elif config == "B_tier1":
        labels = set(TIER1)
    elif config == "B_bundle":
        labels = {"bundle"} | set(TIER1)       # tier 1 removed as well (spec section 5)
    elif config == "C":
        labels = {label_signal}
    else:
        raise ValueError(config)
    bad = set().union(*(CONTAMINATED_BY[s] for s in labels))
    behaviour = [f for g, ids in GROUPS.items() if g not in bad for f in ids]
    if config == "C":
        return behaviour
    allowed = allowed_signals(config, label_signal)
    edge = [G_OF[s] for s in allowed] + (["G05", "G06"] if allowed else [])
    return behaviour + edge


def allowed_signals(config: str, label_signal: str) -> list[str]:
    if config == "A":
        return [s for s in SIGNALS if s != label_signal]
    if config == "B_tier1":
        return ["bundle"]
    if config == "B_bundle":
        return []
    return []


def build_support(ps, wids: np.ndarray | None = None) -> None:
    """Create wtx, slots (for the wallets in `wids`, default all), elig is created by PairSets.variant. Uses the PairSets connection."""
    from wallet_linking import config
    from wallet_linking.eval import splits
    con = ps.con
    a, b = splits.bounds(ps.window)
    con.execute("""create or replace table wtx as select d.wid, w.mint, w.ts, w.fk // 100000 slot, w.ss, w.ls, t.er, t.n from wt0 w join wd d using (wallet)
                   join wt t on t.wid = d.wid and t.mint = w.mint""")
    pre = (config.parquet_dir() / "pre_migration_tx").as_posix() + "/*.parquet"
    if wids is not None:
        con.register("wids_df", pd.DataFrame({"wid": np.unique(wids)}))
        keep = "and d.wid in (select wid from wids_df)"
    else:
        keep = ""
    con.execute(f"""create or replace table slots as select distinct d.wid, t.block_slot slot from (
                      select unnest(map_keys(trader_map)) wallet, block_slot from read_parquet('{pre}')
                      where type in ('swap', 'mint&swap') and timestamp >= {a} and timestamp < {b}) t join wd d on d.wallet = t.wallet where true {keep}""")


def profiles(con, wids: np.ndarray) -> dict:
    """Wallet profile arrays aligned to `wids` (unique, sorted): act, tokens, m, iqr, sold_share, hold, entp, hist (n x 24)."""
    con.register("pw", pd.DataFrame({"wid": wids}))
    df = con.execute("""
        select w.wid, count(*) tokens,
               median(case when ss > 0 then ln(ss) end) m,
               quantile_cont(case when ss > 0 then ln(ss) end, 0.75) - quantile_cont(case when ss > 0 then ln(ss) end, 0.25) iqr,
               avg((ls is not null and ls >= ts)::int) sold_share,
               median(case when ls is not null and ls >= ts then ln(1 + (ls - ts)) end) hold_med,
               median((er - 1.0) / n) entp
        from wtx w join pw using (wid) group by w.wid""").df().set_index("wid").reindex(wids)
    hh = con.execute("""select w.wid, ((ts % 86400) // 3600)::int h, count(*) c from wtx w join pw using (wid) group by 1, 2""").df()
    hist = np.zeros((len(wids), 24))
    pos = pd.Series(np.arange(len(wids)), index=wids)
    hist[pos.loc[hh["wid"]].to_numpy(), hh["h"].to_numpy()] = hh["c"].to_numpy()
    hist = hist / np.maximum(hist.sum(axis=1, keepdims=True), 1)
    con.unregister("pw")
    return {"tokens": df["tokens"].to_numpy(float), "m": df["m"].to_numpy(float), "iqr": df["iqr"].to_numpy(float), "sold_share": df["sold_share"].to_numpy(float),
            "hold": df["hold_med"].fillna(0.0).to_numpy(float), "entp": df["entp"].to_numpy(float), "hist": hist}


def _cos(h1: np.ndarray, h2: np.ndarray) -> np.ndarray:
    num = (h1 * h2).sum(1)
    den = np.sqrt((h1 ** 2).sum(1) * (h2 ** 2).sum(1))
    return np.where(den > 0, num / np.where(den > 0, den, 1), np.nan)


def _js(h1: np.ndarray, h2: np.ndarray) -> np.ndarray:
    m = 0.5 * (h1 + h2)

    def kl(p, q):
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.where(p > 0, p * np.log2(p / np.where(q > 0, q, 1)), 0.0)
        return t.sum(1)
    return 0.5 * kl(h1, m) + 0.5 * kl(h2, m)


def compute(con, pairs: np.ndarray, act: np.ndarray, sd: tuple[float, float], k: int = K_EARLY, s_min: int = S_MIN, chunk: int = 400_000) -> pd.DataFrame:
    """Features P01 to P30 and G01 to G04 for `pairs` (n x 2 array of wallet ids with ia < ib). `act` is indexed by wallet id (swap trades in the window). `sd` = (sd of ln activity,
    sd of m over the eligible wallets of the variant) for P09. Returns one row per pair in the given order."""
    out = []
    for i in range(0, len(pairs), chunk):
        out.append(_compute_chunk(con, pairs[i:i + chunk], act, sd, k, s_min))
    return pd.concat(out, ignore_index=True)


def _compute_chunk(con, pairs, act, sd, k, s_min) -> pd.DataFrame:
    n = len(pairs)
    pp = pd.DataFrame({"pid": np.arange(n), "ia": pairs[:, 0], "ib": pairs[:, 1]})
    con.register("pp", pp)
    wids = np.unique(pairs.ravel())
    pf = profiles(con, wids)
    pos = pd.Series(np.arange(len(wids)), index=wids)
    ia, ib = pos.loc[pairs[:, 0]].to_numpy(), pos.loc[pairs[:, 1]].to_numpy()
    la, lb = np.log(act[pairs[:, 0]]), np.log(act[pairs[:, 1]])
    ta, tb = np.log(pf["tokens"][ia]), np.log(pf["tokens"][ib])
    ma, mb = pf["m"][ia], pf["m"][ib]
    F = pd.DataFrame(index=np.arange(n))
    F["P01"] = np.abs(la - lb); F["P02"] = np.minimum(la, lb); F["P03"] = np.maximum(la, lb); F["P04"] = np.abs(ta - tb)
    F["P05"] = np.abs(ma - mb); F["P06"] = np.minimum(ma, mb); F["P07"] = np.maximum(ma, mb); F["P08"] = np.abs(pf["iqr"][ia] - pf["iqr"][ib])
    F["P09"] = np.sqrt(((la - lb) / sd[0]) ** 2 + ((ma - mb) / sd[1]) ** 2)
    F["P10"] = np.abs(pf["hold"][ia] - pf["hold"][ib]); F["P11"] = np.abs(pf["sold_share"][ia] - pf["sold_share"][ib]); F["P12"] = np.abs(pf["entp"][ia] - pf["entp"][ib])
    F["P29"] = _cos(pf["hist"][ia], pf["hist"][ib]); F["P30"] = _js(pf["hist"][ia], pf["hist"][ib])
    # shared tokens with the qualifying token excluded for every pair
    con.execute("""create or replace table sh as select p.pid, a.mint, a.ts ta, b.ts tb, a.er era, b.er erb, a.n n, abs(a.ts - b.ts) dt, least(a.ts, b.ts) tmin
                   from pp p join wtx a on a.wid = p.ia join wtx b on b.mint = a.mint and b.wid = p.ib""")
    con.execute(f"""create or replace table shq as select *, case when dt < {NEAR_SECONDS} and row_number() over (partition by pid, (dt < {NEAR_SECONDS}) order by tmin, mint) = 1 then 1 else 0 end excl from sh""")
    q = f"(case when n <= {k} then 1.0 else {k} * ({k} - 1.0) / (n * (n - 1.0)) end)"
    agg = con.execute(f"""select pid, count(*) s, sum((era <= {k} and erb <= {k})::int) c, sum({q}) e, sum({q} * (1 - {q})) v,
                           avg((dt <= 1)::int) f1, avg((dt <= 5)::int) f5, avg((dt <= 30)::int) f30, median(dt) mdt, median(ln(1 + dt)) mldt,
                           count(*) filter (where ta < tb) lead_a, count(*) filter (where tb < ta) lead_b,
                           median(dt) filter (where ta < tb) med_a, median(dt) filter (where tb < ta) med_b
                         from shq where excl = 0 group by pid""").df().set_index("pid").reindex(np.arange(n))
    ex = con.execute("select pid, max(excl) x from shq group by pid").df().set_index("pid").reindex(np.arange(n))["x"].fillna(0).to_numpy()
    s = agg["s"].fillna(0).to_numpy(float)
    big_n = float(con.execute("select count(distinct mint) from wtx").fetchone()[0])
    ts_a, ts_b = np.maximum(np.exp(ta) - ex, 0.0), np.maximum(np.exp(tb) - ex, 0.0)       # token sets without the qualifying token
    F["P13"] = s
    F["P14"] = s / np.maximum(ts_a + ts_b - s, 1.0)
    F["P15"] = s / np.maximum(np.minimum(ts_a, ts_b), 1.0)
    e_ov = ts_a * ts_b / big_n
    var_ov = ts_a * ts_b * np.maximum(big_n - ts_a, 0) * np.maximum(big_n - ts_b, 0) / (big_n ** 2 * (big_n - 1.0))
    F["P16"] = np.where(var_ov > 0, (s - e_ov) / np.sqrt(np.where(var_ov > 0, var_ov, 1)), np.nan)
    ok = s >= s_min
    for col, key in (("P17", "f1"), ("P18", "f5"), ("P19", "f30"), ("P20", "mdt"), ("P21", "mldt")):
        F[col] = np.where(ok, agg[key].to_numpy(float), np.nan)
    la_, lb_ = agg["lead_a"].fillna(0).to_numpy(float), agg["lead_b"].fillna(0).to_numpy(float)
    f = la_ / np.maximum(la_ + lb_, 1.0)
    has_lead = ok & ((la_ + lb_) > 0)
    F["P22"] = np.where(has_lead, np.maximum(f, 1 - f), np.nan)
    leader_med = np.where(f > 0.5, agg["med_a"].to_numpy(float), np.where(f < 0.5, agg["med_b"].to_numpy(float), np.nan))
    F["P23"] = np.where(has_lead, leader_med, np.nan)
    # same-slot activity
    sc = con.execute("select wid, count(*) c from slots group by wid").df().set_index("wid")["c"]
    ca, cb = sc.reindex(pairs[:, 0]).fillna(0).to_numpy(float), sc.reindex(pairs[:, 1]).fillna(0).to_numpy(float)
    both = con.execute("select p.pid, count(*) c from pp p join slots a on a.wid = p.ia join slots b on b.wid = p.ib and b.slot = a.slot group by p.pid").df().set_index("pid")["c"].reindex(np.arange(n)).fillna(0).to_numpy(float)
    con.execute("create or replace table slots_exp as select distinct s.wid, s.slot + d.d slot from slots s cross join (select unnest(range(-2, 3)) d) d where s.wid in (select ia from pp union select ib from pp)")
    ab = con.execute("select p.pid, count(*) c from pp p join slots a on a.wid = p.ia join slots_exp b on b.wid = p.ib and b.slot = a.slot group by p.pid").df().set_index("pid")["c"].reindex(np.arange(n)).fillna(0).to_numpy(float)
    ba = con.execute("select p.pid, count(*) c from pp p join slots a on a.wid = p.ib join slots_exp b on b.wid = p.ia and b.slot = a.slot group by p.pid").df().set_index("pid")["c"].reindex(np.arange(n)).fillna(0).to_numpy(float)
    den = np.minimum(ca, cb)
    F["P24"] = np.where(den > 0, both / np.where(den > 0, den, 1), np.nan)
    F["P25"] = np.where((ca > 0) & (cb > 0), 0.5 * (ab / np.where(ca > 0, ca, 1) + ba / np.where(cb > 0, cb, 1)), np.nan)
    # early co-occurrence (B0)
    c, e, v = agg["c"].fillna(0).to_numpy(float), agg["e"].fillna(0).to_numpy(float), agg["v"].fillna(0).to_numpy(float)
    F["P26"] = np.where(ok & (v > 0), np.round((c - e) / np.sqrt(np.where(v > 0, v, 1)), 9), np.nan)
    F["P27"] = c; F["P28"] = e
    for sig, gid in G_OF.items():
        F[gid] = con.execute(f"select p.pid, 1 x from pp p join ee_{sig} t on t.ia = p.ia and t.ib = p.ib").df().set_index("pid")["x"].reindex(np.arange(n)).fillna(0).to_numpy(float)
    F["qualifying_excluded"] = ex
    con.unregister("pp")
    return F[P_IDS + ["G01", "G02", "G03", "G04", "qualifying_excluded"]]


def edge_graph_features(con, pairs: np.ndarray, allowed: list[str]) -> pd.DataFrame:
    """G05 (common neighbours in the union graph of the allowed signals, eligible wallets only, the pair's own edges excluded from neighbour lists by construction)
    and G06 (1 if directly linked in an allowed signal, 2 if a common neighbour exists, 3 otherwise)."""
    n = len(pairs)
    if not allowed:
        return pd.DataFrame({"G05": np.nan, "G06": np.nan}, index=np.arange(n))
    con.register("pp", pd.DataFrame({"pid": np.arange(n), "ia": pairs[:, 0], "ib": pairs[:, 1]}))
    union = " union all ".join(f"select ia u, ib v from ee_{s} e join elig x on x.wid = e.ia join elig y on y.wid = e.ib" for s in allowed)
    con.execute(f"create or replace table adj as select distinct u, v from ({union}) union select distinct v, u from ({union})")
    cn = con.execute("select p.pid, count(distinct x.v) c from pp p join adj x on x.u = p.ia join adj y on y.u = p.ib and y.v = x.v where x.v <> p.ia and x.v <> p.ib group by p.pid").df().set_index("pid")["c"].reindex(np.arange(n)).fillna(0).to_numpy(float)
    direct = con.execute("select p.pid, 1 x from pp p join adj a on a.u = p.ia and a.v = p.ib").df().set_index("pid")["x"].reindex(np.arange(n)).fillna(0).to_numpy(float)
    con.unregister("pp")
    return pd.DataFrame({"G05": cn, "G06": np.where(direct > 0, 1.0, np.where(cn > 0, 2.0, 3.0))}, index=np.arange(n))
