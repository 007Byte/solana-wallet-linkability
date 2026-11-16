"""Combine the per-comparator score files and run the primary H4 comparison.

Protocol: docs/H4_LLM_PROTOCOL.md decisions 6, 7, 9. This is the step that
produces the result file, so the guards of decision 9 live here: go string
RUN-H4-LLM-ONCE, clean tree, HEAD at the tag h4-llm-protocol, written once.
Any other --go runs everything and writes nothing.

Primary: AUPRC(ft) - AUPRC(b2), paired component bootstrap, 1,000 resamples,
the same shape as rqa_locked_test_run.py. Supported if the one-sided 95% lower
bound is above zero.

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
from sklearn.metrics import average_precision_score, roc_auc_score

GO = "RUN-H4-LLM-ONCE"
TAG = "h4-llm-protocol"
REPS = 1000
SEED = 20261103


def git(*a) -> str:
    return subprocess.run(["git", *a], capture_output=True, text=True).stdout.strip()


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
    rng = np.random.default_rng(seed)
    pi, ni = np.nonzero(y == 1)[0], np.nonzero(y == 0)[0]
    groups = pd.Series(np.arange(len(pi))).groupby(pos_comp).apply(np.asarray).tolist()
    d_pr, d_auc = np.empty(reps), np.empty(reps)
    for r in range(reps):
        p = pi[np.concatenate([groups[i] for i in rng.integers(0, len(groups), len(groups))])]
        n = ni[rng.integers(0, len(ni), len(ni))]
        idx = np.r_[p, n]
        yy = y[idx]
        d_pr[r] = average_precision_score(yy, sa[idx]) - average_precision_score(yy, sb[idx])
        d_auc[r] = roc_auc_score(yy, sa[idx]) - roc_auc_score(yy, sb[idx])
    return d_pr, d_auc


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

    # merge on the pair key rather than trusting row order
    frames = [pd.read_parquet(p) for p in args.scores]
    keys = ["signal", "ia", "ib", "label"]
    df = frames[0]
    for f in frames[1:]:
        df = df.merge(f, on=keys, how="inner", validate="one_to_one")
    if len(df) != len(frames[0]):
        raise SystemExit(f"score files do not cover the same pairs ({len(df)} of {len(frames[0])})")

    # B2 is one column in the row order of the pairs file, so attach it to the
    # first score file's order and carry it through the same merge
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
        best = max([c for c in b.columns if c in ("A0", "S0", "AS0")],
                   key=lambda c: average_precision_score(y, b[c].to_numpy()))
        df["base"] = b[best].to_numpy()
        cols.append("base")
        print(f"best label-free baseline on these pairs: {best}")

    rows = [{"model": c, "auprc": round(float(average_precision_score(y, df[c].to_numpy())), 5),
             "auc": round(float(roc_auc_score(y, df[c].to_numpy())), 5)} for c in cols]
    for r in rows:
        print(f"  {r['model']:5s} AUPRC {r['auprc']:.4f}  AUC {r['auc']:.4f}")

    result = {"pairs": len(df), "positives": int(y.sum()), "metrics": rows,
              "head": git("rev-parse", "HEAD"), "go": args.go,
              "score_files": [Path(p).name for p in args.scores]}

    if args.adapter:
        result["adapter_sha256"] = hashlib.sha256(
            b"".join(sorted(f.read_bytes() for f in Path(args.adapter).rglob("*") if f.is_file()))
        ).hexdigest()

    pc = components(df.loc[df["label"] == 1, ["ia", "ib"]].to_numpy())
    d_pr, d_auc = boot(y, df["ft"].to_numpy(), df["b2"].to_numpy(), pc, SEED, REPS)
    lo = float(np.quantile(d_pr, 0.05))
    result["primary"] = {
        "auprc_difference": round(float(np.mean(d_pr)), 5),
        "ci95_two_sided": [round(float(np.quantile(d_pr, 0.025)), 5),
                           round(float(np.quantile(d_pr, 0.975)), 5)],
        "one_sided_95_lower": round(lo, 5),
        "auc_difference": round(float(np.mean(d_auc)), 5),
        "reps": REPS, "seed": SEED,
        "verdict": "supported" if lo > 0 else "not better than B2",
    }
    print(json.dumps(result["primary"], indent=2))

    if logged:
        Path(args.out).write_text(json.dumps(result, indent=2))
        df.to_parquet(Path(args.out).with_suffix(".scores.parquet"), index=False)
        print(f"written {args.out}")
    else:
        print("rehearsal: not written")


if __name__ == "__main__":
    main()
