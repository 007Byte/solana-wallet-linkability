"""B1 and B2 development read, step 1 (experiment E-028; spec docs/PAIR_FEATURES_SPEC.md sections 7, 11). DEVELOPMENT WINDOW ONLY; EXPLORATORY (no p-values).

For each of ten cells (configurations C and A for funder, transfer, bundle and swap; B tier 1 pooled; B bundle), B2 (histogram gradient boosting, the 16-configuration grid) and B1 (graph
heuristic; where edge evidence is allowed) are trained and scored OUT OF FOLD on 3 wallet-disjoint folds (Amendment 2a: pairs that straddle folds are dropped). B2's reported scores are those of the best
configuration by mean per-fold AUPRC (the mean of the best 3 is shown; the selection makes both optimistic: Amendment 2e). Each cell is compared, on the same pairs, with the best of A0, S0, AS0 (chosen by AUPRC
on those pairs, so slightly generous to the baseline) and the naive shared-token count (P13, qualifying token excluded), in the FULL evaluation and in the RESTRICTED evaluation (positives that co-trade
within 30 s on some token, against all negatives; spec 6.1). Paired component-bootstrap intervals (X-16). AUPRC depends on the class ratio, so compare differences within one evaluation only.
Input: data/derived/verify_pf_pairs.parquet etc., produced by `python scripts/pair_features_dev_read.py --no-log --out <tmp>` (deterministic). Every cell is logged. Checked by scripts/verify_model_dev_read.py.

    python scripts/model_dev_read.py [--no-log] [--out FILE] [--cells C:funder,A:funder]
"""
import argparse
import json
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

from wallet_linking import config
from wallet_linking.baselines import b1, b2
from wallet_linking.eval import explog, heldout, matching
from wallet_linking.eval.pairsets import auc_rank, components, metrics

T0 = time.time()
REPS = 200


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def baseline_scores(E: pd.DataFrame) -> dict:
    nan_last = lambda x: np.where(np.isnan(x), -1e9, x)
    return {"A0": -E["P01"].to_numpy(), "S0": nan_last(-E["P05"].to_numpy()), "AS0": nan_last(-E["P09"].to_numpy()), "naive P13": E["P13"].to_numpy(float)}


