"""Compute the pair features of docs/PAIR_FEATURES_SPEC.md for the baseline pair sets (experiment E-027; decision D44). DEVELOPMENT WINDOW ONLY; PREPARATION (no model, no hypothesis test).

For the primary variant of the baseline reads (floor 5, deny-list applied, template filter off), the SAME pair sets as scripts/b0_dev_read.py and baselines_dev_read.py (positives per signal, capped,
and 10:1 hard co-trader negatives; eval/pairsets.py), this computes features P01 to P30 and G01 to G06 (eval/pairfeatures.py), saves them as git-ignored intermediates for the
independent verification (scripts/verify_pair_features.py), and reports DESCRIPTIVE counts only: the share of undefined values per feature for positives and negatives (a feature that is
undefined far more often for one class is a coverage effect, as B0 was), the share of pairs whose qualifying token was excluded (the co-trade qualification artefact of spec section 6.1:
negatives are co-traders by construction, positives are not), the share of positives that co-trade (the restricted evaluation of spec section 6.1 needs them), and the number of features each
held-out configuration may use (the leakage matrix). No score, no AUC, no model. Every count is logged.

    python scripts/pair_features_dev_read.py [--no-log] [--out FILE]
"""
import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd

from wallet_linking import config
from wallet_linking.eval import explog
from wallet_linking.eval import pairfeatures as pf
from wallet_linking.eval.pairsets import SIGNALS, PairSets

