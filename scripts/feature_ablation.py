"""Feature ablation for the behaviour-only linkability results (deny-list and template filter applied; development train, validation test).

Which feature groups carry (a) the transfer to cross-wallet linked pairs and (b) the same-wallet fingerprint?
Design fixed in advance, report-only (nothing is chosen from it): 7 groups; the full model; leave-one-group-out; one-group-only.
Groups are correlated, so leave-one-out understates a group's importance and one-only overstates it; both are shown.
Measures: AUC vs co-trader pairs for funder, transfer and bundle pairs (drop vs the full model with a paired cluster bootstrap), and
same-wallet top-1 / top-10 among 1,000 validation candidates (time halves). Refuses the locked test. Counts and rates only.

The label construction below mirrors scripts/pseudopair_transfer.py (kept separate so that script's verified output cannot change).

    python scripts/feature_ablation.py
"""
import sys
import time
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pseudopair_linkability as ppl          # noqa: E402
import pseudopair_transfer as ppt             # noqa: E402
from validate_data import load_pickle         # noqa: E402

from wallet_linking import config             # noqa: E402
from wallet_linking.baselines import pseudopair as pp   # noqa: E402
from wallet_linking.eval import splits        # noqa: E402
from wallet_linking.signals import edges      # noqa: E402

OUT = config.REPO_ROOT / "results" / "feature_ablation.md"
SEED = 20261009
REPS = 60
CANDIDATES = 1000
GROUPS = {
    "spend": ["log_spend_med", "log_spend_iqr"],
    "entry position": ["entry_pct_med", "entry_top10"],
    "entry delay": ["log_delay_med", "log_delay_iqr"],
    "exit and holding": ["sold_share", "log_hold_med"],
    "swaps per token": ["log_swaps_med"],
    "outcome (return, win share)": ["roi_med", "win_share"],
    "hour of day": [f for f in pp.FEATURES if f.startswith("hour_")],
}
SIGNALS = [("funder", "e_funder"), ("transfer", "e_transfer"), ("bundle", "e_bundle")]
t0 = time.time()


def step(msg):
    print(f"  [{time.time() - t0:5.0f}s] {msg}", flush=True)


def idx_of(names):
    return [pp.FEATURES.index(n) for n in names]


def paired_drop(pos_f, neg_f, pos_a, neg_a, comp, reps=REPS):
    """AUC(full) and AUC(ablated) on identical resamples: returns drop and its 95% interval (resampling clusters of positives, negatives iid)."""
    rng = np.random.default_rng(SEED)
    groups = pd.Series(np.arange(len(pos_f))).groupby(comp).apply(np.asarray).tolist()

    def auc(p, n):
        return roc_auc_score(np.r_[np.ones(len(p)), np.zeros(len(n))], np.r_[p, n])

    base = auc(pos_f, neg_f) - auc(pos_a, neg_a)
    drops = []
    for _ in range(reps):
        pick = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        nb = rng.integers(0, len(neg_f), len(neg_f))
        drops.append(auc(pos_f[pick], neg_f[nb]) - auc(pos_a[pick], neg_a[nb]))
    return base, float(np.percentile(drops, 2.5)), float(np.percentile(drops, 97.5))