def boot_diff(y, s_a, s_b, pos_comp, seed):
    """95% interval of metric(a) - metric(b) for AUPRC and AUC on the same pairs: positive components resampled, negatives resampled."""
    rng = np.random.default_rng(seed)
    pi, ni = np.nonzero(y == 1)[0], np.nonzero(y == 0)[0]
    groups = pd.Series(np.arange(len(pi))).groupby(pos_comp).apply(np.asarray).tolist()
    d_pr, d_auc = [], []
    for _ in range(REPS):
        p = pi[np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])]
        n = ni[rng.integers(0, len(ni), len(ni))]
        idx = np.r_[p, n]
        yy = y[idx]
        d_pr.append(average_precision_score(yy, s_a[idx]) - average_precision_score(yy, s_b[idx]))
        d_auc.append(auc_rank(s_a[p], s_a[n]) - auc_rank(s_b[p], s_b[n]))
    ci = lambda v: (float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5)))
    return ci(d_pr), ci(d_auc)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "results" / "model_dev_read.md")
    ap.add_argument("--cells", default="")
    args = ap.parse_args()
    record = (lambda *a, **k: None) if args.no_log else explog.log_test
    D = config.REPO_ROOT / "data" / "derived"
    M = duckdb.connect().execute(f"select * from read_parquet('{(D / 'verify_pf_pairs.parquet').as_posix()}')").df()
    n_w = int(max(M["ia"].max(), M["ib"].max())) + 1
    keyfun = lambda d: d["ia"].to_numpy(np.int64) * 4294967296 + d["ib"].to_numpy(np.int64)
    M["key"] = keyfun(M)
    want = set(args.cells.split(",")) if args.cells else None
    results, oof_rows, grid_rows = [], [], []
    for cell in heldout.cells():
        if want and cell["name"] not in want:
            continue
        cols = heldout.columns(cell)
        ind_cols = [c for c in cols if c in ("G01", "G02", "G03", "G04")]
        com_col = next((c for c in cols if c.startswith("G05")), None)
        d = M[M["signal"].isin(cell["train"])].drop_duplicates("key").reset_index(drop=True)
        pos_pairs = d.loc[d["label"] == 1, ["ia", "ib"]].to_numpy()
        fold_w = heldout.wallet_folds(pos_pairs, n_w, cell["name"])
        fa, fb = fold_w[d["ia"].to_numpy()], fold_w[d["ib"].to_numpy()]
        d["fold"] = np.where(fa == fb, fa, -1)
        X, y = d[cols].to_numpy(float), d["label"].to_numpy()
        log(f"{cell['name']}: {len(d):,} pairs, {len(cols)} features, test-fold coverage {(d['fold'] >= 0).mean():.1%}")
        # B2 grid, out of fold
        oof = np.full((len(b2.GRID), len(d)), np.nan)
        for g, params in enumerate(b2.GRID):
            for k in range(heldout.N_FOLDS):
                tr = (fa != k) & (fb != k)
                te = d["fold"].to_numpy() == k
                m = b2.fit(X[tr], y[tr], params, matching.cell_seed("b2", cell["name"], g, k))
                oof[g, te] = b2.score(m, X[te])
        folds = d["fold"].to_numpy()
        cv = np.array([np.mean([average_precision_score(y[folds == k], oof[g, folds == k]) for k in range(heldout.N_FOLDS)]) for g in range(len(b2.GRID))])
        order = np.argsort(-cv)
        top = order[:3]
        for g in range(len(b2.GRID)):
            record("model_dev_read.py", "dev", "grid_cv", {"cell": cell["name"], "grid": g, **b2.GRID[g]}, {"mean_fold_auprc": round(float(cv[g]), 4)})
            grid_rows.append({"cell": cell["name"], "grid": g, **b2.GRID[g], "mean_fold_auprc": float(cv[g]), "rank": int(np.nonzero(order == g)[0][0]) + 1})
        log(f"{cell['name']}: best grid {int(top[0])} mean fold AUPRC {cv[top[0]]:.3f} (top 3 mean {cv[top].mean():.3f})")
        # B1
        s_b1 = np.full(len(d), np.nan)
        if ind_cols or com_col:
            for k in range(heldout.N_FOLDS):
                tr, te = (fa != k) & (fb != k), folds == k
                ind = d[ind_cols].to_numpy(float) if ind_cols else np.zeros((len(d), 0))
                com = d[com_col].to_numpy(float) if com_col else np.zeros(len(d))
                mod = b1.B1().fit(ind[tr], com[tr], y[tr])
                s_b1[te] = mod.score(ind[te], com[te])
        d["b2"], d["b1"] = oof[top[0]], s_b1
        d["b2_top3_mean"] = oof[top].mean(axis=0)
        d["cell"] = cell["name"]
        oof_rows.append(d[["cell", "key", "fold", "b2", "b1"]])
        sc = d.set_index("key")
        # evaluation per signal, full and restricted
        for sg in cell["eval"]:
            E = M[M["signal"] == sg].copy()
            E = E[E["key"].isin(sc.index[sc["fold"] >= 0])]
            E["b2"], E["b1"], E["fold"] = sc.loc[E["key"], "b2"].to_numpy(), sc.loc[E["key"], "b1"].to_numpy(), sc.loc[E["key"], "fold"].to_numpy()
            for subset in ("full", "restricted"):
                S = E if subset == "full" else E[(E["label"] == 0) | (E["qualifying_excluded"] > 0)]
                yy = S["label"].to_numpy()
                if yy.sum() < 20:
                    continue
                allsc = baseline_scores(S)
                allsc["B2"] = S["b2"].to_numpy()
                if not np.isnan(S["b1"].to_numpy()).all():
                    allsc["B1"] = S["b1"].to_numpy()
                mt = {k: metrics(v[yy == 1], v[yy == 0]) for k, v in allsc.items()}
                best = max(["A0", "S0", "AS0"], key=lambda k: mt[k]["auprc"])
                pc = components(S.loc[S["label"] == 1, ["ia", "ib"]].to_numpy())
                (lo, hi), (alo, ahi) = boot_diff(yy, allsc["B2"], allsc[best], pc, matching.cell_seed("model_boot", cell["name"], sg, subset))
                row = {"cell": cell["name"], "eval": sg, "subset": subset, "n_pos": int(yy.sum()), "n_neg": int((yy == 0).sum()), "best_baseline": best, "metrics": mt, "top3_mean_cv_auprc": float(cv[top].mean()),
                       "d_auprc": mt["B2"]["auprc"] - mt[best]["auprc"], "d_auprc_ci": [lo, hi], "d_auc": mt["B2"]["auc"] - mt[best]["auc"], "d_auc_ci": [alo, ahi]}
                if "B1" in mt:
                    row["b1_minus_best_auprc"] = mt["B1"]["auprc"] - mt[best]["auprc"]
                results.append(row)
                record("model_dev_read.py", "dev", "model_cell", {"cell": cell["name"], "eval": sg, "subset": subset},
                       {"n_pos": row["n_pos"], "best_baseline": best, "auprc_b2": round(mt["B2"]["auprc"], 4), "auprc_best": round(mt[best]["auprc"], 4), "d_auprc": round(row["d_auprc"], 4), "ci": [round(lo, 4), round(hi, 4)],
                        "auc_b2": round(mt["B2"]["auc"], 4), "auc_best": round(mt[best]["auc"], 4)})
    # outputs
    O = pd.concat(oof_rows, ignore_index=True)
    con = duckdb.connect()
    con.register("o_df", O)
    con.execute(f"copy (select * from o_df) to '{(D / 'verify_model_oof.parquet').as_posix()}' (format parquet)")
    (D / "verify_model_grid.json").write_text(json.dumps(grid_rows))
    f = lambda x: f"{x:.3f}"
    L = ["# B1 and B2 development read, step 1 (E-028; development window; EXPLORATORY; out of fold)", "",
         "Generated by `scripts/model_dev_read.py` (spec `docs/PAIR_FEATURES_SPEC.md` sections 7 and 11, Amendment 2; deviations X-25, X-26). **Development window only; no validation, no locked test, no p-values.** "
         "Positives are pairs linked by a public signal (proxy, not proven same-owner); swap is the labelled small case. Scores are out of fold on 3 wallet-disjoint folds; pairs that straddle folds are dropped: all positives stay (the wallets of a positive pair share a fold) but about 2/3 of the negatives go, so the evaluated ratio is about 3:1 rather than 10:1 (all methods are scored on the same pairs). "
         "B2 = the best of the 16 declared configurations by mean per-fold AUPRC (the same folds it is reported on, so **optimistic**; the mean of the best 3 is in the grid table); the clean number is the validation hold-out, the next step. "
         "The comparison is with the best of A0, S0, AS0 on the same pairs (chosen by AUPRC, slightly generous to the baseline). Intervals: component bootstrap of positive pairs, negatives resampled, paired. "
         "AUPRC depends on the class ratio: compare differences within an evaluation, never across full and restricted. **Edge features (configurations A, B) are inflated by construction: negatives are unlinked under every signal (X-26); configuration C is the clean behavioural read.**", ""]
    for subset, title in (("full", "Full evaluation"), ("restricted", "Restricted evaluation (positives that co-trade within 30 s on some token; the symmetric comparison, spec 6.1)")):
        L += [f"## {title}", "", "| cell | evaluated on | positives | negatives | best baseline (AUPRC) | B2 AUPRC | B2 minus best, AUPRC [95% CI] | B2 AUC | best AUC | B2 minus best, AUC [95% CI] | B1 AUPRC | naive P13 AUPRC |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in results:
            if r["subset"] != subset:
                continue
            m = r["metrics"]
            b = r["best_baseline"]
            L.append(f"| {r['cell']} | {r['eval']} | {r['n_pos']:,} | {r['n_neg']:,} | {b} ({f(m[b]['auprc'])}) | {f(m['B2']['auprc'])} | {r['d_auprc']:+.3f} [{r['d_auprc_ci'][0]:+.3f}, {r['d_auprc_ci'][1]:+.3f}] | "
                     f"{f(m['B2']['auc'])} | {f(m[b]['auc'])} | {r['d_auc']:+.3f} [{r['d_auc_ci'][0]:+.3f}, {r['d_auc_ci'][1]:+.3f}] | {f(m['B1']['auprc']) if 'B1' in m else 'n/a'} | {f(m['naive P13']['auprc'])} |")
        L.append("")
    G = pd.DataFrame(grid_rows)
    L += ["## B2 grid: mean per-fold AUPRC of the best 3 configurations per cell", "", "| cell | best | second | third | mean of top 3 | worst of 16 |", "|---|---|---|---|---|---|"]
    for c, g in G.groupby("cell", sort=False):
        t = g.sort_values("mean_fold_auprc", ascending=False)
        v = t["mean_fold_auprc"].to_numpy()
        L.append(f"| {c} | {v[0]:.3f} | {v[1]:.3f} | {v[2]:.3f} | {v[:3].mean():.3f} | {v[-1]:.3f} |")
    L += ["", f"**Exploration log:** `results/exploration_log.csv` holds {explog.count()} tests in total.", "",
          "## How to read this", "",
          "- A positive B2-minus-best interval above 0 in configuration C means behaviour beyond activity and size separates signal-linked pairs from co-traders; look at the restricted evaluation before believing it.",
          "- If a gain exists in the full evaluation but not in the restricted one, it is the co-trade construction artefact (spec 6.1, 9). If it exists only where TIMING, LEADLAG, SLOT or EARLY are allowed and not for swap and bundle in C, it is leakage by construction.",
          "- Configurations A and B contain edge features that are inflated by the negative sampler (X-26); do not read their gain as the gain of behaviour.",
          "- Nothing here is confirmatory; the validation hold-out and the ablation are the next steps."]
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
