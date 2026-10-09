"""Diagnostics for the negative gap of H1 stage 1 on the development window (decision D30; DIAGNOSE ONLY, no change to the frozen design). DEV ONLY.

Question: at equal size, KOL anchors have fewer recurrers than their bin-matched placebos (adjusted statistic -0.18 at e = 15, m = 5, events arm). Is that
because entry timing is not matched (KOLs entering later in a token's life)? Three diagnostics, in the order set by the reviewer:
  1. Entry timing, KOL versus matched placebo: per anchor, the mean entry percentile within the token's buyer sequence ((rank - 1) / (buyers - 1) over events) and the
     mean log age at entry (log(1 + seconds since the token's first buyer)). Mean difference KOL minus placebo (placebos of the sweep, events arm), seeded bootstrap.
  2. Residuals from the placebo-fitted model against entry timing: regress the pool residual r (the primary statistic's residual, same fit as the sweep) on the two timing
     measures, on POOL anchors only (blind). The predicted gap = slope x (KOL - placebo timing difference) is compared with the observed gap; also the contrast after adding
     the timing terms to the placebo fit ("timing-adjusted", diagnostic only, NOT a statistic of the frozen design).
  3. Log-linearity: pool residuals by decile of the fitted value; a quadratic extension (squares and the product of log events and log crowd) fitted on the pool, its R-squared
     gain, and the KOL-versus-placebo contrast under it.
Every number is a test and goes to results/exploration_log.csv. Reads the sweep's intermediates (run scripts/threshold_sweep.py first); checked by scripts/verify_gap_diagnostics.py.

    python scripts/gap_diagnostics.py [--no-log]
"""
import argparse

import duckdb
import numpy as np
import pandas as pd

from wallet_linking import config
from wallet_linking.eval import explog, matching, splits

E, M, ARM, WINDOW, BOOT = 15, 5, "events", "dev", 2000
OUT = config.REPO_ROOT / "results" / "gap_diagnostics.md"


def design(df, extra=()):
    cols = [np.ones(len(df)), np.log(df["events"].to_numpy(float)), np.log(df["crowd"].to_numpy(float))] + [df[c].to_numpy(float) for c in extra]
    return np.column_stack(cols)


