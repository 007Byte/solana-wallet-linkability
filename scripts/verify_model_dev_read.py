"""Independent check of the B1 and B2 development read (E-028 step 1; scripts/model_dev_read.py; pattern of scripts/verify_baselines_dev_read.py). Development window only.

From the saved out-of-fold scores (data/derived/verify_model_oof.parquet) and the saved pair features, using sklearn's metric functions instead of eval/pairsets.py, it checks:
  1. the folds: in every cell the wallets of the test pairs of different folds are disjoint, and the wallets of positive pairs that share a wallet are in one fold (wallet-disjoint, Amendment 2a);
     every scored pair has both wallets in the same fold and no pair is scored twice;
  2. the leakage matrix: the feature columns each cell used equal an independently written matrix (spec 5), and no cell that holds out a label signal uses that signal's edge indicator;
  3. the logged numbers: for every logged model_cell test (latest run per cell, signal, subset) the positives, AUPRC of B2, the best of A0/S0/AS0, and the AUC are recomputed
     from the raw feature columns and the saved scores (tolerance 1e-4), including the restricted subset (negatives plus positives with a qualifying token excluded);
  4. the grid log: the best grid configuration per cell is the argmax of the logged mean fold AUPRC.
Not covered: the fitting itself (determinism is checked by replaying the script with --no-log); the feature values (scripts/verify_pair_features.py).

    python scripts/verify_model_dev_read.py
"""
import csv
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

sys.path.insert(0, str(Path(__file__).parent))
from verify_pair_features import expected_features  # noqa: E402

from wallet_linking import config  # noqa: E402
from wallet_linking.eval import explog, heldout  # noqa: E402

