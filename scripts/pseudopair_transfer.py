"""Transfer test: does a model trained only on SAME-WALLET halves score cross-wallet linked pairs above co-trader pairs?

Behaviour only (configuration C): the model never sees an edge signal. Edge signals (funder, swap, transfer, bundle) are used
here ONLY as labels for pairs of different wallets. Model trained on the development window; pairs are validation-window
wallets (40+ tokens in the window), labels rebuilt point-in-time for the validation window. Refuses the locked test.

Negatives: (1) co-trader pairs, two eligible wallets that first bought the same token within 30 s and are in no edge of any
signal (the fair baseline); (2) random eligible pairs (easy baseline). Metric: AUC (chance 0.5) with a cluster bootstrap over
connected components of the positive pairs. An activity-only score (similarity of token counts) shows how much comes from
activity level alone. A PROXY for cross-wallet linking: positives are linked by public signals, not proven same-owner.

    python scripts/pseudopair_transfer.py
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
from validate_data import load_pickle         # noqa: E402

from wallet_linking import config             # noqa: E402
from wallet_linking.baselines import pseudopair as pp   # noqa: E402
from wallet_linking.eval import splits        # noqa: E402
from wallet_linking.signals import edges      # noqa: E402

OUT = config.REPO_ROOT / "results" / "pseudopair_transfer.md"
SEED = 20261008
MAX_ROW, MAX_TIGHT = 20, 100
NEG_CAP = 300_000
SIGNALS = [("funder (T1)", "e_funder"), ("swap (T1)", "e_swap"), ("transfer (T1)", "e_transfer"), ("bundle (T2)", "e_bundle")]
t0 = time.time()


def step(msg):
    print(f"  [{time.time() - t0:5.0f}s] {msg}", flush=True)


def auc_with_ci(pos, neg, comp, reps=200):
    """pos, neg: score arrays; comp: component id per positive pair. Resample components of positives; negatives iid."""
    y = np.r_[np.ones(len(pos)), np.zeros(len(neg))]
    auc = roc_auc_score(y, np.r_[pos, neg])
    rng = np.random.default_rng(SEED)
    groups = pd.Series(np.arange(len(pos))).groupby(comp).apply(np.asarray).tolist()
    vals = []
    for _ in range(reps):
        pick = np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])
        nb = neg[rng.integers(0, len(neg), len(neg))]
        vals.append(roc_auc_score(np.r_[np.ones(len(pick)), np.zeros(len(nb))], np.r_[pos[pick], nb]))
    return auc, float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))


def deny_set(window):
    f = config.REPO_ROOT / "data" / "derived" / f"denylist_{window}.parquet"
    if not f.exists():
        sys.exit(f"missing {f}; run scripts/build_denylist.py")
    return {r[0] for r in duckdb.sql(f"select wallet from '{f.as_posix()}'").fetchall()}


def template_set(window):
    f = config.REPO_ROOT / "data" / "derived" / f"templates_{window}.parquet"
    if not f.exists():
        sys.exit(f"missing {f}; run scripts/build_template_filter.py")
    return {r[0] for r in duckdb.sql(f"select wallet from '{f.as_posix()}' where flagged").fetchall()}


def main():
    use_tpl = "--templates" in sys.argv
    use_deny = "--denylist" in sys.argv or use_tpl
    if use_tpl and "--denylist" not in sys.argv:
        sys.exit("--templates is built after the deny-list; run with --denylist --templates")
    out = OUT.with_name("pseudopair_transfer_templates.md") if use_tpl else OUT.with_name("pseudopair_transfer_denylist.md") if use_deny else OUT
    a, b = splits.bounds("val")
    step("train the same-wallet model on development halves (time split)" + (" without deny-listed wallets" if use_deny else ""))
    dw, da, db, _ = ppl.prepare("dev", "time", 40)
    if use_deny:
        keep = ~np.isin(dw, list(deny_set("dev")))
        step(f"deny-list removes {int((~keep).sum()):,} of {len(dw):,} development wallets from training")
        if use_tpl:
            keep &= ~np.isin(dw, list(template_set("dev")))
            step(f"deny-list and template filter together remove {int((~keep).sum()):,} of {len(dw):,} development wallets from training")
        da, db = da[keep], db[keep]
    med, scale = pp.standardise(np.vstack([da, db]))
    model = ppl.train_pair_model(da, db, med, scale, np.random.default_rng(ppl.SEED + 1))

    step("validation-window profiles (whole window, one profile per wallet)")
    rows = ppl.load_rows("val", 40)
    d = rows.copy()
    d["half"] = 0
    feat = pp.behaviour_features(d).droplevel("half")
    if use_deny:
        keep_v = ~feat.index.isin(list(deny_set("val")))
        step(f"deny-list removes {int((~keep_v).sum()):,} of {len(keep_v):,} validation wallets")
        if use_tpl:
            keep_v &= ~feat.index.isin(list(template_set("val")))
            step(f"deny-list and template filter together remove {int((~keep_v).sum()):,} of {len(keep_v):,} validation wallets")
        feat = feat[keep_v]
    wallets = feat.index.to_numpy()
    z = (feat.to_numpy(float) - med) / scale
    ntok = rows.groupby("wallet").size().reindex(feat.index).to_numpy()
    step(f"{len(wallets):,} eligible validation wallets")

    pre = (config.parquet_dir() / "pre_migration_tx").as_posix() + "/*.parquet"
    raw = config.raw_dir()
    con = duckdb.connect()
    tmp = config.REPO_ROOT / "data" / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    con.execute(f"set memory_limit='8GB'; set temp_directory='{tmp.as_posix()}'; set preserve_insertion_order=false; set threads=4")
    args = splits.as_builder_args("val")
    step("point-in-time edges for the validation window")
    b2s = load_pickle(raw / "bundle" / "bundle2sig_filtered.pkl")
    df = pd.DataFrame([(str(bb), sg) for bb, sigs in b2s.items() for sg in sigs], columns=["bundle", "sig"])
    ex = [x.strip() for x in (raw / "bundle" / "exchange_account.txt").read_text().splitlines() if x.strip()]
    edges.build_window_edges(con, pre, df, ex, (raw / "bundle" / "first_sig_signer.jsonl").as_posix(),
                             args["after_ts"], args["until_ts"], MAX_ROW, MAX_TIGHT)

    con.register("elig", pd.DataFrame({"wallet": wallets, "ix": np.arange(len(wallets))}))
    con.execute("create temp table ew as select e.ix, w.id from elig e join wal w using (wallet)")
    pos = {}
    for label, tbl in SIGNALS:
        p = con.execute(f"select x.ix xi, y.ix yi from {tbl} t join ew x on x.id = t.a join ew y on y.id = t.b").fetchnumpy()
        pos[label] = np.c_[p["xi"], p["yi"]]
        step(f"{label}: {len(pos[label]):,} linked pairs among eligible wallets")
    con.execute("create temp table anyk as select k from e_funder union select k from e_swap union select k from e_transfer union select k from e_bundle")

    step("co-trader negatives (same token, first buys within 30 s, no edge of any signal)")
    pnl = (config.REPO_ROOT / "data" / "derived" / "wallet_token_pnl_pre.parquet").as_posix()
    con.execute(f"""create temp table cb as select p.mint, e.id, p.first_buy_ts ts from read_parquet('{pnl}') p
        join (select ew.id, el.wallet from ew join elig el using (ix)) e on e.wallet = p.wallet
        where not p.is_dev and p.n_swaps > 0 and p.first_buy_ts >= {a} and p.first_buy_ts < {b}""")
    con.execute(f"""create temp table cn as select distinct a.id ia, b.id ib, a.id * {edges.SHIFT} + b.id k
        from cb a join cb b on a.mint = b.mint and a.id < b.id and abs(a.ts - b.ts) <= 30
        where a.id * {edges.SHIFT} + b.id not in (select k from anyk)""")
    n_co = con.execute("select count(*) from cn").fetchone()[0]
    neg_co = con.execute(f"select x.ix xi, y.ix yi from (select * from cn order by hash(k + {SEED}) limit {NEG_CAP}) c "
                         "join ew x on x.id = c.ia join ew y on y.id = c.ib").fetchnumpy()
    neg_co = np.c_[neg_co["xi"], neg_co["yi"]]
    step(f"co-trader negative pairs: {n_co:,} (sampled {len(neg_co):,})")
    rng = np.random.default_rng(SEED)
    neg_rd = rng.integers(0, len(wallets), size=(NEG_CAP, 2))
    neg_rd = neg_rd[neg_rd[:, 0] != neg_rd[:, 1]]

    def scores(pairs):
        zi, zj = z[pairs[:, 0]], z[pairs[:, 1]]
        gb = model.predict_proba(np.hstack([np.abs(zi - zj), zi * zj]))[:, 1]
        dist = -np.sqrt(((zi - zj) ** 2).sum(1))
        act = -np.abs(np.log(ntok[pairs[:, 0]]) - np.log(ntok[pairs[:, 1]]))
        return {"gradient boosting (trained on same-wallet halves)": gb, "untrained distance": dist, "activity level only (token-count similarity)": act}

    step("scoring")
    s_co, s_rd = scores(neg_co), scores(neg_rd)
    lines = ["# Transfer test: same-wallet model on cross-wallet linked pairs", "",
             "Generated by `scripts/pseudopair_transfer.py`. Model trained on development-window same-wallet halves (behaviour only; "
             "no edge signal in the model). Pairs: validation-window wallets with 40+ tokens; edge labels rebuilt point-in-time for the "
             "validation window; locked test not touched. **Proxy**: positives are wallets linked by a public signal, not proven same-owner. "
             "Counts and rates only; no wallet addresses." + ((" **Deny-list applied**: deny-listed wallets (exchange accounts, hubs with more than 100 partners) are removed from training, from the eligible wallets, and so from every pair." if use_deny else "") + (" **Template filter applied**: wallets flagged as templated (10+ unlinked near-duplicate profiles) are also removed from training and from every pair." if use_tpl else "")), "",
             f"Eligible wallets: {len(wallets):,}. Co-trader negatives (first buys of one token within 30 s, in no edge of any signal): "
             f"{n_co:,} available, {len(neg_co):,} sampled. Random negatives: {len(neg_rd):,}. AUC: 0.5 is chance. "
             "95% intervals resample connected components of the positive pairs (negatives iid).", ""]
    for label, _ in SIGNALS:
        p = pos[label]
        if len(p) < 30:
            lines += [f"## {label}", "", f"Only {len(p)} linked pairs among eligible wallets; not evaluated.", ""]
            continue
        n = len(wallets)
        g = coo_matrix((np.ones(len(p)), (p[:, 0], p[:, 1])), shape=(n, n))
        comp = connected_components(g, directed=False)[1][p[:, 0]]
        sp = scores(p)
        lines += [f"## {label}", "", f"Linked pairs: {len(p):,} in {len(set(comp)):,} clusters.", "",
                  "| Score | AUC vs co-trader pairs | 95% CI | AUC vs random pairs | 95% CI |", "|---|---|---|---|---|"]
        for name in sp:
            c = auc_with_ci(sp[name], s_co[name], comp)
            r = auc_with_ci(sp[name], s_rd[name], comp)
            lines.append(f"| {name} | {c[0]:.3f} | {c[1]:.3f} to {c[2]:.3f} | {r[0]:.3f} | {r[1]:.3f} to {r[2]:.3f} |")
        lines.append("")
        step(f"{label} done")
    lines += ["## Reading this", "",
              "- AUC well above the activity-only row means similarity in style (not just in how often a wallet trades) separates linked pairs from co-traders.",
              "- Linked wallets are often bots running one template, so similar behaviour is expected; this does not show that style links different wallets of one person.",
              "- Profiles use each wallet's whole validation window; the model was trained on half-window profiles (a small mismatch in noise level).",
              "- Pairs inside one funder or bundle cluster are dependent; the bootstrap over clusters accounts for that, one training run does not.",
              "- Intervals are skewed where a few large clusters dominate (swap: few clusters; bundle; transfer): the estimate can sit near the lower end of its interval. Treat those rows as direction, not size.",
              "- Untrained distance below 0.5 means linked pairs are farther apart than co-traders in raw standardised features; only the trained model finds the shared structure.",
              "- " + ("Deny-list and template filter both applied; wallets that are bots but distinctive (one operator, or an unusual script) are still included." if use_tpl else "No template filter is applied yet (the deny-list removes exchange accounts and hubs only)." if use_deny else "No deny-list or bot filter is applied yet.")]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
