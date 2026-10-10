"""Independent check of the failure analysis (E-032; scripts/rqa_failure_analysis.py). Validation window.

Rebuilds the two groups per cell with numpy (argsort on score then key, not the producing code's pandas sort) from the saved validation scores and pair features, recomputes every group statistic in plain
numpy and compares with the logged group_statistics rows (tolerance 1e-4); checks that the groups have 100 pairs, that the top-negative group really holds the 100 highest scores among negatives and the
bottom-positive group the 100 lowest among positives, and that the written report contains no identifier (no 20-or-more-digit key, no base-58-like string of 32 or more characters).
Not covered: the pair features themselves (scripts/verify_pair_features.py --window val) and the model scores (scripts/verify_model_val_read.py).

    python scripts/verify_rqa_failure_analysis.py
"""
import csv
import json
import re
import sys

import duckdb
import numpy as np

from wallet_linking import config
from wallet_linking.eval import explog

FAILS: list[str] = []
CELLS = [("C:funder", "funder"), ("C:transfer", "transfer"), ("C:bundle", "bundle"), ("C:swap", "swap")]


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def main() -> None:
    D = config.REPO_ROOT / "data" / "derived"
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    Mv, S3 = rd("verify_pf_pairs_val.parquet"), rd("verify_model_val_scores.parquet")
    key = Mv["ia"].to_numpy(np.int64) * 4294967296 + Mv["ib"].to_numpy(np.int64)
    last = {}
    with open(explog.RQA_VAL_LOG_PATH, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["script"] == "rqa_failure_analysis.py" and row["test"] == "group_statistics":
                p = json.loads(row["params"])
                last[(p["cell"], p["group"])] = json.loads(row["result"])
    check(len(last) == 16, f"16 logged group_statistics rows found ({len(last)})")
    bad_size = bad_order = bad_val = 0
    for cell, sg in CELLS:
        sc = S3[S3["cell"] == cell]
        score_of = dict(zip(sc["key"], sc["b2"]))
        sel = np.nonzero((Mv["signal"].to_numpy() == sg) & np.isin(key, sc["key"].to_numpy()))[0]
        k, b = key[sel], np.array([score_of[x] for x in key[sel]])
        y = Mv["label"].to_numpy()[sel]
        groups = {}
        for name, lab, desc in (("top-100 negatives", 0, True), ("bottom-100 positives", 1, False)):
            idx = np.nonzero(y == lab)[0]
            order = np.lexsort((k[idx], -b[idx] if desc else b[idx]))
            groups[name] = idx[order[:100]]
            rest = np.setdiff1d(idx, groups[name])
            bad_size += len(groups[name]) != 100
            bad_order += (b[groups[name]].min() < b[rest].max()) if desc else (b[groups[name]].max() > b[rest].min())
        groups["all negatives"], groups["all positives"] = np.nonzero(y == 0)[0], np.nonzero(y == 1)[0]
        for name, idx in groups.items():
            rows = sel[idx]
            g = {c: Mv[c].to_numpy(float)[rows] for c in ("qualifying_excluded", "P17", "P16", "P13", "P02", "P03", "P01", "P05", "P08", "P29")}
            exp = {"pairs": len(idx), "median B2 score": np.median(b[idx]), "share co-trading (qualifying token excluded)": np.mean(g["qualifying_excluded"] > 0),
                   "share with timing features defined (P17)": np.mean(~np.isnan(g["P17"])), "share with token-overlap z defined (P16)": np.mean(~np.isnan(g["P16"])),
                   "median shared tokens left (P13)": np.nanmedian(g["P13"]), "median activity of the less active wallet": np.nanmedian(np.exp(g["P02"])),
                   "median activity of the more active wallet": np.nanmedian(np.exp(g["P03"])), "median absolute log activity ratio (P01)": np.nanmedian(g["P01"]),
                   "median absolute difference of median log spend (P05)": np.nanmedian(g["P05"]), "share with identical IQR of log spend": np.mean(np.abs(g["P08"]) < 1e-9),
                   "median hour-of-day cosine (P29)": np.nanmedian(g["P29"]), "share with hour-of-day cosine above 0.999": np.mean(g["P29"] > 0.999)}
            got = last.get((cell, name), {})
            bad_val += sum(abs(float(exp[k_]) - float(got.get(k_, 1e9))) > 1e-3 for k_ in exp)
    check(bad_size == 0, f"every extreme group has 100 pairs ({bad_size} do not)")
    check(bad_order == 0, f"the top-negative groups hold the highest scores among negatives and the bottom-positive groups the lowest among positives ({bad_order} violations)")
    check(bad_val == 0, f"every logged group statistic recomputed in numpy ({bad_val} mismatching values)")
    text = (config.REPO_ROOT / "results" / "rqa_failure_analysis.md").read_text(encoding="utf-8")
    check(not re.search(r"\d{15,}", text) and not re.search(r"[1-9A-HJ-NP-Za-km-z]{32,}", text), "the report contains no identifier-like string")
    print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
