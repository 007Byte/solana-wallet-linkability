"""RQ-a locked-test SECONDARY analyses (experiment E-036; docs/RQA_LOCKED_TEST_PROTOCOL.md section 6, X-32). EXPLORATORY; run AFTER the primary result (E-034) was recorded; none can change a class.

Four parts (each writes data/derived/verify_rqa_sec_<part>.json; `report` assembles results/rqa_test_secondary.md):
  variants   E-030's eight variants (activity floor 1/3/5/10 x template filter off/on) on the test window: B2 is trained on ALL development pairs of the variant with the configuration chosen on
             validation (no re-selection) and scores the variant's test pairs; B2 minus the best of A0/S0/AS0 in AUPRC and AUC, paired component bootstrap (500 repetitions), full and restricted.
             The primary variant is recomputed and must reproduce the E-034 scores to 1e-6. Verdict by the rule of E-030 (configuration C, full evaluation, swap excluded): STABLE if the interval is above 0
             in every variant and the point estimate stays within a factor of two of the primary's.
  offset     E-031's construction on the test window: fresh 10:1 negatives from pools at offset {0}, {15}, {7}, {22} (7 and 22 never used in training), same stratification; B2 of configuration C
             (trained on the primary development pairs, validation-chosen configurations) scores every set; AUC difference to the primary negatives with a paired bootstrap (200 repetitions) and the
             Kolmogorov-Smirnov distance of the negative score distributions. OFFSET-FREE if (|AUC difference| <= 0.02 or its interval includes 0) and KS <= 0.05.
  failure    from the saved scores of E-034: the 100 highest-scoring negatives and 100 lowest-scoring positives per configuration C cell, group statistics only (no identifier), as in E-032.
  report     the stability table (E-028 development out of fold, E-028 validation, E-034 test; difference, interval, positives side by side, descriptive, no pooled inference) and the report file.

Needs the go string, the primary result files, a clean tree and a HEAD that descends from the commit tagged rqa-locked-test-protocol. Logged once to results/rqa_test_secondary_log.csv.

    python scripts/rqa_test_secondary.py --part variants|offset|failure|report --go RUN-RQA-SECONDARY-ANALYSES [--no-log] [--out FILE]
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from sklearn.metrics import average_precision_score

sys.path.insert(0, str(Path(__file__).parent))
import rqa_failure_analysis as fa  # noqa: E402
import rqa_locked_test_run as rr  # noqa: E402
from model_dev_read import baseline_scores  # noqa: E402

from wallet_linking import config  # noqa: E402
from wallet_linking.baselines import b2  # noqa: E402
from wallet_linking.eval import explog, heldout, matching  # noqa: E402
from wallet_linking.eval import pairfeatures as pf  # noqa: E402
from wallet_linking.eval.pairsets import SIGNALS, TEST_PREP_TOKEN, PairSets, auc_rank, components, metrics  # noqa: E402

GO = "RUN-RQA-SECONDARY-ANALYSES"
D = config.REPO_ROOT / "data" / "derived"
OUT_DEFAULT = config.REPO_ROOT / "results" / "rqa_test_secondary.md"
VARIANTS = ["5", "1", "3", "10", "1t", "3t", "5t", "10t"]      # floor, 't' = template filter on; "5" is the primary
REPS_VARIANT, REPS_OFFSET = 500, 200
OFFSETS = {"primary (0 and 15)": (0, 15), "0 only": (0,), "15 only": (15,), "7 (unseen)": (7,), "22 (unseen)": (22,)}
OFFSET_CELLS = [("C:funder", "funder"), ("C:transfer", "transfer"), ("C:bundle", "bundle"), ("C:swap", "swap")]
T0 = time.time()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def git(*a) -> str:
    return subprocess.run(["git", *a], capture_output=True, text=True, cwd=config.REPO_ROOT).stdout.strip()


def refuse(msg: str) -> None:
    sys.exit(f"refusing: these are the secondary analyses of the RQ-a locked test (docs/RQA_LOCKED_TEST_PROTOCOL.md section 6, E-036); {msg}")


def tag(v: str) -> str:
    return "" if v == "5" else f"_f{v}"


def build_variant(floor: int, tpl: bool, sd: tuple) -> pd.DataFrame:
    """the test-window pair table of a variant, features included: the code of rqa_locked_test_run.build_pairs with the variant's floor and template setting"""
    ps = PairSets("test", log, test_token=TEST_PREP_TOKEN)
    v = ps.variant(floor, tpl)
    parts = []
    for s in SIGNALS:
        p, _ = v.pos[s]
        neg, _ = ps.sample_negatives(v, s, 10)
        parts += [pd.DataFrame({"signal": s, "label": 1, "ia": p[:, 0], "ib": p[:, 1]}), pd.DataFrame({"signal": s, "label": 0, "ia": neg[:, 0], "ib": neg[:, 1]})]
    T = pd.concat(parts, ignore_index=True)
    U = T[["ia", "ib"]].drop_duplicates().sort_values(["ia", "ib"]).reset_index(drop=True)
    pairs = U.to_numpy()
    pf.build_support(ps, np.unique(pairs.ravel()))
    F = pf.compute(ps.con, pairs, v.act, sd)
    variants = {f"A_{s}": pf.allowed_signals("A", s) for s in SIGNALS}
    variants["B_tier1"] = pf.allowed_signals("B_tier1", "x")
    for name, allowed in variants.items():
        gg = pf.edge_graph_features(ps.con, pairs, allowed)
        F[f"G05__{name}"], F[f"G06__{name}"] = gg["G05"].to_numpy(), gg["G06"].to_numpy()
    M = T.merge(pd.concat([U, F], axis=1), on=["ia", "ib"], how="left")
    M["key"] = M["ia"].to_numpy(np.int64) * 4294967296 + M["ib"].to_numpy(np.int64)
    return M


