"""Independent check of results/h1_by_source.md (E-046). Does not import scripts/h1_by_source.py.

Recomputes, from the saved E-016 intermediates and the seed lists in private/: the pool fit (normal equations instead of lstsq), the
per-anchor log-ratios (pandas merge instead of a group loop), the list memberships (own parser of the seed files), every group mean,
count, share above 0 and percentile bootstrap interval (same resampling scheme and seeds), and the difference of the two snapshot groups;
then compares each with the numbers printed in the results file (tolerance 0.0005, the file's rounding). Checks that the full sample
reproduces E-016. `--corrupt` edits one printed number in a copy and requires the check to FAIL.

    python scripts/verify_h1_by_source.py [--corrupt]
"""
import re
import sys
import zlib
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
D, P = ROOT / "data" / "derived", ROOT / "private"
RES = ROOT / "results" / "h1_by_source.md"
FILES = {"feb20": "kolscan_wayback_2025-02-20_wallets.txt", "mar08": "kolscan_wayback_2025-03-08_wallets.txt",
         "mar19": "kolscan_wayback_2025-03-19_wallets.txt", "current": "kolscan_leaderboard_wallets_2026-10-07.txt"}
fails = 0


def check(ok: bool, msg: str) -> None:
    global fails
    print(("PASS " if ok else "FAIL ") + msg)
    fails += 0 if ok else 1


def seed(*parts) -> int:
    return zlib.crc32("|".join(str(p) for p in parts).encode()) % (2 ** 32)


def boot(x, s, n=2000):
    x = np.asarray(x, float)
    m = np.random.default_rng(s).choice(x, size=(n, len(x)), replace=True).mean(axis=1)
    return x.mean(), np.quantile(m, 0.025), np.quantile(m, 0.975)


def nums(line):
    return [float(v) for v in re.findall(r"[+-]?\d+\.\d+", line)]


def main(text: str) -> None:
    con = duckdb.connect()
    an = con.execute(f"select wallet, events, crowd, R5, is_kol from read_parquet('{(D / 'verify_sweep_anchors.parquet').as_posix()}') where events >= 15").df()
    pl = con.execute(f"select kol, placebo from read_parquet('{(D / 'verify_sweep_plc.parquet').as_posix()}') where e = 15 and arm = 'events'").df()
    pool = an[~an["is_kol"]]
    X = np.column_stack([np.ones(len(pool)), np.log(pool["events"]), np.log(pool["crowd"])])
    y = np.log(pool["R5"] + 0.5).to_numpy()
    beta = np.linalg.solve(X.T @ X, X.T @ y)
    an["adj"] = np.log(an["R5"] + 0.5) - (beta[0] + beta[1] * np.log(an["events"]) + beta[2] * np.log(an["crowd"]))
    adj = an.set_index("wallet")["adj"]
    m = pl.merge(adj.rename("padj"), left_on="placebo", right_index=True).groupby("kol")["padj"].mean()
    r = (adj[m.index] - m).rename("ratio").reset_index()
    r = r.rename(columns={r.columns[0]: "kol"})          # the index keeps adj's name ("wallet")
    full = boot(r["ratio"], seed("sweep", 15, "events", "adj", 5))
    check(abs(full[0] + 0.181) < 0.0005 and abs(full[1] + 0.251) < 0.0005 and abs(full[2] + 0.113) < 0.0005, f"full sample reproduces E-016: {full[0]:+.3f} ({full[1]:+.3f}, {full[2]:+.3f}), {len(r)} anchors")
    lines = text.splitlines()
    for key, fn in FILES.items():
        ws = {x.strip() for x in (P / fn).read_text(encoding="utf-8").splitlines() if x.strip() and not x.strip().startswith("#")}
        r[key] = r["kol"].isin(ws)
    labels = {"feb20": "| 20 Feb 2025 board", "mar08": "| 8 Mar 2025 board", "mar19": "| 19 Mar 2025 board", "current": "| current page"}
    for key, lab in labels.items():
        x = r.loc[r[key], "ratio"].to_numpy()
        mean, lo, hi = boot(x, seed("h1_by_source", key))
        row = next(l for l in lines if l.startswith(lab))
        n_printed = int(row.split("|")[2])
        v = nums(row)
        check(n_printed == len(x) and all(abs(a - b) < 0.0005 for a, b in zip(v[:3], (mean, lo, hi))), f"{key}: {len(x)} anchors, {mean:+.3f} ({lo:+.3f}, {hi:+.3f}) matches the file")
    a = r.loc[r["feb20"], "ratio"].to_numpy()
    b = r.loc[~r["feb20"], "ratio"].to_numpy()
    for lab, x, key in (("| on the 20 Feb", a, "on_feb20"), ("| only on later", b, "later_only")):
        mean, lo, hi = boot(x, seed("h1_by_source", key))
        row = next(l for l in lines if l.startswith(lab))
        check(int(row.split("|")[2]) == len(x) and all(abs(p - q) < 0.0005 for p, q in zip(nums(row)[:3], (mean, lo, hi))), f"{key}: {len(x)} anchors, {mean:+.3f} ({lo:+.3f}, {hi:+.3f}) matches the file")
    rng = np.random.default_rng(seed("h1_by_source", "difference"))
    da = rng.choice(a, size=(2000, len(a)), replace=True).mean(axis=1)
    db = rng.choice(b, size=(2000, len(b)), replace=True).mean(axis=1)
    d, dlo, dhi = a.mean() - b.mean(), *np.quantile(da - db, [0.025, 0.975])
    row = next(l for l in lines if l.startswith("Difference"))
    check(all(abs(p - q) < 0.0005 for p, q in zip(nums(row)[:3], (d, dlo, dhi))), f"difference {d:+.3f} ({dlo:+.3f}, {dhi:+.3f}) matches the file")
    check(not re.search(r"[1-9A-HJ-NP-Za-km-z]{32,44}", text), "no address-like string in the results file")


if __name__ == "__main__":
    text = RES.read_text(encoding="utf-8")
    if "--corrupt" in sys.argv:
        text = text.replace("| 8 Mar 2025 board | 54 | -0.193", "| 8 Mar 2025 board | 54 | -0.183", 1)
        main(text)
        print("CORRUPT MODE: " + ("DETECTED (check failed as it should)" if fails else "NOT DETECTED"))
        sys.exit(0 if fails else 1)
    main(text)
    print("ALL CHECKS PASSED" if not fails else f"{fails} CHECK(S) FAILED")
    sys.exit(1 if fails else 0)
