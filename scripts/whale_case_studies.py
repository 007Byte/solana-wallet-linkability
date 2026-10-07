"""Whale case studies: who entered before the biggest winners, and does it recur beyond chance?

Pre-specified (before looking at results):
- Whales are ranked by total swap_pnl_sol over (wallet, token) cells that spent >= 1 SOL.
  Set A: top 5 overall. Set B: top 5 among wallets with 10-300 such tokens and dev in < 50% of them.
- Events: each whale's 5 largest cells by swap_pnl_sol where the whale was NOT the first buyer (order >= 2); the
  whale's own first-buyer cells are counted and reported, but carry no predecessors.
- Predecessors of an event: wallets whose first buy in that token came earlier (smaller order).
- Statistic: R2 / R3 = number of distinct wallets that are predecessors in >= 2 / >= 3 of the whale's events.
- Null: re-draw each event's token 1,000 times from other tokens that have at least as many buyers as the event's
  order, take the first (order - 1) buyers as predecessors, and recompute R2 / R3. 'global' draws from all tokens,
  'time-matched' only from tokens that started within +-3 days of the event (bot populations drift over time).
  p = (1 + #null >= observed) / (1 + draws).

Usage: python scripts/whale_case_studies.py [--draws 1000] [--seed 1]
"""
import argparse
from pathlib import Path

import duckdb
import numpy as np

from wallet_linking import config

MIN_SPENT = 1.0
DAY = 86400


