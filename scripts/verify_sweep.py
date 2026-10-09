"""Independent check of scripts/threshold_sweep.py (task W2-19; pattern of scripts/verify_pnl.py). Development window only.

The sweep uses DuckDB joins; this script recomputes the same quantities in plain Python/pandas, from the definitions in docs/EVAL_SPEC.md 8.2 and the
script header, WITHOUT importing or reading the sweep's SQL, and compares:
  1. Eligibility: tokens and events per wallet, the KOL anchor counts per T, and that every placebo is eligible, not a seed, not deny-listed, not
     reused, and shares its KOL's tokens/events/entry-rank bins (recomputed with numpy ranks) for the 'events' level (tokens bin for 'loose').
  2. The recurrence histogram (candidates by number of earlier events) for a random sample of KOL and placebo anchors, recomputed event by event from
     the PnL table: candidate = another wallet whose first buy of the token is strictly earlier, not a token creator, not deny-listed, not a seed wallet.
  3. Every sweep cell logged in results/exploration_log.csv (anchors, medians, mean log-ratio, share above 1) and the size diagnostics (events, crowd,
     recurrers per earlier-buyer slot), recomputed from the saved histogram and placebo list (bootstrap intervals are not compared).
Inputs are the git-ignored intermediates written by the sweep (data/derived/verify_sweep_*.parquet). Produce them without touching the log with:
    python scripts/threshold_sweep.py --no-log --out <tmpfile>

Usage: python scripts/verify_sweep.py [--sample 12]
"""
import argparse
import csv
import json
import sys

import duckdb
import numpy as np
import pandas as pd

from wallet_linking import config
from wallet_linking.eval import explog, splits
from wallet_linking.seeds import registry

