"""E-043: diagnosis of the delayed-entry reversal of E-042 (docs/EXPERIMENT_REGISTER.md). Exploratory; uses only saved artefacts of E-042 and the saved pair features; changes no verdict.

    python scripts/rqc_delay_diagnosis.py [--reps 300]

Transfer cell, configuration C, delayed entry at the primary strength (300 s), the 10,000 evader pairs. The frozen model is refitted as in E-042 and must reproduce the saved control and
perturbed scores (gates). Analyses: which features change; score movement; feature-group attribution (only one group perturbed / only that group restored); P22 and P23 distributions.
Writes results/rqc_delay_diagnosis.md and data/derived/verify_rqc_delay_diagnosis.json (for the verifier).
"""
import argparse
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import rqa_locked_test_run as rr  # noqa: E402
import rqc_simulation as rs  # noqa: E402

from wallet_linking import config  # noqa: E402
from wallet_linking.baselines import b2  # noqa: E402
from wallet_linking.eval import heldout, matching  # noqa: E402

D = config.REPO_ROOT / "data" / "derived"
OUT = config.REPO_ROOT / "results" / "rqc_delay_diagnosis.md"
CELL = "C:transfer"
SIGNAL, PRACTICE, STRENGTH = "transfer", "delayed_entry", 300.0
GROUPS = {"ACT": ["P01", "P02", "P03", "P04"], "SIZE": ["P05", "P06", "P07", "P08", "P09"], "STYLE": ["P10", "P11", "P12"], "OVERLAP": ["P13", "P14", "P15", "P16"],
          "TIMING": ["P17", "P18", "P19", "P20", "P21"], "LEADLAG": ["P22", "P23"], "SLOT": ["P24", "P25"], "EARLY": ["P26", "P27", "P28"], "TOD": ["P29", "P30"]}


def load():
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    Md, Mv = rd("verify_pf_pairs.parquet"), rd("verify_pf_pairs_val.parquet")
    for M in (Md, Mv):
        M["key"] = M["ia"].to_numpy(np.int64) * 4294967296 + M["ib"].to_numpy(np.int64)
    ctl = rd("verify_rqc_control.parquet")
    feats = con.execute(f"select * from read_parquet('{(D / 'verify_rqc_features.parquet').as_posix()}') where signal='{SIGNAL}' and practice='{PRACTICE}' and strength={STRENGTH}").df()
    scores = con.execute(f"select * from read_parquet('{(D / 'verify_rqc_scores.parquet').as_posix()}') where signal='{SIGNAL}' and practice='{PRACTICE}' and strength={STRENGTH}").df()
    return Md, Mv, ctl, feats.sort_values("iid").reset_index(drop=True), scores.sort_values("iid").reset_index(drop=True)


