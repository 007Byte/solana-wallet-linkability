"""Independent check of scripts/threshold_sweep.py, version 2 (tasks W2-19 and W2-22; pattern of scripts/verify_pnl.py). Development window only.

The sweep uses DuckDB joins; this script recomputes the same quantities in plain Python/pandas/numpy from the definitions in docs/EVAL_SPEC.md 8.2 and
docs/PREREGISTRATION.md (pre-run rules 1 to 5), WITHOUT reading the sweep's SQL or importing eval/matching.py, and compares:
  1. Eligibility: tokens, events and median entry rank of every saved anchor against a recount from the PnL table; every saved anchor has crowd > 0; wallets
     that meet the token and event floors but were dropped for crowd = 0 really have no earlier buyer.
  2. For a random sample of anchors (KOL and pool): the recurrence histogram and the crowd, recomputed event by event (candidate = another wallet whose first
     buy of the token is strictly earlier; token creators, deny-listed accounts and seed wallets excluded). The saved R(m), crowd, per-slot and raw columns are
     recomputed from the saved histogram for ALL anchors.
  3. Matching: for every (e, arm) the pool is rebuilt AFTER the floors (non-seed, non-deny-listed, tokens >= 20, events >= e), bins are recomputed with the plain
     rank rule (sort by value then wallet address, bin = rank * q // n; a seed anchor takes the lowest bin whose maximum is at least its value), and every placebo
     must sit in its KOL's cell, be used once per (e, arm), and be at most 4 per KOL. No tolerance.
  4. The size-adjusted statistic (Amendment A): per (e, m), the OLS fit of log(R + 0.5) on log events and log crowd over the pool anchors is recomputed with
     numpy and compared with the logged coefficients; the residual columns follow from it.
  5. Every logged cell (mean log-ratio, 95% bootstrap interval with the recorded seed, share above 0, anchors) and the size-balance rows are recomputed from the
     saved tables with an independent bootstrap and compared with results/exploration_log.csv.
Boundary of what is verified: anchors that are not sampled are covered through (1), (3) and (4), which trust the SQL histogram for them; the PnL table is
verified by scripts/verify_pnl.py; the design choices themselves are not checked here.
Inputs are the git-ignored intermediates written by the sweep (`--window val` reads the `_val` files and the validation run log). Produce them without touching the log or the results file with:
    python scripts/threshold_sweep.py --no-log --out <tmpfile>   (for the validation window this is a deterministic replay of the single run and also needs --go)

Usage: python scripts/verify_sweep.py [--window dev|val] [--sample 12]
"""
import argparse
import csv
import json
import sys
import zlib

import duckdb
import numpy as np
import pandas as pd

from wallet_linking import config
from wallet_linking.eval import explog, splits
from wallet_linking.seeds import registry

WINDOW, MIN_SPENT, T_MIN, BOOT = "dev", 1.0, 20, 2000
FAILS: list[str] = []


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def seed_of(*parts) -> int:
    return zlib.crc32("|".join(str(p) for p in parts).encode()) % (2**32)


def boot(x, seed):
    x = np.asarray(x, float)
    means = np.random.default_rng(seed).choice(x, size=(BOOT, len(x)), replace=True).mean(axis=1)
    return x.mean(), np.quantile(means, 0.025), np.quantile(means, 0.975)


