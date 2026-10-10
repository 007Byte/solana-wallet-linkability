"""RQ-a sensitivity to the activity floor and the template filter (experiment E-030; spec docs/PAIR_FEATURES_SPEC.md 8.4; decision D31). VALIDATION HOLD-OUT; EXPLORATORY (no p-values); never the locked test.

Eight variants: MIN_WALLET_ACTIVITY in {1, 3, 5, 10} x template-bot filter off or on (floor 5, filter off, is the primary). Pair features for every variant and window are produced by
`scripts/pair_features_dev_read.py --window dev|val --floor F [--template] --no-log` (intermediates data/derived/verify_pf_pairs_f{F}[t][_val].parquet; P09 uses the primary development standard deviations).
For each variant and each of the ten cells of E-028: B2 is trained on ALL development pairs of the variant with the configuration chosen on validation in E-028 step 2b (NO re-selection) and the
validation pairs of the variant are scored; B2 minus the best of A0/S0/AS0 (chosen by AUPRC on the same pairs) in AUPRC and AUC with a paired component bootstrap, full and restricted evaluation, exactly as in
scripts/model_val_read.py. The primary variant is recomputed here and must reproduce results/model_val_read.md (reported). Verdict rule written before the run (register E-030): STABLE for a cell if, in the
full evaluation, the AUPRC-difference interval is above 0 in every variant and the point estimate stays within a factor of two of the primary's; otherwise FRAGILE. Logged to results/rqa_validation_log.csv.
Checked by scripts/verify_rqa_sensitivity.py.

    python scripts/rqa_sensitivity_read.py [--no-log] [--out FILE] [--cells C:funder,A:funder] [--variants 5,1t]
"""
import argparse
import json
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from model_dev_read import baseline_scores, boot_diff  # noqa: E402

from wallet_linking import config  # noqa: E402
from wallet_linking.baselines import b2  # noqa: E402
from wallet_linking.eval import explog, heldout, matching  # noqa: E402
from wallet_linking.eval.pairsets import components, metrics  # noqa: E402

