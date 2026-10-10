"""Independent check of the RQ-a sensitivity read (E-030; scripts/rqa_sensitivity_read.py). Development (training) and validation (hold-out) pair tables of every variant.

  1. the population of every variant: in the development and validation pair tables of floor F every pair's less active wallet has at least F swap trades in the window (P02 is its log activity), and in the
     'template filter on' variants no wallet of any pair is flagged in data/derived/templates_<window>.parquet; in every variant no wallet is on the window's deny-list (wallet addresses of the pair tables);
  2. every logged sensitivity_cell test (latest per variant, cell, signal, subset) is recomputed with sklearn from the saved validation scores and the raw feature columns: positives, negatives, AUPRC and AUC of B2,
     the best of A0/S0/AS0 and its AUPRC (tolerance 1e-4);
  3. the primary variant reproduces the logged cells of results/model_val_read.md (the single-validation hold-out of E-028 step 2b): B2 AUPRC, best-baseline AUPRC and their difference (tolerance 2e-4);
  4. the logged verdicts equal the verdict rule applied to the logged cells (STABLE iff every lower bound is above 0 and every ratio to the primary is within [0.5, 2]).
Not covered: the pair features (scripts/verify_pair_features.py [--window val --floor F --template]) and the fitting (determinism by replay with --no-log).

    python scripts/verify_rqa_sensitivity.py
"""
import csv
import json
import sys

import duckdb
import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from wallet_linking import config
from wallet_linking.eval import explog

FAILS: list[str] = []
VARIANTS = ["5", "1", "3", "10", "1t", "3t", "5t", "10t"]


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def tag(v: str) -> str:
    return "" if v == "5" else f"_f{v}"


def main() -> None:
    D = config.REPO_ROOT / "data" / "derived"
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    # 1. populations
    bad_floor = bad_tpl = bad_deny = 0
    for v in VARIANTS:
        floor = int(v.rstrip("t"))
        for w, wsuf in (("dev", ""), ("val", "_val")):
            M = rd(f"verify_pf_pairs{tag(v)}{wsuf}.parquet")
            bad_floor += int((np.exp(M["P02"].to_numpy()) < floor - 1e-6).sum())
            wal = rd(f"verify_pf_wallets{tag(v)}{wsuf}.parquet")
            addr = dict(zip(wal["wid"], wal["wallet"]))
            used = {addr[x] for x in np.unique(np.r_[M["ia"].to_numpy(), M["ib"].to_numpy()])}
            deny = set(rd(f"denylist_{w}.parquet")["wallet"])
            bad_deny += len(used & deny)
            if v.endswith("t"):
                tpl = rd(f"templates_{w}.parquet")
                bad_tpl += len(used & set(tpl.loc[tpl["flagged"], "wallet"]))
    check(bad_floor == 0, f"every pair of every variant respects its activity floor in both windows ({bad_floor} pairs below)")
    check(bad_deny == 0, f"no wallet of any variant is on the window's deny-list ({bad_deny} wallets)")
    check(bad_tpl == 0, f"no wallet of a 'template filter on' variant is flagged by the template filter ({bad_tpl} wallets)")
    # 2. logged cells
    last, verdicts, primary_log = {}, {}, {}
    with open(explog.RQA_VAL_LOG_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            p, r = json.loads(row["params"]), json.loads(row["result"])
            if row["script"] == "rqa_sensitivity_read.py" and row["test"] == "sensitivity_cell":
                last[(p["variant"], p["cell"], p["eval"], p["subset"])] = r
            elif row["script"] == "rqa_sensitivity_read.py" and row["test"] == "verdict":
                verdicts[p["cell"]] = r
            elif row["script"] == "model_val_read.py" and row["test"] == "model_cell":
                primary_log[(p["cell"], p["eval"], p["subset"])] = r
    check(len(last) > 0, f"logged sensitivity_cell tests found: {len(last)}")
    S = rd("verify_sens_scores.parquet")
    nan_last = lambda x: np.where(np.isnan(x), -1e9, x)
    pairs = {v: rd(f"verify_pf_pairs{tag(v)}_val.parquet") for v in VARIANTS}
    for M in pairs.values():
        M["key"] = M["ia"].to_numpy(np.int64) * 4294967296 + M["ib"].to_numpy(np.int64)
    bad_n = bad_v = 0
    for (v, c, sg, subset), res in last.items():
        s = S[(S["variant"] == v) & (S["cell"] == c)].set_index("key")["b2"]
        M = pairs[v]
        E = M[(M["signal"] == sg) & M["key"].isin(s.index)]
        if subset == "restricted":
            E = E[(E["label"] == 0) | (E["qualifying_excluded"] > 0)]
        y, b = E["label"].to_numpy(), s.loc[E["key"]].to_numpy()
        base = {"A0": -E["P01"].to_numpy(), "S0": nan_last(-E["P05"].to_numpy()), "AS0": nan_last(-E["P09"].to_numpy())}
        ap = {k: average_precision_score(y, x) for k, x in base.items()}
        best = max(ap, key=ap.get)
        bad_n += int(y.sum()) != res["n_pos"] or int((y == 0).sum()) != res["n_neg"]
        bad_v += res["best_baseline"] != best
        for name, val in (("auprc_b2", average_precision_score(y, b)), ("auprc_best", ap[best]), ("auc_b2", roc_auc_score(y, b)), ("auc_best", roc_auc_score(y, base[best]))):
            bad_v += abs(val - res[name]) > 1e-4
    check(bad_n == 0 and bad_v == 0, f"{len(last)} logged sensitivity cells recomputed with sklearn ({bad_n} count and {bad_v} value mismatches)")
    # 3. primary reproduces E-028 step 2b
    bad_p = n_p = 0
    for (v, c, sg, subset), res in last.items():
        if v != "5" or subset == "wallet-disjoint":
            continue
        ref = primary_log.get((c, sg, subset))
        if ref is None:
            continue
        n_p += 1
        bad_p += abs(ref["auprc_b2"] - res["auprc_b2"]) > 2e-4 or abs(ref["auprc_best"] - res["auprc_best"]) > 2e-4 or abs(ref["d_auprc"] - res["d_auprc"]) > 3e-4
    check(n_p > 0 and bad_p == 0, f"the primary variant reproduces {n_p} logged cells of the validation hold-out (E-028 step 2b); {bad_p} differ")
    # 4. verdicts
    bad_ver = 0
    for cell, ver in verdicts.items():
        g = {v: last[(v, cell, cell.split(":")[1], "full")] for v in VARIANTS if (v, cell, cell.split(":")[1], "full") in last}
        prim = g["5"]["d_auprc"]
        ok = all(r["ci"][0] > 0 for r in g.values()) and all(0.5 <= r["d_auprc"] / prim <= 2.0 for r in g.values())
        bad_ver += ok != ver["stable"]
    check(len(verdicts) > 0 and bad_ver == 0, f"{len(verdicts)} logged verdicts equal the rule applied to the logged cells ({bad_ver} differ)")
    print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