WINDOW, MIN_SPENT, EVENTS_MIN = "dev", 1.0, 5
M_GRID, T_GRID = [3, 4, 5, 6, 8, 10, 15, 20], [5, 10, 20, 40]
FAILS: list[str] = []


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def bins(values: np.ndarray, q: int) -> np.ndarray:
    """Quantile bin by rank with ties broken by position (same construction as pd.qcut on rank(method='first'))."""
    order = np.argsort(values, kind="stable")
    rank = np.empty(len(values), int)
    rank[order] = np.arange(len(values))
    return np.minimum(rank * q // len(values), q - 1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", type=int, default=12)
    args = ap.parse_args()
    D = config.REPO_ROOT / "data" / "derived"
    ids = registry.load(config.REPO_ROOT / "private")
    a, b = splits.bounds(WINDOW)
    con = duckdb.connect()
    pnl = (D / "wallet_token_pnl_pre.parquet").as_posix()
    deny = set(con.execute(f"select wallet from read_parquet('{(D / f'denylist_{WINDOW}.parquet').as_posix()}')").df()["wallet"])
    hist = con.execute(f"select * from read_parquet('{(D / 'verify_sweep_hist.parquet').as_posix()}')").df()
    plc = con.execute(f"select * from read_parquet('{(D / 'verify_sweep_plc.parquet').as_posix()}')").df()

    # ---- 1. eligibility ------------------------------------------------------------------------------------------------------------------
    w = con.execute(f"""select wallet, mint, first_buy_key, entry_rank, sol_spent from read_parquet('{pnl}')
                        where first_buy_ts >= {a} and first_buy_ts < {b} and n_swaps > 0 and not is_dev""").df()
    w["event"] = (w["entry_rank"] >= 2) & (w["sol_spent"] >= MIN_SPENT) & w["first_buy_key"].notna()
    g = w.groupby("wallet").agg(tokens=("mint", "size"), events=("event", "sum"), med_rank=("entry_rank", "median"))
    elig = g[(g["tokens"] >= min(T_GRID)) & (g["events"] >= EVENTS_MIN)].sort_index()
    kol_el = elig[elig.index.isin(ids)]
    pool = elig[~elig.index.isin(ids) & ~elig.index.isin(deny)]
    tok, evn = elig["tokens"].to_dict(), elig["events"].to_dict()
    check(set(plc["kol"]) <= set(kol_el.index), f"every KOL in the placebo list is an eligible KOL anchor ({plc['kol'].nunique()} KOLs)")
    check(len(kol_el) == plc["kol"].nunique() or len(kol_el) >= plc["kol"].nunique(), f"{len(kol_el)} eligible KOL anchors (tokens >= {min(T_GRID)}, events >= {EVENTS_MIN})")
    for T in T_GRID:
        print(f"     KOL anchors with T >= {T}: {int((kol_el['tokens'] >= T).sum())}")
    p = plc["placebo"]
    check(p.isin(pool.index).all(), "every placebo is eligible, not a seed and not deny-listed")
    check(not plc.duplicated(["placebo"]).any(), "no placebo is used twice")
    pb = pd.DataFrame({"tbin": bins(pool["tokens"].to_numpy(float), 10), "ebin": bins(pool["events"].to_numpy(float), 10),
                       "rbin": bins(pool["med_rank"].to_numpy(float), 5)}, index=pool.index)
    # a KOL's bin = the pool bin of the first pool wallet whose value is >= the KOL's value (searchsorted on bin maxima)
    def kol_bin(col, key, q):
        mx = [pool[col].to_numpy()[pb[key].to_numpy() == i].max() for i in range(q)]
        return {k: min(int(np.searchsorted(mx, kol_el.loc[k, col], side="left")), q - 1) for k in kol_el.index}
    kb = {"tbin": kol_bin("tokens", "tbin", 10), "ebin": kol_bin("events", "ebin", 10), "rbin": kol_bin("med_rank", "rbin", 5)}
    bad = 0
    for r in plc.itertuples():
        keys = ["tbin"] if r.level == "loose" else ["tbin", "ebin", "rbin"]
        bad += any(pb.loc[r.placebo, k] != kb[k][r.kol] for k in keys)
    check(bad == 0, f"all {len(plc)} placebo assignments sit in their KOL's bins ({bad} mismatches)")

    # ---- 2. histogram for sampled anchors, recomputed from the PnL table -----------------------------------------------------------------
    rng = np.random.default_rng(5)
    kols_in = sorted(set(plc["kol"])); plc_in = sorted(set(plc["placebo"]))
    sample = list(rng.choice(kols_in, size=min(args.sample, len(kols_in)), replace=False)) + list(rng.choice(plc_in, size=min(args.sample, len(plc_in)), replace=False))
    seeds = set(ids)
    ev = w[w["wallet"].isin(sample) & w["event"]]
    mints = sorted(ev["mint"].unique())
    allrows = con.execute(f"""select mint, wallet, first_buy_key from read_parquet('{pnl}')
                              where first_buy_key is not null and not is_dev and mint in ({','.join(repr(m) for m in mints)})""").df()
    by_mint = {m: sub for m, sub in allrows.groupby("mint")}
    mism = 0
    got = {x: dict(zip(h["k"], h["c"])) for x, h in hist[hist["wallet"].isin(sample)].groupby("wallet")}
    for x in sample:
        cnt: dict[str, int] = {}
        for r in ev[ev["wallet"] == x].itertuples():
            sub = by_mint[r.mint]
            ok = sub[(sub["first_buy_key"] < r.first_buy_key) & (sub["wallet"] != x) & ~sub["wallet"].isin(deny) & ~sub["wallet"].isin(seeds)]
            for cw in ok["wallet"]:
                cnt[cw] = cnt.get(cw, 0) + 1
        mine: dict[int, int] = {}
        for k in cnt.values():
            mine[k] = mine.get(k, 0) + 1
        if mine != {int(k): int(c) for k, c in got.get(x, {}).items()}:
            mism += 1
            print(f"     histogram mismatch for sampled anchor #{sample.index(x)}")
    check(mism == 0, f"recurrence histogram matches for all {len(sample)} sampled anchors ({len(ev):,} events recomputed)")

    # ---- 3. cells and diagnostics from the saved histogram -------------------------------------------------------------------------------
    hh = {x: h.sort_values("k") for x, h in hist.groupby("wallet")}
    def R(x, m):
        h = hh.get(x)
        return 0 if h is None else int(h.loc[h["k"] >= m, "c"].sum())
    def crowd(x):
        h = hh.get(x)
        return 0.0 if h is None else float((h["k"] * h["c"]).sum()) / evn[x]
    last = {}
    with open(explog.LOG_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["script"] == "threshold_sweep.py":
                pr = json.loads(row["params"])
                last[(row["test"], pr.get("strictness"), pr.get("T"), pr.get("m"))] = json.loads(row["result"])
    ncell = nbad = 0
    for level in ("loose", "events"):
        for T in T_GRID:
            for m in M_GRID:
                logged = last.get(("stage1_recurrence_vs_placebo", level, T, m))
                if logged is None:
                    continue
                ratios, rkv, rpv = [], [], []
                for k in kol_el.index[kol_el["tokens"] >= T]:
                    ps = [q for q in plc[(plc["kol"] == k) & (plc["level"] == level)]["placebo"] if tok[q] >= T]
                    if not ps:
                        continue
                    rp = float(np.mean([R(q, m) for q in ps]))
                    ratios.append(np.log((R(k, m) + 1) / (rp + 1))); rkv.append(R(k, m)); rpv.append(rp)
                ncell += 1
                mine = (len(ratios), float(np.median(rkv)), float(np.median(rpv)), float(np.mean(ratios)), float(np.mean(np.array(ratios) > 0)))
                ref = (logged["anchors"], logged["median_R_kol"], logged["median_R_placebo"], logged["mean_logratio"], logged["share_gt1"])
                if not all(abs(x - y) < 1e-3 for x, y in zip(mine, ref)):
                    nbad += 1
                    print(f"     cell mismatch {level} T={T} m={m}: recomputed {mine} vs logged {ref}")
    check(ncell > 0 and nbad == 0, f"{ncell} logged sweep cells recomputed, {nbad} mismatches")

    pairs = []
    for k in kol_el.index[kol_el["tokens"] >= 20]:
        ps = [q for q in plc[(plc["kol"] == k) & (plc["level"] == "events")]["placebo"] if tok[q] >= 20]
        if ps:
            pairs.append((k, ps))
    dbad = 0
    for name, f_ in (("diagnostic_events", lambda x: evn[x]), ("diagnostic_crowd", crowd)):
        kv = np.array([f_(k) for k, _ in pairs]); pv = np.array([np.mean([f_(q) for q in ps]) for _, ps in pairs])
        ref = last.get((name, "events", None, None), last.get((name, "events", 20, None)))
        lr = float(np.mean(np.log((kv + 1e-9) / (pv + 1e-9))))
        ok = ref is not None and abs(lr - ref["mean_logratio"]) < 1e-3 and abs(np.median(kv) - ref["median_kol"]) < 1e-3
        dbad += not ok
        print(f"     {name}: recomputed mean log-ratio {lr:+.4f}, logged {None if ref is None else ref['mean_logratio']}")
    for m in M_GRID:
        den = lambda x: max(evn[x] * crowd(x), 1e-9)
        kv = np.array([R(k, m) / den(k) for k, _ in pairs]); pv = np.array([np.mean([R(q, m) / den(q) for q in ps]) for _, ps in pairs])
        lr = float(np.mean(np.log((kv + 1e-3) / (pv + 1e-3))))
        ref = last.get(("diagnostic_recurrers_per_slot", "events", 20, m))
        ok = ref is not None and abs(lr - ref["mean_logratio"]) < 1e-3
        dbad += not ok
        print(f"     recurrers per slot m={m}: recomputed {lr:+.4f}, logged {None if ref is None else ref['mean_logratio']}")
    check(dbad == 0, f"size diagnostics recomputed ({dbad} mismatches)")

    print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