T0 = time.time()
VARIANTS = ["5", "1", "3", "10", "1t", "3t", "5t", "10t"]   # floor, 't' = template filter on; "5" is the primary


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def tag(v: str) -> str:
    return "" if v == "5" else f"_f{v}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "results" / "rqa_sensitivity_read.md")
    ap.add_argument("--cells", default="")
    ap.add_argument("--variants", default=",".join(VARIANTS))
    args = ap.parse_args()
    record = (lambda *a, **k: None) if args.no_log else (lambda *a, **k: explog.log_test(*a, **k, path=explog.RQA_VAL_LOG_PATH))
    D = config.REPO_ROOT / "data" / "derived"
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    G = pd.DataFrame(json.loads((D / "verify_model_grid.json").read_text()))
    chosen = {c["cell"]: c["chosen_grid"] for c in json.loads((D / "verify_model_val_choice.json").read_text())}
    want = set(args.cells.split(",")) if args.cells else None
    variants = args.variants.split(",")
    rows, score_rows = [], []
    for var in variants:
        Md, Mv = rd(f"verify_pf_pairs{tag(var)}.parquet"), rd(f"verify_pf_pairs{tag(var)}_val.parquet")
        for M in (Md, Mv):
            M["key"] = M["ia"].to_numpy(np.int64) * 4294967296 + M["ib"].to_numpy(np.int64)
        log(f"variant {var}: {len(Md):,} dev rows, {len(Mv):,} validation rows")
        for cell in heldout.cells():
            if want and cell["name"] not in want:
                continue
            cols = heldout.columns(cell)
            dd = Md[Md["signal"].isin(cell["train"])].drop_duplicates("key").reset_index(drop=True)
            vp = Mv[Mv["signal"].isin(cell["eval"])].drop_duplicates("key").reset_index(drop=True)
            g = int(chosen[cell["name"]])
            r = G[(G["cell"] == cell["name"]) & (G["grid"] == g)].iloc[0]
            params = {"learning_rate": float(r["learning_rate"]), "max_depth": int(r["max_depth"]), "min_samples_leaf": int(r["min_samples_leaf"]), "l2_regularization": float(r["l2_regularization"])}
            m = b2.fit(dd[cols].to_numpy(float), dd["label"].to_numpy(), params, matching.cell_seed("b2val", cell["name"], g))
            vp["b2"] = b2.score(m, vp[cols].to_numpy(float))
            score_rows.append(pd.DataFrame({"variant": var, "cell": cell["name"], "key": vp["key"], "b2": vp["b2"]}))
            sc = vp.set_index("key")["b2"]
            for sg in cell["eval"]:
                E = Mv[Mv["signal"] == sg].copy()
                E["b2"] = sc.loc[E["key"]].to_numpy()
                for subset in ("full", "restricted"):
                    S = E if subset == "full" else E[(E["label"] == 0) | (E["qualifying_excluded"] > 0)]
                    yy = S["label"].to_numpy()
                    if yy.sum() < 20 or (yy == 0).sum() < 20:
                        rows.append({"variant": var, "cell": cell["name"], "eval": sg, "subset": subset, "n_pos": int(yy.sum()), "n_neg": int((yy == 0).sum()), "skipped": True})
                        continue
                    allsc = baseline_scores(S)
                    allsc["B2"] = S["b2"].to_numpy()
                    mt = {k: metrics(v[yy == 1], v[yy == 0]) for k, v in allsc.items()}
                    best = max(["A0", "S0", "AS0"], key=lambda k: mt[k]["auprc"])
                    pc = components(S.loc[S["label"] == 1, ["ia", "ib"]].to_numpy())
                    (lo, hi), (alo, ahi) = boot_diff(yy, allsc["B2"], allsc[best], pc, matching.cell_seed("val_boot", cell["name"], sg, subset))
                    row = {"variant": var, "cell": cell["name"], "eval": sg, "subset": subset, "n_pos": int(yy.sum()), "n_neg": int((yy == 0).sum()), "best_baseline": best,
                           "auprc_b2": mt["B2"]["auprc"], "auprc_best": mt[best]["auprc"], "auc_b2": mt["B2"]["auc"], "auc_best": mt[best]["auc"],
                           "d_auprc": mt["B2"]["auprc"] - mt[best]["auprc"], "lo": lo, "hi": hi, "d_auc": mt["B2"]["auc"] - mt[best]["auc"], "alo": alo, "ahi": ahi, "chosen_grid": g}
                    rows.append(row)
                    record("rqa_sensitivity_read.py", "val", "sensitivity_cell", {"variant": var, "cell": cell["name"], "eval": sg, "subset": subset},
                           {"n_pos": row["n_pos"], "n_neg": row["n_neg"], "best_baseline": best, "auprc_b2": round(row["auprc_b2"], 4), "auprc_best": round(row["auprc_best"], 4), "d_auprc": round(row["d_auprc"], 4),
                            "ci": [round(lo, 4), round(hi, 4)], "auc_b2": round(row["auc_b2"], 4), "auc_best": round(row["auc_best"], 4)})
        log(f"variant {var} done")
    R = pd.DataFrame(rows)
    if "skipped" not in R:
        R["skipped"] = False
    R["skipped"] = R["skipped"].fillna(False).astype(bool)
    skipped = R[R["skipped"]]
    R = R[~R["skipped"]].reset_index(drop=True)   # rows with too few pairs are listed below, not tabulated
    con.register("s_df", pd.concat(score_rows, ignore_index=True))
    con.execute(f"copy (select * from s_df) to '{(D / 'verify_sens_scores.parquet').as_posix()}' (format parquet)")
    f = lambda x: f"{x:.3f}"
    vname = lambda v: ("floor " + v.rstrip("t") + (", template filter on" if v.endswith("t") else "") + (" (primary)" if v == "5" else ""))
    L = ["# RQ-a sensitivity to the activity floor and the template filter (E-030; validation hold-out; EXPLORATORY)", "",
         "Generated by `scripts/rqa_sensitivity_read.py` (spec 8.4, decision D31). **Validation window only; the locked test was not touched; no p-values; nothing re-chosen on validation.** For each of 8 population variants "
         "B2 is trained on all development pairs of the variant with the configuration chosen in E-028 step 2b and scored on the variant's validation pairs; B2 minus the best of A0/S0/AS0 (AUPRC at 10:1, paired component "
         "bootstrap, 95% interval). The primary variant is recomputed here. Positives are signal-linked pairs (proxy); swap is contaminated by construction (X-27) and excluded from the verdict; "
         "configurations A and B carry inflated edge features (X-26).", ""]
    for subset, title in (("full", "Full evaluation"), ("restricted", "Restricted evaluation (co-trading positives)")):
        for grp, cells in (("Configuration C (behaviour only)", [c for c in R["cell"].unique() if c.startswith("C:")]), ("Configurations A and B (edge features inflated, X-26)", [c for c in R["cell"].unique() if not c.startswith("C:")])):
            S = R[(R["subset"] == subset) & R["cell"].isin(cells)]
            if S.empty:
                continue
            L += [f"## {title}: {grp}: AUPRC difference B2 minus best baseline [95% CI] (AUC of B2)", "", "| cell, evaluated on | " + " | ".join(vname(v) for v in variants) + " |", "|---|" + "---|" * len(variants)]
            for (c, sg), g in S.groupby(["cell", "eval"], sort=False):
                cellv = []
                for v in variants:
                    x = g[g["variant"] == v]
                    cellv.append(f"{x['d_auprc'].iloc[0]:+.3f} [{x['lo'].iloc[0]:+.3f}, {x['hi'].iloc[0]:+.3f}] ({f(x['auc_b2'].iloc[0])})" if len(x) else "n/a")
                L.append(f"| {c}, {sg} | " + " | ".join(cellv) + " |")
            L.append("")
    L += ["## Sample sizes (full evaluation: positives / negatives)", "", "| cell, evaluated on | " + " | ".join(vname(v) for v in variants) + " |", "|---|" + "---|" * len(variants)]
    S = R[R["subset"] == "full"]
    for (c, sg), g in S.groupby(["cell", "eval"], sort=False):
        L.append(f"| {c}, {sg} | " + " | ".join((lambda x: f"{x['n_pos'].iloc[0]:,} / {x['n_neg'].iloc[0]:,}" if len(x) else "n/a")(g[g["variant"] == v]) for v in variants) + " |")
    L += ["", "## Verdict by the rule written before the run (full evaluation, configuration C; swap excluded)", "", "| cell | primary difference | smallest lower bound | smallest and largest ratio to the primary | verdict |", "|---|---|---|---|---|"]
    verdict = {}
    for cell in ("C:funder", "C:transfer", "C:bundle"):
        g = R[(R["cell"] == cell) & (R["subset"] == "full") & (R["variant"].isin(variants))]
        if g.empty or "5" not in set(g["variant"]):
            continue
        prim = float(g[g["variant"] == "5"]["d_auprc"].iloc[0])
        ratio = g["d_auprc"] / prim
        ok = bool((g["lo"] > 0).all() and (ratio >= 0.5).all() and (ratio <= 2.0).all())
        verdict[cell] = ok
        L.append(f"| {cell} | {prim:+.3f} | {g['lo'].min():+.3f} | {ratio.min():.2f} and {ratio.max():.2f} | {'STABLE' if ok else 'FRAGILE'} |")
        record("rqa_sensitivity_read.py", "val", "verdict", {"cell": cell}, {"stable": ok, "primary_d_auprc": round(prim, 4), "min_lo": round(float(g["lo"].min()), 4), "min_ratio": round(float(ratio.min()), 3), "max_ratio": round(float(ratio.max()), 3)})
    if len(skipped):
        L += ["", "## Cells with too few pairs (fewer than 20 of a class), not tabulated", "", "| variant | cell, evaluated on | subset | positives | negatives |", "|---|---|---|---|---|"]
        L += [f"| {vname(r.variant)} | {r.cell}, {r.eval} | {r.subset} | {r.n_pos:,} | {r.n_neg:,} |" for r in skipped.itertuples()]
    L += ["", f"**Log:** `results/rqa_validation_log.csv` holds {explog.count(explog.RQA_VAL_LOG_PATH)} tests in total.", "",
          "## How to read this", "",
          "- STABLE means the gain over activity-and-size similarity does not depend on the floor or the template filter within the stated tolerance; FRAGILE restricts the claim to the variants where it holds.",
          "- Compare differences against the baseline on the same pairs within a variant; AUPRC levels differ across variants because the populations and negatives differ.",
          "- Nothing here is confirmatory; the validation window is already tuned on (X-28)."]
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
