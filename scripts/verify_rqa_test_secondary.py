"""Independent check of the RQ-a locked-test secondary analyses (E-036; scripts/rqa_test_secondary.py).

    python scripts/verify_rqa_test_secondary.py [--quick] [--selftest]

Without calling the producing script's functions (the seed function of the project, eval/matching.cell_seed, and the independent helpers of scripts/verify_rqa_locked_test_run.py are shared):
  1. variants: the population of every variant's test pair table (activity floor respected, no deny-listed wallet, no template-flagged wallet in the 'template filter on' variants); the primary variant's
     pair table and B2 scores equal those of E-034 (keys, labels, scores to 1e-6);
  2. every variant row (36 or more per variant) is recomputed with sklearn from the saved pair tables and scores: positives, negatives, AUPRC and AUC of B2 and of the best of A0, S0, AS0, the best baseline,
     the difference (tolerance 1e-6); the bootstrap interval is re-implemented (same scheme and seed) for a sample of rows (all configuration C rows of three variants; --quick: the primary only);
  3. the verdicts are recomputed from the rows by the rule of E-030, and the logged variant rows equal the result rows (4 decimals);
  4. offset: AUC, AUPRC, AUC difference to the primary negatives, the KS distance, the bootstrap interval (re-implemented, same seed) and the offset-free rule are recomputed for every cell and offset set
     from the saved scores; no negative set contains a positive pair of its signal, no duplicate pairs, ratios 10:1 or the logged shortfall;
  5. failure analysis: the groups are rebuilt with numpy from the E-034 pairs and scores and every statistic is recomputed and compared with the logged rows;
  6. the stability table equals the logged numbers of the three logs read again here; the report contains no identifier-like string.
`--selftest` corrupts copies (200 B2 scores of a variant, an offset score set, a result row) and requires the checks to FAIL.
Not covered: the feature definitions (scripts/verify_pair_features.py), the model fit (determinism and the E-034 reproduction in 1).
"""
import contextlib
import csv
import io
import json
import re
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from sklearn.metrics import average_precision_score, roc_auc_score

sys.path.insert(0, str(Path(__file__).parent))
import verify_rqa_locked_test_run as v34  # noqa: E402  (independent helpers: auc, comp_labels, boot)

from wallet_linking import config  # noqa: E402
from wallet_linking.eval import explog, matching  # noqa: E402

D = config.REPO_ROOT / "data" / "derived"
VARIANTS = ["5", "1", "3", "10", "1t", "3t", "5t", "10t"]
K = 4294967296
FAILS: list[str] = []
OFFSETS = ["primary (0 and 15)", "0 only", "15 only", "7 (unseen)", "22 (unseen)"]


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def logrows(path, test, script):
    out = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["script"] == script and r["test"] == test:
                out.append((json.loads(r["params"]), json.loads(r["result"])))
    return out


def base_scores(S):
    nl = lambda x: np.where(np.isnan(x), -1e9, x)
    return {"A0": -S["P01"].to_numpy(), "S0": nl(-S["P05"].to_numpy()), "AS0": nl(-S["P09"].to_numpy()), "B2": S["b2"].to_numpy()}


