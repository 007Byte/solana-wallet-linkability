"""Independent check of the pair features (E-027; docs/PAIR_FEATURES_SPEC.md with Amendment 1; pattern of scripts/verify_pnl.py). Development window only.

Recomputes, in plain Python/pandas from the spec's definitions (NOT from eval/pairfeatures.py and without its SQL), and compares with the saved feature table:
  1. P01 to P30 for a random sample of pairs (positives and negatives of every signal), from the PnL rows of the window: the wallet-token table (first buy in the window, a swap, not a token
     creator; entry rank among the buyers of each token by first-buy key with ties by wallet address; buyers n), the wallet profile (activity, tokens, median ln SOL spent, its IQR, share sold,
     median ln(1 + holding time), median entry percentile, the 24-bin hour histogram), the shared tokens with the qualifying token excluded, and the swap-trade block slots of every sampled
     wallet taken from the RAW trade rows. Compared with a tolerance of 1e-9 (NaN equal to NaN).
  2. The leakage matrix: for every configuration and label, the feature set equals an independently written matrix of the spec (section 5).
  3. Edge indicators G01 to G04: a positive has its own signal's indicator set, a negative has none; G05 and G06 for every allowed-signal variant recomputed from the saved eligible-wallet
     edge lists (the edge builders themselves are verified by scripts/verify_edges.py and the lookahead audit).
  4. Symmetric rule facts: the qualifying token is excluded for every pair that has a shared token within 30 s, and for no other pair.
Boundary: the PnL table is verified by scripts/verify_pnl.py; only sampled pairs are recomputed pair by pair. Produce the intermediates with: python scripts/pair_features_dev_read.py --no-log --out <tmp>

Usage: python scripts/verify_pair_features.py [--sample 60]
"""
import argparse
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from wallet_linking import config
from wallet_linking.eval import pairfeatures as pf
from wallet_linking.eval import splits