FAILS: list[str] = []
SIGNALS = ["funder", "transfer", "bundle", "swap"]


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def main() -> None:
    D = config.REPO_ROOT / "data" / "derived"
    con = duckdb.connect()
    M = con.execute(f"select * from read_parquet('{(D / 'verify_pf_pairs.parquet').as_posix()}')").df()
    O = con.execute(f"select * from read_parquet('{(D / 'verify_model_oof.parquet').as_posix()}')").df()
    M["key"] = M["ia"].astype(np.int64) * 4294967296 + M["ib"].astype(np.int64)
    ab = M.drop_duplicates("key").set_index("key")[["ia", "ib"]]
    O = O[O["fold"] >= 0].copy()
    cells = sorted(O["cell"].unique())
    # 1. folds
    bad_dup = bad_overlap = bad_pos = bad_split = 0
    for c in cells:
        o = O[O["cell"] == c]
        bad_dup += int(o["key"].duplicated().sum())
        w = ab.loc[o["key"]]
        o = o.assign(ia=w["ia"].to_numpy(), ib=w["ib"].to_numpy())
        wf = {}
        for k, g in o.groupby("fold"):
            wf[k] = set(g["ia"]) | set(g["ib"])
            bad_split += int(((g["ia"].isin(wf[k])) & (g["ib"].isin(wf[k]))).sum() != len(g))
        ks = sorted(wf)
        bad_overlap += sum(len(wf[a] & wf[b]) for i, a in enumerate(ks) for b in ks[i + 1:])
        pos = M[(M["signal"].isin(next(x["train"] for x in heldout.cells() if x["name"] == c))) & (M["label"] == 1)]
        fold_of = {}
        for k in ks:
            for wlt in wf[k]:
                fold_of[wlt] = k
        # positive pairs whose both wallets were scored: wallets joined by a positive pair never sit in different folds
        for ia, ib in zip(pos["ia"], pos["ib"]):
            if ia in fold_of and ib in fold_of and fold_of[ia] != fold_of[ib]:
                bad_pos += 1
    check(bad_dup == 0, f"no pair is scored twice in any cell ({bad_dup} duplicates)")
    check(bad_split == 0, f"every scored pair has both wallets in its test fold ({bad_split} folds violate)")
    check(bad_overlap == 0, f"the wallets of different test folds are disjoint in all {len(cells)} cells ({bad_overlap} shared wallets)")
    check(bad_pos == 0, f"positive pairs never link wallets of different folds ({bad_pos} do)")
    # 2. leakage matrix
    gmap = {"funder": "G01", "transfer": "G02", "bundle": "G03", "swap": "G04"}
    bad_fs = 0
    for cell in heldout.cells():
        if cell["config"] in ("A", "C"):
            lab = cell["train"][0]
            exp = expected_features(cell["config"], lab)
            if cell["config"] == "A":
                bad_fs += gmap[lab] in cell["fs"]
        else:
            exp = expected_features(cell["config"], "x")
        bad_fs += set(cell["fs"]) != exp
        bad_fs += cell["config"] == "C" and any(f.startswith("G") for f in cell["fs"])
        if cell["config"] == "B_tier1":
            bad_fs += any(gmap[s] in cell["fs"] for s in ("funder", "transfer", "swap"))
    check(bad_fs == 0, f"the feature sets of all {len(heldout.cells())} cells equal the independently written leakage matrix and hold out the label edges ({bad_fs} violations)")
    # 3. logged numbers
    last = {}
    with open(explog.LOG_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["script"] == "model_dev_read.py" and row["test"] == "model_cell":
                p = json.loads(row["params"])
                last[(p["cell"], p["eval"], p["subset"])] = json.loads(row["result"])
    check(len(last) > 0, f"logged model_cell tests found: {len(last)}")
    nan_last = lambda x: np.where(np.isnan(x), -1e9, x)
    bad_n = bad_v = 0
    for (c, sg, subset), res in last.items():
        o = O[O["cell"] == c].set_index("key")
        E = M[(M["signal"] == sg) & M["key"].isin(o.index)].copy()
        if subset == "restricted":
            E = E[(E["label"] == 0) | (E["qualifying_excluded"] > 0)]
        y = E["label"].to_numpy()
        b2 = o.loc[E["key"], "b2"].to_numpy()
        base = {"A0": -E["P01"].to_numpy(), "S0": nan_last(-E["P05"].to_numpy()), "AS0": nan_last(-E["P09"].to_numpy())}
        ap = {k: average_precision_score(y, v) for k, v in base.items()}
        best = max(ap, key=ap.get)
        bad_n += int(y.sum()) != res["n_pos"]
        bad_v += res["best_baseline"] != best
        for name, val in (("auprc_b2", average_precision_score(y, b2)), ("auprc_best", ap[best]), ("auc_b2", roc_auc_score(y, b2)), ("auc_best", roc_auc_score(y, base[best]))):
            bad_v += abs(val - res[name]) > 1e-4
        bad_v += abs((res["auprc_b2"] - res["auprc_best"]) - res["d_auprc"]) > 2e-4
    check(bad_n == 0 and bad_v == 0, f"{len(last)} logged cells recomputed with sklearn from the raw features and saved scores ({bad_n} count and {bad_v} value mismatches)")
    # 4. grid
    G = pd.DataFrame(json.loads((D / "verify_model_grid.json").read_text()))
    log_rows = {}
    with open(explog.LOG_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["script"] == "model_dev_read.py" and row["test"] == "grid_cv":
                p = json.loads(row["params"])
                log_rows[(p["cell"], p["grid"])] = json.loads(row["result"])["mean_fold_auprc"]
    bad_g = sum(abs(log_rows.get((r.cell, r.grid), -9) - r.mean_fold_auprc) > 1e-4 for r in G.itertuples())
    bad_rank = sum(int(g.loc[g["mean_fold_auprc"].idxmax(), "rank"]) != 1 for _, g in G.groupby("cell"))
    check(bad_g == 0 and bad_rank == 0, f"the grid log matches the saved grid for {G['cell'].nunique()} cells and the best configuration is rank 1 ({bad_g} value and {bad_rank} rank mismatches)")
    print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