def check_variants(rd, V, SC, pairs, quick):
    rows = [r for r in V["rows"] if not r.get("skipped")]
    wal = rd("verify_rqa_test_prep_wallets.parquet")
    addr = dict(zip(wal["wid"], wal["wallet"]))
    deny = set(rd("denylist_test.parquet")["wallet"])
    tpl = rd("templates_test.parquet")
    flagged = set(tpl.loc[tpl["flagged"], "wallet"])
    bad_floor = bad_deny = bad_tpl = 0
    for v in VARIANTS:
        M = pairs[v]
        floor = int(v.rstrip("t"))
        bad_floor += int((np.exp(M["P02"].to_numpy()) < floor - 1e-6).sum())
        used = {addr[x] for x in np.unique(np.r_[M["ia"].to_numpy(), M["ib"].to_numpy()])}
        bad_deny += len(used & deny)
        if v.endswith("t"):
            bad_tpl += len(used & flagged)
    check(bad_floor == 0, f"every pair of every variant respects its activity floor ({bad_floor} pairs below)")
    check(bad_deny == 0, f"no wallet of any variant is on the test window's deny-list ({bad_deny} wallets)")
    check(bad_tpl == 0, f"no wallet of a 'template filter on' variant is flagged by the template filter ({bad_tpl} wallets)")
    # primary variant equals E-034
    P34, S34 = rd("verify_rqa_run_pairs_test.parquet"), rd("verify_rqa_run_scores_test.parquet")
    k34 = set(zip(P34["signal"], P34["label"], P34["ia"].astype(np.int64), P34["ib"].astype(np.int64)))
    kp = set(zip(pairs["5"]["signal"], pairs["5"]["label"], pairs["5"]["ia"].astype(np.int64), pairs["5"]["ib"].astype(np.int64)))
    check(k34 == kp, f"the primary variant's pair table equals E-034's ({len(kp):,} rows)")
    a = SC[SC["variant"] == "5"].set_index(["cell", "key"])["b2"]
    b = S34.set_index(["cell", "key"])["b2"]
    common = a.index.intersection(b.index)
    check(len(common) == len(a) == len(b) and float(np.abs(a.loc[common].to_numpy() - b.loc[common].to_numpy()).max()) < 1e-6, f"the primary variant's B2 scores equal E-034's to 1e-6 ({len(common):,} cell-pairs)")
    # metrics for every row
    bad_n = bad_m = bad_best = 0
    cache = {}
    for r in rows:
        key = (r["variant"], r["cell"], r["eval"], r["subset"])
        M = pairs[r["variant"]]
        sc = SC[(SC["variant"] == r["variant"]) & (SC["cell"] == r["cell"])].set_index("key")["b2"]
        E = M[M["signal"] == r["eval"]].copy()
        E["b2"] = sc.reindex(E["key"]).to_numpy()
        S = E if r["subset"] == "full" else E[(E["label"] == 0) | (E["qualifying_excluded"] > 0)]
        y = S["label"].to_numpy()
        bad_n += int(y.sum() != r["n_pos"] or (y == 0).sum() != r["n_neg"])
        bs = base_scores(S)
        ap = {k: average_precision_score(y, s) for k, s in bs.items()}
        au = {k: roc_auc_score(y, s) for k, s in bs.items()}
        best = max(["A0", "S0", "AS0"], key=lambda k: ap[k])
        bad_best += int(best != r["best_baseline"])
        bad_m += int(any(abs(x - r[f]) > 1e-6 for x, f in ((ap["B2"], "auprc_b2"), (ap[best], "auprc_best"), (au["B2"], "auc_b2"), (au[best], "auc_best"), (ap["B2"] - ap[best], "d_auprc"))))
        cache[key] = (S, y, bs, best)
    check(bad_n == 0, f"positives and negatives of every variant row recomputed ({len(rows)} rows, {bad_n} mismatches)")
    check(bad_best == 0, f"the best baseline of every row recomputed ({bad_best} mismatches)")
    check(bad_m == 0, f"AUPRC, AUC and the difference recomputed with sklearn for every variant row (tolerance 1e-6; {bad_m} mismatches)")
    # bootstrap sample
    pick = [r for r in rows if r["cell"].startswith("C:") and r["eval"] != "swap" and (r["variant"] == "5" if quick else r["variant"] in ("5", "1", "10t"))]
    bad_b = 0
    for r in pick:
        S, y, bs, best = cache[(r["variant"], r["cell"], r["eval"], r["subset"])]
        comp = v34.comp_labels(S.loc[S["label"] == 1, ["ia", "ib"]].to_numpy())
        d = v34.boot(y, bs["B2"], bs[best], comp, matching.cell_seed("rqa_test_sens", r["cell"], r["eval"], r["subset"]), 500)
        bad_b += int(abs(np.percentile(d, 2.5) - r["lo"]) > 1e-6 or abs(np.percentile(d, 97.5) - r["hi"]) > 1e-6)
    check(bad_b == 0, f"bootstrap intervals re-implemented for {len(pick)} variant rows ({bad_b} mismatches)")
    # verdicts and log
    R = pd.DataFrame(rows)
    verdict = {}
    for cell in ("C:funder", "C:transfer", "C:bundle"):
        g = R[(R["cell"] == cell) & (R["subset"] == "full")]
        prim = float(g[g["variant"] == "5"]["d_auprc"].iloc[0])
        ratio = g["d_auprc"] / prim
        verdict[cell] = bool((g["lo"] > 0).all() and (ratio >= 0.5).all() and (ratio <= 2.0).all())
    logv = {p["cell"]: r["stable"] for p, r in logrows(explog.RQA_TEST_SEC_LOG_PATH, "variants_verdict", "rqa_test_secondary.py")} if explog.RQA_TEST_SEC_LOG_PATH.exists() else {}
    check(not logv or logv == verdict, f"the logged verdicts equal the rule applied to the rows {verdict}")
    logged = {(p["variant"], p["cell"], p["eval"], p["subset"]): r for p, r in logrows(explog.RQA_TEST_SEC_LOG_PATH, "variant_cell", "rqa_test_secondary.py")} if explog.RQA_TEST_SEC_LOG_PATH.exists() else {}
    bad_l = sum(1 for r in rows if logged and (abs(logged[(r["variant"], r["cell"], r["eval"], r["subset"])]["d_auprc"] - r["d_auprc"]) > 6e-5))
    check(not logged or (len(logged) == len(rows) and bad_l == 0), f"the logged variant rows equal the result rows ({len(logged)} logged, {len(rows)} rows, {bad_l} mismatches)")