def main() -> None:
    ap_ = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap_.add_argument("--reps", type=int, default=300)
    ap_.add_argument("--out", type=Path, default=OUT)
    args = ap_.parse_args()
    Md, Mv, ctl, F, S = load()
    cell = {c["name"]: c for c in heldout.cells()}[CELL]
    cols = heldout.columns(cell)
    g = rr.frozen_choice()[CELL]
    dd = Md[Md["signal"].isin(cell["train"])].drop_duplicates("key").reset_index(drop=True)
    m = b2.fit(dd[cols].to_numpy(float), dd["label"].to_numpy(), b2.GRID[g], matching.cell_seed("b2val", cell["name"], g))
    tp = Mv[Mv["signal"].isin(cell["eval"])].drop_duplicates("key").reset_index(drop=True)
    tp["b2"] = b2.score(m, tp[cols].to_numpy(float))
    tp = tp.set_index("key")
    # ---- gates
    cs = ctl[ctl["signal"] == SIGNAL].drop_duplicates("key").set_index("key")["b2"]
    gate1 = float(np.nanmax(np.abs(cs.reindex(tp.index).to_numpy() - tp["b2"].to_numpy())))
    keys = S["key"].to_numpy(np.int64)
    assert (F["key"].to_numpy(np.int64) == keys).all() and len(keys) == 10000
    Xc = tp.loc[keys, cols].reset_index(drop=True)
    Xp = F[cols].reset_index(drop=True)
    sc, sp = tp.loc[keys, "b2"].to_numpy(), b2.score(m, Xp.to_numpy(float))
    gate2 = float(np.nanmax(np.abs(sp - S["score"].to_numpy())))
    print(f"gate 1 (control scores reproduced): max difference {gate1:.1e}; gate 2 (saved perturbed scores reproduced): {gate2:.1e}")
    if gate1 > 1e-6 or gate2 > 1e-6:
        sys.exit("a gate failed; nothing was written")
    neg = tp[(tp["signal"] == SIGNAL) & (tp["label"] == 0)].sort_index()
    neg_c = neg["b2"].to_numpy()
    pairs_orig = np.c_[keys >> 32, keys & 0xFFFFFFFF]

    def effect(pos_p, tag):
        return rs.cell_stats(SIGNAL, PRACTICE, STRENGTH, tag, sc, pos_p, neg_c, None, pairs_orig, args.reps, "diag")

    tot = effect(sp, "total")
    res = json.load(open(D / "verify_rqc_results.json"))["results"]
    logged = [r for r in res if r["signal"] == SIGNAL and r["practice"] == PRACTICE and r["strength"] == STRENGTH and r["variant"] == "primary"][0]
    gate3 = abs(tot["auprc_control"] - tot["auprc_perturbed"] - logged["drop"])
    print(f"gate 3 (total drop equals E-042): {tot['drop']:+.4f} against {logged['drop']:+.4f} (difference {gate3:.1e})")
    if gate3 > 1e-9:
        sys.exit("gate 3 failed; nothing was written")
    # ---- (1) which features change
    ch = []
    for c in cols:
        a, b = Xc[c].to_numpy(float), Xp[c].to_numpy(float)
        both = ~np.isnan(a) & ~np.isnan(b)
        moved = np.where(both, np.abs(a - b) > 1e-12, np.isnan(a) != np.isnan(b))
        ch.append({"feature": c, "share_changed": float(moved.mean()), "median_change": float(np.median((b - a)[both & moved])) if (both & moved).any() else 0.0,
                   "median_control": float(np.nanmedian(a)), "median_perturbed": float(np.nanmedian(b)),
                   "nan_control": int(np.isnan(a).sum()), "nan_perturbed": int(np.isnan(b).sum()), "became_undefined": int((~np.isnan(a) & np.isnan(b)).sum()), "became_defined": int((np.isnan(a) & ~np.isnan(b)).sum())})
    # ---- (2) score movement by control-score quartile
    d = sp - sc
    q = pd.qcut(pd.Series(sc), 4, labels=False, duplicates="drop").to_numpy()
    move = [{"quartile": int(k) + 1, "control_score_median": float(np.median(sc[q == k])), "mean_change": float(d[q == k].mean()), "share_up": float((d[q == k] > 0).mean())} for k in sorted(set(q))]
    move.append({"quartile": "all", "control_score_median": float(np.median(sc)), "mean_change": float(d.mean()), "share_up": float((d > 0).mean())})
    # ---- (3) group attribution
    attr = []
    for name, gc in GROUPS.items():
        Xo = Xc.copy()
        Xo[gc] = Xp[gc]
        Xw = Xp.copy()
        Xw[gc] = Xc[gc]
        eo, ew = effect(b2.score(m, Xo.to_numpy(float)), "only_" + name), effect(b2.score(m, Xw.to_numpy(float)), "without_" + name)
        attr.append({"group": name, "features": gc, "only_drop": eo["drop"], "only_lo": eo["lo"], "only_hi": eo["hi"], "without_drop": ew["drop"], "without_lo": ew["lo"], "without_hi": ew["hi"]})
    # ---- (3b) does the rise come from the pairs whose shared-token count changed? (the qualifying token of a pair is excluded from every S-based feature, spec 6.1; a delay beyond 30 s can stop it qualifying)
    dS = Xp["P13"].to_numpy(float) - Xc["P13"].to_numpy(float)
    subs = []
    for name, mask in (("shared tokens increased", dS > 0), ("shared tokens unchanged", dS == 0), ("shared tokens decreased", dS < 0)):
        if mask.sum() == 0:
            continue
        e = effect(np.where(mask, sp, sc), "S_" + name)
        subs.append({"subset": name, "n": int(mask.sum()), "share": float(mask.mean()), "drop": e["drop"], "lo": e["lo"], "hi": e["hi"], "mean_score_change": float(d[mask].mean())})
    # ---- (4) lead-lag distributions
    ll = []
    for f in ("P22", "P23", "P19", "P12", "P27"):
        a, b, n = Xc[f].to_numpy(float), Xp[f].to_numpy(float), neg[f].to_numpy(float)
        pr = lambda x: [float(np.nanpercentile(x, k)) for k in (25, 50, 75)]
        ll.append({"feature": f, "pos_control": pr(a), "pos_perturbed": pr(b), "negatives": pr(n), "nan_pos_control": int(np.isnan(a).sum()), "nan_negatives": int(np.isnan(n).sum())})
    out = {"gate1": gate1, "gate2": gate2, "gate3": gate3, "total": tot, "changes": ch, "movement": move, "attribution": attr, "subsets": subs, "leadlag": ll, "reps": args.reps, "n_pos": int(len(keys)), "n_neg": int(len(neg_c))}
    json.dump(out, open(D / "verify_rqc_delay_diagnosis.json", "w"))
    lines = ["# E-043: diagnosis of the delayed-entry reversal of E-042 (exploratory; validation; saved artefacts only)", "",
             "Generated by `scripts/rqc_delay_diagnosis.py`. **A diagnosis of one row of E-042, not a new test: it changes no verdict, uses the saved features and scores, the locked test is not touched.** "
             "Transfer pairs, configuration C, delayed entry (up to 300 s per token) applied to one wallet of each of 10,000 linked pairs; frozen model refitted as in E-042.", "",
             f"**Gates passed:** the refitted model reproduces the saved control scores (max difference {gate1:.1e}) and the saved perturbed scores ({gate2:.1e}); the total drop equals E-042's ({tot['drop']:+.4f}). Bootstrap: paired component, {args.reps} resamples (the total's interval here is the {args.reps}-resample version).", "",
             f"## 1. Total effect: AUPRC {tot['auprc_control']:.3f} control, {tot['auprc_perturbed']:.3f} perturbed, drop {tot['drop']:+.4f} [{tot['lo']:+.4f}, {tot['hi']:+.4f}]", "",
             "## 2. Which features change (10,000 perturbed pairs)", "", "| feature | share changed | median change | median control | median perturbed | undefined control | undefined perturbed | became undefined | became defined |", "|---|---|---|---|---|---|---|---|---|"]
    for r in ch:
        lines.append(f"| {r['feature']} | {r['share_changed']:.1%} | {r['median_change']:+.4g} | {r['median_control']:.4g} | {r['median_perturbed']:.4g} | {r['nan_control']} | {r['nan_perturbed']} | {r['became_undefined']} | {r['became_defined']} |")
    lines += ["", "## 3. Score movement of the perturbed positives, by quartile of their control score", "", "| control-score quartile | median control score | mean change | share rising |", "|---|---|---|---|"]
    for r in move:
        lines.append(f"| {r['quartile']} | {r['control_score_median']:+.3f} | {r['mean_change']:+.3f} | {r['share_up']:.1%} |")
    lines += ["", "## 4. Feature-group attribution (drop in AUPRC; negative = recovery rises; total above)", "",
              "| group | features | only this group perturbed [95% CI] | only this group restored [95% CI] |", "|---|---|---|---|"]
    for r in attr:
        lines.append(f"| {r['group']} | {', '.join(r['features'])} | {r['only_drop']:+.4f} [{r['only_lo']:+.4f}, {r['only_hi']:+.4f}] | {r['without_drop']:+.4f} [{r['without_lo']:+.4f}, {r['without_hi']:+.4f}] |")
    lines += ["", "## 5. Pairs split by whether the delay changed their shared-token count (only that subset perturbed, the others at control; drop in AUPRC)", "",
              "| subset | pairs | share | drop [95% CI] | mean score change |", "|---|---|---|---|---|"]
    for r in subs:
        lines.append(f"| {r['subset']} | {r['n']:,} | {r['share']:.1%} | {r['drop']:+.4f} [{r['lo']:+.4f}, {r['hi']:+.4f}] | {r['mean_score_change']:+.3f} |")
    lines += ["", "## 6. Distributions (25th, 50th, 75th percentile)", "", "| feature | positives, control | positives, delayed | negatives | undefined (pos control / negatives) |", "|---|---|---|---|---|"]
    for r in ll:
        f3 = lambda x: " / ".join(f"{v:.3g}" for v in x)
        lines.append(f"| {r['feature']} | {f3(r['pos_control'])} | {f3(r['pos_perturbed'])} | {f3(r['negatives'])} | {r['nan_pos_control']} / {r['nan_negatives']} |")
    lines += ["", "## What this does not show", "",
              "One cell (transfer, configuration C, one strength), one window that is already exposed (X-28), one random draw of delays and evaders. An attribution by swapping feature groups back to their control values is not a causal decomposition: groups interact inside the trees, so the two columns of section 4 need not add up to the total. It says which features the frozen model's score change runs through, not whether a real evader would behave this way.", ""]
    args.out.write_text("\n".join(lines), encoding="utf-8")
    print("wrote", args.out)


if __name__ == "__main__":
    main()
