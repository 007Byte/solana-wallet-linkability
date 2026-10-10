"""Independent check of scripts/followup_followers.py (F-02, branch explore/h1-followups; pattern of scripts/verify_sweep.py). Development window only.

Recomputes, WITHOUT the producing script's SQL or eval/matching.py:
  (a) the placebo sets equal the frozen sweep's (data/derived/verify_sweep_plc.parquet), events and crowd arms;
  (b) for a random sample of seed and pool anchors: events, then predecessors and followers event by event from the PnL table in pandas (candidate =
      another wallet, not a token creator, not deny-listed, not a seed wallet; strictly earlier / strictly later first-buy key; followers only with
      first_buy_ts before the dev window's end; the 1-hour horizon), compared with the saved R(m) and crowd of the before, after and after_1h variants;
  (c) for ALL anchors: R(m) and crowd from the saved histograms;
  (d) pool fits (normal equations), every logged cell (independent CRC32-seeded bootstrap), the paired F - A difference, the follower-crowd balance and
      the classification, against followup_results/followup_log.csv;
  (e) --corrupt adds 1 to one seed anchor's saved R5 (after) and removes one histogram row (after_1h); the script must then fail.
Not covered: the PnL table (scripts/verify_pnl.py), the deny-list (scripts/verify_denylist.py), the design choices.

    python scripts/verify_followup_followers.py [--sample 10] [--corrupt]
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
BOOT, M_GRID, E_GRID, H1 = 2000, [4, 5, 6], [10, 15, 20], 3600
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

    plc = read_pq(D / "followup_f02_plc.parquet")
    ref = read_pq(D / "verify_sweep_plc.parquet")
    ref = ref[ref["arm"].isin(["events", "crowd"])]
    key = ["e", "arm", "kol", "placebo"]
    check(plc[key].sort_values(key).reset_index(drop=True).equals(ref[key].sort_values(key).reset_index(drop=True)), f"(a) placebo sets identical to the frozen sweep ({len(plc):,} rows)")

    tabs = {}
    for v in ("before", "after", "after_1h"):
        an = read_pq(D / f"followup_f02_anchors_{v}.parquet")
        h = read_pq(D / f"followup_f02_hist_{v}.parquet")
        if args.corrupt and v == "after":
            an.loc[an.index[an["is_kol"]][0], "R5"] += 1
        if args.corrupt and v == "after_1h":
            h = h.iloc[1:]
        hk = {x: g for x, g in h.groupby("aw")}
        ok = True
        for _, r in an.iterrows():
            g = hk.get(r["wallet"])
            ok &= abs((0.0 if g is None else float((g["k"] * g["c"]).sum()) / r["events"]) - r["ycrowd"]) < 1e-9
            for m in M_GRID:
                ok &= (0 if g is None else int(g.loc[g["k"] >= m, "c"].sum())) == r[f"R{m}"]
        check(ok, f"(c) {v}: R(m) and crowd follow from the saved histogram for all {len(an):,} anchors")
        tabs[v] = an.set_index("wallet")
    check(np.allclose(tabs["before"]["ycrowd"], tabs["before"]["crowd"]), "(c) before: crowd equals the frozen earlier-buyer crowd")

    # (b) event-by-event recount
    an0 = tabs["before"].reset_index()
    rng = np.random.default_rng(20261010)
    sample = list(rng.choice(an0.loc[an0["is_kol"], "wallet"], size=min(args.sample, int(an0["is_kol"].sum())), replace=False)) + \
        list(rng.choice(an0.loc[~an0["is_kol"], "wallet"], size=args.sample, replace=False))
    con = duckdb.connect()
    con.execute(f"create view pnl as select * from read_parquet('{(D / 'wallet_token_pnl_pre.parquet').as_posix()}')")
    con.register("s_df", pd.DataFrame({"wallet": sample}))
    own = con.execute(f"""select wallet, mint, first_buy_key, first_buy_ts, entry_rank, sol_spent from pnl where wallet in (select wallet from s_df)
                          and first_buy_ts >= {a} and first_buy_ts < {b} and n_swaps > 0 and not is_dev""").df()
    evs = own[(own["entry_rank"] >= 2) & (own["sol_spent"] >= 1.0) & own["first_buy_key"].notna()]
    con.register("m_df", pd.DataFrame({"mint": evs["mint"].unique()}))
    buyers = con.execute("select mint, wallet, first_buy_key, first_buy_ts from pnl where mint in (select mint from m_df) and first_buy_key is not null and not is_dev").df()
    buyers = buyers[~buyers["wallet"].isin(deny) & ~buyers["wallet"].isin(ids)]
    by_mint = {m: g for m, g in buyers.groupby("mint")}
    n_after_window = 0
    for w in sample:
        ev = evs[evs["wallet"] == w]
        check(len(ev) == tabs["before"].loc[w, "events"], f"(b) {reg.get(w, w[:8])}: {len(ev)} events")
        for v in ("before", "after", "after_1h"):
            k: dict = {}
            slots = 0
            for _, e in ev.iterrows():
                c = by_mint.get(e["mint"], pd.DataFrame(columns=["wallet", "first_buy_key", "first_buy_ts"]))
                c = c[c["wallet"] != w]
                if v == "before":
                    c = c[c["first_buy_key"] < e["first_buy_key"]]
                else:
                    later = c[c["first_buy_key"] > e["first_buy_key"]]
                    n_after_window += int((later["first_buy_ts"] >= b).sum())
                    c = later[later["first_buy_ts"] < b]
                    if v == "after_1h":
                        c = c[c["first_buy_ts"] <= e["first_buy_ts"] + H1]
                slots += len(c)
                for x in c["wallet"]:
                    k[x] = k.get(x, 0) + 1
            row = tabs[v].loc[w]
            ok = abs(slots / len(ev) - row["ycrowd"]) < 1e-9 and all(sum(x >= m for x in k.values()) == row[f"R{m}"] for m in M_GRID)
            check(ok, f"(b) {reg.get(w, w[:8])} {v}: crowd {slots / len(ev):.2f}, R5 {sum(x >= 5 for x in k.values())} recomputed event by event")
    print(f"     (b) later first buys outside the dev window seen and excluded for the sampled events: {n_after_window:,}")

    # (d) fits, cells, differences, balance, classification
    logged = {}
    with open(LOG, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["script"] == "followup_followers.py":
                logged[(r["test"], tuple(sorted(json.loads(r["params"]).items())))] = json.loads(r["result"])

    def lg(test, **p):
        return logged.get((test, tuple(sorted(p.items()))))

    plcd = {(e, arm): g.groupby("kol")["placebo"].apply(list).to_dict() for (e, arm), g in plc.groupby(["e", "arm"])}
    order = {(e, arm): list(dict.fromkeys(g["kol"])) for (e, arm), g in plc.groupby(["e", "arm"], sort=False)}
    per = {}
    n_cells = 0
    for v, t in tabs.items():
        for e in E_GRID:
            sub = t[(t["events"] >= e) & (t["ycrowd"] > 0)].copy()
            pool = sub[~sub["is_kol"]]
            for m in M_GRID:
                X = np.column_stack([np.ones(len(pool)), np.log(pool["events"]), np.log(pool["ycrowd"])])
                y = np.log(pool[f"R{m}"] + 0.5).to_numpy()
                beta = np.linalg.solve(X.T @ X, X.T @ y)
                L = lg(f"f02_{v}_fit", e=e, m=m)
                if L is not None:
                    check(all(abs(round(float(x), 5) - L[n]) < 2e-5 for x, n in zip(beta, ("a", "b_events", "b_crowd"))), f"(d) {v} fit e={e} m={m}")
                sub[f"adj{m}"] = np.log(sub[f"R{m}"] + 0.5) - (beta[0] + beta[1] * np.log(sub["events"]) + beta[2] * np.log(sub["ycrowd"]))
                sub[f"slot{m}"] = np.log((sub[f"R{m}"] + 0.5) / (sub["events"] * sub["ycrowd"]))
                sub[f"raw{m}"] = np.log(sub[f"R{m}"] + 1.0)
            for arm in ("events", "crowd"):
                for st in ("adj", "slot", "raw"):
                    for m in M_GRID:
                        col = f"{st}{m}"
                        vals = {}
                        for kk in order[(e, arm)]:
                            pl = [p for p in plcd[(e, arm)].get(kk, []) if p in sub.index]
                            if kk in sub.index and pl:
                                vals[kk] = sub.loc[kk, col] - sub.loc[pl, col].mean()
                        per[(v, e, arm, st, m)] = vals
                        L = lg(f"f02_{v}", e=e, arm=arm, stat=st, m=m)
                        if L is not None:
                            mean, lo, hi = boot(list(vals.values()), seed_of("sweep", e, arm, st, m))
                            check(len(vals) == L["anchors"] and all(abs(round(x, 4) - L[n]) < 2e-4 for x, n in ((mean, "mean_logratio"), (lo, "ci_lo"), (hi, "ci_hi"))),
                                  f"(d) cell {v} e={e} {arm} {st} m={m}: {mean:+.4f} ({lo:+.4f}, {hi:+.4f})")
                            n_cells += 1
            if v != "before" and e == 15:
                vals = []
                for kk in order[(15, "events")]:
                    pl = [p for p in plcd[(15, "events")].get(kk, []) if p in sub.index]
                    if kk in sub.index and pl:
                        vals.append(np.log(sub.loc[kk, "ycrowd"]) - np.log(sub.loc[pl, "ycrowd"]).mean())
                mean, lo, hi = boot(vals, seed_of("f02_balance", v))
                Lb = lg(f"f02_balance_follower_crowd_{v}", e=15, arm="events")
                check(Lb is not None and len(vals) == Lb["anchors"] and all(abs(round(x, 4) - Lb[n]) < 2e-4 for x, n in ((mean, "mean_logratio"), (lo, "ci_lo"), (hi, "ci_hi"))),
                      f"(d) follower-crowd balance {v}: {mean:+.4f} ({lo:+.4f}, {hi:+.4f})")
    fv, av = per[("after", 15, "events", "adj", 5)], per[("before", 15, "events", "adj", 5)]
    mean, lo, hi = boot([fv[k_] - av[k_] for k_ in fv if k_ in av], seed_of("f02_diff", 15, "events", "adj", 5))
    Ld = lg("f02_after_minus_before", e=15, arm="events", stat="adj", m=5)
    check(Ld is not None and all(abs(round(x, 4) - Ld[n]) < 2e-4 for x, n in ((mean, "mean_diff"), (lo, "ci_lo"), (hi, "ci_hi"))), f"(d) F - A: {mean:+.4f} ({lo:+.4f}, {hi:+.4f})")
    F = boot(list(fv.values()), seed_of("sweep", 15, "events", "adj", 5))
    lim = float(np.log(1.25))
    verdict = ("follower excess" if F[1] > 0 else "follower deficit" if F[2] < 0 else
               "no difference detected" + (" (interval inside +-log 1.25)" if (F[1] > -lim and F[2] < lim) else ""))
    Lc = lg("f02_classification", e=15, arm="events", m=5)
    check(Lc is not None and Lc["verdict"] == verdict, f"(d) classification recomputed: {verdict}")
    Lg = lg("f02_reproduction_gate", cells=18)
    check(Lg is not None and Lg["pass"], "(d) reproduction gate logged as passed")
    check(n_cells > 0, f"(d) {n_cells} logged cells recomputed")
    print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
