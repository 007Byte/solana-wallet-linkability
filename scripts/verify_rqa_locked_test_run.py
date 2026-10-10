"""Independent check of the RQ-a run script (E-034 / E-035; scripts/rqa_locked_test_run.py).

    python scripts/verify_rqa_locked_test_run.py --window val [--selftest]     # the dress rehearsal on validation (E-035)
    python scripts/verify_rqa_locked_test_run.py --window test                 # the locked-test run (E-034), after the run

Without calling the run script's functions (only the seed function of the project, eval/matching.cell_seed, is shared):
  1. the frozen choice of grid per cell equals the table of results/model_val_read.md and the saved choice file of E-028 step 2b;
  2. the pair table: validation = the saved E-028 pair table (keys equal, every feature equal to 1e-9, NaN where NaN); test = the preparation's pair table (E-033) and the preparation counts;
  3. the model scores: validation = the saved E-028 step 2b scores of the chosen configuration to 1e-6 (so the script trains and scores what was validated); every evaluated pair of every cell has a score;
  4. every logged metric (AUPRC, AUC, recall at 1% and 5% false-positive rate of B2, A0, S0, AS0, naive and B1; the best baseline; the differences) is recomputed with sklearn from the saved scores and features;
  5. the bootstrap is re-implemented here (same resampling scheme and seed) and the intervals and one-sided p-values are recomputed for every family cell (full and restricted), the token-cluster check, and a sample of the other rows;
  6. the Holm adjustment, the classes and the H2-by-signal verdict are recomputed from the p-values; (test) the logged rows equal the result file; the pair sets equal the preparation's.
`--selftest` corrupts copies (scores of 200 pairs, a p-value, the grid choice, a baseline feature) and requires the checks to FAIL.
Not covered: the feature definitions (scripts/verify_pair_features.py), the model fit (determinism and the E-028 reproduction in (3)), the window edges.
"""
import csv
import io
import contextlib
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy.stats import rankdata
from sklearn.metrics import average_precision_score, roc_auc_score

from wallet_linking import config
from wallet_linking.eval import explog, matching

