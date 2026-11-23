"""Independent check of the RQ-a locked-test preparation (E-033; scripts/rqa_test_prep.py). Locked-test window, LABELS AND COUNTS ONLY: nothing here reads or computes a score.

Without the producing code (the wallet-token rows are read straight from the PnL table):
  1. wallet ids are rebuilt (distinct wallets of the window, sorted, numbered from 1) and equal the saved dictionary;
  2. for every one of the 8 declared variants and 4 signals the eligible wallets (activity floor, deny-list, template flag), the positives available (window edges with both wallets eligible), the positives used
     (the 10,000 cap) and the 10:1 negative count (10 x used, shortfall 0) equal the logged counts;
  3. for the primary variant: the saved positives are a subset of the signal's edges between eligible wallets, the capped counts are right, the co-trading positives are recounted by a plain join on the PnL rows,
     a sample of the negatives are co-traders at offset 0 or 15 (same token, same 30-second bucket), in no window edge of any signal, both wallets eligible, and the negatives per activity decile equal 10 x the
     positives per decile (the stratification);
  4. the small-cell rule and family size are recomputed from the logged counts; the logged input checksums equal freshly computed sha256 values.
`--selftest` corrupts copies of the inputs (drops positives, plants a linked pair among the negatives, edits a logged count) and requires the checks to FAIL.
Not covered: the construction of the window edges (their own verifiers: verify_edges.py, the lookahead audit), the seeded choice of capped positives and sampled negatives beyond the properties above, the negatives of the seven non-primary variants (counts only).

    python scripts/verify_rqa_test_prep.py [--selftest]
"""
import csv
import hashlib
from pathlib import Path
import json
import sys

import duckdb
import numpy as np
import pandas as pd

from wallet_linking import config
from wallet_linking.eval import explog, splits

SIGNALS = ["funder", "transfer", "bundle", "swap"]
FAILS: list[str] = []
SAMPLE = 3000
K = 4294967296


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def sha(path) -> str:
    """sha256 of the file. Text files are hashed on their LINE-ENDING
    NORMALISED content (W2-52), so a value computed on Windows reproduces on
    macOS and Linux; binary files are hashed on raw bytes."""
    data = Path(path).read_bytes()
    if Path(path).suffix.lower() in {".md", ".csv", ".txt", ".json", ".py",
                                      ".yml", ".yaml", ".cfg", ".toml"}:
        data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(data).hexdigest()


