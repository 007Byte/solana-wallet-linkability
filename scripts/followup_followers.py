"""F-02 (branch explore/h1-followups): repeat FOLLOWERS, the mirror of H1. DEVELOPMENT WINDOW ONLY, EXPLORATORY.

Record: docs/followups/FOLLOWUP_REGISTER.md, F-02 (deciding cell, numeric outcome rules and guards are declared there).

Same anchors, events, eligibility, placebo sets, candidate exclusions, pool-fitted size-adjusted residual and bootstrap seeds as the frozen dev sweep
(scripts/threshold_sweep.py v2.1, reproduced through scripts/followup_group_recurrence.py helpers); only the direction changes:
  follower of anchor A on event (A, token) = an eligible candidate whose first buy is STRICTLY LATER than A's and inside the dev window (first_buy_ts < end);
  R_after(m) = wallets that follow A on at least m events; follower crowd = mean followers per event; residual fitted with the follower crowd.
Horizons: "all" (deciding: any time later inside the window) and "1h" (sensitivity: within 3,600 s after A's first buy).
Direction "before" through the same code is the reproduction gate (must equal the 18 frozen dev adj cells).

    python scripts/followup_followers.py [--gate-only] [--no-log] [--out FILE]
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import followup_group_recurrence as f01           # noqa: E402

from wallet_linking import config                 # noqa: E402
from wallet_linking.eval import explog, matching, splits   # noqa: E402
from wallet_linking.seeds import registry         # noqa: E402

WINDOW, T_MIN, MIN_SPENT, HORIZON_1H = "dev", 20, 1.0, 3600
E_GRID, M_GRID, ARMS_USED = f01.E_GRID, f01.M_GRID, f01.ARMS_USED
LIM25 = float(np.log(1.25))
LOG_PATH = f01.LOG_PATH
D = f01.D
T0 = time.time()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def hist(con, direction: str, horizon: str, end: int) -> pd.DataFrame:
    """(aw, k, c): number of candidate wallets that are on the given side of anchor aw on exactly k of its events."""
    cond = "p.bk < e.ak" if direction == "before" else f"p.bk > e.ak and p.ts < {end}" + (f" and p.ts <= e.ats + {HORIZON_1H}" if horizon == "1h" else "")
    return con.execute(f"""select aw, k, count(*) c from (
            select e.aw, p.wallet, count(*) k from ev e join pc p on p.mint = e.mint and p.wallet <> e.aw and {cond} group by 1, 2)
            group by 1, 2""").df()


def outcome(anchors: pd.DataFrame, h: pd.DataFrame) -> pd.DataFrame:
    out = anchors[["wallet", "events"]].copy()
    hh = {x: g for x, g in h.groupby("aw")}
    out["ycrowd"] = [float((hh[x]["k"] * hh[x]["c"]).sum()) / ev if x in hh else 0.0 for x, ev in zip(out["wallet"], out["events"])]
    out["logsize"] = np.nan
    for m in M_GRID:
        out[f"R{m}"] = [int(hh[x].loc[hh[x]["k"] >= m, "c"].sum()) if x in hh else 0 for x in out["wallet"]]
        out[f"multi{m}"] = np.nan
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--gate-only", action="store_true", help="direction 'before' only, no log, no report: the reproduction gate")
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "followup_results" / "followup_followers.md")
    args = ap.parse_args()
    args.no_log = args.no_log or args.gate_only
    pending: list = []
    record = lambda *a, **k: pending.append((a, k))   # noqa: E731
    ids = registry.load(config.REPO_ROOT / "private")
    a, b = splits.bounds(WINDOW)

    con = duckdb.connect()
    tmp = config.REPO_ROOT / "data" / "tmp" / "followup_f02"
    tmp.mkdir(parents=True, exist_ok=True)
    con.execute(f"set memory_limit='8GB'; set temp_directory='{tmp.as_posix()}'; set threads=4; set preserve_insertion_order=false")
    con.execute(f"create view pnl as select * from read_parquet('{(D / 'wallet_token_pnl_pre.parquet').as_posix()}')")
    con.execute(f"create table deny as select wallet from read_parquet('{(D / 'denylist_dev.parquet').as_posix()}')")
    con.register("kol_df", pd.DataFrame({"wallet": list(ids)}))
    con.execute("create table kol as select * from kol_df")
    # ---- identical to scripts/threshold_sweep.py v2.1, plus the first-buy timestamps needed for the window bound and the horizon ----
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
    h_before = hist(con, "before", "all", b)
    hb = {x: g for x, g in h_before.groupby("aw")}
    anchors["crowd"] = [float((hb[x]["k"] * hb[x]["c"]).sum()) / ev if x in hb else 0.0 for x, ev in zip(anchors["wallet"], anchors["events"])]
    n0 = len(anchors)
    anchors = anchors[anchors["crowd"] > 0].reset_index(drop=True)
    log(f"{int(anchors['is_kol'].sum())} seed anchors, {int((~anchors['is_kol']).sum()):,} pool anchors; dropped {n0 - len(anchors)} with no earlier buyer")
    plc = f01.placebos(anchors)
    f01.write_pq(pd.DataFrame([(e, arm, k, p) for (e, arm), d_ in plc.items() for k, ps in d_.items() for p in ps], columns=["e", "arm", "kol", "placebo"]),
                 D / "followup_f02_plc.parquet")

    variants = [("before", "before", "all"), ("after", "after", "all"), ("after_1h", "after", "1h")]
    if args.gate_only:
        variants = variants[:1]
    R, FITS, DROPPED, OCS = {}, {}, {}, {}
    for name, direction, horizon in variants:
        h = h_before if name == "before" else hist(con, direction, horizon, b)
        oc = outcome(anchors, h)
        OCS[name] = oc
        DROPPED[name] = (int(((oc["ycrowd"] <= 0) & anchors["is_kol"].to_numpy()).sum()), int(((oc["ycrowd"] <= 0) & ~anchors["is_kol"].to_numpy()).sum()))
        R[name], FITS[name] = f01.stats(anchors, oc, plc)
        f01.write_pq(h, D / f"followup_f02_hist_{name}.parquet")
        f01.write_pq(oc.merge(anchors[["wallet", "is_kol", "tokens", "med_rank", "crowd"]], on="wallet"), D / f"followup_f02_anchors_{name}.parquet")
        log(f"variant {name} done ({len(h):,} histogram rows)")

    def cell(name, e, arm, st, m):
        r = R[name][(e, arm, st, m)]
        seed = matching.cell_seed("sweep", e, arm, st, m)
        mean, lo, hi = matching.boot_ci(list(r.values()), args.boot, seed)
        return {"anchors": len(r), "mean_logratio": round(mean, 4), "ci_lo": round(lo, 4), "ci_hi": round(hi, 4),
                "share_gt0": round(float(np.mean(np.array(list(r.values())) > 0)), 3), "seed": seed}

    res = {}
    for name, *_ in variants:
        cells = [(e, arm, "adj", m) for e in E_GRID for arm in ARMS_USED for m in M_GRID] if name in ("before", "after") else [(15, arm, "adj", 5) for arm in ARMS_USED]
        if name == "after":
            cells += [(15, "events", st, 5) for st in ("slot", "raw")]
        for (e, arm, st, m) in cells:
            res[(name, e, arm, st, m)] = c = cell(name, e, arm, st, m)
            if name != "before":
                record("followup_followers.py", WINDOW, f"f02_{name}", {"e": e, "arm": arm, "stat": st, "m": m}, c)
        if name != "before":
            for e_, m_ in ([(e, m) for e in E_GRID for m in M_GRID] if name == "after" else [(15, 5)]):
                bt = FITS[name][(e_, m_)]
                record("followup_followers.py", WINDOW, f"f02_{name}_fit", {"e": e_, "m": m_}, {"a": round(float(bt[0]), 5), "b_events": round(float(bt[1]), 5), "b_crowd": round(float(bt[2]), 5)})

    # ---- reproduction gate ----
    logged = {}
    with open(explog.LOG_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["script"] == "threshold_sweep.py" and row["test"] == "stage1_recurrence_vs_placebo":
                p = json.loads(row["params"])
                if p.get("stat") == "adj" and p["arm"] in ARMS_USED:
                    logged[(p["e"], p["arm"], "adj", p["m"])] = json.loads(row["result"])
    gate_bad = [k for k, v in logged.items() if any(abs(res[("before",) + k][f] - v[f]) > 1e-9 for f in ("mean_logratio", "ci_lo", "ci_hi")) or res[("before",) + k]["seed"] != v["seed"]]
    gate_ok = len(logged) == 18 and not gate_bad
    if args.gate_only:
        print(f"GATE {'PASS' if gate_ok else 'FAIL'}: {len(logged)} cells, {len(gate_bad)} mismatches; primary {res[('before', 15, 'events', 'adj', 5)]}")
        return
    record("followup_followers.py", WINDOW, "f02_reproduction_gate", {"cells": len(logged)}, {"pass": gate_ok, "mismatches": len(gate_bad)})

    # ---- F - A per anchor, follower-crowd balance ----
    def paired(x, y, seed):
        ks = [k for k in x if k in y]
        mean, lo, hi = matching.boot_ci([x[k] - y[k] for k in ks], args.boot, seed)
        return {"anchors": len(ks), "mean_diff": round(mean, 4), "ci_lo": round(lo, 4), "ci_hi": round(hi, 4), "seed": seed}
    res["fa"] = paired(R["after"][(15, "events", "adj", 5)], R["before"][(15, "events", "adj", 5)], matching.cell_seed("f02_diff", 15, "events", "adj", 5))
    record("followup_followers.py", WINDOW, "f02_after_minus_before", {"e": 15, "arm": "events", "stat": "adj", "m": 5}, res["fa"])
    for name in ("after", "after_1h"):
        oc = OCS[name].set_index("wallet")
        vals = []
        for k, pl in plc[(15, "events")].items():
            pl = [p for p in pl if oc.loc[p, "ycrowd"] > 0]
            if oc.loc[k, "ycrowd"] > 0 and pl and anchors.set_index("wallet").loc[k, "events"] >= 15:
                vals.append(float(np.log(oc.loc[k, "ycrowd"]) - np.log(oc.loc[pl, "ycrowd"]).mean()))
        seed = matching.cell_seed("f02_balance", name)
        mean, lo, hi = matching.boot_ci(vals, args.boot, seed)
        res[("bal", name)] = {"anchors": len(vals), "mean_logratio": round(mean, 4), "ci_lo": round(lo, 4), "ci_hi": round(hi, 4), "seed": seed}
        record("followup_followers.py", WINDOW, f"f02_balance_follower_crowd_{name}", {"e": 15, "arm": "events"}, res[("bal", name)])

    Fc = res[("after", 15, "events", "adj", 5)]
    if not gate_ok:
        verdict = "NOT INTERPRETED: reproduction gate failed"
    elif Fc["ci_lo"] > 0:
        verdict = "follower excess"
    elif Fc["ci_hi"] < 0:
        verdict = "follower deficit"
    else:
        verdict = "no difference detected" + (" (interval inside +-log 1.25)" if (Fc["ci_lo"] > -LIM25 and Fc["ci_hi"] < LIM25) else "")
    record("followup_followers.py", WINDOW, "f02_classification", {"e": 15, "arm": "events", "m": 5}, {"verdict": verdict})

    def fmt(c):
        return f"{c['mean_logratio']:+.3f} ({c['ci_lo']:+.3f}, {c['ci_hi']:+.3f})"

    def fmtd(c):
        return f"{c['mean_diff']:+.3f} ({c['ci_lo']:+.3f}, {c['ci_hi']:+.3f})"
    n_log = explog.count(LOG_PATH) + (0 if args.no_log else len(pending))
    A = res[("before", 15, "events", "adj", 5)]
    L = ["# F-02 Repeat followers, the mirror of H1 (development window; EXPLORATORY)", "",
         "Generated by `scripts/followup_followers.py` on branch `explore/h1-followups`. Record: `docs/followups/FOLLOWUP_REGISTER.md` F-02 (deciding cell and numeric "
         "outcome rules committed before this ran). Development window only; followers are counted only inside the window (no validation rows). An excess of "
         "followers is not evidence about any person, not evidence of copy trading or coordination, and not H1. Counts and statistics only; no addresses.", "",
         "Statistic: the frozen size-adjusted residual with recurrers replaced by followers (wallets whose first buy is strictly after the anchor's on at least m "
         "of its events), pool fit redone with the follower crowd; placebos and bootstrap seeds identical to `scripts/threshold_sweep.py`. "
         f"Bootstrap {args.boot} resamples. Not corrected for the number of cells.", "",
         "## Reproduction gate (direction 'before' through the same code path)", "",
         f"- {len(logged)} logged `adj` cells compared; mismatches {len(gate_bad)}: **{'PASS' if gate_ok else 'FAIL'}**. Primary: {fmt(A)}.", "",
         "## Deciding cell (e = 15, m = 5, events arm, followers at any time later in the window)", "",
         f"- Followers F: {fmt(Fc)}; share of seed anchors above 0 {Fc['share_gt0']:.0%}; seed anchors {Fc['anchors']}.",
         f"- **Classification by the declared rules: {verdict}.**",
         f"- Predecessors A (frozen H1 dev cell): {fmt(A)}. Paired difference F - A: {fmtd(res['fa'])} (descriptive).",
         f"- Follower-crowd balance, seed minus matched placebos (log ratio): {fmt(res[('bal', 'after')])}; 1-hour horizon {fmt(res[('bal', 'after_1h')])}.",
         f"- Secondaries: per-slot {fmt(res[('after', 15, 'events', 'slot', 5)])}; raw count {fmt(res[('after', 15, 'events', 'raw', 5)])}.",
         f"- Pool fit (followers, e = 15, m = 5): a {FITS['after'][(15, 5)][0]:+.4f}, b_events {FITS['after'][(15, 5)][1]:.4f}, b_crowd {FITS['after'][(15, 5)][2]:.4f}; "
         f"predecessors: a {FITS['before'][(15, 5)][0]:+.4f}, b_events {FITS['before'][(15, 5)][1]:.4f}, b_crowd {FITS['before'][(15, 5)][2]:.4f}.",
         f"- Anchors with no follower (dropped; seed, pool): all {DROPPED['after']}, 1 hour {DROPPED['after_1h']}.", "",
         "## Sensitivity: 1-hour horizon (e = 15, m = 5)", "", "| arm | seed anchors | followers within 1 hour (95% CI) |", "|---|---|---|"]
    for arm in ARMS_USED:
        c = res[("after_1h", 15, arm, "adj", 5)]
        L.append(f"| {arm} | {c['anchors']} | {fmt(c)} |")
    L += ["", "## Declared grid (size-adjusted residual)", "", "| e | arm | m | predecessors (frozen) | followers |", "|---|---|---|---|---|"]
    for e in E_GRID:
        for arm in ARMS_USED:
            for m in M_GRID:
                L.append(f"| {e} | {arm} | {m} | {fmt(res[('before', e, arm, 'adj', m)])} | {fmt(res[('after', e, arm, 'adj', m)])} |")
    L += ["", f"**Follow-up log:** `followup_results/followup_log.csv` holds {n_log} tests in total (the multiplicity denominator; no significance claim).", "",
          "## How to read this", "",
          "- Only the deciding cell classifies; the rest are sensitivity checks. The F - A difference is descriptive.",
          "- Placebos are matched on the anchor's tokens, events, entry rank (and earlier crowd in the crowd arm), not on the follower crowd; the residual adjusts for it and the balance line shows the imbalance.",
          "- Later entry by the same wallets has many possible causes (public visibility of buys, trackers, shared tooling, token popularity); this test does not separate them and says nothing about any person."]
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    if not args.no_log:
        for a_, k_ in pending:
            explog.log_test(*a_, path=LOG_PATH, **k_)
    print("\n".join(L))


if __name__ == "__main__":
    main()
