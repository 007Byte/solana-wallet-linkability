"""B0 first development read (RQ-a; decision D39; definition in docs/EVAL_SPEC.md 6.1 and docs/PREREGISTRATION.md). DEVELOPMENT WINDOW ONLY; EXPLORATORY.

Question: does early-buyer co-occurrence beyond a permutation null (B0: K = 10 first buyers, at least 3 shared tokens, no fitted parameters) separate wallet pairs linked by
an independent on-chain signal (funder, transfer, bundle; swap as the labelled case) from hard negatives (co-trader pairs: same token, first buys within 30 s, in no edge of
any signal), and does it beat the naive shared-token count and activity level alone? B0 uses no edge signal as input, so this is a behaviour-only (configuration C)
result. Positives are pairs linked by a public signal, not proven same-owner (proxy). A statistical relationship at tier 3, never a verdict about a person.

Design: eligible wallets = at least FLOOR swap trades in the window (primary 5; sensitivity 1, 3, 10), not deny-listed (and not template-flagged in the template variant), no token
creator rows. Positives per signal: pairs with an edge built point-in-time for the window, both wallets eligible, random cap CAP_POS per signal. Negatives: co-trader pairs drawn
by matching rows inside the same token and the same 30-second bucket (two bucket offsets), unlinked by every signal; 10:1 and 100:1 against the positives, stratified by the
activity decile of the less active wallet. Scores: B0 z, the naive shared-token count (the bar), and activity level only. Metrics: AUC, AUPRC at the stated ratio, recall at 1%
false-positive rate, coverage. AUC intervals (primary variant): bootstrap over connected components of the positive pairs (the token-cluster bootstrap of the spec is for the
confirmatory runs; stated deviation). Every test is logged in results/exploration_log.csv; verified by scripts/verify_b0_dev_read.py.

    python scripts/b0_dev_read.py [--no-log] [--out FILE]
"""
import argparse
import sys
import time
import zlib
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.stats import rankdata
from sklearn.metrics import average_precision_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_data import load_pickle   # noqa: E402

from wallet_linking import config                 # noqa: E402
from wallet_linking.eval import explog, matching, splits   # noqa: E402
from wallet_linking.signals import edges          # noqa: E402

