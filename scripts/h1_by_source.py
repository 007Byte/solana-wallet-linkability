"""H1 primary statistic by leaderboard list and snapshot date of the seeds (experiment E-046; EXPLORATORY, DEVELOPMENT WINDOW ONLY).

The H1 seeds come from four public leaderboard lists: three archived boards dated 20 Feb, 8 Mar and 19 Mar 2025 and the current page
(saved 7 Oct 2026). All post-date the development window, so every seed is chosen with hindsight (X-18); the 20 Feb 2025 board is the only
list dated inside the data period. This script asks whether the H1 deficit depends on the list a seed came from (X-47; docs/KOL_SEEDS.md
rule 5).

It reads the saved development intermediates of E-016 (`data/derived/verify_sweep_anchors.parquet`, `verify_sweep_plc.parquet`, written by
scripts/threshold_sweep.py) and the four seed lists in the git-ignored `private/` folder. It recomputes the primary cell (e = 15, m = 5,
events arm, size-adjusted residual: OLS on the placebo pool of log(R + 0.5) on log events and log crowd; per anchor, the residual minus the
mean residual of its matched placebos) and refuses to report unless it reproduces E-016 (mean -0.181, interval -0.251 to -0.113 with the
E-016 seed). It then reports the mean per-anchor log-ratio within each list (groups overlap: most seeds are on several lists), within two
non-overlapping groups (seeds on the 20 Feb 2025 board; seeds only on later lists) and their difference. Percentile bootstrap over anchors,
2,000 resamples, seeds from the cell name. Counts and pseudonymous statistics only: no address is printed or written. Every test is logged
to the exploration log. Validation and the locked test are not touched.

    python scripts/h1_by_source.py [--no-log] [--out FILE]
"""
import argparse
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from wallet_linking import config
from wallet_linking.eval import explog, matching
from wallet_linking.seeds import registry

E, M, ARM, BOOT = 15, 5, "events", 2000
LISTS = [("20 Feb 2025 board (inside the data period)", "feb20", "kolscan_wayback_2025-02-20_wallets.txt"),
         ("8 Mar 2025 board", "mar08", "kolscan_wayback_2025-03-08_wallets.txt"),
         ("19 Mar 2025 board", "mar19", "kolscan_wayback_2025-03-19_wallets.txt"),
         ("current page (saved 7 Oct 2026)", "current", "kolscan_leaderboard_wallets_2026-10-07.txt")]
E016 = (-0.181, -0.251, -0.113)


def per_anchor(anchors: pd.DataFrame, plc: pd.DataFrame) -> pd.DataFrame:
    """Per KOL anchor at the primary cell: size-adjusted residual minus the mean residual of its matched placebos (as scripts/threshold_sweep.py)."""
    sub = anchors[anchors["events"] >= E]
    kols, pool = sub[sub["is_kol"]], sub[~sub["is_kol"]]
    X = np.column_stack([np.ones(len(pool)), np.log(pool["events"]), np.log(pool["crowd"])])
    y = np.log(pool[f"R{M}"] + 0.5).to_numpy()
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    pool_adj = pd.Series(y - X @ beta, index=pool["wallet"].to_numpy())
    kol_adj = pd.Series(np.log(kols[f"R{M}"] + 0.5).to_numpy() - (beta[0] + beta[1] * np.log(kols["events"].to_numpy()) + beta[2] * np.log(kols["crowd"].to_numpy())),
                        index=kols["wallet"].to_numpy())
    p = plc[(plc["e"] == E) & (plc["arm"] == ARM)]
    rows = [(w, float(kol_adj[w] - pool_adj[g["placebo"].to_numpy()].mean())) for w, g in p.groupby("kol")]
    return pd.DataFrame(rows, columns=["wallet", "ratio"]).sort_values("wallet").reset_index(drop=True)


