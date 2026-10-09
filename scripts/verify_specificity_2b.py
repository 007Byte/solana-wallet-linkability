"""Independent check of scripts/specificity_2b.py (task W2-22; pattern of scripts/verify_pnl.py). Development window only.

Recomputes, in plain Python/pandas and from the definitions in docs/EVAL_SPEC.md 8.1a (not from the script's SQL), and compares:
  1. Eligibility (version of 9 Oct, D28: T >= 20 tokens, MIN_ANCHOR_EVENTS = e from the log, crowd > 0): tokens, events and median entry rank of the saved
     anchors against a recount; crowd recomputed event by event for a sample and for every anchor dropped for crowd = 0; every placebo is eligible, not a seed,
     not deny-listed, not reused and sits in its KOL's tokens/events/entry-rank cell under the plain rank rule (no tolerance).
  2. For a random sample of KOL and placebo anchors: the first-half recurrer counts (events split in time order, first half = rank <= n / 2) against
     the saved first-half table, and, for sampled KOL anchors, the second-half before/after counts of every group member against the saved table.
  3. Every logged cell (m = 3, 5, 10): anchors with a group, median group size, own / other-KOL / placebo before-share, own minus other and own
     minus placebo and the Jaccard overlaps, recomputed from the saved tables, with the 95% bootstrap intervals recomputed independently from the recorded seeds.
Inputs are the git-ignored intermediates written by the script (data/derived/verify_2b_*.parquet). Produce them without touching the log with:
    python scripts/specificity_2b.py --no-log --out <tmpfile>

Usage: python scripts/verify_specificity_2b.py [--sample 10]
"""
import argparse
import csv
import json
import sys
import zlib

import duckdb
import numpy as np
import pandas as pd

from wallet_linking import config
from wallet_linking.eval import explog, splits
from wallet_linking.seeds import registry

WINDOW, MIN_SPENT, T_MIN, M_GRID, BOOT = "dev", 1.0, 20, [4, 5, 6], 2000
FAILS: list[str] = []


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


