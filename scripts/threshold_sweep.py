"""Threshold sweep for RQ-b stage 1 (task W2-19, decision D25). DEVELOPMENT WINDOW ONLY; EXPLORATORY.

Why: one fixed cutoff can hide a real effect (a steady 4 events against a cutoff of 5). So instead of choosing minimum events,
anchor activity and control strictness by hand, this reports the whole curve, and the thresholds for validation are then chosen
from it and written in docs/PREREGISTRATION.md before validation runs (rule in that file, item 6).

Statistic (aggregate, one number per anchor; hierarchical design D21): a "recurrer" of an anchor is a candidate wallet that entered
strictly before the anchor in at least m of the anchor's events. R(a, m) = number of recurrers. For each KOL anchor we compare R with
the mean R of its matched placebo anchors (ordinary wallets with the same eligibility, matched on activity), as log((R + 1) / (R_placebo + 1)).
Cell result: anchors included, median R for KOL and for placebo, mean log-ratio with a bootstrap 95% interval over anchors, share of
anchors with ratio above 1. A curve that is flat near zero means no excess recurrence at any setting; a slope is what a single cutoff would hide.

Swept: m (minimum events for a recurrer) in M_GRID; anchor activity T (tokens first bought in the window) in T_GRID;
control strictness: "loose" = placebos matched on tokens decile only; "events" = tokens decile x events decile x usual entry-rank quintile (D27: placebos matched on events, so size is controlled by design).
Fixed (as EVAL_SPEC 8.2): event = anchor not the first buyer and spent 1+ SOL; anchor needs EVENTS_MIN events; candidates exclude deny-listed
accounts, token creators and seed wallets; ties are dropped (strictly earlier only).

Every cell is one test and is appended to results/exploration_log.csv (src/wallet_linking/eval/explog.py); the log count is the correction family.
The 'p' column is NOT multiplicity-corrected and must not be quoted as confirmatory.

    python scripts/threshold_sweep.py [--placebos 4] [--boot 2000]
"""
import argparse
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from wallet_linking import config
from wallet_linking.eval import explog, splits
from wallet_linking.seeds import registry

