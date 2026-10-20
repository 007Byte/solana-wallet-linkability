"""F-03 (branch explore/h1-followups): crowd turnover among earlier buyers. DEVELOPMENT WINDOW ONLY, EXPLORATORY.

Record: docs/followups/FOLLOWUP_REGISTER.md, F-03 (definitions, deciding statistic, numeric outcome rules declared there).

Anchors, events, candidates (earlier buyers) and placebo sets are those of the frozen dev sweep (scripts/threshold_sweep.py v2.1, via the F-01/F-02 helpers).
For every earlier-buyer slot (event of anchor A, candidate w first-buying the token strictly before A), prior tokens = number of other tokens w first-bought
strictly before (first-buy key; ties not before) in the whole pre-migration PnL table. First-time = prior 0 (deciding); point-in-time one-off stand-in = prior <= 2.
Burn-in: only events whose anchor first buy is >= 7 days after the earliest first buy in the PnL table. Anchor share = matching slots / all slots.
Deciding statistic: pool-fitted residual of the first-time share on log events, log crowd and mean event day (all after burn-in), seed minus matched placebos,
e = 15, events arm. Secondary: the H1 residual refit with the share and the day as extra covariates. Gate: the plain H1 residual through this code.

    python scripts/followup_turnover.py [--gate-only] [--no-log] [--out FILE]
"""
import argparse
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import followup_followers as f02                  # noqa: E402
import followup_group_recurrence as f01           # noqa: E402

from wallet_linking import config                 # noqa: E402
from wallet_linking.eval import explog, matching, splits   # noqa: E402
from wallet_linking.seeds import registry         # noqa: E402

WINDOW, T_MIN, MIN_SPENT, BURN_DAYS, MARGIN = "dev", 20, 1.0, 7, 0.02
E_GRID = f01.E_GRID
LOG_PATH, D = f01.LOG_PATH, f01.D
T0 = time.time()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def compare(t: pd.DataFrame, col: str, plc: dict, e: int, arm: str) -> dict:
    """{seed anchor: value minus mean value of its placebos}, frozen placebo order; anchors or placebos missing from t (or NaN) are left out."""
    out = {}
    for k, pl in plc[(e, arm)].items():
        pl = [p for p in pl if p in t.index and not np.isnan(t.loc[p, col])]
        if k in t.index and pl and not np.isnan(t.loc[k, col]):
            out[k] = float(t.loc[k, col] - t.loc[pl, col].mean())
    return out