def guards(args) -> None:
    if args.go != GO:
        refuse(f"it needs --go {GO}.")
    for f in (rr.OUT_DEFAULT, explog.RQA_TEST_RUN_LOG_PATH):
        if not f.exists():
            refuse(f"the primary result {f.name} does not exist: the secondary analyses come after it.")
    dirty = [ln for ln in git("status", "--porcelain").splitlines() if "results/rqa_test_secondary" not in ln]   # the parts of this very analysis leave their own outputs untracked
    if dirty:
        refuse("the working tree is not clean.")
    tag_commit = git("rev-list", "-n", "1", rr.TAG)
    if not tag_commit or subprocess.run(["git", "merge-base", "--is-ancestor", tag_commit, "HEAD"], cwd=config.REPO_ROOT).returncode != 0:
        refuse(f"HEAD does not descend from the commit tagged {rr.TAG}.")
    if not args.no_log and explog.RQA_TEST_SEC_LOG_PATH.exists():
        done = {json.loads(r)["part"] for r in pd.read_csv(explog.RQA_TEST_SEC_LOG_PATH)["params"] if "part" in r}
        if args.part in done:
            refuse(f"part {args.part} was already logged (results/rqa_test_secondary_log.csv).")


def load_dev():
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    sdd = rd("verify_pf_sd.parquet")
    return rd, (float(sdd["sd_ln_act"][0]), float(sdd["sd_size"][0]))


