"""B2 group ablation on the development window (experiment E-029; spec docs/PAIR_FEATURES_SPEC.md section 8.1). EXPLORATORY (no p-values). Follows scripts/model_dev_read.py.

For each of the ten cells of E-028 (same pair sets, same wallet-disjoint folds, same best hyperparameters as E-028), B2 is refitted out of fold with (a) every feature group of the cell but one (leave one group out) and
(b) one group alone, for the groups present in the cell: ACT, SIZE, STYLE, OVERLAP, TIMING, LEADLAG, SLOT, EARLY, TOD and EDGE (the G features). The question this answers first: does the OVERLAP group
(P13 to P16), listed as clean by the leakage matrix, carry the swap and bundle gains (a shared swap row or bundle makes shared tokens near-certain)? Reported: out-of-fold AUC and AUPRC per evaluated signal,
in the full and the restricted evaluation, next to the full model and the best of A0/S0/AS0 on the same pairs. Every fit is logged. Checked by scripts/verify_ablation_dev_read.py.

    python scripts/ablation_dev_read.py [--no-log] [--out FILE] [--cells C:swap,C:bundle]
"""
import argparse
import json
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from wallet_linking import config
from wallet_linking.baselines import b2
from wallet_linking.eval import explog, heldout, matching
from wallet_linking.eval import pairfeatures as pf

