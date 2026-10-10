"""Pair sets for the RQ-a baseline reads (B0 and the activity-only / size-only baselines; EVAL_SPEC sections 4, 6.1, 6.2). DEVELOPMENT WINDOW BY DEFAULT; never the locked test.

One object builds, for a window, the wallet-token table (ranks among non-creator buyers, ties broken by wallet address), the wallet profiles (activity = swap trades; size = median
ln SOL spent per bought token), the point-in-time edges of the four signals, and for each variant (activity floor, template filter) the eligible wallets, the positive pairs per signal
(random cap, seeded) and the pool of hard co-trader negatives (same token, same 30-second bucket at two offsets, unlinked by every signal), then samples negatives at a ratio,
stratified by the activity decile of the less active wallet. The seeds keep the historical prefixes "b0pos" and "b0neg" so that every read that uses this module sees the
IDENTICAL pair sets (b0_dev_read.py and baselines_dev_read.py). Not committed: data; the pair arrays are wallet-id indices of this window only.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.stats import rankdata
from sklearn.metrics import average_precision_score

from wallet_linking import config
from wallet_linking.eval import matching, splits
from wallet_linking.signals import edges

SIGNALS = ["funder", "transfer", "bundle", "swap"]    # swap is the labelled case (D24)
CAP_POS, SEED = 10_000, 20261009
TEST_PREP_TOKEN = "RQA-TEST-PREPARATION-LABELS-AND-COUNTS-ONLY"   # opens the locked-test window for the preparation of E-033 only; the guarded run has its own go string


def auc_rank(pos: np.ndarray, neg: np.ndarray) -> float:
    r = rankdata(np.r_[pos, neg])
    return float((r[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def metrics(pos: np.ndarray, neg: np.ndarray) -> dict:
    y = np.r_[np.ones(len(pos)), np.zeros(len(neg))]
    sc = np.r_[pos, neg]
    thr = np.quantile(neg, 0.99)
    return {"auc": auc_rank(pos, neg), "auprc": float(average_precision_score(y, sc)), "recall_at_1pct_fpr": float((pos > thr).mean()), "n_pos": len(pos), "n_neg": len(neg)}


def components(pairs: np.ndarray) -> np.ndarray:
    g = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(int(pairs.max()) + 1,) * 2)
    return connected_components(g, directed=False)[1][pairs[:, 0]]


def boot_auc(pos: np.ndarray, neg: np.ndarray, comp: np.ndarray, seed: int, reps: int = 200) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    groups = pd.Series(np.arange(len(pos))).groupby(comp).apply(np.asarray).tolist()
    vals = []
    for _ in range(reps):
        pick = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        vals.append(auc_rank(pos[pick], neg[rng.integers(0, len(neg), len(neg))]))
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def boot_auc_diff(pos_a: np.ndarray, neg_a: np.ndarray, pos_b: np.ndarray, neg_b: np.ndarray, comp: np.ndarray, seed: int, reps: int = 200) -> tuple[float, float]:
    """Paired bootstrap of AUC(a) - AUC(b) on the SAME pairs: positive clusters resampled together, negatives resampled together."""
    rng = np.random.default_rng(seed)
    groups = pd.Series(np.arange(len(pos_a))).groupby(comp).apply(np.asarray).tolist()
    vals = []
    for _ in range(reps):
        pick = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        ni = rng.integers(0, len(neg_a), len(neg_a))
        vals.append(auc_rank(pos_a[pick], neg_a[ni]) - auc_rank(pos_b[pick], neg_b[ni]))
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def b0_z(s, c, e, v, s_min):
    z = np.full(len(s), -1e9)
    ok = (s >= s_min) & (v > 0)
    z[ok] = np.round((c[ok] - e[ok]) / np.sqrt(v[ok]), 9)   # sums are aggregated in a thread-dependent order: scores equal to 1e-9 are ties
    return z, ok


@dataclass
class Variant:
    tag: str
    n_el: int
    act: np.ndarray       # activity (swap trades) by wallet id; 0 for ineligible
    size: np.ndarray      # median ln SOL spent per bought token by wallet id; nan if none
    cuts: np.ndarray      # activity decile cut points over the eligible wallets
    pool: np.ndarray      # hard co-trader negative pairs (sorted)
    pos: dict             # signal -> (pairs, number available before the cap)


class PairSets:
    def __init__(self, window: str = "dev", log=print, test_token: str = ""):
        if window == "test" and test_token != TEST_PREP_TOKEN:
            raise ValueError("pair sets are built for development and validation only here; the locked test needs its own protocol (docs/RQA_LOCKED_TEST_PROTOCOL.md): only scripts/rqa_test_prep.py (labels and counts) passes the preparation token")
        self.window, self.log = window, log
        D = config.REPO_ROOT / "data" / "derived"
        raw = config.raw_dir()
        a, b = splits.bounds(window)
        ba = splits.as_builder_args(window)
        con = self.con = duckdb.connect()
        con.execute(f"set memory_limit='10GB'; set temp_directory='{(config.REPO_ROOT / 'data' / 'tmp').as_posix()}'; set threads=4; set preserve_insertion_order=false")
        pnl = (D / "wallet_token_pnl_pre.parquet").as_posix()
        deny = {r[0] for r in con.execute(f"select wallet from read_parquet('{(D / f'denylist_{window}.parquet').as_posix()}')").fetchall()}
        tpl = {r[0] for r in con.execute(f"select wallet from read_parquet('{(D / f'templates_{window}.parquet').as_posix()}') where flagged").fetchall()}
        con.register("deny_df", pd.DataFrame({"wallet": sorted(deny)}))
        con.register("tpl_df", pd.DataFrame({"wallet": sorted(tpl)}))
        con.execute(f"""create table wt0 as select p.wallet, p.mint, p.first_buy_ts ts, p.first_buy_key fk, p.n_swaps ns, p.sol_spent ss, p.last_sell_ts ls from read_parquet('{pnl}') p
                        where p.first_buy_key is not null and p.n_swaps > 0 and not p.is_dev and p.first_buy_ts >= {a} and p.first_buy_ts < {b}""")
        con.execute("create table wd as select wallet, row_number() over (order by wallet) wid from (select distinct wallet from wt0)")
        con.execute("""create table wt as select d.wid, w.mint, w.ts, w.ns, row_number() over (partition by w.mint order by w.fk, d.wid) er, count(*) over (partition by w.mint) n
                       from wt0 w join wd d using (wallet)""")
        con.execute("create table act as select wid, sum(ns) act, count(*) tokens from wt group by wid")
        con.execute("create table sz as select d.wid, median(ln(w.ss)) size from wt0 w join wd d using (wallet) where w.ss > 0 group by d.wid")
        self.max_wid = int(con.execute("select max(wid) from wd").fetchone()[0])
        log(f"{con.execute('select count(*) from wt').fetchone()[0]:,} wallet-token rows, {con.execute('select count(*) from wd').fetchone()[0]:,} wallets in the {window} window")
        sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
        from validate_data import load_pickle
        pre = (config.parquet_dir() / "pre_migration_tx").as_posix() + "/*.parquet"
        b2s = load_pickle(raw / "bundle" / "bundle2sig_filtered.pkl")
        b2s_df = pd.DataFrame([(str(bb), sg) for bb, sigs in b2s.items() for sg in sigs], columns=["bundle", "sig"])
        ex = [x.strip() for x in (raw / "bundle" / "exchange_account.txt").read_text().splitlines() if x.strip()]
        edges.build_window_edges(con, pre, b2s_df, ex, (raw / "bundle" / "first_sig_signer.jsonl").as_posix(), ba["after_ts"], ba["until_ts"], 20, 100)
        for s in SIGNALS:
            con.execute(f"""create table ee_{s} as select least(x.wid, y.wid) ia, greatest(x.wid, y.wid) ib from e_{s} t join wal wx on wx.id = t.a join wal wy on wy.id = t.b
                            join wd x on x.wallet = wx.wallet join wd y on y.wallet = wy.wallet""")
            log(f"{s}: {con.execute(f'select count(*) from ee_{s}').fetchone()[0]:,} window edges with both wallets seen in the window's token rows")
        con.execute("create table anyk as " + " union ".join(f"select ia * 4294967296 + ib k from ee_{s}" for s in SIGNALS))

    def variant(self, floor: int, template: bool, offsets: tuple = (0, 15)) -> Variant:
        """Pair sets of a population variant. `offsets` are the 30-second bucket offsets of the negative pool (default (0, 15), the primary design; other values only for the calibration check E-031,
        which changes the tag, hence the seeds of the negatives)."""
        con = self.con
        tag = f"f{floor}{'t' if template else ''}" + ("" if tuple(offsets) == (0, 15) else "o" + "_".join(str(o) for o in offsets))
        excl = "select wallet from deny_df" + (" union select wallet from tpl_df" if template else "")
        con.execute(f"""create or replace table elig as select a.wid, a.act from act a join wd d using (wid) where a.act >= {floor} and d.wallet not in ({excl})""")
        n_el = con.execute("select count(*) from elig").fetchone()[0]
        el = con.execute("select wid, act from elig").fetchnumpy()
        act = np.zeros(self.max_wid + 1)
        act[el["wid"]] = el["act"]
        szr = con.execute("select wid, size from sz").fetchnumpy()
        size = np.full(self.max_wid + 1, np.nan)
        size[szr["wid"]] = szr["size"]
        cuts = np.quantile(el["act"], np.linspace(0.1, 0.9, 9))
        con.execute("create or replace table nrows as select wt.wid, wt.mint, wt.ts from wt join elig using (wid)")
        parts = []
        for off in offsets:
            parts.append(f"""select min(wid) ia, max(wid) ib from (select wid, mint, (ts + {off}) // 30 bkt,
                              ((row_number() over (partition by mint, (ts + {off}) // 30 order by hash(wid, mint, {SEED + off})) - 1) // 2) pg from nrows)
                             group by mint, bkt, pg having count(*) = 2""")
        con.execute(f"create or replace table npool as select distinct ia, ib from ({' union all '.join(parts)}) where ia * 4294967296 + ib not in (select k from anyk)")
        pool = con.execute("select ia, ib from npool").fetchnumpy()
        pool = np.c_[pool["ia"], pool["ib"]]
        pool = pool[np.lexsort((pool[:, 1], pool[:, 0]))]   # fixed order: the SQL result order is not deterministic
        pos = {}
        for s in SIGNALS:
            p = con.execute(f"select e.ia, e.ib from ee_{s} e join elig x on x.wid = e.ia join elig y on y.wid = e.ib").fetchnumpy()
            p = np.c_[p["ia"], p["ib"]]
            p = p[np.lexsort((p[:, 1], p[:, 0]))]
            n_all = len(p)
            if len(p) > CAP_POS:
                p = p[np.random.default_rng(matching.cell_seed("b0pos", tag, s)).choice(len(p), CAP_POS, replace=False)]
            pos[s] = (p, n_all)
        return Variant(tag, n_el, act, size, cuts, pool, pos)

    @staticmethod
    def decile(pairs: np.ndarray, act: np.ndarray, cuts: np.ndarray) -> np.ndarray:
        return np.digitize(np.minimum(act[pairs[:, 0]], act[pairs[:, 1]]), cuts)

    def sample_negatives(self, v: Variant, signal: str, ratio: int) -> tuple[np.ndarray, int]:
        pos_pairs = v.pos[signal][0]
        dp, dn = self.decile(pos_pairs, v.act, v.cuts), self.decile(v.pool, v.act, v.cuts)
        rng = np.random.default_rng(matching.cell_seed("b0neg", v.tag, signal, ratio))
        out, short = [], 0
        for d in range(10):
            need = ratio * int((dp == d).sum())
            idx = np.nonzero(dn == d)[0]
            if need == 0:
                continue
            if len(idx) < need:
                short += need - len(idx)
                take = idx
            else:
                take = rng.choice(idx, need, replace=False)
            out.append(v.pool[take])
        return np.vstack(out), short

    def stats(self, pairs: np.ndarray, K: int):
        con = self.con
        con.register("pp", pd.DataFrame({"pid": np.arange(len(pairs)), "ia": pairs[:, 0], "ib": pairs[:, 1]}))
        r = con.execute(f"""select p.pid, count(*) s, sum((a.er <= {K} and b.er <= {K})::int) c,
                              sum(case when a.n <= {K} then 1.0 else {K} * ({K} - 1.0) / (a.n * (a.n - 1.0)) end) e,
                              sum(case when a.n <= {K} then 0.0 else ({K} * ({K} - 1.0) / (a.n * (a.n - 1.0))) * (1 - {K} * ({K} - 1.0) / (a.n * (a.n - 1.0))) end) v
                            from pp p join wt a on a.wid = p.ia join wt b on b.mint = a.mint and b.wid = p.ib group by p.pid""").fetchnumpy()
        con.unregister("pp")
        s = np.zeros(len(pairs)); c = np.zeros(len(pairs)); e = np.zeros(len(pairs)); v = np.zeros(len(pairs))
        s[r["pid"]], c[r["pid"]], e[r["pid"]], v[r["pid"]] = r["s"], r["c"], r["e"], r["v"]
        return s, c, e, v