def part_variants(record) -> None:
    rd, sd = load_dev()
    choice = rr.frozen_choice()
    saved = duckdb.connect().execute(f"select * from read_parquet('{(D / 'verify_rqa_run_scores_test.parquet').as_posix()}')").df().set_index(["cell", "key"])["b2"]
    rows, repro, score_rows = [], {}, []
    for var in VARIANTS:
        floor, tpl = int(var.rstrip("t")), var.endswith("t")
        Md = rd(f"verify_pf_pairs{tag(var)}.parquet")
        Md["key"] = Md["ia"].to_numpy(np.int64) * 4294967296 + Md["ib"].to_numpy(np.int64)
        Mt = build_variant(floor, tpl, sd)
        duckdb.connect().execute("copy (select * from Mt) to '" + (D / f"verify_rqa_sec_variant_pairs_{var}.parquet").as_posix() + "' (format parquet)")   # for the independent verification (git-ignored)
        log(f"variant {var}: {len(Md):,} development rows, {len(Mt):,} test rows")
        for cell in heldout.cells():
            cols = heldout.columns(cell)
            dd = Md[Md["signal"].isin(cell["train"])].drop_duplicates("key").reset_index(drop=True)
            tp = Mt[Mt["signal"].isin(cell["eval"])].drop_duplicates("key").reset_index(drop=True)
            g = choice[cell["name"]]
            m = b2.fit(dd[cols].to_numpy(float), dd["label"].to_numpy(), b2.GRID[g], matching.cell_seed("b2val", cell["name"], g))
            tp["b2"] = b2.score(m, tp[cols].to_numpy(float))
            if var == "5":
                s = saved.loc[cell["name"]]
                diff = float(np.abs(tp["b2"].to_numpy() - s.reindex(tp["key"]).to_numpy()).max())
                repro[cell["name"]] = diff
                assert diff < 1e-6, f"the primary variant does not reproduce the E-034 scores in {cell['name']} (max difference {diff})"
            sc = tp.set_index("key")["b2"]
            score_rows.append(pd.DataFrame({"variant": var, "cell": cell["name"], "key": tp["key"], "b2": tp["b2"]}))
            for sg in cell["eval"]:
                E = Mt[Mt["signal"] == sg].copy()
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
                    d_pr, d_auc = rr.boot(yy, allsc["B2"], allsc[best], pc, matching.cell_seed("rqa_test_sens", cell["name"], sg, subset), REPS_VARIANT)
                    row = {"variant": var, "cell": cell["name"], "eval": sg, "subset": subset, "n_pos": int(yy.sum()), "n_neg": int((yy == 0).sum()), "best_baseline": best, "auprc_b2": mt["B2"]["auprc"],
                           "auprc_best": mt[best]["auprc"], "auc_b2": mt["B2"]["auc"], "auc_best": mt[best]["auc"], "d_auprc": mt["B2"]["auprc"] - mt[best]["auprc"],
                           "lo": float(np.percentile(d_pr, 2.5)), "hi": float(np.percentile(d_pr, 97.5)), "d_auc": mt["B2"]["auc"] - mt[best]["auc"],
                           "alo": float(np.percentile(d_auc, 2.5)), "ahi": float(np.percentile(d_auc, 97.5)), "chosen_grid": g}
                    rows.append(row)
                    record("rqa_test_secondary.py", "test", "variant_cell", {"part": "variants", "variant": var, "cell": cell["name"], "eval": sg, "subset": subset},
                           {k: (round(v, 4) if isinstance(v, float) else v) for k, v in row.items() if k in ("n_pos", "n_neg", "best_baseline", "auprc_b2", "auprc_best", "d_auprc", "lo", "hi", "auc_b2", "auc_best")})
        log(f"variant {var} done")
    SC = pd.concat(score_rows, ignore_index=True)
    duckdb.connect().execute("copy (select * from SC) to '" + (D / "verify_rqa_sec_variant_scores.parquet").as_posix() + "' (format parquet)")
    R = pd.DataFrame(rows)
    out = {"rows": json.loads(R.to_json(orient="records")), "repro_max_abs_diff": repro}
    (D / "verify_rqa_sec_variants.json").write_text(json.dumps(out), encoding="utf-8")
    record("rqa_test_secondary.py", "test", "variants_reproduction", {"part": "variants"}, {"max_abs_diff_primary_scores": max(repro.values())})


