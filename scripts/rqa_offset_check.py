"""RQ-a calibration check: does B2 depend on the bucket offset of the negatives? (experiment E-031; spec docs/PAIR_FEATURES_SPEC.md 8.5). VALIDATION WINDOW; EXPLORATORY; never the locked test.

The primary hard negatives are co-trader pairs from 30-second buckets at offsets 0 and 15 s (`eval/pairsets.py`). Here, on the validation window, fresh negatives are drawn by the same construction and stratification
from pools built at offset {0} only, {15} only, and two offsets NEVER used in training, {7} and {22}; the positives are the primary validation positives. Features by `eval/pairfeatures.py` (P09 with the
primary development standard deviations); B2 for configuration C (funder, transfer, bundle; swap shown, contaminated by X-27) is trained on the primary development pairs with the configuration chosen on
validation in E-028 step 2b and scores every set. Per cell and offset set: AUC and AUPRC of the positives against that set's negatives, the AUC difference to the primary negatives with a paired bootstrap interval
(positive components resampled together, each negative set resampled independently), and the Kolmogorov-Smirnov distance between the negative score distributions. Rule written before the run (register E-031):
OFFSET-FREE if |AUC difference| <= 0.02 or its interval includes 0, AND the KS distance <= 0.05. Logged to results/rqa_validation_log.csv. Checked by scripts/verify_rqa_offset_check.py.

    python scripts/rqa_offset_check.py [--no-log] [--out FILE]
"""
import argparse
import json
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from sklearn.metrics import average_precision_score

from wallet_linking import config
from wallet_linking.baselines import b2
from wallet_linking.eval import explog, heldout, matching
from wallet_linking.eval import pairfeatures as pf
from wallet_linking.eval.pairsets import SIGNALS, PairSets, auc_rank, components