def ols_resid(t: pd.DataFrame, ycol: str, xcols: list[str], e: int):
    """Fit on pool anchors (non-seed, events >= e) of t; return (beta, residual series for all rows of t with events >= e)."""
    sub = t[t["events"] >= e]
    pool = sub[~sub["is_kol"]]
    X = np.column_stack([np.ones(len(pool))] + [pool[c].to_numpy(float) for c in xcols])
    beta = np.linalg.lstsq(X, pool[ycol].to_numpy(float), rcond=None)[0]
    Xa = np.column_stack([np.ones(len(sub))] + [sub[c].to_numpy(float) for c in xcols])
    return beta, pd.Series(sub[ycol].to_numpy(float) - Xa @ beta, index=sub.index)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--gate-only", action="store_true")
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "followup_results" / "followup_turnover.md")
    args = ap.parse_args()
    args.no_log = args.no_log or args.gate_only
    pending: list = []
    record = lambda *a, **k: pending.append((a, k))   # noqa: E731
    ids = registry.load(config.REPO_ROOT / "private")
    a, b = splits.bounds(WINDOW)

    con = duckdb.connect()
    tmp = config.REPO_ROOT / "data" / "tmp" / "followup_f03"
    tmp.mkdir(parents=True, exist_ok=True)
    con.execute(f"set memory_limit='8GB'; set temp_directory='{tmp.as_posix()}'; set threads=4; set preserve_insertion_order=false")
    con.execute(f"create view pnl as select * from read_parquet('{(D / 'wallet_token_pnl_pre.parquet').as_posix()}')")
    con.execute(f"create table deny as select wallet from read_parquet('{(D / 'denylist_dev.parquet').as_posix()}')")
    con.register("kol_df", pd.DataFrame({"wallet": list(ids)}))
    con.execute("create table kol as select * from kol_df")
    # ---- identical to scripts/threshold_sweep.py v2.1 (as in followup_followers.py) ----
    con.execute(f"""create table cw as select wallet, mint, first_buy_key ak, first_buy_ts ats, entry_rank, sol_spent from pnl
                    where first_buy_ts >= {a} and first_buy_ts < {b} and n_swaps > 0 and not is_dev""")
    anchors = con.execute(f"""select wallet, count(*) tokens, median(entry_rank) med_rank,
                              count(*) filter (where entry_rank >= 2 and sol_spent >= {MIN_SPENT} and ak is not null) events
                              from cw group by wallet having count(*) >= {T_MIN}""").df()
    anchors = anchors[anchors["events"] >= min(E_GRID)].sort_values("wallet").reset_index(drop=True)
    anchors["is_kol"] = anchors["wallet"].isin(ids)
    denied = set(con.execute("select wallet from deny").df()["wallet"])
    anchors = anchors[anchors["is_kol"] | ~anchors["wallet"].isin(denied)].reset_index(drop=True)
    con.register("anch_df", anchors[["wallet"]])
    con.execute("""create table ev as select c.wallet aw, c.mint, c.ak, c.ats from cw c join anch_df using (wallet)
                   where c.entry_rank >= 2 and c.sol_spent >= 1 and c.ak is not null""")
    con.execute("""create table pc as select p.mint, p.wallet, p.first_buy_key bk, p.first_buy_ts ts from pnl p
                   where p.first_buy_key is not null and not p.is_dev and p.mint in (select distinct mint from ev)
                     and p.wallet not in (select wallet from deny) and p.wallet not in (select wallet from kol)""")
    h_before = f02.hist(con, "before", "all", b)
    hb = {x: g for x, g in h_before.groupby("aw")}
    anchors["crowd"] = [float((hb[x]["k"] * hb[x]["c"]).sum()) / ev if x in hb else 0.0 for x, ev in zip(anchors["wallet"], anchors["events"])]
    n0 = len(anchors)
    anchors = anchors[anchors["crowd"] > 0].reset_index(drop=True)
    log(f"{int(anchors['is_kol'].sum())} seed anchors, {int((~anchors['is_kol']).sum()):,} pool anchors; dropped {n0 - len(anchors)} with no earlier buyer")
    plc = f01.placebos(anchors)
    f01.write_pq(pd.DataFrame([(e, arm, k, p) for (e, arm), d_ in plc.items() for k, ps in d_.items() for p in ps], columns=["e", "arm", "kol", "placebo"]),
                 D / "followup_f03_plc.parquet")

    # ---- gate: the plain H1 residual through this code path ----
    oc = f02.outcome(anchors, h_before)
    Rh, Fh = f01.stats(anchors, oc, plc)
    g = Rh[(15, "events", "adj", 5)]
    gm, glo, ghi = matching.boot_ci(list(g.values()), args.boot, matching.cell_seed("sweep", 15, "events", "adj", 5))
    gate_ok = (round(gm, 4), round(glo, 4), round(ghi, 4)) == (-0.1807, -0.2505, -0.1128) and len(g) == 70
    log(f"gate: plain H1 {gm:+.4f} ({glo:+.4f}, {ghi:+.4f}), {len(g)} seed anchors: {'PASS' if gate_ok else 'FAIL'}")
    if args.gate_only:
        return
    record("followup_turnover.py", WINDOW, "f03_reproduction_gate", {"e": 15, "arm": "events", "m": 5}, {"pass": gate_ok, "mean_logratio": round(gm, 4), "ci_lo": round(glo, 4), "ci_hi": round(ghi, 4)})

    # ---- prior tokens of every candidate at each of its first buys (point-in-time: strictly earlier first-buy keys) ----
    t0 = con.execute("select min(first_buy_ts) from pnl where first_buy_key is not null").fetchone()[0]
    burn = int(t0) + BURN_DAYS * 86400
    con.execute("""create table prior_tok as select wallet, mint, rank() over (partition by wallet order by first_buy_key) - 1 n_prior
                   from pnl where first_buy_key is not null and wallet in (select distinct wallet from pc)""")
    log("prior-token table built")
    agg = {}
    for bname, cond in (("burn", f"e.ats >= {burn}"), ("noburn", "true")):
        s = con.execute(f"""select e.aw wallet, count(*) slots, sum(case when r.n_prior = 0 then 1 else 0 end) ft, sum(case when r.n_prior <= 2 then 1 else 0 end) nn
                            from ev e join pc p on p.mint = e.mint and p.wallet <> e.aw and p.bk < e.ak join prior_tok r on r.wallet = p.wallet and r.mint = p.mint
                            where {cond} group by 1""").df()
        evn = con.execute(f"select aw wallet, count(*) nev, avg(ats) / 86400.0 as day_mean from ev e where {cond} group by 1").df()
        t = anchors[["wallet", "is_kol", "events"]].merge(evn, on="wallet", how="left").merge(s, on="wallet", how="left")
        f01.write_pq(t, D / f"followup_f03_anchors_{bname}.parquet")
        t = t[(t["nev"] > 0) & (t["slots"] > 0)].copy()
        t["share_ft"], t["share_nn"] = t["ft"] / t["slots"], t["nn"] / t["slots"]
        t["lev"], t["lcrowd"] = np.log(t["nev"]), np.log(t["slots"] / t["nev"])
        agg[bname] = t.set_index("wallet")
    n_drop = (int((anchors["is_kol"] & ~anchors["wallet"].isin(agg["burn"].index)).sum()), int((~anchors["is_kol"] & ~anchors["wallet"].isin(agg["burn"].index)).sum()))
    log(f"burn-in from day {burn}: dropped (seed, pool) {n_drop}")

    res, fits = {}, {}

    def put(name, vals, seed, extra=None):
        mean, lo, hi = matching.boot_ci(list(vals.values()), args.boot, seed)
        r = {"anchors": len(vals), "mean_diff": round(mean, 4), "ci_lo": round(lo, 4), "ci_hi": round(hi, 4), "share_gt0": round(float(np.mean(np.array(list(vals.values())) > 0)), 3), "seed": seed}
        res[name] = r
        record("followup_turnover.py", WINDOW, f"f03_{name[0]}", dict(zip(("burn", "e", "arm", "definition", "form"), name[1:])) | (extra or {}), r)
        return r

    X3 = ["lev", "lcrowd", "day_mean"]
    for bname, e, arm, dfn, form in [("burn", 15, "events", "first_time", "adj"), ("burn", 15, "events", "first_time", "raw"), ("burn", 15, "events", "le2", "adj"),
                                     ("noburn", 15, "events", "first_time", "adj"), ("burn", 15, "crowd", "first_time", "adj"),
                                     ("burn", 10, "events", "first_time", "adj"), ("burn", 20, "events", "first_time", "adj")]:
        t = agg[bname].copy()
        col = "share_ft" if dfn == "first_time" else "share_nn"
        if form == "adj":
            beta, r_ = ols_resid(t, col, X3, e)
            fits[(bname, e, dfn)] = beta
            t = t.loc[r_.index]
            t["v"] = r_
            record("followup_turnover.py", WINDOW, "f03_fit", {"burn": bname, "e": e, "definition": dfn}, {n: round(float(x), 6) for n, x in zip(["a", "b_lev", "b_lcrowd", "b_day"], beta)} | {"n_pool": int((~t["is_kol"]).sum())})
        else:
            t["v"] = t[col]
        seed = matching.cell_seed("f03", e, arm, dfn, form) if bname == "burn" else matching.cell_seed("f03", bname, e, arm, dfn, form)
        put(("turnover", bname, e, arm, dfn, form), compare(t, "v", plc, e, arm), seed)

    # descriptive pool and seed means of the share (after burn-in, e = 15)
    t15 = agg["burn"][agg["burn"]["events"] >= 15]
    desc = {grp: (float(x["share_ft"].mean()), float(x["share_nn"].mean()), len(x)) for grp, x in (("seed", t15[t15["is_kol"]]), ("pool", t15[~t15["is_kol"]]))}

    # ---- secondary: H1 residual with turnover covariates, on the anchors surviving the burn-in ----
    h1 = anchors.set_index("wallet")[["is_kol", "events", "crowd"]].join(oc.set_index("wallet")[["R5"]])
    h1 = h1.join(agg["burn"][["share_ft", "day_mean"]], how="inner")
    h1["y"], h1["lev_all"], h1["lcrowd_all"] = np.log(h1["R5"] + 0.5), np.log(h1["events"]), np.log(h1["crowd"])
    b_plain, r_plain = ols_resid(h1, "y", ["lev_all", "lcrowd_all"], 15)
    b_turn, r_turn = ols_resid(h1, "y", ["lev_all", "lcrowd_all", "share_ft", "day_mean"], 15)
    tp, tt = h1.loc[r_plain.index].assign(v=r_plain), h1.loc[r_turn.index].assign(v=r_turn)
    vp, vt = compare(tp, "v", plc, 15, "events"), compare(tt, "v", plc, 15, "events")
    put(("h1_plain_sub", "burn", 15, "events", "-", "adj"), vp, matching.cell_seed("f03_h1_plain", 15, "events", 5), {"m": 5})
    put(("h1_turnover_cov", "burn", 15, "events", "first_time", "adj"), vt, matching.cell_seed("f03_h1_turn", 15, "events", 5), {"m": 5})
    put(("h1_turnover_minus_plain", "burn", 15, "events", "first_time", "adj"), {k: vt[k] - vp[k] for k in vt if k in vp}, matching.cell_seed("f03_h1", 15, "events", 5), {"m": 5})
    record("followup_turnover.py", WINDOW, "f03_h1_fit", {"e": 15, "m": 5}, {n: round(float(x), 6) for n, x in zip(["a", "b_lev", "b_lcrowd", "b_share_ft", "b_day"], b_turn)})

    T = res[("turnover", "burn", 15, "events", "first_time", "adj")]
    if not gate_ok:
        verdict = "NOT INTERPRETED: reproduction gate failed"
    elif T["ci_lo"] > 0:
        verdict = "higher turnover"
    elif T["ci_hi"] < 0:
        verdict = "lower turnover"
    else:
        verdict = "no difference detected" + (" (within 2 points)" if (T["ci_lo"] > -MARGIN and T["ci_hi"] < MARGIN) else "")
    record("followup_turnover.py", WINDOW, "f03_classification", {"e": 15, "arm": "events"}, {"verdict": verdict})

    def fmt(c):
        return f"{c['mean_diff']:+.4f} ({c['ci_lo']:+.4f}, {c['ci_hi']:+.4f})"
    n_log = explog.count(LOG_PATH) + (0 if args.no_log else len(pending))
    lab = {"adj": "time-adjusted residual", "raw": "raw share difference"}
    L = ["# F-03 Crowd turnover among earlier buyers (development window; EXPLORATORY)", "",
         "Generated by `scripts/followup_turnover.py` on branch `explore/h1-followups`. Record: `docs/followups/FOLLOWUP_REGISTER.md` F-03 (definitions, deciding "
         "statistic and numeric rules committed before this ran). Point-in-time: a slot's prior-token count uses only first buys strictly before the earlier "
         "buyer's own buy. Statistics over wallets' trading histories only; nothing about any person; no addresses.", "",
         f"Burn-in: events from {BURN_DAYS} days after the earliest first buy in the PnL table (Unix day {burn / 86400:.2f}); anchors dropped for no event or slot "
         f"after the burn-in (seed, pool): {n_drop}. Shares are slot-weighted (all earlier-buyer slots of an anchor's events). Bootstrap {args.boot}. Not corrected for the number of cells.", "",
         "## Reproduction gate", "", f"- Plain H1 residual through this code (e = 15, m = 5, events arm): {gm:+.4f} ({glo:+.4f}, {ghi:+.4f}), {len(g)} seed anchors: **{'PASS' if gate_ok else 'FAIL'}**.", "",
         "## Deciding statistic (e = 15, events arm, first-time share, time-adjusted residual, after burn-in)", "",
         f"- T (seed minus matched placebos, share units): {fmt(T)}; seed anchors {T['anchors']}; share above 0 {T['share_gt0']:.0%}.",
         f"- **Classification by the declared rules: {verdict}.** Margin 0.02.",
         f"- Descriptive means after burn-in (e = 15): first-time share seed {desc['seed'][0]:.3f}, pool {desc['pool'][0]:.3f}; <= 2 prior tokens seed {desc['seed'][1]:.3f}, pool {desc['pool'][1]:.3f} "
         f"({desc['seed'][2]} seed, {desc['pool'][2]:,} pool anchors).",
         f"- Pool fit (first-time share): a {fits[('burn', 15, 'first_time')][0]:+.4f}, log events {fits[('burn', 15, 'first_time')][1]:+.4f}, log crowd {fits[('burn', 15, 'first_time')][2]:+.4f}, "
         f"day {fits[('burn', 15, 'first_time')][3]:+.5f}.", "",
         "## Sensitivity checks (reported, never reclassify)", "", "| burn-in | e | arm | definition | form | seed anchors | seed minus placebos (95% CI) |", "|---|---|---|---|---|---|---|"]
    for k, c in res.items():
        if k[0] == "turnover":
            L.append(f"| {k[1]} | {k[2]} | {k[3]} | {k[4]} | {lab[k[5]]} | {c['anchors']} | {fmt(c)} |")
    L += ["", "## Secondary: does turnover account for the H1 deficit? (e = 15, m = 5, events arm, anchors after burn-in; does not classify)", "",
          f"- Plain H1 residual on these anchors: {fmt(res[('h1_plain_sub', 'burn', 15, 'events', '-', 'adj')])}.",
          f"- H1 residual with first-time share and mean event day as extra pool covariates: {fmt(res[('h1_turnover_cov', 'burn', 15, 'events', 'first_time', 'adj')])} "
          f"(coefficient of the share {b_turn[3]:+.3f}, of the day {b_turn[4]:+.4f}).",
          f"- Paired difference (with covariates minus plain): {fmt(res[('h1_turnover_minus_plain', 'burn', 15, 'events', 'first_time', 'adj')])}.", "",
          f"**Follow-up log:** `followup_results/followup_log.csv` holds {n_log} tests in total (the multiplicity denominator; no significance claim).", "",
          "## How to read this", "",
          "- Only the deciding statistic classifies. A literal one-off wallet (never buys again) needs future data and is not computed; '<= 2 prior tokens' is the point-in-time stand-in.",
          "- MELT has no data before its start, so 'first-time' means first in the data; the burn-in limits that artefact, and the day covariate absorbs the drift that remains.",
          "- Placebos are matched on tokens, events and entry rank, not on time or on the crowd's history."]
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    if not args.no_log:
        for a_, k_ in pending:
            explog.log_test(*a_, path=LOG_PATH, **k_)
    print("\n".join(L))


if __name__ == "__main__":
    main()