def check_offset(rd, O, SO, quick):
    rows = O["rows"]
    bad = bad_free = bad_b = bad_dup = bad_overlap = bad_ratio = 0
    n_boot = 0
    for r in rows:
        S = SO[(SO["cell"] == r["cell"])]
        pos = S[S["set"] == "positives"]
        ng = S[S["set"] == r["set"]]
        base = S[S["set"] == "primary (0 and 15)"]["score"].to_numpy()
        a_pos, a_neg = pos["score"].to_numpy(), ng["score"].to_numpy()
        y = np.r_[np.ones(len(a_pos)), np.zeros(len(a_neg))]
        auc_ = roc_auc_score(y, np.r_[a_pos, a_neg])
        ap_ = average_precision_score(y, np.r_[a_pos, a_neg])
        d = auc_ - roc_auc_score(np.r_[np.ones(len(a_pos)), np.zeros(len(base))], np.r_[a_pos, base]) if r["set"] != "primary (0 and 15)" else 0.0
        ks = float(ks_2samp(a_neg, base).statistic) if r["set"] != "primary (0 and 15)" else 0.0
        bad += int(any(abs(x - r[f]) > 1e-6 for x, f in ((auc_, "auc"), (ap_, "auprc"), (d, "d_auc"), (ks, "ks"))) or len(a_neg) != r["n_neg"] or len(a_pos) != r["n_pos"])
        free = bool(r["set"] == "primary (0 and 15)" or ((abs(d) <= 0.02 or r["lo"] <= 0 <= r["hi"]) and ks <= 0.05))
        bad_free += int(free != r["offset_free"])
        bad_dup += int(ng.duplicated(["ia", "ib"]).any())
        pk = set(zip(pos["ia"].astype(np.int64), pos["ib"].astype(np.int64)))
        bad_overlap += int(any(t in pk for t in zip(ng["ia"].astype(np.int64), ng["ib"].astype(np.int64))))
        bad_ratio += int(len(a_neg) > 10 * len(a_pos))
        if r["set"] != "primary (0 and 15)" and (not quick or r["cell"] == "C:transfer"):
            comp = v34.comp_labels(pos[["ia", "ib"]].to_numpy())
            order = pd.Series(np.arange(len(a_pos))).groupby(comp).apply(np.asarray).tolist()
            rng = np.random.default_rng(matching.cell_seed("rqa_test_offset", r["cell"], r["set"]))
            vals = []
            for _ in range(200):
                p = np.concatenate([order[i] for i in rng.integers(0, len(order), len(order))])
                n1 = a_neg[rng.integers(0, len(a_neg), len(a_neg))]
                n2 = base[rng.integers(0, len(base), len(base))]
                vals.append(v34.auc(a_pos[p], n1) - v34.auc(a_pos[p], n2))
            n_boot += 1
            bad_b += int(abs(np.percentile(vals, 2.5) - r["lo"]) > 1e-6 or abs(np.percentile(vals, 97.5) - r["hi"]) > 1e-6)
    check(bad == 0, f"AUC, AUPRC, AUC difference, KS distance and sizes recomputed for {len(rows)} offset rows ({bad} mismatches)")
    check(bad_free == 0, f"the offset-free rule recomputed for every row ({bad_free} mismatches)")
    check(bad_b == 0, f"offset bootstrap intervals re-implemented for {n_boot} rows ({bad_b} mismatches)")
    check(bad_dup == 0 and bad_overlap == 0 and bad_ratio == 0, f"no negative set has duplicate pairs ({bad_dup}), contains a positive pair of its signal ({bad_overlap}) or exceeds 10:1 ({bad_ratio})")
    logged = {(p["cell"], p["set"]): r for p, r in logrows(explog.RQA_TEST_SEC_LOG_PATH, "offset_cell", "rqa_test_secondary.py")} if explog.RQA_TEST_SEC_LOG_PATH.exists() else {}
    bad_l = sum(1 for r in rows if logged and abs(logged[(r["cell"], r["set"])]["auc"] - r["auc"]) > 6e-5)
    check(not logged or (len(logged) == len(rows) and bad_l == 0), f"the logged offset rows equal the result rows ({len(logged)} logged, {bad_l} mismatches)")