def load_log():
    counts, rule, sums = {}, None, None
    with open(explog.RQA_TEST_PREP_LOG_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["script"] != "rqa_test_prep.py":
                continue
            p, r = json.loads(row["params"]), json.loads(row["result"])
            if row["test"] == "pair_counts":
                counts[(p["variant"], p["signal"])] = r
            elif row["test"] == "small_cell_rule":
                rule = r
            elif row["test"] == "input_checksums":
                sums = r
    return counts, rule, sums


def run_checks(con, T: pd.DataFrame, edges: pd.DataFrame, counts: dict, rule: dict, sums: dict, W: pd.DataFrame, D, full: bool) -> None:
    a, b = splits.bounds("test")
    deny = {x[0] for x in con.execute(f"select wallet from read_parquet('{(D / 'denylist_test.parquet').as_posix()}')").fetchall()}
    tpl = {x[0] for x in con.execute(f"select wallet from read_parquet('{(D / 'templates_test.parquet').as_posix()}') where flagged").fetchall()}
    # 1. wallet ids from the PnL rows
    pnl = (D / "wallet_token_pnl_pre.parquet").as_posix()
    con.execute(f"""create or replace table r as select wallet, mint, first_buy_ts ts, n_swaps ns from read_parquet('{pnl}')
                    where first_buy_key is not null and n_swaps > 0 and not is_dev and first_buy_ts >= {a} and first_buy_ts < {b}""")
    con.execute("create or replace table wd as select wallet, row_number() over (order by wallet) wid from (select distinct wallet from r)")
    mine = con.execute("select wid, wallet from wd order by wid").df()
    check(len(mine) == len(W) and (mine["wid"].to_numpy() == W.sort_values("wid")["wid"].to_numpy()).all() and (mine["wallet"].to_numpy() == W.sort_values("wid")["wallet"].to_numpy()).all(),
          f"wallet dictionary rebuilt from the PnL rows equals the saved one ({len(mine):,} wallets)")
    con.execute("create or replace table act as select wallet, sum(ns) a from r group by wallet")
    A = con.execute("select d.wid, d.wallet, a.a from act a join wd d using (wallet)").df()
    wid_wallet = A.set_index("wid")["wallet"]
    ek = {s: set((edges[edges["signal"] == s]["ia"].to_numpy(np.int64) * K + edges[edges["signal"] == s]["ib"].to_numpy(np.int64)).tolist()) for s in SIGNALS}
    anyk = set().union(*ek.values())
    # 2. all variants: eligible, available, used, 10:1 negative count
    bad = 0
    n_v = 0
    for floor in (1, 3, 5, 10):
        for t in (False, True):
            name = f"floor {floor}, template {'on' if t else 'off'}"
            el = A[(A["a"] >= floor) & ~A["wallet"].isin(deny) & (~A["wallet"].isin(tpl) if t else True)]
            eset = set(el["wid"].tolist())
            for s in SIGNALS:
                av = sum(1 for k in ek[s] if (k // K) in eset and (k % K) in eset)
                lg = counts[(name, s)]
                used = min(av, 10_000)
                bad += lg["eligible_wallets"] != len(el) or lg["positives_available"] != av or lg["positives_used"] != used
                bad += lg["short_10to1"] == 0 and lg["negatives_10to1"] != 10 * used
                bad += lg["restricted_positives"] > lg["positives_used"]
                n_v += 1
    check(bad == 0, f"eligible wallets, positives available, positives used and 10:1 negative counts recomputed for {n_v} (variant, signal) cells ({bad} mismatches)")
    # 3. primary variant
    el = A[(A["a"] >= 5) & ~A["wallet"].isin(deny)]
    eset = set(el["wid"].tolist())
    act = np.zeros(int(A["wid"].max()) + 1)
    act[el["wid"].to_numpy()] = el["a"].to_numpy()
    cuts = np.quantile(el["a"].to_numpy(), np.linspace(0.1, 0.9, 9))
    dec = lambda ia, ib: np.digitize(np.minimum(act[ia], act[ib]), cuts)
    bad_sub = bad_cnt = bad_res = bad_strat = bad_neg = bad_elig = bad_edge = 0
    for s in SIGNALS:
        P = T[(T["signal"] == s) & (T["label"] == 1)]
        N = T[(T["signal"] == s) & (T["label"] == 0)]
        pk = set((P["ia"].to_numpy(np.int64) * K + P["ib"].to_numpy(np.int64)).tolist())
        avail = {k for k in ek[s] if (k // K) in eset and (k % K) in eset}
        bad_sub += not pk <= avail
        bad_cnt += len(P) != min(len(avail), 10_000) or len(pk) != len(P) or counts[("floor 5, template off", s)]["positives_used"] != len(P)
        con.register("rp", P[["ia", "ib"]])
        con.register("wdi", pd.DataFrame({"wid": mine["wid"], "wallet": mine["wallet"]}))
        res = con.execute("""select count(*) from rp p join wdi x on x.wid = p.ia join wdi y on y.wid = p.ib
                             where exists (select 1 from r a join r b on a.mint = b.mint where a.wallet = x.wallet and b.wallet = y.wallet and abs(a.ts - b.ts) < 30)""").fetchone()[0]
        bad_res += res != counts[("floor 5, template off", s)]["restricted_positives"]
        dp = np.bincount(dec(P["ia"].to_numpy(), P["ib"].to_numpy()), minlength=10)
        dn = np.bincount(dec(N["ia"].to_numpy(), N["ib"].to_numpy()), minlength=10)
        bad_strat += int((dn != 10 * dp).any()) if counts[("floor 5, template off", s)]["short_10to1"] == 0 else 0
        nk = N["ia"].to_numpy(np.int64) * K + N["ib"].to_numpy(np.int64)
        bad_edge += sum(int(k) in anyk for k in nk)
        bad_elig += int(sum((int(k // K) not in eset) or (int(k % K) not in eset) for k in nk))
        pick = N.iloc[np.random.default_rng(7).choice(len(N), min(SAMPLE, len(N)), replace=False)]
        con.register("pk", pick[["ia", "ib"]])
        ok = con.execute("""select count(*) from pk p join wdi x on x.wid = p.ia join wdi y on y.wid = p.ib
                            where exists (select 1 from r a join r b on a.mint = b.mint where a.wallet = x.wallet and b.wallet = y.wallet
                                          and (((a.ts + 0) // 30 = (b.ts + 0) // 30) or ((a.ts + 15) // 30 = (b.ts + 15) // 30)))""").fetchone()[0]
        bad_neg += len(pick) - ok
    check(bad_sub == 0, "the saved positives of every signal are edges of that signal between eligible wallets")
    check(bad_cnt == 0, "positives used = min(available, 10,000), no duplicates, equal to the logged counts")
    check(bad_res == 0, "co-trading positives recounted by a plain join on the PnL rows equal the logged counts")
    check(bad_strat == 0, "negatives per activity decile equal 10 x the positives per decile (stratification), every signal")
    check(bad_edge == 0 and bad_elig == 0, f"no negative is in an edge of any signal ({bad_edge}); all negatives have both wallets eligible ({bad_elig} violations)")
    check(bad_neg == 0, f"a sample of the negatives (up to {SAMPLE:,} per signal): both wallets first bought a common token in one 30-second bucket at offset 0 or 15 ({bad_neg} do not)")
    # 4. rule and checksums
    prim = {s: counts[("floor 5, template off", s)] for s in ("funder", "transfer", "bundle")}
    mine_rule = {s: bool(prim[s]["positives_used"] >= 1000 and prim[s]["restricted_positives"] >= 500) for s in prim}
    check(mine_rule == rule["in_family"] and rule["family_size"] == 3 * sum(mine_rule.values()), f"small-cell rule and family size recomputed ({sum(mine_rule.values()) * 3} of 9 cells)")
    if full:
        files = [D / "wallet_token_pnl_pre.parquet", D / "denylist_test.parquet", D / "templates_test.parquet"] + [D / f"edges_{s}.parquet" for s in SIGNALS] + [config.REPO_ROOT / "results" / "model_val_read.md"]
        check(all(sums.get(p.name) == sha(p) for p in files), "the logged sha256 checksums of the inputs equal freshly computed values")


def main() -> None:
    selftest = "--selftest" in sys.argv
    D = config.REPO_ROOT / "data" / "derived"
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    T, E, W = rd("verify_rqa_test_prep_pairs.parquet"), rd("verify_rqa_test_prep_edges.parquet"), rd("verify_rqa_test_prep_wallets.parquet")
    counts, rule, sums = load_log()
    if not selftest:
        run_checks(con, T, E, counts, rule, sums, W, D, True)
        print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
        sys.exit(1 if FAILS else 0)
    # self-test: each corruption must be caught by at least one check
    cases = {}
    t1 = T.drop(T[(T["signal"] == "funder") & (T["label"] == 1)].index[:10])
    cases["10 funder positives dropped"] = (t1, E, counts, rule)
    linked = E[E["signal"] == "transfer"].iloc[0]
    t2 = T.copy()
    idx = t2[(t2["signal"] == "bundle") & (t2["label"] == 0)].index[0]
    t2.loc[idx, ["ia", "ib"]] = [int(linked["ia"]), int(linked["ib"])]
    cases["a linked pair planted among the bundle negatives"] = (t2, E, counts, rule)
    c3 = {k: dict(v) for k, v in counts.items()}
    c3[("floor 5, template off", "transfer")]["restricted_positives"] += 1
    cases["a logged restricted count off by one"] = (T, E, c3, rule)
    t4 = T.copy()
    ii = t4[(t4["signal"] == "funder") & (t4["label"] == 0)].index[:50]
    t4.loc[ii, "ib"] = t4.loc[ii, "ia"].to_numpy() + 1
    cases["50 funder negatives replaced by arbitrary pairs"] = (t4, E, counts, rule)
    for name, (t, e, c, r) in cases.items():
        FAILS.clear()
        import io, contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                run_checks(con, t, e, c, r, sums, W, D, False)
            except Exception as ex:      # an exception is also a detection
                FAILS.append(f"exception {type(ex).__name__}")
        print(("DETECTED " if FAILS else "MISSED   ") + name + (f" ({len(FAILS)} check(s) failed)" if FAILS else ""))
        if not FAILS:
            sys.exit(1)
    print("\nSELFTEST PASSED: every corruption was detected")


if __name__ == "__main__":
    main()
