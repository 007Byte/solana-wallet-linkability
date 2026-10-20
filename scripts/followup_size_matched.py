"""F-04 size-matched negatives for RQ-a (docs/followups/FOLLOWUP_REGISTER.md F-04). DEVELOPMENT WINDOW ONLY; EXPLORATORY (no p-values).

Does B2's gain over the best label-free baseline (A0, S0, AS0) survive when the unlinked co-trader negatives are matched to the positives on trade-size profile? The positives are those of the primary
development pair sets. The negatives are drawn from the same co-trader pool at 10:1 within (activity decile of the less active wallet) x (decile of the positives' size gap), where a wallet's size is its
median ln(SOL spent) and the gap of a pair is the absolute difference (the quantity behind P05 and S0). Pair features by the same code path as E-027; B2 at the configuration that ranked first in the
development grid of E-028 step 1 for each cell (no selection here), trained and scored out of fold on the folds of E-028. The control arm is the saved out-of-fold scores of E-028 step 1 on the
primary negatives, evaluated by the same code and bootstrap. Gates, outcome rules: see the F-04 record. Logged to followup_results/followup_log.csv after the report is written.

    python scripts/followup_size_matched.py [--no-log] [--out FILE]
"""
import argparse
import json
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy.stats import ks_2samp
from sklearn.metrics import average_precision_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from model_dev_read import baseline_scores  # noqa: E402

from wallet_linking import config  # noqa: E402
from wallet_linking.baselines import b2  # noqa: E402
from wallet_linking.eval import explog, heldout, matching  # noqa: E402
from wallet_linking.eval import pairfeatures as pf  # noqa: E402
from wallet_linking.eval.pairsets import SIGNALS, PairSets, auc_rank, components, metrics  # noqa: E402

D = config.REPO_ROOT / "data" / "derived"
LOG_PATH = config.REPO_ROOT / "followup_results" / "followup_log.csv"
REPS, RATIO = 500, 10
KEY = 4294967296
T0 = time.time()
CLASS_CELLS = [("C:funder", "funder"), ("C:transfer", "transfer"), ("C:bundle", "bundle")]


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def size_gap(v, pairs: np.ndarray) -> np.ndarray:
    return np.abs(v.size[pairs[:, 0]] - v.size[pairs[:, 1]])


def matched_negatives(v, signal: str):
    pos = v.pos[signal][0]
    gp, gn = size_gap(v, pos), size_gap(v, v.pool)
    dp, dn = PairSets.decile(pos, v.act, v.cuts), PairSets.decile(v.pool, v.act, v.cuts)
    ok = ~np.isnan(gp)
    edges = np.quantile(gp[ok], np.linspace(0.1, 0.9, 9))
    bp = np.where(ok, np.digitize(gp, edges), 10)
    bn = np.where(~np.isnan(gn), np.digitize(gn, edges), 10)
    rng = np.random.default_rng(matching.cell_seed("f04neg", signal, RATIO))
    out, short = [], 0
    for d in range(10):
        for g in range(11):
            need = RATIO * int(((dp == d) & (bp == g)).sum())
            if need == 0:
                continue
            idx = np.nonzero((dn == d) & (bn == g))[0]
            if len(idx) < need:
                short += need - len(idx)
                take = idx
            else:
                take = rng.choice(idx, need, replace=False)
            out.append(v.pool[take])
    return np.vstack(out), short, edges


def oof_scores(d: pd.DataFrame, cols: list[str], name: str, g: int, fa: np.ndarray, fb: np.ndarray) -> np.ndarray:
    X, y = d[cols].to_numpy(float), d["label"].to_numpy()
    folds = np.where(fa == fb, fa, -1)
    out = np.full(len(d), np.nan)
    for k in range(heldout.N_FOLDS):
        tr, te = (fa != k) & (fb != k), folds == k
        m = b2.fit(X[tr], y[tr], b2.GRID[g], matching.cell_seed("b2", name, g, k))
        out[te] = b2.score(m, X[te])
    return out


