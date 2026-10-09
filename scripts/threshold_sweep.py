"""RQ-b stage 1 on the declared grid (tasks W2-19 and W2-22; decision D28, rules in docs/PREREGISTRATION.md "Pre-run rules"). DEVELOPMENT WINDOW BY DEFAULT; with --window val it is the SINGLE CONFIRMATORY VALIDATION RUN of docs/VALIDATION_RUN_PROTOCOL.md (needs --go, refuses a second logged run).

Version 2 (9 Oct, after the D28 rules). It replaces the first sweep, whose raw statistic divided by the ARITHMETIC mean of the placebos and was therefore
biased negative under the null (seen in the null-contrast calibration of scripts/placebo_diagnostics.py); results/threshold_sweep.md before this version are
superseded. What changed: geometric log-ratios; the declared grid (e, m); placebos matched on tokens x events x entry rank (primary) and also on crowd;
canonical rank bins (eval/matching.py); seeded bootstrap intervals; the anchor floors applied to KOL and placebo anchors BEFORE the bins are built.

Version 2.1 (9 Oct, Amendment A, D29): the SOLE PRIMARY statistic is now the size-adjusted residual: per window and m, fit log(R + 0.5) = a + b1 log(events) + b2 log(crowd)
by OLS on the POOL anchors (non-seed, no KOL information) at that e, take residuals, and compare each KOL anchor's residual with the mean residual of its matched
placebos (coefficients held fixed in the bootstrap, recorded in the results and the log). Per-slot and raw count are secondaries. An equivalence sensitivity curve is
reported for the primary: the smallest margin rho whose (-log rho, +log rho) contains the 95% interval, and pass/fail at fixed margins.

For each KOL anchor (>= MIN_ANCHOR_TOKENS tokens, >= e events) and each of its matched placebos: R(m) = number of recurrers (candidates before the anchor on at least m
events; creators, deny-listed accounts and seed wallets excluded; strictly earlier). Statistics, as log-ratios of the anchor against the MEAN OF LOGS of its placebos:
  per-slot (primary): S*(m) = (R + 0.5) / (events x crowd), crowd = mean earlier buyers per event;   raw count (secondary): log(R + 1).
Matching arms: "loose" (tokens decile only; sensitivity), "events" (tokens x events x entry-rank; primary), "crowd" (events arm plus crowd quintile; robustness).
Cell result: KOL anchors included, mean log-ratio with a 95% percentile bootstrap interval over anchors (seed recorded), share of anchors above 0.
Every cell is a test and is appended to results/exploration_log.csv. The intervals are not corrected for the number of cells.

    python scripts/threshold_sweep.py [--e-grid 10 15 20] [--m-grid 4 5 6] [--no-log] [--out FILE]
"""
import argparse
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from wallet_linking import config
from wallet_linking.eval import explog, matching, splits
from wallet_linking.seeds import registry