def _seed_labels() -> dict[str, str]:
    """Known KOL wallets (from the git-ignored private/ seed file) are shown only as KOL_001-style ids, never as addresses."""
    labels: dict[str, str] = {}
    for f in sorted((config.REPO_ROOT / "private").glob("kolscan_leaderboard_wallets_*.txt")):
        wallets = [x.strip() for x in f.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")]
        for i, w in enumerate(wallets, 1):
            labels.setdefault(w, f"KOL_{i:03d}")
        break  # one seed file for now; a proper seed table with stable ids replaces this
    return labels


LABELS = _seed_labels()


def tag(wallet: str) -> str:
    return LABELS.get(wallet, wallet[:8])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--draws", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--events", type=int, default=5)
    ap.add_argument("--table", default=str(config.REPO_ROOT / "data" / "derived" / "wallet_token_pnl_pre.parquet"))
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "results" / "whale_case_studies.md")
    args = ap.parse_args()

    con = duckdb.connect()
    tmp = config.REPO_ROOT / "data" / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    con.execute(f"set memory_limit='8GB'; set temp_directory='{tmp.as_posix()}'; set preserve_insertion_order=false; set threads=4")
    T = args.table.replace("\\", "/")
    con.execute(f"""create or replace table buyers as
        select dense_rank() over (order by mint) mint_id, dense_rank() over (order by wallet) wallet_id, mint, wallet,
               first_buy_ts ts, rank() over (partition by mint order by first_buy_key) ord,
               sol_spent, swap_pnl_sol, is_dev, xfer_in, xfer_out
        from read_parquet('{T}') where first_buy_key is not null""")

    # ---- whale selection (A and B)
    con.execute(f"""create or replace table wal as
        select wallet, any_value(wallet_id) wid, count(*) tokens, sum(sol_spent) spent, sum(swap_pnl_sol) pnl,
               avg(is_dev::int) dev_share, avg((ord <= 10)::int) early10, avg((xfer_in > 0 or xfer_out > 0)::int) xfer_share
        from buyers where sol_spent >= {MIN_SPENT} group by wallet""")
    sets = {
        "A": con.execute("select wallet, wid, tokens, spent, pnl, dev_share, early10, xfer_share from wal order by pnl desc limit 5").fetchall(),
        "B": con.execute("select wallet, wid, tokens, spent, pnl, dev_share, early10, xfer_share from wal "
                         "where tokens between 10 and 300 and dev_share < 0.5 order by pnl desc limit 5").fetchall(),
    }

    # ---- arrays for the null: buyers of each token in entry order
    a = con.execute("select mint_id, wallet_id, ts, ord from buyers order by mint_id, ord, wallet_id").fetchnumpy()
    mint_id, wid, ts = a["mint_id"], a["wallet_id"], a["ts"]
    n_tok = int(mint_id.max())                       # mint_id is a dense_rank starting at 1
    count = np.bincount(mint_id, minlength=n_tok + 1)  # buyers per token, indexed by mint_id
    start = np.cumsum(count) - count                   # offset of each token's slice in the sorted arrays
    t_first = np.full(n_tok + 1, -10**12, dtype=np.int64)
    nz = np.nonzero(count)[0]
    t_first[nz] = ts[start[nz]]                        # first buyer's timestamp = token start
    rng = np.random.default_rng(args.seed)

    def recur(preds):
        ids, k = np.unique(np.concatenate(preds), return_counts=True) if preds else (np.array([]), np.array([]))
        return int((k >= 2).sum()), int((k >= 3).sum()), (int(k.max()) if len(k) else 0)

    lines = ["# Whale case studies (pre-migration)", "",
             "Method fixed before looking at results; see `scripts/whale_case_studies.py`. SOL, swap-only PnL, "
             f"cells with at least {MIN_SPENT:g} SOL spent. {args.draws:,} null draws per event.", ""]
    summary = []
    for label, whales in sets.items():
        lines += [f"## Set {label}", ""]
        for w, whale_id, tokens, spent, pnl, dev_share, early10, xfer_share in whales:
            ev = con.execute(f"""select mint_id, mint, ord, ts, swap_pnl_sol, sol_spent from buyers
                where wallet = '{w}' and sol_spent >= {MIN_SPENT} order by swap_pnl_sol desc limit {args.events * 4}""").fetchall()
            first_cells = [e for e in ev if e[2] == 1]
            use = [e for e in ev if e[2] >= 2][: args.events]
            top5_first = sum(1 for e in ev[: args.events] if e[2] == 1)
            lines.append(f"### {label}: `{tag(w)}`  tokens {tokens:,}, spent {spent:,.0f}, gain {pnl:,.0f} SOL "
                         f"(ROI {pnl / spent:.2f}), early-10 share {early10:.0%}, dev share {dev_share:.0%}, transfers in {xfer_share:.0%} of tokens")
            lines.append(f"- {top5_first} of its 5 biggest gains were as the first buyer (no predecessors); using its 5 largest gains with order >= 2.")
            if len(use) < 2:
                lines += ["- Fewer than 2 usable events; skipped.", ""]
                continue
            obs_preds, per_event = [], []
            for mid, mint, o, t, g, sp in use:
                lo = start[mid]
                pr = wid[lo: lo + o - 1]
                obs_preds.append(pr)
                per_event.append((mint[:8], int(o), float(g), int(len(pr))))
            r2, r3, rmax = recur(obs_preds)
            nulls = {}
            for kind in ("global", "time-matched"):
                draws = []
                pools = []
                for (mid, mint, o, t, g, sp) in use:
                    ok = count >= o
                    ok[mid] = False
                    if kind == "time-matched":
                        ok &= np.abs(t_first - t) <= 3 * DAY
                    pools.append(np.nonzero(ok)[0])
                picks = [rng.choice(p, size=args.draws) if len(p) else None for p in pools]
                for d in range(args.draws):
                    preds = []
                    for j, (mid, mint, o, t, g, sp) in enumerate(use):
                        if picks[j] is None:
                            continue
                        lo = start[picks[j][d]]
                        s = wid[lo: lo + o - 1]
                        preds.append(s[s != whale_id])
                    draws.append(recur(preds) if preds else (0, 0, 0))
                nulls[kind] = np.array(draws)
            lines.append("")
            lines.append("| event (token, order, gain SOL, #predecessors) | |")
            lines.append("|---|---|")
            for m, o, g, n in per_event:
                lines.append(f"| `{m}` | order {o}, gain {g:,.0f}, {n:,} predecessors |")
            lines.append("")
            lines.append(f"Observed: wallets recurring before the whale in >=2 events: **{r2}**, >=3: **{r3}**, max events together: {rmax}")
            row = {"set": label, "wallet": tag(w), "events": len(use), "R2": r2, "R3": r3}
            for kind, arr in nulls.items():
                p2 = (1 + (arr[:, 0] >= r2).sum()) / (1 + len(arr))
                p3 = (1 + (arr[:, 1] >= r3).sum()) / (1 + len(arr))
                lines.append(f"- null ({kind}): R2 mean {arr[:, 0].mean():.1f} (95th pct {np.percentile(arr[:, 0], 95):.0f}), "
                             f"R3 mean {arr[:, 1].mean():.2f} (95th pct {np.percentile(arr[:, 1], 95):.0f}); p(R2) = {p2:.3f}, p(R3) = {p3:.3f}")
                row[f"null_R2_{kind}"] = round(float(arr[:, 0].mean()), 1)
                row[f"p_R2_{kind}"] = round(float(p2), 3)
                row[f"p_R3_{kind}"] = round(float(p3), 3)
            # who recurs, with their general profile
            ids, k = np.unique(np.concatenate(obs_preds), return_counts=True)
            rec = ids[k >= 2]
            if len(rec):
                top = rec[np.argsort(-k[k >= 2])][:6]
                ks = dict(zip(ids.tolist(), k.tolist()))
                rows = con.execute(f"""select wallet, any_value(wallet_id), count(*) tokens, round(avg((ord <= 10)::int), 2) early10,
                         bool_or(is_dev) dev from buyers where wallet_id in ({','.join(map(str, top.tolist()))}) group by wallet""").fetchall()
                lines.append("")
                lines.append("| recurring predecessor | events together | tokens traded overall | early-10 share overall | ever dev |")
                lines.append("|---|---|---|---|---|")
                for wl, wi, nt, e10, dv in sorted(rows, key=lambda r: (-ks[r[1]], r[1])):
                    lines.append(f"| `{tag(wl)}` | {ks[wi]} | {nt:,} | {e10:.0%} | {dv} |")
            lines.append("")
            summary.append(row)
    lines += ["## Summary", "", "| set | whale | events | R2 | R3 | null R2 (global) | p R2 (global) | p R2 (time-matched) | p R3 (time-matched) |",
              "|---|---|---|---|---|---|---|---|---|"]
    for r in summary:
        lines.append(f"| {r['set']} | `{r['wallet']}` | {r['events']} | {r['R2']} | {r['R3']} | {r['null_R2_global']} | "
                     f"{r['p_R2_global']} | {r['p_R2_time-matched']} | {r['p_R3_time-matched']} |")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
