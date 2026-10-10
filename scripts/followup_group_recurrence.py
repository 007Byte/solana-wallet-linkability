"""F-01 (branch explore/h1-followups): group-level recurrence. DEVELOPMENT WINDOW ONLY, EXPLORATORY.

Record: docs/followups/FOLLOWUP_REGISTER.md, F-01 (deciding variant, numeric outcome rules and guards are declared there; this script follows them).

Question: does the dev deficit of the H1 size-adjusted residual shrink, vanish or flip when recurrers are counted as signal-linked GROUPS of wallets
instead of addresses? Anchors, events, eligibility, placebo draws, pool fit and bootstrap seeds are those of scripts/threshold_sweep.py (version 2.1,
frozen design D28/D29); only the candidate wallets (the possible recurrers) are collapsed into groups. scripts/threshold_sweep.py is not modified.

Groups: connected components of the union of the dev-window funder, bundle and transfer edge tables (signals.edges.build_window_edges with
splits.as_builder_args("dev"), max_row 20, max_tight 100, the deny-list builder's settings), after every edge with a deny-listed end is removed. No swap
edges, no model scores. A component larger than CAP wallets is dissolved into singletons (variant "main"); "nocap" keeps it.
For anchor A and group G: k(A, G) = number of A's events on which at least one eligible member of G first bought strictly before A; G recurs if k >= m.
Group crowd = mean over A's events of the number of distinct groups with an earlier member.

Variants (the first is the reproduction gate, the second decides the outcome; the rest are sensitivity checks):
  identity      every wallet its own group: must reproduce every adj cell of results/exploration_log.csv for the frozen dev sweep exactly
  main          union of funder+bundle+transfer, cap 100, anchor's own group kept, group crowd   (DECIDING at e = 15, m = 5, events arm)
  own_excl      as main, every member of the anchor's own group excluded from its candidates
  nocap         as main, no cap
  addr_crowd    as main, residual fitted with the address-level crowd
  funder / bundle / transfer   one signal only, cap 100
  drop_top10    as main, the 10 groups that recur (m = 5) on the most e = 15 anchors removed from the candidates

Outputs: followup_results/followup_group_recurrence.md (counts and statistics only, no addresses), one log row per cell in
followup_results/followup_log.csv, git-ignored intermediates data/derived/followup_f01_*.parquet for scripts/verify_followup_group_recurrence.py.

    python scripts/followup_group_recurrence.py [--no-log] [--out FILE] [--rebuild-edges]
"""
import argparse
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_data import load_pickle            # noqa: E402

from wallet_linking import config                # noqa: E402
from wallet_linking.eval import explog, matching, splits   # noqa: E402
from wallet_linking.parse import denylist as dl  # noqa: E402
from wallet_linking.seeds import registry        # noqa: E402
from wallet_linking.signals import edges         # noqa: E402

WINDOW = "dev"
T_MIN, MIN_SPENT, N_PLACEBO, CAP = 20, 1.0, 4, 100
E_GRID, M_GRID, ARMS_USED = [10, 15, 20], [4, 5, 6], ["events", "crowd"]
ARMS = {"events": ["tbin", "ebin", "rbin"], "crowd": ["tbin", "ebin", "rbin", "cbin"]}
BINS = {"tbin": ("tokens", 10), "ebin": ("events", 10), "rbin": ("med_rank", 5), "cbin": ("crowd", 5)}
PRIM = (15, "events", 5)
SMALL = float(np.log(1.10))
SIGNALS = ("funder", "bundle", "transfer")
LOG_PATH = config.REPO_ROOT / "followup_results" / "followup_log.csv"
D = config.REPO_ROOT / "data" / "derived"
EDGES_FILE = D / "followup_f01_edges.parquet"
T0 = time.time()


def read_pq(path) -> pd.DataFrame:
    return duckdb.sql(f"select * from read_parquet('{Path(path).as_posix()}')").df()