def contrast(A_k, A_p_by_k, beta, extra, col_y):
    """mean over KOL anchors of (KOL residual - mean residual of its placebos) under the given fit."""
    Xk = design(A_k, extra)
    rk = np.log(A_k[col_y].to_numpy(float) + 0.5) - Xk @ beta
    out = []
    for i, (w, rows) in enumerate(A_p_by_k.items()):
        Xp = design(rows, extra)
        rp = np.log(rows[col_y].to_numpy(float) + 0.5) - Xp @ beta
        out.append(rk[i] - rp.mean())
    return np.array(out)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-log", action="store_true")
    args = ap.parse_args()
    record = (lambda *a, **k: None) if args.no_log else explog.log_test
    D = config.REPO_ROOT / "data" / "derived"
    a, b = splits.bounds(WINDOW)
    con = duckdb.connect()
    con.execute(f"set memory_limit='10GB'; set temp_directory='{(config.REPO_ROOT / 'data' / 'tmp').as_posix()}'; set threads=4; set preserve_insertion_order=false")
    A = con.execute(f"select * from read_parquet('{(D / 'verify_sweep_anchors.parquet').as_posix()}')").df()
    plc = con.execute(f"select * from read_parquet('{(D / 'verify_sweep_plc.parquet').as_posix()}')").df()
    plc = plc[(plc["e"] == E) & (plc["arm"] == ARM)]
    A = A[A["events"] >= E].sort_values("wallet").reset_index(drop=True)
    con.register("anch_df", A[["wallet"]])
    # entry timing per anchor event: percentile in the token's buyer sequence and age at entry (seconds since the token's first buyer)
    con.execute(f"""create table tim as
        select wallet, avg(case when n > 1 then (rk - 1.0) / (n - 1) end) pct, avg(ln(1 + age)) logage
        from (select p.wallet, p.mint, p.entry_rank, p.sol_spent, p.first_buy_ts bts, p.n_swaps, p.is_dev, p.first_buy_ts - min(p.first_buy_ts) over (partition by p.mint) age,
                     rank() over (partition by p.mint order by p.first_buy_key) rk, count(*) over (partition by p.mint) n
              from read_parquet('{(D / 'wallet_token_pnl_pre.parquet').as_posix()}') p where p.first_buy_key is not null)
        where wallet in (select wallet from anch_df) and entry_rank >= 2 and sol_spent >= 1 and bts >= {a} and bts < {b} and n_swaps > 0 and not is_dev
        group by wallet""")
    # the token windows: all of the token's buyers count for the sequence, the anchor's events are the dev-window ones used by the sweep
    T = con.execute("select * from tim").df()
    con.register("tim_df", T)   # intermediate for scripts/verify_gap_diagnostics.py (git-ignored)
    con.execute(f"copy tim_df to '{(D / 'verify_gap_timing.parquet').as_posix()}' (format parquet)")
    A = A.merge(T, on="wallet", how="left")
    A = A.dropna(subset=["pct", "logage"]).reset_index(drop=True)
    pool = A[~A["is_kol"]].reset_index(drop=True)
    kol = A[A["is_kol"]].set_index("wallet")
    of = {k: A.set_index("wallet").loc[list(h["placebo"])].reset_index() for k, h in plc.groupby("kol") if k in kol.index}
    kol = kol.loc[list(of)].reset_index()
    L = ["# Diagnostics for the negative gap on the development window (D30; diagnose only; the frozen design is unchanged)", "",
         f"Generated by `scripts/gap_diagnostics.py`. **Development window only; validation and the locked test untouched.** Primary cell: e = {E}, m = {M}, {ARM} arm; {len(kol)} KOL anchors with their "
         "matched placebos from the sweep. Observed gap = the primary statistic's -0.18 (adjusted residual). Timing measures: entry percentile within the token's buyer sequence "
         "(0 = first buyer, 1 = last) and log(1 + seconds since the token's first buyer), averaged over the anchor's events.", ""]

    # ---- 1. timing KOL vs placebo --------------------------------------------------------------------------------------------------------
    L += ["## 1. Entry timing, KOL anchors versus their matched placebos", "", "| measure | KOL mean | placebo mean | difference (95% CI) | bootstrap seed |", "|---|---|---|---|---|"]
    diffs = {}
    for nm in ("pct", "logage"):
        d = np.array([kol.loc[i, nm] - of[kol.loc[i, "wallet"]][nm].mean() for i in range(len(kol))])
        diffs[nm] = float(d.mean())
        seed = matching.cell_seed("gap", nm)
        mean, lo, hi = matching.boot_ci(d, BOOT, seed)
        kmean, pmean = float(kol[nm].mean()), float(np.mean([of[w][nm].mean() for w in kol["wallet"]]))
        record("gap_diagnostics.py", WINDOW, "timing_diff", {"e": E, "arm": ARM, "measure": nm}, {"n": len(d), "kol": round(kmean, 4), "placebo": round(pmean, 4), "diff": round(mean, 4), "ci_lo": round(lo, 4), "ci_hi": round(hi, 4), "seed": seed})
        L.append(f"| {'entry percentile' if nm == 'pct' else 'log age at entry'} | {kmean:.3f} | {pmean:.3f} | {mean:+.3f} ({lo:+.3f}, {hi:+.3f}) | {seed} |")

    # ---- 2. residuals against timing (pool only) ----------------------------------------------------------------------------------------
    X0 = design(pool)
    y0 = np.log(pool[f"R{M}"].to_numpy(float) + 0.5)
    beta0 = np.linalg.lstsq(X0, y0, rcond=None)[0]
    pool["res"] = y0 - X0 @ beta0
    Xt = np.column_stack([np.ones(len(pool)), pool["pct"], pool["logage"]])
    bt = np.linalg.lstsq(Xt, pool["res"].to_numpy(), rcond=None)[0]
    r2t = 1 - ((pool["res"] - Xt @ bt) ** 2).sum() / ((pool["res"] - pool["res"].mean()) ** 2).sum()
    pred = bt[1] * diffs["pct"] + bt[2] * diffs["logage"]
    base = contrast(kol, {w: of[w] for w in kol["wallet"]}, beta0, (), f"R{M}")
    obs = float(base.mean())
    # timing-adjusted: add the timing terms to the placebo fit (diagnostic only)
    beta_t = np.linalg.lstsq(design(pool, ("pct", "logage")), y0, rcond=None)[0]
    adj_t = contrast(kol, {w: of[w] for w in kol["wallet"]}, beta_t, ("pct", "logage"), f"R{M}")
    seed = matching.cell_seed("gap", "timing_adjusted")
    mt, lot, hit = matching.boot_ci(adj_t, BOOT, seed)
    seed0 = matching.cell_seed("gap", "observed")
    m0, lo0, hi0 = matching.boot_ci(base, BOOT, seed0)
    record("gap_diagnostics.py", WINDOW, "residual_on_timing", {"e": E, "m": M}, {"slope_pct": round(float(bt[1]), 4), "slope_logage": round(float(bt[2]), 4), "r2": round(float(r2t), 4), "predicted_gap": round(float(pred), 4), "observed": round(m0, 4)})
    record("gap_diagnostics.py", WINDOW, "timing_adjusted_contrast", {"e": E, "m": M}, {"mean": round(mt, 4), "ci_lo": round(lot, 4), "ci_hi": round(hit, 4), "seed": seed})
    L += ["", "## 2. Placebo-fitted residuals against entry timing (pool anchors only), and the contrast with timing in the fit", "",
          f"Pool: {len(pool):,} anchors. Regression of the primary statistic's residual on entry percentile and log age: slope on percentile {bt[1]:+.3f}, on log age {bt[2]:+.3f}, R-squared {r2t:.3f}.", "",
          f"Observed gap (primary statistic on these anchors): {m0:+.3f} ({lo0:+.3f}, {hi0:+.3f}). Gap predicted by the timing imbalance alone (slopes x KOL-minus-placebo timing differences): {pred:+.3f}.",
          f"Contrast when the timing terms are added to the placebo fit (diagnostic only, not a statistic of the frozen design): {mt:+.3f} ({lot:+.3f}, {hit:+.3f}); bootstrap seed {seed}.", ""]

    # ---- 3. log-linearity ---------------------------------------------------------------------------------------------------------------
    fitted = X0 @ beta0
    dec = matching.rank_bins(fitted, 10)
    L += ["## 3. Log-linearity: pool residuals by decile of the fitted value", "", "| fitted decile | mean fitted | mean residual | anchors |", "|---|---|---|---|"]
    for i in range(10):
        m_ = dec == i
        L.append(f"| {i + 1} | {fitted[m_].mean():.2f} | {pool['res'].to_numpy()[m_].mean():+.3f} | {int(m_.sum())} |")
        record("gap_diagnostics.py", WINDOW, "linearity_decile", {"e": E, "m": M, "decile": i + 1}, {"mean_fitted": round(float(fitted[m_].mean()), 4), "mean_resid": round(float(pool['res'].to_numpy()[m_].mean()), 4), "n": int(m_.sum())})
    for df_ in (pool, kol) + tuple(of.values()):
        df_["lev2"], df_["lcr2"] = np.log(df_["events"].to_numpy(float)) ** 2, np.log(df_["crowd"].to_numpy(float)) ** 2
        df_["lxc"] = np.log(df_["events"].to_numpy(float)) * np.log(df_["crowd"].to_numpy(float))
    q_cols = ("lev2", "lcr2", "lxc")
    bq = np.linalg.lstsq(design(pool, q_cols), y0, rcond=None)[0]
    r2_lin = 1 - ((y0 - X0 @ beta0) ** 2).sum() / ((y0 - y0.mean()) ** 2).sum()
    r2_q = 1 - ((y0 - design(pool, q_cols) @ bq) ** 2).sum() / ((y0 - y0.mean()) ** 2).sum()
    adj_q = contrast(kol, {w: of[w] for w in kol["wallet"]}, bq, q_cols, f"R{M}")
    seedq = matching.cell_seed("gap", "quadratic")
    mq, loq, hiq = matching.boot_ci(adj_q, BOOT, seedq)
    record("gap_diagnostics.py", WINDOW, "quadratic_fit", {"e": E, "m": M}, {"r2_linear": round(float(r2_lin), 4), "r2_quadratic": round(float(r2_q), 4), "contrast": round(mq, 4), "ci_lo": round(loq, 4), "ci_hi": round(hiq, 4), "seed": seedq})
    L += ["", f"Quadratic extension (squares and the product of log events and log crowd; pool fit): R-squared {r2_lin:.4f} -> {r2_q:.4f}. KOL-versus-placebo contrast under it: {mq:+.3f} ({loq:+.3f}, {hiq:+.3f}); bootstrap seed {seedq}.", "",
          f"**Exploration log:** `results/exploration_log.csv` holds {explog.count()} tests in total.", "",
          "## How to read this", "",
          "- Diagnosis only. Nothing here changes the frozen design (`prereg-frozen`). If entry timing explains the gap, entry-matching is to be pre-registered as an amendment before the validation window is opened, not applied here.",
          "- Section 1 shows whether KOL anchors enter later; section 2 whether that predicts fewer recurrers among ordinary anchors (placebo-only slopes) and how much of the gap it accounts for; section 3 whether the log-linear form is the problem.",
          "- Timing measures use the token's whole buyer sequence and are computed on the anchor's events at e = 15; anchors share tokens, so intervals are optimistic."]
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
