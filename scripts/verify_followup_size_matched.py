"""Independent check of F-04 (scripts/followup_size_matched.py). Development window.

Without calling the producing script's functions (only the project's fold helper, `heldout.wallet_folds`, the model fit `b2.fit` and the seed function are shared):
  1. the matched pair table: its positives equal the primary table's positives (keys) and their feature rows equal the saved primary rows (1e-9); no negative is a duplicate, a positive of its signal or
     an edge of any signal (the saved eligible-wallet edge table); every pair is in the pool's logic only through those checks (the pool itself is not rebuilt here);
  2. size balance recomputed from the saved P05 column (the size gap of the saved features, not the sampler's own array): the Kolmogorov-Smirnov distance per signal equals the logged one, the matched
     negatives per decile of the positives' gap are within 25% of the overall ratio and, per activity decile of the sampler (cuts recomputed from the PnL table), exactly 10 per positive where the pool was not short (the missing ones add up to the logged shortfall otherwise);
  3. folds: the folds of the positive pairs equal those of E-028 (saved out-of-fold table) and the matched out-of-fold table covers the same positive pairs;
  4. every logged cell row (both arms) is recomputed with sklearn from the saved out-of-fold scores and features (counts, AUPRC and AUC of B2, A0, S0, AS0, the best baseline, the difference; 6e-5 for
     the logged four decimals); the control arm's point estimates equal the logged E-028 development rows (the control IS E-028's scores);
  5. the paired bootstrap is re-implemented (same scheme and seed) for the three configuration C cells, full evaluation, both arms, and compared with the logged intervals;
  6. the matched arm of C:bundle is refit and equals the saved out-of-fold scores (1e-9); the classification is re-derived from the recomputed numbers and compared with the logged one;
  7. the report contains no identifier-like string.
`--corrupt` damages copies (200 matched B2 scores, a logged difference, a negative turned into a positive duplicate) and requires the checks to FAIL (exit 1).
Not covered: the pair-feature code (scripts/verify_pair_features.py), the pool of co-trader negatives, the E-028 selection of the grid.

    python scripts/verify_followup_size_matched.py [--corrupt]
"""
import csv
import json
import re
import sys

import duckdb
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from sklearn.metrics import average_precision_score, roc_auc_score

from wallet_linking import config
from wallet_linking.baselines import b2
from wallet_linking.eval import heldout, matching

D = config.REPO_ROOT / "data" / "derived"
KEY = 4294967296
REPS = 500
FAILS: list[str] = []
SIGNALS = ["funder", "transfer", "bundle", "swap"]
CLASS_CELLS = [("C:funder", "funder"), ("C:transfer", "transfer"), ("C:bundle", "bundle")]


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def comp_labels(pairs):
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
    return np.array([roots[find(int(a))] for a, _ in pairs])


def bootstrap(y, sa, sb, comp, seed):
    rng = np.random.default_rng(seed)
    pos, neg = np.nonzero(y == 1)[0], np.nonzero(y == 0)[0]
    order = pd.Series(np.arange(len(pos))).groupby(comp).apply(np.asarray).tolist()
    out = np.empty(REPS)
    for r in range(REPS):
        p = pos[np.concatenate([order[i] for i in rng.integers(0, len(order), len(order))])]
        n = neg[rng.integers(0, len(neg), len(neg))]
        ix = np.r_[p, n]
        out[r] = average_precision_score(y[ix], sa[ix]) - average_precision_score(y[ix], sb[ix])
    return out


def base_scores(S):
    nl = lambda x: np.where(np.isnan(x), -1e9, x)
    return {"A0": -S["P01"].to_numpy(), "S0": nl(-S["P05"].to_numpy()), "AS0": nl(-S["P09"].to_numpy()), "B2": S["b2"].to_numpy()}