def boot(y, sa, sb, comp, seed):
    rng = np.random.default_rng(seed)
    pi, ni = np.nonzero(y == 1)[0], np.nonzero(y == 0)[0]
    groups = pd.Series(np.arange(len(pi))).groupby(comp).apply(np.asarray).tolist()
    d_pr, d_auc = np.empty(REPS), np.empty(REPS)
    for r in range(REPS):
        p = pi[np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])]
        n = ni[rng.integers(0, len(ni), len(ni))]
        idx = np.r_[p, n]
        yy = y[idx]
        d_pr[r] = average_precision_score(yy, sa[idx]) - average_precision_score(yy, sb[idx])
        d_auc[r] = auc_rank(sa[p], sa[n]) - auc_rank(sb[p], sb[n])
    return d_pr, d_auc


def evaluate(M: pd.DataFrame, oof: pd.DataFrame, arm: str) -> list[dict]:
    """per cell, evaluated signal and subset: metrics and the paired bootstrap of B2 minus the best label-free baseline (the evaluation code of scripts/model_dev_read.py)"""
    rows = []
    M = M.copy()
    M["key"] = M["ia"].to_numpy(np.int64) * KEY + M["ib"].to_numpy(np.int64)
    for cell in heldout.cells():
        sc = oof[oof["cell"] == cell["name"]].set_index("key")
        for sg in cell["eval"]:
            E = M[M["signal"] == sg].copy()
            E = E[E["key"].isin(sc.index[sc["fold"] >= 0])]
            E["b2"] = sc.loc[E["key"], "b2"].to_numpy()
            for subset in ("full", "restricted"):
                S = E if subset == "full" else E[(E["label"] == 0) | (E["qualifying_excluded"] > 0)]
                y = S["label"].to_numpy()
                if y.sum() < 20:
                    continue
                allsc = baseline_scores(S)
                allsc["B2"] = S["b2"].to_numpy()
                mt = {k: metrics(v[y == 1], v[y == 0]) for k, v in allsc.items()}
                best = max(["A0", "S0", "AS0"], key=lambda k: mt[k]["auprc"])
                pc = components(S.loc[S["label"] == 1, ["ia", "ib"]].to_numpy())
                d_pr, d_auc = boot(y, allsc["B2"], allsc[best], pc, matching.cell_seed("f04_boot", arm, cell["name"], sg, subset))
                rows.append({"arm": arm, "cell": cell["name"], "eval": sg, "subset": subset, "n_pos": int(y.sum()), "n_neg": int((y == 0).sum()), "best_baseline": best,
                             "auprc_b2": mt["B2"]["auprc"], "auprc_best": mt[best]["auprc"], "auc_b2": mt["B2"]["auc"], "auc_best": mt[best]["auc"], "auc_A0": mt["A0"]["auc"], "auc_S0": mt["S0"]["auc"],
                             "auc_AS0": mt["AS0"]["auc"], "d_auprc": mt["B2"]["auprc"] - mt[best]["auprc"], "lo": float(np.percentile(d_pr, 2.5)), "hi": float(np.percentile(d_pr, 97.5)),
                             "d_auc": mt["B2"]["auc"] - mt[best]["auc"], "alo": float(np.percentile(d_auc, 2.5)), "ahi": float(np.percentile(d_auc, 97.5))})
    return rows


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "followup_results" / "followup_size_matched.md")
    args = ap.parse_args()
    rdcon = duckdb.connect()
    rd = lambda n: rdcon.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    Mc, sdd, oof_c = rd("verify_pf_pairs.parquet"), rd("verify_pf_sd.parquet"), rd("verify_model_oof.parquet")
    Mc["key"] = Mc["ia"].to_numpy(np.int64) * KEY + Mc["ib"].to_numpy(np.int64)
    grid = pd.DataFrame(json.loads((D / "verify_model_grid.json").read_text()))
    chosen = {c: int(g.loc[g["rank"] == 1, "grid"].iloc[0]) for c, g in grid.groupby("cell")}
    sd = (float(sdd["sd_ln_act"][0]), float(sdd["sd_size"][0]))
    # ---- matched pair set and its features
    ps = PairSets("dev", log)
    v = ps.variant(5, False)
    parts, balance = [], {}
    for s in SIGNALS:
        pos = v.pos[s][0]
        neg, short, edges = matched_negatives(v, s)
        parts += [pd.DataFrame({"signal": s, "label": 1, "ia": pos[:, 0], "ib": pos[:, 1]}), pd.DataFrame({"signal": s, "label": 0, "ia": neg[:, 0], "ib": neg[:, 1]})]
        gp, gn = size_gap(v, pos), size_gap(v, neg)
        balance[s] = {"positives": len(pos), "negatives": len(neg), "short": int(short), "ratio": len(neg) / len(pos), "ks": float(ks_2samp(gp[~np.isnan(gp)], gn[~np.isnan(gn)]).statistic),
                      "median_gap_pos": float(np.nanmedian(gp)), "median_gap_neg": float(np.nanmedian(gn))}
        log(f"{s}: {len(pos):,} positives, {len(neg):,} matched negatives (short by {short:,}), size-gap KS {balance[s]['ks']:.3f}")
    T = pd.concat(parts, ignore_index=True)
    U = T[["ia", "ib"]].drop_duplicates().sort_values(["ia", "ib"]).reset_index(drop=True)
    pairs = U.to_numpy()
    pf.build_support(ps, np.unique(pairs.ravel()))
    F = pf.compute(ps.con, pairs, v.act, sd)
    for name, allowed in {**{f"A_{s}": pf.allowed_signals("A", s) for s in SIGNALS}, "B_tier1": pf.allowed_signals("B_tier1", "x")}.items():
        gg = pf.edge_graph_features(ps.con, pairs, allowed)
        F[f"G05__{name}"], F[f"G06__{name}"] = gg["G05"].to_numpy(), gg["G06"].to_numpy()
    Mm = T.merge(pd.concat([U, F], axis=1), on=["ia", "ib"], how="left")
    Mm["key"] = Mm["ia"].to_numpy(np.int64) * KEY + Mm["ib"].to_numpy(np.int64)
    log(f"matched pair table: {len(Mm):,} rows ({len(U):,} distinct pairs); features computed")
    # gate (a): positive rows equal the saved primary table
    feat_cols = [c for c in Mc.columns if c not in ("signal", "label", "ia", "ib", "key")]
    pm = Mm[Mm["label"] == 1].drop_duplicates(["signal", "key"]).set_index(["signal", "key"])
    pc_ = Mc[Mc["label"] == 1].drop_duplicates(["signal", "key"]).set_index(["signal", "key"])
    same_keys = set(pm.index) == set(pc_.index)
    diff = 0.0
    if same_keys:
        a, b = pm.loc[pc_.index, feat_cols].to_numpy(float), pc_[feat_cols].to_numpy(float)
        both_nan = np.isnan(a) & np.isnan(b)
        diff = float(np.nanmax(np.where(both_nan, 0.0, np.abs(a - b)))) if not np.isnan(np.where(both_nan, 0.0, a - b)).any() else float("inf")
    gate_a = same_keys and diff < 1e-9
    log(f"gate (a): positives equal the primary table (same keys {same_keys}, largest feature difference {diff:.1e}): {'PASS' if gate_a else 'FAIL'}")
    # folds
    n_w_ctl = int(max(Mc["ia"].max(), Mc["ib"].max())) + 1
    n_w = max(n_w_ctl, int(max(Mm["ia"].max(), Mm["ib"].max())) + 1)
    # ---- matched arm: fixed-grid out-of-fold scores
    oof_rows, gate_b, gate_fold = [], None, True
    for cell in heldout.cells():
        cols = heldout.columns(cell)
        dm = Mm[Mm["signal"].isin(cell["train"])].drop_duplicates("key").reset_index(drop=True)
        pos_pairs = dm.loc[dm["label"] == 1, ["ia", "ib"]].to_numpy()
        base = heldout.wallet_folds(pos_pairs, n_w_ctl, cell["name"])
        fw = np.r_[base, np.random.default_rng(matching.cell_seed("f04_fold_ext", cell["name"])).integers(0, heldout.N_FOLDS, n_w - n_w_ctl)]
        fa, fb = fw[dm["ia"].to_numpy()], fw[dm["ib"].to_numpy()]
        folds = np.where(fa == fb, fa, -1)
        sc = oof_c[oof_c["cell"] == cell["name"]].set_index("key")["fold"]
        pk = dm.loc[dm["label"] == 1, "key"].to_numpy()
        pf_ = pd.Series(folds, index=dm["key"].to_numpy()).loc[pk]
        shared = pk[np.isin(pk, sc.index)]
        gate_fold &= bool((pf_.loc[shared].to_numpy() == sc.loc[shared].to_numpy()).all())
        g = chosen[cell["name"]]
        s_m = oof_scores(dm, cols, cell["name"], g, fa, fb)
        log(f"{cell['name']}: {len(dm):,} pairs, grid {g}, test-fold coverage {(folds >= 0).mean():.1%}")
        oof_rows.append(pd.DataFrame({"cell": cell["name"], "key": dm["key"], "fold": folds, "b2": s_m}))
        if cell["name"] == "C:bundle":      # gate (b): the control refit from the saved table reproduces the saved out-of-fold scores
            dc = Mc[Mc["signal"].isin(cell["train"])].drop_duplicates("key").reset_index(drop=True)
            pp = dc.loc[dc["label"] == 1, ["ia", "ib"]].to_numpy()
            fwc = heldout.wallet_folds(pp, n_w_ctl, cell["name"])
            sref = oof_scores(dc, cols, cell["name"], g, fwc[dc["ia"].to_numpy()], fwc[dc["ib"].to_numpy()])
            sv = oof_c[oof_c["cell"] == cell["name"]].set_index("key")["b2"].reindex(dc["key"]).to_numpy()
            ok = ~np.isnan(sv)
            gate_b = float(np.abs(sref[ok] - sv[ok]).max())
            log(f"gate (b): control refit of C:bundle equals the saved out-of-fold scores (largest difference {gate_b:.1e})")
    oof_m = pd.concat(oof_rows, ignore_index=True)
    log(f"gate (folds): the folds of the positive pairs equal those of E-028: {gate_fold}")
    if not (gate_a and gate_b is not None and gate_b < 1e-9 and gate_fold):
        sys.exit("a reproduction gate failed (a: positives, b: control refit, folds): nothing was written")
    wd = ps.con.execute("select wid, wallet from wd").df()
    duck = duckdb.connect()
    for name, df_ in (("followup_f04_pairs", Mm), ("followup_f04_oof", oof_m), ("followup_f04_wallets", wd)):
        duck.register("tmp_df", df_)
        duck.execute(f"copy (select * from tmp_df) to '{(D / f'{name}.parquet').as_posix()}' (format parquet)")
        duck.unregister("tmp_df")
    # ---- evaluation, both arms
    rows = evaluate(Mc, oof_c, "control") + evaluate(Mm, oof_m, "matched")
    R = pd.DataFrame(rows)
    log("evaluation done")
    # ---- classification (rules of the F-04 record)
    cls, notes = {}, {}
    for cname, sg in CLASS_CELLS:
        m = R[(R["arm"] == "matched") & (R["cell"] == cname) & (R["eval"] == sg) & (R["subset"] == "full")].iloc[0]
        c = R[(R["arm"] == "control") & (R["cell"] == cname) & (R["eval"] == sg) & (R["subset"] == "full")].iloc[0]
        neutral = balance[sg]["ks"] <= 0.05 and m["auc_S0"] <= 0.60
        if not neutral:
            cls[sg] = "size not neutralised (not classified)"
        elif m["lo"] <= 0:
            cls[sg] = "collapses"
        elif m["d_auprc"] >= 0.5 * c["d_auprc"]:
            cls[sg] = "survives"
        else:
            cls[sg] = "attenuated"
        notes[sg] = {"matched_d": m["d_auprc"], "control_d": c["d_auprc"], "S0_auc_matched": m["auc_S0"], "ks": balance[sg]["ks"], "neutral": bool(neutral)}
    f3 = lambda x: f"{x:+.3f}"
    L = ["# F-04 Size-matched negatives for RQ-a (development window; EXPLORATORY; no p-values)", "",
         "Generated by `scripts/followup_size_matched.py` (record F-04 in `docs/followups/FOLLOWUP_REGISTER.md`). **Development window only; not confirmatory; it changes no class and no RQ-a result.** Positives are the primary development positives; negatives are drawn at 10:1 from the "
         "co-trader pool within (activity decile of the less active wallet) x (decile of the positives' size gap). B2 is the configuration that ranked first in the development grid of E-028 step 1, trained and scored out of fold on the folds of E-028; "
         f"the control arm is the saved out-of-fold scores of E-028 on the primary negatives, evaluated by the same code ({REPS} bootstrap resamples; the logged E-028 intervals used 200). Positives are signal-linked pairs (a proxy for common control).", "",
         f"**Gates: PASS.** (a) the positives' feature rows equal the primary table (largest difference {diff:.1e}); (b) the control refit of C:bundle equals the saved out-of-fold scores (largest difference {gate_b:.1e}); (c) the folds of the positive pairs equal those of E-028. "
         "Size balance is reported below and enters the classification.", "",
         "## 1. Size balance of the matched negatives", "", "| signal | positives | matched negatives | shortfall | achieved ratio | KS distance of the size gap | median gap, positives | median gap, matched negatives |", "|---|---|---|---|---|---|---|---|"]
    for s in SIGNALS:
        b_ = balance[s]
        L.append(f"| {s}{' (labelled case, X-27)' if s == 'swap' else ''} | {b_['positives']:,} | {b_['negatives']:,} | {b_['short']:,} | {b_['ratio']:.1f}:1 | {b_['ks']:.3f} | {b_['median_gap_pos']:.3f} | {b_['median_gap_neg']:.3f} |")
    for subset, title in (("full", "Full evaluation"), ("restricted", "Restricted evaluation (co-trading positives against all negatives)")):
        L += ["", f"## {'2' if subset == 'full' else '3'}. {title}: control (primary negatives) beside matched negatives", "",
              "| cell, evaluated on | arm | positives | negatives | best baseline | B2 AUPRC | best AUPRC | B2 minus best, AUPRC [95% CI] | B2 AUC | A0 AUC | S0 AUC | AS0 AUC |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for (c, sg), g in R[R["subset"] == subset].groupby(["cell", "eval"], sort=False):
            for arm in ("control", "matched"):
                r = g[g["arm"] == arm]
                if r.empty:
                    continue
                r = r.iloc[0]
                L.append(f"| {c}, {sg} | {arm} | {r['n_pos']:,} | {r['n_neg']:,} | {r['best_baseline']} | {r['auprc_b2']:.3f} | {r['auprc_best']:.3f} | {f3(r['d_auprc'])} [{f3(r['lo'])}, {f3(r['hi'])}] | {r['auc_b2']:.3f} | {r['auc_A0']:.3f} | {r['auc_S0']:.3f} | {r['auc_AS0']:.3f} |")
    L += ["", "## 4. Outcome by the rules declared before the run (configuration C, full evaluation)", "", "| signal | control difference | matched difference [95% CI] | S0 AUC on matched | size-gap KS | outcome |", "|---|---|---|---|---|---|"]
    for cname, sg in CLASS_CELLS:
        m = R[(R["arm"] == "matched") & (R["cell"] == cname) & (R["eval"] == sg) & (R["subset"] == "full")].iloc[0]
        n_ = notes[sg]
        L.append(f"| {sg} | {f3(n_['control_d'])} | {f3(m['d_auprc'])} [{f3(m['lo'])}, {f3(m['hi'])}] | {n_['S0_auc_matched']:.3f} | {n_['ks']:.3f} | **{cls[sg]}** |")
    L += ["", "## What this does not show", "",
          "Only the median trade size is matched; the spread of sizes (IQR) and the other size features stay free, so a residual size signal can remain in the matched negatives. The control and matched arms use one fixed configuration per cell (the development winner of E-028), not a new selection. "
          "Configurations A and B carry the X-26 inflation and swap is the labelled case (X-27): reported, not classified. Whatever the outcome, it concerns trade-size profiles of wallets, not owners or any person, and it does not change any RQ-a result on validation or the locked test.", "",
          "**Log:** `followup_results/followup_log.csv` (the total after this test is the multiplicity denominator; no significance claim)."]
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    if not args.no_log:
        for r in rows:
            explog.log_test("followup_size_matched.py", "dev", "f04_cell", {k: r[k] for k in ("arm", "cell", "eval", "subset")},
                            {k: (round(float(v_), 4) if isinstance(v_, (float, np.floating)) else v_) for k, v_ in r.items() if k not in ("arm", "cell", "eval", "subset")}, path=LOG_PATH)
        explog.log_test("followup_size_matched.py", "dev", "f04_balance", {}, {s: {k: (round(v_, 4) if isinstance(v_, float) else v_) for k, v_ in b_.items()} for s, b_ in balance.items()}, path=LOG_PATH)
        explog.log_test("followup_size_matched.py", "dev", "f04_verdict", {"rule": "declared in F-04"}, {"classes": cls, "gates": {"a_positives_equal": True, "b_control_refit_max_diff": gate_b, "c_folds_equal": True}}, path=LOG_PATH)
    log(f"wrote {args.out}")
    print("\n".join(L[-14:]))


if __name__ == "__main__":
    main()