T_MIN, MIN_SPENT, WINDOW, N_PLACEBO = 20, 1.0, "dev", 4
ARMS = {"loose": ["tbin"], "events": ["tbin", "ebin", "rbin"], "crowd": ["tbin", "ebin", "rbin", "cbin"]}
BINS = {"tbin": ("tokens", 10), "ebin": ("events", 10), "rbin": ("med_rank", 5), "cbin": ("crowd", 5)}
STATS = {"adj": "size-adjusted residual (primary)", "slot": "per-slot rate S* (secondary)", "raw": "raw count log(R + 1) (secondary)"}
MARGINS = [1.10, 1.15, 1.20, 1.25, 1.30, 1.40, 1.50]
T0 = time.time()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--e-grid", nargs="+", type=int, default=[10, 15, 20])
    ap.add_argument("--m-grid", nargs="+", type=int, default=[4, 5, 6])
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--no-log", action="store_true", help="deterministic replay for scripts/verify_sweep.py: do not append to the exploration log (use --out too)")
    ap.add_argument("--window", choices=["dev", "val"], default="dev")
    ap.add_argument("--go", default="", help="required for --window val: the exact string RUN-VALIDATION-ONCE (Walker's explicit go, protocol committed first)")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    global WINDOW
    WINDOW = args.window
    LOGP = explog.LOG_PATH if WINDOW == "dev" else explog.VAL_RUN_LOG_PATH
    SUF = "" if WINDOW == "dev" else "_val"
    if WINDOW == "val":
        if args.go != "RUN-VALIDATION-ONCE":
            raise SystemExit("The validation window is a single confirmatory run under docs/VALIDATION_RUN_PROTOCOL.md: pass --go RUN-VALIDATION-ONCE only with Walker's explicit go.")
        if not args.no_log and LOGP.exists() and explog.count(LOGP) > 0:
            raise SystemExit(f"{LOGP.name} already holds a validation run; the confirmatory run is done once. Replays for verification need --no-log and a different --out.")
    if args.out is None:
        args.out = config.REPO_ROOT / "results" / ("threshold_sweep.md" if WINDOW == "dev" else "validation_run.md")
    if WINDOW == "val" and args.no_log is False and args.out.exists():
        raise SystemExit(f"{args.out.name} already exists; the confirmatory run is done once.")
    record = (lambda *a, **k: None) if args.no_log else (lambda *a, **k: explog.log_test(*a, path=LOGP, **k))
    E_GRID, M_GRID = sorted(args.e_grid), sorted(args.m_grid)
    D = config.REPO_ROOT / "data" / "derived"
    ids = registry.load(config.REPO_ROOT / "private")
    a, b = splits.bounds(WINDOW)

    con = duckdb.connect()
    con.execute(f"set memory_limit='10GB'; set temp_directory='{(config.REPO_ROOT / 'data' / 'tmp').as_posix()}'; set threads=4; set preserve_insertion_order=false")
    con.execute(f"create view pnl as select * from read_parquet('{(D / 'wallet_token_pnl_pre.parquet').as_posix()}')")
    con.execute(f"create table deny as select wallet from read_parquet('{(D / f'denylist_{WINDOW}.parquet').as_posix()}')")
    con.register("kol_df", pd.DataFrame({"wallet": list(ids)}))
    con.execute("create table kol as select * from kol_df")
    con.execute(f"""create table cw as select wallet, mint, first_buy_key ak, entry_rank, sol_spent from pnl
                    where first_buy_ts >= {a} and first_buy_ts < {b} and n_swaps > 0 and not is_dev""")
    anchors = con.execute(f"""select wallet, count(*) tokens, median(entry_rank) med_rank,
                              count(*) filter (where entry_rank >= 2 and sol_spent >= {MIN_SPENT} and ak is not null) events
                              from cw group by wallet having count(*) >= {T_MIN}""").df()
    anchors = anchors[anchors["events"] >= min(E_GRID)].sort_values("wallet").reset_index(drop=True)
    anchors["is_kol"] = anchors["wallet"].isin(ids)
    denied = set(con.execute("select wallet from deny").df()["wallet"])
    anchors = anchors[anchors["is_kol"] | ~anchors["wallet"].isin(denied)].reset_index(drop=True)
    log(f"{int(anchors['is_kol'].sum())} KOL anchors and {int((~anchors['is_kol']).sum()):,} pool anchors at the lowest floor (tokens >= {T_MIN}, events >= {min(E_GRID)})")

    con.register("anch_df", anchors[["wallet"]])
    con.execute("""create table ev as select c.wallet aw, c.mint, c.ak from cw c join anch_df using (wallet)
                   where c.entry_rank >= 2 and c.sol_spent >= 1 and c.ak is not null""")
    con.execute("""create table pc as select p.mint, p.wallet, p.first_buy_key bk from pnl p
                   where p.first_buy_key is not null and not p.is_dev and p.mint in (select distinct mint from ev)
                     and p.wallet not in (select wallet from deny) and p.wallet not in (select wallet from kol)""")
    hist = con.execute("""select aw wallet, k, count(*) c from (
                            select e.aw, p.wallet, count(*) k from ev e join pc p on p.mint = e.mint and p.wallet <> e.aw and p.bk < e.ak group by 1, 2)
                          group by 1, 2""").df()
    log(f"recurrence histogram built: {len(hist):,} rows")
    hh = {x: h for x, h in hist.groupby("wallet")}
    anchors["crowd"] = [float((hh[x]["k"] * hh[x]["c"]).sum()) / ev if x in hh else 0.0 for x, ev in zip(anchors["wallet"], anchors["events"])]
    n0 = len(anchors)
    anchors = anchors[anchors["crowd"] > 0].reset_index(drop=True)   # per-slot rate undefined without earlier buyers: not an eligible anchor (pre-run rule 1)
    log(f"dropped {n0 - len(anchors)} anchors with no earlier buyer (per-slot rate undefined)")
    for m in M_GRID:
        anchors[f"R{m}"] = [int(hh[x].loc[hh[x]["k"] >= m, "c"].sum()) if x in hh else 0 for x in anchors["wallet"]]
        anchors[f"slot{m}"] = np.log((anchors[f"R{m}"] + 0.5) / (anchors["events"] * np.maximum(anchors["crowd"], 1e-9)))
        anchors[f"raw{m}"] = np.log(anchors[f"R{m}"] + 1.0)
    for name, df_ in ((f"verify_sweep{SUF}_hist", hist), (f"verify_sweep{SUF}_anchors", anchors)):   # intermediates for scripts/verify_sweep.py (git-ignored)
        con.register("tmp_df", df_)
        con.execute(f"copy tmp_df to '{(D / f'{name}.parquet').as_posix()}' (format parquet)")
        con.unregister("tmp_df")

    WLAB = "development window; EXPLORATORY" if WINDOW == "dev" else "VALIDATION window; CONFIRMATORY single run, docs/VALIDATION_RUN_PROTOCOL.md"
    L = [f"# RQ-b stage 1 on the declared grid ({WLAB})", "",
         "Generated by `scripts/threshold_sweep.py` (version 2, decision D28; rules in `docs/PREREGISTRATION.md`). **" + ("Development window only; validation and the locked test were not touched." if WINDOW == "dev" else "Validation window only; the locked test was not touched.") + "** "
         "Counts and pseudonymous statistics only (version 2.1, Amendment A: the size-adjusted residual is the sole primary). This version supersedes the first sweep, whose arithmetic-mean placebo ratio was biased negative under the null.", "",
         f"Anchors: >= {T_MIN} tokens first bought and >= e events, applied to KOL and placebo anchors before the bins are built. Grid: e in {E_GRID}, m in {M_GRID}; primary e = 15, m = 5 "
         "(selected by the pre-registered placebo-only rule, `results/placebo_diagnostics.md`). Log-ratio = anchor statistic minus the mean over its up-to-4 matched placebos of the same statistic "
         "(adjusted: residual of the pool-fitted log(R + 0.5) on log events and log crowd; per-slot: log of (R + 0.5) / (events x crowd); raw: log(R + 1)); 0 = no excess. Arms: loose = tokens decile; events = tokens x events x entry rank (primary); crowd = events arm + crowd quintile (robustness). "
         f"Bootstrap: {args.boot} resamples over anchors, seed per cell (shown). Not corrected for the number of cells.", ""]
    all_plc = []
    eq_rows = []
    for e in E_GRID:
        sub = anchors[anchors["events"] >= e].reset_index(drop=True)   # floors applied BEFORE bins
        kols = sub[sub["is_kol"]].reset_index(drop=True)
        pool = sub[~sub["is_kol"]].reset_index(drop=True)
        for key, (col, q) in BINS.items():
            pool[key] = matching.rank_bins(pool[col].to_numpy(), q)
            kols[key] = [matching.bin_of(pool[col].to_numpy(), pool[key].to_numpy(), q, v) for v in kols[col]]
        fits = {}
        for m in M_GRID:   # Amendment A: OLS on the pool only, refit per window and e
            X = np.column_stack([np.ones(len(pool)), np.log(pool["events"]), np.log(pool["crowd"])])
            y = np.log(pool[f"R{m}"] + 0.5).to_numpy()
            beta = np.linalg.lstsq(X, y, rcond=None)[0]
            fits[m] = beta
            pool[f"adj{m}"] = y - X @ beta
            kols[f"adj{m}"] = np.log(kols[f"R{m}"] + 0.5) - (beta[0] + beta[1] * np.log(kols["events"]) + beta[2] * np.log(kols["crowd"]))
            record("threshold_sweep.py", WINDOW, "adj_fit", {"e": e, "m": m}, {"a": round(float(beta[0]), 5), "b_events": round(float(beta[1]), 5), "b_crowd": round(float(beta[2]), 5), "n_pool": len(pool)})
        L += [f"### Fitted coefficients at e = {e} (pool of {len(pool):,} anchors): " + "; ".join(f"m = {m}: a {fits[m][0]:+.4f}, b_events {fits[m][1]:.4f}, b_crowd {fits[m][2]:.4f}" for m in M_GRID), ""]
        kidx = kols.set_index("wallet")
        for arm, keys in ARMS.items():
            cells = {k: g.index.to_numpy() for k, g in pool.groupby(keys if len(keys) > 1 else keys[0])}
            used: set[int] = set()
            plc_of: dict[str, np.ndarray] = {}
            for _, k in kols.iterrows():
                cell = tuple(k[x] for x in keys) if len(keys) > 1 else k[keys[0]]
                idx = np.array([j for j in cells.get(cell, []) if j not in used], int)
                pick = (np.random.default_rng(matching.cell_seed("placebo", e, arm, k["wallet"])).choice(idx, size=min(N_PLACEBO, len(idx)), replace=False)
                        if len(idx) else idx)
                used.update(int(j) for j in pick)
                plc_of[k["wallet"]] = pick
                all_plc += [(e, arm, k["wallet"], pool.loc[j, "wallet"]) for j in pick]
            n_full = sum(len(v) >= N_PLACEBO for v in plc_of.values())
            incl = [w for w, v in plc_of.items() if len(v) >= 1]
            bal = []   # size balance for this arm (tokens, events, crowd; no recurrence)
            for nm in ("tokens", "events", "crowd"):
                vals = [float(np.log(kidx.loc[w, nm]) - np.log(pool.loc[plc_of[w], nm]).mean()) for w in incl]   # geometric placebo mean
                seed = matching.cell_seed("balance", e, arm, nm)
                mean, lo, hi = matching.boot_ci(vals, args.boot, seed)
                bal.append(f"{nm} {mean:+.3f} ({lo:+.3f}, {hi:+.3f})")
                record("threshold_sweep.py", WINDOW, f"balance_{nm}", {"e": e, "arm": arm, "form": "geometric"}, {"n": len(vals), "mean_logratio": round(mean, 4), "ci_lo": round(lo, 4), "ci_hi": round(hi, 4), "seed": seed})
            L += [f"## e = {e}, arm = {arm}: {len(kols)} KOL anchors, {len(incl)} with placebos, {n_full} with the full {N_PLACEBO}", "",
                  f"Size balance, KOL vs placebos (mean log-ratio, 95% CI): {'; '.join(bal)}.", "",
                  "| statistic | m | KOL anchors | mean log-ratio (95% CI) | share > 0 | bootstrap seed |", "|---|---|---|---|---|---|"]
            for st in STATS:
                for m in M_GRID:
                    col = f"{st}{m}"
                    ratios = [float(kidx.loc[w, col] - pool.loc[plc_of[w], col].mean()) for w in incl]
                    seed = matching.cell_seed("sweep", e, arm, st, m)
                    mean, lo, hi = matching.boot_ci(ratios, args.boot, seed)
                    share = float(np.mean(np.array(ratios) > 0))
                    record("threshold_sweep.py", WINDOW, "stage1_recurrence_vs_placebo", {"e": e, "arm": arm, "stat": st, "m": m},
                           {"anchors": len(ratios), "mean_logratio": round(mean, 4), "ci_lo": round(lo, 4), "ci_hi": round(hi, 4), "share_gt0": round(share, 3), "seed": seed})
                    if st == "adj":
                        eq_rows.append((e, arm, m, mean, lo, hi))
                    L.append(f"| {STATS[st].split(' (')[0]} | {m} | {len(ratios)} | {mean:+.3f} ({lo:+.3f}, {hi:+.3f}) | {share:.0%} | {seed} |")
            L.append("")
        log(f"e = {e} done")
    con.register("tmp_df", pd.DataFrame(all_plc, columns=["e", "arm", "kol", "placebo"]))
    con.execute(f"copy tmp_df to '{(D / f'verify_sweep{SUF}_plc.parquet').as_posix()}' (format parquet)")
    L += ["## Equivalence sensitivity curve for the primary (size-adjusted) statistic", "",
          "rho_min = the smallest ratio margin such that the 95% interval of the mean log-ratio lies inside (-log rho, +log rho). Pass/fail columns: does the interval lie inside the margin? "
          "(Delta = 1.25 is the declared summary margin; the curve lets a reader choose another.)", "",
          "| e | arm | m | mean (95% CI) | rho_min | " + " | ".join(f"{r:.2f}" for r in MARGINS) + " |", "|---|---|---|---|---|" + "---|" * len(MARGINS)]
    for (e, arm, m, mean, lo, hi) in eq_rows:
        rho = float(np.exp(max(abs(lo), abs(hi))))
        L.append(f"| {e} | {arm} | {m} | {mean:+.3f} ({lo:+.3f}, {hi:+.3f}) | {rho:.3f} | " + " | ".join("pass" if rho <= r else "fail" for r in MARGINS) + " |")
    L.append("")
    # ---- protocol classification (docs/VALIDATION_RUN_PROTOCOL.md section 3): mechanical, from the primary statistic's intervals ----------------
    LIM = float(np.log(1.25))

    def cell_class(lo, hi):
        if lo > 0:
            return "excess", lo > LIM
        if hi < 0:
            return "deficit", hi < -LIM
        return ("equivalent" if (lo > -LIM and hi < LIM) else "inconclusive"), False

    cls = {(e, arm, m): cell_class(lo, hi) for (e, arm, m, mean, lo, hi) in eq_rows}
    prim_key = (15, "events", 5)
    if prim_key in cls:
        grid18 = [cls[(e, arm, m)][0] for arm in ("events", "crowd") for e in E_GRID for m in M_GRID if (e, arm, m) in cls]
        prim = cls[prim_key][0]
        tier = ("strong" if all(c == "excess" for c in grid18) else "partial") if prim == "excess" else "none"
        robust = len(set(grid18)) == 1
        counts = {c: grid18.count(c) for c in sorted(set(grid18))}
        beyond = cls[prim_key][1]
        record("threshold_sweep.py", WINDOW, "protocol_classification", {"primary": "e15_m5_events"}, {"primary_class": prim, "beyond_25pct": bool(beyond), "tier": tier, "robust_18_cells": bool(robust), "class_counts_18_cells": counts})
        L += ["## Protocol classification (`docs/VALIDATION_RUN_PROTOCOL.md` section 3; mechanical)", "",
              f"- Primary cell (e = 15, m = 5, events arm, size-adjusted residual): **{prim}**{' beyond 25%' if beyond else ''}.",
              f"- H1 outcome tier (D21): **{tier}** (strong = primary and all 18 events-arm and crowd-arm cells of the declared grid are excess; partial = primary excess only).",
              f"- Grid agreement over the 18 cells: {'robust (all in one class)' if robust else 'grid-dependent'}; classes {counts}.",
              "- Secondaries (per-slot, raw count), the loose arm and any divergence are read from the tables above and reported next to this classification; they never change it.", ""]
    L += [f"**Exploration log:** `results/{LOGP.name}` holds {explog.count(LOGP)} tests in total" + (" (the correction family for any exploratory finding on the development window)." if WINDOW == "dev" else " (the single confirmatory run)."), "",
          "## How to read this", "",
          "- The primary cell is e = 15, m = 5, arm = events, statistic = size-adjusted residual (Amendment A); per-slot and raw count are secondaries reported regardless. Conclusions must hold across the declared grid (e in {10, 15, 20}, m in {4, 5, 6}) and the crowd arm; if they diverge, the divergence is the finding.",
          "- Under the null the mean log-ratio is about 0 (calibrated in `results/placebo_diagnostics.md`, section 3); an interval that includes 0 is not evidence of equivalence: for that the interval must lie inside +-log(1.25) and the minimum detectable effect must be at most that (pre-run rule 6).",
          "- Placebos are matched on activity, events and entry rank (and crowd in the crowd arm), not on anything else; this is a " + ("development-window result." if WINDOW == "dev" else "validation-window result; classes and claims follow the protocol, not this table.")]
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