def write_pq(df: pd.DataFrame, path) -> None:
    c = duckdb.connect()
    c.register("w_df", df)
    c.execute(f"copy w_df to '{Path(path).as_posix()}' (format parquet)")
    c.close()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def build_edges(con) -> None:
    """Dev-window funder, bundle, transfer edges as wallet strings, deny-listed ends removed; written once to EDGES_FILE."""
    pre = (config.parquet_dir() / "pre_migration_tx").as_posix() + "/*.parquet"
    raw = config.raw_dir()
    b2s = load_pickle(raw / "bundle" / "bundle2sig_filtered.pkl")
    b2s_df = pd.DataFrame([(str(b), s) for b, sigs in b2s.items() for s in sigs], columns=["bundle", "sig"])
    exchange = dl.load_exchange_accounts(raw / "bundle" / "exchange_account.txt")
    ba = splits.as_builder_args(WINDOW)
    edges.build_window_edges(con, pre, b2s_df, exchange, (raw / "bundle" / "first_sig_signer.jsonl").as_posix(), ba["after_ts"], ba["until_ts"], 20, 100)
    parts = " union all ".join(
        f"select wa.wallet a, wb.wallet b, '{s}' signal from e_{s} e join wal wa on wa.id = e.a join wal wb on wb.id = e.b" for s in SIGNALS)
    con.execute(f"""copy (select * from ({parts}) where a not in (select wallet from deny) and b not in (select wallet from deny))
                    to '{EDGES_FILE.as_posix()}' (format parquet)""")


def components(ed: pd.DataFrame, signals, cap) -> pd.DataFrame:
    """(wallet, gid, size) for wallets in components of size >= 2 (size <= cap if cap); every other wallet is its own group."""
    ed = ed[ed["signal"].isin(signals)]
    nodes = pd.Index(sorted(set(ed["a"]) | set(ed["b"])))
    if len(nodes) == 0:
        return pd.DataFrame({"wallet": [], "gid": [], "size": []})
    ia, ib = nodes.get_indexer(ed["a"]), nodes.get_indexer(ed["b"])
    n, lab = connected_components(coo_matrix((np.ones(len(ia)), (ia, ib)), shape=(len(nodes), len(nodes))), directed=False)
    size = np.bincount(lab)[lab]
    keep = (size >= 2) & ((size <= cap) if cap else True)
    return pd.DataFrame({"wallet": nodes[keep], "gid": [f"g{x}" for x in lab[keep]], "size": size[keep]})


def group_hist(con, lab: pd.DataFrame, own_excl: bool, drop: list[str]) -> pd.DataFrame:
    """Per anchor: histogram (aw, k, size, c) of groups with an earlier member, k = events with an earlier member of the group."""
    con.register("lab_df", lab)
    con.execute("create or replace temp table lab as select cast(wallet as varchar) wallet, cast(gid as varchar) gid, cast(size as bigint) size from lab_df")
    con.unregister("lab_df")
    con.register("drop_df", pd.DataFrame({"gid": drop or ["<none>"]}))
    # materialise the group of every candidate and of every anchor once (FX-01: the single query with two joins on lab crashed)
    con.execute("""create or replace temp table pcg as select p.mint, p.wallet, p.bk, coalesce(l.gid, p.wallet) g, coalesce(l.size, 1) size
                   from pc p left join lab l on l.wallet = p.wallet""")
    con.execute("delete from pcg where g in (select gid from drop_df)")
    con.execute("create or replace temp table evg as select e.aw, e.mint, e.ak, coalesce(l.gid, e.aw) ag from ev e left join lab l on l.wallet = e.aw")
    con.unregister("drop_df")
    own = "and p.g <> e.ag" if own_excl else ""
    h = con.execute(f"""select aw, k, size, count(*) c from (
            select e.aw, p.g, any_value(p.size) size, count(distinct e.mint) k
            from evg e join pcg p on p.mint = e.mint and p.wallet <> e.aw and p.bk < e.ak {own}
            group by 1, 2) group by 1, 2, 3""").df()
    return h


def outcome(anchors: pd.DataFrame, h: pd.DataFrame, addr_crowd: bool) -> pd.DataFrame:
    """Per anchor: R{m}, crowd (group or address), mean log size of earlier groups, share of recurrers with >= 2 wallets."""
    out = anchors[["wallet", "events"]].copy()
    hh = {x: g for x, g in h.groupby("aw")}
    gcrowd = [float((hh[x]["k"] * hh[x]["c"]).sum()) / ev if x in hh else 0.0 for x, ev in zip(out["wallet"], out["events"])]
    out["gcrowd"] = gcrowd
    out["ycrowd"] = anchors["crowd"].to_numpy() if addr_crowd else np.array(gcrowd)
    out["logsize"] = [float((np.log(hh[x]["size"]) * hh[x]["c"]).sum() / hh[x]["c"].sum()) if x in hh else np.nan for x in out["wallet"]]
    for m in M_GRID:
        out[f"R{m}"] = [int(hh[x].loc[hh[x]["k"] >= m, "c"].sum()) if x in hh else 0 for x in out["wallet"]]
        out[f"multi{m}"] = [float(hh[x].loc[(hh[x]["k"] >= m) & (hh[x]["size"] >= 2), "c"].sum()) / r if (x in hh and r > 0) else np.nan
                            for x, r in zip(out["wallet"], out[f"R{m}"])]
    return out


