"""Independent check of scripts/b0_dev_read.py (decision D39; pattern of scripts/verify_pnl.py). Development window only.

Recomputes, in plain Python/pandas from the definitions in docs/EVAL_SPEC.md 6.1 (not from the script's SQL, and without importing baselines/b0.py), and compares:
  1. B0 statistics of sampled pairs (positives of every signal and 10:1 negatives): the wallet-token table is rebuilt from the saved PnL rows of the window (first buy in the
     window, a swap, not a token creator; entry rank among the buyers of the token by first-buy key; n = buyers); shared tokens s, co-early count c, expectation E and variance V
     are recomputed pair by pair against the saved values.
  2. Eligibility of every sampled wallet (at least 5 swap trades in the window, not deny-listed).
  3. Labels from the raw sources: sampled swap and transfer positives appear in a raw multi-wallet row inside the window (2 to 20 wallets); bundle positives share a bundle of at most
     20 wallets; funder positives share a non-exchange first signer in a cluster of 2 to 100 wallets first seen before the window end. Sampled negatives share a token with first buys
     in the same 30-second bucket (offset 0 or 15) and are in NO such relationship.
  4. The primary-variant metrics (AUC by the rank formula, average precision, recall at 1% false-positive rate, coverage) are recomputed from the saved pair table and compared with
     the logged rows (10:1; the 100:1 negatives are not saved).
Boundary: the PnL table is verified by scripts/verify_pnl.py and the edge builders by scripts/verify_edges.py and the lookahead audit; only sampled pairs are recomputed pair by
pair; the 100:1 and sensitivity rows are covered by the same code path but not recomputed here.   5. The coverage diagnostic of scripts/b0_covered_only.py (the bare 'score defined' AUC, the AUC among defined pairs, medians, early-early shares) is recomputed the same way.
Produce the intermediates with:  python scripts/b0_dev_read.py --no-log --out <tmp>

Usage: python scripts/verify_b0_dev_read.py [--sample 150]
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_data import load_pickle   # noqa: E402

from wallet_linking import config          # noqa: E402
from wallet_linking.eval import explog, splits   # noqa: E402

K, S_MIN, FLOOR, WINDOW = 10, 3, 5, "dev"
SIGNALS = ["funder", "transfer", "bundle", "swap"]
FAILS: list[str] = []


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", type=int, default=150)
    args = ap.parse_args()
    D = config.REPO_ROOT / "data" / "derived"
    raw = config.raw_dir()
    a, b = splits.bounds(WINDOW)
    ba = splits.as_builder_args(WINDOW)
    con = duckdb.connect()
    saved = con.execute(f"select * from read_parquet('{(D / 'verify_b0_pairs.parquet').as_posix()}')").df()
    wmap = dict(con.execute(f"select wid, wallet from read_parquet('{(D / 'verify_b0_wallets.parquet').as_posix()}')").fetchall())
    deny = {r[0] for r in con.execute(f"select wallet from read_parquet('{(D / f'denylist_{WINDOW}.parquet').as_posix()}')").fetchall()}
    rng = np.random.default_rng(31)
    pick = []
    for (sig, lab), g in saved.groupby(["signal", "label"]):
        pick.append(g.iloc[rng.choice(len(g), min(args.sample, len(g)), replace=False)])
    S = pd.concat(pick).reset_index(drop=True)
    S["wa"], S["wb"] = S["ia"].map(wmap), S["ib"].map(wmap)
    wallets = sorted(set(S["wa"]) | set(S["wb"]))
    wl = ",".join(repr(w) for w in wallets)
    pnl = (D / "wallet_token_pnl_pre.parquet").as_posix()

    # ---- 1 and 2. B0 statistics and eligibility from the PnL rows -----------------------------------------------------------------------------
    rows = con.execute(f"""select wallet, mint, first_buy_ts ts, first_buy_key fk, n_swaps ns from read_parquet('{pnl}')
                           where wallet in ({wl}) and first_buy_key is not null and n_swaps > 0 and not is_dev and first_buy_ts >= {a} and first_buy_ts < {b}""").df()
    act = rows.groupby("wallet")["ns"].sum().to_dict()
    mints = sorted(rows["mint"].unique())
    allr = con.execute(f"""select mint, wallet, first_buy_key fk from read_parquet('{pnl}')
                           where first_buy_key is not null and n_swaps > 0 and not is_dev and first_buy_ts >= {a} and first_buy_ts < {b}
                             and mint in ({','.join(repr(m) for m in mints)})""").df()
    allr = allr.sort_values(["mint", "fk", "wallet"], kind="mergesort")
    allr["er"] = allr.groupby("mint").cumcount() + 1   # ties (same transaction) broken by wallet address, as in the spec
    allr["n"] = allr.groupby("mint")["wallet"].transform("size")
    info = {(r.wallet, r.mint): (r.er, r.n) for r in allr.itertuples()}
    tok_of = {w: set(g["mint"]) for w, g in rows.groupby("wallet")}
    ts_of = {(r.wallet, r.mint): r.ts for r in rows.itertuples()}
    bad = 0
    for r in S.itertuples():
        sh = tok_of.get(r.wa, set()) & tok_of.get(r.wb, set())
        c = 0
        e = v = 0.0
        for m in sh:
            era, n = info[(r.wa, m)]
            erb, _ = info[(r.wb, m)]
            q = 1.0 if n <= K else K * (K - 1.0) / (n * (n - 1.0))
            c += (era <= K and erb <= K)
            e += q
            v += q * (1 - q)
        bad += not (len(sh) == r.s and c == r.c and abs(e - r.e) < 1e-9 and abs(v - r.v) < 1e-9)
    check(bad == 0, f"s, c, E and V recomputed from the PnL rows for {len(S):,} sampled pairs ({bad} mismatches)")
    bad = sum(1 for w in wallets if act.get(w, 0) < FLOOR or w in deny)
    check(bad == 0, f"all {len(wallets):,} sampled wallets are eligible (at least {FLOOR} swap trades in the window, not deny-listed): {bad} not")

    # ---- 3. labels from the raw sources -------------------------------------------------------------------------------------------------------
    pre = (config.parquet_dir() / "pre_migration_tx").as_posix() + "/*.parquet"
    S["lo"] = S[["wa", "wb"]].min(axis=1)
    S["hi"] = S[["wa", "wb"]].max(axis=1)
    con.register("samp", pd.DataFrame({"wallet": wallets}))
    # rows are paired only for sampled wallets (the pair set is restricted to them)
    def pairs_from_rows(typ):
        q = f"""with r as (select row_number() over () rid, map_keys(trader_map) ks from read_parquet('{pre}')
                           where type in {typ} and cardinality(trader_map) between 2 and 20 and timestamp > {ba['after_ts']} and timestamp <= {ba['until_ts']}),
                     u as (select rid, unnest(ks) wallet from r)
                select distinct least(x.wallet, y.wallet) lo, greatest(x.wallet, y.wallet) hi from u x join u y on x.rid = y.rid and x.wallet < y.wallet
                where x.wallet in (select wallet from samp) and y.wallet in (select wallet from samp)"""
        return set(map(tuple, con.execute(q).fetchall()))
    link = {"swap": pairs_from_rows("('swap', 'mint&swap')"), "transfer": pairs_from_rows("('transfer')")}
    b2s = load_pickle(raw / "bundle" / "bundle2sig_filtered.pkl")
    b2s_df = pd.DataFrame([(str(bb), sg) for bb, sigs in b2s.items() for sg in sigs], columns=["bundle", "sig"])
    con.register("b2s", b2s_df)
    bw = con.execute(f"""select distinct b.bundle, w.wallet from (select signature, unnest(map_keys(trader_map)) wallet from read_parquet('{pre}')
                           where signature in (select sig from b2s) and timestamp > {ba['after_ts']} and timestamp <= {ba['until_ts']}) w join b2s b on b.sig = w.signature""").df()
    sizes = bw.groupby("bundle").size()
    bw = bw[bw["bundle"].isin(sizes[sizes <= 20].index)]
    bsets = {bd: sorted(g["wallet"]) for bd, g in bw[bw["wallet"].isin(wallets)].groupby("bundle")}
    bl = set()
    for ws in bsets.values():
        bl |= {(x, y) for i, x in enumerate(ws) for y in ws[i + 1:]}
    link["bundle"] = bl
    ex = [x.strip() for x in (raw / "bundle" / "exchange_account.txt").read_text().splitlines() if x.strip()]
    con.register("exs", pd.DataFrame({"signer": ex}))
    jl = (raw / "bundle" / "first_sig_signer.jsonl").as_posix()
    fw = con.execute(f"""with f as (select distinct account, signer from read_json('{jl}', format='newline_delimited') where account is not null and signer is not null),
                              seen as (select wallet, min(ts) first_ts from (select unnest(map_keys(trader_map)) wallet, timestamp ts from read_parquet('{pre}')) group by wallet),
                              fw as (select f.account wallet, f.signer from f join seen s on s.wallet = f.account and s.first_ts <= {ba['until_ts']}),
                              cl as (select signer, count(*) n from fw group by 1 having count(*) between 2 and 100 and signer not in (select signer from exs))
                         select a.wallet, a.signer from fw a join cl using (signer) where a.wallet in (select wallet from samp)""").df()
    fl = set()
    for sg, g in fw.groupby("signer"):
        ws = sorted(g["wallet"])
        fl |= {(x, y) for i, x in enumerate(ws) for y in ws[i + 1:]}
    link["funder"] = fl
    anylink = set().union(*link.values())
    bad_pos = bad_neg = bad_co = 0
    for r in S.itertuples():
        key = (r.lo, r.hi)
        if r.label == 1:
            bad_pos += key not in link[r.signal]
        else:
            bad_neg += key in anylink
            ok = False
            for m in tok_of.get(r.wa, set()) & tok_of.get(r.wb, set()):
                ta, tb = ts_of[(r.wa, m)], ts_of[(r.wb, m)]
                if any((ta + off) // 30 == (tb + off) // 30 for off in (0, 15)):
                    ok = True
                    break
            bad_co += not ok
    n_pos, n_neg = int((S["label"] == 1).sum()), int((S["label"] == 0).sum())
    check(bad_pos == 0, f"{n_pos} sampled positives are linked by their signal in the raw sources ({bad_pos} not)")
    check(bad_neg == 0, f"{n_neg} sampled negatives are in no swap, transfer, bundle or funder relationship within the sampled wallets ({bad_neg} are)")
    check(bad_co == 0, f"{n_neg} sampled negatives share a token with first buys in the same 30-second bucket ({bad_co} do not)")

    # ---- 4. metrics from the saved pair table -------------------------------------------------------------------------------------------------
    last = {}
    with open(explog.LOG_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["script"] == "b0_dev_read.py":
                pr = json.loads(row["params"])
                if pr["variant"] == "f5" and pr["K"] == K and pr["s_min"] == S_MIN and pr["ratio"] == 10:
                    last[(pr["signal"], pr["score"])] = json.loads(row["result"])

    def auc(pos, neg):
        allv = np.r_[pos, neg]
        order = np.argsort(allv, kind="mergesort")
        ranks = np.empty(len(allv))
        sv = allv[order]
        i = 0
        while i < len(sv):   # average ranks over ties
            j = i
            while j + 1 < len(sv) and sv[j + 1] == sv[i]:
                j += 1
            ranks[order[i:j + 1]] = (i + j) / 2 + 1
            i = j + 1
        return (ranks[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))

    def ap(pos, neg):
        y = np.r_[np.ones(len(pos)), np.zeros(len(neg))]
        sc = np.r_[pos, neg]
        o = np.argsort(-sc, kind="mergesort")
        ys, ss = y[o], sc[o]
        tp = np.cumsum(ys)
        fp = np.cumsum(1 - ys)
        last_of_tie = np.r_[ss[1:] != ss[:-1], True]
        prec, rec = tp[last_of_tie] / (tp[last_of_tie] + fp[last_of_tie]), tp[last_of_tie] / ys.sum()
        return float(np.sum(np.diff(np.r_[0, rec]) * prec))

    nbad = ncmp = 0
    for sig in SIGNALS:
        sg = saved[saved["signal"] == sig]
        pos, neg = sg[sg["label"] == 1], sg[sg["label"] == 0]
        if len(pos) < 30:
            continue

        def z(t):
            out = np.full(len(t), -1e9)
            ok = (t["s"].to_numpy() >= S_MIN) & (t["v"].to_numpy() > 0)
            out[ok] = np.round((t["c"].to_numpy()[ok] - t["e"].to_numpy()[ok]) / np.sqrt(t["v"].to_numpy()[ok]), 9)   # scores equal to 1e-9 are ties (as in the script)
            return out, ok
        zp, okp = z(pos)
        zn, okn = z(neg)
        for name, (ps_, ns_) in {"B0 z": (zp, zn), "naive shared-token count": (pos["s"].to_numpy(float), neg["s"].to_numpy(float))}.items():
            lg = last.get((sig, name))
            thr = np.quantile(ns_, 0.99)
            mine = (auc(ps_, ns_), ap(ps_, ns_), float((ps_ > thr).mean()))
            ncmp += 1
            if lg is None or not (abs(mine[0] - lg["auc"]) < 6e-5 and abs(mine[1] - lg["auprc"]) < 6e-5 and abs(mine[2] - lg["recall_at_1pct_fpr"]) < 6e-5):
                nbad += 1
                print(f"     mismatch {sig} {name}: recomputed {mine} vs logged {None if lg is None else (lg['auc'], lg['auprc'], lg['recall_at_1pct_fpr'])}")
            if name == "B0 z" and lg is not None and not (abs(okp.mean() - lg["coverage_pos"]) < 6e-5 and abs(okn.mean() - lg["coverage_neg"]) < 6e-5):
                nbad += 1
                print(f"     coverage mismatch {sig}")
    check(ncmp > 0 and nbad == 0, f"{ncmp} logged primary rows (10:1) recomputed from the saved pair table with an independent AUC, average precision and recall ({nbad} mismatches)")

    # ---- 5. the coverage diagnostic (scripts/b0_covered_only.py): bare 'defined' indicator, AUC among defined pairs, shared-token medians, early-early shares ----------
    cov = {}
    with open(explog.LOG_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["script"] == "b0_covered_only.py":
                cov[json.loads(row["params"])["signal"]] = json.loads(row["result"])
    nbad5 = n5 = 0
    for sig in SIGNALS:
        sg = saved[saved["signal"] == sig]
        pos, neg = sg[sg["label"] == 1], sg[sg["label"] == 0]
        okp = ((pos["s"].to_numpy() >= S_MIN) & (pos["v"].to_numpy() > 0))
        okn = ((neg["s"].to_numpy() >= S_MIN) & (neg["v"].to_numpy() > 0))
        zp = np.round((pos["c"].to_numpy()[okp] - pos["e"].to_numpy()[okp]) / np.sqrt(pos["v"].to_numpy()[okp]), 9)
        zn = np.round((neg["c"].to_numpy()[okn] - neg["e"].to_numpy()[okn]) / np.sqrt(neg["v"].to_numpy()[okn]), 9)
        mine = {"defined_pos": int(okp.sum()), "defined_neg": int(okn.sum()), "auc_defined_indicator": auc(np.where(okp, 1.0, 0.0), np.where(okn, 1.0, 0.0)),
                "auc_b0_defined_only": auc(zp, zn), "auc_naive_defined_only": auc(pos["s"].to_numpy(float)[okp], neg["s"].to_numpy(float)[okn]),
                "median_shared_pos": float(pos["s"].median()), "median_shared_neg": float(neg["s"].median()),
                "early_early_pos": float((pos["c"] > 0).mean()), "early_early_neg": float((neg["c"] > 0).mean())}
        lg = cov.get(sig)
        n5 += 1
        if lg is None or any(abs(mine[k] - lg[k]) > 6e-5 for k in mine):
            nbad5 += 1
            print(f"     coverage diagnostic mismatch {sig}: {mine} vs {lg}")
    check(n5 > 0 and nbad5 == 0, f"the coverage diagnostic of {n5} signals recomputed from the saved pair table ({nbad5} mismatches)")

    print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
