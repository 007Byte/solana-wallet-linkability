"""F-05 planted-effect check on the frozen H1 statistic (docs/followups/FOLLOWUP_REGISTER.md F-05). DEVELOPMENT WINDOW; PLACEBO (non-seed) ANCHORS ONLY; EXPLORATORY.

What does the frozen primary statistic (size-adjusted residual of log(R5 + 0.5) on log events and log crowd, fitted on the pool, e = 15, m = 5, events arm) report when a real group of recurring early
wallets is planted, and can address rotation alone produce a deficit? The pseudo-seed draws are those of scripts/placebo_diagnostics.py (same seed, same order, so the no-intervention reading must
reproduce the logged null contrast: the reproduction gate). Interventions are applied to the pseudo-seeds' recurrence histograms only (placebos untouched):
  A  plant G wallets that first-buy before the pseudo-seed on a share s of its events (R5 + G, crowd + G k / events, k = ceil(s x events));
  B  the same early slots spread over fresh addresses used on at most 3 events (R5 unchanged, crowd + G k / events);
  C  each early slot of the existing crowd moves to a fresh address with probability rho (R5 falls, crowd unchanged).
No seed anchor gets a recurrence number: the seed anchors' bin columns (tokens, events, entry rank) are read, never their addresses. Every cell is logged to followup_results/followup_log.csv after the report is written.

    python scripts/followup_planted_effect.py [--no-log] [--out FILE]
"""
import argparse
import json
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from wallet_linking import config
from wallet_linking.eval import explog, matching

E_MIN, M_MIN, N_DRAWS, N_PLACEBO, BOOT = 15, 5, 300, 4, 500
G_GRID, S_GRID, ROT_MAX_EVENTS, RHO_GRID = [1, 2, 3, 5, 8, 12, 20], [0.4, 0.8], 3, [0.1, 0.25, 0.5]
OBSERVED_DEV_DEFICIT = -0.181          # the frozen dev primary cell (E-016), quoted for scale only
LOG_PATH = config.REPO_ROOT / "followup_results" / "followup_log.csv"
D = config.REPO_ROOT / "data" / "derived"
T0 = time.time()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def load():
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    return rd("verify_pd_dev_pool.parquet"), rd("verify_pd_dev_hist.parquet"), rd("verify_pd_dev_kols.parquet")


