"""Independent check of the RQ-c simulation (E-042; scripts/rqc_simulation.py). Validation window.

    python scripts/verify_rqc_simulation.py [--suffix _smoke|_reh|""] [--selftest] [--quick]

Without calling the producing script's functions (the project's seed function `matching.cell_seed` and the independent helper `comp_labels` of scripts/verify_rqa_locked_test_run.py are shared):
  1. the control: the saved control scores reproduce the logged E-028 step 2b AUPRC of every signal (6e-5); every condition keeps n_pos + n_pos_dropped = the number of positive pairs;
  2. the evader of each pair is the one chosen by the seeded coin flip and the partner is the other wallet of the pair;
  3. G2, the perturbation is what it says: for a seeded sample of evaders per practice (primary strength) the evader's base rows are re-read from the raw PnL table (wallet-token rows of the window) and the perturbed rows are
     rebuilt with the saved draws by independent code (jitter: size x exp(sigma x draw); delay: times and slots shifted, the entry rank recomputed by a join against all other wallets' first-buy keys; rotation: blocks of k tokens by
     (first buy, mint); fresh wallet: tokens first bought at or after the cut) and compared with the saved rows (1e-9); the entry rank and buyer count of the unperturbed practices are recomputed too;
  4. the features of the sampled perturbed pairs (activity, token count, size median and IQR, the AS0 distance, the hour-of-day cosine, the shared-token count with the qualifying token excluded and the timing shares and medians)
     are recomputed from the rebuilt rows and the partner's raw rows and compared with the saved features (1e-9, NaN where NaN);
  5. every result row (signal, practice, strength, variant) is recomputed from the saved scores and control scores with sklearn: counts, AUPRC and AUC of control and perturbed, drops (1e-9); the paired bootstrap is re-implemented
     (same scheme and seed) for the four family cells and a sample of the others; Holm and the verdict are re-derived; the logged rows equal the result rows (when the run was logged);
  6. the report contains no identifier-like string.
`--selftest` corrupts copies (200 perturbed scores, one rebuilt row value, a result row) and requires the checks to FAIL.
Not covered: the pair-feature code for the features not listed in 4 (scripts/verify_pair_features.py), the frozen models and the control (E-034, E-035), the slot features P24 and P25.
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
from sklearn.metrics import average_precision_score, roc_auc_score

sys.path.insert(0, str(Path(__file__).parent))
import verify_rqa_locked_test_run as v34  # noqa: E402  (independent helper comp_labels)

from wallet_linking import config  # noqa: E402
from wallet_linking.eval import explog, matching, splits  # noqa: E402

D = config.REPO_ROOT / "data" / "derived"
FAILS: list[str] = []
SLOT_S, ALPHA = 0.4, 0.05
SIGMA, DELAY, ROT, FRESH = 0.5, 300, 10, 0.5       # the primary strengths of the protocol
PRACTICE_ARG = {"size_jitter": SIGMA, "delayed_entry": DELAY, "rotation": ROT, "fresh_wallet": FRESH}


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def ap(y, s):
    return float(average_precision_score(y, s))


def boot(pc, pp, nc, npp, comp, seed, reps):
    rng = np.random.default_rng(seed)
    order = pd.Series(np.arange(len(pc))).groupby(comp).apply(np.asarray).tolist()
    ny = len(nc)
    out = np.empty(reps)
    for r in range(reps):
        p = np.concatenate([order[i] for i in rng.integers(0, len(order), len(order))])
        n = rng.integers(0, ny, ny)
        y = np.r_[np.ones(len(p)), np.zeros(len(n))]
        out[r] = ap(y, np.r_[pc[p], nc[n]]) - ap(y, np.r_[pp[p], npp[n]])
    return out


def holm(p):
    order = sorted(p, key=lambda k: p[k])
    m, adj, run = len(order), {}, 0.0
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * p[k]))
        adj[k] = run
    return adj


def feats_from_rows(ra: pd.DataFrame, rb: pd.DataFrame, act_a: float, act_b: float, sd) -> dict:
    """the affected pair features from two wallets' wallet-token rows (ts = first-buy time, ss = SOL spent, mint)"""
    out = {}
    la, lb = np.log(act_a), np.log(act_b)
    ta, tb = np.log(len(ra)), np.log(len(rb))

    def prof(r):
        v = np.log(r.loc[r["ss"] > 0, "ss"].to_numpy(float))
        m = float(np.median(v)) if len(v) else np.nan
        iqr = float(np.quantile(v, 0.75) - np.quantile(v, 0.25)) if len(v) else np.nan
        h = np.bincount(((r["ts"].to_numpy(np.int64) % 86400) // 3600).astype(int), minlength=24).astype(float)
        return m, iqr, h / max(h.sum(), 1)
    (ma, qa, ha), (mb, qb, hb) = prof(ra), prof(rb)
    out.update(P01=abs(la - lb), P02=min(la, lb), P03=max(la, lb), P04=abs(ta - tb), P05=abs(ma - mb), P06=min(ma, mb), P07=max(ma, mb), P08=abs(qa - qb),
               P09=float(np.sqrt(((la - lb) / sd[0]) ** 2 + ((ma - mb) / sd[1]) ** 2)))
    den = np.sqrt((ha ** 2).sum() * (hb ** 2).sum())
    out["P29"] = float((ha * hb).sum() / den) if den > 0 else np.nan
    sh = ra[["mint", "ts"]].merge(rb[["mint", "ts"]], on="mint", suffixes=("_a", "_b"))
    sh["dt"] = (sh["ts_a"] - sh["ts_b"]).abs()
    sh["tmin"] = sh[["ts_a", "ts_b"]].min(axis=1)
    near = sh[sh["dt"] < 30].sort_values(["tmin", "mint"])
    excl = set(near["mint"].iloc[:1]) if len(near) else set()
    sk = sh[~sh["mint"].isin(excl)]
    s = len(sk)
    out["P13"] = float(s)
    ok = s >= 3
    for col, thr in (("P17", 1), ("P18", 5), ("P19", 30)):
        out[col] = float((sk["dt"] <= thr).mean()) if ok else np.nan
    out["P20"] = float(sk["dt"].median()) if ok else np.nan
    out["P21"] = float(np.log1p(sk["dt"]).median()) if ok else np.nan
    return out


def run(suffix: str, quick: bool, corrupt: bool = False) -> None:
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    R = json.loads((D / f"verify_rqc_results{suffix}.json").read_text())
    rows, meta = R["results"], R["meta"]
    ctl, sc, draws, feats = rd(f"verify_rqc_control{suffix}.parquet"), rd(f"verify_rqc_scores{suffix}.parquet"), rd(f"verify_rqc_draws{suffix}.parquet"), rd(f"verify_rqc_features{suffix}.parquet")
    sym = rd(f"verify_rqc_sym{suffix}.parquet") if (D / f"verify_rqc_sym{suffix}.parquet").exists() else pd.DataFrame(columns=["signal", "practice", "strength", "iid", "key", "score"])
    signals = meta["signals"]
    if corrupt:                      # broad corruptions, so that each check must catch its own: perturbed scores of one practice, rebuilt rows of another, saved features of a third, one result row
        sc = sc.copy()
        i = sc.index[sc["practice"] == "fresh_wallet"][:200]
        sc.loc[i, "score"] = sc.loc[i, "score"].to_numpy() - 3.0
        draws = draws.copy()
        draws.loc[draws["practice"] == "size_jitter", "ss"] = draws.loc[draws["practice"] == "size_jitter", "ss"] * 1.5
        feats = feats.copy()
        feats.loc[feats["practice"] == "delayed_entry", "P05"] = feats.loc[feats["practice"] == "delayed_entry", "P05"] + 0.1
        rows = json.loads(json.dumps(rows))
        rows[0]["drop"] += 0.02
    # ---------------------------------------------------------------- 1. control and counts
    lg = pd.read_csv(explog.RQA_VAL_LOG_PATH)
    lg = lg[(lg["script"] == "model_val_read.py") & (lg["test"] == "model_cell")]
    logged = {}
    for p, r in zip(lg["params"], lg["result"]):
        q = json.loads(p)
        logged[(q["cell"], q["eval"], q["subset"])] = json.loads(r)
    E1, NEG = {}, {}
    ok_ctl = True
    for s in signals:
        c = ctl[ctl["cell"] == f"C:{s}"]
        full = c[c["signal"] == s]
        ok_ctl &= abs(ap(full["label"].to_numpy(), full["b2"].to_numpy()) - logged[(f"C:{s}", s, "full")]["auprc_b2"]) < 6e-5
        E1[s] = c[(c["label"] == 1) & (c["used"])].drop_duplicates("key").sort_values("key").reset_index(drop=True)
        NEG[s] = c[(c["label"] == 0) & (c["used"])].drop_duplicates("key").sort_values("key").reset_index(drop=True)
    check(ok_ctl, "the saved control scores reproduce the logged E-028 step 2b AUPRC of every signal (6e-5)")
    ok_cnt = all(r["n_pos"] + r["n_pos_dropped"] == len(E1[r["signal"]]) for r in rows)
    check(ok_cnt, f"every condition keeps n_pos + n_pos_dropped = the number of positive pairs ({len(rows)} result rows)")
    # ---------------------------------------------------------------- 2. evaders
    bad_ev = 0
    for s in signals:
        coin = np.random.default_rng(matching.cell_seed("rqc_evader", s, "pos")).integers(0, 2, len(E1[s]))
        ev = np.where(coin == 0, E1[s]["ia"], E1[s]["ib"]).astype(np.int64)
        part = np.where(coin == 0, E1[s]["ib"], E1[s]["ia"]).astype(np.int64)
        f = feats[(feats["signal"] == s)]
        for practice, g in f.groupby("practice"):
            g = g.drop_duplicates(["iid", "wid_new"])
            bad_ev += int((g["partner"].to_numpy() != part[g["iid"].to_numpy()]).sum())
        dr = draws[draws["signal"] == s].drop_duplicates(["iid", "practice"])
        bad_ev += int((dr["ev_wid"].to_numpy() != ev[dr["iid"].to_numpy()]).sum())
    check(bad_ev == 0, f"the evader of every sampled pair is the one chosen by the seeded coin flip and the partner is the other wallet ({bad_ev} violations)")
    # ---------------------------------------------------------------- 3. the perturbed rows rebuilt from the raw PnL table
    wal = rd("verify_rqa_run_wallets_val.parquet")
    wid2w = dict(zip(wal["wid"], wal["wallet"]))
    w2wid = {w: i for i, w in wid2w.items()}
    a, b = splits.bounds("val")
    pnl = (D / "wallet_token_pnl_pre.parquet").as_posix()
    rng = np.random.default_rng(matching.cell_seed("rqc_verify_sample", suffix))
    n_samp = 15 if quick else 60
    samples = {}
    for s in signals:
        for practice in PRACTICE_ARG:
            dr = draws[(draws["signal"] == s) & (draws["practice"] == practice)]
            iids = np.sort(dr["iid"].unique())
            samples[(s, practice)] = rng.choice(iids, min(n_samp, len(iids)), replace=False)
    bad_rows = bad_er = bad_n = n_checked = 0
    for (s, practice), iids in samples.items():
        dr = draws[(draws["signal"] == s) & (draws["practice"] == practice) & (draws["iid"].isin(iids))].copy()
        evw = dr["ev_wid"].unique()
        con.register("evw", pd.DataFrame({"wallet": [wid2w[int(w)] for w in evw]}))
        base = con.execute(f"""select wallet, mint, first_buy_ts ts0, first_buy_key fk0, n_swaps ns0, sol_spent ss0, last_sell_ts ls0 from read_parquet('{pnl}')
                               where wallet in (select wallet from evw) and first_buy_key is not null and n_swaps > 0 and not is_dev and first_buy_ts >= {a} and first_buy_ts < {b}""").df()
        base["ev_wid"] = base["wallet"].map(w2wid)
        m = dr.merge(base, on=["ev_wid", "mint"], how="left")
        if m["ts0"].isna().any():
            bad_rows += int(m["ts0"].isna().sum())
            continue
        k = PRACTICE_ARG[practice]
        exp_ss, exp_ts, exp_ls = m["ss0"].to_numpy(float), m["ts0"].to_numpy(float), m["ls0"].to_numpy(float)
        exp_fk = m["fk0"].to_numpy(np.int64)
        shift = np.zeros(len(m), np.int64)
        if practice == "size_jitter":
            exp_ss = m["ss0"].to_numpy(float) * np.exp(SIGMA * m["draw"].to_numpy(float))
        elif practice == "delayed_entry":
            exp_ts = m["ts0"].to_numpy(float) + m["draw"].to_numpy(float)
            exp_ls = m["ls0"].to_numpy(float) + m["draw"].to_numpy(float)
            shift = np.rint(m["draw"].to_numpy(float) / SLOT_S).astype(np.int64)
        exp_slot = exp_fk // 100000 + shift
        terms = {"ts": int((~np.isclose(m["ts"].to_numpy(float), exp_ts, rtol=0, atol=1e-9)).sum()), "slot_new": int((m["slot_new"].to_numpy(np.int64) != exp_slot).sum()),
                 "slot_base": int((m["slot"].to_numpy(np.int64) != exp_fk // 100000).sum()), "ss": int((~np.isclose(m["ss"].to_numpy(float), exp_ss, rtol=1e-12, atol=1e-12, equal_nan=True)).sum()),
                 "ls": int((~np.isclose(m["ls"].to_numpy(float), exp_ls, rtol=0, atol=1e-9, equal_nan=True)).sum()), "fk": int((m["fk"].to_numpy(np.int64) != exp_fk).sum()),
                 "ns": int((m["ns"].to_numpy(float) != m["ns0"].to_numpy(float)).sum())}
        for t_, v_ in terms.items():
            if v_:
                print(f"      {s} / {practice}: {v_} rows differ in {t_}")
        bad_rows += sum(terms.values())
        # practices that select or group rows
        if practice == "rotation":
            for iid, g in base.merge(pd.DataFrame({"ev_wid": dr[dr["iid"].isin(iids)].groupby("iid")["ev_wid"].first(), "iid": dr[dr["iid"].isin(iids)].groupby("iid")["ev_wid"].first().index}), on="ev_wid").groupby("iid"):
                g = g.sort_values(["ts0", "mint"]).reset_index(drop=True)
                want = (np.arange(len(g)) // k)
                got = dr[dr["iid"] == iid].set_index("mint")["block"]
                bad_rows += int((got.reindex(g["mint"]).to_numpy() != want).sum()) + int(len(got) != len(g))
        if practice == "fresh_wallet":
            cut = a + FRESH * (b - a)
            for iid, g in base.merge(pd.DataFrame({"ev_wid": dr.groupby("iid")["ev_wid"].first(), "iid": dr.groupby("iid")["ev_wid"].first().index}), on="ev_wid").groupby("iid"):
                want = set(g.loc[g["ts0"] >= cut, "mint"])
                got = set(dr.loc[dr["iid"] == iid, "mint"])
                bad_rows += int(want != got)
        # entry rank and buyer count, recomputed by a join against all other wallets' first-buy keys
        newkey = (exp_fk + shift * 100000).astype(np.int64)
        samp = pd.DataFrame({"rid": np.arange(len(m)), "mint": m["mint"], "wallet": m["wallet"], "nk": newkey, "evw": m["ev_wid"].to_numpy(np.int64)})
        con.register("samp", samp)
        con.register("wmap", pd.DataFrame({"wallet": list(w2wid.keys()), "wid": list(w2wid.values())}))
        er = con.execute(f"""select s.rid, 1 + count(*) filter (where p.first_buy_key < s.nk) + count(*) filter (where p.first_buy_key = s.nk and w.wid < s.evw) er,
                                    count(*) + 1 nn from samp s join read_parquet('{pnl}') p on p.mint = s.mint and p.wallet <> s.wallet
                                    join wmap w on w.wallet = p.wallet where p.first_buy_key is not null and p.n_swaps > 0 and not p.is_dev and p.first_buy_ts >= {a} and p.first_buy_ts < {b}
                                    group by s.rid""").df().set_index("rid").reindex(np.arange(len(m)))
        bad_er += int((er["er"].fillna(1).to_numpy(np.int64) != m["er"].to_numpy(np.int64)).sum())
        bad_n += int((er["nn"].fillna(1).to_numpy(np.int64) != m["n"].to_numpy(np.int64)).sum())
        n_checked += len(m)
        con.unregister("samp")
        con.unregister("wmap")
    check(bad_rows == 0, f"the perturbed wallet-token rows of {sum(len(v) for v in samples.values())} sampled evaders ({n_checked:,} rows) rebuilt from the raw PnL table and the saved draws equal the saved rows ({bad_rows} violations)")
    check(bad_er == 0 and bad_n == 0, f"the entry rank (recomputed by a join against all other wallets) and the buyer count of the same rows equal the saved ones ({bad_er} and {bad_n} violations)")
    # ---------------------------------------------------------------- 4. the affected features of the sampled perturbed pairs
    sdd = rd("verify_pf_sd.parquet")
    sd = (float(sdd["sd_ln_act"][0]), float(sdd["sd_size"][0]))
    cols = ["P01", "P02", "P03", "P04", "P05", "P06", "P07", "P08", "P09", "P13", "P17", "P18", "P19", "P20", "P21", "P29"]
    bad_f = n_f = 0
    for (s, practice), iids in samples.items():
        sub_iids = iids[: (5 if quick else 20)]
        dr = draws[(draws["signal"] == s) & (draws["practice"] == practice) & (draws["iid"].isin(sub_iids))]
        ft = feats[(feats["signal"] == s) & (feats["practice"] == practice) & (feats["iid"].isin(sub_iids))]
        partners = ft["partner"].unique()
        con.register("pw", pd.DataFrame({"wallet": [wid2w[int(w)] for w in partners]}))
        prow = con.execute(f"""select wallet, mint, first_buy_ts ts, n_swaps ns, sol_spent ss from read_parquet('{pnl}') where wallet in (select wallet from pw)
                               and first_buy_key is not null and n_swaps > 0 and not is_dev and first_buy_ts >= {a} and first_buy_ts < {b}""").df()
        prow["wid"] = prow["wallet"].map(w2wid)
        for r in ft.itertuples():
            rows_e = dr[dr["wid_new"] == r.wid_new][["mint", "ts", "ss", "ns"]]
            rows_p = prow[prow["wid"] == r.partner][["mint", "ts", "ss", "ns"]]
            if rows_e.empty:
                continue
            act_e = float(rows_e["ns"].sum()) if practice in ("rotation", "fresh_wallet") else float(draws[(draws["signal"] == s) & (draws["practice"] == practice) & (draws["iid"] == r.iid)]["ns"].sum())
            f = feats_from_rows(rows_p, rows_e, float(rows_p["ns"].sum()), act_e, sd)
            for c in cols:
                got = getattr(r, c)
                exp = f[c]
                if pd.isna(exp) != pd.isna(got) or (not pd.isna(exp) and abs(exp - got) > 1e-9 * max(1.0, abs(exp))):
                    bad_f += 1
            n_f += 1
    check(bad_f == 0, f"{len(cols)} affected features recomputed from the rebuilt rows and the partner's raw rows equal the saved features for {n_f} sampled perturbed pairs ({bad_f} mismatches)")
    # ---------------------------------------------------------------- 5. every result row recomputed from the saved scores
    bad_m = n_rows = 0
    cache = {}
    for r in rows:
        s, practice, strength, variant = r["signal"], r["practice"], r["strength"], r["variant"]
        pc_all = E1[s]["b2"].to_numpy()
        nc_all = NEG[s]["b2"].to_numpy()
        g = sc[(sc["signal"] == s) & (sc["practice"] == practice) & np.isclose(sc["strength"].astype(float), float(strength))]
        if practice == "rotation":
            agg = g.groupby("iid")["score"].agg(["mean", "max"]).reindex(np.arange(len(pc_all)))
            pos_p = agg["max"].to_numpy() if variant == "max_aggregate" else agg["mean"].to_numpy()
        else:
            pos_p = g.set_index("iid")["score"].reindex(np.arange(len(pc_all))).to_numpy()
        neg_p = None
        if variant == "symmetric":
            gs = sym[(sym["signal"] == s) & (sym["practice"] == practice) & np.isclose(sym["strength"].astype(float), float(strength))]
            neg_p = gs.set_index("iid")["score"].reindex(np.arange(len(nc_all))).to_numpy()
        keep = ~np.isnan(pos_p)
        pc, pp = pc_all[keep], pos_p[keep]
        if neg_p is None:
            nc, npp = nc_all, nc_all
        else:
            nk = ~np.isnan(neg_p)
            nc, npp = nc_all[nk], neg_p[nk]
        y1, y2 = np.r_[np.ones(len(pc)), np.zeros(len(nc))], np.r_[np.ones(len(pp)), np.zeros(len(npp))]
        apc, app = ap(y1, np.r_[pc, nc]), ap(y2, np.r_[pp, npp])
        aucc, aucp = roc_auc_score(y1, np.r_[pc, nc]), roc_auc_score(y2, np.r_[pp, npp])
        good = (r["n_pos"] == int(keep.sum()) and r["n_pos_dropped"] == int((~keep).sum()) and r["n_neg"] == len(nc) and abs(apc - r["auprc_control"]) < 1e-9 and abs(app - r["auprc_perturbed"]) < 1e-9
                and abs((apc - app) - r["drop"]) < 1e-9 and abs(aucc - r["auc_control"]) < 1e-9 and abs(aucp - r["auc_perturbed"]) < 1e-9)
        bad_m += int(not good)
        n_rows += 1
        cache[(s, practice, str(strength), variant)] = (pc, pp, nc, npp, E1[s][["ia", "ib"]].to_numpy()[keep], r)
    check(bad_m == 0, f"counts, AUPRC and AUC of control and perturbed, and the drop recomputed with sklearn for {n_rows} result rows ({bad_m} mismatches)")
    # bootstrap: family cells and a sample of the others
    fam = [k for k, v in cache.items() if k[0] == "transfer" and k[3] == "primary" and v[5]["primary_strength"]]
    other = [k for k in cache if k not in fam]
    rngb = np.random.default_rng(matching.cell_seed("rqc_verify_boot", suffix))
    pick = fam + [other[i] for i in rngb.choice(len(other), min(2 if quick else 4, len(other)), replace=False)]
    bad_b = 0
    for k in pick:
        pc, pp, nc, npp, pairs, r = cache[k]
        d = boot(pc, pp, nc, npp, v34.comp_labels(pairs), matching.cell_seed("rqc_boot", r["signal"], r["practice"], r["strength"], r["variant"]), r["reps"])
        bad_b += int(abs(np.percentile(d, 2.5) - r["lo"]) > 1e-9 or abs(np.percentile(d, 97.5) - r["hi"]) > 1e-9 or abs((1 + (d <= 0).sum()) / (r["reps"] + 1) - r["p_one_sided"]) > 1e-12)
    check(bad_b == 0, f"the paired bootstrap re-implemented for {len(pick)} cells (the four family cells and a sample) equals the saved intervals and p-values ({bad_b} mismatches)")
    famrows = [cache[k][5] for k in fam]
    pv = {r["practice"]: r["p_one_sided"] for r in famrows}
    adj = holm(pv) if pv else {}
    ver = {}
    for r in famrows:
        ver[r["practice"]] = "reversed" if (r["drop"] < 0 and r["hi"] < 0) else ("supported" if (adj[r["practice"]] <= ALPHA and r["drop"] > 0) else "not supported")
    check(adj == R["holm_adjusted"] or all(abs(adj[k] - R["holm_adjusted"][k]) < 1e-12 for k in adj), "the Holm-adjusted p-values re-derived from the saved p-values equal the saved ones")
    check(ver == R["verdict"], f"the verdict of the four practices re-derived by the declared rule equals the saved one ({ver})")
    # the logged rows (when the run was logged)
    log_path = explog.RQC_RUN_LOG_PATH
    if suffix == "" and log_path.exists():
        lgr = {}
        with open(log_path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r["script"] == "rqc_simulation.py" and r["test"] == "cell_result":
                    p = json.loads(r["params"])
                    lgr[(p["signal"], p["practice"], str(p["strength"]), p["variant"])] = json.loads(r["result"])
        bad_l = sum(1 for k, v in cache.items() if k not in lgr or abs(lgr[k]["drop"] - v[5]["drop"]) > 6e-5)
        check(bad_l == 0 and len(lgr) == len(cache), f"the logged rows equal the result rows ({len(lgr)} logged, {bad_l} mismatches)")
    out = config.REPO_ROOT / "results" / "rqc_simulation.md"
    if suffix == "" and out.exists():
        t = out.read_text(encoding="utf-8")
        check(not re.search(r"\d{15,}", t) and not re.search(r"[1-9A-HJ-NP-Za-km-z]{32,}", t), "the report contains no identifier-like string")


def main() -> None:
    suffix = sys.argv[sys.argv.index("--suffix") + 1] if "--suffix" in sys.argv else ""
    quick = "--quick" in sys.argv
    if "--selftest" not in sys.argv:
        run(suffix, quick)
        print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
        sys.exit(1 if FAILS else 0)
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            run(suffix, True, corrupt=True)
        except Exception as ex:      # a corrupted input may also break a check outright
            FAILS.append(f"exception {type(ex).__name__}")
    print(f"{len(FAILS)} check(s) failed under corruption: {FAILS[:6]}")
    print("SELFTEST PASSED: the corruptions were detected by at least three different checks" if len(FAILS) >= 3 else "SELFTEST FAILED: the corruptions were not all detected")
    sys.exit(0 if len(FAILS) >= 3 else 1)


if __name__ == "__main__":
    main()