def boot_diff(a: np.ndarray, b: np.ndarray, seed: int) -> tuple[float, float, float]:
    rng = np.random.default_rng(seed)
    da = rng.choice(a, size=(BOOT, len(a)), replace=True).mean(axis=1)
    db = rng.choice(b, size=(BOOT, len(b)), replace=True).mean(axis=1)
    d = da - db
    return float(a.mean() - b.mean()), *[float(v) for v in np.quantile(d, [0.025, 0.975])]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "results" / "h1_by_source.md")
    args = ap.parse_args()
    record = (lambda *a, **k: None) if args.no_log else (lambda *a, **k: explog.log_test(*a, **k))
    D, P = config.REPO_ROOT / "data" / "derived", config.REPO_ROOT / "private"
    con = duckdb.connect()
    anchors = con.execute(f"select * from read_parquet('{(D / 'verify_sweep_anchors.parquet').as_posix()}')").df()
    plc = con.execute(f"select * from read_parquet('{(D / 'verify_sweep_plc.parquet').as_posix()}')").df()
    R = per_anchor(anchors, plc)
    full = matching.boot_ci(R["ratio"].to_numpy(), BOOT, matching.cell_seed("sweep", E, ARM, "adj", M))
    assert all(abs(round(x, 3) - y) < 1e-9 for x, y in zip(full, E016)), f"does not reproduce E-016: {full}"
    member = {key: set(registry.read_seed_file(P / fn)) for _, key, fn in LISTS}
    for _, key, _ in LISTS:
        R[key] = R["wallet"].isin(member[key])
    assert R[[k for _, k, _ in LISTS]].any(axis=1).all(), "an anchor is on none of the four lists"

    L = ["# H1 primary statistic by leaderboard list and snapshot date (E-046; development window; EXPLORATORY)", "",
         "Generated by `scripts/h1_by_source.py`. **Development window only; validation and the locked test were not touched.** Primary cell of E-016 "
         f"(e = {E}, m = {M}, events arm, size-adjusted residual); log-ratio = anchor residual minus the mean residual of its matched placebos (0 = no difference, "
         "below 0 = fewer recurring early wallets than size-matched placebos). Percentile bootstrap over anchors, 2,000 resamples. Counts and pseudonymous statistics only.", "",
         f"Reproduction of E-016: {len(R)} KOL anchors, mean {full[0]:+.3f} ({full[1]:+.3f}, {full[2]:+.3f}); E-016 reports -0.181 (-0.251, -0.113). Reproduced.", "",
         "## By list (groups overlap: a seed can be on several lists)", "",
         "| list | KOL anchors | mean log-ratio (95% CI) | share > 0 | bootstrap seed |", "|---|---|---|---|---|"]
    record("h1_by_source.py", "dev", "h1_by_source_reproduce", {"e": E, "m": M, "arm": ARM}, {"anchors": len(R), "mean": round(full[0], 4), "ci_lo": round(full[1], 4), "ci_hi": round(full[2], 4)})
    for label, key, _ in LISTS:
        x = R.loc[R[key], "ratio"].to_numpy()
        seed = matching.cell_seed("h1_by_source", key)
        mean, lo, hi = matching.boot_ci(x, BOOT, seed)
        share = float(np.mean(x > 0)) if len(x) else float("nan")
        L.append(f"| {label} | {len(x)} | {mean:+.3f} ({lo:+.3f}, {hi:+.3f}) | {share:.0%} | {seed} |")
        record("h1_by_source.py", "dev", "h1_by_list", {"list": key, "e": E, "m": M, "arm": ARM}, {"anchors": len(x), "mean": round(mean, 4), "ci_lo": round(lo, 4), "ci_hi": round(hi, 4), "seed": seed})
    a = R.loc[R["feb20"], "ratio"].to_numpy()
    b = R.loc[~R["feb20"], "ratio"].to_numpy()
    L += ["", "## Snapshot date (non-overlapping groups)", "", "| group | KOL anchors | mean log-ratio (95% CI) | share > 0 | bootstrap seed |", "|---|---|---|---|---|"]
    for label, x, key in (("on the 20 Feb 2025 board", a, "on_feb20"), ("only on later lists (8 Mar 2025, 19 Mar 2025 or the current page)", b, "later_only")):
        seed = matching.cell_seed("h1_by_source", key)
        mean, lo, hi = matching.boot_ci(x, BOOT, seed)
        L.append(f"| {label} | {len(x)} | {mean:+.3f} ({lo:+.3f}, {hi:+.3f}) | {float(np.mean(x > 0)):.0%} | {seed} |")
        record("h1_by_source.py", "dev", "h1_by_snapshot_group", {"group": key, "e": E, "m": M, "arm": ARM}, {"anchors": len(x), "mean": round(mean, 4), "ci_lo": round(lo, 4), "ci_hi": round(hi, 4), "seed": seed})
    seed = matching.cell_seed("h1_by_source", "difference")
    d, dlo, dhi = boot_diff(a, b, seed)
    L += ["", f"Difference (on the 20 Feb 2025 board minus only on later lists): {d:+.3f} ({dlo:+.3f}, {dhi:+.3f}); independent bootstrap of the two groups, seed {seed}.", ""]
    record("h1_by_source.py", "dev", "h1_by_snapshot_difference", {"e": E, "m": M, "arm": ARM}, {"n_a": len(a), "n_b": len(b), "diff": round(d, 4), "ci_lo": round(dlo, 4), "ci_hi": round(dhi, 4), "seed": seed})
    L += ["## How to read this", "",
          "- Exploratory, development window, after the H1 contrast had been seen (X-09). It cannot change a class of the confirmatory runs (E-021, E-023).",
          "- Every list post-dates the development window (1 Dec 2024 to 14 Jan 2025), so no group is free of hindsight selection; the 20 Feb 2025 board is only the closest to the period.",
          "- The groups are small and the lists overlap heavily, so an interval that includes the full-sample estimate is not evidence that the lists agree, and a difference may be undetectable.",
          f"- Correction family: the exploration log holds {explog.count()} development tests in total, these included.", ""]
    args.out.write_text("\n".join(L), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