def bins(values: np.ndarray, q: int) -> np.ndarray:
    order = np.argsort(values, kind="stable")
    rank = np.empty(len(values), int)
    rank[order] = np.arange(len(values))
    return np.minimum(rank * q // len(values), q - 1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", type=int, default=10)
    args = ap.parse_args()
    D = config.REPO_ROOT / "data" / "derived"
    ids = registry.load(config.REPO_ROOT / "private")
    seeds = set(ids)
    a, b = splits.bounds(WINDOW)
    con = duckdb.connect()
    pnl = (D / "wallet_token_pnl_pre.parquet").as_posix()
    deny = set(con.execute(f"select wallet from read_parquet('{(D / f'denylist_{WINDOW}.parquet').as_posix()}')").df()["wallet"])
    load = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    g1, rel, plc, P = load("verify_2b_g1.parquet"), load("verify_2b_rel.parquet"), load("verify_2b_plc.parquet"), load("verify_2b_pool.parquet")
    P = P.sort_values("wallet").reset_index(drop=True)
    last = {}
    with open(explog.LOG_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["script"] == "specificity_2b.py":
                pr = json.loads(row["params"])
                if "e" in pr:
                    last[(pr["e"], pr["m"])] = json.loads(row["result"])
    EVENTS_MIN = max(e for e, _ in last)

    # ---- 1. eligibility ------------------------------------------------------------------------------------------------------------------
    w = con.execute(f"""select wallet, mint, first_buy_key, entry_rank, sol_spent from read_parquet('{pnl}')
                        where first_buy_ts >= {a} and first_buy_ts < {b} and n_swaps > 0 and not is_dev""").df()
    w["event"] = (w["entry_rank"] >= 2) & (w["sol_spent"] >= MIN_SPENT) & w["first_buy_key"].notna()
    g = w.groupby("wallet").agg(tokens=("mint", "size"), events=("event", "sum"), med_rank=("entry_rank", "median"))
    P_idx = P.set_index("wallet")
    same = np.array_equal(P_idx[["tokens", "events"]].astype(float).to_numpy(), g.loc[P_idx.index, ["tokens", "events"]].astype(float).to_numpy())         and np.allclose(P_idx["med_rank"].to_numpy(float), g.loc[P_idx.index, "med_rank"].to_numpy(float))
    check(bool(same), f"tokens, events and median entry rank of all {len(P):,} saved anchors match a recount")
    el = g[(g["tokens"] >= T_MIN) & (g["events"] >= EVENTS_MIN)]
    el = el[el.index.isin(ids) | ~el.index.isin(deny)]
    dropped = sorted(set(el.index) - set(P["wallet"]))
    check(set(P["wallet"]) <= set(el.index) and bool((P["crowd"] > 0).all()), f"every saved anchor meets the floors (tokens >= {T_MIN}, events >= {EVENTS_MIN}), is not a deny-listed non-seed and has crowd > 0 ({len(dropped)} dropped for crowd = 0)")
    kol_el = P[P["wallet"].isin(ids)]
    pool = P[~P["wallet"].isin(ids)].reset_index(drop=True)
    kol_w = list(kol_el["wallet"])
    kol_el = kol_el.set_index("wallet")
    check(set(plc["kol"]) <= set(kol_w), f"placebo list refers only to eligible KOL anchors ({len(kol_w)} eligible KOL anchors)")
    check(plc["placebo"].isin(pool["wallet"]).all() and not plc["placebo"].duplicated().any(), "every placebo is eligible, not a seed, not deny-listed, used once")
    cols = {"tbin": ("tokens", 10), "ebin": ("events", 10), "rbin": ("med_rank", 5)}
    pb = {k: bins(pool[c].to_numpy(float), q) for k, (c, q) in cols.items()}
    def lowest(c, q, k, v):
        vals = pool[c].to_numpy(float)
        mx = [vals[pb[k] == i].max() for i in range(q)]
        return min(int(np.searchsorted(mx, v, side="left")), q - 1)
    kb = {k: {x: lowest(c, q, k, kol_el.loc[x, c]) for x in kol_w} for k, (c, q) in cols.items()}
    pos = {x: i for i, x in enumerate(pool["wallet"])}
    bad = sum(any(pb[k][pos[r.placebo]] != kb[k][r.kol] for k in cols) for r in plc.itertuples())
    check(bad == 0, f"all {len(plc)} placebo assignments sit in their KOL's tokens, events and entry-rank cell under the plain rank rule ({bad} mismatches)")

    # ---- 2. first-half groups and second-half counts for sampled anchors -----------------------------------------------------------------
    rng = np.random.default_rng(9)
    kol_s = list(rng.choice(kol_w, size=min(args.sample, len(kol_w)), replace=False))
    plc_s = list(rng.choice(sorted(set(plc["placebo"])), size=min(args.sample, plc["placebo"].nunique()), replace=False))
    sample = kol_s + plc_s + dropped
    members = set(g1[g1["aw"].isin(kol_w)]["wallet"])
    ev = w[w["wallet"].isin(sample) & w["event"]].sort_values(["wallet", "first_buy_key"])
    mints = sorted(ev["mint"].unique())
    allrows = con.execute(f"""select mint, wallet, first_buy_key from read_parquet('{pnl}')
                              where first_buy_key is not null and not is_dev and mint in ({','.join(repr(m) for m in mints)})""").df()
    by_mint = {m: sub for m, sub in allrows.groupby("mint")}
    g1_by = {x: dict(zip(h["wallet"], h["k"])) for x, h in g1[g1["aw"].isin(sample)].groupby("aw")}
    rel_by = {x: {r.wallet: (int(r.b), int(r.a)) for r in h.itertuples()} for x, h in rel.groupby("aw")}
    bad1 = bad2 = badc = 0
    for x in sample:
        e = ev[ev["wallet"] == x].reset_index(drop=True)
        n = len(e)
        first, second = e.iloc[[i for i in range(n) if i + 1 <= n / 2.0]], e.iloc[[i for i in range(n) if i + 1 > n / 2.0]]
        nb = sum(len(by_mint[r.mint][(by_mint[r.mint]["first_buy_key"] < r.first_buy_key) & (by_mint[r.mint]["wallet"] != x) & ~by_mint[r.mint]["wallet"].isin(deny)
                 & ~by_mint[r.mint]["wallet"].isin(seeds)]) for r in e.itertuples())
        badc += (nb != 0) if x in dropped else abs(nb / n - P_idx.loc[x, "crowd"]) > 1e-9
        k1: dict[str, int] = {}
        for r in first.itertuples():
            sub = by_mint[r.mint]
            for cw in sub[(sub["first_buy_key"] < r.first_buy_key) & (sub["wallet"] != x) & ~sub["wallet"].isin(deny) & ~sub["wallet"].isin(seeds)]["wallet"]:
                k1[cw] = k1.get(cw, 0) + 1
        mine = {cw: k for cw, k in k1.items() if k >= min(M_GRID)}
        bad1 += mine != {cw: int(k) for cw, k in g1_by.get(x, {}).items()}
        if x in kol_s:
            sb: dict[str, list[int]] = {}
            for r in second.itertuples():
                sub = by_mint[r.mint]
                for cw, key in zip(sub["wallet"], sub["first_buy_key"]):
                    if cw == x or cw in deny or cw in seeds or cw not in members or key == r.first_buy_key:
                        continue
                    sb.setdefault(cw, [0, 0])[0 if key < r.first_buy_key else 1] += 1
            bad2 += {cw: tuple(v) for cw, v in sb.items()} != rel_by.get(x, {})
    check(bad1 == 0, f"first-half recurrer counts match for all {len(sample)} sampled anchors (including those dropped for crowd = 0, which have none) ({bad1} mismatches)")
    check(badc == 0, f"crowd recomputed event by event for the sampled anchors, and for all {len(dropped)} anchors dropped for crowd = 0 ({badc} mismatches)")
    check(bad2 == 0, f"second-half before/after counts of group members match for all {len(kol_s)} sampled KOL anchors ({bad2} mismatches)")

    # ---- 3. cells from the saved tables ---------------------------------------------------------------------------------------------------
    plc_of = {k: list(h["placebo"]) for k, h in plc.groupby("kol")}
    for k in kol_w:
        plc_of.setdefault(k, [])
    all_a = kol_w + sorted(set(plc["placebo"]))
    g1_all = {x: dict(zip(h["wallet"], h["k"])) for x, h in g1.groupby("aw")}
    rel_all = {x: {r.wallet: (int(r.b), int(r.a)) for r in h.itertuples()} for x, h in rel.groupby("aw")}

    def share(anchor_list, grp):
        bs = as_ = 0
        for x in anchor_list:
            for cw, (bb, aa) in rel_all.get(x, {}).items():
                if cw in grp:
                    bs += bb
                    as_ += aa
        return bs / (bs + as_) if bs + as_ else float("nan")

    nbad = 0
    for m in M_GRID:
        grp = {x: {cw for cw, k in g1_all.get(x, {}).items() if k >= m} for x in all_a}
        own, oth, pla, sizes = [], [], [], []
        for x in kol_w:
            if len(grp[x]) < 5:
                continue
            o, ot, pl = share([x], grp[x]), share([y for y in kol_w if y != x], grp[x]), share(plc_of[x], grp[x])
            if any(np.isnan([o, ot, pl])):
                continue
            own.append(o); oth.append(ot); pla.append(pl); sizes.append(len(grp[x]))
        jac = lambda p, q: len(p & q) / len(p | q)
        jk = np.mean([jac(grp[x], grp[y]) for i, x in enumerate(kol_w) for y in kol_w[i + 1:] if grp[x] and grp[y]])
        jp = np.mean([jac(grp[x], grp[p]) for x in kol_w for p in plc_of[x] if grp[x] and grp[p]])
        own, oth, pla = map(np.array, (own, oth, pla))
        mine = (len(own), float(np.median(sizes)), own.mean(), oth.mean(), pla.mean(), (own - oth).mean(), (own - pla).mean(), jk, jp)
        lg = last.get((EVENTS_MIN, m))
        s1, s2 = seed_of("2b", "own_minus_other", EVENTS_MIN, m), seed_of("2b", "own_minus_placebo", EVENTS_MIN, m)
        ci1, ci2 = boot(own - oth, s1), boot(own - pla, s2)
        ref = None if lg is None else (lg["anchors"], lg["median_group"], lg["own"], lg["other_kol"], lg["placebo"], lg["own_minus_other"][0],
                                       lg["own_minus_placebo"][0], lg["jaccard_kol_kol"], lg["jaccard_kol_placebo"])
        ok = ref is not None and all(abs(p - q) < 6e-4 for p, q in zip(mine, ref)) and lg["seeds"] == [s1, s2]             and all(abs(x - y) < 6e-5 for x, y in zip(ci1[1:], lg["own_minus_other"][1:])) and all(abs(x - y) < 6e-5 for x, y in zip(ci2[1:], lg["own_minus_placebo"][1:]))
        nbad += not ok
        print(f"     m={m}: recomputed own {mine[2]:.4f} other {mine[3]:.4f} placebo {mine[4]:.4f} own-other {mine[5]:+.4f} own-placebo {mine[6]:+.4f} "
              f"| logged own {None if ref is None else ref[2]} other {None if ref is None else ref[3]}")
    check(nbad == 0, f"{len(M_GRID)} logged cells recomputed from the saved tables with independently bootstrapped intervals ({nbad} mismatches)")

    print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
