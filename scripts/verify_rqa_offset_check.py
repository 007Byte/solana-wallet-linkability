"""Independent check of the bucket-offset calibration (E-031; scripts/rqa_offset_check.py). Validation window.

  1. every logged offset_cell test is recomputed from the saved scores with sklearn and scipy: AUC, AUPRC, the Kolmogorov-Smirnov distance to the primary negatives, the median and 99th percentile of the negative
     scores, and the offset-free flag by the rule written before the run (|AUC difference| <= 0.02 or the logged interval includes 0, and KS <= 0.05); the logged verdict equals the rule applied to the cells;
  2. the negatives are what they claim to be: wallet ids are rebuilt from the PnL rows (distinct wallets of the window, sorted, numbered from 1) without the producing code, and for a sample of the negatives of
     every cell and offset set both wallets first bought a common token inside one 30-second bucket at one of the set's offsets, the pair is in no edge of any signal, both wallets have at least 5 swap trades
     and neither is on the deny-list;
  3. the positives are the primary validation positives of the signal (key sets equal), and the 'primary (0 and 15)' negatives are exactly the negatives of the saved primary validation pair table.
Not covered: the features and the model fit (their own verifiers; replay with --no-log for determinism).

    python scripts/verify_rqa_offset_check.py
"""
import csv
import json
import sys

import duckdb
import numpy as np
from scipy.stats import ks_2samp
from sklearn.metrics import average_precision_score, roc_auc_score

from wallet_linking import config
from wallet_linking.eval import explog, splits

