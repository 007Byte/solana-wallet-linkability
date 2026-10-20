"""Independent check of F-05 (scripts/followup_planted_effect.py). Development window; placebo anchors only.

Without calling the producing script: (1) the pool OLS is recomputed from the normal equations and the pseudo-seed draws are rebuilt by a separate loop (only the project's bin helpers and the seed
function `matching.cell_seed` are shared); (2) every intervention is rebuilt at CANDIDATE level instead of by formula: the earlier buyers of each pseudo-seed are an explicit array of event counts (from
the saved histogram), planted wallets are explicit extra entries (A: G entries of k = ceil(s x events); B: the same slots as fresh addresses of at most 3 events; C: the binomial thinning of each
address's events with the rotated slots as fresh singletons), R5 and the crowd are then counted from those arrays; (3) the statistic, the per-draw bootstrap and the detection shares are recomputed and
compared with the saved per-draw values (1e-9) and with the logged rows (1e-4); (4) the reproduction gate and the outcome rules are re-derived from the recomputed numbers; (5) the report contains no
identifier-like string. `--corrupt` damages copies (a draw value, a planted count, a logged detection share) and requires the checks to FAIL.
Not covered: the saved pool and histogram themselves (scripts/verify_placebo_diagnostics.py), the logic of the frozen statistic (scripts/verify_sweep.py).

    python scripts/verify_followup_planted_effect.py [--corrupt]
"""
import csv
import json
import re
import sys

import duckdb
import numpy as np
import pandas as pd

from wallet_linking import config
from wallet_linking.eval import matching

D = config.REPO_ROOT / "data" / "derived"
E_MIN, M_MIN, N_DRAWS, N_PLACEBO, BOOT = 15, 5, 300, 4, 500
G_GRID, S_GRID, RHO_GRID = [1, 2, 3, 5, 8, 12, 20], [0.4, 0.8], [0.1, 0.25, 0.5]
FAILS: list[str] = []


def check(ok: bool, msg: str) -> None:
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        FAILS.append(msg)


