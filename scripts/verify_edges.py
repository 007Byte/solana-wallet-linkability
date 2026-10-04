"""Independent check of the edge tables written by scripts/signal_gate.py (data/derived/edges_*.parquet).

Forward: pairs rebuilt from raw trade rows must all be present in the edge table.
Reverse: sampled edges must be justified by a raw trade row (or bundle). Funder pairs are recomputed exactly
from first_sig_signer.jsonl.

Usage: python scripts/verify_edges.py [--sample 1000]
"""
import argparse
import itertools
import random
import time

import duckdb
import pandas as pd

from wallet_linking import config
from validate_data import load_pickle

MAX_ROW = 20
MAX_TIGHT = 100


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sample", type=int, default=1000)
    ap.add_argument("--skip-bundle-reverse", action="store_true", help="skip the slow (about 24 min) reverse bundle check")
    args = ap.parse_args()
    d = config.REPO_ROOT / "data" / "derived"
    raw = config.raw_dir()
    pre = (config.parquet_dir() / "pre_migration_tx").as_posix() + "/*.parquet"
    post = (config.parquet_dir() / "post_migration_tx_1hour").as_posix() + "/*.parquet"
    con = duckdb.connect()
    con.execute(f"set memory_limit='8GB'; set preserve_insertion_order=false; set threads=4")
    wid = {w: i for w, i in con.execute(f"select wallet, id from read_parquet('{(d / 'wallet_ids.parquet').as_posix()}')").fetchall()}
    name = {i: w for w, i in wid.items()}
    key = lambda x, y: min(x, y) * 4294967296 + max(x, y)
    edges = {nm: set(r[0] for r in con.execute(f"select k from read_parquet('{(d / f'edges_{nm}.parquet').as_posix()}')").fetchall())
             for nm in ("funder", "bundle", "swap", "transfer")}
    rng = random.Random(3)
    bad_total = 0

    t0 = time.time()

    def report(label, ok, total, extra=""):
        nonlocal bad_total
        bad_total += total - ok
        print(f"[{'PASS' if ok == total else 'FAIL'}] {label}: {ok:,}/{total:,} {extra} ({time.time() - t0:.0f}s)", flush=True)

    # ---- funder: exact recomputation
    fs = pd.read_json(raw / "bundle" / "first_sig_signer.jsonl", lines=True)[["account", "signer"]].dropna().drop_duplicates()
    ex = {x.strip() for x in (raw / "bundle" / "exchange_account.txt").read_text().splitlines() if x.strip()}
    sz = fs.groupby("signer").size()
    tight = sz[(sz >= 2) & (sz <= MAX_TIGHT)].index
    tight = [s for s in tight if s not in ex]
    sub = fs[fs.signer.isin(set(tight))]
    pairs = set()
    for _, g in sub.groupby("signer"):
        ids = sorted(wid[a] for a in g.account if a in wid)
        pairs.update(key(x, y) for x, y in itertools.combinations(ids, 2))
    multi_signer = int((fs.groupby("account").size() > 1).sum())
    report("funder: pair set recomputed from first_sig_signer.jsonl equals the edge table", int(pairs == edges["funder"]), 1,
           f"({len(pairs):,} vs {len(edges['funder']):,} pairs; accounts with >1 signer: {multi_signer})")

    def sample_rows(stage, where, n):
        # sample AFTER filtering; `where ... using sample` would sample first and then filter, leaving a handful of rows
        return con.execute(f"select trader_map from (select trader_map from read_parquet('{stage}') where {where}) using sample {n} rows").fetchall()

    # ---- swap and transfer: forward (raw rows -> edges)
    for nm, where_pre, where_post in (
            ("swap", f"type in ('swap','mint&swap') and cardinality(trader_map) between 2 and {MAX_ROW}", f"cardinality(trader_map) between 2 and {MAX_ROW}"),
            ("transfer", f"type = 'transfer' and cardinality(trader_map) between 2 and {MAX_ROW}", None)):
        rows = sample_rows(pre, where_pre, args.sample)
        if where_post:
            rows += sample_rows(post, where_post, args.sample)
        tot = ok = 0
        for (tm,) in rows:
            ids = [wid[w] for w in (tm["key"] if isinstance(tm, dict) and "key" in tm else tm)]
            for x, y in itertools.combinations(sorted(ids), 2):
                tot += 1
                ok += key(x, y) in edges[nm]
        report(f"{nm}: every pair from {len(rows):,} sampled raw rows is an edge", ok, tot)

        # reverse: sampled edges must come from a raw row containing both wallets
        sample = rng.sample(sorted(edges[nm]), min(args.sample // 2, len(edges[nm])))
        A = [name[k // 4294967296] for k in sample]
        B = [name[k % 4294967296] for k in sample]
        found = set()
        for stage, where in ((pre, where_pre), (post, where_post)):
            if where is None:
                continue
            print(f"   scanning {'pre' if stage == pre else 'post'} for {nm} reverse check ({time.time() - t0:.0f}s)", flush=True)
            q = con.execute(f"select map_keys(trader_map) from read_parquet('{stage}') where {where} "
                            f"and list_has_any(map_keys(trader_map), $1) and list_has_any(map_keys(trader_map), $2)", [A, B]).fetchall()
            wanted = {key(wid[a], wid[b]) for a, b in zip(A, B)}
            for (ks,) in q:
                for x, y in itertools.combinations(sorted(wid[w] for w in ks), 2):
                    if key(x, y) in wanted:
                        found.add(key(x, y))
        report(f"{nm}: sampled edges are each justified by a raw row", len(found & set(sample)), len(set(sample)))

    print(f"   bundle checks ({time.time() - t0:.0f}s)", flush=True)
    # ---- bundle: forward from the pickle through raw rows, reverse from sampled edges
    b2s = load_pickle(raw / "bundle" / "bundle2sig_filtered.pkl")
    sig2b = {s: str(b) for b, sigs in b2s.items() for s in sigs}
    bundles = rng.sample(sorted(b2s), 2000)
    sigs = sorted({s for b in bundles for s in b2s[b]})
    con.register("sg1", pd.DataFrame({"s": sigs}))
    rows = con.execute(f"select signature, map_keys(trader_map) from read_parquet('{pre}') where signature in (select s from sg1) "
                       f"union all select signature, map_keys(trader_map) from read_parquet('{post}') where signature in (select s from sg1)").fetchall()
    members: dict[str, set[int]] = {}
    for sg, ks in rows:
        members.setdefault(sig2b[sg], set()).update(wid[w] for w in ks)
    tot = ok = skipped = 0
    for b, ids in members.items():
        if len(ids) > MAX_ROW:
            skipped += 1
            continue
        for x, y in itertools.combinations(sorted(ids), 2):
            tot += 1
            ok += key(x, y) in edges["bundle"]
    report(f"bundle: every pair inside {len(members):,} sampled bundles is an edge", ok, tot, f"({skipped} bundles skipped as >{MAX_ROW} wallets)")

    if args.skip_bundle_reverse:
        print("[SKIP] bundle reverse check (--skip-bundle-reverse)")
        print("\nALL PASS (bundle reverse skipped)" if bad_total == 0 else f"\n{bad_total} FAILURES")
        return
    sample = rng.sample(sorted(edges["bundle"]), min(args.sample // 2, len(edges["bundle"])))
    wallets = sorted({name[k // 4294967296] for k in sample} | {name[k % 4294967296] for k in sample})
    con.register("sgall", pd.DataFrame({"s": sorted(sig2b)}))
    rows = con.execute(f"select signature, trader_keys from (select signature, map_keys(trader_map) trader_keys from read_parquet('{pre}') where signature in (select s from sgall)) "
                       f"where list_has_any(trader_keys, $1) "
                       f"union all select signature, trader_keys from (select signature, map_keys(trader_map) trader_keys from read_parquet('{post}') where signature in (select s from sgall)) "
                       f"where list_has_any(trader_keys, $1)", [wallets]).fetchall()
    wb: dict[int, set[str]] = {}
    for sg, ks in rows:
        for w in ks:
            wb.setdefault(wid[w], set()).add(sig2b[sg])
    ok = sum(1 for k in sample if wb.get(k // 4294967296, set()) & wb.get(k % 4294967296, set()))
    report("bundle: sampled edges share a bundle in the raw rows", ok, len(sample))
    print("\nALL PASS" if bad_total == 0 else f"\n{bad_total} FAILURES")


if __name__ == "__main__":
    main()
