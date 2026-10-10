"""Independent check of the B1 and B2 validation hold-out (E-028 step 2b; scripts/model_val_read.py). Validation window.

From the saved validation scores (data/derived/verify_model_val_scores.parquet), the saved development grid and the pair tables, with sklearn's metric functions:
  1. the three configurations scored per cell are the dev-rank 1 to 3 configurations of data/derived/verify_model_grid.json, and the CHOSEN one has the highest validation AUPRC of the three
     (recomputed from the saved per-configuration scores over all validation pairs of the cell); the reported `b2` column is that configuration's column;
  2. every logged model_cell test (latest per cell, signal, subset) is recomputed: positives, negatives, B2 AUPRC and AUC, the best of A0/S0/AS0 and its AUPRC, in the full, restricted and
     wallet-disjoint subsets; the wallet-disjoint subset is rebuilt here from the development pairs and the wallet addresses of both windows (neither wallet among the cell's development training wallets);
  3. the logged validation window is 'val' in every row of the validation log and the locked-test window never appears.
Not covered: the fitting (determinism is checked by replaying with --no-log), and the validation feature values (scripts/verify_pair_features.py --window val).

    python scripts/verify_model_val_read.py
"""
import csv
import json
import sys

import duckdb
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from wallet_linking import config
from wallet_linking.eval import explog, heldout

FAILS: list[str] = []


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def main() -> None:
    D = config.REPO_ROOT / "data" / "derived"
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    Md, Mv, S3 = rd("verify_pf_pairs.parquet"), rd("verify_pf_pairs_val.parquet"), rd("verify_model_val_scores.parquet")
    wd, wv = rd("verify_pf_wallets.parquet"), rd("verify_pf_wallets_val.parquet")
    addr_d, addr_v = dict(zip(wd["wid"], wd["wallet"])), dict(zip(wv["wid"], wv["wallet"]))
    for M in (Md, Mv):
        M["key"] = M["ia"].to_numpy(np.int64) * 4294967296 + M["ib"].to_numpy(np.int64)
    G = pd.DataFrame(json.loads((D / "verify_model_grid.json").read_text()))
    chosen = {c["cell"]: c for c in json.loads((D / "verify_model_val_choice.json").read_text())}
    cells = {c["name"]: c for c in heldout.cells()}
    # 1. choice
    bad_grid = bad_pick = bad_col = 0
    lab = Mv.drop_duplicates("key").set_index("key")["label"]
    for name, ch in chosen.items():
        top = G[(G["cell"] == name) & (G["rank"] <= 3)].sort_values("rank")
        bad_grid += [int(x) for x in top["grid"]] != ch["grids"]
        s = S3[S3["cell"] == name].set_index("key")
        y = lab.loc[s.index].to_numpy()
        aps = [average_precision_score(y, s[f"b2_g{i}"].to_numpy()) for i in (1, 2, 3)]
        pick = int(np.argmax(aps))
        bad_pick += ch["chosen_grid"] != ch["grids"][pick]
        bad_col += not np.allclose(s["b2"].to_numpy(), s[f"b2_g{pick + 1}"].to_numpy())
    check(bad_grid == 0, f"the three configurations of every cell are the development rank 1 to 3 ({bad_grid} cells differ)")
    check(bad_pick == 0 and bad_col == 0, f"the chosen configuration is the best of the three by validation AUPRC and `b2` is its column ({bad_pick} wrong picks, {bad_col} wrong columns) in {len(chosen)} cells")
    # 2. logged cells
    last = {}
    rows_all = []
    with open(explog.RQA_VAL_LOG_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows_all.append(row)
            if row["script"] == "model_val_read.py" and row["test"] == "model_cell":
                p = json.loads(row["params"])
                last[(p["cell"], p["eval"], p["subset"])] = json.loads(row["result"])
    check(len(last) > 0, f"logged validation model_cell tests found: {len(last)}")
    nan_last = lambda x: np.where(np.isnan(x), -1e9, x)
    train_w = {}
    for name in chosen:
        dd = Md[Md["signal"].isin(cells[name]["train"])].drop_duplicates("key")
        train_w[name] = {addr_d[w] for w in np.unique(dd[["ia", "ib"]].to_numpy().ravel())}
    bad_n = bad_v = 0
    for (c, sg, subset), res in last.items():
        s = S3[S3["cell"] == c].set_index("key")["b2"]
        E = Mv[(Mv["signal"] == sg)]
        E = E[E["key"].isin(s.index)]
        if subset == "restricted":
            E = E[(E["label"] == 0) | (E["qualifying_excluded"] > 0)]
        elif subset == "wallet-disjoint":
            E = E[[(addr_v[a] not in train_w[c]) and (addr_v[b] not in train_w[c]) for a, b in zip(E["ia"], E["ib"])]]
        y = E["label"].to_numpy()
        b2s = s.loc[E["key"]].to_numpy()
        base = {"A0": -E["P01"].to_numpy(), "S0": nan_last(-E["P05"].to_numpy()), "AS0": nan_last(-E["P09"].to_numpy())}
        ap = {k: average_precision_score(y, v) for k, v in base.items()}
        best = max(ap, key=ap.get)
        bad_n += int(y.sum()) != res["n_pos"] or int((y == 0).sum()) != res["n_neg"]
        bad_v += res["best_baseline"] != best
        for name, val in (("auprc_b2", average_precision_score(y, b2s)), ("auprc_best", ap[best]), ("auc_b2", roc_auc_score(y, b2s)), ("auc_best", roc_auc_score(y, base[best]))):
            bad_v += abs(val - res[name]) > 1e-4
    check(bad_n == 0 and bad_v == 0, f"{len(last)} logged validation cells recomputed with sklearn (full, restricted, wallet-disjoint rebuilt from addresses) ({bad_n} count and {bad_v} value mismatches)")
    # 3. windows
    wins = {r["window"] for r in rows_all}
    check(wins <= {"val"} and len(rows_all) > 0, f"the validation log holds only validation rows ({sorted(wins)})")
    print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
