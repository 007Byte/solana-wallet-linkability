"""Independent check of scripts/gap_diagnostics.py (decision D30; pattern of scripts/verify_pnl.py). Development window only.

Recomputes, in plain pandas/numpy from the definitions in the script header and in docs/PREREGISTRATION.md (not from the script's SQL and without importing
eval/matching.py), and compares with the saved intermediates and the logged rows of results/exploration_log.csv:
  1. Entry timing for a random sample of anchors (KOL and pool): for each event (entry rank >= 2, 1+ SOL spent, in the window, a swap, not a token creator), the anchor's
     percentile in the token's buyer sequence (rank = 1 + number of buyers with a strictly earlier first-buy key; (rank - 1) / (buyers - 1)) and log(1 + seconds since the
     token's first buyer), averaged per anchor; compared with the saved per-anchor table.
  2. From the saved anchors, timing and placebo tables: the KOL-versus-placebo timing differences with the recorded seeds; the pool fit of log(R + 0.5) on log events and log crowd;
     the regression of its residual on timing (slopes, R-squared); the predicted gap; the contrast with timing terms added to the fit; the residual means by fitted decile;
     the quadratic extension (R-squared and contrast). Every logged row is compared (bootstrap intervals recomputed independently from the recorded seeds).
Boundary: the PnL table is verified by scripts/verify_pnl.py; the unsampled anchors' timing is trusted to the SQL window functions (the sampled ones are recomputed);
the diagnostics are checked for being computed as specified, not for being the right diagnostics.
Produce the intermediates without touching the log: python scripts/threshold_sweep.py --no-log --out <tmp>, then python scripts/gap_diagnostics.py --no-log.

Usage: python scripts/verify_gap_diagnostics.py [--sample 15]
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

E, M, ARM, WINDOW, BOOT = 15, 5, "events", "dev", 2000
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


def decile_of(values):
    order = np.argsort(values, kind="stable")
    rank = np.empty(len(values), int)
    rank[order] = np.arange(len(values))
    return np.minimum(rank * 10 // len(values), 9)


def X(df, extra=()):
    cols = [np.ones(len(df)), np.log(df["events"].to_numpy(float)), np.log(df["crowd"].to_numpy(float))]
    for c in extra:
        cols.append({"lev2": np.log(df["events"].to_numpy(float)) ** 2, "lcr2": np.log(df["crowd"].to_numpy(float)) ** 2,
                     "lxc": np.log(df["events"].to_numpy(float)) * np.log(df["crowd"].to_numpy(float))}.get(c, df[c].to_numpy(float) if c in df else None))
    return np.column_stack(cols)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", type=int, default=15)
    args = ap.parse_args()
    D = config.REPO_ROOT / "data" / "derived"
    a, b = splits.bounds(WINDOW)
    con = duckdb.connect()
    load = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    A, plc, T = load("verify_sweep_anchors.parquet"), load("verify_sweep_plc.parquet"), load("verify_gap_timing.parquet")
    pnl = (D / "wallet_token_pnl_pre.parquet").as_posix()
    last = {}
    with open(explog.LOG_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["script"] == "gap_diagnostics.py":
                pr = json.loads(row["params"])
                last[(row["test"], pr.get("measure"), pr.get("decile"))] = json.loads(row["result"])

    # ---- 1. timing for sampled anchors, from the PnL table --------------------------------------------------------------------------------
    A = A[A["events"] >= E].sort_values("wallet").reset_index(drop=True)
    rng = np.random.default_rng(3)
    tw = sorted(T["wallet"])
    kol_set, pool_set = set(A.loc[A["is_kol"], "wallet"]), set(A.loc[~A["is_kol"], "wallet"])
    sample = [str(x) for x in rng.choice([w for w in tw if w in kol_set], size=args.sample, replace=False)] + \
        [str(x) for x in rng.choice([w for w in tw if w in pool_set], size=args.sample, replace=False)]
    ev = con.execute(f"""select wallet, mint, first_buy_key, first_buy_ts from read_parquet('{pnl}')
                         where wallet in ({','.join(repr(w) for w in sample)}) and entry_rank >= 2 and sol_spent >= 1 and first_buy_key is not null
                           and first_buy_ts >= {a} and first_buy_ts < {b} and n_swaps > 0 and not is_dev""").df()
    mints = sorted(ev["mint"].unique())
    allr = con.execute(f"""select mint, first_buy_key, first_buy_ts from read_parquet('{pnl}')
                           where first_buy_key is not null and mint in ({','.join(repr(m) for m in mints)})""").df()
    by_mint = {m: (np.sort(g["first_buy_key"].to_numpy()), g["first_buy_ts"].min(), len(g)) for m, g in allr.groupby("mint")}
    Tt = T.set_index("wallet")
    bad = 0
    for w in sample:
        pcts, ages = [], []
        for r in ev[ev["wallet"] == w].itertuples():
            keys, t0, n = by_mint[r.mint]
            rk = 1 + int((keys < r.first_buy_key).sum())
            if n > 1:
                pcts.append((rk - 1) / (n - 1))
            ages.append(np.log(1 + (r.first_buy_ts - t0)))
        bad += abs(np.mean(pcts) - Tt.loc[w, "pct"]) > 1e-9 or abs(np.mean(ages) - Tt.loc[w, "logage"]) > 1e-9
    check(bad == 0, f"entry percentile and log age recomputed event by event for {len(sample)} sampled anchors ({len(ev):,} events): {bad} mismatches")

    # ---- 2. the diagnostics from the saved tables -----------------------------------------------------------------------------------------
    A = A.merge(T, on="wallet", how="left").dropna(subset=["pct", "logage"]).sort_values("wallet").reset_index(drop=True)
    plc = plc[(plc["e"] == E) & (plc["arm"] == ARM)]
    pool = A[~A["is_kol"]].reset_index(drop=True)
    Ai = A.set_index("wallet")
    of = {k: list(h["placebo"]) for k, h in plc.groupby("kol") if k in Ai.index}
    kols = [k for k in of]
    ncheck = nbad = 0

    def cmp(ok, what):
        nonlocal ncheck, nbad
        ncheck += 1
        if not ok:
            nbad += 1
            print("     mismatch:", what)

    # 2.1 timing differences
    for nm in ("pct", "logage"):
        d = np.array([Ai.loc[k, nm] - Ai.loc[of[k], nm].mean() for k in kols])
        mean, lo, hi = boot(d, seed_of("gap", nm))
        lg = last.get(("timing_diff", nm, None))
        cmp(lg is not None and lg["n"] == len(d) and lg["seed"] == seed_of("gap", nm) and abs(mean - lg["diff"]) < 6e-5 and abs(lo - lg["ci_lo"]) < 6e-5 and abs(hi - lg["ci_hi"]) < 6e-5
            and abs(Ai.loc[kols, nm].mean() - lg["kol"]) < 6e-5 and abs(np.mean([Ai.loc[of[k], nm].mean() for k in kols]) - lg["placebo"]) < 6e-5, f"timing_diff {nm}")
        if nm == "pct":
            dpct = d.mean()
        else:
            dlag = d.mean()
    # 2.2 fit, residual on timing, predicted gap, timing-adjusted contrast
    y0 = np.log(pool[f"R{M}"].to_numpy(float) + 0.5)
    X0 = X(pool)
    b0 = np.linalg.lstsq(X0, y0, rcond=None)[0]
    res = y0 - X0 @ b0
    Xt = np.column_stack([np.ones(len(pool)), pool["pct"], pool["logage"]])
    bt = np.linalg.lstsq(Xt, res, rcond=None)[0]
    r2t = 1 - ((res - Xt @ bt) ** 2).sum() / ((res - res.mean()) ** 2).sum()

    def contrast(beta, extra):
        out = []
        for k in kols:
            rk = np.log(Ai.loc[k, f"R{M}"] + 0.5) - (X(Ai.loc[[k]].reset_index(drop=True), extra) @ beta)[0]
            pp = Ai.loc[of[k]].reset_index(drop=True)
            rp = np.log(pp[f"R{M}"].to_numpy(float) + 0.5) - X(pp, extra) @ beta
            out.append(rk - rp.mean())
        return np.array(out)

    base = contrast(b0, ())
    pred = bt[1] * dpct + bt[2] * dlag
    lg = last.get(("residual_on_timing", None, None))
    cmp(lg is not None and abs(bt[1] - lg["slope_pct"]) < 6e-5 and abs(bt[2] - lg["slope_logage"]) < 6e-5 and abs(r2t - lg["r2"]) < 6e-5 and abs(pred - lg["predicted_gap"]) < 6e-5
        and abs(base.mean() - lg["observed"]) < 6e-5, "residual_on_timing")
    bT = np.linalg.lstsq(X(pool, ("pct", "logage")), y0, rcond=None)[0]
    adj = contrast(bT, ("pct", "logage"))
    mean, lo, hi = boot(adj, seed_of("gap", "timing_adjusted"))
    lg = last.get(("timing_adjusted_contrast", None, None))
    cmp(lg is not None and lg["seed"] == seed_of("gap", "timing_adjusted") and abs(mean - lg["mean"]) < 6e-5 and abs(lo - lg["ci_lo"]) < 6e-5 and abs(hi - lg["ci_hi"]) < 6e-5, "timing_adjusted_contrast")
    # 2.3 linearity deciles and quadratic extension
    fitted = X0 @ b0
    dec = decile_of(fitted)
    for i in range(10):
        m_ = dec == i
        lg = last.get(("linearity_decile", None, i + 1))
        cmp(lg is not None and lg["n"] == int(m_.sum()) and abs(fitted[m_].mean() - lg["mean_fitted"]) < 6e-5 and abs(res[m_].mean() - lg["mean_resid"]) < 6e-5, f"linearity decile {i + 1}")
    q = ("lev2", "lcr2", "lxc")
    bq = np.linalg.lstsq(X(pool, q), y0, rcond=None)[0]
    r2l = 1 - ((y0 - X0 @ b0) ** 2).sum() / ((y0 - y0.mean()) ** 2).sum()
    r2q = 1 - ((y0 - X(pool, q) @ bq) ** 2).sum() / ((y0 - y0.mean()) ** 2).sum()
    cq = contrast(bq, q)
    mean, lo, hi = boot(cq, seed_of("gap", "quadratic"))
    lg = last.get(("quadratic_fit", None, None))
    cmp(lg is not None and lg["seed"] == seed_of("gap", "quadratic") and abs(r2l - lg["r2_linear"]) < 6e-5 and abs(r2q - lg["r2_quadratic"]) < 6e-5 and abs(mean - lg["contrast"]) < 6e-5
        and abs(lo - lg["ci_lo"]) < 6e-5 and abs(hi - lg["ci_hi"]) < 6e-5, "quadratic_fit")
    check(nbad == 0, f"{ncheck} logged diagnostics recomputed from the saved tables with independent fits and bootstrap seeds ({nbad} mismatches); {len(kols)} KOL anchors, {len(pool):,} pool anchors")

    print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