T0 = time.time()
REPS = 200
OFFSETS = {"primary (0 and 15)": (0, 15), "0 only": (0,), "15 only": (15,), "7 (unseen)": (7,), "22 (unseen)": (22,)}
CELLS = [("C:funder", "funder"), ("C:transfer", "transfer"), ("C:bundle", "bundle"), ("C:swap", "swap")]


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "results" / "rqa_offset_check.md")
    args = ap.parse_args()
    record = (lambda *a, **k: None) if args.no_log else (lambda *a, **k: explog.log_test(*a, **k, path=explog.RQA_VAL_LOG_PATH))
    D = config.REPO_ROOT / "data" / "derived"
    ps = PairSets("val", log)
    con = ps.con
    v5 = ps.variant(5, False)
    pos = {s: v5.pos[s][0] for s in SIGNALS}
    neg = {}
    for name, off in OFFSETS.items():
        vo = v5 if off == (0, 15) else ps.variant(5, False, offsets=off)
        for s in SIGNALS:
            n, short = ps.sample_negatives(vo, s, 10)
            neg[(name, s)] = n
            log(f"{name} / {s}: {len(n):,} negatives (short by {short:,})")
    # features for every pair
    allp = np.vstack([pos[s] for s in SIGNALS] + list(neg.values()))
    pairs = np.unique(allp, axis=0)
    pf.build_support(ps, np.unique(pairs.ravel()))
    sdd = con.execute(f"select * from read_parquet('{(D / 'verify_pf_sd.parquet').as_posix()}')").df()
    F = pf.compute(con, pairs, v5.act, (float(sdd["sd_ln_act"][0]), float(sdd["sd_size"][0])))
    F["ia"], F["ib"] = pairs[:, 0], pairs[:, 1]
    F["key"] = F["ia"].to_numpy(np.int64) * 4294967296 + F["ib"].to_numpy(np.int64)
    Fi = F.set_index("key")
    log(f"features for {len(pairs):,} distinct pairs")
    # models: primary development pairs, validation-chosen configurations
    G = pd.DataFrame(json.loads((D / "verify_model_grid.json").read_text()))
    chosen = {c["cell"]: c["chosen_grid"] for c in json.loads((D / "verify_model_val_choice.json").read_text())}
    # fresh connection: the pair-sets connection has preserve_insertion_order=false, so the row order (hence B2's early-stopping split) would vary between runs (DEVIATIONS X-30)
    Md = duckdb.connect().execute(f"select * from read_parquet('{(D / 'verify_pf_pairs.parquet').as_posix()}')").df()
    Md["key"] = Md["ia"].to_numpy(np.int64) * 4294967296 + Md["ib"].to_numpy(np.int64)
    cells = {c["name"]: c for c in heldout.cells()}
    rng_base = "offset"
    score_rows, result_rows = [], []
    for cname, sg in CELLS:
        cell = cells[cname]
        cols = heldout.columns(cell)
        dd = Md[Md["signal"].isin(cell["train"])].drop_duplicates("key")
        g = int(chosen[cname])
        r = G[(G["cell"] == cname) & (G["grid"] == g)].iloc[0]
        params = {"learning_rate": float(r["learning_rate"]), "max_depth": int(r["max_depth"]), "min_samples_leaf": int(r["min_samples_leaf"]), "l2_regularization": float(r["l2_regularization"])}
        m = b2.fit(dd[cols].to_numpy(float), dd["label"].to_numpy(), params, matching.cell_seed("b2val", cname, g))
        sets = {"positives": pos[sg]}
        sets.update({name: neg[(name, sg)] for name in OFFSETS})
        scores = {}
        for name, pr in sets.items():
            k = pr[:, 0].astype(np.int64) * 4294967296 + pr[:, 1].astype(np.int64)
            scores[name] = b2.score(m, Fi.loc[k, cols].to_numpy(float))
            score_rows.append(pd.DataFrame({"cell": cname, "set": name, "ia": pr[:, 0], "ib": pr[:, 1], "score": scores[name]}))
        pc = components(pos[sg])
        groups = pd.Series(np.arange(len(pos[sg]))).groupby(pc).apply(np.asarray).tolist()
        base_neg = scores["primary (0 and 15)"]
        for name in OFFSETS:
            ng = scores[name]
            auc = auc_rank(scores["positives"], ng)
            y = np.r_[np.ones(len(scores["positives"])), np.zeros(len(ng))]
            auprc = float(average_precision_score(y, np.r_[scores["positives"], ng]))
            if name == "primary (0 and 15)":
                d, lo, hi, ks = 0.0, 0.0, 0.0, 0.0
            else:
                rng = np.random.default_rng(matching.cell_seed("offset_boot", cname, name))
                vals = []
                for _ in range(REPS):
                    pick = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
                    vals.append(auc_rank(scores["positives"][pick], ng[rng.integers(0, len(ng), len(ng))]) - auc_rank(scores["positives"][pick], base_neg[rng.integers(0, len(base_neg), len(base_neg))]))
                d, lo, hi = auc - auc_rank(scores["positives"], base_neg), float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))
                ks = float(ks_2samp(ng, base_neg).statistic)
            free = bool(name == "primary (0 and 15)" or ((abs(d) <= 0.02 or lo <= 0 <= hi) and ks <= 0.05))
            row = {"cell": cname, "set": name, "n_neg": len(ng), "auc": float(auc), "auprc": auprc, "d_auc": float(d), "lo": lo, "hi": hi, "ks": ks, "median_neg_score": float(np.median(ng)), "q99_neg_score": float(np.quantile(ng, 0.99)), "offset_free": free}
            result_rows.append(row)
            record("rqa_offset_check.py", "val", "offset_cell", {"cell": cname, "set": name}, {k_: (round(v_, 4) if isinstance(v_, float) else v_) for k_, v_ in row.items() if k_ not in ("cell", "set")})
        log(f"{cname} done")
    R = pd.DataFrame(result_rows)
    con.register("o_df", pd.concat(score_rows, ignore_index=True))
    con.execute(f"copy (select * from o_df) to '{(D / 'verify_offset_scores.parquet').as_posix()}' (format parquet)")
    f3 = lambda x: f"{x:.3f}"
    L = ["# RQ-a calibration: dependence on the bucket offset of the negatives (E-031; validation window; EXPLORATORY)", "",
         "Generated by `scripts/rqa_offset_check.py` (spec 8.5). **Validation window only; the locked test was not touched; no p-values; no model refit on validation.** B2 (configuration C, validation-chosen configurations of E-028 step 2b, trained on the primary development pairs) "
         "scores the primary validation positives against negatives drawn at different 30-second bucket offsets: the primary mix (0 and 15 s), 0 s only, 15 s only, and 7 s and 22 s, which were never used in training. "
         "Rule written before the run: offset-free if |AUC difference| <= 0.02 or its paired 95% interval includes 0, and the Kolmogorov-Smirnov distance between negative score distributions <= 0.05. "
         "Swap is contaminated by construction (X-27).", ""]
    for cname, sg in CELLS:
        L += [f"## {cname}", "", "| negatives from offset | negatives | AUC | AUC minus primary [95% CI] | AUPRC at 10:1 | KS distance to primary negatives | median negative score | 99th percentile | offset-free |", "|---|---|---|---|---|---|---|---|---|"]
        for r in R[R["cell"] == cname].itertuples():
            L.append(f"| {r.set} | {r.n_neg:,} | {f3(r.auc)} | {r.d_auc:+.3f} [{r.lo:+.3f}, {r.hi:+.3f}] | {f3(r.auprc)} | {f3(r.ks)} | {r.median_neg_score:.2f} | {r.q99_neg_score:.2f} | {'yes' if r.offset_free else 'NO'} |")
        L.append("")
    verdict = bool(R["offset_free"].all())
    record("rqa_offset_check.py", "val", "verdict", {"rule": "offset-free"}, {"all_offset_free": verdict, "cells_not_free": sorted(set(R.loc[~R["offset_free"], "cell"]))})
    L += [f"**Verdict by the rule: {'OFFSET-FREE in every cell and offset set' if verdict else 'OFFSET DEPENDENCE in: ' + ', '.join(sorted(set(R.loc[~R['offset_free'], 'cell'])))}.**", "",
          f"**Log:** `results/rqa_validation_log.csv` holds {explog.count(explog.RQA_VAL_LOG_PATH)} tests in total.", "",
          "## How to read this", "",
          "- Offset-free means the score and its separation of positives from co-trader negatives do not depend on which 30-second buckets produced the negatives, including offsets the model never saw.",
          "- A failure would be a sampler artefact: reported as a limitation (new deviation); the sampler is not changed to favour any model."]
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
