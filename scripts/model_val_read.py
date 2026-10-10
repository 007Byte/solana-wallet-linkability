"""B1 and B2 validation hold-out (experiment E-028 step 2b; spec docs/PAIR_FEATURES_SPEC.md section 7). VALIDATION WINDOW; EXPLORATORY HOLD-OUT (no p-values); never the locked test (X-28).

For each of the ten cells of E-028 step 1: B2 is trained on ALL development pairs of the cell (10:1 hard negatives) with each of the 3 best grid configurations of step 1 (results/model_dev_read.md,
data/derived/verify_model_grid.json) and B1 on the same pairs; the validation pairs (built by the same construction on the validation window, 10:1, no folds) are scored; ONE of the 3 configurations is chosen
per cell by AUPRC at 10:1 on the validation pairs (the selection is 3-way and the validation window is no longer clean for RQ-a afterwards). The chosen configuration is compared with the best of A0, S0, AS0
(chosen by AUPRC on the same pairs) and the naive shared-token count, full and restricted (co-trading positives against all negatives), with paired component-bootstrap intervals, and in a wallet-disjoint row
(validation pairs with neither wallet among the development training wallets of the cell; wallets matched by address). Features of validation pairs are computed by scripts/pair_features_dev_read.py --window val
(P09 with the development window's standard deviations: no window-specific constants). Logged to results/rqa_validation_log.csv. Checked by scripts/verify_model_val_read.py.

    python scripts/model_val_read.py [--no-log] [--out FILE] [--cells C:funder,A:funder]
"""
import argparse
import json
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

sys.path.insert(0, str(Path(__file__).parent))
from model_dev_read import baseline_scores, boot_diff  # noqa: E402

from wallet_linking import config  # noqa: E402
from wallet_linking.baselines import b1, b2  # noqa: E402
from wallet_linking.eval import explog, heldout, matching  # noqa: E402
from wallet_linking.eval.pairsets import components, metrics  # noqa: E402

