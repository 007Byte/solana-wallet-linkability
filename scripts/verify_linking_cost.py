"""Independent check of results/linking_cost.md (E-045). Does not import scripts/linking_cost.py.

Timings cannot be reproduced exactly, so this checks what can be checked: (1) every number in the results table equals the saved run
record (`data/derived/verify_cost_run.json`) to the printed rounding, the per-pair rates equal wall-clock seconds divided by the pair count,
and the totals are the sums; (2) the pair counts, positives and negatives in the saved features file agree with the record; (3) the timed
features equal the saved E-027 features for the same pairs (recomputed here from the two parquet files, all 30 features, NaN pattern
included); (4) the B2 parameters are those of the configuration chosen for C:transfer in E-028 step 2b; (5) no address-like string is in
the results file. `--corrupt` edits one printed number in a copy and requires the check to FAIL.

    python scripts/verify_linking_cost.py [--corrupt]
"""
import json
import re
import sys
from pathlib import Path

import duckdb
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "data" / "derived"
fails = 0


def check(ok: bool, msg: str) -> None:
    global fails
    print(("PASS " if ok else "FAIL ") + msg)
    fails += 0 if ok else 1


def main(text: str) -> None:
    run = json.loads((D / "verify_cost_run.json").read_text(encoding="utf-8"))
    n = run["pairs"]
    order = ["1a_window_tables", "1b_pair_sets", "2_pair_features", "3_b2_fit", "4_scoring"]
    rows = [l for l in text.splitlines() if l.startswith("| ") and not l.startswith("| step") and not l.startswith("|---")]
    check(len(rows) == 6, f"six table rows (five steps and the total): {len(rows)}")
    for k, row in zip(order, rows[:5]):
        c = [x.strip() for x in row.strip("|").split("|")]
        st = run["steps"][k]
        ok = abs(float(c[1]) - st["wall_s"]) < 0.051 and abs(float(c[2]) - st["cpu_s"]) < 0.051 and abs(float(c[3]) - 1000 * st["wall_s"] / n) < 0.0006
        check(ok, f"{k}: {c[1]} s wall, {c[2]} s CPU, {c[3]} ms per pair agree with the record and with wall / pairs")
    tc = [x.strip().strip("*") for x in rows[5].strip("|").split("|")]
    tw = sum(run["steps"][k]["wall_s"] for k in order)
    tcpu = sum(run["steps"][k]["cpu_s"] for k in order)
    check(abs(float(tc[1]) - tw) < 0.051 and abs(float(tc[2]) - tcpu) < 0.051 and abs(float(tc[3]) - 1000 * tw / n) < 0.0006 and abs(run["total_wall_s"] - tw) < 1e-9,
          f"totals are the sums: {tw:.1f} s wall, {tcpu:.1f} s CPU, {1000 * tw / n:.3f} ms per pair")
    m = re.search(r"Peak working set of the process: ([\d.]+) GB", text)
    check(bool(m) and abs(float(m.group(1)) - run["peak_working_set_gb"]) < 0.006 and run["peak_working_set_gb"] > 0.1, f"peak working set {run['peak_working_set_gb']:.2f} GB printed and plausible (> 0.1 GB)")
    con = duckdb.connect()
    F = con.execute(f"select * from read_parquet('{(D / 'verify_cost_features.parquet').as_posix()}')").df()
    check(len(F) == n and int(F["label"].sum()) == run["positives"] and int((F["label"] == 0).sum()) == run["negatives"],
          f"features file: {len(F):,} pairs, {int(F['label'].sum()):,} positives, {int((F['label'] == 0).sum()):,} negatives, as recorded")
    cols = [f"P{i:02d}" for i in range(1, 31)]
    S = con.execute(f"select ia, ib, {', '.join(cols)} from read_parquet('{(D / 'verify_pf_pairs.parquet').as_posix()}') where signal = 'transfer'").df().drop_duplicates(["ia", "ib"])
    J = F.merge(S, on=["ia", "ib"], suffixes=("", "_s"))
    a, b = J[cols].to_numpy(float), J[[c + "_s" for c in cols]].to_numpy(float)
    same_nan = bool((np.isnan(a) == np.isnan(b)).all())
    md = float(np.nanmax(np.abs(a - b)))
    check(len(J) == n and same_nan and md < 1e-9, f"timed features equal the saved E-027 features: {len(J):,} pairs matched, largest difference {md:.1e}, NaN pattern identical: {same_nan}")
    choice = next(c for c in json.loads((D / "verify_model_val_choice.json").read_text()) if c["cell"] == "C:transfer")
    g = next(r for r in json.loads((D / "verify_model_grid.json").read_text()) if r["cell"] == "C:transfer" and r["grid"] == choice["chosen_grid"])
    check(run["grid"] == choice["chosen_grid"] and all(abs(float(g[k]) - float(v)) < 1e-12 for k, v in run["params"].items()), f"B2 configuration is grid {run['grid']}, the one chosen in E-028 step 2b")
    check(not re.search(r"[1-9A-HJ-NP-Za-km-z]{32,44}", text), "no address-like string in the results file")


if __name__ == "__main__":
    text = (ROOT / "results" / "linking_cost.md").read_text(encoding="utf-8")
    if "--corrupt" in sys.argv:
        rows = [l for l in text.splitlines() if l.startswith("| Pair features")]
        c = rows[0].split("|")
        c[2] = f" {float(c[2]) + 5:.1f} "
        text = text.replace(rows[0], "|".join(c), 1)
        main(text)
        print("CORRUPT MODE: " + ("DETECTED (check failed as it should)" if fails else "NOT DETECTED"))
        sys.exit(0 if fails else 1)
    main(text)
    print("ALL CHECKS PASSED" if not fails else f"{fails} CHECK(S) FAILED")
    sys.exit(1 if fails else 0)