def placebos(anchors: pd.DataFrame) -> dict:
    """Frozen sweep matching (threshold_sweep.py v2.1), on address-level size: {(e, arm): {kol wallet: [placebo wallets]}}."""
    res = {}
    for e in E_GRID:
        sub = anchors[anchors["events"] >= e].reset_index(drop=True)
        kols = sub[sub["is_kol"]].reset_index(drop=True)
        pool = sub[~sub["is_kol"]].reset_index(drop=True)
        for key, (col, q) in BINS.items():
            pool[key] = matching.rank_bins(pool[col].to_numpy(), q)
            kols[key] = [matching.bin_of(pool[col].to_numpy(), pool[key].to_numpy(), q, v) for v in kols[col]]
        for arm in ARMS_USED:
            keys = ARMS[arm]
            cells = {k: g.index.to_numpy() for k, g in pool.groupby(keys)}
            used: set[int] = set()
            plc = {}
            for _, k in kols.iterrows():
                idx = np.array([j for j in cells.get(tuple(k[x] for x in keys), []) if j not in used], int)
                pick = (np.random.default_rng(matching.cell_seed("placebo", e, arm, k["wallet"])).choice(idx, size=min(N_PLACEBO, len(idx)), replace=False)
                        if len(idx) else idx)
                used.update(int(j) for j in pick)
                plc[k["wallet"]] = list(pool.loc[pick, "wallet"])
            res[(e, arm)] = plc
    return res


