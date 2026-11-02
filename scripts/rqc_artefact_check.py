"""E-044: do the rotation and fresh-wallet rows of E-042 carry the construction artefact found for delayed entry (E-043)? Exploratory; saved artefacts of E-042 and saved pair features only; changes no verdict.

    python scripts/rqc_artefact_check.py [--reps 200]

Cells: transfer, funder, bundle; configuration C; rotation (10 tokens per address, mean over addresses) and fresh wallet (0.5). The frozen model is refitted as in E-042 and must reproduce the saved
perturbed scores and the logged drop (gates). Per cell: feature-group attribution (only one group perturbed / only that group restored) and one split of the pairs. Writes results/rqc_artefact_check.md
and data/derived/verify_rqc_artefact_check.json (for the verifier).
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
OUT = config.REPO_ROOT / "results" / "rqc_artefact_check.md"
CELLS = [(s, p, st) for s in ("transfer", "funder", "bundle") for p, st in (("rotation", 10.0), ("fresh_wallet", 0.5))]
GROUPS = {"ACT": range(1, 5), "SIZE": range(5, 10), "STYLE": range(10, 13), "OVERLAP": range(13, 17), "TIMING": range(17, 22), "LEADLAG": range(22, 24), "SLOT": range(24, 26), "EARLY": range(26, 29), "TOD": range(29, 31)}


def main() -> None:
    ap_ = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap_.add_argument("--reps", type=int, default=200)
    ap_.add_argument("--out", type=Path, default=OUT)
    args = ap_.parse_args()
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    Md, Mv, ctl = rd("verify_pf_pairs.parquet"), rd("verify_pf_pairs_val.parquet"), rd("verify_rqc_control.parquet")
    for M in (Md, Mv):
        M["key"] = M["ia"].to_numpy(np.int64) * 4294967296 + M["ib"].to_numpy(np.int64)
    FA, SA = rd("verify_rqc_features.parquet"), rd("verify_rqc_scores.parquet")
    res = json.load(open(D / "verify_rqc_results.json"))["results"]
    choice = rr.frozen_choice()
    cells = {c["name"]: c for c in heldout.cells()}
    models, tps = {}, {}
    out_cells, gate_max = [], 0.0
    for sig in ("transfer", "funder", "bundle"):
        cell = cells[f"C:{sig}"]
        cols = heldout.columns(cell)
        g = choice[cell["name"]]
        dd = Md[Md["signal"].isin(cell["train"])].drop_duplicates("key").reset_index(drop=True)
        m = b2.fit(dd[cols].to_numpy(float), dd["label"].to_numpy(), b2.GRID[g], matching.cell_seed("b2val", cell["name"], g))
        tp = Mv[Mv["signal"].isin(cell["eval"])].drop_duplicates("key").reset_index(drop=True)
        tp["b2"] = b2.score(m, tp[cols].to_numpy(float))
        tp = tp.set_index("key")
        cs = ctl[ctl["signal"] == sig].drop_duplicates("key").set_index("key")["b2"]
        d1 = float(np.nanmax(np.abs(cs.reindex(tp.index).to_numpy() - tp["b2"].to_numpy())))
        print(f"{sig}: control scores reproduced, max difference {d1:.1e}")
        if d1 > 1e-6:
            sys.exit("a gate failed; nothing was written")
        models[sig], tps[sig] = (m, cols), tp
    for sig, practice, strength in CELLS:
        m, cols = models[sig]
        tp = tps[sig]
        sel = lambda df: df[(df["signal"] == sig) & (df["practice"] == practice) & (df["strength"] == strength)].sort_values(["iid", "wid_new"]).reset_index(drop=True)
        F, S = sel(FA), sel(SA)
        S0 = SA[(SA["signal"] == sig) & (SA["practice"] == "delayed_entry") & (SA["strength"] == 300.0)].sort_values("iid").reset_index(drop=True)
        keys_all = S0["key"].to_numpy(np.int64)
        n = len(keys_all)
        assert n == 10000 and (S0["iid"].to_numpy() == np.arange(n)).all()
        sc_all = tp.loc[keys_all, "b2"].to_numpy()
        neg_c = tp[(tp["signal"] == sig) & (tp["label"] == 0)].sort_index()["b2"].to_numpy()
        pairs_orig = np.c_[keys_all >> 32, keys_all & 0xFFFFFFFF]
        iid = F["iid"].to_numpy(np.int64)
        Xc = tp.loc[F["key"].to_numpy(np.int64), cols].reset_index(drop=True)
        Xp = F[cols].reset_index(drop=True)

        def agg(rows):
            return pd.Series(rows).groupby(iid).mean().reindex(np.arange(n)).to_numpy()

        sp_rows = b2.score(m, Xp.to_numpy(float))
        gate2 = float(np.nanmax(np.abs(sp_rows - S["score"].to_numpy())))
        pos_p = agg(sp_rows)

        def effect(pp, tag):
            return rs.cell_stats(sig, practice, strength, tag, sc_all, pp, neg_c, None, pairs_orig, args.reps, "diag2")

        tot = effect(pos_p, "total")
        lg = [r for r in res if r["signal"] == sig and r["practice"] == practice and r["strength"] == strength and r["variant"] == "primary"][0]
        gate3 = abs(tot["drop"] - lg["drop"])
        print(f"{sig} / {practice}: gate 2 {gate2:.1e}, total drop {tot['drop']:+.4f} (logged {lg['drop']:+.4f}, difference {gate3:.1e})")
        if gate2 > 1e-6 or gate3 > 1e-9:
            sys.exit("a gate failed; nothing was written")
        gate_max = max(gate_max, gate2, gate3)
        attr = []
        for name, idx in GROUPS.items():
            gc = [f"P{i:02d}" for i in idx if f"P{i:02d}" in cols]       # a cell's model may not use a group (bundle: no timing, slot or lead-lag features)
            if not gc:
                continue
            Xo, Xw = Xc.copy(), Xp.copy()
            Xo[gc] = Xp[gc]
            Xw[gc] = Xc[gc]
            eo, ew = effect(agg(b2.score(m, Xo.to_numpy(float))), "only_" + name), effect(agg(b2.score(m, Xw.to_numpy(float))), "without_" + name)
            attr.append({"group": name, "only_drop": eo["drop"], "only_lo": eo["lo"], "only_hi": eo["hi"], "without_drop": ew["drop"], "without_lo": ew["lo"], "without_hi": ew["hi"]})
        # split of the pairs
        dropped = np.isnan(pos_p)
        if practice == "fresh_wallet":
            p13p = pd.Series(Xp["P13"].to_numpy(float)).groupby(iid).first().reindex(np.arange(n)).to_numpy()
            p13c = tp.loc[keys_all, "P13"].to_numpy(float)
            dS = p13p - p13c
            groups_ = {"shared tokens increased": dS > 0, "shared tokens unchanged": dS == 0, "shared tokens decreased": dS < 0}
        else:
            nb = pd.Series(1, index=iid).groupby(iid).sum().reindex(np.arange(n)).fillna(0).to_numpy()
            groups_ = {"1 address": nb == 1, "2 to 4 addresses": (nb >= 2) & (nb <= 4), "5 or more addresses": nb >= 5}
        subs = []
        for name, mask in groups_.items():
            mask = mask & ~dropped
            if mask.sum() == 0:
                continue
            e = effect(np.where(mask, pos_p, np.where(dropped, np.nan, sc_all)), "split_" + name)
            subs.append({"subset": name, "n": int(mask.sum()), "share": float(mask.sum() / (~dropped).sum()), "drop": e["drop"], "lo": e["lo"], "hi": e["hi"]})
        # defined-ness of the timing features (|S| < 3 makes them undefined)
        und_p, und_c = float(F["P17"].isna().mean()), float(tp.loc[F["key"].to_numpy(np.int64), "P17"].isna().mean())      # from the full saved tables (a cell's model may not use P17)
        out_cells.append({"signal": sig, "practice": practice, "strength": strength, "total": tot, "gate2": gate2, "gate3": gate3, "attribution": attr, "subsets": subs, "n_model_features": len(cols),
                          "undefined_timing_perturbed_rows": und_p, "undefined_timing_control_rows": und_c, "rows": int(len(F))})
    json.dump({"cells": out_cells, "reps": args.reps, "gate_max": gate_max}, open(D / "verify_rqc_artefact_check.json", "w"))
    L = ["# E-044: do the rotation and fresh-wallet rows of E-042 carry the artefact of E-043? (exploratory; validation; saved artefacts only)", "",
         "Generated by `scripts/rqc_artefact_check.py`. **A diagnosis of rows of E-042, not a new test: it changes no verdict, uses the saved features and scores, the locked test is not touched.** "
         f"Configuration C, rotation (10 tokens per address, mean score over addresses) and fresh wallet (cut at half the window), frozen models refitted as in E-042. Bootstrap: paired component, {args.reps} resamples (intervals differ slightly from E-042's, which used 1,000 and 300).", "",
         f"**Gates passed:** the refitted models reproduce the saved control scores and the saved perturbed scores of every cell (largest difference {gate_max:.1e}); every total drop equals E-042's logged drop.", ""]
    for c in out_cells:
        t = c["total"]
        L += [f"## {c['signal']} / {c['practice']}: AUPRC {t['auprc_control']:.3f} control, {t['auprc_perturbed']:.3f} perturbed, drop {t['drop']:+.4f} [{t['lo']:+.4f}, {t['hi']:+.4f}] ({t['n_pos']:,} pairs kept, {t['n_pos_dropped']:,} dropped)", "",
              f"Share of perturbed rows with the timing features undefined (fewer than 3 shared tokens): {c['undefined_timing_perturbed_rows']:.1%}; control rows of the same pairs: {c['undefined_timing_control_rows']:.1%}.", "",
              "| group | only this group perturbed [95% CI] | only this group restored [95% CI] |", "|---|---|---|"]
        for r in c["attribution"]:
            L.append(f"| {r['group']} | {r['only_drop']:+.4f} [{r['only_lo']:+.4f}, {r['only_hi']:+.4f}] | {r['without_drop']:+.4f} [{r['without_lo']:+.4f}, {r['without_hi']:+.4f}] |")
        L += ["", "| pairs split by | pairs | share of kept | drop with only that subset perturbed [95% CI] |", "|---|---|---|---|"]
        for r in c["subsets"]:
            L.append(f"| {r['subset']} | {r['n']:,} | {r['share']:.1%} | {r['drop']:+.4f} [{r['lo']:+.4f}, {r['hi']:+.4f}] |")
        L.append("")
    L += ["## What this does not show", "",
          "One strength per practice, one window that is already exposed (X-28), one random draw. Swapping feature groups back to control values is not a causal decomposition (groups interact inside the trees; the columns need not add up). "
          "For rotation the control row of an address is the original pair's row, so a group's effect mixes the change of the feature with the fact that a pair is now scored through several addresses. The split of the pairs is descriptive. "
          "It says through which features the frozen model's score change runs, not whether a real evader would behave this way.", ""]
    args.out.write_text("\n".join(L), encoding="utf-8")
    print("wrote", args.out)


if __name__ == "__main__":
    main()
