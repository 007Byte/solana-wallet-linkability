"""Independent check of scripts/placebo_diagnostics.py (decision D28/D32; pattern of scripts/verify_pnl.py). Run per window: --window dev (default), val or test.

Recomputes, in plain pandas/numpy from the definitions in the script header and in docs/PREREGISTRATION.md (not from the script's SQL, and without importing
eval/matching.py), and compares with the saved intermediates and the logged rows (exploration log for dev, validation-preparation log for val):
  1. Eligibility: tokens, events and median entry rank of every saved pool and seed anchor against a recount from the PnL table (tokens >= 20, events >= 5, a swap, not a
     token creator, not deny-listed non-seed); crowd > 0 for all saved anchors; the pool contains no seed wallet. No recurrence number exists for any seed anchor.
  2. For a random sample of pool anchors: R(m) and crowd recomputed event by event (candidate = another wallet with a strictly earlier first buy of the token; creators,
     deny-listed accounts and seed wallets excluded); for sampled seed anchors: crowd only.
  3. Table 1 (zero-recurrer share, sd of log per-slot rate, relative change to the next e, seed anchors eligible), the pool fits and the size-balance rows are recomputed from
     the saved tables (balance with the same seeded placebo draw and an independent bootstrap) and compared with the logged rows.
  4. The null contrast: the SE and minimum detectable effect of every cell are recomputed from the saved per-draw means; the draws of the primary cell (e = 15, m = 5) are
     regenerated from the algorithm and the seed and compared draw by draw. On the validation window the stability rows (fit vs dev) are recomputed too.
Boundary: the PnL table is verified by scripts/verify_pnl.py; only the sampled anchors are recomputed event by event (the rest is covered by the eligibility recount and
the table-level recomputation, which trust the SQL histogram); the bootstrap false-positive rates of the null draws are not recomputed.
Produce the intermediates without logging: python scripts/placebo_diagnostics.py --window <w> --no-log --out <tmp>

Usage: python scripts/verify_placebo_diagnostics.py [--window val] [--sample 12]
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

E_GRID, M_GRID, T_MIN, N_PLACEBO, BOOT = [5, 10, 15, 20, 30], [3, 4, 5, 6, 8, 10], 20, 4, 1000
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


def rank_bins(values, q):
    order = np.argsort(np.asarray(values, float), kind="stable")
    rank = np.empty(len(values), int)
    rank[order] = np.arange(len(values))
    return np.minimum(rank * q // len(values), q - 1)


def lowest_bin(values, bins, q, v):
    mx = [np.asarray(values, float)[bins == i].max() for i in range(q)]
    return min(int(np.searchsorted(mx, v, side="left")), q - 1)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--window", choices=["dev", "val", "test"], default="dev")
    ap.add_argument("--sample", type=int, default=12)
    args = ap.parse_args()
    W = args.window
    LOGP = {"dev": explog.LOG_PATH, "val": explog.VAL_LOG_PATH, "test": explog.TEST_PREP_LOG_PATH}[W]
    D = config.REPO_ROOT / "data" / "derived"
    ids = registry.load(config.REPO_ROOT / "private")
    seeds = set(ids)
    a, b = splits.bounds(W)
    con = duckdb.connect()
    pnl = (D / "wallet_token_pnl_pre.parquet").as_posix()
    load = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    deny = set(con.execute(f"select wallet from read_parquet('{(D / f'denylist_{W}.parquet').as_posix()}')").df()["wallet"])
    pool, kols, draws = load(f"verify_pd_{W}_pool.parquet"), load(f"verify_pd_{W}_kols.parquet"), load(f"verify_pd_{W}_draws.parquet")
    last = {}
    with open(LOGP, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["script"] == "placebo_diagnostics.py":
                pr = json.loads(row["params"])
                last[(row["test"], pr.get("e"), pr.get("m"))] = json.loads(row["result"])
    pool = pool.sort_values("wallet").reset_index(drop=True)
    kols = kols.sort_values("wallet").reset_index(drop=True)

    # ---- 1. eligibility ------------------------------------------------------------------------------------------------------------------
    w = con.execute(f"""select wallet, mint, first_buy_key, entry_rank, sol_spent from read_parquet('{pnl}')
                        where first_buy_ts >= {a} and first_buy_ts < {b} and n_swaps > 0 and not is_dev""").df()
    w["event"] = (w["entry_rank"] >= 2) & (w["sol_spent"] >= 1) & w["first_buy_key"].notna()
    g = w.groupby("wallet").agg(tokens=("mint", "size"), events=("event", "sum"), med_rank=("entry_rank", "median"))
    for nm, df in (("pool", pool), ("seed", kols)):
        gi = g.loc[df["wallet"]]
        ok = np.array_equal(df["tokens"].astype(float).to_numpy(), gi["tokens"].astype(float).to_numpy()) and np.array_equal(df["events"].astype(float).to_numpy(), gi["events"].astype(float).to_numpy()) \
            and np.allclose(df["med_rank"].to_numpy(float), gi["med_rank"].to_numpy(float))
        check(bool(ok and (df["tokens"] >= T_MIN).all() and (df["events"] >= min(E_GRID)).all() and (df["crowd"] > 0).all()),
              f"{len(df):,} saved {nm} anchors: tokens, events, median entry rank match a recount; floors met; crowd > 0")
    el = g[(g["tokens"] >= T_MIN) & (g["events"] >= min(E_GRID))]
    exp_pool = set(el.index) - seeds - deny
    exp_seed = set(el.index) & seeds
    check(set(pool["wallet"]) <= exp_pool and not (set(pool["wallet"]) & seeds) and set(kols["wallet"]) <= exp_seed,
          f"the pool holds no seed or deny-listed wallet; seed anchors are seed wallets meeting the floors ({len(exp_seed) - len(kols)} seed anchors dropped for crowd = 0)")
    check("R5" in pool.columns and not any(c.startswith("R") and c[1:].isdigit() for c in kols.columns), "the seed-anchor table carries no recurrence column")

    # ---- 2. R(m) and crowd for sampled anchors, event by event ----------------------------------------------------------------------------
    rng = np.random.default_rng(21)
    ps = [str(x) for x in rng.choice(pool["wallet"].to_numpy(), size=args.sample, replace=False)]
    ks = [str(x) for x in rng.choice(kols["wallet"].to_numpy(), size=min(args.sample, len(kols)), replace=False)]
    ev = w[w["wallet"].isin(ps + ks) & w["event"]]
    mints = sorted(ev["mint"].unique())
    allr = con.execute(f"""select mint, wallet, first_buy_key from read_parquet('{pnl}')
                           where first_buy_key is not null and not is_dev and mint in ({','.join(repr(m) for m in mints)})""").df()
    by_mint = {m: g_ for m, g_ in allr.groupby("mint")}
    Pi, Ki = pool.set_index("wallet"), kols.set_index("wallet")
    bad = 0
    for x in ps + ks:
        cnt, nb, ne = {}, 0, 0
        for r in ev[ev["wallet"] == x].itertuples():
            sub = by_mint[r.mint]
            ok = sub[(sub["first_buy_key"] < r.first_buy_key) & (sub["wallet"] != x) & ~sub["wallet"].isin(deny) & ~sub["wallet"].isin(seeds)]
            nb += len(ok)
            ne += 1
            for cw in ok["wallet"]:
                cnt[cw] = cnt.get(cw, 0) + 1
        if x in Ki.index and x not in Pi.index:
            bad += abs(nb / ne - Ki.loc[x, "crowd"]) > 1e-9
        else:
            bad += abs(nb / ne - Pi.loc[x, "crowd"]) > 1e-9 or any(sum(1 for v in cnt.values() if v >= m) != Pi.loc[x, f"R{m}"] for m in M_GRID)
    check(bad == 0, f"crowd and R(m) recomputed event by event for {len(ps)} sampled pool anchors; crowd for {len(ks)} sampled seed anchors ({len(ev):,} events): {bad} mismatches")

    # ---- 3. table 1, fits, balance --------------------------------------------------------------------------------------------------------
    ev_arr, crowd = pool["events"].to_numpy(float), pool["crowd"].to_numpy(float)
    nbad = ncheck = 0

    def cmp(ok, what):
        nonlocal nbad, ncheck
        ncheck += 1
        if not ok:
            nbad += 1
            print("     mismatch:", what)

    slot = {m: (pool[f"R{m}"].to_numpy(float) + 0.5) / (ev_arr * np.maximum(crowd, 1e-9)) for m in M_GRID}
    sd = {(e, m): float(np.log(slot[m][(ev_arr >= e) & (pool[f"R{m}"].to_numpy() > 0)]).std()) for e in E_GRID for m in M_GRID}
    for m in M_GRID:
        for i, e in enumerate(E_GRID):
            sel = ev_arr >= e
            nxt = E_GRID[i + 1] if i + 1 < len(E_GRID) else None
            lg = last.get(("well_behaved", e, m))
            rel = None if nxt is None else abs(sd[(nxt, m)] - sd[(e, m)]) / sd[(e, m)]
            cmp(lg is not None and lg["pool_anchors"] == int(sel.sum()) and abs(lg["zero_share"] - float((pool[f"R{m}"].to_numpy()[sel] == 0).mean())) < 6e-5 and abs(lg["sd_log_slot"] - sd[(e, m)]) < 6e-5
                and ((rel is None and lg["rel_change_sd_next_e"] is None) or (rel is not None and abs(lg["rel_change_sd_next_e"] - rel) < 6e-5)) and lg["seed_anchors_eligible"] == int((kols["events"] >= e).sum()), f"well_behaved e={e} m={m}")
    # residuals from the pool fit at each e (OLS on the pool anchors at that e)
    resid = {}
    for e in E_GRID:
        selp = ev_arr >= e
        Xp = np.column_stack([np.ones(selp.sum()), np.log(ev_arr[selp]), np.log(crowd[selp])])
        for m in M_GRID:
            yy = np.log(pool[f"R{m}"].to_numpy(float)[selp] + 0.5)
            bb = np.linalg.lstsq(Xp, yy, rcond=None)[0]
            r_all = np.full(len(pool), np.nan)
            r_all[selp] = yy - Xp @ bb
            resid[(e, m)] = r_all
            if W in ("val", "test") and e in (10, 15, 20) and m in (4, 5, 6):
                lg = last.get(("adj_fit_validation", e, m))
                cmp(lg is not None and lg["n_pool"] == int(selp.sum()) and abs(lg["a"] - bb[0]) < 6e-6 and abs(lg["b_events"] - bb[1]) < 6e-6 and abs(lg["b_crowd"] - bb[2]) < 6e-6, f"fit e={e} m={m}")
    # size balance with the same seeded placebo draw (floor-5 pool bins, cells by (tokens, events, entry rank) bins)
    pb = {k: rank_bins(pool[c].to_numpy(float), q) for k, (c, q) in {"tbin": ("tokens", 10), "ebin": ("events", 10), "rbin": ("med_rank", 5)}.items()}
    kb = {k: [lowest_bin(pool[c].to_numpy(float), pb[k], q, v) for v in kols[c]] for k, (c, q) in {"tbin": ("tokens", 10), "ebin": ("events", 10), "rbin": ("med_rank", 5)}.items()}
    cells = {}
    for i in range(len(pool)):
        cells.setdefault((pb["tbin"][i], pb["ebin"][i], pb["rbin"][i]), []).append(i)
    cells = {k: np.array(v) for k, v in cells.items()}
    rngb = np.random.default_rng(seed_of("placebo_diagnostics", "balance"))
    bal = {"events": [], "tokens": [], "crowd": []}
    for j in range(len(kols)):
        cand = cells.get((kb["tbin"][j], kb["ebin"][j], kb["rbin"][j]), np.array([], int))
        if len(cand) == 0:
            continue
        pick = rngb.choice(cand, size=min(N_PLACEBO, len(cand)), replace=False)
        for nm in bal:
            kv = kols.loc[j, nm]
            pv = pool[nm].to_numpy(float)[pick]
            if kv > 0 and (pv > 0).all():
                bal[nm].append(float(np.log(kv) - np.log(pv).mean()))
    for nm, vals in bal.items():
        mean, lo, hi = boot(vals, seed_of("balance", nm))
        lg = last.get((f"balance_{nm}", min(E_GRID), None))
        cmp(lg is not None and lg["n"] == len(vals) and lg["seed"] == seed_of("balance", nm) and abs(mean - lg["mean_logratio"]) < 6e-5 and abs(lo - lg["ci_lo"]) < 6e-5 and abs(hi - lg["ci_hi"]) < 6e-5, f"balance {nm}")
    check(nbad == 0, f"{ncheck} logged table-1 rows, fits and balance rows recomputed ({nbad} mismatches)")

    # ---- 4. null contrast: SE and MDE from the saved draws; primary cell regenerated ----------------------------------------------------------
    bad_se = 0
    for (e, m), g_ in draws.groupby(["e", "m"]):
        lg = last.get(("null_contrast_adjusted", int(e), int(m)))
        ls = last.get(("null_contrast", int(e), int(m)))
        ase, se = g_["mean_adj"].std(ddof=1), g_["mean_slot"].std(ddof=1)
        bad_se += not (lg is not None and ls is not None and abs(lg["se"] - ase) < 6e-5 and abs(lg["mde_log"] - 2.8 * ase) < 6e-5 and abs(ls["se"] - se) < 6e-5 and abs(lg["mean"] - g_["mean_adj"].mean()) < 6e-5)
    check(bad_se == 0, f"SE, minimum detectable effect and mean of the null draws recomputed for all {draws.groupby(['e', 'm']).ngroups} cells ({bad_se} mismatches)")
    e0, m0, n_draws = 15, 5, int(draws[(draws["e"] == 15) & (draws["m"] == 5)].shape[0])
    rngm = np.random.default_rng(seed_of("null", e0, m0))
    usable = [(kb["tbin"][j], kb["ebin"][j], kb["rbin"][j]) for j in range(len(kols)) if kols.loc[j, "events"] >= e0]
    mine = []
    for d in range(n_draws):
        ar, used = [], set()
        for cell in usable:
            idx = cells.get(cell)
            if idx is None:
                continue
            idx = idx[ev_arr[idx] >= e0]
            if len(idx) < N_PLACEBO + 1:
                continue
            pk = int(rngm.choice(idx))
            rest = np.array([i for i in idx if i != pk and i not in used], int)
            if len(rest) < N_PLACEBO:
                continue
            pps = rngm.choice(rest, size=N_PLACEBO, replace=False)
            used.update(int(x) for x in pps)
            ar.append(resid[(e0, m0)][pk] - resid[(e0, m0)][pps].mean())
        mine.append(np.mean(ar))
    saved = draws[(draws["e"] == e0) & (draws["m"] == m0)].sort_values("draw")["mean_adj"].to_numpy()
    check(len(mine) == len(saved) and np.allclose(mine, saved, atol=1e-9), f"the {n_draws} null draws of the primary cell (e = 15, m = 5) regenerated from the algorithm and seed match the saved draws")

    print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
