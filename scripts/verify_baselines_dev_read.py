"""Independent check of scripts/baselines_dev_read.py (decision D41; pattern of scripts/verify_pnl.py). Development window only.

Recomputes, in plain pandas/numpy from the definitions in docs/EVAL_SPEC.md 6.2 (not from the script's SQL, and without importing wallet_linking.eval.pairsets), and compares:
  1. Wallet profiles of every sampled wallet from the PnL rows of the window (first buy in the window, a swap, not a token creator): activity = swap trades, size = median ln(SOL spent)
     over the tokens with spend above zero; eligibility (at least 5 swap trades, not deny-listed).
  2. The standard deviations used by AS0, recomputed over ALL eligible wallets of the primary variant (floor 5, deny-list applied).
  3. The A0, S0 and AS0 scores of sampled positive and negative pairs against the saved values.
  4. The pair sets are the SAME as those of the B0 read (saved pair tables of both scripts hold identical pairs), so the two reads are directly comparable.
  5. The primary rows (10:1) of the log: AUC by the rank formula, average precision and recall at 1% false-positive rate for A0, S0 and AS0, recomputed from the saved pair table.
Boundary: the PnL table is verified by scripts/verify_pnl.py; labels and the negatives' properties are verified by scripts/verify_b0_dev_read.py for the same pairs; only sampled pairs are
recomputed pair by pair; the 100:1, sensitivity and paired-difference rows are not recomputed here. Produce the intermediates with:  python scripts/baselines_dev_read.py --no-log --out <tmp>

Usage: python scripts/verify_baselines_dev_read.py [--sample 300]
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

FLOOR, WINDOW = 5, "dev"
SIGNALS = ["funder", "transfer", "bundle", "swap"]
NAMES = {"a0": "A0 activity only", "s0": "S0 size only", "as0": "AS0 activity and size"}
FAILS: list[str] = []


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def auc(pos, neg):
    allv = np.r_[pos, neg]
    order = np.argsort(allv, kind="mergesort")
    ranks = np.empty(len(allv))
    sv = allv[order]
    i = 0
    while i < len(sv):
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
    tp, fp = np.cumsum(ys), np.cumsum(1 - ys)
    t = np.r_[ss[1:] != ss[:-1], True]
    prec, rec = tp[t] / (tp[t] + fp[t]), tp[t] / ys.sum()
    return float(np.sum(np.diff(np.r_[0, rec]) * prec))


def main() -> None:
    ap_ = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap_.add_argument("--sample", type=int, default=300)
    args = ap_.parse_args()
    D = config.REPO_ROOT / "data" / "derived"
    a, b = splits.bounds(WINDOW)
    con = duckdb.connect()
    load = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    pairs, wal, sdt = load("verify_base_pairs.parquet"), load("verify_base_wallets.parquet"), load("verify_base_sd.parquet")
    b0p, b0w = load("verify_b0_pairs.parquet"), load("verify_b0_wallets.parquet")
    wmap = dict(zip(wal["wid"], wal["wallet"]))
    deny = {r[0] for r in con.execute(f"select wallet from read_parquet('{(D / f'denylist_{WINDOW}.parquet').as_posix()}')").fetchall()}
    pnl = (D / "wallet_token_pnl_pre.parquet").as_posix()
    last = {}
    with open(explog.LOG_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["script"] == "baselines_dev_read.py" and row["test"] == "baseline_read":
                pr = json.loads(row["params"])
                if pr["variant"] == "f5" and pr["ratio"] == 10:
                    last[(pr["signal"], pr["score"])] = json.loads(row["result"])

    # ---- 2. standard deviations over all eligible wallets (own aggregation of the PnL rows) ----------------------------------------------------
    allw = con.execute(f"""select wallet, sum(n_swaps) act, median(ln(sol_spent)) filter (where sol_spent > 0) size from read_parquet('{pnl}')
                           where first_buy_key is not null and n_swaps > 0 and not is_dev and first_buy_ts >= {a} and first_buy_ts < {b} group by wallet""").df()
    el = allw[(allw["act"] >= FLOOR) & ~allw["wallet"].isin(deny)]
    sd_a, sd_m = float(np.std(np.log(el["act"].to_numpy(float)))), float(np.nanstd(el["size"].to_numpy(float)))
    check(abs(sd_a - sdt["sd_ln_act"][0]) < 1e-9 and abs(sd_m - sdt["sd_size"][0]) < 1e-9,
          f"standard deviations over {len(el):,} eligible wallets recomputed: ln activity {sd_a:.4f}, median ln spend {sd_m:.4f}")
    prof = allw.set_index("wallet")

    # ---- 1 and 3. sampled pairs --------------------------------------------------------------------------------------------------------------
    rng = np.random.default_rng(41)
    pick = [g.iloc[rng.choice(len(g), min(args.sample, len(g)), replace=False)] for _, g in pairs.groupby(["signal", "label"])]
    S = pd.concat(pick).reset_index(drop=True)
    S["wa"], S["wb"] = S["ia"].map(wmap), S["ib"].map(wmap)
    wl = sorted(set(S["wa"]) | set(S["wb"]))
    bad_el = sum(1 for w in wl if prof.loc[w, "act"] < FLOOR or w in deny)
    check(bad_el == 0, f"all {len(wl):,} sampled wallets are eligible (at least {FLOOR} swap trades in the window, not deny-listed): {bad_el} not")
    bad = 0
    for r in S.itertuples():
        pa, pb = prof.loc[r.wa], prof.loc[r.wb]
        la = np.log(pa["act"]) - np.log(pb["act"])
        ms = pa["size"] - pb["size"]
        a0 = -abs(la)
        s0 = -1e9 if np.isnan(ms) else -abs(ms)
        as0 = -1e9 if np.isnan(ms) else -np.sqrt((la / sd_a) ** 2 + (ms / sd_m) ** 2)
        bad += not (abs(a0 - r.a0) < 1e-9 and abs(s0 - r.s0) < 1e-9 and abs(as0 - r.as0) < 1e-9)
    check(bad == 0, f"A0, S0 and AS0 recomputed from the PnL rows for {len(S):,} sampled pairs ({bad} mismatches)")

    # ---- 4. same pair sets as the B0 read ----------------------------------------------------------------------------------------------------
    def keyset(p, w, label):
        m = dict(zip(w["wid"], w["wallet"]))
        g = p[p["label"] == label]
        return {(sig, min(m[x], m[y]), max(m[x], m[y])) for sig, x, y in zip(g["signal"], g["ia"], g["ib"])}
    same = all(keyset(pairs, wal, lab) == keyset(b0p, b0w, lab) for lab in (0, 1))
    check(same, f"the positive and the 10:1 negative pair sets are identical to those of the B0 read ({len(pairs):,} pairs)")

    # ---- 5. primary rows --------------------------------------------------------------------------------------------------------------------
    nbad = ncmp = 0
    for sig in SIGNALS:
        g = pairs[pairs["signal"] == sig]
        pos, neg = g[g["label"] == 1], g[g["label"] == 0]
        for col, name in NAMES.items():
            lg = last.get((sig, name))
            ps_, ns_ = pos[col].to_numpy(float), neg[col].to_numpy(float)
            thr = np.quantile(ns_, 0.99)
            mine = (auc(ps_, ns_), ap(ps_, ns_), float((ps_ > thr).mean()))
            ncmp += 1
            if lg is None or not (abs(mine[0] - lg["auc"]) < 6e-5 and abs(mine[1] - lg["auprc"]) < 6e-5 and abs(mine[2] - lg["recall_at_1pct_fpr"]) < 6e-5):
                nbad += 1
                print(f"     mismatch {sig} {name}: recomputed {mine} vs logged {None if lg is None else (lg['auc'], lg['auprc'], lg['recall_at_1pct_fpr'])}")
    check(ncmp > 0 and nbad == 0, f"{ncmp} logged primary rows (10:1) recomputed from the saved pair table with an independent AUC, average precision and recall ({nbad} mismatches)")

    print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