def stats(anchors: pd.DataFrame, oc: pd.DataFrame, plc: dict) -> tuple[dict, dict]:
    """Per (e, arm, stat, m): per-seed-anchor log-ratios {kol: value}; and the pool fits {(e, m): beta}."""
    df = anchors[["wallet", "is_kol", "events"]].merge(oc.drop(columns=["events"]), on="wallet")
    ratios, fits = {}, {}
    for e in E_GRID:
        sub = df[(df["events"] >= e) & (df["ycrowd"] > 0)].set_index("wallet")   # ycrowd = 0 only possible in own_excl: dropped (record, clarification)
        pool = sub[~sub["is_kol"]]
        for m in M_GRID:
            X = np.column_stack([np.ones(len(pool)), np.log(pool["events"]), np.log(pool["ycrowd"])])
            beta = np.linalg.lstsq(X, np.log(pool[f"R{m}"] + 0.5).to_numpy(), rcond=None)[0]
            fits[(e, m)] = beta
            sub[f"adj{m}"] = np.log(sub[f"R{m}"] + 0.5) - (beta[0] + beta[1] * np.log(sub["events"]) + beta[2] * np.log(sub["ycrowd"]))
            sub[f"slot{m}"] = np.log((sub[f"R{m}"] + 0.5) / (sub["events"] * sub["ycrowd"]))
            sub[f"raw{m}"] = np.log(sub[f"R{m}"] + 1.0)
        for arm in ARMS_USED:
            for st in ("adj", "slot", "raw", "logsize", "multi"):
                for m in (M_GRID if st not in ("logsize",) else [0]):
                    col = st if st == "logsize" else f"{st}{m}"
                    r = {}
                    for k, pl in plc[(e, arm)].items():
                        pl = [p for p in pl if p in sub.index and not np.isnan(sub.loc[p, col])]
                        if k in sub.index and pl and not np.isnan(sub.loc[k, col]):
                            r[k] = float(sub.loc[k, col] - sub.loc[pl, col].mean())
                    ratios[(e, arm, st, m)] = r
    return ratios, fits


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "followup_results" / "followup_group_recurrence.md")
    ap.add_argument("--rebuild-edges", action="store_true")
    ap.add_argument("--gate-only", action="store_true", help="identity grouping only, no log, no report: the reproduction gate")
    args = ap.parse_args()
    args.no_log = args.no_log or args.gate_only
    pending: list = []   # log rows are written only after the report is written, so a crash cannot leave a partial run in the log
    record = lambda *a, **k: pending.append((a, k))   # noqa: E731
    ids = registry.load(config.REPO_ROOT / "private")
    a, b = splits.bounds(WINDOW)

    con = duckdb.connect()
    tmp = config.REPO_ROOT / "data" / "tmp" / "followup_f01"   # own spill folder: data/tmp is shared with the main session
    tmp.mkdir(parents=True, exist_ok=True)
    con.execute(f"set memory_limit='8GB'; set temp_directory='{tmp.as_posix()}'; set threads=4; set preserve_insertion_order=false")
    con.execute(f"create view pnl as select * from read_parquet('{(D / 'wallet_token_pnl_pre.parquet').as_posix()}')")
    con.execute(f"create table deny as select wallet from read_parquet('{(D / 'denylist_dev.parquet').as_posix()}')")
    if args.rebuild_edges or not EDGES_FILE.exists():
        log("building dev-window edges (funder, bundle, transfer) ...")
        build_edges(con)
    ed = read_pq(EDGES_FILE)
    log(f"edges after the deny-list: " + ", ".join(f"{s} {int((ed['signal'] == s).sum()):,}" for s in SIGNALS))

    # ---- anchors, events and candidates: identical to scripts/threshold_sweep.py v2.1 (dev) ----
    con.register("kol_df", pd.DataFrame({"wallet": list(ids)}))
    con.execute("create table kol as select * from kol_df")
    con.execute(f"""create table cw as select wallet, mint, first_buy_key ak, entry_rank, sol_spent from pnl
                    where first_buy_ts >= {a} and first_buy_ts < {b} and n_swaps > 0 and not is_dev""")
    anchors = con.execute(f"""select wallet, count(*) tokens, median(entry_rank) med_rank,
                              count(*) filter (where entry_rank >= 2 and sol_spent >= {MIN_SPENT} and ak is not null) events
                              from cw group by wallet having count(*) >= {T_MIN}""").df()
    anchors = anchors[anchors["events"] >= min(E_GRID)].sort_values("wallet").reset_index(drop=True)
    anchors["is_kol"] = anchors["wallet"].isin(ids)
    denied = set(con.execute("select wallet from deny").df()["wallet"])
    anchors = anchors[anchors["is_kol"] | ~anchors["wallet"].isin(denied)].reset_index(drop=True)
    con.register("anch_df", anchors[["wallet"]])
    con.execute("""create table ev as select c.wallet aw, c.mint, c.ak from cw c join anch_df using (wallet)
                   where c.entry_rank >= 2 and c.sol_spent >= 1 and c.ak is not null""")
    con.execute("""create table pc as select p.mint, p.wallet, p.first_buy_key bk from pnl p
                   where p.first_buy_key is not null and not p.is_dev and p.mint in (select distinct mint from ev)
                     and p.wallet not in (select wallet from deny) and p.wallet not in (select wallet from kol)""")

    labs = {"identity": pd.DataFrame({"wallet": [], "gid": [], "size": []})}
    labs["main"] = components(ed, SIGNALS, CAP)
    labs["nocap"] = components(ed, SIGNALS, None)
    for s in SIGNALS:
        labs[s] = components(ed, [s], CAP)
    hists = {"identity": group_hist(con, labs["identity"], False, [])}
    h0 = hists["identity"]
    hh = {x: g for x, g in h0.groupby("aw")}
    anchors["crowd"] = [float((hh[x]["k"] * hh[x]["c"]).sum()) / ev if x in hh else 0.0 for x, ev in zip(anchors["wallet"], anchors["events"])]
    n0 = len(anchors)
    anchors = anchors[anchors["crowd"] > 0].reset_index(drop=True)
    log(f"{int(anchors['is_kol'].sum())} seed anchors, {int((~anchors['is_kol']).sum()):,} pool anchors; dropped {n0 - len(anchors)} with no earlier buyer")
    plc = placebos(anchors)
    con.register("tmp_df", pd.DataFrame([(e, arm, k, p) for (e, arm), d_ in plc.items() for k, ps in d_.items() for p in ps], columns=["e", "arm", "kol", "placebo"]))
    con.execute(f"copy tmp_df to '{(D / 'followup_f01_plc.parquet').as_posix()}' (format parquet)")
    con.unregister("tmp_df")

    # top-10 recurring groups under main (m = 5, anchors eligible at e = 15)
    if args.gate_only:
        top, top10 = pd.DataFrame({'g': [], 'size': [], 'n_anchors': []}), []
    else:
        main_lab = labs["main"]
        con.register("lab_df", main_lab)
        con.execute("create or replace temp table lab as select cast(wallet as varchar) wallet, cast(gid as varchar) gid, cast(size as bigint) size from lab_df")
        con.register("e15_df", anchors.loc[anchors["events"] >= 15, ["wallet"]])
        top = con.execute("""select g, any_value(size) size, count(*) n_anchors from (
                select e.aw, coalesce(l.gid, p.wallet) g, coalesce(any_value(l.size), 1) size, count(distinct e.mint) k
                from ev e join pc p on p.mint = e.mint and p.wallet <> e.aw and p.bk < e.ak left join lab l on l.wallet = p.wallet
                where e.aw in (select wallet from e15_df) group by 1, 2) where k >= 5 group by g order by n_anchors desc, g limit 10""").df()
        top10 = list(top["g"])

    variants = [("identity", "identity", False, [], False), ("main", "main", False, [], False), ("own_excl", "main", True, [], False),
                ("nocap", "nocap", False, [], False), ("addr_crowd", "main", False, [], True), ("funder", "funder", False, [], False),
                ("bundle", "bundle", False, [], False), ("transfer", "transfer", False, [], False), ("drop_top10", "main", False, top10, False)]
    if args.gate_only:
        variants = variants[:1]
    R, FITS, OC, DROPPED = {}, {}, {}, {}
    for name, labn, own, drop, addr in variants:
        h = hists["identity"] if name == "identity" else (hists["main"] if (name == "addr_crowd" and "main" in hists) else group_hist(con, labs[labn], own, drop))
        hists[name] = h
        oc = outcome(anchors, h, addr)
        OC[name] = oc
        DROPPED[name] = (int(((oc["ycrowd"] <= 0) & anchors["is_kol"].to_numpy()).sum()), int(((oc["ycrowd"] <= 0) & ~anchors["is_kol"].to_numpy()).sum()))
        R[name], FITS[name] = stats(anchors, oc, plc)
        write_pq(h, D / f"followup_f01_hist_{name}.parquet")
        write_pq(oc.merge(anchors[["wallet", "is_kol", "tokens", "med_rank", "crowd"]], on="wallet"), D / f"followup_f01_anchors_{name}.parquet")
        if name in labs:
            write_pq(labs[name], D / f"followup_f01_labels_{name}.parquet")
        log(f"variant {name} done ({len(h):,} histogram rows)")

    # ---- cells, logging ----
    def cell(name, e, arm, st, m):
        r = R[name][(e, arm, st, m)]
        seed = matching.cell_seed("sweep", e, arm, st, m)
        mean, lo, hi = matching.boot_ci(list(r.values()), args.boot, seed)
        return {"anchors": len(r), "mean_logratio": round(mean, 4), "ci_lo": round(lo, 4), "ci_hi": round(hi, 4),
                "share_gt0": round(float(np.mean(np.array(list(r.values())) > 0)), 3), "seed": seed}

    def diff(name, e, arm, st, m):
        g, ad = R[name][(e, arm, st, m)], R["identity"][(e, arm, st, m)]
        ks = [k for k in g if k in ad]
        seed = matching.cell_seed("f01_diff", e, arm, st, m) if name == "main" else matching.cell_seed("f01_diff", name, e, arm, st, m)
        mean, lo, hi = matching.boot_ci([g[k] - ad[k] for k in ks], args.boot, seed)
        return {"anchors": len(ks), "mean_diff": round(mean, 4), "ci_lo": round(lo, 4), "ci_hi": round(hi, 4), "seed": seed}

    res = {}
    for name, *_ in variants:
        cells = ([(e, arm, "adj", m) for e in E_GRID for arm in ARMS_USED for m in M_GRID] if name in ("identity", "main")
                 else [(15, arm, "adj", 5) for arm in ARMS_USED])
        if name == "main":
            cells += [(15, "events", st, 5) for st in ("slot", "raw")]
        for (e, arm, st, m) in cells:
            c = cell(name, e, arm, st, m)
            res[(name, e, arm, st, m)] = c
            record("followup_group_recurrence.py", WINDOW, f"f01_{name}", {"e": e, "arm": arm, "stat": st, "m": m}, c)
            if name != "identity" and st == "adj":
                dd = diff(name, e, arm, st, m)
                res[(name, "diff", e, arm, st, m)] = dd
                record("followup_group_recurrence.py", WINDOW, f"f01_{name}_minus_address", {"e": e, "arm": arm, "stat": st, "m": m}, dd)
        if name != "identity":
            for e_, m_ in [(15, 5)] if name != "main" else [(e, m) for e in E_GRID for m in M_GRID]:
                bt = FITS[name][(e_, m_)]
                record("followup_group_recurrence.py", WINDOW, f"f01_{name}_fit", {"e": e_, "m": m_}, {"a": round(float(bt[0]), 5), "b_events": round(float(bt[1]), 5), "b_crowd": round(float(bt[2]), 5)})
    # ---- reproduction gate against the frozen dev sweep's logged cells ----
    import csv
    import json
    logged = {}
    with open(explog.LOG_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["script"] == "threshold_sweep.py" and row["test"] == "stage1_recurrence_vs_placebo":
                p = json.loads(row["params"])
                if p.get("stat") == "adj" and p["arm"] in ARMS_USED:
                    logged[(p["e"], p["arm"], "adj", p["m"])] = json.loads(row["result"])   # last logged run wins
    gate_bad = [k for k, v in logged.items() if any(abs(res[("identity",) + k][f] - v[f]) > 1e-9 for f in ("mean_logratio", "ci_lo", "ci_hi")) or res[("identity",) + k]["seed"] != v["seed"]]
    gate_ok = len(logged) == 18 and not gate_bad
    record("followup_group_recurrence.py", WINDOW, "f01_reproduction_gate", {"cells": len(logged)}, {"pass": gate_ok, "mismatches": len(gate_bad)})

    if args.gate_only:
        for k in sorted(logged):
            print(k, 'logged', logged[k]['mean_logratio'], logged[k]['ci_lo'], logged[k]['ci_hi'], '| this code', res[('identity',) + k]['mean_logratio'], res[('identity',) + k]['ci_lo'], res[('identity',) + k]['ci_hi'])
        print(f'GATE {"PASS" if gate_ok else "FAIL"}: {len(logged)} cells, {len(gate_bad)} mismatches')
        return

    # group-size control (main, deciding cell): seed minus placebos
    for st, m in (("logsize", 0), ("multi", 5)):
        r = R["main"][(15, "events", st, m)]
        seed = matching.cell_seed("f01_size", st, m)
        mean, lo, hi = matching.boot_ci(list(r.values()), args.boot, seed)
        res[("size", st)] = {"anchors": len(r), "mean_diff": round(mean, 4), "ci_lo": round(lo, 4), "ci_hi": round(hi, 4), "seed": seed}
        record("followup_group_recurrence.py", WINDOW, f"f01_size_control_{st}", {"e": 15, "arm": "events", "m": m, "variant": "main"}, res[("size", st)])

    # ---- deciding classification ----
    G, Dd = res[("main",) + (15, "events", "adj", 5)], res[("main", "diff", 15, "events", "adj", 5)]
    if not gate_ok:
        verdict = "NOT INTERPRETED: reproduction gate failed"
    elif G["ci_lo"] > 0:
        verdict = "flip"
    elif Dd["ci_lo"] > 0:
        verdict = "shrink"
    elif Dd["ci_hi"] < 0:
        verdict = "deeper"
    else:
        verdict = "unchanged within the margin" if (Dd["ci_lo"] > -SMALL and Dd["ci_hi"] < SMALL) else "no detectable change, not ruled out at 10%"
    size_flag = not (res[("size", "logsize")]["ci_lo"] <= 0 <= res[("size", "logsize")]["ci_hi"])
    record("followup_group_recurrence.py", WINDOW, "f01_classification", {"variant": "main", "e": 15, "arm": "events", "m": 5},
           {"verdict": verdict, "size_flag": size_flag})

    # ---- group-size distribution ----
    cand = set(con.execute("select distinct wallet from pc").df()["wallet"])
    def dist(lab):
        l = lab[lab["wallet"].isin(cand)]
        gs = l.groupby("gid").size()
        full = lab.drop_duplicates("gid")["size"]
        return (f"{len(gs):,} groups with >= 2 candidate wallets; {len(l):,} of {len(cand):,} candidates ({len(l) / len(cand):.1%}) in such groups; "
                f"full group size median {full.median():.0f}, 90% {full.quantile(0.9):.0f}, 99% {full.quantile(0.99):.0f}, largest {full.max() if len(full) else 0:,}")
    def comp_sizes_uncapped(signals):
        lab = components(ed, signals, None)
        s = lab.drop_duplicates("gid")["size"]
        return int((s > CAP).sum()), int(s[s > CAP].sum()), int(s.max()) if len(s) else 0

    # earlier buyers of seed anchors vs their placebos (e = 15, events arm), share in multi-wallet groups and mean log size
    pl15 = plc[(15, "events")]
    def earlier_profile(ws):
        con.register("w_df", pd.DataFrame({"wallet": list(ws)}))
        x = con.execute("""select count(*) n, avg(case when l.size >= 2 then 1 else 0 end) multi, avg(ln(coalesce(l.size, 1))) logsize from (
                select distinct p.wallet from ev e join pc p on p.mint = e.mint and p.wallet <> e.aw and p.bk < e.ak where e.aw in (select wallet from w_df)) q
                left join lab l on l.wallet = q.wallet""").fetchone()
        con.unregister("w_df")
        return x
    con.register("lab_df", main_lab)
    con.execute("create or replace temp table lab as select cast(wallet as varchar) wallet, cast(gid as varchar) gid, cast(size as bigint) size from lab_df")
    prof_k = earlier_profile(pl15.keys())
    prof_p = earlier_profile({p for v in pl15.values() for p in v})

    # ---- report ----
    def fmt(c):
        return f"{c['mean_logratio']:+.3f} ({c['ci_lo']:+.3f}, {c['ci_hi']:+.3f})"
    def fmtd(c):
        return f"{c['mean_diff']:+.3f} ({c['ci_lo']:+.3f}, {c['ci_hi']:+.3f})"
    n_log = explog.count(LOG_PATH) + (0 if args.no_log else len(pending))
    L = ["# F-01 Group-level recurrence (development window; EXPLORATORY)", "",
         "Generated by `scripts/followup_group_recurrence.py` on branch `explore/h1-followups`. Record: `docs/followups/FOLLOWUP_REGISTER.md` F-01 (the deciding "
         "variant and the numeric outcome rules were committed before this ran). Development window only; the H1 contrast on this window had been seen before, so "
         "nothing here is confirmatory and a flip or shrink would be a hypothesis, not a finding. Counts and statistics only; no addresses.", "",
         f"Statistic: the frozen size-adjusted residual (Amendment A) with recurrers counted as groups (a group recurs if any eligible member first bought before the "
         f"anchor on at least m events), pool fit redone per variant; placebos and bootstrap seeds identical to `scripts/threshold_sweep.py`. Bootstrap {args.boot} resamples. "
         "Difference = group-level minus address-level log-ratio per seed anchor, same anchors, bootstrapped as a paired quantity. Not corrected for the number of cells.", "",
         "## Reproduction gate (identity grouping through the same code path)", "",
         f"- {len(logged)} logged `adj` cells of the frozen dev sweep (events and crowd arms) compared; mismatches: {len(gate_bad)}. **{'PASS' if gate_ok else 'FAIL'}**. "
         f"Primary cell from this code: {fmt(res[('identity', 15, 'events', 'adj', 5)])}, seed {res[('identity', 15, 'events', 'adj', 5)]['seed']}.", "",
         "## Deciding variant (e = 15, m = 5, events arm; funder + bundle + transfer, cap 100, own group kept, group crowd)", "",
         f"- Address level A: {fmt(res[('identity', 15, 'events', 'adj', 5)])}",
         f"- Group level G: {fmt(G)}; share of seed anchors above 0: {G['share_gt0']:.0%}; seed anchors {G['anchors']}",
         f"- Difference D (group minus address): {fmtd(Dd)}; share of |A| recovered: {Dd['mean_diff'] / abs(res[('identity', 15, 'events', 'adj', 5)]['mean_logratio']):+.0%}",
         f"- **Classification by the declared rules: {verdict}.** Small-change margin log 1.10 = {SMALL:.4f}.",
         f"- Group-size control (seed minus matched placebos): mean log size of earlier groups {fmtd(res[('size', 'logsize')])}; share of recurring groups with >= 2 wallets "
         f"{fmtd(res[('size', 'multi')])} ({res[('size', 'multi')]['anchors']} seed anchors with a recurrer and placebos with one). "
         f"**Size flag: {'RAISED: the group-level result is hard to read (seed anchors attract groups of a different size)' if size_flag else 'not raised'}.**",
         f"- Secondaries (group level): per-slot {fmt(res[('main', 15, 'events', 'slot', 5)])}; raw count {fmt(res[('main', 15, 'events', 'raw', 5)])}.",
         f"- Pool fit (group level, e = 15, m = 5): a {FITS['main'][(15, 5)][0]:+.4f}, b_events {FITS['main'][(15, 5)][1]:.4f}, b_crowd {FITS['main'][(15, 5)][2]:.4f}; "
         f"address level: a {FITS['identity'][(15, 5)][0]:+.4f}, b_events {FITS['identity'][(15, 5)][1]:.4f}, b_crowd {FITS['identity'][(15, 5)][2]:.4f}.", "",
         "## Sensitivity checks at e = 15, m = 5 (reported, never used to reclassify)", "",
         "| variant | arm | seed anchors | group level (95% CI) | difference vs address (95% CI) | anchors dropped (seed, pool; no earlier group) |", "|---|---|---|---|---|---|"]
    for name, *_ in variants[1:]:
        for arm in ARMS_USED:
            c, dd = res[(name, 15, arm, "adj", 5)], res[(name, "diff", 15, arm, "adj", 5)]
            L.append(f"| {name}{' (deciding)' if (name, arm) == ('main', 'events') else ''} | {arm} | {c['anchors']} | {fmt(c)} | {fmtd(dd)} | {DROPPED[name][0]}, {DROPPED[name][1]} |")
    L += ["", "## Declared grid, deciding configuration (size-adjusted residual)", "",
          "| e | arm | m | address level | group level | difference |", "|---|---|---|---|---|---|"]
    for e in E_GRID:
        for arm in ARMS_USED:
            for m in M_GRID:
                L.append(f"| {e} | {arm} | {m} | {fmt(res[('identity', e, arm, 'adj', m)])} | {fmt(res[('main', e, arm, 'adj', m)])} | {fmtd(res[('main', 'diff', e, arm, 'adj', m)])} |")
    nc = {s: comp_sizes_uncapped([s]) for s in SIGNALS}
    nc["union"] = comp_sizes_uncapped(list(SIGNALS))
    L += ["", "## Groups (counts only)", "",
          "- Edges after the deny-list: " + ", ".join(f"{s} {int((ed['signal'] == s).sum()):,}" for s in SIGNALS) + ".",
          f"- main (cap {CAP}): {dist(labs['main'])}.", f"- nocap: {dist(labs['nocap'])}.",
          "- Components above the cap (count, wallets in them, largest): " + "; ".join(f"{k} {v[0]}, {v[1]:,}, {v[2]:,}" for k, v in nc.items()) + ".",
          *[f"- {s} only (cap {CAP}): {dist(labs[s])}." for s in SIGNALS],
          f"- Earlier buyers (distinct wallets) of the {len(pl15)} seed anchors at e = 15: {prof_k[0]:,}, share in a multi-wallet group {prof_k[1]:.1%}, mean log group size {prof_k[2]:.3f}; "
          f"of their matched placebos: {prof_p[0]:,}, {prof_p[1]:.1%}, {prof_p[2]:.3f}.",
          "- The 10 groups that recur (m = 5) on the most e = 15 anchors (main grouping; size, anchors): " + "; ".join(f"{int(s)}, {int(n)}" for s, n in zip(top["size"], top["n_anchors"])) + ".", "",
          f"**Follow-up log:** `followup_results/followup_log.csv` holds {n_log} tests in total (the multiplicity denominator for these follow-ups; no significance claim is made).", "",
          "## How to read this", "",
          "- Only the deciding variant classifies the outcome; everything else is a sensitivity check. The own-group-excluded row sits beside it because a seed wallet's own linked wallets "
          "would otherwise count as 'rotation'.",
          "- Groups are wallets connected by public funder, bundle or transfer links after the deny-list; they are a proxy for common control, not proof, and say nothing about any person. "
          "Rotation through wallets that no public signal links is not measured here."]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    if not args.no_log:
        for a_, k_ in pending:
            explog.log_test(*a_, path=LOG_PATH, **k_)
    print("\n".join(L))


if __name__ == "__main__":
    main()
