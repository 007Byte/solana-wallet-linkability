"""Independent check of scripts/rqc_delay_diagnosis.py (E-043). Does not import the diagnosis script, the simulation script or the B2 wrapper.

    python scripts/verify_rqc_delay_diagnosis.py [--corrupt]

Checks: (1) the feature-change table recomputed with SQL from the saved parquet files; (2) the total drop and the three shared-token subsets recomputed with sklearn from the SAVED scores of E-042
and the saved P13 values (no model); (3) the group attribution recomputed with a model refitted directly with sklearn (grid entry and seed read independently), point estimates only; (4) the report
contains the recomputed numbers. `--corrupt` adds 0.01 to one recomputed number and must make the check fail.
"""
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import average_precision_score

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "data" / "derived"
CORRUPT = "--corrupt" in sys.argv
bad = []


def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        bad.append(msg)


def ap(pos, neg):
    return average_precision_score(np.r_[np.ones(len(pos)), np.zeros(len(neg))], np.r_[pos, neg])


con = duckdb.connect()
q = lambda sql: con.execute(sql).df()
J = json.load(open(D / "verify_rqc_delay_diagnosis.json"))
rep = (ROOT / "results" / "rqc_delay_diagnosis.md").read_text(encoding="utf-8")
F = q(f"select * from read_parquet('{(D / 'verify_rqc_features.parquet').as_posix()}') where signal='transfer' and practice='delayed_entry' and strength=300.0 order by iid")
S = q(f"select * from read_parquet('{(D / 'verify_rqc_scores.parquet').as_posix()}') where signal='transfer' and practice='delayed_entry' and strength=300.0 order by iid")
C = q(f"select * from read_parquet('{(D / 'verify_rqc_control.parquet').as_posix()}') where signal='transfer'")
V = q(f"select * from read_parquet('{(D / 'verify_pf_pairs_val.parquet').as_posix()}') where signal='transfer'")
V["key"] = V["ia"].to_numpy(np.int64) * 4294967296 + V["ib"].to_numpy(np.int64)
V = V.drop_duplicates("key").set_index("key")
keys = S["key"].to_numpy(np.int64)
check(len(keys) == 10000 and (F["key"].to_numpy(np.int64) == keys).all(), "the saved features and scores describe the same 10,000 pairs in the same order")
Cs = C.drop_duplicates("key").set_index("key")
sc = Cs.loc[keys, "b2"].to_numpy()
sp = S["score"].to_numpy()
neg = Cs[Cs["label"] == 0]["b2"].to_numpy()

# (1) feature changes by SQL on the two parquet files
con.register("fp", F[["key", "P12", "P13", "P16", "P20", "P22", "P23"]])
con.register("fc", V.reset_index()[["key", "P12", "P13", "P16", "P20", "P22", "P23"]])
sqlres = {}
for f in ("P12", "P13", "P16", "P20", "P22", "P23"):
    r = con.execute(f"""select avg(case when (a.{f} is null) <> (b.{f} is null) or abs(a.{f} - b.{f}) > 1e-12 then 1.0 else 0.0 end) shr,
                               sum(case when b.{f} is null and a.{f} is not null then 1 else 0 end) became_undef, sum(case when a.{f} is null and b.{f} is not null then 1 else 0 end) became_def
                        from fc a join fp b using (key)""").fetchone()
    sqlres[f] = r
mine = {c["feature"]: c for c in J["changes"]}
okf = all(abs(sqlres[f][0] - mine[f]["share_changed"]) < 1e-12 and sqlres[f][1] == mine[f]["became_undefined"] and sqlres[f][2] == mine[f]["became_defined"] for f in sqlres)
check(okf, "share changed, became undefined and became defined of P12, P13, P16, P20, P22, P23 recomputed in SQL equal the saved ones")

# (2) total and subsets from the saved scores, no model
tot = ap(sc, neg) - ap(sp, neg)
if CORRUPT:
    tot += 0.01
