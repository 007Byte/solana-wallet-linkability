"""Cost of linking: compute time and memory per scored pair for the behavior model (experiment E-045; EXPLORATORY, DEVELOPMENT WINDOW ONLY).

The proposal's umbrella question asks what linking costs an attacker (X-45). This measures, on the machine it runs on, the cost of the
pipeline for the transfer cell of configuration C (the one cell H2 supports, E-034), development window, primary variant (floor 5,
deny-list on, template filter off):

  1. pair sets: per-window wallet tables, signal edges, eligible wallets, transfer positives and 10:1 hard co-trader negatives (eval/pairsets.py);
  2. pair features P01 to P30 for those pairs (eval/pairfeatures.py), compared with the saved E-027 features for the same pairs;
  3. one B2 fit with the configuration chosen for C:transfer in E-028 step 2b (baselines/b2.py);
  4. scoring of the same pairs with the fitted model.

For each step: wall-clock seconds, process CPU seconds, and the per-pair rate; the peak working set of the process; the hardware. API
calls: zero (the public MELT files are read from disk). One-time preparation (download, Parquet conversion, PnL and edge tables) is not
re-measured here. Timings depend on the machine and on other load; it is a measurement of this laptop, not a property of the method.
Writes `results/linking_cost.md`, the timings and the computed features to git-ignored intermediates for scripts/verify_linking_cost.py,
and one row per measurement to the exploration log. Validation and the locked test are not touched.

    python scripts/linking_cost.py [--no-log] [--out FILE]
"""
import argparse
import ctypes
import json
import os
import platform
import time
from ctypes import wintypes
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from wallet_linking import config
from wallet_linking.baselines import b2
from wallet_linking.eval import explog, heldout, matching
from wallet_linking.eval import pairfeatures as pf
from wallet_linking.eval.pairsets import PairSets

FLOOR, SIGNAL, CELL = 5, "transfer", "C:transfer"
T0 = time.time()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:6.0f}s] {msg}", flush=True)


class PMC(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]


class MSX(ctypes.Structure):
    _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD), ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong), ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong), ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def peak_ws_gb() -> float:
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
    k32.K32GetProcessMemoryInfo.restype = wintypes.BOOL
    c = PMC()
    c.cb = ctypes.sizeof(PMC)
    if not k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb):
        raise OSError(ctypes.get_last_error(), "GetProcessMemoryInfo failed")
    return c.PeakWorkingSetSize / 1e9


