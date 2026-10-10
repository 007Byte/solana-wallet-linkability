"""Independent check of scripts/followup_turnover.py (F-03, branch explore/h1-followups; pattern of scripts/verify_sweep.py). Development window only.

Recomputes, WITHOUT the producing script's SQL or eval/matching.py:
  (a) placebo sets equal the frozen sweep's (data/derived/verify_sweep_plc.parquet), events and crowd arms;
  (b) the burn-in date from the PnL table; for a random sample of seed and pool anchors: events after the burn-in, every earlier-buyer slot (candidate rules
      of the frozen sweep), and each earlier buyer's prior-token count from ALL of its first buys in the PnL table (keys strictly earlier), then slots,
      first-time and <= 2 prior-token counts, compared with the saved anchor table (burn and noburn);
  (c) the pool fits (normal equations), every logged turnover cell, the H1 secondary (R5 and crowd from the F-02 'before' table, itself checked by
      scripts/verify_followup_followers.py) and the classification, with an independent CRC32-seeded bootstrap, against followup_results/followup_log.csv;
  (d) --corrupt adds 1 to a sampled anchor's first-time count and sets an unsampled seed anchor's to 0; the script must then fail. Resolution limit:
      for unsampled anchors only errors that move a 4-decimal logged value are detectable (FX-04).
Not covered: the PnL table (scripts/verify_pnl.py), the deny-list, the design choices.

    python scripts/verify_followup_turnover.py [--sample 10] [--corrupt]
"""
import argparse
import csv
import json
import sys
import zlib
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from wallet_linking import config
from wallet_linking.eval import splits
from wallet_linking.seeds import registry

D = config.REPO_ROOT / "data" / "derived"
LOG = config.REPO_ROOT / "followup_results" / "followup_log.csv"
BOOT = 2000
FAILS: list[str] = []


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def read_pq(path) -> pd.DataFrame:
    return duckdb.sql(f"select * from read_parquet('{Path(path).as_posix()}')").df()


def seed_of(*parts) -> int:
    return zlib.crc32("|".join(str(p) for p in parts).encode()) % (2**32)