def check_failure(rd):
    Mv, S3 = rd("verify_rqa_run_pairs_test.parquet"), rd("verify_rqa_run_scores_test.parquet")
    key = Mv["ia"].to_numpy(np.int64) * K + Mv["ib"].to_numpy(np.int64)
    last = {(p["cell"], p["group"]): r for p, r in logrows(explog.RQA_TEST_SEC_LOG_PATH, "group_statistics", "rqa_test_secondary.py")}
    check(len(last) == 16, f"16 logged group_statistics rows found ({len(last)})")
    bad_size = bad_order = bad_val = 0
    for cell, sg in (("C:funder", "funder"), ("C:transfer", "transfer"), ("C:bundle", "bundle"), ("C:swap", "swap")):
        sc = S3[S3["cell"] == cell]
        score_of = dict(zip(sc["key"], sc["b2"]))
        sel = np.nonzero((Mv["signal"].to_numpy() == sg) & np.isin(key, sc["key"].to_numpy()))[0]
        k, b = key[sel], np.array([score_of[x] for x in key[sel]])
        y = Mv["label"].to_numpy()[sel]
        groups = {}
        for name, lab, desc in (("top-100 negatives", 0, True), ("bottom-100 positives", 1, False)):
            idx = np.nonzero(y == lab)[0]
            order = np.lexsort((k[idx], -b[idx] if desc else b[idx]))
            groups[name] = idx[order[:100]]
            rest = np.setdiff1d(idx, groups[name])
            bad_size += len(groups[name]) != 100
            bad_order += (b[groups[name]].min() < b[rest].max()) if desc else (b[groups[name]].max() > b[rest].min())
        groups["all negatives"], groups["all positives"] = np.nonzero(y == 0)[0], np.nonzero(y == 1)[0]
        for name, idx in groups.items():
            rows = sel[idx]
            g = {c: Mv[c].to_numpy(float)[rows] for c in ("qualifying_excluded", "P17", "P16", "P13", "P02", "P03", "P01", "P05", "P08", "P29")}
            exp = {"pairs": len(idx), "median B2 score": np.median(b[idx]), "share co-trading (qualifying token excluded)": np.mean(g["qualifying_excluded"] > 0),
                   "share with timing features defined (P17)": np.mean(~np.isnan(g["P17"])), "share with token-overlap z defined (P16)": np.mean(~np.isnan(g["P16"])),
                   "median shared tokens left (P13)": np.nanmedian(g["P13"]), "median activity of the less active wallet": np.nanmedian(np.exp(g["P02"])),
                   "median activity of the more active wallet": np.nanmedian(np.exp(g["P03"])), "median absolute log activity ratio (P01)": np.nanmedian(g["P01"]),
                   "median absolute difference of median log spend (P05)": np.nanmedian(g["P05"]), "share with identical IQR of log spend": np.mean(np.abs(g["P08"]) < 1e-9),
                   "median hour-of-day cosine (P29)": np.nanmedian(g["P29"]), "share with hour-of-day cosine above 0.999": np.mean(g["P29"] > 0.999)}
            got = last.get((cell, name), {})
            bad_val += sum(abs(float(exp[k_]) - float(got.get(k_, 1e9))) > 1e-3 for k_ in exp)
    check(bad_size == 0, f"every extreme group has 100 pairs ({bad_size} do not)")
    check(bad_order == 0, f"the top-negative groups hold the highest scores among negatives and the bottom-positive groups the lowest among positives ({bad_order} violations)")
    check(bad_val == 0, f"every logged group statistic recomputed in numpy ({bad_val} mismatching values)")