def run(corrupt: bool = False) -> None:
    con = duckdb.connect()
    rd = lambda n: con.execute(f"select * from read_parquet('{(D / n).as_posix()}')").df()
    pool, hist, kols, saved = rd("verify_pd_dev_pool.parquet"), rd("verify_pd_dev_hist.parquet"), rd("verify_pd_dev_kols.parquet"), rd("followup_f05_draws.parquet")
    if corrupt:
        saved = saved.copy()
        saved.loc[saved.index[500], "mean_d"] += 0.01
    ev, crowd, R5 = pool["events"].to_numpy(float), pool["crowd"].to_numpy(float), pool["R5"].to_numpy(float)
    sel = ev >= E_MIN
    X = np.column_stack([np.ones(sel.sum()), np.log(ev[sel]), np.log(crowd[sel])])
    y = np.log(R5[sel] + 0.5)
    bb = np.linalg.solve(X.T @ X, X.T @ y)
    resid = np.full(len(pool), np.nan)
    resid[sel] = y - X @ bb
    # candidate-level earlier buyers of every pool anchor
    wix = {w: i for i, w in enumerate(pool["wallet"])}
    cand = {}
    for w, g in hist.groupby("wallet"):
        cand[wix[w]] = np.repeat(g["k"].to_numpy(), g["c"].to_numpy()).astype(np.int64)
    ok_rc = all(abs(cand[i].sum() / ev[i] - crowd[i]) < 1e-9 and int((cand[i] >= M_MIN).sum()) == int(R5[i]) for i in list(cand)[:3000])
    check(ok_rc, "the saved histogram reproduces R5 and the crowd of 3,000 pool anchors at candidate level")
    # draws, rebuilt
    P = pool.copy()
    for key, col, q in (("tbin", "tokens", 10), ("ebin", "events", 10), ("rbin", "med_rank", 5)):
        P[key] = matching.rank_bins(P[col].to_numpy(), q)
    kb = [(matching.bin_of(P["tokens"].to_numpy(), P["tbin"].to_numpy(), 10, r.tokens), matching.bin_of(P["events"].to_numpy(), P["ebin"].to_numpy(), 10, r.events),
           matching.bin_of(P["med_rank"].to_numpy(), P["rbin"].to_numpy(), 5, r.med_rank), r.events) for r in kols.itertuples()]
    groups = {}
    for i, (a, b, c) in enumerate(zip(P["tbin"], P["ebin"], P["rbin"])):
        groups.setdefault((a, b, c), []).append(i)
    groups = {k: np.array(v) for k, v in groups.items()}
    rng = np.random.default_rng(matching.cell_seed("null", E_MIN, M_MIN))
    draws = []
    for _ in range(N_DRAWS):
        used, pk_list, pl_list = set(), [], []
        for a, b, c, e_ in kb:
            if e_ < E_MIN or (a, b, c) not in groups:
                continue
            idx = groups[(a, b, c)]
            idx = idx[ev[idx] >= E_MIN]
            if len(idx) < N_PLACEBO + 1:
                continue
            pk = int(rng.choice(idx))
            rest = idx[(idx != pk) & ~np.isin(idx, list(used))]
            if len(rest) < N_PLACEBO:
                continue
            ps = rng.choice(rest, size=N_PLACEBO, replace=False)
            used.update(int(x) for x in ps)
            pk_list.append(pk)
            pl_list.append(ps)
        draws.append((np.array(pk_list), np.array(pl_list)))
    # interventions at candidate level
    def counts(arrs, E0):
        R = np.array([(a >= M_MIN).sum() for a in arrs], float)
        c = np.array([a.sum() for a in arrs], float) / E0
        return R, c
    def stat(d, level, R, c, pks, pls):
        r = np.log(R + 0.5) - (bb[0] + bb[1] * np.log(ev[pks]) + bb[2] * np.log(c))
        dk = r - resid[pls].mean(axis=1)
        br = np.random.default_rng(matching.cell_seed("f05_boot", level, d))
        bm = dk[br.integers(0, len(dk), (BOOT, len(dk)))].mean(axis=1)
        return float(dk.mean()), float(np.percentile(bm, 2.5)), float(np.percentile(bm, 97.5))
    levels = [("base", None, None, None)] + [(f"A_G{G}_s{s}", "A", G, s) for s in S_GRID for G in G_GRID] + [(f"B_G{G}_s{s}", "B", G, s) for s in S_GRID for G in G_GRID] + [(f"C_rho{r}", "C", r, None) for r in RHO_GRID]
    mine = {}
    for name, fam, a, s in levels:
        for d, (pks, pls) in enumerate(draws):
            E0 = ev[pks]
            base = [cand[int(p)] for p in pks]
            if fam is None:
                arrs = base
            elif fam == "A":
                arrs = [np.r_[b, np.full(a + (1 if corrupt and a == 5 else 0), int(np.ceil(s * e)))] for b, e in zip(base, E0)]
            elif fam == "B":
                arrs = []
                for b, e in zip(base, E0):
                    slots = a * int(np.ceil(s * e))
                    arrs.append(np.r_[b, np.full(slots // 3, 3), [slots % 3] if slots % 3 else []].astype(np.int64))
            else:
                rg = np.random.default_rng(matching.cell_seed("f05_rot", a, d))
                arrs = []
                for b in base:
                    kept = rg.binomial(b, 1 - a)
                    arrs.append(np.r_[kept[kept > 0], np.ones(int((b - kept).sum()), dtype=np.int64)])
            R, c = counts(arrs, E0)
            mine[(name, d)] = stat(d, name, R, c, pks, pls)
    # (3) compare with the saved per-draw values
    sv = saved.set_index(["level", "draw"])
    worst = max(max(abs(sv.loc[k, "mean_d"] - v[0]), abs(sv.loc[k, "lo"] - v[1]), abs(sv.loc[k, "hi"] - v[2])) for k, v in mine.items())
    check(len(sv) == len(mine) and worst < 1e-9, f"every per-draw reading of {len(levels)} levels x {N_DRAWS} draws rebuilt at candidate level equals the saved one (largest difference {worst:.1e})")
    summ = {}
    for name, *_ in levels:
        m = np.array([mine[(name, d)][0] for d in range(N_DRAWS)])
        summ[name] = {"mean_D": m.mean(), "sd_D": m.std(ddof=1), "detected_excess": float(np.mean([mine[(name, d)][1] > 0 for d in range(N_DRAWS)])),
                      "detected_deficit": float(np.mean([mine[(name, d)][2] < 0 for d in range(N_DRAWS)]))}
    # (4) gate and logged rows
    lg = pd.read_csv(config.REPO_ROOT / "results" / "exploration_log.csv")
    lg = lg[(lg["script"] == "placebo_diagnostics.py") & (lg["test"] == "null_contrast_adjusted")]
    logged = [json.loads(r) for p, r in zip(lg["params"], lg["result"]) if json.loads(p) == {"e": 15, "m": 5}][-1]
    check(abs(summ["base"]["mean_D"] - logged["mean"]) < 5.1e-5 and abs(summ["base"]["sd_D"] - logged["se"]) < 5.1e-5, f"the no-intervention reading reproduces the logged null contrast (mean {summ['base']['mean_D']:+.4f}, SD {summ['base']['sd_D']:.4f})")
    log_path = config.REPO_ROOT / "followup_results" / "followup_log.csv"
    rows = {}
    with open(log_path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["script"] == "followup_planted_effect.py" and r["test"] == "f05_cell":
                rows[json.loads(r["params"])["level"]] = json.loads(r["result"])
    if corrupt and rows:
        rows = {k: dict(v) for k, v in rows.items()}
        rows["A_G5_s0.4"]["detected_excess"] = round(rows["A_G5_s0.4"]["detected_excess"] + 0.2, 4)
    check(len(rows) == len(levels), f"{len(levels)} logged f05_cell rows found ({len(rows)})")
    bad = sum(1 for n, v in summ.items() if n in rows and any(abs(rows[n][k] - v[k]) > 1e-4 for k in ("mean_D", "sd_D", "detected_excess", "detected_deficit")))
    check(bad == 0, f"every logged cell equals the recomputed mean, SD and detection shares ({bad} mismatches)")
    # outcome rules re-derived
    A = {s: next((G for G in G_GRID if summ[f"A_G{G}_s{s}"]["detected_excess"] >= 0.8), None) for s in S_GRID}
    B_hidden = all(summ[f"B_G{G}_s{s}"]["detected_excess"] <= 0.10 for s in S_GRID for G in G_GRID)
    C_hit = [r for r in RHO_GRID if summ[f"C_rho{r}"]["mean_D"] <= -0.181]
    v = None
    with open(log_path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["script"] == "followup_planted_effect.py" and r["test"] == "f05_verdict":
                v = json.loads(r["result"])
    txt_a = {s: (f"G = {A[s]}" if A[s] else "not detectable") for s in S_GRID}
    ok_v = v is not None and all((txt_a[s].startswith("not") and "not detectable" in v["A"][f"s={s}"]) or (not txt_a[s].startswith("not") and txt_a[s] in v["A"][f"s={s}"]) for s in S_GRID) \
        and (("hides the insiders" in v["B"]) == B_hidden) and (("can reproduce" in v["C"]) == bool(C_hit))
    check(ok_v, f"the logged outcome rules equal the rules applied to the recomputed numbers (A {A}, B hidden {B_hidden}, C reproduces at {C_hit})")
    out = config.REPO_ROOT / "followup_results" / "followup_planted_effect.md"
    if out.exists():
        t = out.read_text(encoding="utf-8")
        check(not re.search(r"\d{15,}", t) and not re.search(r"[1-9A-HJ-NP-Za-km-z]{32,}", t), "the report contains no identifier-like string")


def main() -> None:
    if "--corrupt" not in sys.argv:
        run()
        print(f"\n{'ALL CHECKS PASSED' if not FAILS else str(len(FAILS)) + ' CHECK(S) FAILED'}")
        sys.exit(1 if FAILS else 0)
    run(corrupt=True)
    print(f"\n{len(FAILS)} CHECK(S) FAILED under corruption (the verifier must fail here)")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