T0 = time.time()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "results" / "model_val_read.md")
    ap.add_argument("--cells", default="")
    args = ap.parse_args()
    record = (lambda *a, **k: None) if args.no_log else (lambda *a, **k: explog.log_test(*a, **k, path=explog.RQA_VAL_LOG_PATH))
    D = config.REPO_ROOT / "data" / "derived"
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    Md, Mv = rd("verify_pf_pairs.parquet"), rd("verify_pf_pairs_val.parquet")
    wd, wv = rd("verify_pf_wallets.parquet"), rd("verify_pf_wallets_val.parquet")
    addr_d, addr_v = dict(zip(wd["wid"], wd["wallet"])), dict(zip(wv["wid"], wv["wallet"]))
    for M in (Md, Mv):
        M["key"] = M["ia"].to_numpy(np.int64) * 4294967296 + M["ib"].to_numpy(np.int64)
    G = pd.DataFrame(json.loads((D / "verify_model_grid.json").read_text()))
    want = set(args.cells.split(",")) if args.cells else None
    results, score_rows, chosen_rows = [], [], []
    for cell in heldout.cells():
        if want and cell["name"] not in want:
            continue
        cols = heldout.columns(cell)
        ind_cols = [c for c in cols if c in ("G01", "G02", "G03", "G04")]
        com_col = next((c for c in cols if c.startswith("G05")), None)
        dd = Md[Md["signal"].isin(cell["train"])].drop_duplicates("key").reset_index(drop=True)
        vp = Mv[Mv["signal"].isin(cell["eval"])].drop_duplicates("key").reset_index(drop=True)
        Xtr, ytr, Xv, yv = dd[cols].to_numpy(float), dd["label"].to_numpy(), vp[cols].to_numpy(float), vp["label"].to_numpy()
        top = G[(G["cell"] == cell["name"]) & (G["rank"] <= 3)].sort_values("rank")
        sc3, ap3 = [], []
        for r in top.itertuples():
            params = {"learning_rate": float(r.learning_rate), "max_depth": int(r.max_depth), "min_samples_leaf": int(r.min_samples_leaf), "l2_regularization": float(r.l2_regularization)}
            m = b2.fit(Xtr, ytr, params, matching.cell_seed("b2val", cell["name"], int(r.grid)))
            s = b2.score(m, Xv)
            sc3.append(s)
            ap3.append(float(average_precision_score(yv, s)))
        pick = int(np.argmax(ap3))
        g_pick = int(top.iloc[pick]["grid"])
        log(f"{cell['name']}: {len(dd):,} dev training pairs, {len(vp):,} validation pairs; AUPRC of the 3 configs {[round(a, 3) for a in ap3]}, chosen grid {g_pick}")
        record("model_val_read.py", "val", "choice", {"cell": cell["name"]}, {"grids": [int(g) for g in top["grid"]], "val_auprc": [round(a, 4) for a in ap3], "chosen_grid": g_pick})
        chosen_rows.append({"cell": cell["name"], "grids": [int(g) for g in top["grid"]], "val_auprc": ap3, "chosen_grid": g_pick})
        s_b1 = np.full(len(vp), np.nan)
        if ind_cols or com_col:
            ind_d = dd[ind_cols].to_numpy(float) if ind_cols else np.zeros((len(dd), 0))
            com_d = dd[com_col].to_numpy(float) if com_col else np.zeros(len(dd))
            ind_v = vp[ind_cols].to_numpy(float) if ind_cols else np.zeros((len(vp), 0))
            com_v = vp[com_col].to_numpy(float) if com_col else np.zeros(len(vp))
            s_b1 = b1.B1().fit(ind_d, com_d, ytr).score(ind_v, com_v)
        vp["b2"], vp["b1"] = sc3[pick], s_b1
        score_rows.append(pd.DataFrame({"cell": cell["name"], "key": vp["key"], "b2": sc3[pick], "b2_g1": sc3[0], "b2_g2": sc3[1], "b2_g3": sc3[2], "b1": s_b1}))
        train_w = {addr_d[w] for w in np.unique(dd[["ia", "ib"]].to_numpy().ravel())}
        sc = vp.set_index("key")
        for sg in cell["eval"]:
            E = Mv[Mv["signal"] == sg].copy()
            E["b2"], E["b1"] = sc.loc[E["key"], "b2"].to_numpy(), sc.loc[E["key"], "b1"].to_numpy()
            E["disjoint"] = [(addr_v[a] not in train_w) and (addr_v[b] not in train_w) for a, b in zip(E["ia"], E["ib"])]
            for subset in ("full", "restricted", "wallet-disjoint"):
                S = E if subset == "full" else E[(E["label"] == 0) | (E["qualifying_excluded"] > 0)] if subset == "restricted" else E[E["disjoint"]]
                yy = S["label"].to_numpy()
                if yy.sum() < 20 or (yy == 0).sum() < 20:
                    results.append({"cell": cell["name"], "eval": sg, "subset": subset, "n_pos": int(yy.sum()), "n_neg": int((yy == 0).sum()), "skipped": True})
                    continue
                allsc = baseline_scores(S)
                allsc["B2"] = S["b2"].to_numpy()
                if not np.isnan(S["b1"].to_numpy()).all():
                    allsc["B1"] = S["b1"].to_numpy()
                mt = {k: metrics(v[yy == 1], v[yy == 0]) for k, v in allsc.items()}
                best = max(["A0", "S0", "AS0"], key=lambda k: mt[k]["auprc"])
                pc = components(S.loc[S["label"] == 1, ["ia", "ib"]].to_numpy())
                (lo, hi), (alo, ahi) = boot_diff(yy, allsc["B2"], allsc[best], pc, matching.cell_seed("val_boot", cell["name"], sg, subset))
                row = {"cell": cell["name"], "eval": sg, "subset": subset, "n_pos": int(yy.sum()), "n_neg": int((yy == 0).sum()), "best_baseline": best, "metrics": mt,
                       "d_auprc": mt["B2"]["auprc"] - mt[best]["auprc"], "d_auprc_ci": [lo, hi], "d_auc": mt["B2"]["auc"] - mt[best]["auc"], "d_auc_ci": [alo, ahi], "chosen_grid": g_pick}
                results.append(row)
                record("model_val_read.py", "val", "model_cell", {"cell": cell["name"], "eval": sg, "subset": subset},
                       {"n_pos": row["n_pos"], "n_neg": row["n_neg"], "best_baseline": best, "auprc_b2": round(mt["B2"]["auprc"], 4), "auprc_best": round(mt[best]["auprc"], 4), "d_auprc": round(row["d_auprc"], 4),
                        "ci": [round(lo, 4), round(hi, 4)], "auc_b2": round(mt["B2"]["auc"], 4), "auc_best": round(mt[best]["auc"], 4)})
    O = pd.concat(score_rows, ignore_index=True)
    con.register("o_df", O)
    con.execute(f"copy (select * from o_df) to '{(D / 'verify_model_val_scores.parquet').as_posix()}' (format parquet)")
    (D / "verify_model_val_choice.json").write_text(json.dumps(chosen_rows))
    f = lambda x: f"{x:.3f}"
    L = ["# B1 and B2 validation hold-out (E-028 step 2b; validation window; EXPLORATORY hold-out)", "",
         "Generated by `scripts/model_val_read.py`. **Validation window only; the locked test was not touched; no p-values.** B2 and B1 are trained on all development pairs of each cell (step 1, `results/model_dev_read.md`); "
         "one of the 3 best configurations per cell is chosen by AUPRC at 10:1 on these validation pairs, so the validation numbers carry a 3-way selection (X-28). Positives are pairs linked by a public signal (proxy, not "
         "proven same-owner); swap is the labelled case and is contaminated in every behaviour group by construction (X-27). Pairs: same construction as development, 10:1 hard co-trader negatives, no folds. "
         "The comparison is with the best of A0, S0, AS0 on the same pairs (chosen by AUPRC). Intervals: component bootstrap of positive pairs, negatives resampled, paired. Edge features of A and B are inflated by the "
         "sampler (X-26); configuration C is the clean behavioural read.", ""]
    for subset, title in (("full", "Full evaluation (10:1)"), ("restricted", "Restricted evaluation (co-trading positives against all negatives)"), ("wallet-disjoint", "Wallet-disjoint (validation pairs with no wallet among the cell's development training wallets)")):
        L += [f"## {title}", "", "| cell | evaluated on | positives | negatives | best baseline (AUPRC) | B2 AUPRC | B2 minus best, AUPRC [95% CI] | B2 AUC | best AUC | B2 minus best, AUC [95% CI] | B1 AUPRC | naive P13 AUPRC |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in results:
            if r["subset"] != subset:
                continue
            if r.get("skipped"):
                L.append(f"| {r['cell']} | {r['eval']} | {r['n_pos']:,} | {r['n_neg']:,} | too few pairs (needs at least 20 of each class) | | | | | | | |")
                continue
            m, b = r["metrics"], r["best_baseline"]
            L.append(f"| {r['cell']} | {r['eval']} | {r['n_pos']:,} | {r['n_neg']:,} | {b} ({f(m[b]['auprc'])}) | {f(m['B2']['auprc'])} | {r['d_auprc']:+.3f} [{r['d_auprc_ci'][0]:+.3f}, {r['d_auprc_ci'][1]:+.3f}] | "
                     f"{f(m['B2']['auc'])} | {f(m[b]['auc'])} | {r['d_auc']:+.3f} [{r['d_auc_ci'][0]:+.3f}, {r['d_auc_ci'][1]:+.3f}] | {f(m['B1']['auprc']) if 'B1' in m else 'n/a'} | {f(m['naive P13']['auprc'])} |")
        L.append("")
    L += ["## Choice among the 3 best configurations (validation AUPRC at 10:1, all pairs of the cell)", "", "| cell | grid ids (dev rank 1, 2, 3) | validation AUPRC | chosen |", "|---|---|---|---|"]
    for c in chosen_rows:
        L.append(f"| {c['cell']} | {c['grids']} | {', '.join(f(a) for a in c['val_auprc'])} | {c['chosen_grid']} |")
    L += ["", f"**Log:** `results/rqa_validation_log.csv` holds {explog.count(explog.RQA_VAL_LOG_PATH)} tests in total.", "",
          "## How to read this", "",
          "- Compare with the development read (`results/model_dev_read.md`): the development numbers are out of fold on about a third of the pairs at a 3:1 class ratio; here every validation pair is scored at 10:1, so AUPRC is lower for every method. Compare differences, not levels.",
          "- A gain that holds on validation in configuration C for funder and transfer and in the restricted and wallet-disjoint rows is the first evidence that the pipeline generalises across time; it is still a proxy-label result and not confirmatory (the locked test and its protocol, M8, are).",
          "- Swap rows are not a behavioural test (X-27); bundle rests on SIZE (E-029); A and B rows add edge features inflated by construction (X-26)."]
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