K, S_MIN = 10, 3
SIGNALS = ["funder", "transfer", "bundle", "swap"]
FAILS: list[str] = []


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def expected_features(config_name: str, label: str) -> set:
    """The leakage matrix of the spec, written out independently of eval/pairfeatures.py."""
    beh = {"ACT": ["P01", "P02", "P03", "P04"], "SIZE": ["P05", "P06", "P07", "P08", "P09"], "STYLE": ["P10", "P11", "P12"], "OVERLAP": ["P13", "P14", "P15", "P16"], "TOD": ["P29", "P30"]}
    mech = {"TIMING": [f"P{i}" for i in range(17, 22)], "LEADLAG": ["P22", "P23"], "SLOT": ["P24", "P25"], "EARLY": ["P26", "P27", "P28"]}
    keep = {f for v in beh.values() for f in v}
    labels = {"A": {label}, "C": {label}, "B_tier1": {"swap", "transfer", "funder"}, "B_bundle": {"bundle", "swap", "transfer", "funder"}}[config_name]
    if not labels & {"swap", "bundle"}:
        keep |= {f for v in mech.values() for f in v}
    if config_name == "C":
        return keep
    allowed = {"A": [s for s in SIGNALS if s != label], "B_tier1": ["bundle"], "B_bundle": []}[config_name]
    gmap = {"funder": "G01", "transfer": "G02", "bundle": "G03", "swap": "G04"}
    return keep | {gmap[s] for s in allowed} | ({"G05", "G06"} if allowed else set())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", type=int, default=60)
    ap.add_argument("--window", choices=["dev", "val"], default="dev")
    ap.add_argument("--floor", type=int, default=5, help="variant of E-030 (primary 5)")
    ap.add_argument("--template", action="store_true", help="variant of E-030 (primary: off)")
    args = ap.parse_args()
    vtag = "" if (args.floor == 5 and not args.template) else f"_f{args.floor}{'t' if args.template else ''}"
    WINDOW, suf = args.window, vtag + ("" if args.window == "dev" else "_val")
    D = config.REPO_ROOT / "data" / "derived"
    a, b = splits.bounds(WINDOW)
    con = duckdb.connect()
    load = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    M, wal, sdt, edges_df = load(f"verify_pf_pairs{suf}.parquet"), load(f"verify_pf_wallets{suf}.parquet"), load(f"verify_pf_sd{suf}.parquet"), load(f"verify_pf_edges{suf}.parquet")
    wmap = dict(zip(wal["wid"], wal["wallet"]))
    sd_a, sd_m = float(sdt["sd_ln_act"][0]), float(sdt["sd_size"][0])
    pnl = (D / "wallet_token_pnl_pre.parquet").as_posix()
    pre = (config.parquet_dir() / "pre_migration_tx").as_posix() + "/*.parquet"

    # ---- 2. leakage matrix ------------------------------------------------------------------------------------------------------------------
    bad = 0
    for cfg, labels in (("A", SIGNALS), ("C", SIGNALS), ("B_tier1", ["x"]), ("B_bundle", ["x"])):
        for lab in labels:
            bad += set(pf.feature_set(cfg, lab)) != expected_features(cfg, lab)
    check(bad == 0, f"the feature sets of all configurations and labels equal the independently written leakage matrix ({bad} mismatches)")

    # ---- 3a. edge indicators -----------------------------------------------------------------------------------------------------------------
    gmap = {"funder": "G01", "transfer": "G02", "bundle": "G03", "swap": "G04"}
    pos_bad = sum(int((M[(M["signal"] == s) & (M["label"] == 1)][g] != 1).sum()) for s, g in gmap.items())
    neg_bad = int((M[M["label"] == 0][list(gmap.values())].sum(axis=1) > 0).sum())
    check(pos_bad == 0 and neg_bad == 0, f"every positive carries its own signal's edge indicator ({pos_bad} not) and no negative carries any ({neg_bad} do)")

    # ---- sample -----------------------------------------------------------------------------------------------------------------------------
    rng = np.random.default_rng(44)
    S = pd.concat([g.iloc[rng.choice(len(g), min(args.sample, len(g)), replace=False)] for _, g in M.groupby(["signal", "label"])]).reset_index(drop=True)
    S["wa"], S["wb"] = S["ia"].map(wmap), S["ib"].map(wmap)
    wl = sorted(set(S["wa"]) | set(S["wb"]))
    wlist = ",".join(repr(w) for w in wl)

    # ---- 1. features from the PnL rows and the raw trades ----------------------------------------------------------------------------------
    rows = con.execute(f"""select wallet, mint, first_buy_ts ts, first_buy_key fk, n_swaps ns, sol_spent ss, last_sell_ts ls from read_parquet('{pnl}')
                           where wallet in ({wlist}) and first_buy_key is not null and n_swaps > 0 and not is_dev and first_buy_ts >= {a} and first_buy_ts < {b}""").df()
    mints = sorted(rows["mint"].unique())
    allr = con.execute(f"""select mint, wallet, first_buy_key fk from read_parquet('{pnl}')
                           where first_buy_key is not null and n_swaps > 0 and not is_dev and first_buy_ts >= {a} and first_buy_ts < {b} and mint in ({','.join(repr(m) for m in mints)})""").df()
    allr = allr.sort_values(["mint", "fk", "wallet"], kind="mergesort")
    allr["er"] = allr.groupby("mint").cumcount() + 1
    allr["n"] = allr.groupby("mint")["wallet"].transform("size")
    rank = {(r.wallet, r.mint): (r.er, r.n) for r in allr.itertuples()}
    rows["er"] = [rank[(w, m)][0] for w, m in zip(rows["wallet"], rows["mint"])]
    rows["n"] = [rank[(w, m)][1] for w, m in zip(rows["wallet"], rows["mint"])]
    big_n = float(con.execute(f"select count(distinct mint) from read_parquet('{pnl}') where first_buy_key is not null and n_swaps > 0 and not is_dev and first_buy_ts >= {a} and first_buy_ts < {b}").fetchone()[0])
    slot_rows = con.execute(f"""with t as (select unnest(map_keys(trader_map)) wallet, block_slot from read_parquet('{pre}') where type in ('swap', 'mint&swap') and timestamp >= {a} and timestamp < {b})
                                select distinct wallet, block_slot from t where wallet in ({wlist})""").df()
    slots = {w: set(g["block_slot"]) for w, g in slot_rows.groupby("wallet")}
    prof = {}
    for w, g in rows.groupby("wallet"):
        sp = g["ss"].to_numpy(float)
        ls = np.log(sp[sp > 0])
        sold = g["ls"].notna() & (g["ls"] >= g["ts"])
        hold = np.log1p((g["ls"] - g["ts"])[sold].to_numpy(float))
        hist = np.zeros(24)
        for t in g["ts"]:
            hist[(int(t) % 86400) // 3600] += 1
        prof[w] = {"act": float(g["ns"].sum()), "tokens": len(g), "m": float(np.median(ls)) if len(ls) else np.nan,
                   "iqr": float(np.quantile(ls, 0.75) - np.quantile(ls, 0.25)) if len(ls) else np.nan, "sold": float(sold.mean()), "hold": float(np.median(hold)) if len(hold) else 0.0,
                   "entp": float(np.median((g["er"] - 1.0) / g["n"])), "hist": hist / hist.sum(), "tok": {r.mint: (r.ts, r.er, r.n) for r in g.itertuples()}}

    def qf(n):
        return 1.0 if n <= K else K * (K - 1.0) / (n * (n - 1.0))

    def js(p, q):
        m = 0.5 * (p + q)
        kl = lambda x, y: float(np.sum(np.where(x > 0, x * np.log2(x / np.where(y > 0, y, 1)), 0.0)))
        return 0.5 * kl(p, m) + 0.5 * kl(q, m)

    bad_feat, bad_excl, n_excl_expected = 0, 0, 0
    for r in S.itertuples():
        A, B = prof[r.wa], prof[r.wb]
        sh = [m for m in A["tok"] if m in B["tok"]]
        info = [(m, A["tok"][m][0], B["tok"][m][0], A["tok"][m][1], B["tok"][m][1], A["tok"][m][2]) for m in sh]
        near = sorted([(min(ta, tb), m) for (m, ta, tb, _, _, _) in info if abs(ta - tb) < 30])
        excl = near[0][1] if near else None
        n_excl_expected += excl is not None
        bad_excl += (excl is not None) != (r.qualifying_excluded > 0)
        Sp = [x for x in info if x[0] != excl]
        s = len(Sp)
        ta_n, tb_n = A["tokens"] - (excl is not None), B["tokens"] - (excl is not None)
        la, lb = np.log(A["act"]), np.log(B["act"])
        e_ov = ta_n * tb_n / big_n
        var_ov = ta_n * tb_n * (big_n - ta_n) * (big_n - tb_n) / (big_n ** 2 * (big_n - 1.0)) if ta_n > 0 and tb_n > 0 else 0.0
        c = sum(1 for (_, _, _, ea, eb, _) in Sp if ea <= K and eb <= K)
        ex = sum(qf(x[5]) for x in Sp)
        va = sum(qf(x[5]) * (1 - qf(x[5])) for x in Sp)
        dts = [abs(x[1] - x[2]) for x in Sp]
        ok = s >= S_MIN
        first_a = sum(1 for x in Sp if x[1] < x[2])
        first_b = sum(1 for x in Sp if x[2] < x[1])
        f = first_a / (first_a + first_b) if first_a + first_b > 0 else np.nan
        lead_med = np.nan
        if ok and first_a + first_b > 0 and f != 0.5:
            leader_first = [abs(x[1] - x[2]) for x in Sp if (x[1] < x[2] if f > 0.5 else x[2] < x[1])]
            lead_med = float(np.median(leader_first))
        sa, sb = slots.get(r.wa, set()), slots.get(r.wb, set())
        exp_b = {x + d for x in sb for d in range(-2, 3)}
        exp_a = {x + d for x in sa for d in range(-2, 3)}
        dot = float(np.dot(A["hist"], B["hist"]))
        den = float(np.sqrt(np.dot(A["hist"], A["hist"]) * np.dot(B["hist"], B["hist"])))
        exp = {
            "P01": abs(la - lb), "P02": min(la, lb), "P03": max(la, lb), "P04": abs(np.log(A["tokens"]) - np.log(B["tokens"])),
            "P05": abs(A["m"] - B["m"]), "P06": min(A["m"], B["m"]), "P07": max(A["m"], B["m"]), "P08": abs(A["iqr"] - B["iqr"]),
            "P09": float(np.sqrt(((la - lb) / sd_a) ** 2 + ((A["m"] - B["m"]) / sd_m) ** 2)),
            "P10": abs(A["hold"] - B["hold"]), "P11": abs(A["sold"] - B["sold"]), "P12": abs(A["entp"] - B["entp"]),
            "P13": float(s), "P14": s / max(ta_n + tb_n - s, 1.0), "P15": s / max(min(ta_n, tb_n), 1.0),
            "P16": (s - e_ov) / np.sqrt(var_ov) if var_ov > 0 else np.nan,
            "P17": float(np.mean([d <= 1 for d in dts])) if ok else np.nan, "P18": float(np.mean([d <= 5 for d in dts])) if ok else np.nan,
            "P19": float(np.mean([d <= 30 for d in dts])) if ok else np.nan, "P20": float(np.median(dts)) if ok else np.nan,
            "P21": float(np.median(np.log1p(dts))) if ok else np.nan,
            "P22": max(f, 1 - f) if ok and first_a + first_b > 0 else np.nan, "P23": lead_med if ok and first_a + first_b > 0 else np.nan,
            "P24": len(sa & sb) / min(len(sa), len(sb)) if sa and sb else np.nan,
            "P25": 0.5 * (len(sa & exp_b) / len(sa) + len(sb & exp_a) / len(sb)) if sa and sb else np.nan,
            "P26": round((c - ex) / np.sqrt(va), 9) if ok and va > 0 else np.nan, "P27": float(c), "P28": float(ex),
            "P29": dot / den if den > 0 else np.nan, "P30": js(A["hist"], B["hist"]),
        }
        for k_, v_ in exp.items():
            got = getattr(r, k_)
            if not ((np.isnan(v_) and np.isnan(got)) or abs(v_ - got) < 1e-9):
                bad_feat += 1
                if bad_feat <= 5:
                    print(f"     mismatch {k_}: recomputed {v_} saved {got}")
    check(bad_feat == 0, f"P01 to P30 recomputed from the PnL rows and the raw trades for {len(S):,} sampled pairs ({bad_feat} mismatching values)")
    check(bad_excl == 0, f"the qualifying token is excluded exactly for the pairs that have a shared token within 30 s ({n_excl_expected} of {len(S)} sampled pairs; {bad_excl} disagreements)")

    # ---- 3b. G05 and G06 from the saved eligible-wallet edge lists ---------------------------------------------------------------------------
    adj = {}
    for sg, g in edges_df.groupby("signal"):
        d = {}
        for x, y in zip(g["ia"], g["ib"]):
            d.setdefault(int(x), set()).add(int(y))
            d.setdefault(int(y), set()).add(int(x))
        adj[sg] = d
    variants = {f"A_{s}": [t for t in SIGNALS if t != s] for s in SIGNALS}
    variants["B_tier1"] = ["bundle"]
    bad_g = 0
    for name, allowed in variants.items():
        nb = {}
        for sg in allowed:
            for u, vs in adj.get(sg, {}).items():
                nb.setdefault(u, set()).update(vs)
        for r in S.itertuples():
            u, v = int(r.ia), int(r.ib)
            common = (nb.get(u, set()) & nb.get(v, set())) - {u, v}
            direct = v in nb.get(u, set())
            g6 = 1.0 if direct else (2.0 if common else 3.0)
            bad_g += not (getattr(r, f"G05__{name}") == len(common) and getattr(r, f"G06__{name}") == g6)
    check(bad_g == 0, f"G05 and G06 recomputed from the edge lists for {len(variants)} allowed-signal variants and {len(S):,} sampled pairs ({bad_g} mismatches)")

    print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
