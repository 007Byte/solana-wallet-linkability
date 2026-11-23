"""Combine the per-comparator score files and run the H4 comparison.

Protocol: docs/H4_LLM_PROTOCOL.md decisions 6, 7, 9. Decision 9's guards live
here, since this is the step that produces the result file: go string
RUN-H4-LLM-ONCE, clean tree, HEAD at the tag h4-llm-protocol, written once.
Any other --go runs everything and writes nothing.

PRIMARY (decision 7, unchanged): AUPRC(ft) - AUPRC(b2), paired component
bootstrap, 1,000 resamples. Supported if the one-sided 95% lower bound > 0.

SECONDARY, added before the tag: operating-point metrics in the low
false-positive regime, which is the regime this project's threat model cares
about. AUPRC is a global summary, so a gain concentrated in the low-precision
tail can move it without changing anything a defender would use. Precedent for
the regime is the address-clustering literature, which selects models at low
FPR to prevent cluster collapse (Moser and Narayanan, FC 2022, operate at a
0.99 probability threshold and report a false-positive rate of 0.079%).

These are reported, never used to decide H4: the verdict stays on AUPRC.

    python combine_h4.py --scores h4_scores_ft.parquet h4_scores_zs.parquet \
        h4_scores_sp.parquet --b2 h4_val_b2.parquet --out results/h4_llm_run.json \
        --go RUN-H4-LLM-ONCE
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve

GO = "RUN-H4-LLM-ONCE"
TAG = "h4-llm-protocol"
REPS = 1000
SEED = 20261103

# Operating points. The validation transfer cell holds 100,000 negatives, so an
# FPR of 1e-3 rests on about 100 false positives and 1e-4 on about 10: the first
# is measurable here, the second is not, and is deliberately left out.
FPR_POINTS = (1e-2, 1e-3)
PRECISION_POINTS = (0.90, 0.95)
K_POINTS = (100, 1000)
PAUC_MAX_FPR = 0.01


def git(*a) -> str:
    return subprocess.run(["git", *a], capture_output=True, text=True).stdout.strip()


# ---------------------------------------------------------------------------
# metrics
# ---------------------------------------------------------------------------

def curve_metrics(y: np.ndarray, s: np.ndarray) -> dict:
    """Every metric from two sklearn curve calls, so the bootstrap stays cheap.

    Ties matter here: fp16 scoring quantises heavily, and both curve functions
    collapse tied scores into a single operating point, which is the correct
    behaviour. Precision@k interpolates inside a tied block, giving the expected
    precision under random tie-breaking rather than the best or worst case.
    """
    P, N = int(y.sum()), int((1 - y).sum())
    fpr, tpr, _ = roc_curve(y, s, drop_intermediate=False)
    tps, fps = tpr * P, fpr * N
    ks = tps + fps

    out: dict = {}
    out["auc"] = float(np.trapezoid(tpr, fpr))

    # partial AUC over the low-FPR region, normalised by its width so it reads
    # as the mean true-positive rate across that region
    m = fpr <= PAUC_MAX_FPR
    if m.sum() >= 2:
        f, t = fpr[m], tpr[m]
        if f[-1] < PAUC_MAX_FPR:                    # close the region at its edge
            f = np.r_[f, PAUC_MAX_FPR]
            t = np.r_[t, np.interp(PAUC_MAX_FPR, fpr, tpr)]
        out[f"pauc_fpr{PAUC_MAX_FPR:g}"] = float(np.trapezoid(t, f) / PAUC_MAX_FPR)
    else:
        out[f"pauc_fpr{PAUC_MAX_FPR:g}"] = None

    # precision at a fixed false-positive rate: the last operating point at or
    # below the target, with the realised FPR kept so a tie-induced gap shows
    for target in FPR_POINTS:
        i = int(np.searchsorted(fpr, target, side="right")) - 1
        if i <= 0 or (tps[i] + fps[i]) == 0:
            out[f"precision_at_fpr{target:g}"] = None
            out[f"realised_fpr{target:g}"] = None
        else:
            out[f"precision_at_fpr{target:g}"] = float(tps[i] / (tps[i] + fps[i]))
            out[f"realised_fpr{target:g}"] = float(fpr[i])

    # precision@k, interpolated within a tied block
    for k in K_POINTS:
        if k > len(y):
            out[f"precision_at_{k}"] = None
            continue
        j = int(np.searchsorted(ks, k, side="left"))
        if j >= len(ks):
            out[f"precision_at_{k}"] = None
        elif ks[j] == k or j == 0:
            out[f"precision_at_{k}"] = float(tps[j] / k)
        else:
            span = ks[j] - ks[j - 1]
            frac = (k - ks[j - 1]) / span if span > 0 else 0.0
            out[f"precision_at_{k}"] = float((tps[j - 1] + frac * (tps[j] - tps[j - 1])) / k)

    # recall at a precision floor: the most positives recoverable while holding
    # precision at or above the floor. 0.0 means the floor is unreachable at any
    # threshold, which is itself the finding.
    prec, rec, _ = precision_recall_curve(y, s)
    out["auprc"] = float(-np.sum(np.diff(rec) * prec[:-1]))
    for target in PRECISION_POINTS:
        ok = prec >= target
        out[f"recall_at_precision{target:g}"] = float(rec[ok].max()) if ok.any() else 0.0

    return out


def components(pos_pairs: np.ndarray) -> np.ndarray:
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    wid = np.unique(pos_pairs.ravel())
    pos = pd.Series(np.arange(len(wid)), index=wid)
    ia, ib = pos.loc[pos_pairs[:, 0]].to_numpy(), pos.loc[pos_pairs[:, 1]].to_numpy()
    _, lab = connected_components(
        coo_matrix((np.ones(len(ia)), (ia, ib)), shape=(len(wid), len(wid))), directed=False)
    return lab[ia]


def boot(y, sa, sb, pos_comp, seed, reps):
    """Paired bootstrap of every metric: positive components resampled as a unit,
    negatives resampled independently. The same resampling scheme as
    rqa_locked_test_run.py, extended to the metric set above."""
    rng = np.random.default_rng(seed)
    pi, ni = np.nonzero(y == 1)[0], np.nonzero(y == 0)[0]
    groups = pd.Series(np.arange(len(pi))).groupby(pos_comp).apply(np.asarray).tolist()
    diffs: dict = {}
    for r in range(reps):
        p = pi[np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])]
        n = ni[rng.integers(0, len(ni), len(ni))]
        idx = np.r_[p, n]
        yy = y[idx]
        ma, mb = curve_metrics(yy, sa[idx]), curve_metrics(yy, sb[idx])
        for k, va in ma.items():
            if k.startswith("realised_"):
                continue
            vb = mb[k]
            diffs.setdefault(k, []).append(np.nan if va is None or vb is None else va - vb)
        if (r + 1) % 200 == 0:
            print(f"  {r + 1}/{reps}", flush=True)
    return {k: np.asarray(v, float) for k, v in diffs.items()}


def summarise(d: np.ndarray) -> dict:
    """Mean, two-sided interval and one-sided 95% lower bound of a difference.
    A metric undefined in some replicates (an unreachable precision floor, say)
    is summarised over those where it is defined, with the count kept."""
    ok = np.isfinite(d)
    if ok.sum() < 2:
        return {"usable_resamples": int(ok.sum())}
    v = d[ok]
    return {
        "difference": round(float(v.mean()), 5),
        "ci95_two_sided": [round(float(np.quantile(v, 0.025)), 5),
                           round(float(np.quantile(v, 0.975)), 5)],
        "one_sided_95_lower": round(float(np.quantile(v, 0.05)), 5),
        "usable_resamples": int(ok.sum()),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scores", nargs="+", required=True)
    ap.add_argument("--b2", required=True)
    ap.add_argument("--base-scores", help="label-free baselines A0, S0, AS0 for this cell")
    ap.add_argument("--adapter")
    ap.add_argument("--out", required=True)
    ap.add_argument("--go", required=True)
    args = ap.parse_args()

    logged = args.go == GO
    if logged:
        if git("status", "--porcelain"):
            raise SystemExit("working tree is not clean")
        if git("rev-parse", "HEAD") != git("rev-parse", f"{TAG}^{{}}"):
            raise SystemExit(f"HEAD is not the commit tagged {TAG}")
        if Path(args.out).exists():
            raise SystemExit(f"{args.out} already exists; the run is single-use")
    else:
        print(f"rehearsal (go={args.go!r}): nothing will be written")

    frames = [pd.read_parquet(p) for p in args.scores]
    keys = ["signal", "ia", "ib", "label"]
    df = frames[0]
    for f in frames[1:]:
        df = df.merge(f, on=keys, how="inner", validate="one_to_one")
    if len(df) != len(frames[0]):
        raise SystemExit(f"score files do not cover the same pairs ({len(df)} of {len(frames[0])})")

    b2 = pd.read_parquet(args.b2)
    if len(b2) != len(frames[0]):
        raise SystemExit(f"B2 has {len(b2)} rows, the scores have {len(frames[0])}")
    first = frames[0][keys].copy()
    first["b2"] = b2["b2"].to_numpy()
    df = df.merge(first, on=keys, how="inner", validate="one_to_one")

    y = df["label"].to_numpy().astype(int)
    cols = [c for c in df.columns if c not in keys]
    print(f"{len(df):,} pairs, {y.sum():,} positives, comparators {cols}")

    if args.base_scores:
        b = pd.read_parquet(args.base_scores)
        cand = [c for c in b.columns if c in ("A0", "S0", "AS0")]
        best = max(cand, key=lambda c: curve_metrics(y, b[c].to_numpy())["auprc"])
        df["base"] = b[best].to_numpy()
        cols.append("base")
        print(f"best label-free baseline on these pairs: {best}")

    # point estimates, plus a tie diagnostic: fp16 scoring quantises heavily and
    # few distinct values make every operating-point metric coarse
    rows = []
    for c in cols:
        s = df[c].to_numpy()
        m = curve_metrics(y, s)
        rows.append({"model": c, "distinct_scores": int(np.unique(s).size),
                     **{k: (round(v, 5) if isinstance(v, float) else v) for k, v in m.items()}})

    def fmt(r, k):
        v = r.get(k)
        return "   n/a" if v is None else f"{v:.4f}"

    print(f"\n{'model':6s} {'AUPRC':>8s} {'AUC':>8s} {'pAUC':>8s} {'P@1e-3':>8s} "
          f"{'R@P.90':>8s} {'P@100':>8s} {'ties':>7s}")
    for r in rows:
        print(f"{r['model']:6s} {fmt(r,'auprc'):>8s} {fmt(r,'auc'):>8s} "
              f"{fmt(r,f'pauc_fpr{PAUC_MAX_FPR:g}'):>8s} "
              f"{fmt(r,'precision_at_fpr0.001'):>8s} "
              f"{fmt(r,'recall_at_precision0.9'):>8s} "
              f"{fmt(r,'precision_at_100'):>8s} {r['distinct_scores']:>7d}")

    result = {
        "pairs": len(df), "positives": int(y.sum()), "metrics": rows,
        "operating_points": {"fpr": list(FPR_POINTS), "precision": list(PRECISION_POINTS),
                             "k": list(K_POINTS), "pauc_max_fpr": PAUC_MAX_FPR},
        "head": git("rev-parse", "HEAD"), "go": args.go,
        "score_files": [Path(p).name for p in args.scores],
    }
    if args.adapter:
        result["adapter_sha256"] = hashlib.sha256(
            b"".join(sorted(f.read_bytes() for f in Path(args.adapter).rglob("*") if f.is_file()))
        ).hexdigest()

    print(f"\nbootstrap, {REPS} resamples, paired on positive components...", flush=True)
    pc = components(df.loc[df["label"] == 1, ["ia", "ib"]].to_numpy())
    d = boot(y, df["ft"].to_numpy(), df["b2"].to_numpy(), pc, SEED, REPS)

    primary = summarise(d["auprc"])
    lo = primary.get("one_sided_95_lower")
    primary.update({"metric": "AUPRC(ft) - AUPRC(b2)", "reps": REPS, "seed": SEED,
                    "verdict": "supported" if (lo is not None and lo > 0)
                               else "not better than B2"})
    result["primary"] = primary
    result["secondary_operating_points"] = {k: summarise(v) for k, v in d.items() if k != "auprc"}
    result["secondary_note"] = (
        "Reported, not used to decide H4: the verdict rests on AUPRC alone, as "
        "pre-registered in decision 7. Precision figures are measured at the "
        "evaluation ratio of 10:1; the deployment prior over all wallet pairs is "
        "far thinner, so they are upper bounds on what an operator would see. "
        "Precision here is precision at recovering public-signal links, a proxy "
        "for common control, not common control itself."
    )

    print(json.dumps(result["primary"], indent=2))
    print("\nsecondary, ft minus b2:")
    for k, v in result["secondary_operating_points"].items():
        if "difference" in v:
            c = v["ci95_two_sided"]
            print(f"  {k:30s} {v['difference']:+.4f}  [{c[0]:+.4f}, {c[1]:+.4f}]")
        else:
            print(f"  {k:30s} usable in only {v['usable_resamples']} resamples")

    if logged:
        Path(args.out).write_text(json.dumps(result, indent=2))
        df.to_parquet(Path(args.out).with_suffix(".scores.parquet"), index=False)
        print(f"\nwritten {args.out}")
    else:
        print("\nrehearsal: not written")


if __name__ == "__main__":
    main()