D = config.REPO_ROOT / "data" / "derived"
K = 4294967296
FAILS: list[str] = []
FAMILY = [("C:funder", "funder"), ("C:transfer", "transfer"), ("C:bundle", "bundle"), ("A:funder", "funder"), ("A:transfer", "transfer"), ("A:bundle", "bundle"), ("B:tier1", "funder"), ("B:tier1", "transfer"), ("B:bundle", "bundle")]


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def auc(pos, neg):
    r = rankdata(np.r_[pos, neg])
    return (r[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def baselines(S):
    nl = lambda x: np.where(np.isnan(x), -1e9, x)
    return {"A0": -S["P01"].to_numpy(), "S0": nl(-S["P05"].to_numpy()), "AS0": nl(-S["P09"].to_numpy()), "naive P13": S["P13"].to_numpy(float), "B2": S["b2"].to_numpy(), "B1": S["b1"].to_numpy()}


def comp_labels(pairs):
    """connected components of the positive-pair graph (union-find), one label per pair (label of its first wallet)"""
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b in pairs:
        ra, rb = find(int(a)), find(int(b))
        if ra != rb:
            parent[ra] = rb
    roots = {}
    for a, b in pairs:
        for x in (int(a), int(b)):
            r = find(x)
            roots[r] = min(roots.get(r, x), x)
    return np.array([roots[find(int(a))] for a, _ in pairs])   # a component is labelled by its smallest wallet id, so components are ordered as in scipy's numbering (the resampling order matters for the draws)


def boot(y, sa, sb, comp, seed, reps, neg_clusters=None):
    rng = np.random.default_rng(seed)
    pos_idx, neg_idx = np.nonzero(y == 1)[0], np.nonzero(y == 0)[0]
    order = pd.Series(np.arange(len(pos_idx))).groupby(comp).apply(np.asarray).tolist()
    out = np.empty(reps)
    for r in range(reps):
        p = pos_idx[np.concatenate([order[i] for i in rng.integers(0, len(order), len(order))])]
        if neg_clusters is None:
            n = neg_idx[rng.integers(0, len(neg_idx), len(neg_idx))]
        else:
            n = neg_idx[np.concatenate([neg_clusters[i] for i in rng.integers(0, len(neg_clusters), len(neg_clusters))])]
        ix = np.r_[p, n]
        out[r] = average_precision_score(y[ix], sa[ix]) - average_precision_score(y[ix], sb[ix])
    return out


def run_checks(window: str, con, R: dict, Mt, O, Wt, Tk, quick: bool, full: bool) -> None:
    suf = "_val" if window == "val" else "_test"
    results = R["results"]
    # 1. frozen choice
    md = (config.REPO_ROOT / "results" / "model_val_read.md").read_text(encoding="utf-8").splitlines()
    on, tab = False, {}
    for line in md:
        if line.startswith("## Choice among"):
            on = True
        elif on and line.startswith("| C") or on and line.startswith("| A") or on and line.startswith("| B"):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            tab[c[0]] = int(c[3])
    saved = {c["cell"]: c["chosen_grid"] for c in json.loads((D / "verify_model_val_choice.json").read_text())}
    check(R["choice"] == tab == saved and len(tab) == 10, "the frozen grid choice equals results/model_val_read.md and the saved E-028 step 2b choice file (10 cells)")
    # 2. pair table
    if window == "val":
        Sv = con.execute(f"select * from read_parquet('{(D / 'verify_pf_pairs_val.parquet').as_posix()}')").df()
        a, b = Sv.sort_values(["signal", "label", "ia", "ib"]).reset_index(drop=True), Mt.sort_values(["signal", "label", "ia", "ib"]).reset_index(drop=True)
        same_keys = len(a) == len(b) and (a[["signal", "label", "ia", "ib"]].to_numpy() == b[["signal", "label", "ia", "ib"]].to_numpy()).all()
        cols = [c for c in a.columns if c in b.columns and c not in ("signal", "label", "ia", "ib", "key")]
        bad = 0
        if same_keys:
            for c in cols:
                x, y = a[c].to_numpy(float), b[c].to_numpy(float)
                bad += int((~((np.isnan(x) & np.isnan(y)) | (np.abs(np.nan_to_num(x) - np.nan_to_num(y)) <= 1e-9))).sum())
        check(same_keys and bad == 0, f"the rebuilt validation pair table equals the saved E-028 pair table ({len(a):,} rows; {len(cols)} feature columns; {bad} differing values)")
    else:
        prep = con.execute(f"select * from read_parquet('{(D / 'verify_rqa_test_prep_pairs.parquet').as_posix()}')").df()
        pk = lambda d: set(zip(d["signal"], d["label"], d["ia"].astype(np.int64), d["ib"].astype(np.int64)))
        check(pk(prep) == pk(Mt), f"the scored pair set equals the preparation's (E-033) pair set ({len(Mt):,} pairs)")
    # 3. scores
    cover = 0
    for cell, grp in O.groupby("cell"):
        cover += int(grp["b2"].isna().sum())
    check(cover == 0, "every scored pair has a B2 score (no NaN)")
    if window == "val":
        S3 = con.execute(f"select * from read_parquet('{(D / 'verify_model_val_scores.parquet').as_posix()}')").df()
        mm = O.merge(S3, on=["cell", "key"], suffixes=("", "_s"))
        check(len(mm) == len(O) == len(S3) and np.abs(mm["b2"] - mm["b2_s"]).max() <= 1e-6, f"the rehearsal's B2 scores equal the saved E-028 step 2b scores to 1e-6 ({len(mm):,} cell-pairs)")
        b1d = np.nan_to_num(mm["b1"].to_numpy(float), nan=-9) - np.nan_to_num(mm["b1_s"].to_numpy(float), nan=-9)
        check(np.abs(b1d).max() <= 1e-6, "the rehearsal's B1 scores equal the saved scores")
    # 4 and 5. metrics and bootstrap per row
    Mi = Mt.set_index("key")
    nfam = 0
    rows_checked = 0
    rng_pick = np.random.default_rng(3)
    rest = [r for r in results if not r.get("skipped") and not r["family"]]
    pick = rng_pick.choice(len(rest), min(len(rest), 2 if quick else 6), replace=False)
    sample_ids = {id(rest[i]) for i in pick}
    Md = con.execute(f"select * from read_parquet('{(D / 'verify_pf_pairs.parquet').as_posix()}')").df()
    wdv = con.execute(f"select * from read_parquet('{(D / 'verify_pf_wallets.parquet').as_posix()}')").df()
    addr_d, addr_t = dict(zip(wdv["wid"], wdv["wallet"])), dict(zip(Wt["wid"], Wt["wallet"]))

    def train_wallets(cell):
        sigs = [cell[2:]] if cell[:2] in ("C:", "A:") else (["funder", "transfer", "swap"] if cell == "B:tier1" else ["bundle"])
        d = Md[Md["signal"].isin(sigs)]
        return {addr_d[w] for w in np.unique(d[["ia", "ib"]].to_numpy().ravel())}
    bad_m = bad_b = bad_t = 0
    for r in results:
        if r.get("skipped"):
            continue
        cell, sg, sub = r["cell"], r["eval"], r["subset"]
        sc = O[O["cell"] == cell].set_index("key")
        E = Mt[Mt["signal"] == sg].copy()
        E["b2"], E["b1"] = sc.loc[E["key"], "b2"].to_numpy(), sc.loc[E["key"], "b1"].to_numpy()
        if sub == "full":
            S = E
        elif sub == "restricted":
            S = E[(E["label"] == 0) | (E["qualifying_excluded"] > 0)]
        else:
            tw = train_wallets(cell)
            S = E[[(addr_t[x] not in tw) and (addr_t[z] not in tw) for x, z in zip(E["ia"], E["ib"])]]
        y = S["label"].to_numpy()
        sc_all = baselines(S)
        bad_m += int((y == 1).sum() != r["n_pos"] or (y == 0).sum() != r["n_neg"])
        best = max(["A0", "S0", "AS0"], key=lambda k: average_precision_score(y, sc_all[k]))
        bad_m += best != r["best_baseline"]
        for name, s in sc_all.items():
            if name == "B1" and np.isnan(s).all():
                continue
            m = r["metrics"][name]
            bad_m += abs(average_precision_score(y, s) - m["auprc"]) > 1e-9 or abs(auc(s[y == 1], s[y == 0]) - m["auc"]) > 1e-9
            if name in ("B2", best):
                bad_m += abs(float((s[y == 1] > np.quantile(s[y == 0], 0.99)).mean()) - m["recall_at_1pct_fpr"]) > 1e-9 or abs(float((s[y == 1] > np.quantile(s[y == 0], 0.95)).mean()) - m["recall_at_5pct_fpr"]) > 1e-9
        d = average_precision_score(y, sc_all["B2"]) - average_precision_score(y, sc_all[best])
        bad_m += abs(d - r["d_auprc"]) > 1e-9
        rows_checked += 1
        do_boot = r["family"] or id(r) in sample_ids
        if do_boot:
            comp = comp_labels(S.loc[S["label"] == 1, ["ia", "ib"]].to_numpy())
            ns = "val_boot" if window == "val" else "rqa_test_boot"
            dist = boot(y, sc_all["B2"], sc_all[best], comp, matching.cell_seed(ns, cell, sg, sub), r["reps"])
            lo, hi = np.percentile(dist, [2.5, 97.5])
            p = (1 + (dist <= 0).sum()) / (r["reps"] + 1)
            bad_b += abs(lo - r["d_auprc_ci"][0]) > 1e-9 or abs(hi - r["d_auprc_ci"][1]) > 1e-9 or abs(p - r["p_one_sided"]) > 1e-12
            nfam += 1
            if r.get("token_ci"):
                T = Tk[Tk["signal"] == sg].set_index(["ia", "ib"])["mint"]
                nt = T.reindex(list(zip(S.loc[S["label"] == 0, "ia"], S.loc[S["label"] == 0, "ib"]))).fillna("none").to_numpy()
                ng = pd.Series(np.arange(len(nt))).groupby(nt).apply(np.asarray).tolist()
                r2 = 200 if window == "val" else 1000
                d2 = boot(y, sc_all["B2"], sc_all[best], comp, matching.cell_seed(ns + "_tok", cell, sg, sub), r2, ng)
                l2, h2 = np.percentile(d2, [2.5, 97.5])
                bad_t += abs(l2 - r["token_ci"][0]) > 1e-9 or abs(h2 - r["token_ci"][1]) > 1e-9 or abs((1 + (d2 <= 0).sum()) / (r2 + 1) - r["token_p"]) > 1e-12 or len(ng) != r["token_clusters"]
    check(bad_m == 0, f"metrics, best baselines, recalls and differences recomputed with sklearn for {rows_checked} full/restricted rows ({bad_m} mismatches)")
    check(bad_b == 0, f"bootstrap intervals and one-sided p-values re-implemented and recomputed for {nfam} rows (all family cells in the full and restricted evaluations plus a sample of the others; {bad_b} mismatches)")
    check(bad_t == 0, f"token-cluster bootstrap check recomputed for the family cells ({bad_t} mismatches)")
    # 6. Holm, classes, verdict
    fam = R["family"]
    ps = {k: v["p"] for k, v in fam.items() if "p" in v}
    order = sorted(ps, key=lambda k: ps[k])
    m, adj, run = len(order), {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * ps[k]))
        adj[k] = run
    badh = 0
    for k, v in fam.items():
        if "p" not in v:
            continue
        name, sg = k.split("|")
        f = next(r for r in results if r["cell"] == name and r["eval"] == sg and r["subset"] == "full")
        rs = next(r for r in results if r["cell"] == name and r["eval"] == sg and r["subset"] == "restricted")
        badh += abs(v["p"] - max(f["p_one_sided"], rs["p_one_sided"])) > 1e-12 or abs(v["p_holm"] - adj[k]) > 1e-12
        cls = "supported" if adj[k] <= 0.05 else ("reversed" if f["d_auprc_ci"][1] < 0 else "not supported")
        badh += cls != v["status"]
    h2 = {sg: fam.get(f"C:{sg}|{sg}", {}).get("status") == "supported" for sg in ("funder", "transfer", "bundle")}
    check(badh == 0 and h2 == R["h2"], f"the larger-of-two p, the Holm adjustment over {m} cells, the classes and the H2-by-signal verdict recomputed ({badh} mismatches)")
    if window == "val":
        last = {}
        with open(explog.RQA_VAL_LOG_PATH, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["script"] == "model_val_read.py" and row["test"] == "model_cell":
                    p_ = json.loads(row["params"])
                    last[(p_["cell"], p_["eval"], p_["subset"])] = json.loads(row["result"])
        bad_e = n_e = 0
        for r in results:
            if r.get("skipped"):
                continue
            g = last.get((r["cell"], r["eval"], r["subset"]))
            n_e += 1
            bad_e += g is None or abs(g["d_auprc"] - r["d_auprc"]) > 1e-4 or abs(g["auprc_b2"] - r["metrics"]["B2"]["auprc"]) > 1e-4 or abs(g["ci"][0] - r["d_auprc_ci"][0]) > 0.015 or abs(g["ci"][1] - r["d_auprc_ci"][1]) > 0.015
        check(n_e > 0 and bad_e == 0, f"the rehearsal's differences and B2 AUPRC equal the logged E-028 step 2b rows to the logged 4 decimals, and the 200-repetition intervals agree within 0.015 ({n_e} rows; {bad_e} differ). The intervals are not bit-identical because the bootstrap resamples negatives by row index and the saved E-028 pair table is in a different row order (written through a DuckDB connection with preserve_insertion_order=false, X-14 and X-30)")
    if window == "test" and full:
        got = {}
        with open(explog.RQA_TEST_RUN_LOG_PATH, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["test"] == "cell_result":
                    p_ = json.loads(row["params"])
                    got[(p_["cell"], p_["eval"], p_["subset"])] = json.loads(row["result"])
        bad_l = 0
        for r in results:
            if r.get("skipped"):
                continue
            g = got.get((r["cell"], r["eval"], r["subset"]))
            bad_l += g is None or abs(g["d_auprc"] - r["d_auprc"]) > 1e-4 or abs(g["p"] - r["p_one_sided"]) > 1e-5
        check(bad_l == 0 and len(got) == sum(1 for r in results if not r.get("skipped")), f"the logged rows equal the result rows ({len(got)} rows; {bad_l} mismatches)")


def main() -> None:
    window = sys.argv[sys.argv.index("--window") + 1] if "--window" in sys.argv else "val"
    selftest, quick = "--selftest" in sys.argv, "--quick" in sys.argv
    suf = "_val" if window == "val" else "_test"
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    R = json.loads((D / f"verify_rqa_run_results{suf}.json").read_text())
    Mt, O, Wt, Tk = rd(f"verify_rqa_run_pairs{suf}.parquet"), rd(f"verify_rqa_run_scores{suf}.parquet"), rd(f"verify_rqa_run_wallets{suf}.parquet"), rd(f"verify_rqa_run_tokens{suf}.parquet")
    if not selftest:
        run_checks(window, con, R, Mt, O, Wt, Tk, quick, True)
        print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
        sys.exit(1 if FAILS else 0)
    cases = {}
    O1 = O.copy()
    idx = O1[O1["cell"] == "C:funder"].index[:200]
    O1.loc[idx, "b2"] = -O1.loc[idx, "b2"].to_numpy()
    cases["B2 scores of 200 pairs negated"] = (R, Mt, O1)
    R2 = json.loads(json.dumps(R))
    k = next(k for k, v in R2["family"].items() if "p" in v)
    R2["family"][k]["p_holm"] = 0.5
    cases["a Holm-adjusted p edited"] = (R2, Mt, O)
    R3 = json.loads(json.dumps(R))
    R3["choice"]["C:funder"] = (R3["choice"]["C:funder"] + 1) % 16
    cases["a grid choice changed"] = (R3, Mt, O)
    M4 = Mt.copy()
    M4.loc[M4[M4["signal"] == "funder"].index[:300], "P01"] = 0.0
    cases["300 baseline features (P01) edited"] = (R, M4, O)
    for name, (r_, m_, o_) in cases.items():
        FAILS.clear()
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                run_checks(window, con, r_, m_, o_, Wt, Tk, True, False)
            except Exception as ex:
                FAILS.append(f"exception {type(ex).__name__}")
        print(("DETECTED " if FAILS else "MISSED   ") + name + (f" ({len(FAILS)} check(s) failed)" if FAILS else ""))
        if not FAILS:
            sys.exit(1)
    print("\nSELFTEST PASSED: every corruption was detected")


if __name__ == "__main__":
    main()