FAILS: list[str] = []
OFFS = {"primary (0 and 15)": (0, 15), "0 only": (0,), "15 only": (15,), "7 (unseen)": (7,), "22 (unseen)": (22,)}
CELLS = [("C:funder", "funder"), ("C:transfer", "transfer"), ("C:bundle", "bundle"), ("C:swap", "swap")]
SAMPLE = 400


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def main() -> None:
    D = config.REPO_ROOT / "data" / "derived"
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    O = rd("verify_offset_scores.parquet")
    last, verdict = {}, None
    with open(explog.RQA_VAL_LOG_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["script"] == "rqa_offset_check.py" and row["test"] == "offset_cell":
                p = json.loads(row["params"])
                last[(p["cell"], p["set"])] = json.loads(row["result"])
            elif row["script"] == "rqa_offset_check.py" and row["test"] == "verdict":
                verdict = json.loads(row["result"])
    check(len(last) == len(CELLS) * len(OFFS), f"logged offset_cell tests found: {len(last)} of {len(CELLS) * len(OFFS)}")
    # 1. recompute
    bad = 0
    free_all = True
    for cname, _ in CELLS:
        o = O[O["cell"] == cname]
        pos = o[o["set"] == "positives"]["score"].to_numpy()
        base = o[o["set"] == "primary (0 and 15)"]["score"].to_numpy()
        for name in OFFS:
            ng = o[o["set"] == name]["score"].to_numpy()
            res = last[(cname, name)]
            y = np.r_[np.ones(len(pos)), np.zeros(len(ng))]
            s = np.r_[pos, ng]
            ks = 0.0 if name.startswith("primary") else float(ks_2samp(ng, base).statistic)
            d = 0.0 if name.startswith("primary") else roc_auc_score(y, s) - roc_auc_score(np.r_[np.ones(len(pos)), np.zeros(len(base))], np.r_[pos, base])
            bad += abs(roc_auc_score(y, s) - res["auc"]) > 1e-4 or abs(average_precision_score(y, s) - res["auprc"]) > 1e-4 or abs(ks - res["ks"]) > 1e-4 or abs(d - res["d_auc"]) > 1e-4
            bad += abs(np.median(ng) - res["median_neg_score"]) > 1e-3 or abs(np.quantile(ng, 0.99) - res["q99_neg_score"]) > 1e-3
            free = name.startswith("primary") or ((abs(d) <= 0.02 or res["lo"] <= 0 <= res["hi"]) and ks <= 0.05)
            bad += free != res["offset_free"]
            free_all &= free
    check(bad == 0, f"AUC, AUPRC, KS, differences, quantiles and the offset-free flag recomputed for {len(last)} logged cells ({bad} mismatches)")
    check(verdict is not None and verdict["all_offset_free"] == free_all, f"the logged verdict equals the rule applied to the cells (all offset-free: {free_all})")
    # 2. negatives are co-trader pairs at their offsets, unlinked, eligible
    a, b = splits.bounds("val")
    pnl = (D / "wallet_token_pnl_pre.parquet").as_posix()
    con.execute(f"""create table r as select wallet, mint, first_buy_ts ts, n_swaps ns from read_parquet('{pnl}')
                    where first_buy_key is not null and n_swaps > 0 and not is_dev and first_buy_ts >= {a} and first_buy_ts < {b}""")
    con.execute("create table wd as select wallet, row_number() over (order by wallet) wid from (select distinct wallet from r)")
    con.execute("create table act as select wallet, sum(ns) a from r group by wallet")
    deny = {x[0] for x in con.execute(f"select wallet from read_parquet('{(D / 'denylist_val.parquet').as_posix()}')").fetchall()}
    edges = rd("verify_pf_edges_val.parquet")
    ek = set((edges["ia"].to_numpy(np.int64) * 4294967296 + edges["ib"].to_numpy(np.int64)).tolist())
    rng = np.random.default_rng(11)
    bad_co = bad_edge = bad_elig = 0
    n_checked = 0
    for cname, sg in CELLS:
        for name, offs in OFFS.items():
            o = O[(O["cell"] == cname) & (O["set"] == name)]
            pick = o.iloc[rng.choice(len(o), min(SAMPLE, len(o)), replace=False)]
            con.register("pk", pick[["ia", "ib"]].rename(columns={"ia": "w1", "ib": "w2"}))
            cond = " or ".join(f"((a.ts + {x}) // 30 = (b.ts + {x}) // 30)" for x in offs)
            r = con.execute(f"""select count(*) from pk p join wd x on x.wid = p.w1 join wd y on y.wid = p.w2
                                where exists (select 1 from r a join r b on a.mint = b.mint where a.wallet = x.wallet and b.wallet = y.wallet and ({cond}))""").fetchone()[0]
            bad_co += len(pick) - r
            keys = pick["ia"].to_numpy(np.int64) * 4294967296 + pick["ib"].to_numpy(np.int64)
            bad_edge += sum(int(k) in ek for k in keys)
            e = con.execute("select count(*) from pk p join wd x on x.wid = p.w1 join wd y on y.wid = p.w2 join act ax on ax.wallet = x.wallet join act ay on ay.wallet = y.wallet where ax.a >= 5 and ay.a >= 5").fetchone()[0]
            bad_elig += len(pick) - e
            w = con.execute("select x.wallet, y.wallet from pk p join wd x on x.wid = p.w1 join wd y on y.wid = p.w2").fetchall()
            bad_elig += sum((u in deny) or (v in deny) for u, v in w)
            n_checked += len(pick)
    check(bad_co == 0, f"{n_checked:,} sampled negatives (all cells and offset sets): both wallets first bought a common token in one 30-second bucket at an offset of the set ({bad_co} do not)")
    check(bad_edge == 0, f"none of the sampled negatives is in an edge of any signal ({bad_edge} are)")
    check(bad_elig == 0, f"all sampled negatives have both wallets with at least 5 swap trades and off the deny-list ({bad_elig} violations)")
    # 3. positives and primary negatives equal the saved primary validation table
    Mv = rd("verify_pf_pairs_val.parquet")
    kf = lambda df: set((df["ia"].to_numpy(np.int64) * 4294967296 + df["ib"].to_numpy(np.int64)).tolist())
    bad_set = 0
    for cname, sg in CELLS:
        o = O[O["cell"] == cname]
        bad_set += kf(o[o["set"] == "positives"]) != kf(Mv[(Mv["signal"] == sg) & (Mv["label"] == 1)])
        bad_set += kf(o[o["set"] == "primary (0 and 15)"]) != kf(Mv[(Mv["signal"] == sg) & (Mv["label"] == 0)])
    check(bad_set == 0, f"the positives and the 'primary (0 and 15)' negatives equal the saved primary validation pairs in all cells ({bad_set} differ)")
    # 4. the model is the validation hold-out model: its scores of the primary pairs equal the saved scores of E-028 step 2b
    S3 = rd("verify_model_val_scores.parquet")
    bad_s = n_s = 0
    for cname, sg in CELLS:
        sv = S3[S3["cell"] == cname].set_index("key")["b2"]
        o = O[(O["cell"] == cname) & O["set"].isin(["positives", "primary (0 and 15)"])]
        k = o["ia"].to_numpy(np.int64) * 4294967296 + o["ib"].to_numpy(np.int64)
        have = np.isin(k, sv.index.to_numpy())
        n_s += int(have.sum())
        bad_s += int((np.abs(sv.loc[k[have]].to_numpy() - o["score"].to_numpy()[have]) > 1e-6).sum())
    check(n_s > 0 and bad_s == 0, f"the scores of {n_s:,} primary pairs equal the saved validation hold-out scores of E-028 step 2b ({bad_s} differ)")
    print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