check(abs(tot - J["total"]["drop"]) < 1e-12, f"total drop {tot:+.6f} recomputed with sklearn from the saved scores equals the saved one")
dS = F["P13"].to_numpy(float) - V.loc[keys, "P13"].to_numpy(float)
okS = True
for r in J["subsets"]:
    mask = {"shared tokens increased": dS > 0, "shared tokens unchanged": dS == 0, "shared tokens decreased": dS < 0}[r["subset"]]
    mine_drop = ap(sc, neg) - ap(np.where(mask, sp, sc), neg)
    okS &= abs(mine_drop - r["drop"]) < 1e-12 and int(mask.sum()) == r["n"] and abs(float((sp - sc)[mask].mean()) - r["mean_score_change"]) < 1e-12
check(okS, "the three shared-token subsets (size, drop, mean score change) recomputed from the saved scores equal the saved ones")
check(sum(r["n"] for r in J["subsets"]) == 10000, "the subsets cover all 10,000 pairs")

# (3) group attribution with a model refitted directly with sklearn
choice = None
on = False
for line in (ROOT / "results" / "model_val_read.md").read_text(encoding="utf-8").splitlines():
    if line.startswith("## Choice among"):
        on = True
    elif on and line.startswith("| C:transfer"):
        choice = int([x.strip() for x in line.strip().strip("|").split("|")][3])
import itertools
grid = [dict(learning_rate=lr, max_depth=dp, min_samples_leaf=lf, l2_regularization=l2) for lr, dp, lf, l2 in itertools.product((0.05, 0.1), (3, 5), (20, 100), (0.0, 1.0))]
cols = [f"P{i:02d}" for i in range(1, 31)]
Md = q(f"select * from read_parquet('{(D / 'verify_pf_pairs.parquet').as_posix()}') where signal='transfer'")
Md["key"] = Md["ia"].to_numpy(np.int64) * 4294967296 + Md["ib"].to_numpy(np.int64)
Md = Md.drop_duplicates("key")
# the seed rule is the project's (matching.cell_seed); the refit must reproduce the saved control scores, otherwise the check fails
import importlib
sys.path.insert(0, str(ROOT / "src"))
cell_seed = importlib.import_module("wallet_linking.eval.matching").cell_seed
m = HistGradientBoostingClassifier(max_iter=300, early_stopping=True, validation_fraction=0.1, n_iter_no_change=10, random_state=cell_seed("b2val", "C:transfer", choice), **grid[choice]).fit(Md[cols].to_numpy(float), Md["label"].to_numpy())
ctrl_re = m.decision_function(V.loc[keys, cols].to_numpy(float))
check(float(np.max(np.abs(ctrl_re - sc))) < 1e-6, "a model refitted directly with sklearn reproduces the saved control scores of the 10,000 pairs")
Xc, Xp = V.loc[keys, cols].reset_index(drop=True), F[cols].reset_index(drop=True)
check(float(np.max(np.abs(m.decision_function(Xp.to_numpy(float)) - sp))) < 1e-6, "it also reproduces the saved perturbed scores")
GROUPS = {"ACT": range(1, 5), "SIZE": range(5, 10), "STYLE": range(10, 13), "OVERLAP": range(13, 17), "TIMING": range(17, 22), "LEADLAG": range(22, 24), "SLOT": range(24, 26), "EARLY": range(26, 29), "TOD": range(29, 31)}
okA = True
for r in J["attribution"]:
    gc = [f"P{i:02d}" for i in GROUPS[r["group"]]]
    Xo = Xc.copy(); Xo[gc] = Xp[gc]
    Xw = Xp.copy(); Xw[gc] = Xc[gc]
    okA &= abs((ap(sc, neg) - ap(m.decision_function(Xo.to_numpy(float)), neg)) - r["only_drop"]) < 1e-9
    okA &= abs((ap(sc, neg) - ap(m.decision_function(Xw.to_numpy(float)), neg)) - r["without_drop"]) < 1e-9
check(okA, "the only-perturbed and only-restored drops of all nine groups recomputed with the independent model equal the saved ones")

# (4) the report contains the recomputed numbers
check(f"{tot - (0.01 if CORRUPT else 0):+.4f}" in rep and all(f"{r['drop']:+.4f}" in rep for r in J["subsets"]), "the report shows the recomputed total and subset drops")
check("Gates passed" in rep and "What this does not show" in rep, "the report states its gates and its limits")
print("\nALL CHECKS PASSED" if not bad else f"\n{len(bad)} CHECK(S) FAILED")
sys.exit(1 if bad else 0)
