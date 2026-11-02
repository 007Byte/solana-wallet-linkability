"""Independent check of scripts/rqc_artefact_check.py (E-044). Does not import the check script, the simulation script or the B2 wrapper.

    python scripts/verify_rqc_artefact_check.py [--corrupt]

Checks, for every saved cell: (1) the total drop recomputed with sklearn from the SAVED scores of E-042 (mean over addresses per pair, no model) equals the saved one and E-042's logged one; (2) the pair
splits (fresh wallet by shared-token count, rotation by number of addresses) recomputed from the saved scores and saved P13 equal the saved ones; (3) a model refitted directly with sklearn reproduces the
saved perturbed scores and every group attribution (point estimates); (4) the report shows the recomputed totals. `--corrupt` adds 0.01 to one recomputed number and must make a check fail.
"""
import importlib
import itertools
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
D = ROOT / "data" / "derived"
CORRUPT = "--corrupt" in sys.argv
bad = []


def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        bad.append(msg)


def ap(pos, neg):
    pos, neg = pos[~np.isnan(pos)], neg
    return average_precision_score(np.r_[np.ones(len(pos)), np.zeros(len(neg))], np.r_[pos, neg])


def drop_kept(pc, pp, neg):
    k = ~np.isnan(pp)
    return ap(pc[k], neg) - ap(pp[k], neg)


con = duckdb.connect()
q = lambda sql: con.execute(sql).df()
J = json.load(open(D / "verify_rqc_artefact_check.json"))
LOG = json.load(open(D / "verify_rqc_results.json"))["results"]
rep = (ROOT / "results" / "rqc_artefact_check.md").read_text(encoding="utf-8")
heldout = importlib.import_module("wallet_linking.eval.heldout")
matching = importlib.import_module("wallet_linking.eval.matching")
cellsd = {c["name"]: c for c in heldout.cells()}
choice, on = {}, False
for line in (ROOT / "results" / "model_val_read.md").read_text(encoding="utf-8").splitlines():
    if line.startswith("## Choice among"):
        on = True
    elif on and line.startswith("| ") and not line.startswith("| cell") and not line.startswith("|---"):
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        choice[c[0]] = int(c[3])
grid = [dict(learning_rate=lr, max_depth=dp, min_samples_leaf=lf, l2_regularization=l2) for lr, dp, lf, l2 in itertools.product((0.05, 0.1), (3, 5), (20, 100), (0.0, 1.0))]
Md = q(f"select * from read_parquet('{(D / 'verify_pf_pairs.parquet').as_posix()}')")
Mv = q(f"select * from read_parquet('{(D / 'verify_pf_pairs_val.parquet').as_posix()}')")
for M in (Md, Mv):
    M["key"] = M["ia"].to_numpy(np.int64) * 4294967296 + M["ib"].to_numpy(np.int64)
