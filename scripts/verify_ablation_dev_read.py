"""Independent check of the B2 group ablation (E-029; scripts/ablation_dev_read.py). Development window only.

  1. every variant of a cell scores the same pairs and every scored pair sits in its fold (the folds are those of E-028: the `all` variant's scores equal the E-028 out-of-fold B2 scores exactly);
  2. every logged ablation fit is recomputed with sklearn from the saved scores and the raw features (AUC, AUPRC; tolerance 1e-4), full and restricted;
Not covered: which feature columns each variant used (only the saved scores are checked), and the fitting itself (determinism is checked by replaying with --no-log).

    python scripts/verify_ablation_dev_read.py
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
    M, A, O = rd("verify_pf_pairs.parquet"), rd("verify_ablation_oof.parquet"), rd("verify_model_oof.parquet")
    M["key"] = M["ia"].to_numpy(np.int64) * 4294967296 + M["ib"].to_numpy(np.int64)
    cells = sorted(A["cell"].unique())
    # 1. same pairs per variant; `all` equals E-028
    bad_pairs = bad_all = 0
    for c in cells:
        a = A[(A["cell"] == c) & (A["fold"] >= 0)]
        sets = {v: set(g["key"]) for v, g in a.groupby("variant")}
        ref = next(iter(sets.values()))
        bad_pairs += sum(s != ref for s in sets.values())
        o = O[(O["cell"] == c) & (O["fold"] >= 0)].set_index("key")["b2"]
        al = a[a["variant"] == "all"].set_index("key")["score"]
        bad_all += int(not np.allclose(al.sort_index().to_numpy(), o.loc[al.sort_index().index].to_numpy(), atol=1e-9))
    check(bad_pairs == 0, f"all variants of a cell score the same pairs ({bad_pairs} variants differ)")
    check(bad_all == 0, f"the `all` variant reproduces the E-028 out-of-fold scores in all {len(cells)} cells ({bad_all} differ)")
    # logged
    last = {}
    with open(explog.LOG_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["script"] == "ablation_dev_read.py" and row["test"] == "ablation_fit":
                p = json.loads(row["params"])
                last[(p["cell"], p["eval"], p["subset"], p["variant"])] = json.loads(row["result"])
    check(len(last) > 0, f"logged ablation fits found: {len(last)}")
    # 2. recompute logged fits
    nan_last = lambda x: np.where(np.isnan(x), -1e9, x)
    bad = 0
    for (c, sg, subset, v), res in last.items():
        s = A[(A["cell"] == c) & (A["variant"] == v)].set_index("key")["score"]
        E = M[(M["signal"] == sg) & M["key"].isin(s[A[(A["cell"] == c) & (A["variant"] == v)].set_index("key")["fold"] >= 0].index)]
        if subset == "restricted":
            E = E[(E["label"] == 0) | (E["qualifying_excluded"] > 0)]
        sc, yy = s.loc[E["key"]].to_numpy(), E["label"].to_numpy()
        bad += abs(average_precision_score(yy, sc) - res["auprc"]) > 1e-4 or abs(roc_auc_score(yy, sc) - res["auc"]) > 1e-4
    check(bad == 0, f"{len(last)} logged ablation fits recomputed with sklearn from the saved scores ({bad} mismatches)")
    print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
