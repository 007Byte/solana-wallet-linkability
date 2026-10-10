"""RQ-a locked-test run (experiment E-034; docs/RQA_LOCKED_TEST_PROTOCOL.md). THE SINGLE CONFIRMATORY RUN FOR H2: run once, with Walker's go, from the commit tagged `rqa-locked-test-protocol`.

    python scripts/rqa_locked_test_run.py --go RUN-RQA-LOCKED-TEST-ONCE                     # the run (logged to results/rqa_test_run_log.csv, writes results/rqa_locked_test_run.md)
    python scripts/rqa_locked_test_run.py --window val --go REHEARSE-RQA-ON-VALIDATION      # dress rehearsal on the VALIDATION window with the same code (never logged, never the locked-test outputs)
    python scripts/rqa_locked_test_run.py --go RUN-RQA-LOCKED-TEST-ONCE --no-log --out FILE # replay for verification (must equal the logged result bit for bit)

What it does (everything fixed in the protocol before any test score existed):
  1. builds the window's pair sets (the primary variant: floor 5, deny-list, template filter off, positives capped at 10,000, 10:1 hard co-trader negatives) and their features P01 to P30, G01 to G06 by the code of
     scripts/pair_features_dev_read.py (P09 with the DEVELOPMENT standard deviations); on the locked test it requires the pair sets to equal those of the preparation E-033;
  2. trains B2 on ALL development pairs of each of the ten cells with the configuration CHOSEN ON VALIDATION in E-028 step 2b (frozen: the table in results/model_val_read.md; no choice is made on the window, no refit on
     validation) and B1 on the same pairs; scores the window's pairs; A0, S0, AS0 and the naive count are the label-free baselines from the same pairs;
  3. per cell and signal, full, restricted (co-trading positives against all negatives) and wallet-disjoint evaluations: AUPRC and AUC of B2 and each baseline, recall at 1% and 5% false-positive rate, and the paired
     component bootstrap of the AUPRC difference (B2 minus the best of A0, S0, AS0 on the same pairs; 2,000 repetitions for the nine family cells in the full and restricted evaluations, 500 otherwise);
  4. one-sided bootstrap p-value per cell and evaluation; a cell's p is the larger of its full and restricted p (it must pass in BOTH); Holm at 0.05 over the cells of the family (the signals that pass the small-cell rule of
     E-033); classes supported / not supported / reversed / underpowered; H2 is supported for a signal if its configuration C cell passes; a token-cluster bootstrap of the negatives (1,000 repetitions) is a reported check;
  5. writes results/rqa_locked_test_run.md, the log and git-ignored intermediates for scripts/verify_rqa_locked_test_run.py.
Nothing is chosen on the window; swap is descriptive only (X-27); configurations A and B carry the X-26 caveat.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score

sys.path.insert(0, str(Path(__file__).parent))
from model_dev_read import baseline_scores  # noqa: E402

from wallet_linking import config  # noqa: E402
from wallet_linking.baselines import b1, b2  # noqa: E402
from wallet_linking.eval import explog, heldout, matching  # noqa: E402
from wallet_linking.eval import pairfeatures as pf  # noqa: E402
from wallet_linking.eval.pairsets import SIGNALS, TEST_PREP_TOKEN, PairSets, components, metrics  # noqa: E402

GO, REHEARSAL_GO, TAG = "RUN-RQA-LOCKED-TEST-ONCE", "REHEARSE-RQA-ON-VALIDATION", "rqa-locked-test-protocol"
OUT_DEFAULT = config.REPO_ROOT / "results" / "rqa_locked_test_run.md"
D = config.REPO_ROOT / "data" / "derived"
REPS_FAMILY, REPS_OTHER, REPS_TOKEN, ALPHA = 2000, 500, 1000, 0.05
FAMILY = [("C", "funder"), ("C", "transfer"), ("C", "bundle"), ("A", "funder"), ("A", "transfer"), ("A", "bundle"), ("B:tier1", "funder"), ("B:tier1", "transfer"), ("B:bundle", "bundle")]
# content digests of the development training inputs, frozen with the protocol (sorted rows hashed; not file bytes, which the parquet writer does not fix)
FAMILY_NAMES = {(f"{c}:{s}" if c in ("C", "A") else c, s) for c, s in FAMILY}
FROZEN_DIGESTS = {"verify_pf_pairs.parquet": "352b6425c555d5cff1eb7e75e0ffc4db3658e9cf0b3767396f8e5e0a845a3cb8", "verify_pf_sd.parquet": "8194ae8b76f1f85ed1a95c9c47038fe44bf7645837da88778eda015ca2f09455"}
T0 = time.time()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def digest(df: pd.DataFrame) -> str:
    key = [c for c in ("signal", "label", "ia", "ib") if c in df.columns]
    d = df.sort_values(key).reset_index(drop=True) if key else df
    return hashlib.sha256(pd.util.hash_pandas_object(d, index=False).to_numpy().tobytes()).hexdigest()


def git(*a) -> str:
    return subprocess.run(["git", *a], capture_output=True, text=True, cwd=config.REPO_ROOT).stdout.strip()


def refuse(msg: str) -> None:
    sys.exit(f"refusing: this is the single confirmatory run of the RQ-a locked test (docs/RQA_LOCKED_TEST_PROTOCOL.md); {msg}")


def frozen_choice() -> dict:
    """cell -> chosen grid id, read from the tracked results file of E-028 step 2b (the choice among the 3 best configurations made on validation)"""
    out, on = {}, False
    for line in (config.REPO_ROOT / "results" / "model_val_read.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## Choice among"):
            on = True
        elif on and line.startswith("| ") and not line.startswith("| cell") and not line.startswith("|---"):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            out[c[0]] = int(c[3])
    assert len(out) == 10, out
    return out


def build_pairs(window: str, sd: tuple) -> tuple[pd.DataFrame, pd.DataFrame, "PairSets"]:
    ps = PairSets(window, log, test_token=TEST_PREP_TOKEN if window == "test" else "")
    con = ps.con
    v = ps.variant(5, False)
    parts = []
    for s in SIGNALS:
        p, _ = v.pos[s]
        neg, _ = ps.sample_negatives(v, s, 10)
        parts += [pd.DataFrame({"signal": s, "label": 1, "ia": p[:, 0], "ib": p[:, 1]}), pd.DataFrame({"signal": s, "label": 0, "ia": neg[:, 0], "ib": neg[:, 1]})]
    T = pd.concat(parts, ignore_index=True)
    U = T[["ia", "ib"]].drop_duplicates().sort_values(["ia", "ib"]).reset_index(drop=True)
    pairs = U.to_numpy()
    log(f"{len(T):,} pair rows ({len(U):,} distinct pairs)")
    pf.build_support(ps, np.unique(pairs.ravel()))
    F = pf.compute(con, pairs, v.act, sd)
    variants = {f"A_{s}": pf.allowed_signals("A", s) for s in SIGNALS}
    variants["B_tier1"] = pf.allowed_signals("B_tier1", "x")
    for name, allowed in variants.items():
        gg = pf.edge_graph_features(con, pairs, allowed)
        F[f"G05__{name}"], F[f"G06__{name}"] = gg["G05"].to_numpy(), gg["G06"].to_numpy()
    M = T.merge(pd.concat([U, F], axis=1), on=["ia", "ib"], how="left")
    M["key"] = M["ia"].to_numpy(np.int64) * 4294967296 + M["ib"].to_numpy(np.int64)
    W = con.execute("select d.wid, d.wallet from wd d").df()
    return M, W, ps


def negative_tokens(ps, M: pd.DataFrame) -> pd.DataFrame:
    """token of each negative pair: the shared token with |first-buy gap| < 30 s that has the earliest first buy (ties by mint), the qualifying token of eval/pairfeatures.py"""
    N = M[M["label"] == 0][["signal", "ia", "ib"]].drop_duplicates()
    ps.con.register("nq", N)
    t = ps.con.execute("""select signal, ia, ib, mint from (
                              select q.signal, q.ia, q.ib, a.mint, row_number() over (partition by q.signal, q.ia, q.ib order by least(a.ts, b.ts), a.mint) rn
                              from nq q join wt a on a.wid = q.ia join wt b on b.mint = a.mint and b.wid = q.ib where abs(a.ts - b.ts) < 30) where rn = 1""").df()
    ps.con.unregister("nq")
    return N.merge(t, on=["signal", "ia", "ib"], how="left")


def recall_at(pos: np.ndarray, neg: np.ndarray, fpr: float) -> float:
    return float((pos > np.quantile(neg, 1 - fpr)).mean())


def boot(y, sa, sb, pos_comp, seed, reps, neg_groups=None):
    """paired bootstrap of AUPRC(a) - AUPRC(b) and AUC(a) - AUC(b) on the same pairs: positive components resampled, negatives resampled (independently, or by token cluster if neg_groups is given)"""
    from wallet_linking.eval.pairsets import auc_rank
    rng = np.random.default_rng(seed)
    pi, ni = np.nonzero(y == 1)[0], np.nonzero(y == 0)[0]
    groups = pd.Series(np.arange(len(pi))).groupby(pos_comp).apply(np.asarray).tolist()
    d_pr, d_auc = np.empty(reps), np.empty(reps)
    for r in range(reps):
        p = pi[np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])]
        if neg_groups is None:
            n = ni[rng.integers(0, len(ni), len(ni))]
        else:
            n = ni[np.concatenate([neg_groups[i] for i in rng.integers(0, len(neg_groups), len(neg_groups))])]
        idx = np.r_[p, n]
        yy = y[idx]
        d_pr[r] = average_precision_score(yy, sa[idx]) - average_precision_score(yy, sb[idx])
        d_auc[r] = auc_rank(sa[p], sa[n]) - auc_rank(sb[p], sb[n])
    return d_pr, d_auc


def holm(pvals: dict) -> dict:
    order = sorted(pvals, key=lambda k: pvals[k])
    m, adj, run = len(order), {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * pvals[k]))
        adj[k] = run
    return adj


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--window", choices=["val", "test"], default="test")
    ap.add_argument("--go", default="")
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--out", type=Path, default=OUT_DEFAULT)
    ap.add_argument("--reps", type=int, default=0, help="override the bootstrap repetitions (rehearsal only)")
    args = ap.parse_args()
    W_ = args.window
    # ---- guards ----
    if W_ == "test":
        if args.go != GO:
            refuse("it needs Walker's go string, the protocol approved, committed, pushed and tagged, and a run once only.")
        if args.reps:
            refuse("--reps is for the rehearsal only.")
        if args.no_log:
            if args.out.resolve() == OUT_DEFAULT.resolve():
                refuse("a replay (--no-log) needs a different --out; it must not overwrite the result file.")
        else:
            if explog.RQA_TEST_RUN_LOG_PATH.exists() and explog.count(explog.RQA_TEST_RUN_LOG_PATH) > 0:
                refuse("a logged run already exists (results/rqa_test_run_log.csv): the run is made once.")
            if OUT_DEFAULT.exists():
                refuse("results/rqa_locked_test_run.md already exists: the run is made once.")
            if git("status", "--porcelain"):
                refuse("the working tree is not clean; the run is made at the commit tagged " + TAG + ".")
            if not git("rev-list", "-n", "1", TAG) or git("rev-parse", "HEAD") != git("rev-list", "-n", "1", TAG):
                refuse(f"HEAD is not the commit tagged {TAG}.")
    else:
        if args.go != REHEARSAL_GO:
            refuse(f"the rehearsal on the validation window needs --go {REHEARSAL_GO}.")
        if args.out.resolve() == OUT_DEFAULT.resolve():
            refuse("the rehearsal must not write the locked-test result file.")
        args.no_log = True
    record = (lambda *a, **k: None) if args.no_log else (lambda *a, **k: explog.log_test(*a, **k, path=explog.RQA_TEST_RUN_LOG_PATH))
    suf = "_test" if W_ == "test" else "_val"
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    # ---- frozen inputs ----
    Md, wd, sdd = rd("verify_pf_pairs.parquet"), rd("verify_pf_wallets.parquet"), rd("verify_pf_sd.parquet")
    dig = {"verify_pf_pairs.parquet": digest(Md), "verify_pf_sd.parquet": digest(sdd)}
    if W_ == "test" and any(FROZEN_DIGESTS[k] != v for k, v in dig.items()):
        refuse(f"the development training inputs differ from the frozen digests ({dig}).")
    Md["key"] = Md["ia"].to_numpy(np.int64) * 4294967296 + Md["ib"].to_numpy(np.int64)
    choice = frozen_choice()
    sd = (float(sdd["sd_ln_act"][0]), float(sdd["sd_size"][0]))
    in_family = None
    if W_ == "test":
        import csv
        with open(explog.RQA_TEST_PREP_LOG_PATH, newline="", encoding="utf-8") as f:
            rules = [json.loads(r["result"]) for r in csv.DictReader(f) if r["test"] == "small_cell_rule"]
        in_family = rules[-1]["in_family"]
    else:
        in_family = {"funder": True, "transfer": True, "bundle": True}
    # ---- the window's pairs and features ----
    Mt, Wt, ps = build_pairs(W_, sd)
    log("features built")
    if W_ == "test":
        prep = rd("verify_rqa_test_prep_pairs.parquet")
        pk = lambda d: set(zip(d["signal"], d["label"], d["ia"].astype(np.int64), d["ib"].astype(np.int64)))
        if pk(prep) != pk(Mt):
            refuse("the pair sets differ from those of the preparation (E-033); nothing was scored.")
        log("pair sets equal the preparation's")
    addr_d, addr_t = dict(zip(wd["wid"], wd["wallet"])), dict(zip(Wt["wid"], Wt["wallet"]))
    toks = negative_tokens(ps, Mt)
    # ---- models and scores ----
    results, score_rows = [], []
    for cell in heldout.cells():
        cols = heldout.columns(cell)
        ind_cols = [c for c in cols if c in ("G01", "G02", "G03", "G04")]
        com_col = next((c for c in cols if c.startswith("G05")), None)
        dd = Md[Md["signal"].isin(cell["train"])].drop_duplicates("key").reset_index(drop=True)
        tp = Mt[Mt["signal"].isin(cell["eval"])].drop_duplicates("key").reset_index(drop=True)
        g = choice[cell["name"]]
        m = b2.fit(dd[cols].to_numpy(float), dd["label"].to_numpy(), b2.GRID[g], matching.cell_seed("b2val", cell["name"], g))
        s_b2 = b2.score(m, tp[cols].to_numpy(float))
        s_b1 = np.full(len(tp), np.nan)
        if ind_cols or com_col:
            ind_d = dd[ind_cols].to_numpy(float) if ind_cols else np.zeros((len(dd), 0))
            com_d = dd[com_col].to_numpy(float) if com_col else np.zeros(len(dd))
            ind_t = tp[ind_cols].to_numpy(float) if ind_cols else np.zeros((len(tp), 0))
            com_t = tp[com_col].to_numpy(float) if com_col else np.zeros(len(tp))
            s_b1 = b1.B1().fit(ind_d, com_d, dd["label"].to_numpy()).score(ind_t, com_t)
        tp["b2"], tp["b1"] = s_b2, s_b1
        score_rows.append(pd.DataFrame({"cell": cell["name"], "key": tp["key"], "b2": s_b2, "b1": s_b1}))
        log(f"{cell['name']}: trained on {len(dd):,} development pairs (grid {g}), scored {len(tp):,} pairs")
        train_w = {addr_d[w] for w in np.unique(dd[["ia", "ib"]].to_numpy().ravel())}
        sc = tp.set_index("key")
        for sg in cell["eval"]:
            E = Mt[Mt["signal"] == sg].copy()
            E["b2"], E["b1"] = sc.loc[E["key"], "b2"].to_numpy(), sc.loc[E["key"], "b1"].to_numpy()
            E["disjoint"] = [(addr_t[a] not in train_w) and (addr_t[b] not in train_w) for a, b in zip(E["ia"], E["ib"])]
            fam = (cell["name"], sg) in FAMILY_NAMES and sg != "swap"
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
                mt = {k: {**metrics(v[yy == 1], v[yy == 0]), "recall_at_5pct_fpr": recall_at(v[yy == 1], v[yy == 0], 0.05)} for k, v in allsc.items()}
                best = max(["A0", "S0", "AS0"], key=lambda k: mt[k]["auprc"])
                pc = components(S.loc[S["label"] == 1, ["ia", "ib"]].to_numpy())
                reps = args.reps or (REPS_FAMILY if (fam and subset in ("full", "restricted")) else REPS_OTHER)
                seed_ns = "val_boot" if W_ == "val" else "rqa_test_boot"
                d_pr, d_auc = boot(yy, allsc["B2"], allsc[best], pc, matching.cell_seed(seed_ns, cell["name"], sg, subset), reps)
                row = {"cell": cell["name"], "eval": sg, "subset": subset, "n_pos": int(yy.sum()), "n_neg": int((yy == 0).sum()), "best_baseline": best, "metrics": mt, "reps": reps, "family": bool(fam),
                       "d_auprc": mt["B2"]["auprc"] - mt[best]["auprc"], "d_auprc_ci": [float(np.percentile(d_pr, 2.5)), float(np.percentile(d_pr, 97.5))],
                       "d_auc": mt["B2"]["auc"] - mt[best]["auc"], "d_auc_ci": [float(np.percentile(d_auc, 2.5)), float(np.percentile(d_auc, 97.5))],
                       "p_one_sided": float((1 + (d_pr <= 0).sum()) / (reps + 1)), "chosen_grid": g}
                if fam and subset == "full":      # token-cluster bootstrap of the negatives: a reported check, not a gate
                    tk = toks[toks["signal"] == sg].set_index(["ia", "ib"])["mint"]
                    neg_tok = tk.reindex(list(zip(S.loc[S["label"] == 0, "ia"], S.loc[S["label"] == 0, "ib"]))).fillna("none").to_numpy()
                    ng = pd.Series(np.arange(len(neg_tok))).groupby(neg_tok).apply(np.asarray).tolist()
                    r2 = args.reps or REPS_TOKEN
                    d2, _ = boot(yy, allsc["B2"], allsc[best], pc, matching.cell_seed(seed_ns + "_tok", cell["name"], sg, subset), r2, ng)
                    row["token_ci"] = [float(np.percentile(d2, 2.5)), float(np.percentile(d2, 97.5))]
                    row["token_p"] = float((1 + (d2 <= 0).sum()) / (r2 + 1))
                    row["token_clusters"] = len(ng)
                results.append(row)
                record("rqa_locked_test_run.py", "test", "cell_result", {"cell": cell["name"], "eval": sg, "subset": subset},
                       {"n_pos": row["n_pos"], "n_neg": row["n_neg"], "best_baseline": best, "auprc_b2": round(mt["B2"]["auprc"], 4), "auprc_best": round(mt[best]["auprc"], 4), "d_auprc": round(row["d_auprc"], 4),
                        "ci": [round(x, 4) for x in row["d_auprc_ci"]], "p": round(row["p_one_sided"], 5), "auc_b2": round(mt["B2"]["auc"], 4), "auc_best": round(mt[best]["auc"], 4), "chosen_grid": g})
                log(f"{cell['name']} {sg} {subset}: Delta AUPRC {row['d_auprc']:+.3f} {row['d_auprc_ci']} p {row['p_one_sided']:.4f}")
    # ---- Holm over the family ----
    R = {(r["cell"], r["eval"], r["subset"]): r for r in results if not r.get("skipped")}
    fam_cells = {}
    for cfg, sg in FAMILY:
        name = f"{cfg}:{sg}" if cfg in ("C", "A") else cfg
        if not in_family.get(sg, False):
            fam_cells[(name, sg)] = {"status": "underpowered (small-cell rule), no test"}
            continue
        f, r_ = R.get((name, sg, "full")), R.get((name, sg, "restricted"))
        if f is None or r_ is None:
            fam_cells[(name, sg)] = {"status": "underpowered (too few pairs), no test"}
            continue
        fam_cells[(name, sg)] = {"p_full": f["p_one_sided"], "p_restricted": r_["p_one_sided"], "p": max(f["p_one_sided"], r_["p_one_sided"]), "d_full": f["d_auprc"], "ci_full": f["d_auprc_ci"],
                                 "d_restricted": r_["d_auprc"], "ci_restricted": r_["d_auprc_ci"]}
    testable = {k: v["p"] for k, v in fam_cells.items() if "p" in v}
    adj = holm(testable)
    for k, v in fam_cells.items():
        if "p" in v:
            v["p_holm"] = adj[k]
            v["status"] = "supported" if adj[k] <= ALPHA else ("reversed" if v["ci_full"][1] < 0 else "not supported")
    h2 = {sg: (fam_cells[(f"C:{sg}", sg)].get("status") == "supported") for sg in ("funder", "transfer", "bundle")}
    record("rqa_locked_test_run.py", "test", "holm", {"alpha": ALPHA, "family_size": len(testable)},
           {"cells": {f"{k[0]}|{k[1]}": {kk: (round(vv, 5) if isinstance(vv, float) else vv) for kk, vv in v.items() if kk in ("p", "p_holm", "status")} for k, v in fam_cells.items()}})
    record("rqa_locked_test_run.py", "test", "verdict", {}, {"h2_supported_by_signal": h2, "commit": git("rev-parse", "HEAD")})
    # ---- intermediates for the verifier ----
    O = pd.concat(score_rows, ignore_index=True)
    con.register("o_df", O)
    con.execute(f"copy (select * from o_df) to '{(D / f'verify_rqa_run_scores{suf}.parquet').as_posix()}' (format parquet)")
    con.register("m_df", Mt)
    con.execute(f"copy (select * from m_df) to '{(D / f'verify_rqa_run_pairs{suf}.parquet').as_posix()}' (format parquet)")
    con.register("w_df", Wt)
    con.execute(f"copy (select * from w_df) to '{(D / f'verify_rqa_run_wallets{suf}.parquet').as_posix()}' (format parquet)")
    con.register("t_df", toks.dropna())
    con.execute(f"copy (select * from t_df) to '{(D / f'verify_rqa_run_tokens{suf}.parquet').as_posix()}' (format parquet)")
    (D / f"verify_rqa_run_results{suf}.json").write_text(json.dumps({"results": results, "family": {f"{k[0]}|{k[1]}": v for k, v in fam_cells.items()}, "h2": h2, "digests": dig, "choice": choice, "in_family": in_family}))
    # ---- report ----
    f3 = lambda x: f"{x:.3f}"
    L = [f"# RQ-a {'locked-test run (E-034; CONFIRMATORY, run once)' if W_ == 'test' else 'DRESS REHEARSAL on the VALIDATION window (not a result; code check only)'}", "",
         f"Generated by `scripts/rqa_locked_test_run.py` at commit `{git('rev-parse', 'HEAD')[:10]}` (protocol `docs/RQA_LOCKED_TEST_PROTOCOL.md`, tag `{TAG}`). "
         "B2 was trained on all development pairs of each cell with the configuration chosen on validation (E-028 step 2b; frozen; nothing is chosen on this window). Positives are pairs linked by a public signal, a proxy for common control; "
         "swap is descriptive only (X-27); configurations A and B carry the X-26 caveat. Comparison: B2 minus the best of A0, S0, AS0 on the same pairs (AUPRC at 10:1); paired component bootstrap.", "",
         "## 1. Confirmatory family (Holm at 0.05, one-sided; a cell must pass in the full AND the restricted evaluation)", "",
         "| cell | signal | Delta AUPRC full [95% CI] | Delta AUPRC restricted [95% CI] | p (larger of the two) | Holm-adjusted p | class |", "|---|---|---|---|---|---|---|"]
    for (name, sg), v in fam_cells.items():
        if "p" in v:
            L.append(f"| {name} | {sg} | {v['d_full']:+.3f} [{v['ci_full'][0]:+.3f}, {v['ci_full'][1]:+.3f}] | {v['d_restricted']:+.3f} [{v['ci_restricted'][0]:+.3f}, {v['ci_restricted'][1]:+.3f}] | {v['p']:.4f} | {v['p_holm']:.4f} | **{v['status']}** |")
        else:
            L.append(f"| {name} | {sg} | | | | | {v['status']} |")
    L += ["", "**H2 by signal (configuration C cell passes):** " + ", ".join(f"{sg}: {'supported' if ok else 'not supported / not tested'}" for sg, ok in h2.items()) + ".", "",
          "Wording (protocol section 7, applied mechanically): for a supported signal, \"In the locked-test window, a gradient-boosting model on behavioural pair features, fixed beforehand, separated [signal]-linked pairs from hard co-trader negatives better than the best label-free baseline "
          "(AUPRC difference and interval above). The positives are pairs linked by a public signal, a proxy for common control in a bot-heavy population; the model measures same-script similarity, not ownership.\"", ""]
    for subset, title in (("full", "Full evaluation (10:1)"), ("restricted", "Restricted evaluation (co-trading positives against all negatives)"), ("wallet-disjoint", "Wallet-disjoint (no wallet among the cell's development training wallets; descriptive)")):
        L += [f"## {title}", "", "| cell | evaluated on | positives | negatives | best baseline (AUPRC) | B2 AUPRC | B2 minus best, AUPRC [95% CI] | B2 AUC | best AUC | B2 recall @1% FPR | B2 recall @5% FPR | B1 AUPRC | naive P13 AUPRC | bootstrap reps |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for r in results:
            if r["subset"] != subset:
                continue
            if r.get("skipped"):
                L.append(f"| {r['cell']} | {r['eval']} | {r['n_pos']:,} | {r['n_neg']:,} | too few pairs | | | | | | | | | |")
                continue
            mm, bb = r["metrics"], r["best_baseline"]
            L.append(f"| {r['cell']} | {r['eval']}{' (labelled case)' if r['eval'] == 'swap' else ''} | {r['n_pos']:,} | {r['n_neg']:,} | {bb} ({f3(mm[bb]['auprc'])}) | {f3(mm['B2']['auprc'])} | {r['d_auprc']:+.3f} [{r['d_auprc_ci'][0]:+.3f}, {r['d_auprc_ci'][1]:+.3f}] | {f3(mm['B2']['auc'])} | {f3(mm[bb]['auc'])} | "
                     f"{f3(mm['B2']['recall_at_1pct_fpr'])} | {f3(mm['B2']['recall_at_5pct_fpr'])} | {f3(mm['B1']['auprc']) if 'B1' in mm else 'n/a'} | {f3(mm['naive P13']['auprc'])} | {r['reps']} |")
        L.append("")
    L += ["## Token-cluster bootstrap of the negatives (check, not a gate; full evaluation, family cells)", "", "| cell | signal | Delta AUPRC [95% CI], negatives resampled by token cluster | clusters | one-sided p |", "|---|---|---|---|---|"]
    for r in results:
        if r.get("token_ci"):
            L.append(f"| {r['cell']} | {r['eval']} | {r['d_auprc']:+.3f} [{r['token_ci'][0]:+.3f}, {r['token_ci'][1]:+.3f}] | {r['token_clusters']:,} | {r['token_p']:.4f} |")
    L += ["", "## Frozen inputs", "", "| item | value |", "|---|---|"] + [f"| digest of `{k}` (sorted rows) | {v} |" for k, v in dig.items()] + [f"| chosen grid per cell (from `results/model_val_read.md`) | {choice} |", f"| signals in the Holm family (E-033 small-cell rule) | {in_family} |"]
    L += ["", "## Not shown by this file", "", "Floor and template sensitivity, bucket-offset check, failure analysis and the stability table are secondary analyses made after this result is recorded (protocol section 6); none can change the classes above."]
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    log(f"wrote {args.out}")


if __name__ == "__main__":
    main()