def boot(x, seed):
    x = np.asarray(x, float)
    means = np.random.default_rng(seed).choice(x, size=(BOOT, len(x)), replace=True).mean(axis=1)
    return x.mean(), np.quantile(means, 0.025), np.quantile(means, 0.975)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", type=int, default=10)
    ap.add_argument("--corrupt", action="store_true")
    args = ap.parse_args()
    reg = registry.load(config.REPO_ROOT / "private")   # seed anchors are printed as KOL_nnn, never as an address prefix (FX-05)
    ids = set(reg)
    deny = set(read_pq(D / "denylist_dev.parquet")["wallet"])
    a, b = splits.bounds("dev")

    plc = read_pq(D / "followup_f03_plc.parquet")
    ref = read_pq(D / "verify_sweep_plc.parquet")
    ref = ref[ref["arm"].isin(["events", "crowd"])]
    key = ["e", "arm", "kol", "placebo"]
    check(plc[key].sort_values(key).reset_index(drop=True).equals(ref[key].sort_values(key).reset_index(drop=True)), f"(a) placebo sets identical to the frozen sweep ({len(plc):,} rows)")

    tabs = {n: read_pq(D / f"followup_f03_anchors_{n}.parquet").set_index("wallet") for n in ("burn", "noburn")}
    con = duckdb.connect()
    con.execute(f"create view pnl as select * from read_parquet('{(D / 'wallet_token_pnl_pre.parquet').as_posix()}')")
    t0 = con.execute("select first_buy_ts from pnl where first_buy_key is not null order by first_buy_ts limit 1").fetchone()[0]
    burn = int(t0) + 7 * 86400

    # (b) event-by-event recount with prior-token counts
    t = tabs["noburn"].reset_index()
    rng = np.random.default_rng(20261010)
    sample = list(rng.choice(t.loc[t["is_kol"], "wallet"], size=min(args.sample, int(t["is_kol"].sum())), replace=False)) + \
        list(rng.choice(t.loc[~t["is_kol"], "wallet"], size=args.sample, replace=False))
    if args.corrupt:   # FX-04: +1 on a sampled anchor (must be caught exactly) and a zeroed count on an unsampled seed anchor (a broken join)
        tabs["burn"].loc[sample[0], "ft"] += 1
        k0 = [k for k in tabs["burn"].index[tabs["burn"]["is_kol"] & (tabs["burn"]["slots"] > 0)] if k not in sample][0]
        tabs["burn"].loc[k0, "ft"] = 0
    con.register("s_df", pd.DataFrame({"wallet": sample}))
    own = con.execute(f"""select wallet, mint, first_buy_key, first_buy_ts, entry_rank, sol_spent from pnl where wallet in (select wallet from s_df)
                          and first_buy_ts >= {a} and first_buy_ts < {b} and n_swaps > 0 and not is_dev""").df()
    evs = own[(own["entry_rank"] >= 2) & (own["sol_spent"] >= 1.0) & own["first_buy_key"].notna()]
    con.register("m_df", pd.DataFrame({"mint": evs["mint"].unique()}))
    buyers = con.execute("select mint, wallet, first_buy_key from pnl where mint in (select mint from m_df) and first_buy_key is not null and not is_dev").df()
    buyers = buyers[~buyers["wallet"].isin(deny) & ~buyers["wallet"].isin(ids)]
    by_mint = {m: g for m, g in buyers.groupby("mint")}
    slots_all = []
    for w in sample:
        for _, e in evs[evs["wallet"] == w].iterrows():
            c = by_mint.get(e["mint"], pd.DataFrame(columns=["mint", "wallet", "first_buy_key"]))
            c = c[(c["wallet"] != w) & (c["first_buy_key"] < e["first_buy_key"])]
            slots_all += [(w, e["first_buy_ts"], x, kk) for x, kk in zip(c["wallet"], c["first_buy_key"])]
    sl = pd.DataFrame(slots_all, columns=["aw", "ats", "wallet", "key"])
    con.register("w_df", pd.DataFrame({"wallet": sl["wallet"].unique()}))
    hist = con.execute("select wallet, first_buy_key from pnl where first_buy_key is not null and wallet in (select wallet from w_df)").df()
    keys = {w_: np.sort(g["first_buy_key"].to_numpy()) for w_, g in hist.groupby("wallet")}
    sl["prior"] = [int(np.searchsorted(keys[x], kk, side="left")) for x, kk in zip(sl["wallet"], sl["key"])]
    print(f"     (b) {len(sl):,} earlier-buyer slots of {len(sample)} sampled anchors; burn-in day {burn / 86400:.2f}")
    for w in sample:
        ev = evs[evs["wallet"] == w]
        for nm, mask_ev, mask_sl in (("burn", ev["first_buy_ts"] >= burn, sl["ats"] >= burn), ("noburn", ev["first_buy_ts"] >= 0, sl["ats"] >= 0)):
            s = sl[(sl["aw"] == w) & mask_sl]
            row = tabs[nm].loc[w]
            exp = (int(mask_ev.sum()), len(s), int((s["prior"] == 0).sum()), int((s["prior"] <= 2).sum()))
            got = tuple(0 if pd.isna(row[c]) else int(row[c]) for c in ("nev", "slots", "ft", "nn"))
            check(exp == got, f"(b) {reg.get(w, w[:8])} {nm}: events {exp[0]}, slots {exp[1]}, first-time {exp[2]}, <= 2 prior {exp[3]}")

    # (c) fits, cells, secondary, classification
    logged = {}
    with open(LOG, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["script"] == "followup_turnover.py":
                logged[(r["test"], tuple(sorted(json.loads(r["params"]).items())))] = json.loads(r["result"])

    def lg(test, **p):
        return logged.get((test, tuple(sorted(p.items()))))

    plcd = {(e, arm): g.groupby("kol")["placebo"].apply(list).to_dict() for (e, arm), g in plc.groupby(["e", "arm"])}
    order = {(e, arm): list(dict.fromkeys(g["kol"])) for (e, arm), g in plc.groupby(["e", "arm"], sort=False)}

    def cmp(tt, e, arm):
        out = {}
        for k in order[(e, arm)]:
            pl = [p for p in plcd[(e, arm)].get(k, []) if p in tt.index]
            if k in tt.index and pl:
                out[k] = tt.loc[k, "v"] - tt.loc[pl, "v"].mean()
        return out

    def resid(tt, ycol, xcols, e):
        sub = tt[tt["events"] >= e].copy()
        pool = sub[~sub["is_kol"]]
        X = np.column_stack([np.ones(len(pool))] + [pool[c].to_numpy(float) for c in xcols])
        beta = np.linalg.solve(X.T @ X, X.T @ pool[ycol].to_numpy(float))
        Xa = np.column_stack([np.ones(len(sub))] + [sub[c].to_numpy(float) for c in xcols])
        sub["v"] = sub[ycol].to_numpy(float) - Xa @ beta
        return beta, sub

    def same(vals, seed, L, field="mean_diff"):
        mean, lo, hi = boot(list(vals.values()), seed)
        return L is not None and len(vals) == L["anchors"] and all(abs(round(x, 4) - L[n]) < 2e-4 for x, n in ((mean, field), (lo, "ci_lo"), (hi, "ci_hi"))), (mean, lo, hi)

    prep = {}
    for nm, tt in tabs.items():
        tt = tt[(tt["nev"] > 0) & (tt["slots"] > 0)].copy()
        tt["share_ft"], tt["share_nn"] = tt["ft"] / tt["slots"], tt["nn"] / tt["slots"]
        tt["lev"], tt["lcrowd"] = np.log(tt["nev"]), np.log(tt["slots"] / tt["nev"])
        prep[nm] = tt
    T = None
    for bname, e, arm, dfn, form in [("burn", 15, "events", "first_time", "adj"), ("burn", 15, "events", "first_time", "raw"), ("burn", 15, "events", "le2", "adj"),
                                     ("noburn", 15, "events", "first_time", "adj"), ("burn", 15, "crowd", "first_time", "adj"),
                                     ("burn", 10, "events", "first_time", "adj"), ("burn", 20, "events", "first_time", "adj")]:
        col = "share_ft" if dfn == "first_time" else "share_nn"
        if form == "adj":
            beta, tt = resid(prep[bname], col, ["lev", "lcrowd", "day_mean"], e)
            Lf = lg("f03_fit", burn=bname, e=e, definition=dfn)
            check(Lf is not None and all(abs(round(float(x), 6) - Lf[n]) < 2e-6 for x, n in zip(beta, ["a", "b_lev", "b_lcrowd", "b_day"])), f"(c) fit {bname} e={e} {dfn}")
        else:
            tt = prep[bname].assign(v=prep[bname][col])
        seed = seed_of("f03", e, arm, dfn, form) if bname == "burn" else seed_of("f03", bname, e, arm, dfn, form)
        ok, (mean, lo, hi) = same(cmp(tt, e, arm), seed, lg("f03_turnover", burn=bname, e=e, arm=arm, definition=dfn, form=form))
        check(ok, f"(c) turnover {bname} e={e} {arm} {dfn} {form}: {mean:+.4f} ({lo:+.4f}, {hi:+.4f})")
        if (bname, e, arm, dfn, form) == ("burn", 15, "events", "first_time", "adj"):
            T = (mean, lo, hi)

    b4 = read_pq(D / "followup_f02_anchors_before.parquet").set_index("wallet")
    h1 = b4[["is_kol", "events", "crowd", "R5"]].join(prep["burn"][["share_ft", "day_mean"]], how="inner")
    h1["y"], h1["lev_all"], h1["lcrowd_all"] = np.log(h1["R5"] + 0.5), np.log(h1["events"]), np.log(h1["crowd"])
    _, tp = resid(h1, "y", ["lev_all", "lcrowd_all"], 15)
    _, tt = resid(h1, "y", ["lev_all", "lcrowd_all", "share_ft", "day_mean"], 15)
    vp, vt = cmp(tp, 15, "events"), cmp(tt, 15, "events")
    for nm, vals, seed, p in (("h1_plain_sub", vp, seed_of("f03_h1_plain", 15, "events", 5), {"definition": "-"}),
                              ("h1_turnover_cov", vt, seed_of("f03_h1_turn", 15, "events", 5), {"definition": "first_time"}),
                              ("h1_turnover_minus_plain", {k: vt[k] - vp[k] for k in vt if k in vp}, seed_of("f03_h1", 15, "events", 5), {"definition": "first_time"})):
        ok, (mean, lo, hi) = same(vals, seed, lg(f"f03_{nm}", burn="burn", e=15, arm="events", form="adj", m=5, **p))
        check(ok, f"(c) {nm}: {mean:+.4f} ({lo:+.4f}, {hi:+.4f})")
    verdict = ("higher turnover" if T[1] > 0 else "lower turnover" if T[2] < 0 else
               "no difference detected" + (" (within 2 points)" if (T[1] > -0.02 and T[2] < 0.02) else ""))
    Lc = lg("f03_classification", e=15, arm="events")
    check(Lc is not None and Lc["verdict"] == verdict, f"(c) classification recomputed: {verdict}")
    Lg = lg("f03_reproduction_gate", e=15, arm="events", m=5)
    check(Lg is not None and Lg["pass"], "(c) reproduction gate logged as passed")
    print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