def part_offset(record) -> None:
    rd, sd = load_dev()
    choice = rr.frozen_choice()
    ps = PairSets("test", log, test_token=TEST_PREP_TOKEN)
    v5 = ps.variant(5, False)
    pos = {s: v5.pos[s][0] for s in SIGNALS}
    neg = {}
    for name, off in OFFSETS.items():
        vo = v5 if off == (0, 15) else ps.variant(5, False, offsets=off)
        for s in SIGNALS:
            n, short = ps.sample_negatives(vo, s, 10)
            neg[(name, s)] = n
            log(f"{name} / {s}: {len(n):,} negatives (short by {short:,})")
    allp = np.vstack([pos[s] for s in SIGNALS] + list(neg.values()))
    pairs = np.unique(allp, axis=0)
    pf.build_support(ps, np.unique(pairs.ravel()))
    F = pf.compute(ps.con, pairs, v5.act, sd)
    F["ia"], F["ib"] = pairs[:, 0], pairs[:, 1]
    F["key"] = F["ia"].to_numpy(np.int64) * 4294967296 + F["ib"].to_numpy(np.int64)
    Fi = F.set_index("key")
    Md = rd("verify_pf_pairs.parquet")
    Md["key"] = Md["ia"].to_numpy(np.int64) * 4294967296 + Md["ib"].to_numpy(np.int64)
    cells = {c["name"]: c for c in heldout.cells()}
    rows, score_rows = [], []
    for cname, sg in OFFSET_CELLS:
        cell = cells[cname]
        cols = heldout.columns(cell)
        dd = Md[Md["signal"].isin(cell["train"])].drop_duplicates("key").reset_index(drop=True)
        g = choice[cname]
        m = b2.fit(dd[cols].to_numpy(float), dd["label"].to_numpy(), b2.GRID[g], matching.cell_seed("b2val", cname, g))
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
                rng = np.random.default_rng(matching.cell_seed("rqa_test_offset", cname, name))
                vals = []
                for _ in range(REPS_OFFSET):
                    pick = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
                    vals.append(auc_rank(scores["positives"][pick], ng[rng.integers(0, len(ng), len(ng))]) - auc_rank(scores["positives"][pick], base_neg[rng.integers(0, len(base_neg), len(base_neg))]))
                d, lo, hi = auc - auc_rank(scores["positives"], base_neg), float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))
                ks = float(ks_2samp(ng, base_neg).statistic)
            free = bool(name == "primary (0 and 15)" or ((abs(d) <= 0.02 or lo <= 0 <= hi) and ks <= 0.05))
            row = {"cell": cname, "set": name, "n_pos": int(len(scores["positives"])), "n_neg": int(len(ng)), "auc": float(auc), "auprc": auprc, "d_auc": float(d), "lo": lo, "hi": hi, "ks": ks,
                   "median_neg_score": float(np.median(ng)), "q99_neg_score": float(np.quantile(ng, 0.99)), "offset_free": free}
            rows.append(row)
            record("rqa_test_secondary.py", "test", "offset_cell", {"part": "offset", "cell": cname, "set": name}, {k_: (round(v_, 4) if isinstance(v_, float) else v_) for k_, v_ in row.items() if k_ not in ("cell", "set")})
        log(f"{cname} done")
    SO = pd.concat(score_rows, ignore_index=True)
    duckdb.connect().execute("copy (select * from SO) to '" + (D / "verify_rqa_sec_offset_scores.parquet").as_posix() + "' (format parquet)")
    (D / "verify_rqa_sec_offset.json").write_text(json.dumps({"rows": rows}), encoding="utf-8")


def part_failure(record) -> None:
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    Mt, S = rd("verify_rqa_run_pairs_test.parquet"), rd("verify_rqa_run_scores_test.parquet")
    Mt["key"] = Mt["ia"].to_numpy(np.int64) * 4294967296 + Mt["ib"].to_numpy(np.int64)
    out = []
    for cell, sg in fa.CELLS:
        s = S[S["cell"] == cell].set_index("key")["b2"]
        E = Mt[Mt["signal"] == sg].copy()
        E = E[E["key"].isin(s.index)]
        E["b2"] = s.loc[E["key"]].to_numpy()
        neg, pos = E[E["label"] == 0], E[E["label"] == 1]
        top_neg = neg.sort_values(["b2", "key"], ascending=[False, True]).head(fa.N)
        low_pos = pos.sort_values(["b2", "key"], ascending=[True, True]).head(fa.N)
        cols = {"top-100 negatives": fa.stats(top_neg), "all negatives": fa.stats(neg), "bottom-100 positives": fa.stats(low_pos), "all positives": fa.stats(pos)}
        out.append({"cell": cell, "signal": sg, "groups": cols})
        for gname, c in cols.items():
            record("rqa_test_secondary.py", "test", "group_statistics", {"part": "failure", "cell": cell, "group": gname}, {k: (round(v, 4) if isinstance(v, float) else v) for k, v in c.items()})
    (D / "verify_rqa_sec_failure.json").write_text(json.dumps({"cells": out}), encoding="utf-8")