WINDOW = "dev"
PRIMARY = {"floor": 5, "template": False, "K": 10, "s_min": 3}
FLOORS, KS, S_MINS = [1, 3, 5, 10], [5, 10, 20], [2, 3, 5]
SIGNALS = ["funder", "transfer", "bundle", "swap"]    # swap is the labelled case
RATIOS = [10, 100]
CAP_POS, BOOT = 10_000, 200
SEED = 20261009
T0 = time.time()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def auc_rank(pos: np.ndarray, neg: np.ndarray) -> float:
    r = rankdata(np.r_[pos, neg])
    return float((r[: len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def metrics(pos: np.ndarray, neg: np.ndarray) -> dict:
    y = np.r_[np.ones(len(pos)), np.zeros(len(neg))]
    sc = np.r_[pos, neg]
    thr = np.quantile(neg, 0.99)
    return {"auc": auc_rank(pos, neg), "auprc": float(average_precision_score(y, sc)), "recall_at_1pct_fpr": float((pos > thr).mean()), "n_pos": len(pos), "n_neg": len(neg)}


def boot_auc(pos: np.ndarray, neg: np.ndarray, comp: np.ndarray, seed: int) -> tuple[float, float]:
    rng = np.random.default_rng(seed)
    groups = pd.Series(np.arange(len(pos))).groupby(comp).apply(np.asarray).tolist()
    vals = []
    for _ in range(BOOT):
        pick = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        vals.append(auc_rank(pos[pick], neg[rng.integers(0, len(neg), len(neg))]))
    return float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "results" / "b0_dev_read.md")
    args = ap.parse_args()
    record = (lambda *a, **k: None) if args.no_log else explog.log_test
    D = config.REPO_ROOT / "data" / "derived"
    raw = config.raw_dir()
    a, b = splits.bounds(WINDOW)
    ba = splits.as_builder_args(WINDOW)

    con = duckdb.connect()
    con.execute(f"set memory_limit='10GB'; set temp_directory='{(config.REPO_ROOT / 'data' / 'tmp').as_posix()}'; set threads=4; set preserve_insertion_order=false")
    pnl = (D / "wallet_token_pnl_pre.parquet").as_posix()
    deny = {r[0] for r in con.execute(f"select wallet from read_parquet('{(D / f'denylist_{WINDOW}.parquet').as_posix()}')").fetchall()}
    tpl = {r[0] for r in con.execute(f"select wallet from read_parquet('{(D / f'templates_{WINDOW}.parquet').as_posix()}') where flagged").fetchall()}
    con.register("deny_df", pd.DataFrame({"wallet": sorted(deny)}))
    con.register("tpl_df", pd.DataFrame({"wallet": sorted(tpl)}))
    # wallet-token table: ranks among non-creator buyers of the token inside the window; n = buyers
    con.execute(f"""create table wt0 as select p.wallet, p.mint, p.first_buy_ts ts, p.first_buy_key fk, p.n_swaps ns from read_parquet('{pnl}') p
                    where p.first_buy_key is not null and p.n_swaps > 0 and not p.is_dev and p.first_buy_ts >= {a} and p.first_buy_ts < {b}""")
    con.execute("create table wd as select wallet, row_number() over (order by wallet) wid from (select distinct wallet from wt0)")
    con.execute("""create table wt as select d.wid, w.mint, w.ts, w.ns, row_number() over (partition by w.mint order by w.fk, d.wid) er, count(*) over (partition by w.mint) n
                   from wt0 w join wd d using (wallet)""")
    con.execute("create table act as select wid, sum(ns) act, count(*) tokens from wt group by wid")
    n_rows = con.execute("select count(*) from wt").fetchone()[0]
    log(f"{n_rows:,} wallet-token rows, {con.execute('select count(*) from wd').fetchone()[0]:,} wallets in the {WINDOW} window")

    # point-in-time edges for the window, mapped to the window's wallet ids (normalised pairs)
    pre = (config.parquet_dir() / "pre_migration_tx").as_posix() + "/*.parquet"
    b2s = load_pickle(raw / "bundle" / "bundle2sig_filtered.pkl")
    b2s_df = pd.DataFrame([(str(bb), sg) for bb, sigs in b2s.items() for sg in sigs], columns=["bundle", "sig"])
    ex = [x.strip() for x in (raw / "bundle" / "exchange_account.txt").read_text().splitlines() if x.strip()]
    edges.build_window_edges(con, pre, b2s_df, ex, (raw / "bundle" / "first_sig_signer.jsonl").as_posix(), ba["after_ts"], ba["until_ts"], 20, 100)
    for s in SIGNALS:
        con.execute(f"""create table ee_{s} as select least(x.wid, y.wid) ia, greatest(x.wid, y.wid) ib from e_{s} t join wal wx on wx.id = t.a join wal wy on wy.id = t.b
                        join wd x on x.wallet = wx.wallet join wd y on y.wallet = wy.wallet""")
        log(f"{s}: {con.execute(f'select count(*) from ee_{s}').fetchone()[0]:,} window edges with both wallets seen in the window's token rows")
    anyk_sql = " union ".join(f"select ia * 4294967296 + ib k from ee_{s}" for s in SIGNALS)
    con.execute("create table anyk as " + anyk_sql)

    def variant(floor: int, template: bool):
        tag = f"f{floor}{'t' if template else ''}"
        excl = "select wallet from deny_df" + (" union select wallet from tpl_df" if template else "")
        con.execute(f"""create or replace table elig as select a.wid, a.act from act a join wd d using (wid) where a.act >= {floor} and d.wallet not in ({excl})""")
        n_el = con.execute("select count(*) from elig").fetchone()[0]
        el = con.execute("select wid, act from elig").fetchnumpy()
        act = np.zeros(int(con.execute("select max(wid) from wd").fetchone()[0]) + 1)
        act[el["wid"]] = el["act"]
        cuts = np.quantile(el["act"], np.linspace(0.1, 0.9, 9))
        # negatives pool: co-trader pairs inside one token and one 30-second bucket (two offsets), unlinked by every signal
        con.execute("create or replace table nrows as select wt.wid, wt.mint, wt.ts from wt join elig using (wid)")
        parts = []
        for off in (0, 15):
            parts.append(f"""select min(wid) ia, max(wid) ib from (select wid, mint, (ts + {off}) // 30 bkt,
                              ((row_number() over (partition by mint, (ts + {off}) // 30 order by hash(wid, mint, {SEED + off})) - 1) // 2) pg from nrows)
                             group by mint, bkt, pg having count(*) = 2""")
        con.execute(f"create or replace table npool as select distinct ia, ib from ({' union all '.join(parts)}) where ia * 4294967296 + ib not in (select k from anyk)")
        pool = con.execute("select ia, ib from npool").fetchnumpy()
        pool = np.c_[pool["ia"], pool["ib"]]
        pool = pool[np.lexsort((pool[:, 1], pool[:, 0]))]   # fixed order: the SQL result order is not deterministic
        pos = {}
        for s in SIGNALS:
            p = con.execute(f"select e.ia, e.ib from ee_{s} e join elig x on x.wid = e.ia join elig y on y.wid = e.ib").fetchnumpy()
            p = np.c_[p["ia"], p["ib"]]
            p = p[np.lexsort((p[:, 1], p[:, 0]))]
            n_all = len(p)
            if len(p) > CAP_POS:
                p = p[np.random.default_rng(matching.cell_seed("b0pos", tag, s)).choice(len(p), CAP_POS, replace=False)]
            pos[s] = (p, n_all)
        return tag, n_el, act, cuts, pool, pos

    def decile(pairs, act, cuts):
        return np.digitize(np.minimum(act[pairs[:, 0]], act[pairs[:, 1]]), cuts)

    def sample_negatives(pos_pairs, pool, act, cuts, ratio, seed):
        dp, dn = decile(pos_pairs, act, cuts), decile(pool, act, cuts)
        rng = np.random.default_rng(seed)
        out, short = [], 0
        for d in range(10):
            need = ratio * int((dp == d).sum())
            idx = np.nonzero(dn == d)[0]
            if need == 0:
                continue
            if len(idx) < need:
                short += need - len(idx)
                take = idx
            else:
                take = rng.choice(idx, need, replace=False)
            out.append(pool[take])
        return np.vstack(out), short

    def stats(pairs, K):
        con.register("pp", pd.DataFrame({"pid": np.arange(len(pairs)), "ia": pairs[:, 0], "ib": pairs[:, 1]}))
        r = con.execute(f"""select p.pid, count(*) s, sum((a.er <= {K} and b.er <= {K})::int) c,
                              sum(case when a.n <= {K} then 1.0 else {K} * ({K} - 1.0) / (a.n * (a.n - 1.0)) end) e,
                              sum(case when a.n <= {K} then 0.0 else ({K} * ({K} - 1.0) / (a.n * (a.n - 1.0))) * (1 - {K} * ({K} - 1.0) / (a.n * (a.n - 1.0))) end) v
                            from pp p join wt a on a.wid = p.ia join wt b on b.mint = a.mint and b.wid = p.ib group by p.pid""").fetchnumpy()
        con.unregister("pp")
        s = np.zeros(len(pairs)); c = np.zeros(len(pairs)); e = np.zeros(len(pairs)); v = np.zeros(len(pairs))
        s[r["pid"]], c[r["pid"]], e[r["pid"]], v[r["pid"]] = r["s"], r["c"], r["e"], r["v"]
        return s, c, e, v

    def b0_z(s, c, e, v, s_min):
        z = np.full(len(s), -1e9)
        ok = (s >= s_min) & (v > 0)
        z[ok] = np.round((c[ok] - e[ok]) / np.sqrt(v[ok]), 9)   # sums are aggregated in a thread-dependent order: scores equal to 1e-9 are ties
        return z, ok

    L = ["# B0 first development read (RQ-a; development window; EXPLORATORY)", "",
         "Generated by `scripts/b0_dev_read.py` (decision D39; definition `docs/EVAL_SPEC.md` 6.1, written before this run). **Development window only; validation and the locked test were not touched.** "
         "Counts, rates and pseudonymous aggregates only. **Proxy**: positives are wallet pairs linked by a public on-chain signal, not proven same-owner. B0 uses no edge signal as input "
         "(behaviour only). Swap is the labelled small case (D24) and is never pooled. Negatives are hard co-trader pairs (same token, first buys within the same 30-second bucket, in no edge of any signal) "
         f"stratified by the activity decile of the less active wallet; positives are capped at {CAP_POS:,} per signal (random, seeded). Intervals (primary variant): bootstrap over connected components of the positive pairs "
         "(the token-cluster bootstrap of the spec is for the confirmatory runs). Not corrected for the number of variants.", ""]
    saved = []   # pair-level table of the primary variant for the verify script
    FP = []      # fingerprints of the pair sets (reproducibility check)

    def run_variant(tag, n_el, act, cuts, pool, pos, K, s_min, ratios, primary, note):
        res = {}
        for s in SIGNALS:
            p, n_all = pos[s]
            if len(p) < 30:
                L.append(f"- {tag}, {s}: only {len(p)} linked pairs among eligible wallets; not evaluated.")
                continue
            sp = stats(p, K)
            zp, okp = b0_z(*sp, s_min)
            g = coo_matrix((np.ones(len(p)), (p[:, 0], p[:, 1])), shape=(int(p.max()) + 1,) * 2)
            comp = connected_components(g, directed=False)[1][p[:, 0]]
            for r_ in ratios:
                neg, short = sample_negatives(p, pool, act, cuts, r_, matching.cell_seed("b0neg", tag, s, r_))
                sn = stats(neg, K)
                FP.append(f"{tag} {s} {r_}:1 K={K} pos {zlib.crc32(np.ascontiguousarray(p).tobytes()):08x} neg {zlib.crc32(np.ascontiguousarray(neg[np.lexsort((neg[:, 1], neg[:, 0]))]).tobytes()):08x}")
                zn, okn = b0_z(*sn, s_min)
                scores = {"B0 z": (zp, zn), "naive shared-token count": (sp[0], sn[0]),
                          "activity level only": (-np.abs(np.log(act[p[:, 0]]) - np.log(act[p[:, 1]])), -np.abs(np.log(act[neg[:, 0]]) - np.log(act[neg[:, 1]])))}
                for name, (ps_, ns_) in scores.items():
                    m = metrics(np.asarray(ps_, float), np.asarray(ns_, float))
                    ci = boot_auc(np.asarray(ps_, float), np.asarray(ns_, float), comp, matching.cell_seed("b0boot", tag, s, r_, name)) if primary else (float("nan"), float("nan"))
                    row = {**m, "ci_lo": ci[0], "ci_hi": ci[1], "coverage_pos": float(okp.mean()), "coverage_neg": float(okn.mean()), "shortage": int(short), "pos_available": n_all, "eligible": n_el}
                    res[(s, r_, name)] = row
                    record("b0_dev_read.py", WINDOW, "b0_read", {"variant": tag, "K": K, "s_min": s_min, "signal": s, "ratio": r_, "score": name},
                           {k: (round(v_, 4) if isinstance(v_, float) else v_) for k, v_ in row.items()})
                if primary and K == PRIMARY["K"] and s_min == PRIMARY["s_min"]:
                    for lab, arr, sc in ((1, p, sp), (0, neg, sn)):
                        if r_ == RATIOS[0]:   # positives once, 10:1 negatives
                            saved.append(pd.DataFrame({"signal": s, "ratio": r_ if lab == 0 else 0, "label": lab, "ia": arr[:, 0], "ib": arr[:, 1], "s": sc[0], "c": sc[1], "e": sc[2], "v": sc[3]}))
        return res

    def table(res, title):
        L.extend(["", f"### {title}", "", "| signal | ratio | score | AUC (95% CI) | AUPRC | recall at 1% FPR | pairs (pos / neg) | coverage (pos / neg) |", "|---|---|---|---|---|---|---|---|"])
        for (s, r_, name), v_ in res.items():
            ci = f" ({v_['ci_lo']:.3f}, {v_['ci_hi']:.3f})" if v_["ci_lo"] == v_["ci_lo"] else ""
            L.append(f"| {s}{' (labelled case)' if s == 'swap' else ''} | {r_}:1 | {name} | {v_['auc']:.3f}{ci} | {v_['auprc']:.3f} | {v_['recall_at_1pct_fpr']:.3f} | {v_['n_pos']:,} / {v_['n_neg']:,} | "
                     f"{v_['coverage_pos']:.1%} / {v_['coverage_neg']:.1%} |")

    # ---- primary variant, with K and s_min sensitivities ----------------------------------------------------------------------------------------
    tag, n_el, act, cuts, pool, pos = variant(PRIMARY["floor"], False)
    L += [f"## Primary: floor {PRIMARY['floor']}, K = {PRIMARY['K']}, s_min = {PRIMARY['s_min']}, deny-list applied, template filter off", "",
          f"{n_el:,} eligible wallets; negative pool {len(pool):,} unlinked co-trader pairs; positives available (before the cap): "
          + ", ".join(f"{s} {pos[s][1]:,}" for s in SIGNALS) + "."]
    table(run_variant(tag, n_el, act, cuts, pool, pos, PRIMARY["K"], PRIMARY["s_min"], RATIOS, True, ""), "Primary results")
    log("primary variant done")
    for K in (5, 20):
        table(run_variant(tag, n_el, act, cuts, pool, pos, K, PRIMARY["s_min"], [10], False, ""), f"Sensitivity: K = {K} (10:1 only; AUC intervals not computed)")
    for sm in (2, 5):
        table(run_variant(tag, n_el, act, cuts, pool, pos, PRIMARY["K"], sm, [10], False, ""), f"Sensitivity: s_min = {sm} (10:1 only; AUC intervals not computed)")
    log("K and s_min sensitivities done")
    con.register("saved_df", pd.concat(saved))
    con.execute(f"copy (select * from saved_df) to '{(D / 'verify_b0_pairs.parquet').as_posix()}' (format parquet)")
    con.execute(f"copy (select wid, wallet from wd where wid in (select ia from saved_df union select ib from saved_df)) to '{(D / 'verify_b0_wallets.parquet').as_posix()}' (format parquet)")

    # ---- floor and template sensitivities (K and s_min primary; 10:1) -------------------------------------------------------------------------------
    for floor, template in ((1, False), (3, False), (10, False), (5, True)):
        tg, n_e, ac, cu, po, ps = variant(floor, template)
        L += ["", f"## Sensitivity: floor {floor}{', template filter on' if template else ''}", "",
              f"{n_e:,} eligible wallets; negative pool {len(po):,}; positives available: " + ", ".join(f"{s} {ps[s][1]:,}" for s in SIGNALS) + "."]
        table(run_variant(tg, n_e, ac, cu, po, ps, PRIMARY["K"], PRIMARY["s_min"], [10], False, ""), f"floor {floor}{' + template filter' if template else ''} (10:1)")
        log(f"variant {tg} done")
    L += ["", "## Pair-set fingerprints (CRC32 of the sorted pair arrays; identical across replays)", "", "```", *FP, "```"]
    L += ["", f"**Exploration log:** `results/exploration_log.csv` holds {explog.count()} tests in total.", "",
          "## How to read this", "",
          "- The bar is the naive shared-token count: B0 earns its place only if its AUC (and AUPRC) are clearly above it against the same hard negatives. Co-trader negatives share early entries by construction, so B0 has to separate co-activity from linkage.",
          "- AUC 0.5 is chance. AUPRC depends on the ratio (10:1 or 100:1 negatives per positive); compare it with the prevalence 1/11 and 1/101. Coverage is the share of pairs with a defined B0 score (at least 3 shared tokens); undefined pairs are ranked last.",
          "- Linked wallets are often one operator's bots; a high B0 score is a statistical relationship at tier 3, not evidence about an owner. Intervals resample clusters of positives only and are optimistic for the dependent pairs inside large clusters.",
          "- Exploratory, development window, no parameter of B0 was tuned; the confirmatory evaluation of RQ-a (choose on validation, locked test once) needs its own protocol."]
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
