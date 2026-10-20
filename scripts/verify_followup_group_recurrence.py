"""Independent check of scripts/followup_group_recurrence.py (F-01, branch explore/h1-followups; pattern of scripts/verify_sweep.py). Development window only.

Recomputes, WITHOUT the producing script's SQL, scipy components or eval/matching.py:
  (a) Groups: a plain union-find over the saved deny-filtered edge list (data/derived/followup_f01_edges.parquet) for the union of the three signals
      and for each signal alone; components above the cap (100) dissolved for the capped groupings. Every saved label table must describe the same
      partition (compared through the smallest wallet of each group), and no edge may have a deny-listed end.
  (b) For a random sample of anchors (seed and pool): events, earlier candidates (token creators, deny-listed accounts, seed wallets and the anchor itself
      excluded; strictly earlier first buy), group k(A, G), group R(m) and group crowd recomputed event by event from the PnL table in pandas, for the
      identity, main and own_excl variants.
  (c) For ALL anchors: R(m), group crowd and mean log group size recomputed from the saved histograms; then the pool fit (numpy normal equations), the
      residuals, every logged cell of followup_results/followup_log.csv (mean, 95% interval with an independently written CRC32-seeded bootstrap, share
      above 0), the paired differences, the group-size controls and the deciding classification.
  (d) The placebo sets equal the frozen sweep's (data/derived/verify_sweep_plc.parquet) for the events and crowd arms.
  (e) --corrupt perturbs one seed anchor's saved R5 and one edge; the script must then report failures (shows it can fail).
Not covered: the edge builders (scripts/verify_edges.py, lookahead audit), the PnL table (scripts/verify_pnl.py), the design choices.

    python scripts/verify_followup_group_recurrence.py [--sample 10] [--corrupt]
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
BOOT, CAP, M_GRID, E_GRID = 2000, 100, [4, 5, 6], [10, 15, 20]
FAILS: list[str] = []


def read_pq(path) -> pd.DataFrame:
    return duckdb.sql(f"select * from read_parquet('{Path(path).as_posix()}')").df()


def write_pq(df: pd.DataFrame, path) -> None:
    c = duckdb.connect()
    c.register("w_df", df)
    c.execute(f"copy w_df to '{Path(path).as_posix()}' (format parquet)")
    c.close()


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


def union_find(pairs) -> dict:
    parent: dict = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b in pairs:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    return {w: find(w) for w in parent}


def partition(comp: dict, cap):
    """wallet -> smallest wallet of its group, groups of size >= 2 only (and <= cap if cap)."""
    s = pd.Series(comp)
    size = s.map(s.value_counts())
    keep = (size >= 2) & ((size <= cap) if cap else True)
    s = s[keep]
    return s.groupby(s).transform(lambda g: min(g.index)).to_dict(), size[keep].to_dict()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", type=int, default=10)
    ap.add_argument("--corrupt", action="store_true")
    args = ap.parse_args()
    reg = registry.load(config.REPO_ROOT / "private")   # seed anchors are printed as KOL_nnn, never as an address prefix (FX-05)
    ids = set(reg)
    deny = set(read_pq(D / "denylist_dev.parquet")["wallet"])
    ed = read_pq(D / "followup_f01_edges.parquet")
    if args.corrupt:
        w0 = ed.loc[0, "a"]   # remove every edge of one wallet: one redundant edge alone may leave the partition unchanged
        ed = ed[(ed["a"] != w0) & (ed["b"] != w0)].reset_index(drop=True)
    check(not (ed["a"].isin(deny) | ed["b"].isin(deny)).any(), "(a) no edge has a deny-listed end")

    # (a) groups
    mine = {}
    for name, sigs, cap in (("main", ["funder", "bundle", "transfer"], CAP), ("nocap", ["funder", "bundle", "transfer"], None),
                            ("funder", ["funder"], CAP), ("bundle", ["bundle"], CAP), ("transfer", ["transfer"], CAP)):
        e_ = ed[ed["signal"].isin(sigs)]
        rep, size = partition(union_find(zip(e_["a"], e_["b"])), cap)
        mine[name] = (rep, size)
        lab = read_pq(D / f"followup_f01_labels_{name}.parquet")
        their = lab.groupby("gid")["wallet"].transform("min")
        theirs = dict(zip(lab["wallet"], their))
        same = theirs == rep and dict(zip(lab["wallet"], lab["size"])) == {k: int(v) for k, v in size.items()}
        check(same, f"(a) {name}: {len(rep):,} wallets in {len(set(rep.values())):,} groups, partition and sizes identical to the saved labels")

    # (d) placebo sets
    plc = read_pq(D / "followup_f01_plc.parquet")
    ref = read_pq(D / "verify_sweep_plc.parquet")
    ref = ref[ref["arm"].isin(["events", "crowd"])]
    key = ["e", "arm", "kol", "placebo"]
    check(plc[key].sort_values(key).reset_index(drop=True).equals(ref[key].sort_values(key).reset_index(drop=True)),
          f"(d) placebo sets identical to the frozen sweep ({len(plc):,} rows, events and crowd arms)")

    # (c) from saved histograms, for all anchors
    tabs = {}
    for v in ("identity", "main", "own_excl", "nocap", "addr_crowd", "funder", "bundle", "transfer", "drop_top10"):
        an = read_pq(D / f"followup_f01_anchors_{v}.parquet")
        h = read_pq(D / f"followup_f01_hist_{v}.parquet")
        if args.corrupt and v == "main":
            i = an.index[an["is_kol"]][0]
            an.loc[i, "R5"] += 1
        hk = {x: g for x, g in h.groupby("aw")}
        ok = True
        for _, r in an.iterrows():
            g = hk.get(r["wallet"])
            gc = 0.0 if g is None else float((g["k"] * g["c"]).sum()) / r["events"]
            ok &= abs(gc - r["gcrowd"]) < 1e-9
            for m in M_GRID:
                ok &= (0 if g is None else int(g.loc[g["k"] >= m, "c"].sum())) == r[f"R{m}"]
            ok &= abs(r["ycrowd"] - (r["crowd"] if v == "addr_crowd" else gc)) < 1e-9
        check(ok, f"(c) {v}: R(m), group crowd and the crowd used by the fit follow from the saved histogram for all {len(an):,} anchors")
        tabs[v] = an.set_index("wallet")
    check(np.allclose(tabs["identity"]["gcrowd"], tabs["identity"]["crowd"]), "(c) identity grouping: group crowd equals the address-level crowd")

    # (b) event-by-event recount for sampled anchors
    a, b = splits.bounds("dev")
    an0 = tabs["identity"].reset_index()
    rng = np.random.default_rng(20261010)
    sample = list(rng.choice(an0.loc[an0["is_kol"], "wallet"], size=min(args.sample, int(an0["is_kol"].sum())), replace=False)) + \
        list(rng.choice(an0.loc[~an0["is_kol"], "wallet"], size=args.sample, replace=False))
    con = duckdb.connect()
    con.execute(f"create view pnl as select * from read_parquet('{(D / 'wallet_token_pnl_pre.parquet').as_posix()}')")
    con.register("s_df", pd.DataFrame({"wallet": sample}))
    own = con.execute(f"""select wallet, mint, first_buy_key, entry_rank, sol_spent from pnl where wallet in (select wallet from s_df)
                          and first_buy_ts >= {a} and first_buy_ts < {b} and n_swaps > 0 and not is_dev""").df()
    evs = own[(own["entry_rank"] >= 2) & (own["sol_spent"] >= 1.0) & own["first_buy_key"].notna()]
    con.register("m_df", pd.DataFrame({"mint": evs["mint"].unique()}))
    buyers = con.execute("select mint, wallet, first_buy_key from pnl where mint in (select mint from m_df) and first_buy_key is not null and not is_dev").df()
    buyers = buyers[~buyers["wallet"].isin(deny) & ~buyers["wallet"].isin(ids)]
    by_mint = {m: g for m, g in buyers.groupby("mint")}
    rep = mine["main"][0]
    bad = 0
    for w in sample:
        ev = evs[evs["wallet"] == w]
        check(len(ev) == tabs["identity"].loc[w, "events"], f"(b) {reg.get(w, w[:8])}: {len(ev)} events")
        for v in ("identity", "main", "own_excl"):
            k: dict = {}
            slots = 0
            for _, e in ev.iterrows():
                c = by_mint.get(e["mint"], pd.DataFrame(columns=["wallet", "first_buy_key"]))
                c = c[(c["wallet"] != w) & (c["first_buy_key"] < e["first_buy_key"])]
                gs = set(c["wallet"]) if v == "identity" else {rep.get(x, x) for x in c["wallet"]}
                if v == "own_excl":
                    gs.discard(rep.get(w, w))
                slots += len(gs)
                for g in gs:
                    k[g] = k.get(g, 0) + 1
            row = tabs[v].loc[w]
            ok = abs(slots / len(ev) - row["gcrowd"]) < 1e-9 and all(sum(x >= m for x in k.values()) == row[f"R{m}"] for m in M_GRID)
            bad += not ok
            check(ok, f"(b) {reg.get(w, w[:8])} {v}: group crowd {slots / len(ev):.2f}, R5 {sum(x >= 5 for x in k.values())} recomputed event by event")

    # (c) fits, cells, differences, size control, classification against the follow-up log
    logged = {}
    with open(LOG, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["script"] == "followup_group_recurrence.py":
                p = json.loads(r["params"])
                logged[(r["test"], tuple(sorted(p.items())))] = json.loads(r["result"])

    def lg(test, **p):
        return logged.get((test, tuple(sorted(p.items()))))

    plcd = {(e, arm): g.groupby("kol")["placebo"].apply(list).to_dict() for (e, arm), g in plc.groupby(["e", "arm"])}
    order = {(e, arm): list(dict.fromkeys(g["kol"])) for (e, arm), g in plc.groupby(["e", "arm"], sort=False)}
    per = {}
    for v, t in tabs.items():
        for e in E_GRID:
            sub = t[(t["events"] >= e) & (t["ycrowd"] > 0)].copy()
            pool = sub[~sub["is_kol"]]
            for m in M_GRID:
                X = np.column_stack([np.ones(len(pool)), np.log(pool["events"]), np.log(pool["ycrowd"])])
                y = np.log(pool[f"R{m}"] + 0.5).to_numpy()
                beta = np.linalg.solve(X.T @ X, X.T @ y)
                L = lg(f"f01_{v}_fit", e=e, m=m)
                if L is not None:
                    check(all(abs(round(float(x), 5) - L[n]) < 2e-5 for x, n in zip(beta, ("a", "b_events", "b_crowd"))), f"(c) {v} fit e={e} m={m}")
                sub[f"adj{m}"] = np.log(sub[f"R{m}"] + 0.5) - (beta[0] + beta[1] * np.log(sub["events"]) + beta[2] * np.log(sub["ycrowd"]))
                sub[f"slot{m}"] = np.log((sub[f"R{m}"] + 0.5) / (sub["events"] * sub["ycrowd"]))
                sub[f"raw{m}"] = np.log(sub[f"R{m}"] + 1.0)
            for arm in ("events", "crowd"):
                for col in [f"{s}{m}" for s in ("adj", "slot", "raw", "multi") for m in M_GRID] + ["logsize"]:
                    vals = {}
                    for kk in order[(e, arm)]:
                        pl = [p for p in plcd[(e, arm)].get(kk, []) if p in sub.index and not np.isnan(sub.loc[p, col])]
                        if kk in sub.index and pl and not np.isnan(sub.loc[kk, col]):
                            vals[kk] = sub.loc[kk, col] - sub.loc[pl, col].mean()
                    per[(v, e, arm, col)] = vals
    n_cells = 0
    for (v, e, arm, col), vals in per.items():
        st, m = (col[:-1], int(col[-1])) if col != "logsize" else ("logsize", 0)
        L = lg(f"f01_{v}", e=e, arm=arm, stat=st, m=m)
        if L is not None:
            mean, lo, hi = boot(list(vals.values()), seed_of("sweep", e, arm, st, m))
            ok = len(vals) == L["anchors"] and all(abs(round(x, 4) - L[n]) < 2e-4 for x, n in ((mean, "mean_logratio"), (lo, "ci_lo"), (hi, "ci_hi")))
            check(ok, f"(c) cell {v} e={e} {arm} {st} m={m}: {mean:+.4f} ({lo:+.4f}, {hi:+.4f})")
            n_cells += 1
        Ld = lg(f"f01_{v}_minus_address", e=e, arm=arm, stat=st, m=m)
        if Ld is not None:
            ad = per[("identity", e, arm, col)]
            ks = [k_ for k_ in vals if k_ in ad]
            sd = seed_of("f01_diff", e, arm, st, m) if v == "main" else seed_of("f01_diff", v, e, arm, st, m)
            mean, lo, hi = boot([vals[k_] - ad[k_] for k_ in ks], sd)
            check(len(ks) == Ld["anchors"] and all(abs(round(x, 4) - Ld[n]) < 2e-4 for x, n in ((mean, "mean_diff"), (lo, "ci_lo"), (hi, "ci_hi"))),
                  f"(c) difference {v} e={e} {arm} m={m}: {mean:+.4f} ({lo:+.4f}, {hi:+.4f})")
            n_cells += 1
    for st, m, col in (("logsize", 0, "logsize"), ("multi", 5, "multi5")):
        Ls = lg(f"f01_size_control_{st}", e=15, arm="events", m=m, variant="main")
        vals = per[("main", 15, "events", col)]
        mean, lo, hi = boot(list(vals.values()), seed_of("f01_size", st, m))
        check(Ls is not None and all(abs(round(x, 4) - Ls[n]) < 2e-4 for x, n in ((mean, "mean_diff"), (lo, "ci_lo"), (hi, "ci_hi"))), f"(c) size control {st}: {mean:+.4f} ({lo:+.4f}, {hi:+.4f})")
        if st == "logsize":
            size_flag = not (lo <= 0 <= hi)
    G = boot(list(per[("main", 15, "events", "adj5")].values()), seed_of("sweep", 15, "events", "adj", 5))
    ad = per[("identity", 15, "events", "adj5")]
    gv = per[("main", 15, "events", "adj5")]
    Dd = boot([gv[k_] - ad[k_] for k_ in gv if k_ in ad], seed_of("f01_diff", 15, "events", "adj", 5))
    sm = float(np.log(1.10))
    verdict = ("flip" if G[1] > 0 else "shrink" if Dd[1] > 0 else "deeper" if Dd[2] < 0 else
               "unchanged within the margin" if (Dd[1] > -sm and Dd[2] < sm) else "no detectable change, not ruled out at 10%")
    Lc = lg("f01_classification", variant="main", e=15, arm="events", m=5)
    check(Lc is not None and Lc["verdict"] == verdict and Lc["size_flag"] == size_flag, f"(c) classification recomputed: {verdict}; size flag {size_flag}")
    check(n_cells > 0, f"(c) {n_cells} logged cells recomputed")
    print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