FLOOR = 5
T0 = time.time()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--window", choices=["dev", "val"], default="dev", help="val reads the validation window (E-028 step 2): dev standard deviations are used for P09, results go to the RQ-a validation log")
    ap.add_argument("--floor", type=int, default=FLOOR, help="MIN_WALLET_ACTIVITY of the variant (primary 5); sensitivity E-030")
    ap.add_argument("--template", action="store_true", help="apply the template-bot filter (primary: off); sensitivity E-030")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    WINDOW = args.window
    primary = args.floor == FLOOR and not args.template
    vtag = "" if primary else f"_f{args.floor}{'t' if args.template else ''}"   # variant tag in every intermediate file name
    suf = vtag + ("" if WINDOW == "dev" else "_val")
    logpath = explog.LOG_PATH if WINDOW == "dev" else explog.RQA_VAL_LOG_PATH
    assert primary or args.no_log, "variant runs (E-030) are intermediates and must not write to the logs: use --no-log"
    if args.out is None:
        assert primary, "variant runs (E-030) are intermediates: give --out (outside results/) and use --no-log"
        args.out = config.REPO_ROOT / "results" / f"pair_features_{WINDOW}.md"
    record = (lambda *a, **k: None) if args.no_log else (lambda *a, **k: explog.log_test(*a, **k, path=logpath))
    D = config.REPO_ROOT / "data" / "derived"
    ps = PairSets(WINDOW, log)
    con = ps.con
    v = ps.variant(args.floor, args.template)
    # pair table: positives of every signal and 10:1 negatives (identical to the baseline reads)
    parts = []
    for s in SIGNALS:
        p, _ = v.pos[s]
        neg, _ = ps.sample_negatives(v, s, 10)
        parts.append(pd.DataFrame({"signal": s, "label": 1, "ia": p[:, 0], "ib": p[:, 1]}))
        parts.append(pd.DataFrame({"signal": s, "label": 0, "ia": neg[:, 0], "ib": neg[:, 1]}))
    T = pd.concat(parts, ignore_index=True)
    # unique pairs per (ia, ib) are computed once; a pair can occur under several signals
    U = T[["ia", "ib"]].drop_duplicates().sort_values(["ia", "ib"]).reset_index(drop=True)
    pairs = U.to_numpy()
    log(f"{len(T):,} pair rows ({len(U):,} distinct pairs) from {len(T['signal'].unique())} signals")
    pf.build_support(ps, np.unique(pairs.ravel()))
    log("support tables built")
    if WINDOW == "dev" and primary:
        sd = (float(np.std(np.log(v.act[v.act > 0]))), float(np.nanstd(v.size[v.act > 0])))
    else:   # no window- or variant-specific constants (spec section 7): the primary development variant's standard deviations
        sdd = ps.con.execute(f"select * from read_parquet('{(D / 'verify_pf_sd.parquet').as_posix()}')").df()
        sd = (float(sdd["sd_ln_act"][0]), float(sdd["sd_size"][0]))
    F = pf.compute(con, pairs, v.act, sd)
    log("behaviour and edge indicator features computed")
    variants = {f"A_{s}": pf.allowed_signals("A", s) for s in SIGNALS}
    variants["B_tier1"] = pf.allowed_signals("B_tier1", "x")
    for name, allowed in variants.items():
        gg = pf.edge_graph_features(con, pairs, allowed)
        F[f"G05__{name}"], F[f"G06__{name}"] = gg["G05"].to_numpy(), gg["G06"].to_numpy()
    log("edge graph features computed")
    U = pd.concat([U, F], axis=1)
    M = T.merge(U, on=["ia", "ib"], how="left")
    con.register("pf_df", M)
    con.execute(f"copy (select * from pf_df) to '{(D / f'verify_pf_pairs{suf}.parquet').as_posix()}' (format parquet)")
    con.register("pfw_df", pd.DataFrame({"wid": np.unique(pairs.ravel())}))
    con.execute(f"copy (select d.wid, d.wallet from wd d join pfw_df using (wid)) to '{(D / f'verify_pf_wallets{suf}.parquet').as_posix()}' (format parquet)")
    union = " union all ".join(f"select '{sg}' signal, e.ia, e.ib from ee_{sg} e join elig x on x.wid = e.ia join elig y on y.wid = e.ib" for sg in SIGNALS)
    con.execute(f"copy ({union}) to '{(D / f'verify_pf_edges{suf}.parquet').as_posix()}' (format parquet)")   # eligible-wallet edges, for the independent G05 and G06 check
    con.register("pfsd_df", pd.DataFrame({"sd_ln_act": [sd[0]], "sd_size": [sd[1]]}))
    con.execute(f"copy (select * from pfsd_df) to '{(D / f'verify_pf_sd{suf}.parquet').as_posix()}' (format parquet)")

    L = [f"# Pair features, {'development' if WINDOW == 'dev' else 'validation'} window (E-027{'' if WINDOW == 'dev' else ', applied to validation for E-028 step 2'}; preparation; no model)", "",
         f"Generated by `scripts/pair_features_dev_read.py --window {WINDOW}` (decision D44; definitions `docs/PAIR_FEATURES_SPEC.md` with Amendment 1). **{'Development' if WINDOW == 'dev' else 'Validation'} window only.** The pair sets are those of "
         "`results/b0_dev_read.md` and `results/baselines_dev_read.md` (floor 5, deny-list, 10:1 hard co-trader negatives; positives capped at 10,000 per signal). **Counts only: no score, no AUC, "
         "no model.** Verified by `scripts/verify_pair_features.py`.", "",
         f"{len(T):,} pair rows, {len(U):,} distinct pairs; {len(np.unique(pairs.ravel())):,} wallets. Standard deviations used by P09: ln activity {sd[0]:.3f}, median ln spend {sd[1]:.3f}.", "",
         "## 1. Construction artefacts (spec section 6.1)", "",
         "| signal | class | pairs | qualifying token excluded | pairs with at least 3 shared tokens left (timing features defined) |", "|---|---|---|---|---|"]
    for s in SIGNALS:
        for lab, nm in ((1, "positives"), (0, "negatives")):
            g = M[(M["signal"] == s) & (M["label"] == lab)]
            exr = float((g["qualifying_excluded"] > 0).mean())
            dfd = float(g["P17"].notna().mean())
            L.append(f"| {s}{' (labelled case)' if s == 'swap' else ''} | {nm} | {len(g):,} | {exr:.1%} | {dfd:.1%} |")
            record("pair_features_dev_read.py", WINDOW, "artefact_counts", {"signal": s, "class": nm}, {"pairs": len(g), "qualifying_excluded": round(exr, 4), "timing_defined": round(dfd, 4)})
    L += ["", "Negatives are co-traders by construction, so a qualifying token exists for (almost) all of them; the share for positives is the share of positives that co-trade on at least one token. "
          "The restricted evaluation of the spec (positives that also co-trade) is the symmetric comparison; its size per signal is the first line above for positives.", "",
          "## 2. Undefined values per feature (share of pairs with NaN)", "",
          "| feature | group | positives (all signals) | negatives | note |", "|---|---|---|---|---|"]
    grp_of = {f: g for g, ids in pf.GROUPS.items() for f in ids}
    for f in pf.P_IDS:
        pos_nan, neg_nan = float(M.loc[M["label"] == 1, f].isna().mean()), float(M.loc[M["label"] == 0, f].isna().mean())
        note = "defined only with >= 3 shared tokens left" if grp_of[f] in ("TIMING", "LEADLAG") or f in ("P26",) else ""
        L.append(f"| {f} | {grp_of[f]} | {pos_nan:.1%} | {neg_nan:.1%} | {note} |")
        record("pair_features_dev_read.py", WINDOW, "nan_share", {"feature": f}, {"positives": round(pos_nan, 4), "negatives": round(neg_nan, 4)})
    L += ["", "## 3. Features available per held-out configuration (leakage matrix, spec section 5)", "",
          "| configuration | label | behaviour features | edge features | total |", "|---|---|---|---|---|"]
    for cfg, label in (("A", "funder"), ("A", "transfer"), ("A", "bundle"), ("A", "swap"), ("B_tier1", "tier 1"), ("B_bundle", "bundle"), ("C", "funder"), ("C", "transfer"), ("C", "bundle"), ("C", "swap")):
        fs = pf.feature_set(cfg, label if cfg in ("A", "C") else "x")
        nb, ne = sum(f.startswith("P") for f in fs), sum(f.startswith("G") for f in fs)
        L.append(f"| {cfg} | {label} | {nb} | {ne} | {len(fs)} |")
    L += ["", f"**Log:** `{logpath.relative_to(config.REPO_ROOT).as_posix()}` holds {explog.count(logpath)} tests in total.", "",
          "## How to read this", "",
          "- A feature undefined far more often for one class than the other would act like B0's coverage effect; models handle NaN natively and the group P13 (shared tokens) is always present, so this is reported, not repaired.",
          "- The qualifying-token exclusion is applied to every pair by one symmetric rule; the remaining asymmetry (negatives all co-trade, positives do not) is controlled by the restricted evaluation, not by this exclusion.",
          "- Nothing here is a result about linkage. The next experiment (E-028) reads the models."]
    if WINDOW == "val":
        L[2] += " For validation the construction of the pair sets is identical but applied to the validation window; P09 uses the development window's standard deviations (no window-specific constants)."
    args.out.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