FA = q(f"select * from read_parquet('{(D / 'verify_rqc_features.parquet').as_posix()}')")
SA = q(f"select * from read_parquet('{(D / 'verify_rqc_scores.parquet').as_posix()}')")
CT = q(f"select * from read_parquet('{(D / 'verify_rqc_control.parquet').as_posix()}')")
GROUPS = {"ACT": range(1, 5), "SIZE": range(5, 10), "STYLE": range(10, 13), "OVERLAP": range(13, 17), "TIMING": range(17, 22), "LEADLAG": range(22, 24), "SLOT": range(24, 26), "EARLY": range(26, 29), "TOD": range(29, 31)}
models, first = {}, True
for c in J["cells"]:
    sig, practice, strength = c["signal"], c["practice"], c["strength"]
    tag = f"{sig} / {practice}"
    if sig not in models:
        cell = cellsd[f"C:{sig}"]
        cols = heldout.columns(cell)
        g = choice[cell["name"]]
        dd = Md[Md["signal"].isin(cell["train"])].drop_duplicates("key")
        m = HistGradientBoostingClassifier(max_iter=300, early_stopping=True, validation_fraction=0.1, n_iter_no_change=10, random_state=matching.cell_seed("b2val", cell["name"], g), **grid[g]).fit(dd[cols].to_numpy(float), dd["label"].to_numpy())
        tv = Mv[Mv["signal"].isin(cell["eval"])].drop_duplicates("key").set_index("key")
        models[sig] = (m, cols, tv)
    m, cols, tv = models[sig]
    S = SA[(SA["signal"] == sig) & (SA["practice"] == practice) & (SA["strength"] == strength)].sort_values(["iid", "wid_new"]).reset_index(drop=True)
    F = FA[(FA["signal"] == sig) & (FA["practice"] == practice) & (FA["strength"] == strength)].sort_values(["iid", "wid_new"]).reset_index(drop=True)
    S0 = SA[(SA["signal"] == sig) & (SA["practice"] == "delayed_entry") & (SA["strength"] == 300.0)].sort_values("iid")
    keys = S0["key"].to_numpy(np.int64)
    n = len(keys)
    ctl = CT[CT["signal"] == sig].drop_duplicates("key").set_index("key")
    sc = ctl.loc[keys, "b2"].to_numpy()
    neg = ctl[ctl["label"] == 0]["b2"].to_numpy()
    iid = S["iid"].to_numpy(np.int64)
    pp = S.groupby("iid")["score"].mean().reindex(np.arange(n)).to_numpy()
    tot = drop_kept(sc, pp, neg) + (0.01 if (CORRUPT and first) else 0.0)
    first = False
    lg = [r for r in LOG if r["signal"] == sig and r["practice"] == practice and r["strength"] == strength and r["variant"] == "primary"][0]
    check(abs(tot - c["total"]["drop"]) < 1e-12 and abs(tot - lg["drop"]) < 1e-9, f"{tag}: total drop {tot:+.5f} from the saved scores equals the saved and the logged one")
    # splits
    dropped = np.isnan(pp)
    if practice == "fresh_wallet":
        p13p = F.groupby("iid")["P13"].first().reindex(np.arange(n)).to_numpy(float)
        dS = p13p - tv.loc[keys, "P13"].to_numpy(float)
        masks = {"shared tokens increased": dS > 0, "shared tokens unchanged": dS == 0, "shared tokens decreased": dS < 0}
    else:
        nb = S.groupby("iid").size().reindex(np.arange(n)).fillna(0).to_numpy()
        masks = {"1 address": nb == 1, "2 to 4 addresses": (nb >= 2) & (nb <= 4), "5 or more addresses": nb >= 5}
    oks = True
    for r in c["subsets"]:
        mk = masks[r["subset"]] & ~dropped
        mix = np.where(mk, pp, np.where(dropped, np.nan, sc))
        oks &= int(mk.sum()) == r["n"] and abs(drop_kept(sc, mix, neg) - r["drop"]) < 1e-12
    check(oks, f"{tag}: the pair splits recomputed from the saved scores equal the saved ones")
    # model checks
    Xc = tv.loc[F["key"].to_numpy(np.int64), cols].reset_index(drop=True)
    Xp = F[cols].reset_index(drop=True)
    agg = lambda rows: pd.Series(rows).groupby(iid).mean().reindex(np.arange(n)).to_numpy()
    check(float(np.max(np.abs(m.decision_function(Xp.to_numpy(float)) - S["score"].to_numpy()))) < 1e-6, f"{tag}: a model refitted directly with sklearn reproduces the saved perturbed scores")
    oka = True
    for r in c["attribution"]:
        gc = [f"P{i:02d}" for i in GROUPS[r["group"]] if f"P{i:02d}" in cols]
        Xo, Xw = Xc.copy(), Xp.copy()
        Xo[gc] = Xp[gc]
        Xw[gc] = Xc[gc]
        oka &= abs(drop_kept(sc, agg(m.decision_function(Xo.to_numpy(float))), neg) - r["only_drop"]) < 1e-9
        oka &= abs(drop_kept(sc, agg(m.decision_function(Xw.to_numpy(float))), neg) - r["without_drop"]) < 1e-9
    check(oka, f"{tag}: all {len(c['attribution'])} group attributions recomputed with the independent model equal the saved ones")
    check(f"{tot - (0.01 if CORRUPT and tag == 'transfer / rotation' else 0):+.4f}" in rep, f"{tag}: the report shows the recomputed total")
check("Gates passed" in rep and "What this does not show" in rep, "the report states its gates and its limits")
print("\nALL CHECKS PASSED" if not bad else f"\n{len(bad)} CHECK(S) FAILED")
sys.exit(1 if bad else 0)