def stability_rows() -> pd.DataFrame:
    """difference, interval and positives per window from the three logs (the logged 4-decimal values)"""
    def load(path, script, test):
        d = pd.read_csv(path)
        d = d[(d["script"] == script) & (d["test"] == test)]
        out = []
        for p, r in zip(d["params"], d["result"]):
            p, r = json.loads(p), json.loads(r)
            if p["subset"] in ("full", "restricted"):
                out.append({"cell": p["cell"], "eval": p["eval"], "subset": p["subset"], "d": r["d_auprc"], "lo": r["ci"][0], "hi": r["ci"][1], "n_pos": r["n_pos"]})
        return pd.DataFrame(out)
    R = config.REPO_ROOT / "results"
    dev, val, tst = (load(R / "exploration_log.csv", "model_dev_read.py", "model_cell"), load(R / "rqa_validation_log.csv", "model_val_read.py", "model_cell"),
                     load(explog.RQA_TEST_RUN_LOG_PATH, "rqa_locked_test_run.py", "cell_result"))
    k = ["cell", "eval", "subset"]
    M = dev.merge(val, on=k, how="outer", suffixes=("_dev", "_val")).merge(tst.rename(columns={c: c + "_test" for c in ("d", "lo", "hi", "n_pos")}), on=k, how="outer")
    return M.sort_values(k).reset_index(drop=True)