def main():
    a, b = splits.bounds("val")
    step("development training data (deny-list and template filter applied)")
    dw, da, db, _ = ppl.prepare("dev", "time", 40)
    keep = ~np.isin(dw, list(ppt.deny_set("dev"))) & ~np.isin(dw, list(ppt.template_set("dev")))
    da, db = da[keep], db[keep]
    med, scale = pp.standardise(np.vstack([da, db]))

    step("validation whole-window profiles")
    rows = ppl.load_rows("val", 40)
    d = rows.copy()
    d["half"] = 0
    feat = pp.behaviour_features(d).droplevel("half")
    keep_v = ~feat.index.isin(list(ppt.deny_set("val"))) & ~feat.index.isin(list(ppt.template_set("val")))
    feat = feat[keep_v]
    wallets = feat.index.to_numpy()
    z0 = (feat.to_numpy(float) - med) / scale
    step(f"{len(wallets):,} eligible validation wallets")

    pre = (config.parquet_dir() / "pre_migration_tx").as_posix() + "/*.parquet"
    raw = config.raw_dir()
    con = duckdb.connect()
    tmp = config.REPO_ROOT / "data" / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    con.execute(f"set memory_limit='8GB'; set temp_directory='{tmp.as_posix()}'; set preserve_insertion_order=false; set threads=4")
    args = splits.as_builder_args("val")
    b2s = load_pickle(raw / "bundle" / "bundle2sig_filtered.pkl")
    df = pd.DataFrame([(str(bb), sg) for bb, sigs in b2s.items() for sg in sigs], columns=["bundle", "sig"])
    ex = [x.strip() for x in (raw / "bundle" / "exchange_account.txt").read_text().splitlines() if x.strip()]
    edges.build_window_edges(con, pre, df, ex, (raw / "bundle" / "first_sig_signer.jsonl").as_posix(), args["after_ts"], args["until_ts"], ppt.MAX_ROW, ppt.MAX_TIGHT)
    con.register("elig", pd.DataFrame({"wallet": wallets, "ix": np.arange(len(wallets))}))
    con.execute("create temp table ew as select e.ix, w.id from elig e join wal w using (wallet)")
    pos, comps = {}, {}
    for label, tbl in SIGNALS:
        p = con.execute(f"select x.ix xi, y.ix yi from {tbl} t join ew x on x.id = t.a join ew y on y.id = t.b").fetchnumpy()
        pos[label] = np.c_[p["xi"], p["yi"]]
        n = len(wallets)
        g = coo_matrix((np.ones(len(pos[label])), (pos[label][:, 0], pos[label][:, 1])), shape=(n, n))
        comps[label] = connected_components(g, directed=False)[1][pos[label][:, 0]]
        step(f"{label}: {len(pos[label]):,} linked pairs in {len(set(comps[label])):,} clusters")
    con.execute("create temp table anyk as select k from e_funder union select k from e_swap union select k from e_transfer union select k from e_bundle")
    pnl = (config.REPO_ROOT / "data" / "derived" / "wallet_token_pnl_pre.parquet").as_posix()
    con.execute(f"""create temp table cb as select p.mint, e.id, p.first_buy_ts ts from read_parquet('{pnl}') p
        join (select ew.id, el.wallet from ew join elig el using (ix)) e on e.wallet = p.wallet
        where not p.is_dev and p.n_swaps > 0 and p.first_buy_ts >= {a} and p.first_buy_ts < {b}""")
    con.execute(f"""create temp table cn as select distinct a.id ia, b.id ib, a.id * {edges.SHIFT} + b.id k
        from cb a join cb b on a.mint = b.mint and a.id < b.id and abs(a.ts - b.ts) <= 30
        where a.id * {edges.SHIFT} + b.id not in (select k from anyk)""")
    neg = con.execute(f"select x.ix xi, y.ix yi from (select * from cn order by hash(k + {ppt.SEED}) limit {ppt.NEG_CAP}) c "
                      "join ew x on x.id = c.ia join ew y on y.id = c.ib").fetchnumpy()
    neg = np.c_[neg["xi"], neg["yi"]]
    step(f"{len(neg):,} co-trader negatives sampled")

    step("same-wallet validation candidates")
    vw, va, vb, _ = ppl.prepare("val", "time", 40)
    vw = np.asarray(vw)
    vk = ~np.isin(vw, list(ppt.deny_set("val"))) & ~np.isin(vw, list(ppt.template_set("val")))
    va, vb = va[vk], vb[vk]
    pick = np.sort(np.random.default_rng(SEED).choice(len(va), size=min(CANDIDATES, len(va)), replace=False))
    va, vb = va[pick], vb[pick]

    experiments = [("full model (all 7 groups)", list(range(len(pp.FEATURES))))]
    experiments += [(f"without {g}", [i for i in range(len(pp.FEATURES)) if i not in idx_of(cols)]) for g, cols in GROUPS.items()]
    experiments += [(f"only {g}", idx_of(cols)) for g, cols in GROUPS.items()]

    results, full_scores = [], None
    for name, idx in experiments:
        step(f"experiment: {name} ({len(idx)} features)")
        model = ppl.train_pair_model(da[:, idx], db[:, idx], med[idx], scale[idx], np.random.default_rng(ppl.SEED + 1))

        def score(pairs):
            zi, zj = z0[pairs[:, 0]][:, idx], z0[pairs[:, 1]][:, idx]
            return model.predict_proba(pp.pair_design(zi, zj))[:, 1]

        neg_s = score(neg)
        row = {"name": name, "n_features": len(idx)}
        scores = {"neg": neg_s}
        for label, _ in SIGNALS:
            ps = score(pos[label])
            scores[label] = ps
            row[label] = roc_auc_score(np.r_[np.ones(len(ps)), np.zeros(len(neg_s))], np.r_[ps, neg_s])
        if full_scores is None:
            full_scores = scores
        else:
            for label, _ in SIGNALS:
                row[label + "_drop"] = paired_drop(full_scores[label], full_scores["neg"], scores[label], neg_s, comps[label])
        S = ppl.score_matrix(model, va[:, idx], vb[:, idx], med[idx], scale[idx])
        ranks = pp.true_ranks(S)
        row["top1"], row["top1_ci"] = float((ranks == 1).mean()), pp.bootstrap_ci((ranks == 1).astype(float))[1:]
        row["top10"] = float((ranks <= 10).mean())
        results.append(row)

    lines = ["# Feature ablation (behaviour only; deny-list and template filter applied)", "",
             "Generated by `scripts/feature_ablation.py`. Development window for training, validation window for evaluation; locked test not touched. "
             "Design fixed in advance and report-only: nothing is chosen from it. Seven feature groups: " + "; ".join(f"{g} ({len(c)})" for g, c in GROUPS.items()) + ". "
             f"Eligible validation wallets: {len(wallets):,}. Transfer AUC is against co-trader pairs (0.5 is chance); the drop is the full model's AUC minus the ablated AUC, with a "
             f"paired cluster bootstrap ({REPS} resamples) 95% interval. Same-wallet top-1 and top-10 use {len(va):,} validation candidates (chance top-1 {1 / len(va):.4f}). "
             "Groups are correlated: leave-one-out understates a group's importance and one-only overstates it. **Proxy**: positives are wallets linked by a public signal.", ""]
    full = results[0]
    lines += ["## Full model", "", "| Funder AUC | Transfer AUC | Bundle AUC | Same-wallet top-1 | Top-1 95% CI | Top-10 |", "|---|---|---|---|---|---|",
              f"| {full['funder']:.3f} | {full['transfer']:.3f} | {full['bundle']:.3f} | {full['top1']:.3f} | {full['top1_ci'][0]:.3f} to {full['top1_ci'][1]:.3f} | {full['top10']:.3f} |", ""]
    for title, pref in (("Leave one group out (what is lost without it)", "without "), ("One group only (what it can do alone)", "only ")):
        lines += [f"## {title}", "", "| Group | Funder AUC (drop, 95% CI) | Transfer AUC (drop, 95% CI) | Bundle AUC (drop, 95% CI) | Same-wallet top-1 | Top-10 |", "|---|---|---|---|---|---|"]
        for r in results[1:]:
            if not r["name"].startswith(pref):
                continue
            cells = []
            for label, _ in SIGNALS:
                dr = r[label + "_drop"]
                cells.append(f"{r[label]:.3f} ({dr[0]:+.3f}, {dr[1]:+.3f} to {dr[2]:+.3f})")
            lines.append(f"| {r['name'][len(pref):]} | " + " | ".join(cells) + f" | {r['top1']:.3f} | {r['top10']:.3f} |")
        lines.append("")
    lines += ["## Reading this", "",
              "- A positive drop means the model is worse without the group (leave-one-out) or worse than the full model with only that group (one-only).",
              "- Hour of day can reflect machine schedules rather than a person's habits; a large role for it would say the signal is about automation, not style.",
              "- Outcome features (return, win share) use sells that can fall just after the window edge; pre-migration tokens last minutes to hours.",
              "- One training run per row; intervals cover the pair resampling only, not model-training variance."]
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
