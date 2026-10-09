"""Placebo-only and size-only diagnostics for choosing the H1 parameters (decision D28; rules in docs/PREREGISTRATION.md, pre-run rules 2, 3 and 6).
DEVELOPMENT OR VALIDATION WINDOW (--window; never the locked test), PLACEBO-ONLY AND SIZE-ONLY. BLIND TO THE KOL-VERSUS-PLACEBO CONTRAST: the recurrence outcome is computed only for non-seed wallets. Seed wallets enter only
through eligibility counts (tokens, events) and bin membership, never through any recurrence number.

Pool = eligible non-seed, non-deny-listed wallets (MIN_ANCHOR_TOKENS = 20 tokens first bought in the window; events >= min of the e grid).
Outputs (results/placebo_diagnostics.md):
  1. Per (e, m): pool anchors, share with zero recurrers, sd of log per-slot rate among anchors with R > 0, relative change of that sd to the next larger e,
     and the number of KOL anchors eligible at e (counts only). These feed the selection rule.
  2. Crowd and size balance, KOL versus bin-matched placebos: tokens, events and crowd only (no recurrence).
  3. Null contrast: pseudo-KOLs (random pool wallets drawn from the same bins as the real KOL anchors) against 4 bin-matched placebos, repeated; the sd of the mean
     log-ratio gives the minimum detectable effect (80% power, two-sided 5%) and the bootstrap interval's false-positive rate, for each (e, m).
Per-slot rate S*(m) = (R(m) + 0.5) / (events x crowd); crowd = mean earlier buyers per event; log-ratio = log S*_anchor minus the MEAN OF log S* over its placebos (a geometric mean: dividing by the arithmetic mean of the placebos has a negative bias under the null, seen in the first test run of this script, and is not used).
Every (e, m) cell is logged (dev: results/exploration_log.csv; val: results/validation_prep_log.csv, decision D32 protocol).
On the validation window a fourth section compares the pool fit with the dev fit under the 0.15 stability rule (Amendment A). e and m are NOT re-selected.

    python scripts/placebo_diagnostics.py [--draws 300] [--boot 1000] [--sample-for-fpr 100] [--no-log] [--out FILE]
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

E_GRID = [5, 10, 15, 20, 30]
M_GRID = [3, 4, 5, 6, 8, 10]
T_MIN, MIN_SPENT, WINDOW, N_PLACEBO = 20, 1.0, "dev", 4
T0 = time.time()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--draws", type=int, default=300)
    ap.add_argument("--boot", type=int, default=1000)
    ap.add_argument("--sample-for-fpr", type=int, default=100, help="number of null draws on which the bootstrap interval is also computed")
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--window", choices=["dev", "val", "test"], default="dev")
    ap.add_argument("--go", default="", help="required for --window test: PREP-TEST-PLACEBO-ONLY (locked-test preparation, D35; no seed recurrence is ever computed)")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    global WINDOW
    WINDOW = args.window
    if WINDOW == "test" and args.go != "PREP-TEST-PLACEBO-ONLY":
        raise SystemExit("The locked test window is prepared under the D35 protocol: pass --go PREP-TEST-PLACEBO-ONLY with Walker's go.")
    LOGP = {"dev": explog.LOG_PATH, "val": explog.VAL_LOG_PATH, "test": explog.TEST_PREP_LOG_PATH}[WINDOW]
    if args.out is None:
        args.out = config.REPO_ROOT / "results" / {"dev": "placebo_diagnostics.md", "val": "validation_prep.md", "test": "test_prep.md"}[WINDOW]
    record = (lambda *a, **k: None) if args.no_log else (lambda *a, **k: explog.log_test(*a, path=LOGP, **k))
    rec_always = record   # replays (--no-log) must not append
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
    is_kol = anchors["wallet"].isin(ids)
    denied = set(con.execute("select wallet from deny").df()["wallet"])
    kols = anchors[is_kol].reset_index(drop=True)
    pool = anchors[~is_kol & ~anchors["wallet"].isin(denied)].reset_index(drop=True)
    log(f"{len(pool):,} pool anchors, {len(kols)} seed anchors (eligibility only)")

    # recurrence histogram for POOL anchors only (no seed wallet gets a recurrence number)
    con.register("pool_df", pool[["wallet"]])
    con.execute("""create table ev as select c.wallet aw, c.mint, c.ak from cw c join pool_df using (wallet)
                   where c.entry_rank >= 2 and c.sol_spent >= 1 and c.ak is not null""")
    con.execute("""create table pc as select p.mint, p.wallet, p.first_buy_key bk from pnl p
                   where p.first_buy_key is not null and not p.is_dev and p.mint in (select distinct mint from ev)
                     and p.wallet not in (select wallet from deny) and p.wallet not in (select wallet from kol)""")
    hist = con.execute("""select aw wallet, k, count(*) c from (
                            select e.aw, p.wallet, count(*) k from ev e join pc p on p.mint = e.mint and p.wallet <> e.aw and p.bk < e.ak group by 1, 2)
                          group by 1, 2""").df()
    log(f"histogram built: {len(hist):,} rows")
    # crowd for seed anchors (size diagnostic only): earlier buyers per event, counted without any recurrence threshold
    con.register("kol_a", kols[["wallet"]])
    # pc2: earlier-buyer lists over the mints of the seed anchors' events (size diagnostic only)
    con.execute("""create table pc2 as select p.mint, p.first_buy_key bk from pnl p
                   where p.first_buy_key is not null and not p.is_dev and p.wallet not in (select wallet from deny) and p.wallet not in (select wallet from kol)
                     and p.mint in (select c.mint from cw c join kol_a using (wallet))""")
    kcrowd = con.execute("""select e.aw wallet, count(*) n_before from (select c.wallet aw, c.mint, c.ak from cw c join kol_a using (wallet)
                                where c.entry_rank >= 2 and c.sol_spent >= 1 and c.ak is not null) e
                            join pc2 p on p.mint = e.mint and p.bk < e.ak group by 1""").df().set_index("wallet")["n_before"]
    log("seed crowd built")
    kols = kols[kols["wallet"].map(kcrowd).fillna(0) > 0].reset_index(drop=True)   # per-slot rate needs crowd > 0 for seed anchors too (none dropped on dev)

    ev_n = pool.set_index("wallet")["events"]
    hh = {x: h for x, h in hist.groupby("wallet")}
    n_before = pd.Series({x: float((h["k"] * h["c"]).sum()) for x, h in hh.items()}).reindex(ev_n.index, fill_value=0.0)
    crowd = n_before / ev_n
    keep = crowd > 0   # per-slot rate undefined without earlier buyers: such wallets are not eligible anchors (pre-run rule 1, applied before matching)
    log(f"dropping {int((~keep).sum())} pool anchors with no earlier buyer (per-slot rate undefined)")
    ev_n, crowd = ev_n[keep], crowd[keep]
    pool = pool[pool["wallet"].isin(ev_n.index)].reset_index(drop=True)
    Rm = {m: pd.Series({x: int(h.loc[h["k"] >= m, "c"].sum()) for x, h in hh.items()}).reindex(ev_n.index, fill_value=0).to_numpy() for m in M_GRID}
    slot = {m: (Rm[m] + 0.5) / (ev_n.to_numpy() * np.maximum(crowd.to_numpy(), 1e-9)) for m in M_GRID}
    ev_arr = pool["events"].to_numpy()
    save = lambda df_, name: (con.register("tmp_df", df_), con.execute(f"copy tmp_df to '{(D / f'verify_pd_{WINDOW}_{name}.parquet').as_posix()}' (format parquet)"), con.unregister("tmp_df"))
    pool_out = pool[["wallet", "tokens", "events", "med_rank"]].copy()
    pool_out["crowd"] = crowd.to_numpy()
    for m in M_GRID:
        pool_out[f"R{m}"] = Rm[m]
    save(pool_out, "pool")
    save(hist, "hist")
    draw_rows = []

    WN = {"dev": "development", "val": "validation", "test": "locked test"}[WINDOW]
    L = [f"# Placebo-only and size-only diagnostics for the H1 parameters ({WN} window; blind to the KOL-placebo contrast)", "",
         "Generated by `scripts/placebo_diagnostics.py` (decision D28; rules written before this run in `docs/PREREGISTRATION.md`). **" + WN.capitalize() + " window only; the other windows were not touched.** "
         "Recurrence numbers exist only for non-seed wallets; seed wallets appear only as eligibility counts and in the size balance (tokens, events, crowd).", "",
         f"Pool: {len(pool):,} eligible non-seed, non-deny-listed wallets (>= {T_MIN} tokens, >= {min(E_GRID)} events). Per-slot rate S*(m) = (R(m) + 0.5) / (events x crowd).", "",
         "## 1. Well-behavedness by minimum anchor events e and minimum recurrer events m", "",
         "| e | m | pool anchors | zero recurrers | sd log S* (R > 0) | relative change of sd to next e | seed anchors eligible |", "|---|---|---|---|---|---|---|"]
    sd_tab = {}
    for m in M_GRID:
        for e in E_GRID:
            sel = (ev_arr >= e) & (Rm[m] > 0)
            sd_tab[(e, m)] = float(np.log(slot[m][sel]).std()) if sel.sum() > 1 else float("nan")
    for m in M_GRID:
        for i, e in enumerate(E_GRID):
            sel = ev_arr >= e
            zero = float((Rm[m][sel] == 0).mean())
            nxt = E_GRID[i + 1] if i + 1 < len(E_GRID) else None
            rel = abs(sd_tab[(nxt, m)] - sd_tab[(e, m)]) / sd_tab[(e, m)] if nxt else float("nan")
            n_kol = int((kols["events"] >= e).sum())
            res = {"pool_anchors": int(sel.sum()), "zero_share": round(zero, 4), "sd_log_slot": round(sd_tab[(e, m)], 4),
                   "rel_change_sd_next_e": None if nxt is None else round(rel, 4), "seed_anchors_eligible": n_kol}
            record("placebo_diagnostics.py", WINDOW, "well_behaved", {"e": e, "m": m}, res)
            L.append(f"| {e} | {m} | {int(sel.sum()):,} | {zero:.1%} | {sd_tab[(e, m)]:.3f} | {'' if nxt is None else f'{rel:.1%}'} | {n_kol} |")
    log("table 1 done")

    # ---- 2. size balance KOL vs bin-matched placebos (tokens, events, crowd only) ------------------------------------------------------------
    pool["tbin"] = matching.rank_bins(pool["tokens"].to_numpy(), 10)
    pool["ebin"] = matching.rank_bins(pool["events"].to_numpy(), 10)
    pool["rbin"] = matching.rank_bins(pool["med_rank"].to_numpy(), 5)
    for key, col, q in (("tbin", "tokens", 10), ("ebin", "events", 10), ("rbin", "med_rank", 5)):
        kols[key] = [matching.bin_of(pool[col].to_numpy(), pool[key].to_numpy(), q, v) for v in kols[col]]
    pool["crowd"] = crowd.to_numpy()
    kols["crowd"] = (kcrowd / kols.set_index("wallet")["events"]).reindex(kols["wallet"]).to_numpy()
    save(kols[["wallet", "tokens", "events", "med_rank", "crowd"]], "kols")
    cells = {k: g.index.to_numpy() for k, g in pool.groupby(["tbin", "ebin", "rbin"])}
    rng = np.random.default_rng(matching.cell_seed("placebo_diagnostics", "balance"))
    bal = {"events": [], "tokens": [], "crowd": []}
    n_with4 = 0
    for k in kols.itertuples():
        cand = cells.get((k.tbin, k.ebin, k.rbin), np.array([], int))
        if len(cand) >= N_PLACEBO:
            n_with4 += 1
        if len(cand) == 0:
            continue
        pick = rng.choice(cand, size=min(N_PLACEBO, len(cand)), replace=False)
        for nm in bal:
            kv = getattr(k, nm)
            pv = pool.loc[pick, nm].to_numpy(float)
            if kv > 0 and (pv > 0).all():
                bal[nm].append(float(np.log(kv) - np.log(pv).mean()))   # geometric: the arithmetic placebo mean biases the log-ratio negative
    L += ["", "## 2. Size balance: seed anchors versus bin-matched placebos (tokens, events, crowd; no recurrence outcome)", "",
          f"{len(kols)} seed anchors (>= {min(E_GRID)} events); {n_with4} of them have at least {N_PLACEBO} placebos in their (tokens, events, entry-rank) cell. "
          "Crowd is not a matching dimension here, so its imbalance shows what the crowd arm would remove.", "",
          "| quantity | n | mean log-ratio (95% CI) | bootstrap seed |", "|---|---|---|---|"]
    for nm, vals in bal.items():
        seed = matching.cell_seed("balance", nm)
        mean, lo, hi = matching.boot_ci(vals, args.boot, seed)
        rec_always("placebo_diagnostics.py", WINDOW, f"balance_{nm}", {"e": min(E_GRID), "form": "geometric"}, {"n": len(vals), "mean_logratio": round(mean, 4), "ci_lo": round(lo, 4), "ci_hi": round(hi, 4), "seed": seed})
        L.append(f"| {nm} | {len(vals)} | {mean:+.3f} ({lo:+.3f}, {hi:+.3f}) | {seed} |")
    log("size balance done")

    # ---- 3. null contrast: pseudo-KOLs against bin-matched placebos ---------------------------------------------------------------------------
    L += ["", f"## 3. Null contrast and minimum detectable effect ({args.draws} draws; each draw = pseudo-KOLs from the real KOL bins vs {N_PLACEBO} bin-matched placebos)", "",
          "SE = sd over draws of the mean log-ratio of S*; MDE = 2.80 x SE (80% power, two-sided 5%); FPR = share of draws whose bootstrap interval excludes 0 "
          f"(computed on the first {args.sample_for_fpr} draws; 5% expected).", "",
          "| e | m | KOL-like anchors per draw | per-slot: mean | SE | MDE ratio | FPR | adjusted (primary): mean | SE | MDE (log) | MDE ratio | FPR |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    kol_cells = [(k.tbin, k.ebin, k.rbin, k.events) for k in kols.itertuples()]
    resid = {}   # Amendment A: size-adjusted residual, OLS fitted on the pool anchors at that e (placebo universe only)
    for e in E_GRID:
        selp = ev_arr >= e
        Xp = np.column_stack([np.ones(selp.sum()), np.log(ev_arr[selp]), np.log(crowd.to_numpy()[selp])])
        for m in M_GRID:
            yy = np.log(Rm[m][selp] + 0.5)
            bb = np.linalg.lstsq(Xp, yy, rcond=None)[0]
            r_all = np.full(len(pool), np.nan)
            r_all[selp] = yy - Xp @ bb
            resid[(e, m)] = r_all
    mde = {}
    for e in E_GRID:
        usable = [c for c in kol_cells if c[3] >= e]
        for m in M_GRID:
            rngm = np.random.default_rng(matching.cell_seed("null", e, m))
            means, fp, nfp = [], 0, 0
            ameans, afp = [], 0
            for d in range(args.draws):
                ratios, aratios = [], []
                used: set[int] = set()
                for (tb, eb, rb, _) in usable:
                    idx = cells.get((tb, eb, rb))
                    if idx is None:
                        continue
                    idx = idx[ev_arr[idx] >= e]
                    if len(idx) < N_PLACEBO + 1:
                        continue
                    pk = int(rngm.choice(idx))
                    rest = idx[(idx != pk) & ~np.isin(idx, list(used))]
                    if len(rest) < N_PLACEBO:
                        continue
                    ps = rngm.choice(rest, size=N_PLACEBO, replace=False)
                    used.update(int(x) for x in ps)
                    ratios.append(float(np.log(slot[m][pk]) - np.log(slot[m][ps]).mean()))
                    aratios.append(float(resid[(e, m)][pk] - resid[(e, m)][ps].mean()))
                if not ratios:
                    continue
                means.append(float(np.mean(ratios)))
                ameans.append(float(np.mean(aratios)))
                draw_rows.append((e, m, d, means[-1], ameans[-1]))
                if d < args.sample_for_fpr:
                    _, lo, hi = matching.boot_ci(ratios, args.boot, matching.cell_seed("null_boot", e, m, d))
                    nfp += 1
                    fp += (lo > 0) or (hi < 0)
                    _, alo, ahi = matching.boot_ci(aratios, args.boot, matching.cell_seed("null_boot_adj", e, m, d))
                    afp += (alo > 0) or (ahi < 0)
            means, ameans = np.array(means), np.array(ameans)
            se, ase = float(means.std(ddof=1)), float(ameans.std(ddof=1))
            mde[(e, m)] = 2.8 * ase
            res = {"draws": len(means), "kol_like_per_draw": len(ratios), "mean": round(float(means.mean()), 4), "se": round(se, 4), "mde_log": round(2.8 * se, 4), "fpr": round(fp / max(nfp, 1), 3)}
            ares = {"draws": len(ameans), "mean": round(float(ameans.mean()), 4), "se": round(ase, 4), "mde_log": round(2.8 * ase, 4), "fpr": round(afp / max(nfp, 1), 3)}
            record("placebo_diagnostics.py", WINDOW, "null_contrast", {"e": e, "m": m}, res)
            record("placebo_diagnostics.py", WINDOW, "null_contrast_adjusted", {"e": e, "m": m}, ares)
            L.append(f"| {e} | {m} | {len(ratios)} | {means.mean():+.4f} | {se:.4f} | {np.exp(2.8 * se):.3f} | {fp / max(nfp, 1):.0%} | {ameans.mean():+.4f} | {ase:.4f} | {2.8 * ase:.4f} | {np.exp(2.8 * ase):.3f} | {afp / max(nfp, 1):.0%} |")
        log(f"null contrast e = {e} done")
    save(pd.DataFrame(draw_rows, columns=["e", "m", "draw", "mean_slot", "mean_adj"]), "draws")
    if WINDOW in ("val", "test"):
        # ---- 4. stability of the pool fit against the dev fit (Amendment A, 0.15 rule); placebo-only ------------------------------------------------
        import csv
        import json
        dev_fit = {}
        with open(explog.LOG_PATH, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["script"] == "threshold_sweep.py" and row["test"] == "adj_fit":
                    pr = json.loads(row["params"])
                    dev_fit[(pr["e"], pr["m"])] = json.loads(row["result"])
        val_fit = {}
        if WINDOW == "test":   # the validation fit, for information (the stability rule itself is against dev)
            with open(explog.VAL_RUN_LOG_PATH, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    if row["script"] == "threshold_sweep.py" and row["test"] == "adj_fit":
                        pr = json.loads(row["params"])
                        val_fit[(pr["e"], pr["m"])] = json.loads(row["result"])
        L += ["", f"## 4. Stability of the pool fit: {WN} against dev (Amendment A rule: report both if a coefficient moves by more than 0.15 at the primary m)", "",
              "| e | m | b_events dev | b_events this window | change | b_crowd dev | b_crowd this window | change | pool anchors | flag (> 0.15) | validation fit (b_events, b_crowd; information) |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for e in (10, 15, 20):
            selp = ev_arr >= e
            Xp = np.column_stack([np.ones(selp.sum()), np.log(ev_arr[selp]), np.log(crowd.to_numpy()[selp])])
            for m in (4, 5, 6):
                bb = np.linalg.lstsq(Xp, np.log(Rm[m][selp] + 0.5), rcond=None)[0]
                dv = dev_fit.get((e, m))
                if dv is None:
                    continue
                d1, d2 = bb[1] - dv["b_events"], bb[2] - dv["b_crowd"]
                flag = "FLAG" if max(abs(d1), abs(d2)) > 0.15 else "ok"
                record("placebo_diagnostics.py", WINDOW, "adj_fit_validation", {"e": e, "m": m},
                       {"a": round(float(bb[0]), 5), "b_events": round(float(bb[1]), 5), "b_crowd": round(float(bb[2]), 5), "n_pool": int(selp.sum()), "d_events_vs_dev": round(float(d1), 4), "d_crowd_vs_dev": round(float(d2), 4)})
                L.append(f"| {e} | {m} | {dv['b_events']:.3f} | {bb[1]:.3f} | {d1:+.3f} | {dv['b_crowd']:.3f} | {bb[2]:.3f} | {d2:+.3f} | {int(selp.sum()):,} | {flag} | {('%.3f, %.3f' % (val_fit[(e, m)]['b_events'], val_fit[(e, m)]['b_crowd'])) if (e, m) in val_fit else ''} |")
        L += ["", "(Primary cell is e = 15, m = 5. The validation claim uses the validation fit either way; a flag means both fits are reported and the instability is a finding.)"]
    L += ["", f"**Exploration log:** `results/{LOGP.name}` holds {explog.count(LOGP)} tests.", "",
          "## How to read this", "",
          "- Table 1 feeds the pre-registered selection rule (zero share at most 5% at the primary m; sd change to the next e at most 10%; at least 50 seed anchors eligible).",
          "- Table 2 feeds the crowd rule (a 95% interval for crowd that excludes 0 triggers the crowd-matched arm).",
          "- Table 3: if the MDE ratio at the chosen cell exceeds 1.25 (Delta = log 1.25), a null cannot be claimed there; the result would be inconclusive. "
          "Pseudo-KOLs draw their own bin cells, so draws overlap the pool; the SE is a null-contrast estimate, not a power calculation for a real effect of a given shape."]
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