T0 = time.time()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "results" / "ablation_dev_read.md")
    ap.add_argument("--cells", default="")
    args = ap.parse_args()
    record = (lambda *a, **k: None) if args.no_log else explog.log_test
    D = config.REPO_ROOT / "data" / "derived"
    M = duckdb.connect().execute(f"select * from read_parquet('{(D / 'verify_pf_pairs.parquet').as_posix()}')").df()
    n_w = int(max(M["ia"].max(), M["ib"].max())) + 1
    M["key"] = M["ia"].to_numpy(np.int64) * 4294967296 + M["ib"].to_numpy(np.int64)
    G = pd.DataFrame(json.loads((D / "verify_model_grid.json").read_text()))
    want = set(args.cells.split(",")) if args.cells else None
    grp_of = {f: g for g, ids in pf.GROUPS.items() for f in ids}
    rows, scores = [], []
    nan_last = lambda x: np.where(np.isnan(x), -1e9, x)
    for cell in heldout.cells():
        if want and cell["name"] not in want:
            continue
        best = G[(G["cell"] == cell["name"]) & (G["rank"] == 1)].iloc[0]
        params = {k: (int(best[k]) if k in ("max_depth", "min_samples_leaf") else float(best[k])) for k in ("learning_rate", "max_depth", "min_samples_leaf", "l2_regularization")}
        cols = heldout.columns(cell)
        group_of_col = {c: ("EDGE" if f.startswith("G") else grp_of[f]) for f, c in zip(cell["fs"], cols)}
        groups = list(dict.fromkeys(group_of_col.values()))
        d = M[M["signal"].isin(cell["train"])].drop_duplicates("key").reset_index(drop=True)
        pos_pairs = d.loc[d["label"] == 1, ["ia", "ib"]].to_numpy()
        fold_w = heldout.wallet_folds(pos_pairs, n_w, cell["name"])
        fa, fb = fold_w[d["ia"].to_numpy()], fold_w[d["ib"].to_numpy()]
        folds = np.where(fa == fb, fa, -1)
        y = d["label"].to_numpy()
        variants = [("all", cols)] + [(f"without {g}", [c for c in cols if group_of_col[c] != g]) for g in groups if len(groups) > 1] + [(f"only {g}", [c for c in cols if group_of_col[c] == g]) for g in groups]
        for vname, vcols in variants:
            X = d[vcols].to_numpy(float)
            s = np.full(len(d), np.nan)
            for k in range(heldout.N_FOLDS):
                tr, te = (fa != k) & (fb != k), folds == k
                m = b2.fit(X[tr], y[tr], params, matching.cell_seed("b2", cell["name"], int(best["grid"]), k) if vname == "all" else matching.cell_seed("abl", cell["name"], vname, k))
                s[te] = b2.score(m, X[te])
            sc = pd.Series(s, index=d["key"].to_numpy())
            scores.append(pd.DataFrame({"cell": cell["name"], "variant": vname, "key": d["key"].to_numpy(), "score": s, "fold": folds}))
            for sg in cell["eval"]:
                E = M[(M["signal"] == sg) & M["key"].isin(d["key"][folds >= 0])]
                E = E.assign(s=sc.loc[E["key"]].to_numpy())
                for subset in ("full", "restricted"):
                    S = E if subset == "full" else E[(E["label"] == 0) | (E["qualifying_excluded"] > 0)]
                    yy = S["label"].to_numpy()
                    r = {"cell": cell["name"], "eval": sg, "subset": subset, "variant": vname, "n_features": len(vcols), "auprc": float(average_precision_score(yy, S["s"])), "auc": float(roc_auc_score(yy, S["s"]))}
                    if vname == "all":
                        for bn, bs in (("A0", -S["P01"].to_numpy()), ("S0", nan_last(-S["P05"].to_numpy())), ("AS0", nan_last(-S["P09"].to_numpy()))):
                            rows.append({**r, "variant": f"baseline {bn}", "n_features": 0, "auprc": float(average_precision_score(yy, bs)), "auc": float(roc_auc_score(yy, bs))})
                    rows.append(r)
                    record("ablation_dev_read.py", "dev", "ablation_fit", {"cell": cell["name"], "eval": sg, "subset": subset, "variant": vname}, {"auprc": round(r["auprc"], 4), "auc": round(r["auc"], 4)})
        log(f"{cell['name']}: {len(variants)} variants done")
    R = pd.DataFrame(rows)
    con = duckdb.connect()
    con.register("sc_df", pd.concat(scores, ignore_index=True))
    con.execute(f"copy (select * from sc_df) to '{(D / 'verify_ablation_oof.parquet').as_posix()}' (format parquet)")
    f3 = lambda x: f"{x:.3f}"
    L = ["# B2 group ablation, development window (E-029; EXPLORATORY; out of fold)", "",
         "Generated by `scripts/ablation_dev_read.py` (spec section 8.1). **Development window only; no p-values.** Same ten cells, pair sets and wallet-disjoint folds as `results/model_dev_read.md`, best hyperparameters of E-028 fixed per cell, "
         "so differences between rows are due to the feature groups only. `all` = the E-028 model; `without G` = leave one group out; `only G` = one group alone; `baseline` rows are A0, S0, AS0 on the same pairs. "
         "Cells: C = behaviour only; A and B also have edge features (inflated by the sampler, X-26). TIMING, LEADLAG, SLOT and EARLY are absent where the label is swap or bundle (leakage matrix). "
         "The question: does OVERLAP (shared tokens) carry the swap and bundle score? Read AUC (AUPRC depends on the class ratio).", ""]
    for subset in ("full", "restricted"):
        L += [f"## {subset.capitalize()} evaluation: AUC (AUPRC) per variant", ""]
        for cname, g0 in R[R["subset"] == subset].groupby("cell", sort=False):
            for sg, g in g0.groupby("eval", sort=False):
                L += [f"**{cname}, evaluated on {sg}**", "", "| variant | features | AUC | AUPRC |", "|---|---|---|---|"]
                for r in g.itertuples():
                    L.append(f"| {r.variant} | {r.n_features} | {f3(r.auc)} | {f3(r.auprc)} |")
                L.append("")
    L += [f"**Exploration log:** `results/exploration_log.csv` holds {explog.count()} tests in total.", "",
          "## How to read this", "",
          "- A label whose `only OVERLAP` AUC is close to `all` and whose `without OVERLAP` AUC falls toward the AS0 baseline is carried by shared tokens; for swap and bundle that is leakage by construction (spec 5), not a behavioural finding. Funder and transfer, whose definitions do not use shared trades, show what the same groups do without that construction.",
          "- A group that adds nothing alone and nothing when removed is redundant, not useless: groups are correlated.",
          "- Nothing here is confirmatory."]
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