def part_report(record, out: Path) -> None:
    V = pd.DataFrame(json.loads((D / "verify_rqa_sec_variants.json").read_text())["rows"])
    repro = json.loads((D / "verify_rqa_sec_variants.json").read_text())["repro_max_abs_diff"]
    O = pd.DataFrame(json.loads((D / "verify_rqa_sec_offset.json").read_text())["rows"])
    FA = json.loads((D / "verify_rqa_sec_failure.json").read_text())["cells"]
    ST = stability_rows()
    if "skipped" not in V:
        V["skipped"] = False
    V["skipped"] = V["skipped"].fillna(False).astype(bool)
    skipped, V = V[V["skipped"]], V[~V["skipped"]].reset_index(drop=True)
    f3 = lambda x: f"{x:.3f}"
    vname = lambda v: "floor " + v.rstrip("t") + (", template filter on" if v.endswith("t") else "") + (" (primary)" if v == "5" else "")
    L = ["# RQ-a locked-test secondary analyses (E-036; locked-test window; EXPLORATORY, after the primary result)", "",
         "Generated by `scripts/rqa_test_secondary.py` (`docs/RQA_LOCKED_TEST_PROTOCOL.md` section 6, X-32). **None of these can change a class of E-034; no p-values; nothing re-chosen on the test window; B2 was fixed before the window was read.** "
         f"The primary variant is recomputed here and reproduces the E-034 scores (largest absolute difference {max(repro.values()):.1e}). Swap is contaminated by construction (X-27); configurations A and B carry inflated edge features (X-26).", "",
         "## 1. Activity floor and template filter (eight variants)", ""]
    for subset, title in (("full", "Full evaluation"), ("restricted", "Restricted evaluation (co-trading positives)")):
        for grp, cells in (("Configuration C (behaviour only)", [c for c in V["cell"].unique() if c.startswith("C:")]), ("Configurations A and B (edge features inflated, X-26)", [c for c in V["cell"].unique() if not c.startswith("C:")])):
            S = V[(V["subset"] == subset) & V["cell"].isin(cells)]
            if S.empty:
                continue
            L += [f"### {title}: {grp}: AUPRC difference B2 minus best baseline [95% CI] (AUC of B2)", "", "| cell, evaluated on | " + " | ".join(vname(v) for v in VARIANTS) + " |", "|---|" + "---|" * len(VARIANTS)]
            for (c, sg), g in S.groupby(["cell", "eval"], sort=False):
                cv = []
                for v in VARIANTS:
                    x = g[g["variant"] == v]
                    cv.append(f"{x['d_auprc'].iloc[0]:+.3f} [{x['lo'].iloc[0]:+.3f}, {x['hi'].iloc[0]:+.3f}] ({f3(x['auc_b2'].iloc[0])})" if len(x) else "n/a")
                L.append(f"| {c}, {sg} | " + " | ".join(cv) + " |")
            L.append("")
    L += ["### Sample sizes (full evaluation: positives / negatives)", "", "| cell, evaluated on | " + " | ".join(vname(v) for v in VARIANTS) + " |", "|---|" + "---|" * len(VARIANTS)]
    for (c, sg), g in V[V["subset"] == "full"].groupby(["cell", "eval"], sort=False):
        L.append(f"| {c}, {sg} | " + " | ".join((lambda x: f"{x['n_pos'].iloc[0]:,} / {x['n_neg'].iloc[0]:,}" if len(x) else "n/a")(g[g["variant"] == v]) for v in VARIANTS) + " |")
    L += ["", "### Verdict by the rule of E-030 (full evaluation, configuration C; swap excluded)", "", "| cell | primary difference | smallest lower bound | smallest and largest ratio to the primary | verdict |", "|---|---|---|---|---|"]
    for cell in ("C:funder", "C:transfer", "C:bundle"):
        g = V[(V["cell"] == cell) & (V["subset"] == "full")]
        if g.empty or "5" not in set(g["variant"]):
            continue
        prim = float(g[g["variant"] == "5"]["d_auprc"].iloc[0])
        ratio = g["d_auprc"] / prim
        ok = bool((g["lo"] > 0).all() and (ratio >= 0.5).all() and (ratio <= 2.0).all())
        L.append(f"| {cell} | {prim:+.3f} | {g['lo'].min():+.3f} | {ratio.min():.2f} and {ratio.max():.2f} | {'STABLE' if ok else 'FRAGILE'} |")
        record("rqa_test_secondary.py", "test", "variants_verdict", {"part": "report", "cell": cell}, {"stable": ok, "primary_d_auprc": round(prim, 4), "min_lo": round(float(g["lo"].min()), 4), "min_ratio": round(float(ratio.min()), 3), "max_ratio": round(float(ratio.max()), 3)})
    if len(skipped):
        L += ["", "Cells with fewer than 20 pairs of a class (not tabulated): " + "; ".join(f"{vname(r.variant)}, {r.cell}, {r.eval}, {r.subset} ({r.n_pos}/{r.n_neg})" for r in skipped.itertuples())]
    L += ["", "## 2. Bucket offset of the negatives (configuration C; E-031's rule)", "",
          "B2 of each cell (trained on the primary development pairs) scores the primary test positives against negatives drawn at other 30-second bucket offsets, 7 s and 22 s never used in training. Offset-free if (|AUC difference| <= 0.02 or the paired 95% interval includes 0) and KS distance <= 0.05.", ""]
    for cname, sg in OFFSET_CELLS:
        L += [f"### {cname}", "", "| negatives from offset | negatives | AUC | AUC minus primary [95% CI] | AUPRC at 10:1 | KS distance to primary negatives | median negative score | 99th percentile | offset-free |", "|---|---|---|---|---|---|---|---|---|"]
        for r in O[O["cell"] == cname].itertuples():
            L.append(f"| {r.set} | {r.n_neg:,} | {f3(r.auc)} | {r.d_auc:+.3f} [{r.lo:+.3f}, {r.hi:+.3f}] | {f3(r.auprc)} | {f3(r.ks)} | {r.median_neg_score:.2f} | {r.q99_neg_score:.2f} | {'yes' if r.offset_free else 'NO'} |")
        L.append("")
    verdict = bool(O["offset_free"].all())
    record("rqa_test_secondary.py", "test", "offset_verdict", {"part": "report", "rule": "offset-free"}, {"all_offset_free": verdict, "cells_not_free": sorted(set(O.loc[~O["offset_free"], "cell"]))})
    L += [f"**Verdict by the rule: {'OFFSET-FREE in every cell and offset set' if verdict else 'OFFSET DEPENDENCE in: ' + ', '.join(sorted(set(O.loc[~O['offset_free'], 'cell'])))}.**", "",
          "## 3. Failure analysis (configuration C; group statistics only; no identifier)", "",
          f"The {fa.N} highest-scoring negatives and the {fa.N} lowest-scoring positives of each cell against all negatives and all positives of the same cell (scores of E-034; ties broken by pair key).", ""]
    for c in FA:
        cols = c["groups"]
        L += [f"### {c['cell']}{' (labelled case, contaminated)' if c['signal'] == 'swap' else ''}", "", "| statistic | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
        for k in cols["all negatives"]:
            fmt = (lambda x: f"{x:,.0f}") if k == "pairs" else (lambda x: f"{x:.1%}") if k.startswith("share") else (lambda x: f"{x:.3f}")
            L.append(f"| {k} | " + " | ".join(fmt(g[k]) for g in cols.values()) + " |")
        L.append("")
    L += ["## 4. Stability across windows (AUPRC difference B2 minus best label-free baseline, [95% CI], positives; descriptive, no pooled inference)", "",
          "Development numbers are out of fold at a negative ratio of about 3:1 (X-25), validation and test are 10:1: compare the differences against the baseline, not the AUPRC levels. "
          "Interval values are the logged 4-decimal values.", "", "| cell, evaluated on, subset | development | validation | locked test |", "|---|---|---|---|"]
    cell4 = lambda r, w: (f"{r['d_' + w]:+.3f} [{r['lo_' + w]:+.3f}, {r['hi_' + w]:+.3f}] ({int(r['n_pos_' + w]):,})" if pd.notna(r.get("d_" + w)) else "n/a")
    for _, r in ST.iterrows():
        L.append(f"| {r['cell']}, {r['eval']}, {r['subset']} | {cell4(r, 'dev')} | {cell4(r, 'val')} | {cell4(r, 'test')} |")
    L += ["", f"**Log:** `results/rqa_test_secondary_log.csv` holds {explog.count(explog.RQA_TEST_SEC_LOG_PATH) if explog.RQA_TEST_SEC_LOG_PATH.exists() else 0} rows.", "",
          "## How to read this", "",
          "- STABLE means the gain over activity-and-size similarity does not depend on the floor or the template filter within the stated tolerance; FRAGILE restricts the claim to the variants where it holds.",
          "- Offset-free means neither the score nor its separation of positives from co-trader negatives depends on which 30-second buckets produced the negatives. A failure would be a sampler artefact: a limitation (new deviation), never a reason to change the sampler.",
          "- Highest-scoring negatives that look like the positives on activity, trade size and hour-of-day profile are co-traders that behave like linked pairs, either unlinked or linked by something the signals do not record: a limit of the proxy labels.",
          "- The primary classes (E-034) are not touched by anything here."]
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    ST.to_json(D / "verify_rqa_sec_stability.json", orient="records")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--part", choices=["variants", "offset", "failure", "report"], required=True)
    ap.add_argument("--go", default="")
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--out", type=Path, default=OUT_DEFAULT)
    args = ap.parse_args()
    guards(args)
    if args.part == "report" and not args.no_log and args.out.resolve() == OUT_DEFAULT.resolve() and OUT_DEFAULT.exists():
        refuse("results/rqa_test_secondary.md already exists.")
    if args.no_log and args.out.resolve() == OUT_DEFAULT.resolve():
        refuse("a replay (--no-log) needs a different --out.")
    record = (lambda *a, **k: None) if args.no_log else (lambda *a, **k: explog.log_test(*a, **k, path=explog.RQA_TEST_SEC_LOG_PATH))
    {"variants": lambda: part_variants(record), "offset": lambda: part_offset(record), "failure": lambda: part_failure(record), "report": lambda: part_report(record, args.out)}[args.part]()
    log(f"part {args.part} done")


if __name__ == "__main__":
    main()