def build_draws(pool: pd.DataFrame, kols: pd.DataFrame):
    """the null-contrast draws of placebo_diagnostics.py for e = 15, m = 5: list over draws of (pseudo-seed row indices, placebo row indices (n x 4))"""
    pool = pool.copy()
    kols = kols.copy()
    pool["tbin"] = matching.rank_bins(pool["tokens"].to_numpy(), 10)
    pool["ebin"] = matching.rank_bins(pool["events"].to_numpy(), 10)
    pool["rbin"] = matching.rank_bins(pool["med_rank"].to_numpy(), 5)
    for key, col, q in (("tbin", "tokens", 10), ("ebin", "events", 10), ("rbin", "med_rank", 5)):
        kols[key] = [matching.bin_of(pool[col].to_numpy(), pool[key].to_numpy(), q, v) for v in kols[col]]
    cells = {k: g.index.to_numpy() for k, g in pool.groupby(["tbin", "ebin", "rbin"])}
    ev_arr = pool["events"].to_numpy()
    usable = [(k.tbin, k.ebin, k.rbin) for k in kols.itertuples() if k.events >= E_MIN]
    rng = np.random.default_rng(matching.cell_seed("null", E_MIN, M_MIN))
    draws = []
    for _ in range(N_DRAWS):
        used: set[int] = set()
        pks, pls = [], []
        for cell in usable:
            idx = cells.get(cell)
            if idx is None:
                continue
            idx = idx[ev_arr[idx] >= E_MIN]
            if len(idx) < N_PLACEBO + 1:
                continue
            pk = int(rng.choice(idx))
            rest = idx[(idx != pk) & ~np.isin(idx, list(used))]
            if len(rest) < N_PLACEBO:
                continue
            ps = rng.choice(rest, size=N_PLACEBO, replace=False)
            used.update(int(x) for x in ps)
            pks.append(pk)
            pls.append(ps)
        draws.append((np.array(pks), np.array(pls)))
    return draws


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "followup_results" / "followup_planted_effect.md")
    args = ap.parse_args()
    pool, hist, kols = load()
    ev = pool["events"].to_numpy(float)
    crowd = pool["crowd"].to_numpy(float)
    R5 = pool["R5"].to_numpy(float)
    sel = ev >= E_MIN
    X = np.column_stack([np.ones(sel.sum()), np.log(ev[sel]), np.log(crowd[sel])])
    bb = np.linalg.lstsq(X, np.log(R5[sel] + 0.5), rcond=None)[0]
    resid_pool = np.full(len(pool), np.nan)
    resid_pool[sel] = np.log(R5[sel] + 0.5) - X @ bb
    log(f"pool {len(pool):,} anchors; OLS coefficients a {bb[0]:+.3f}, events {bb[1]:+.3f}, crowd {bb[2]:+.3f}")
    wallet_ix = {w: i for i, w in enumerate(pool["wallet"])}
    hk = {}
    for w, g in hist.groupby("wallet"):
        hk[wallet_ix[w]] = np.repeat(g["k"].to_numpy(), g["c"].to_numpy())
    draws = build_draws(pool, kols)
    log(f"{len(draws)} draws, {len(draws[0][0])} pseudo-seeds per draw")

    def reading(d: int, level: str, R_new: np.ndarray, crowd_new: np.ndarray, pks: np.ndarray, pls: np.ndarray):
        r = np.log(R_new + 0.5) - (bb[0] + bb[1] * np.log(ev[pks]) + bb[2] * np.log(crowd_new))
        dk = r - resid_pool[pls].mean(axis=1)
        brng = np.random.default_rng(matching.cell_seed("f05_boot", level, d))
        idx = brng.integers(0, len(dk), (BOOT, len(dk)))
        bm = dk[idx].mean(axis=1)
        return float(dk.mean()), float(np.percentile(bm, 2.5)), float(np.percentile(bm, 97.5))

    levels = [("base", None, None, None)]
    for s in S_GRID:
        for G in G_GRID:
            levels.append((f"A_G{G}_s{s}", "A", G, s))
    for s in S_GRID:
        for G in G_GRID:
            levels.append((f"B_G{G}_s{s}", "B", G, s))
    for rho in RHO_GRID:
        levels.append((f"C_rho{rho}", "C", rho, None))
    rows, per_draw = [], []
    scale = []
    for name, fam, a, s in levels:
        means, ups, downs = [], 0, 0
        for d, (pks, pls) in enumerate(draws):
            R0, c0, E0 = R5[pks], crowd[pks], ev[pks]
            if fam is None:
                Rn, cn = R0, c0
            elif fam in ("A", "B"):
                kp = np.ceil(s * E0)
                Rn = R0 + a * (kp >= M_MIN) if fam == "A" else R0
                cn = c0 + a * kp / E0
            else:
                rng = np.random.default_rng(matching.cell_seed("f05_rot", a, d))
                Rn = np.array([int((rng.binomial(hk[int(pk)], 1 - a) >= M_MIN).sum()) if int(pk) in hk else 0 for pk in pks], float)
                cn = c0
            m_, lo, hi = reading(d, name, Rn, cn, pks, pls)
            means.append(m_)
            ups += lo > 0
            downs += hi < 0
            per_draw.append((name, d, m_, lo, hi))
            if fam is None:
                scale.append((float(np.median(R0)), float(np.median(c0))))
        means = np.array(means)
        row = {"level": name, "family": fam or "none", "G_or_rho": a, "s": s, "mean_D": float(means.mean()), "sd_D": float(means.std(ddof=1)), "exp_D": float(np.exp(means.mean())),
               "detected_excess": ups / len(draws), "detected_deficit": downs / len(draws)}
        rows.append(row)
        log(f"{name}: mean D {row['mean_D']:+.4f}, sd {row['sd_D']:.4f}, excess {row['detected_excess']:.0%}, deficit {row['detected_deficit']:.0%}")
    R = pd.DataFrame(rows).set_index("level")
    pd_df = pd.DataFrame(per_draw, columns=["level", "draw", "mean_d", "lo", "hi"])
    duck = duckdb.connect()
    duck.register("pd_df", pd_df)
    duck.execute(f"copy (select * from pd_df) to '{(D / 'followup_f05_draws.parquet').as_posix()}' (format parquet)")
    # gate: reproduce the logged null contrast of the development placebo diagnostics
    lg = pd.read_csv(config.REPO_ROOT / "results" / "exploration_log.csv")
    lg = lg[(lg["script"] == "placebo_diagnostics.py") & (lg["test"] == "null_contrast_adjusted")]
    logged = [json.loads(r) for p, r in zip(lg["params"], lg["result"]) if json.loads(p) == {"e": E_MIN, "m": M_MIN}][-1]
    base = R.loc["base"]
    gate = abs(base["mean_D"] - logged["mean"]) < 5.1e-5 and abs(base["sd_D"] - logged["se"]) < 5.1e-5
    log(f"gate: base mean {base['mean_D']:+.4f} sd {base['sd_D']:.4f} against logged mean {logged['mean']:+.4f} se {logged['se']:.4f}: {'PASS' if gate else 'FAIL'}")
    if not gate:
        sys.exit("reproduction gate failed: the pseudo-seed draws do not reproduce the logged null contrast; nothing was written")
    med_R, med_c = float(np.median([x[0] for x in scale])), float(np.median([x[1] for x in scale]))
    # outcome rules (declared in the register before this run)
    res = {}
    for s in S_GRID:
        hit = [G for G in G_GRID if R.loc[f"A_G{G}_s{s}", "detected_excess"] >= 0.8]
        res[f"A_s{s}"] = (min(hit) if hit else None)
    b_hidden = all(R.loc[f"B_G{G}_s{s}", "detected_excess"] <= 0.10 for s in S_GRID for G in G_GRID)
    b_deficit = {s: bool(R.loc[f"B_G{max(G_GRID)}_s{s}", "mean_D"] < 0 and R.loc[f"B_G{max(G_GRID)}_s{s}", "detected_deficit"] >= 0.5) for s in S_GRID}
    c_hit = [rho for rho in RHO_GRID if R.loc[f"C_rho{rho}", "mean_D"] <= OBSERVED_DEV_DEFICIT]
    verdicts = {
        "A": {f"s={s}": (f"the statistic sees G = {res[f'A_s{s}']} planted recurrers (detected excess in at least 80% of draws)" if res[f"A_s{s}"] else f"not detectable within G = {max(G_GRID)}") for s in S_GRID},
        "B": ("rotation hides the insiders (R5 unchanged, detected excess at most 10% in every cell)" if b_hidden else "rotation does not fully hide them (see table)") + "; " +
             ("rotation alone produces a deficit at G = 20 (mean D < 0, detected deficit in at least 50% of draws) for s = " + ", ".join(str(s) for s in S_GRID if b_deficit[s]) if any(b_deficit.values()) else "rotation alone does not produce a deficit in at least 50% of draws at G = 20"),
        "C": (f"rotation of the existing crowd can reproduce the measured deficit (mean D <= {OBSERVED_DEV_DEFICIT}) at rho = {min(c_hit)}" if c_hit else f"not at the rho values tried (mean D <= {OBSERVED_DEV_DEFICIT} not reached)"),
    }
    # report
    f3 = lambda x: f"{x:+.3f}"
    L = ["# F-05 Planted-effect check on the frozen H1 statistic (development window; placebo anchors only; EXPLORATORY)", "",
         "Generated by `scripts/followup_planted_effect.py` (record F-05 in `docs/followups/FOLLOWUP_REGISTER.md`). **Development window only; no seed anchor has a recurrence number; no seed-anchor contrast is computed; not confirmatory; it changes no class and no H1 outcome.** "
         f"{N_DRAWS} paired draws of {len(draws[0][0])} pseudo-seed anchors (the null-contrast draws of the frozen design, e = 15, m = 5, events arm, 4 placebos each); per-draw 95% percentile bootstrap, {BOOT} resamples. "
         f"Scale: the median pseudo-seed has R5 = {med_R:.0f} recurrers and crowd {med_c:.1f}; the measured dev deficit is {OBSERVED_DEV_DEFICIT}.", "",
         f"**Reproduction gate: PASS** (no intervention: mean {base['mean_D']:+.4f}, SD {base['sd_D']:.4f}; logged null contrast mean {logged['mean']:+.4f}, SE {logged['se']:.4f}). No-intervention bootstrap false-positive rate: {base['detected_excess'] + base['detected_deficit']:.1%} "
         f"(excess {base['detected_excess']:.1%}, deficit {base['detected_deficit']:.1%}; the development diagnostics logged 9% with 1,000 resamples on 100 draws).", "",
         "## A. Plant G recurring wallets (no rotation)", "", "Each planted wallet first-buys before the pseudo-seed on a share s of its events, so each counts as a recurrer.", "",
         "| s | G | mean D | exp(D) | SD over draws | detected excess | detected deficit |", "|---|---|---|---|---|---|---|"]
    for s in S_GRID:
        for G in G_GRID:
            r = R.loc[f"A_G{G}_s{s}"]
            L.append(f"| {s} | {G} | {f3(r['mean_D'])} | {r['exp_D']:.3f} | {r['sd_D']:.3f} | {r['detected_excess']:.0%} | {r['detected_deficit']:.0%} |")
    L += ["", "## B. The same early slots behind rotating addresses (each address on at most 3 events)", "", "R5 is unchanged by construction; the extra early slots raise the crowd, which the size adjustment treats as more chance to recur.", "",
          "| s | G | slots added per event | mean D | exp(D) | SD over draws | detected excess | detected deficit |", "|---|---|---|---|---|---|---|---|"]
    for s in S_GRID:
        for G in G_GRID:
            r = R.loc[f"B_G{G}_s{s}"]
            L.append(f"| {s} | {G} | {G * s:.1f} | {f3(r['mean_D'])} | {r['exp_D']:.3f} | {r['sd_D']:.3f} | {r['detected_excess']:.0%} | {r['detected_deficit']:.0%} |")
    L += ["", "## C. The existing early crowd rotates (each early slot moves to a fresh address with probability rho)", "", "| rho | mean D | exp(D) | SD over draws | detected excess | detected deficit |", "|---|---|---|---|---|---|"]
    for rho in RHO_GRID:
        r = R.loc[f"C_rho{rho}"]
        L.append(f"| {rho} | {f3(r['mean_D'])} | {r['exp_D']:.3f} | {r['sd_D']:.3f} | {r['detected_excess']:.0%} | {r['detected_deficit']:.0%} |")
    L += ["", "## Outcome by the rules declared before the run", "",
          "- **A (planted recurrers):** " + "; ".join(f"{k}: {v}" for k, v in verdicts["A"].items()) + ".",
          "- **B (rotation):** " + verdicts["B"] + ".",
          "- **C (rotation of the existing crowd):** " + verdicts["C"] + ".", "",
          "## What this does not show", "",
          "Planted wallets are added at the histogram level, independent of tokens, timing and each other; real insiders would not be. The statistic here is the frozen primary at e = 15, m = 5 only. "
          "A reading says what a count of addresses can see, not whether any group exists, and nothing about any person or any KOL. The measured deficit is not explained or excluded by this test alone: C asks only whether rotation of the already-early crowd can lower the count by that much.", "",
          f"**Log:** `followup_results/followup_log.csv` (the total after this test is the multiplicity denominator; no significance claim)."]
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    if not args.no_log:
        for name, r in R.iterrows():
            explog.log_test("followup_planted_effect.py", "dev", "f05_cell", {"level": name}, {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in r.items() if k not in ("family",)}, path=LOG_PATH)
        explog.log_test("followup_planted_effect.py", "dev", "f05_verdict", {"rule": "declared in F-05"}, {"A": verdicts["A"], "B": verdicts["B"], "C": verdicts["C"], "gate": "pass"}, path=LOG_PATH)
    log(f"wrote {args.out}")
    print("\n".join(L[:12]))


if __name__ == "__main__":
    main()