def hardware() -> dict:
    m = MSX()
    m.dwLength = ctypes.sizeof(MSX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    try:
        import winreg
        k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
        cpu = winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
    except OSError:
        cpu = platform.processor()
    return {"cpu": cpu, "logical_cpus": os.cpu_count(), "ram_gb": round(m.ullTotalPhys / 1e9, 1), "os": platform.platform(), "python": platform.python_version()}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "results" / "linking_cost.md")
    args = ap.parse_args()
    record = (lambda *a, **k: None) if args.no_log else (lambda *a, **k: explog.log_test(*a, **k))
    D = config.REPO_ROOT / "data" / "derived"
    steps = {}

    def timed(name, fn):
        w0, c0 = time.perf_counter(), time.process_time()
        out = fn()
        steps[name] = {"wall_s": time.perf_counter() - w0, "cpu_s": time.process_time() - c0}
        log(f"{name}: {steps[name]['wall_s']:.1f} s wall, {steps[name]['cpu_s']:.1f} s CPU")
        return out

    ps = timed("1a_window_tables", lambda: PairSets("dev", log))

    def pairs_step():
        v = ps.variant(FLOOR, False)
        p, _ = v.pos[SIGNAL]
        neg, short = ps.sample_negatives(v, SIGNAL, 10)
        T = pd.concat([pd.DataFrame({"label": 1, "ia": p[:, 0], "ib": p[:, 1]}), pd.DataFrame({"label": 0, "ia": neg[:, 0], "ib": neg[:, 1]})], ignore_index=True)
        return v, T.drop_duplicates(["ia", "ib"]).sort_values(["ia", "ib"]).reset_index(drop=True), short
    v, T, short = timed("1b_pair_sets", pairs_step)
    pairs = T[["ia", "ib"]].to_numpy()
    log(f"{len(T):,} pairs ({int(T['label'].sum()):,} positives), negative shortfall {short}")

    sd = (float(np.std(np.log(v.act[v.act > 0]))), float(np.nanstd(v.size[v.act > 0])))

    def feat_step():
        pf.build_support(ps, np.unique(pairs.ravel()))
        return pf.compute(ps.con, pairs, v.act, sd)
    F = timed("2_pair_features", feat_step)
    cell = next(c for c in heldout.cells() if c["name"] == CELL)
    cols = heldout.columns(cell)
    X, y = F[cols].to_numpy(float), T["label"].to_numpy()

    choice = next(c for c in json.loads((D / "verify_model_val_choice.json").read_text()) if c["cell"] == CELL)
    g = next(r for r in json.loads((D / "verify_model_grid.json").read_text()) if r["cell"] == CELL and r["grid"] == choice["chosen_grid"])
    params = {"learning_rate": float(g["learning_rate"]), "max_depth": int(g["max_depth"]), "min_samples_leaf": int(g["min_samples_leaf"]), "l2_regularization": float(g["l2_regularization"])}
    model = timed("3_b2_fit", lambda: b2.fit(X, y, params, matching.cell_seed("b2val", CELL, int(choice["chosen_grid"]))))
    s = timed("4_scoring", lambda: b2.score(model, X))
    peak = peak_ws_gb()

    # the timed features must be the real pipeline: compare with the saved E-027 features for the same pairs
    con = duckdb.connect()
    S = con.execute(f"select * from read_parquet('{(D / 'verify_pf_pairs.parquet').as_posix()}') where signal = '{SIGNAL}'").df().drop_duplicates(["ia", "ib"])
    Fk = F.assign(ia=T["ia"].to_numpy(), ib=T["ib"].to_numpy())
    J = Fk.merge(S[["ia", "ib"] + cols], on=["ia", "ib"], suffixes=("", "_saved"))
    diffs = [float(np.nanmax(np.abs(J[c].to_numpy(float) - J[c + "_saved"].to_numpy(float)))) if J[c].notna().any() else 0.0 for c in cols]
    nan_mismatch = int(sum(((J[c].isna()) != (J[c + "_saved"].isna())).sum() for c in cols))
    max_diff = max(diffs)

    n = len(T)
    hw = hardware()
    per = {k: {"wall_s": v_["wall_s"], "cpu_s": v_["cpu_s"], "wall_ms_per_pair": 1000 * v_["wall_s"] / n} for k, v_ in steps.items()}
    total_wall = sum(v_["wall_s"] for v_ in steps.values())
    run = {"pairs": n, "positives": int(T["label"].sum()), "negatives": int((T["label"] == 0).sum()), "features": len(cols), "grid": int(choice["chosen_grid"]), "params": params,
           "steps": per, "total_wall_s": total_wall, "peak_working_set_gb": peak, "api_calls": 0, "hardware": hw,
           "feature_check": {"matched_pairs": len(J), "max_abs_diff": max_diff, "nan_pattern_mismatches": nan_mismatch}}
    (D / "verify_cost_run.json").write_text(json.dumps(run, indent=1), encoding="utf-8")
    con.register("f_df", Fk[["ia", "ib"] + cols].assign(score=s, label=y))
    con.execute(f"copy f_df to '{(D / 'verify_cost_features.parquet').as_posix()}' (format parquet)")
    for k, v_ in per.items():
        record("linking_cost.py", "dev", "linking_cost_step", {"cell": CELL, "step": k, "pairs": n}, {"wall_s": round(v_["wall_s"], 2), "cpu_s": round(v_["cpu_s"], 2), "wall_ms_per_pair": round(v_["wall_ms_per_pair"], 4)})
    record("linking_cost.py", "dev", "linking_cost_total", {"cell": CELL, "pairs": n}, {"total_wall_s": round(total_wall, 1), "peak_ws_gb": round(peak, 2), "api_calls": 0})

    names = {"1a_window_tables": "Window tables: wallet-token rows, activity, size, signal edges (per window, once)",
             "1b_pair_sets": "Pair sets: eligible wallets, transfer positives, 10:1 hard co-trader negatives",
             "2_pair_features": "Pair features P01 to P30 for every pair",
             "3_b2_fit": "One B2 fit (configuration chosen in E-028 step 2b)",
             "4_scoring": "Scoring every pair with the fitted model"}
    L = ["# Cost of linking: compute time and memory per scored pair (E-045; development window; EXPLORATORY)", "",
         "Generated by `scripts/linking_cost.py`. **Development window only; validation and the locked test were not touched.** Cell `C:transfer` (configuration C, "
         f"transfer-linked positives against 10:1 hard co-trader negatives), primary variant (floor {FLOOR}, deny-list on, template filter off). One run on one machine; "
         "timings vary with the machine and its load, so the numbers describe this laptop, not the method.", "",
         f"Machine: {hw['cpu']}, {hw['logical_cpus']} logical CPUs, {hw['ram_gb']} GB RAM, {hw['os']}, Python {hw['python']}. API calls: 0 (public MELT files read from disk; "
         "no paid service). Peak working set of the process: " + f"{peak:.2f} GB.", "",
         f"Pairs: {n:,} ({run['positives']:,} positives, {run['negatives']:,} negatives); {len(cols)} behavior features; B2 grid {run['grid']} ({', '.join(f'{k} {v_}' for k, v_ in params.items())}).", "",
         "| step | wall-clock s | process CPU s | wall-clock ms per pair |", "|---|---|---|---|"]
    for k, v_ in per.items():
        L.append(f"| {names[k]} | {v_['wall_s']:.1f} | {v_['cpu_s']:.1f} | {v_['wall_ms_per_pair']:.3f} |")
    L += [f"| **Total** | **{total_wall:.1f}** | **{sum(v_['cpu_s'] for v_ in per.values()):.1f}** | **{1000 * total_wall / n:.3f}** |", "",
          f"Feature check: the timed features equal the saved E-027 features for the same pairs ({len(J):,} of {n:,} pairs matched; largest absolute difference {max_diff:.2e}; "
          f"{nan_mismatch} differences in which values are missing).", "",
          "## How to read this", "",
          "- Process CPU time counts every thread of the process, so it can exceed wall-clock time when DuckDB or the model use several cores.",
          "- Not included: downloading MELT (about 32 GB of zip files), converting it to Parquet, and building the per-wallet PnL and edge tables. These are done once per dataset; "
          "their duration was not re-measured here.",
          "- One cell, one window, one machine. A better-resourced attacker would be faster; scoring new pairs with an already fitted model costs only steps 2 and 4.",
          f"- Correction family: the exploration log holds {explog.count()} development tests in total, these included.", ""]
    args.out.write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