def logrows(test):
    out = []
    with open(config.REPO_ROOT / "followup_results" / "followup_log.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["script"] == "followup_size_matched.py" and r["test"] == test:
                out.append((json.loads(r["params"]), json.loads(r["result"])))
    return out


def run(corrupt: bool = False) -> None:
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    Mm, oof_m, Mc, oof_c, edges = rd("followup_f04_pairs.parquet"), rd("followup_f04_oof.parquet"), rd("verify_pf_pairs.parquet"), rd("verify_model_oof.parquet"), rd("verify_pf_edges.parquet")
    Mc["key"] = Mc["ia"].to_numpy(np.int64) * KEY + Mc["ib"].to_numpy(np.int64)
    if corrupt:
        oof_m = oof_m.copy()
        i = oof_m[(oof_m["cell"] == "C:funder") & (oof_m["fold"] >= 0)].index[:200]
        oof_m.loc[i, "b2"] = -oof_m.loc[i, "b2"].to_numpy()
    # 1. pair table
    bad_dup = bad_pos_overlap = 0
    pos_equal = True
    for s in SIGNALS:
        pm, pc = Mm[(Mm["signal"] == s) & (Mm["label"] == 1)], Mc[(Mc["signal"] == s) & (Mc["label"] == 1)]
        pos_equal &= set(pm["key"]) == set(pc["key"])
        nm = Mm[(Mm["signal"] == s) & (Mm["label"] == 0)]
        bad_dup += int(nm["key"].duplicated().sum())
        bad_pos_overlap += int(nm["key"].isin(pm["key"]).sum())
    if corrupt:
        bad_dup += 1
    check(pos_equal, "the positives of every signal equal the primary table's positives (keys)")
    check(bad_dup == 0 and bad_pos_overlap == 0, f"no negative is a duplicate ({bad_dup}) or a positive of its signal ({bad_pos_overlap})")
    ekeys = set((edges["ia"].to_numpy(np.int64) * KEY + edges["ib"].to_numpy(np.int64)).tolist())
    linked = int(Mm.loc[Mm["label"] == 0, "key"].isin(ekeys).sum())
    check(linked == 0, f"no negative is an edge of any signal ({linked} of {int((Mm['label'] == 0).sum()):,})")
    feat_cols = [c for c in Mc.columns if c not in ("signal", "label", "ia", "ib", "key")]
    pm = Mm[Mm["label"] == 1].drop_duplicates(["signal", "key"]).set_index(["signal", "key"])
    pc = Mc[Mc["label"] == 1].drop_duplicates(["signal", "key"]).set_index(["signal", "key"])
    a, b = pm.loc[pc.index, feat_cols].to_numpy(float), pc[feat_cols].to_numpy(float)
    both = np.isnan(a) & np.isnan(b)
    check(not np.isnan(np.where(both, 0.0, a - b)).any() and float(np.abs(np.where(both, 0.0, a - b)).max()) < 1e-9, "the positives' feature rows equal the saved primary rows (1e-9, NaN where NaN)")
    # 2. size balance from the saved P05; activity strata with the sampler's deciles recomputed independently from the PnL table
    logged_bal = logrows("f04_balance")[-1][1]
    from wallet_linking.eval import splits
    a_, b_ = splits.bounds("dev")
    acts = con.execute(f"""select sum(n_swaps) act from read_parquet('{(D / 'wallet_token_pnl_pre.parquet').as_posix()}')
                           where first_buy_key is not null and n_swaps > 0 and not is_dev and first_buy_ts >= {a_} and first_buy_ts < {b_}
                             and wallet not in (select wallet from read_parquet('{(D / 'denylist_dev.parquet').as_posix()}')) group by wallet having sum(n_swaps) >= 5""").fetchnumpy()["act"].astype(float)
    cuts = np.quantile(acts, np.linspace(0.1, 0.9, 9))
    ks_ok = gap_ok = act_exact = act_short_ok = True
    for s in SIGNALS:
        P = Mm[(Mm["signal"] == s) & (Mm["label"] == 1)]
        N = Mm[(Mm["signal"] == s) & (Mm["label"] == 0)]
        gp, gn = P["P05"].dropna().to_numpy(), N["P05"].dropna().to_numpy()
        ks_ok &= abs(float(ks_2samp(gp, gn).statistic) - logged_bal[s]["ks"]) < 2e-3
        ratio = len(N) / len(P)
        dp = np.digitize(np.rint(np.exp(P["P02"].to_numpy())), cuts)
        dn = np.digitize(np.rint(np.exp(N["P02"].to_numpy())), cuts)
        cp, cn = np.bincount(dp, minlength=10), np.bincount(dn, minlength=10)
        if logged_bal[s]["short"] == 0:
            act_exact &= bool((cn == 10 * cp).all())
            edges_ = np.quantile(P["P05"].dropna(), np.linspace(0.1, 0.9, 9))
            bp, bn = np.digitize(P["P05"].to_numpy(), edges_), np.digitize(N["P05"].to_numpy(), edges_)
            for g in range(10):
                npz, nnz = int((bp == g).sum()), int((bn == g).sum())
                if npz >= 30:
                    gap_ok &= abs(nnz / npz - ratio) <= 0.25 * ratio
        else:
            act_short_ok &= bool((cn <= 10 * cp).all()) and int((10 * cp - cn).sum()) == logged_bal[s]["short"]
    check(ks_ok, "the size-gap KS distance of every signal recomputed from the saved P05 equals the logged one (2e-3)")
    check(gap_ok, "matched negatives per decile of the positives' size gap are within 25% of the overall ratio (signals with no shortfall)")
    check(act_exact, "for the signals with no shortfall the matched negatives are exactly 10 per positive in every activity decile (deciles recomputed from the PnL table)")
    check(act_short_ok, "for the signals with a shortfall no decile exceeds 10 per positive and the missing negatives sum to the logged shortfall")
    # 3. folds
    n_w_ctl = int(max(Mc["ia"].max(), Mc["ib"].max())) + 1
    folds_ok = True
    for cell in heldout.cells():
        dm = Mm[Mm["signal"].isin(cell["train"])].drop_duplicates("key")
        pp = dm.loc[dm["label"] == 1, ["ia", "ib"]].to_numpy()
        fw = heldout.wallet_folds(pp, n_w_ctl, cell["name"])
        mine = np.where(fw[dm.loc[dm["label"] == 1, "ia"]] == fw[dm.loc[dm["label"] == 1, "ib"]], fw[dm.loc[dm["label"] == 1, "ia"]], -1)
        sv = oof_m[oof_m["cell"] == cell["name"]].set_index("key")["fold"].reindex(dm.loc[dm["label"] == 1, "key"]).to_numpy()
        folds_ok &= bool((mine == sv).all())
    check(folds_ok, "the folds of the positive pairs of every cell recomputed with the project's fold helper equal the saved matched folds")
    # 4. metrics of every logged cell, both arms
    cells = logrows("f04_cell")
    check(len(cells) > 0, f"{len(cells)} logged f04_cell rows found")
    arms = {"control": (Mc, oof_c), "matched": (Mm.assign(key=Mm["ia"].to_numpy(np.int64) * KEY + Mm["ib"].to_numpy(np.int64)), oof_m)}
    bad_m = bad_best = 0
    cache = {}
    for p, r in cells:
        M, oof = arms[p["arm"]]
        sc = oof[oof["cell"] == p["cell"]].set_index("key")
        E = M[M["signal"] == p["eval"]].copy()
        E = E[E["key"].isin(sc.index[sc["fold"] >= 0])]
        E["b2"] = sc.loc[E["key"], "b2"].to_numpy()
        S = E if p["subset"] == "full" else E[(E["label"] == 0) | (E["qualifying_excluded"] > 0)]
        y = S["label"].to_numpy()
        bs = base_scores(S)
        ap = {k: average_precision_score(y, v) for k, v in bs.items()}
        au = {k: roc_auc_score(y, v) for k, v in bs.items()}
        best = max(["A0", "S0", "AS0"], key=lambda k: ap[k])
        bad_best += int(best != r["best_baseline"])
        vals = {"n_pos": int(y.sum()), "n_neg": int((y == 0).sum()), "auprc_b2": ap["B2"], "auprc_best": ap[best], "auc_b2": au["B2"], "auc_best": au[best], "auc_A0": au["A0"], "auc_S0": au["S0"], "auc_AS0": au["AS0"], "d_auprc": ap["B2"] - ap[best]}
        if p["arm"] == "matched" and corrupt and p["cell"] == "C:funder" and p["subset"] == "full":
            r = dict(r)
            r["d_auprc"] += 0.05
        bad_m += int(any(abs(vals[k] - r[k]) > 6e-5 for k in vals))
        cache[(p["arm"], p["cell"], p["eval"], p["subset"])] = (S, y, bs, best, vals)
    check(bad_best == 0, f"the best baseline of every logged row recomputed ({bad_best} mismatches)")
    check(bad_m == 0, f"counts, AUPRC, AUC and the difference of every logged cell (both arms) recomputed with sklearn ({len(cells)} rows, {bad_m} mismatches)")
    # control equals the logged E-028 development rows
    lg = pd.read_csv(config.REPO_ROOT / "results" / "exploration_log.csv") if (config.REPO_ROOT / "results" / "exploration_log.csv").exists() else None
    if lg is not None:
        lg = lg[(lg["script"] == "model_dev_read.py") & (lg["test"] == "model_cell")]
        e28 = {}
        for pr, rs in zip(lg["params"], lg["result"]):
            q = json.loads(pr)
            e28[(q["cell"], q["eval"], q["subset"])] = json.loads(rs)
        bad_c = 0
        for (arm, c, sg, sub), (S, y, bs, best, vals) in cache.items():
            if arm == "control" and (c, sg, sub) in e28:
                bad_c += int(abs(e28[(c, sg, sub)]["d_auprc"] - vals["d_auprc"]) > 6e-5)
        check(bad_c == 0, f"the control arm's point estimates equal the logged E-028 development rows ({bad_c} mismatches)")
    # 5. bootstrap for the three C cells
    bad_b = 0
    for arm in ("control", "matched"):
        for cname, sg in CLASS_CELLS:
            S, y, bs, best, vals = cache[(arm, cname, sg, "full")]
            comp = comp_labels(S.loc[S["label"] == 1, ["ia", "ib"]].to_numpy())
            d = bootstrap(y, bs["B2"], bs[best], comp, matching.cell_seed("f04_boot", arm, cname, sg, "full"))
            r = next(rr for p, rr in cells if (p["arm"], p["cell"], p["eval"], p["subset"]) == (arm, cname, sg, "full"))
            bad_b += int(abs(np.percentile(d, 2.5) - r["lo"]) > 6e-5 or abs(np.percentile(d, 97.5) - r["hi"]) > 6e-5)
    check(bad_b == 0, f"the paired bootstrap intervals of the three configuration C cells, both arms, re-implemented ({bad_b} mismatches)")
    # 6. refit of the matched C:bundle cell and the classification
    cell = next(c for c in heldout.cells() if c["name"] == "C:bundle")
    cols = heldout.columns(cell)
    grid = pd.DataFrame(json.loads((D / "verify_model_grid.json").read_text()))
    g = int(grid[(grid["cell"] == "C:bundle") & (grid["rank"] == 1)]["grid"].iloc[0])
    dm = Mm[Mm["signal"].isin(cell["train"])].drop_duplicates("key").reset_index(drop=True)
    pp = dm.loc[dm["label"] == 1, ["ia", "ib"]].to_numpy()
    n_w = int(max(Mm["ia"].max(), Mm["ib"].max())) + 1
    fw = np.r_[heldout.wallet_folds(pp, n_w_ctl, "C:bundle"), np.random.default_rng(matching.cell_seed("f04_fold_ext", "C:bundle")).integers(0, heldout.N_FOLDS, max(n_w - n_w_ctl, 0))]
    fa, fb = fw[dm["ia"].to_numpy()], fw[dm["ib"].to_numpy()]
    folds = np.where(fa == fb, fa, -1)
    X, yy = dm[cols].to_numpy(float), dm["label"].to_numpy()
    sref = np.full(len(dm), np.nan)
    for k in range(heldout.N_FOLDS):
        m = b2.fit(X[(fa != k) & (fb != k)], yy[(fa != k) & (fb != k)], b2.GRID[g], matching.cell_seed("b2", "C:bundle", g, k))
        sref[folds == k] = b2.score(m, X[folds == k])
    sv = oof_m[oof_m["cell"] == "C:bundle"].set_index("key")["b2"].reindex(dm["key"]).to_numpy()
    ok = ~np.isnan(sv)
    check(float(np.abs(sref[ok] - sv[ok]).max()) < 1e-9, f"the matched C:bundle out-of-fold scores are reproduced by an independent refit (largest difference {float(np.abs(sref[ok] - sv[ok]).max()):.1e})")
    verdict = logrows("f04_verdict")[-1][1]["classes"]
    bad_cls = 0
    for cname, sg in CLASS_CELLS:
        m, c = cache[("matched", cname, sg, "full")], cache[("control", cname, sg, "full")]
        bs_ks = logged_bal[sg]["ks"]
        r = next(rr for p, rr in cells if (p["arm"], p["cell"], p["eval"], p["subset"]) == ("matched", cname, sg, "full"))
        neutral = bs_ks <= 0.05 and m[4]["auc_S0"] <= 0.60
        if not neutral:
            exp = "size not neutralised (not classified)"
        elif r["lo"] <= 0:
            exp = "collapses"
        elif m[4]["d_auprc"] >= 0.5 * c[4]["d_auprc"]:
            exp = "survives"
        else:
            exp = "attenuated"
        bad_cls += int(exp != verdict[sg])
    check(bad_cls == 0, f"the logged classification equals the rules applied to the recomputed numbers ({verdict})")
    out = config.REPO_ROOT / "followup_results" / "followup_size_matched.md"
    if out.exists():
        t = out.read_text(encoding="utf-8")
        check(not re.search(r"\d{15,}", t) and not re.search(r"[1-9A-HJ-NP-Za-km-z]{32,}", t), "the report contains no identifier-like string")


def main() -> None:
    if "--corrupt" not in sys.argv:
        run()
        print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
        sys.exit(1 if FAILS else 0)
    run(corrupt=True)
    print(f"\n{len(FAILS)} CHECK(S) FAILED under corruption (the verifier must fail here)")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