def rank_bins(values, q):
    order = np.argsort(np.asarray(values, float), kind="stable")
    rank = np.empty(len(values), int)
    rank[order] = np.arange(len(values))
    return np.minimum(rank * q // len(values), q - 1)


def lowest_bin(values, bins, q, v):
    mx = [np.asarray(values, float)[bins == i].max() for i in range(q)]
    return min(int(np.searchsorted(mx, v, side="left")), q - 1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", type=int, default=12)
    ap.add_argument("--window", choices=["dev", "val", "test"], default="dev")
    args = ap.parse_args()
    WINDOW = args.window
    SUF = {"dev": "", "val": "_val", "test": "_test"}[WINDOW]
    LOGP = {"dev": explog.LOG_PATH, "val": explog.VAL_RUN_LOG_PATH, "test": explog.TEST_RUN_LOG_PATH}[WINDOW]
    D = config.REPO_ROOT / "data" / "derived"
    ids = registry.load(config.REPO_ROOT / "private")
    seeds = set(ids)
    a, b = splits.bounds(WINDOW)
    con = duckdb.connect()
    pnl = (D / "wallet_token_pnl_pre.parquet").as_posix()
    load = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    deny = set(con.execute(f"select wallet from read_parquet('{(D / f'denylist_{WINDOW}.parquet').as_posix()}')").df()["wallet"])
    hist, plc, A = load(f"verify_sweep{SUF}_hist.parquet"), load(f"verify_sweep{SUF}_plc.parquet"), load(f"verify_sweep{SUF}_anchors.parquet")
    M_GRID = sorted(int(c[1:]) for c in A.columns if c.startswith("R") and c[1:].isdigit())
    E_GRID = sorted(plc["e"].unique())
    A = A.sort_values("wallet").reset_index(drop=True)

    # ---- 1. eligibility ------------------------------------------------------------------------------------------------------------------
    w = con.execute(f"""select wallet, mint, first_buy_key, entry_rank, sol_spent from read_parquet('{pnl}')
                        where first_buy_ts >= {a} and first_buy_ts < {b} and n_swaps > 0 and not is_dev""").df()
    w["event"] = (w["entry_rank"] >= 2) & (w["sol_spent"] >= MIN_SPENT) & w["first_buy_key"].notna()
    g = w.groupby("wallet").agg(tokens=("mint", "size"), events=("event", "sum"), med_rank=("entry_rank", "median"))
    el = g[(g["tokens"] >= T_MIN) & (g["events"] >= min(E_GRID))]
    el = el[el.index.isin(ids) | ~el.index.isin(deny)]
    A_idx = A.set_index("wallet")
    same = (A_idx.loc[:, ["tokens", "events"]].astype(float).to_numpy() == g.loc[A_idx.index, ["tokens", "events"]].astype(float).to_numpy()).all() \
        and np.allclose(A_idx["med_rank"].to_numpy(float), g.loc[A_idx.index, "med_rank"].to_numpy(float))
    check(bool(same), f"tokens, events and median entry rank of all {len(A):,} saved anchors match a recount from the PnL table")
    check(bool((A["crowd"] > 0).all()), "every saved anchor has crowd > 0")
    dropped = sorted(set(el.index) - set(A["wallet"]))
    check(set(A["wallet"]) <= set(el.index), f"no saved anchor falls below the token or event floors or is a deny-listed non-seed ({len(A):,} saved, {len(el):,} meet the floors)")

    # ---- 2. histogram and crowd for sampled anchors, plus saved columns from the histogram -------------------------------------------------
    rng = np.random.default_rng(5)
    kol_all = sorted(A.loc[A["is_kol"], "wallet"]); pool_all = sorted(A.loc[~A["is_kol"], "wallet"])
    sample = list(rng.choice(kol_all, size=min(args.sample, len(kol_all)), replace=False)) + list(rng.choice(pool_all, size=args.sample, replace=False)) + dropped
    ev = w[w["wallet"].isin(sample) & w["event"]]
    mints = sorted(ev["mint"].unique())
    allrows = con.execute(f"""select mint, wallet, first_buy_key from read_parquet('{pnl}')
                              where first_buy_key is not null and not is_dev and mint in ({','.join(repr(m) for m in mints)})""").df()
    by_mint = {m: sub for m, sub in allrows.groupby("mint")}
    got = {x: {int(k): int(c) for k, c in zip(h["k"], h["c"])} for x, h in hist[hist["wallet"].isin(sample)].groupby("wallet")}
    mism = crowd_bad = 0
    drop_ok = True
    for x in sample:
        cnt: dict[str, int] = {}
        nb = 0
        for r in ev[ev["wallet"] == x].itertuples():
            sub = by_mint[r.mint]
            ok = sub[(sub["first_buy_key"] < r.first_buy_key) & (sub["wallet"] != x) & ~sub["wallet"].isin(deny) & ~sub["wallet"].isin(seeds)]
            nb += len(ok)
            for cw in ok["wallet"]:
                cnt[cw] = cnt.get(cw, 0) + 1
        if x in dropped:
            drop_ok &= nb == 0
            continue
        mine: dict[int, int] = {}
        for k in cnt.values():
            mine[k] = mine.get(k, 0) + 1
        mism += mine != got.get(x, {})
        crowd_bad += abs(nb / len(ev[ev["wallet"] == x]) - A_idx.loc[x, "crowd"]) > 1e-9
    check(mism == 0, f"recurrence histogram matches for all {len(sample) - len(dropped)} sampled anchors ({len(ev):,} events recomputed)")
    check(crowd_bad == 0, "crowd (mean earlier buyers per event) matches for the sampled anchors")
    check(drop_ok, f"all {len(dropped)} anchors dropped for crowd = 0 really have no earlier buyer on any event")
    hh = {x: h for x, h in hist.groupby("wallet")}
    bad_cols = 0
    for x, row in A_idx.iterrows():
        h = hh.get(x)
        crowd = 0.0 if h is None else float((h["k"] * h["c"]).sum()) / row["events"]
        bad_cols += abs(crowd - row["crowd"]) > 1e-9
        for m in M_GRID:
            R = 0 if h is None else int(h.loc[h["k"] >= m, "c"].sum())
            bad_cols += (R != row[f"R{m}"]) or abs(np.log((R + 0.5) / (row["events"] * crowd)) - row[f"slot{m}"]) > 1e-9 or abs(np.log(R + 1.0) - row[f"raw{m}"]) > 1e-9
    check(bad_cols == 0, f"saved crowd, R(m), per-slot and raw columns recomputed from the histogram for all {len(A):,} anchors ({bad_cols} mismatches)")

    # ---- 3. matching ---------------------------------------------------------------------------------------------------------------------
    arms = {"loose": [("tokens", 10)], "events": [("tokens", 10), ("events", 10), ("med_rank", 5)], "crowd": [("tokens", 10), ("events", 10), ("med_rank", 5), ("crowd", 5)]}
    bad_cell = bad_dup = bad_n = 0
    for e in E_GRID:
        sub = A[A["events"] >= e].reset_index(drop=True)
        pool = sub[~sub["is_kol"]].reset_index(drop=True)
        kols = sub[sub["is_kol"]].reset_index(drop=True)
        pb = {col: rank_bins(pool[col].to_numpy(), q) for col, q in {c for arm in arms.values() for c in arm}}
        kb = {col: [lowest_bin(pool[col].to_numpy(), pb[col], q, v) for v in kols[col]] for col, q in {c for arm in arms.values() for c in arm}}
        pidx = pool.set_index("wallet").index
        for arm, dims in arms.items():
            p = plc[(plc["e"] == e) & (plc["arm"] == arm)]
            bad_dup += p["placebo"].duplicated().any()
            bad_n += (p.groupby("kol").size() > 4).any() or not set(p["kol"]) <= set(kols["wallet"])
            kpos = {k: i for i, k in enumerate(kols["wallet"])}
            for r in p.itertuples():
                j = pidx.get_loc(r.placebo)
                bad_cell += any(pb[col][j] != kb[col][kpos[r.kol]] for col, _ in dims)
    check(bad_cell == 0 and bad_dup == 0 and bad_n == 0, f"all {len(plc)} placebo assignments sit in their KOL's cell under the plain rank rule, no placebo is reused within an (e, arm), at most 4 per KOL "
          f"({bad_cell} cell mismatches, {bad_dup} reuses, {bad_n} count errors)")

    # ---- 4. logged cells and balance rows ------------------------------------------------------------------------------------------------
    last = {}
    with open(LOGP, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["script"] == "threshold_sweep.py":
                pr = json.loads(row["params"])
                if "arm" in pr:
                    last[(row["test"], pr["e"], pr["arm"], pr.get("stat"), pr.get("m"))] = json.loads(row["result"])
                elif row["test"] == "adj_fit":
                    last[("adj_fit", pr["e"], None, None, pr["m"])] = json.loads(row["result"])
                elif row["test"] == "protocol_classification":
                    last[("protocol_classification", None, None, None, None)] = json.loads(row["result"])
    ncell = nbad = 0
    adj_cells = {}
    for e in E_GRID:
        sub = A[A["events"] >= e].reset_index(drop=True)
        pool = sub[~sub["is_kol"]].set_index("wallet").copy()
        kidx = sub[sub["is_kol"]].set_index("wallet").copy()
        Xp = np.column_stack([np.ones(len(pool)), np.log(pool["events"].to_numpy(float)), np.log(pool["crowd"].to_numpy(float))])
        for m in M_GRID:
            yy = np.log(pool[f"R{m}"].to_numpy(float) + 0.5)
            beta = np.linalg.lstsq(Xp, yy, rcond=None)[0]
            lg = last.get(("adj_fit", e, None, None, m))
            ncell += 1
            ok = lg is not None and lg["n_pool"] == len(pool) and abs(beta[0] - lg["a"]) < 6e-6 and abs(beta[1] - lg["b_events"]) < 6e-6 and abs(beta[2] - lg["b_crowd"]) < 6e-6
            nbad += not ok
            if not ok:
                print(f"     fit mismatch e={e} m={m}: recomputed {beta} vs logged {lg}")
            pool[f"adj{m}"] = yy - Xp @ beta
            kidx[f"adj{m}"] = np.log(kidx[f"R{m}"].to_numpy(float) + 0.5) - (beta[0] + beta[1] * np.log(kidx["events"].to_numpy(float)) + beta[2] * np.log(kidx["crowd"].to_numpy(float)))
        for arm in arms:
            p = plc[(plc["e"] == e) & (plc["arm"] == arm)]
            of = {k: list(h["placebo"]) for k, h in p.groupby("kol")}
            incl = [k for k in kidx.index if k in of and len(of[k]) >= 1]
            for nm in ("tokens", "events", "crowd"):
                vals = [np.log(kidx.loc[k, nm]) - np.log(pool.loc[of[k], nm].to_numpy(float)).mean() for k in incl]
                lg = last.get((f"balance_{nm}", e, arm, None, None))
                mean, lo, hi = boot(vals, seed_of("balance", e, arm, nm))
                ok = lg is not None and abs(mean - lg["mean_logratio"]) < 6e-5 and abs(lo - lg["ci_lo"]) < 6e-5 and abs(hi - lg["ci_hi"]) < 6e-5 and lg["seed"] == seed_of("balance", e, arm, nm)
                ncell += 1
                nbad += not ok
            for st in ("adj", "slot", "raw"):
                for m in M_GRID:
                    col = f"{st}{m}"
                    ratios = [kidx.loc[k, col] - pool.loc[of[k], col].mean() for k in incl]
                    mean, lo, hi = boot(ratios, seed_of("sweep", e, arm, st, m))
                    lg = last.get(("stage1_recurrence_vs_placebo", e, arm, st, m))
                    ok = (lg is not None and lg["anchors"] == len(ratios) and abs(mean - lg["mean_logratio"]) < 6e-5 and abs(lo - lg["ci_lo"]) < 6e-5
                          and abs(hi - lg["ci_hi"]) < 6e-5 and abs(float(np.mean(np.array(ratios) > 0)) - lg["share_gt0"]) < 6e-4 and lg["seed"] == seed_of("sweep", e, arm, st, m))
                    ncell += 1
                    if st == "adj":
                        adj_cells[(e, arm, m)] = (lo, hi)
                    if not ok:
                        nbad += 1
                        print(f"     mismatch e={e} arm={arm} {st} m={m}: recomputed {mean:+.4f} ({lo:+.4f}, {hi:+.4f}) vs logged {lg}")
    check(ncell > 0 and nbad == 0, f"{ncell} logged fits, cells and balance rows recomputed with an independent bootstrap (recorded seeds), {nbad} mismatches")

    # protocol classification (docs/VALIDATION_RUN_PROTOCOL.md section 3), recomputed independently from the recomputed intervals
    LIM = np.log(1.25)
    equiv_ok = True
    prep = {"val": explog.VAL_LOG_PATH, "test": explog.TEST_PREP_LOG_PATH}.get(WINDOW)
    if prep is not None:   # rule (a): equivalence only if the window's placebo-only MDE at the primary cell is at most Delta
        mde = None
        with open(prep, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["script"] == "placebo_diagnostics.py" and row["test"] == "null_contrast_adjusted":
                    pr = json.loads(row["params"])
                    if pr["e"] == 15 and pr["m"] == 5:
                        mde = json.loads(row["result"])["mde_log"]
        equiv_ok = mde is not None and mde <= LIM
    cls = {}
    for k, (lo, hi) in adj_cells.items():
        cls[k] = ("excess", lo > LIM) if lo > 0 else (("deficit", hi < -LIM) if hi < 0 else
                 (("no_difference_not_powered_for_equivalence", False) if not equiv_ok else (("equivalent" if (lo > -LIM and hi < LIM) else "inconclusive"), False)))
    if (15, "events", 5) in cls:
        grid18 = [cls[(e, arm, m)][0] for arm in ("events", "crowd") for e in E_GRID for m in M_GRID if (e, arm, m) in cls]
        prim = cls[(15, "events", 5)][0]
        tier = ("strong" if all(c == "excess" for c in grid18) else "partial") if prim == "excess" else "none"
        mine = {"primary_class": prim, "equivalence_allowed": bool(equiv_ok), "beyond_25pct": bool(cls[(15, "events", 5)][1]), "tier": tier, "robust_18_cells": len(set(grid18)) == 1, "class_counts_18_cells": {c: grid18.count(c) for c in sorted(set(grid18))}}
        lg = last.get(("protocol_classification", None, None, None, None))
        if lg is not None:
            check({k: v for k, v in mine.items() if k in lg} == lg, f"protocol classification recomputed from the independently recomputed intervals matches the logged one: {mine}")   # the validation run row predates the equivalence_allowed field
        elif WINDOW in ("val", "test"):
            check(False, "no protocol_classification row in the run log")
        else:
            print(f"     (dev log has no classification row; recomputed for information: {mine})")

    print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
