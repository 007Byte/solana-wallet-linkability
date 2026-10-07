"""KOL overlap check: how many wallets from public KOL lists appear in our MELT data, and how active are they?

Reads seed files (one address per line, page rank order, `#` lines ignored) from the git-ignored private/ folder; by default every
`private/kolscan_*wallets*.txt`. Pseudonymous ids come from the registry (`private/kol_registry.csv`) so a wallet keeps its id across
lists. Writes results/kol_overlap.md with COUNTS AND PSEUDONYMOUS IDS ONLY; no addresses and no names ever go in results/.

Gate G-KOL (docs/PHASES.md): at least 30 seed wallets, each with 100+ swaps and 50+ tokens in the data. This script counts
launch-phase (pre-migration) activity only. For a list with a date in its file name it also counts wallets that had ALREADY traded
in our data (50+ tokens first bought) before that date, which is the evidence that matters for "were active KOL wallets then".

Usage: python scripts/kol_overlap.py [--seeds FILE [FILE ...]]
"""
import argparse
import datetime as dt
import re
from pathlib import Path

import duckdb
import pandas as pd

from wallet_linking import config
from wallet_linking.seeds import registry

MIN_SWAPS, MIN_TOKENS, GATE = 100, 50, 30
DATE = re.compile(r"20\d\d-\d\d-\d\d")


def label_of(path: Path) -> tuple[str, str | None]:
    d = DATE.search(path.name)
    kind = "archived page" if "wayback" in path.name else "current page"
    return (f"{kind} {d.group(0)}" if d else path.stem), (d.group(0) if d else None)


def main() -> None:
    priv = config.REPO_ROOT / "private"
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", type=Path, nargs="*", default=None)
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "results" / "kol_overlap.md")
    args = ap.parse_args()
    files = args.seeds or sorted(priv.glob("kolscan_*wallets*.txt"))
    ids = registry.extend(priv, files)
    sources = [(label_of(f), registry.read_seed_file(f)) for f in files]

    derived = config.REPO_ROOT / "data" / "derived"
    con = duckdb.connect()
    con.execute("set memory_limit='6GB'; set threads=4")
    wid = (derived / "wallet_ids.parquet").as_posix()
    pnl = (derived / "wallet_token_pnl_pre.parquet").as_posix()
    total = con.execute(f"select count(*) from read_parquet('{wid}')").fetchone()[0]

    all_wallets = sorted({w for _, ws in sources for w in ws}, key=lambda w: ids[w])
    con.register("u", pd.DataFrame({"wallet": all_wallets}))
    stats = {r[0]: r[1:] for r in con.execute(f"""
        select p.wallet, count(*) filter (where p.n_swaps > 0), sum(p.n_swaps), round(sum(p.sol_spent)), round(sum(p.swap_pnl_sol)),
               round(median(p.entry_rank)), strftime(to_timestamp(min(p.first_buy_ts)), '%Y-%m-%d'),
               strftime(to_timestamp(max(p.first_buy_ts)), '%Y-%m-%d')
        from u join read_parquet('{pnl}') p using (wallet) group by p.wallet""").fetchall()}
    present = {w for w, in con.execute(f"select u.wallet from u join read_parquet('{wid}') w using (wallet)").fetchall()}
    meets = {w for w, s in stats.items() if s[0] >= MIN_TOKENS and s[1] >= MIN_SWAPS}

    lines = ["# KOL overlap check (counts and pseudonymous ids only)", "",
             f"{len(sources)} public leaderboard list(s), {len(all_wallets)} distinct addresses in total. Addresses and names are not stored here.",
             "", "| list | addresses | in our MELT data | meeting the activity rule | already traded in our data before the list date (50+ tokens) |",
             "|---|---|---|---|---|"]
    for (label, date), ws in sources:
        before = "n/a"
        if date and date > "2025-03-02":
            before = "n/a (list is later than our data)"
        elif date:
            ts = int(dt.datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc).timestamp())
            con.register("s", pd.DataFrame({"wallet": ws}))
            n = con.execute(f"""select count(*) from (select s.wallet from s join read_parquet('{pnl}') p using (wallet)
                                where p.first_buy_ts <= {ts} and p.n_swaps > 0 group by s.wallet having count(*) >= {MIN_TOKENS})""").fetchone()[0]
            before = f"{n} of {len(ws)}"
        lines.append(f"| {label} | {len(ws)} | {sum(w in present for w in ws)} | {sum(w in meets for w in ws)} | {before} |")
    lines += ["",
              f"- Distinct wallets across all lists: **{len(all_wallets)}**; in our MELT data: **{sum(w in present for w in all_wallets)}**; "
              f"meeting the per-wallet rule ({MIN_SWAPS}+ swaps and {MIN_TOKENS}+ tokens, launch phase only): **{len(meets)}**. "
              f"Gate G-KOL needs {GATE}.", "",
              "| id | on lists (page rank) | tokens | swaps | SOL spent | swap PnL (SOL) | median entry rank | first buy | last buy |",
              "|---|---|---|---|---|---|---|---|---|"]
    for w in all_wallets:
        if w not in stats:
            continue
        s = stats[w]
        where = ", ".join(f"{lab.split()[-1]} r{ws.index(w) + 1}" for (lab, _), ws in sources if w in ws)
        lines.append(f"| {ids[w]} | {where} | {s[0]:,} | {s[1]:,} | {s[2]:,.0f} | {s[3]:,.0f} | {('-' if s[4] is None else format(s[4], '.0f'))} | {s[5]} | {s[6]} |")
    lines += ["", "## What this does and does not show", "",
              "- Shows: KOL-labelled wallets exist in our data, and many traded heavily across the Dec 2024 to Feb 2025 window.",
              "- Archived pages dated inside or just after the data window show who was on a public leaderboard then; the last column counts "
              "how many of those wallets had already traded in our data by that date.",
              "- Limits: leaderboard winners are a biased sample; MELT sees only the launch phase and the first hour after migration; "
              "a miss may mean the wallet is absent from MELT or the address was mis-copied (a match is self-verifying)."]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:12]))
    print(f"written to {args.out}")


if __name__ == "__main__":
    main()