def check_stability_and_report():
    R = config.REPO_ROOT / "results"
    ST = pd.DataFrame(json.loads((D / "verify_rqa_sec_stability.json").read_text()))
    srcs = {"dev": (R / "exploration_log.csv", "model_dev_read.py", "model_cell"), "val": (R / "rqa_validation_log.csv", "model_val_read.py", "model_cell"),
            "test": (explog.RQA_TEST_RUN_LOG_PATH, "rqa_locked_test_run.py", "cell_result")}
    bad = n = 0
    for w, (path, script, test) in srcs.items():
        for p, r in logrows(path, test, script):
            if p["subset"] not in ("full", "restricted"):
                continue
            row = ST[(ST["cell"] == p["cell"]) & (ST["eval"] == p["eval"]) & (ST["subset"] == p["subset"])]
            n += 1
            bad += int(len(row) != 1 or abs(row[f"d_{w}"].iloc[0] - r["d_auprc"]) > 1e-9 or abs(row[f"lo_{w}"].iloc[0] - r["ci"][0]) > 1e-9 or abs(row[f"hi_{w}"].iloc[0] - r["ci"][1]) > 1e-9)
    check(bad == 0 and n > 0, f"every logged difference of the three windows appears in the stability table unchanged ({n} rows, {bad} mismatches)")
    out = config.REPO_ROOT / "results" / "rqa_test_secondary.md"
    if out.exists():
        text = out.read_text(encoding="utf-8")
        check(not re.search(r"\d{15,}", text) and not re.search(r"[1-9A-HJ-NP-Za-km-z]{32,}", text), "the report contains no identifier-like string")


def run_checks(rd, V, O, SC, SO, pairs, quick, with_extra):
    check_variants(rd, V, SC, pairs, quick)
    check_offset(rd, O, SO, quick)
    if with_extra:
        check_failure(rd)
        check_stability_and_report()


def main() -> None:
    quick, selftest = "--quick" in sys.argv, "--selftest" in sys.argv
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    V, O = json.loads((D / "verify_rqa_sec_variants.json").read_text()), json.loads((D / "verify_rqa_sec_offset.json").read_text())
    SC, SO = rd("verify_rqa_sec_variant_scores.parquet"), rd("verify_rqa_sec_offset_scores.parquet")
    pairs = {v: rd(f"verify_rqa_sec_variant_pairs_{v}.parquet") for v in VARIANTS}
    if not selftest:
        run_checks(rd, V, O, SC, SO, pairs, quick, True)
        print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
        sys.exit(1 if FAILS else 0)
    cases = {}
    SC1 = SC.copy()
    idx = SC1[(SC1["variant"] == "3") & (SC1["cell"] == "C:funder")].index[:200]
    SC1.loc[idx, "b2"] = -SC1.loc[idx, "b2"].to_numpy()
    cases["200 B2 scores of variant 3 negated"] = (V, O, SC1, SO)
    SO1 = SO.copy()
    idx = SO1[(SO1["cell"] == "C:transfer") & (SO1["set"] == "7 (unseen)")].index[:500]
    SO1.loc[idx, "score"] = 0.5
    cases["500 offset scores edited"] = (V, O, SC, SO1)
    V2 = json.loads(json.dumps(V))
    V2["rows"][0]["d_auprc"] = V2["rows"][0]["d_auprc"] + 0.01
    cases["a variant row edited"] = (V2, O, SC, SO)
    for name, (v_, o_, sc_, so_) in cases.items():
        FAILS.clear()
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                run_checks(rd, v_, o_, sc_, so_, pairs, True, False)
            except Exception as ex:
                FAILS.append(f"exception {type(ex).__name__}")
        print(("DETECTED " if FAILS else "MISSED   ") + name + (f" ({len(FAILS)} check(s) failed)" if FAILS else ""))
        if not FAILS:
            sys.exit(1)
    print("\nSELFTEST PASSED: every corruption was detected")


if __name__ == "__main__":
    main()