M_GRID = [3, 4, 5, 6, 8, 10, 15, 20]
T_GRID = [5, 10, 20, 40]
STRICTNESS = ["loose", "events"]
EVENTS_MIN, MIN_SPENT, WINDOW = 5, 1.0, "dev"
T0 = time.time()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def boot_ci(x: np.ndarray, n: int, rng: np.random.Generator) -> tuple[float, float, float]:
    x = np.asarray(x, float)
    m = x.mean()
    if len(x) < 2:
        return m, float("nan"), float("nan")
    means = rng.choice(x, size=(n, len(x)), replace=True).mean(axis=1)
    return m, *np.quantile(means, [0.025, 0.975])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--placebos", type=int, default=4, help="placebo anchors per KOL anchor and per strictness level")
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--no-log", action="store_true", help="deterministic replay for scripts/verify_*: do not append to the exploration log (use --out to avoid overwriting the results file)")
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "results" / "threshold_sweep.md")
    args = ap.parse_args()
    record = (lambda *a, **k: None) if args.no_log else explog.log_test
    D = config.REPO_ROOT / "data" / "derived"
    ids = registry.load(config.REPO_ROOT / "private")
    rng = np.random.default_rng(11)
    a, b = splits.bounds(WINDOW)

    con = duckdb.connect()
    con.execute(f"set memory_limit='10GB'; set temp_directory='{(config.REPO_ROOT / 'data' / 'tmp').as_posix()}'; set threads=4; set preserve_insertion_order=false")
    con.execute(f"create view pnl as select * from read_parquet('{(D / 'wallet_token_pnl_pre.parquet').as_posix()}')")
    con.execute(f"create table deny as select wallet from read_parquet('{(D / f'denylist_{WINDOW}.parquet').as_posix()}')")
    con.register("kol_df", pd.DataFrame({"wallet": list(ids), "kid": [ids[w] for w in ids]}))
    con.execute("create table kol as select * from kol_df")
    con.execute(f"""create table cw as select wallet, mint, first_buy_key ak, entry_rank, sol_spent from pnl
                    where first_buy_ts >= {a} and first_buy_ts < {b} and n_swaps > 0 and not is_dev""")
    anchors = con.execute(f"""select wallet, count(*) tokens, median(entry_rank) med_rank,
                              count(*) filter (where entry_rank >= 2 and sol_spent >= {MIN_SPENT} and ak is not null) events
                              from cw group by wallet having count(*) >= {min(T_GRID)}""").df()
    anchors = anchors[anchors["events"] >= EVENTS_MIN].sort_values("wallet").reset_index(drop=True)   # fixed order so the placebo draw is reproducible
    is_kol = anchors["wallet"].isin(ids)
    denied = set(con.execute("select wallet from deny").df()["wallet"])
    kols = anchors[is_kol].copy()
    kols["kid"] = kols["wallet"].map(ids)
    pool = anchors[~is_kol & ~anchors["wallet"].isin(denied)].reset_index(drop=True)
    pool["tbin"] = pd.qcut(pool["tokens"].rank(method="first"), 10, labels=False)
    pool["rbin"] = pd.qcut(pool["med_rank"].rank(method="first"), 5, labels=False)
    pool["ebin"] = pd.qcut(pool["events"].rank(method="first"), 10, labels=False)
    t_edges = [pool.loc[pool["tbin"] == i, "tokens"].max() for i in range(10)]
    r_edges = [pool.loc[pool["rbin"] == i, "med_rank"].max() for i in range(5)]
    e_edges = [pool.loc[pool["ebin"] == i, "events"].max() for i in range(10)]
    kols["tbin"] = np.minimum(np.searchsorted(t_edges, kols["tokens"], side="left"), 9)
    kols["rbin"] = np.minimum(np.searchsorted(r_edges, kols["med_rank"], side="left"), 4)
    kols["ebin"] = np.minimum(np.searchsorted(e_edges, kols["events"], side="left"), 9)
    log(f"{len(kols)} KOL anchors and {len(pool):,} placebo candidates eligible (tokens >= {min(T_GRID)}, events >= {EVENTS_MIN})")

    used: set[str] = set()
    rows = []   # (kol wallet, placebo wallet, strictness)
    for _, k in kols.iterrows():
        for level, keys in (("loose", ["tbin"]), ("events", ["tbin", "ebin", "rbin"])):
            m = np.ones(len(pool), bool)
            for key in keys:
                m &= (pool[key] == k[key]).to_numpy()
            cand = pool[m & ~pool["wallet"].isin(used)]
            pick = cand.sample(n=min(len(cand), args.placebos), random_state=int(rng.integers(1e9)))
            used.update(pick["wallet"])   # a placebo serves one KOL and one level
            rows += [(k["wallet"], w, level) for w in pick["wallet"]]
    plc = pd.DataFrame(rows, columns=["kol", "placebo", "level"])
    log(f"{plc['placebo'].nunique():,} placebo anchors chosen")

    all_anchors = pd.concat([pd.DataFrame({"wallet": kols["wallet"], "grp": "KOL"}),
                             pd.DataFrame({"wallet": plc["placebo"].unique(), "grp": "placebo"})])
    con.register("anch_df", all_anchors)
    con.execute("create table anch as select * from anch_df")
    con.execute(f"""create table ev as select c.wallet aw, c.mint, c.ak from cw c join anch using (wallet)
                    where c.entry_rank >= 2 and c.sol_spent >= {MIN_SPENT} and c.ak is not null""")
    con.execute("""create table pc as select p.mint, p.wallet, p.first_buy_key bk from pnl p
                   where p.first_buy_key is not null and not p.is_dev and p.mint in (select distinct mint from ev)
                     and p.wallet not in (select wallet from deny) and p.wallet not in (select wallet from kol)""")
    hist = con.execute("""select aw wallet, k, count(*) c from (
                            select e.aw, p.wallet, count(*) k from ev e join pc p on p.mint = e.mint and p.wallet <> e.aw and p.bk < e.ak group by 1, 2)
                          group by 1, 2""").df()
    for name, df_ in (("verify_sweep_hist", hist), ("verify_sweep_plc", plc)):   # intermediates for scripts/verify_sweep.py (git-ignored)
        con.register("tmp_df", df_)
        con.execute(f"copy tmp_df to '{(D / f'{name}.parquet').as_posix()}' (format parquet)")
        con.unregister("tmp_df")
    log(f"recurrence histogram built: {len(hist):,} rows over {con.execute('select count(*) from ev').fetchone()[0]:,} events")

    def recurrers(wallets: list[str], m: int) -> pd.Series:
        h = hist[hist["wallet"].isin(wallets) & (hist["k"] >= m)]
        return h.groupby("wallet")["c"].sum().reindex(wallets, fill_value=0)

    tokens_of = dict(zip(anchors["wallet"], anchors["tokens"]))
    # size diagnostics: recurrer counts grow with the number of events and with how crowded the anchor's tokens are, and matching is on tokens only
    ev_n = con.execute("select aw wallet, count(*) events from ev group by 1").df().set_index("wallet")["events"]
    crowd = con.execute("""select e.aw wallet, count(*) n_before from ev e join pc p on p.mint = e.mint and p.wallet <> e.aw and p.bk < e.ak group by 1""").df().set_index("wallet")["n_before"]
    crowd = (crowd / ev_n).reindex(ev_n.index, fill_value=0.0)   # mean number of earlier buyers per event
    lines = ["# Threshold sweep for RQ-b stage 1 (development window; EXPLORATORY)", "",
             "Generated by `scripts/threshold_sweep.py`. **Development window only; validation and the locked test were not touched.** Counts and pseudonymous "
             "statistics only. Design and statistic are in the script header (task W2-19, decision D25).", "",
             "R = number of recurrers of an anchor (candidate wallets before the anchor on at least m of its events). Ratio = log((R_KOL + 1) / (R_placebo + 1)) "
             "against the mean of the KOL's matched placebo anchors; a mean near 0 means no excess recurrence. CI = bootstrap over anchors, not corrected for the "
             "number of cells.", "",
             f"Anchor eligibility floor: {EVENTS_MIN}+ events and T+ tokens first bought in the window. Strictness: loose = matched on tokens decile; events = tokens decile x events decile x entry-rank quintile.", "",
             "| strictness | anchor tokens T | min events m | KOL anchors | median R KOL | median R placebo | mean log-ratio (95% CI) | share of anchors > 1 |",
             "|---|---|---|---|---|---|---|---|"]
    results = []
    for level in STRICTNESS:
        for T in T_GRID:
            kk = kols[kols["tokens"] >= T]["wallet"].tolist()
            for m in M_GRID:
                rk = recurrers(kk, m)
                ratios, rp_med, rk_used = [], [], []
                for w in kk:
                    ps = plc[(plc["kol"] == w) & (plc["level"] == level)]["placebo"].tolist()
                    ps = [p for p in ps if tokens_of[p] >= T]
                    if not ps:
                        continue
                    rp = recurrers(ps, m).mean()
                    ratios.append(np.log((rk[w] + 1) / (rp + 1)))
                    rp_med.append(rp)
                    rk_used.append(rk[w])
                if not ratios:
                    lines.append(f"| {level} | {T} | {m} | 0 | | | | |")
                    continue
                mean, lo, hi = boot_ci(np.array(ratios), args.boot, rng)
                share = float(np.mean(np.array(ratios) > 0))
                res = {"anchors": len(ratios), "median_R_kol": float(np.median(rk_used)), "median_R_placebo": float(np.median(rp_med)),
                       "mean_logratio": round(float(mean), 4), "ci_lo": round(float(lo), 4), "ci_hi": round(float(hi), 4), "share_gt1": round(share, 3)}
                record("threshold_sweep.py", WINDOW, "stage1_recurrence_vs_placebo", {"strictness": level, "T": T, "m": m, "events_min": EVENTS_MIN}, res)
                results.append({"strictness": level, "T": T, "m": m, **res})
                lines.append(f"| {level} | {T} | {m} | {len(ratios)} | {res['median_R_kol']:.0f} | {res['median_R_placebo']:.1f} | "
                             f"{mean:+.3f} ({lo:+.3f}, {hi:+.3f}) | {share:.0%} |")
        log(f"finished strictness '{level}'")
    # diagnostics at T = 20 (the spec's anchor rule): are KOL anchors simply bigger or in more crowded tokens than their placebos?
    lines += ["", "## Size diagnostics (T = 20, event-matched placebos)", "",
              "Placebos are matched on tokens, events and entry rank (D27); crowd (how many wallets were before the anchor) is not matched, so a recurrer excess could still be a crowd effect. "
              "Crowd = mean number of earlier buyers per event. The second table recomputes the sweep statistic on R divided by (events x crowd): recurrers per earlier-buyer slot.", "",
              "| quantity | KOL median | placebo median | mean log-ratio (95% CI) |", "|---|---|---|---|"]
    kk = kols[kols["tokens"] >= 20]["wallet"].tolist()
    pairs = []
    for w in kk:
        ps = [p for p in plc[(plc["kol"] == w) & (plc["level"] == "events")]["placebo"] if tokens_of[p] >= 20]
        if ps:
            pairs.append((w, ps))
    for name, ser in (("events", ev_n), ("crowd (earlier buyers per event)", crowd)):
        k_ = np.array([ser[w] for w, _ in pairs]); p_ = np.array([ser[ps].mean() for _, ps in pairs])
        lr = np.log((k_ + 1e-9) / (p_ + 1e-9)); mean, lo, hi = boot_ci(lr, args.boot, rng)
        res = {"anchors": len(pairs), "median_kol": float(np.median(k_)), "median_placebo": float(np.median(p_)), "mean_logratio": round(float(mean), 4),
               "ci_lo": round(float(lo), 4), "ci_hi": round(float(hi), 4)}
        record("threshold_sweep.py", WINDOW, f"diagnostic_{name.split()[0]}", {"T": 20, "strictness": "events"}, res)
        lines.append(f"| {name} | {res['median_kol']:.1f} | {res['median_placebo']:.1f} | {mean:+.3f} ({lo:+.3f}, {hi:+.3f}) |")
    lines += ["", "Recurrers per earlier-buyer slot, R(m) / (events x crowd):", "", "| min events m | KOL median | placebo median | mean log-ratio (95% CI) |", "|---|---|---|---|"]
    for m in M_GRID:
        rk = recurrers([w for w, _ in pairs], m)
        k_, p_ = [], []
        for w, ps in pairs:
            den = lambda x: max(ev_n[x] * crowd[x], 1e-9)
            k_.append(rk[w] / den(w)); p_.append(np.mean([recurrers([p], m)[p] / den(p) for p in ps]))
        k_, p_ = np.array(k_), np.array(p_)
        lr = np.log((k_ + 1e-3) / (p_ + 1e-3)); mean, lo, hi = boot_ci(lr, args.boot, rng)
        res = {"anchors": len(pairs), "median_kol": float(np.median(k_)), "median_placebo": float(np.median(p_)), "mean_logratio": round(float(mean), 4),
               "ci_lo": round(float(lo), 4), "ci_hi": round(float(hi), 4)}
        record("threshold_sweep.py", WINDOW, "diagnostic_recurrers_per_slot", {"T": 20, "strictness": "events", "m": m}, res)
        lines.append(f"| {m} | {res['median_kol']:.4f} | {res['median_placebo']:.4f} | {mean:+.3f} ({lo:+.3f}, {hi:+.3f}) |")
    n_log = explog.count()
    df = pd.DataFrame(results)
    clear = df[(df["ci_lo"] > 0) | (df["ci_hi"] < 0)]
    lines += ["", f"**Exploration log:** this run added {len(results)} tests; `results/exploration_log.csv` now holds {n_log} tests in total. That total, not the "
              "number of cells shown here, is the correction family for any exploratory finding from the development window.", "",
              f"**Cells whose interval excludes zero:** {len(clear)} of {len(df)}"
              + (" (" + "; ".join(f"{r.strictness} T={r.T} m={r.m}: {r.mean_logratio:+.2f}" for r in clear.itertuples()) + ")" if len(clear) else "")
              + f". With {len(df)} cells and no correction, about {0.05 * len(df):.0f} would be expected by chance alone, and neighbouring cells are strongly correlated.", "",
              "## How to read this", "",
              "- Read the curve, not a cell: a consistent sign across neighbouring m and T is a slope worth following up; one isolated cell is noise.",
              "- The sweep does not pick the thresholds for validation. They are chosen from it by the rule in `PREREGISTRATION.md` item 6, written down, and only then run on validation.",
              "- Placebo anchors are matched only on activity (and events and entry rank in 'events'); a gap versus placebo is not yet specific to KOLs rather than to any wallet that trades similar tokens at similar times.",
              "- Loose placebos (tokens only) show a size effect: KOL anchors have more events and R grows with events. Compare the 'events' rows, where placebos are matched on events.",
              "- Recurrers are not tested individually here and no base-rate null per candidate is applied; that is W2-03."]
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
