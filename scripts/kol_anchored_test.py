"""EXPLORATORY KOL-anchored test (RQ-b, hypothesis H3). Development and validation windows only.

Question: do wallets LINKED to a KOL anchor (by funder, transfer, bundle or swap evidence) enter a token before the anchor more
often than matched control wallets that traded the same tokens? Measured as the excess of the before-share (ties dropped).
Pre-registered pieces (docs/PREREGISTRATION.md): anchor = seed wallet with 20+ tokens first bought in the window; an event is a buy
where the anchor was not the first buyer and spent at least 1 SOL; at least 5 usable events per anchor; Benjamini-Hochberg across
anchors; placebo anchors (ordinary wallets with the same eligibility); effect with a bootstrap interval.

Not yet agreed or built (so everything here is EXPLORATORY): gate G0, the shared null model and the full deny-list. Used instead:
controls matched within strata of (tokens traded decile, usual entry-rank quintile), a minimal deny-list (MELT exchange accounts,
other seed wallets, hub wallets with degree > HUB_DEGREE in the swap/bundle/transfer graphs), and a permutation test within strata.

The locked test window is NOT run here (it is run once, under the agreed protocol); asking for it is an error.

Usage: python scripts/kol_anchored_test.py [--windows dev val] [--perms 1000] [--placebo-per-kol 3]
"""
import argparse
import time
import zlib
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from wallet_linking import config
from wallet_linking.baselines import kol_stats
from wallet_linking.eval import splits
from wallet_linking.seeds import registry

MIN_TOKENS, MIN_EVENTS, MIN_SPENT, HUB_DEGREE = 20, 5, 1.0, 200
SIGNALS = ["funder", "transfer", "bundle", "swap"]
SETS = {"funder": ["funder"], "transfer": ["transfer"], "bundle": ["bundle"], "swap": ["swap"], "any signal": SIGNALS}
T0 = time.time()


def log(msg: str) -> None:
    print(f"  [{time.time() - T0:5.0f}s] {msg}", flush=True)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--windows", nargs="+", default=["dev", "val"])
    ap.add_argument("--perms", type=int, default=1000)
    ap.add_argument("--placebo-per-kol", type=int, default=3)
    ap.add_argument("--out", type=Path, default=config.REPO_ROOT / "results" / "kol_anchored_test.md")
    args = ap.parse_args()
    if "test" in args.windows:
        raise SystemExit("The locked test window is run once, under the agreed protocol. Not available in this exploratory script.")
    D = config.REPO_ROOT / "data" / "derived"
    priv = config.REPO_ROOT / "private"
    ids = registry.load(priv)
    rng = np.random.default_rng(7)

    con = duckdb.connect()
    con.execute("set memory_limit='10GB'; set threads=4; set preserve_insertion_order=false")
    con.execute(f"create view pnl as select * from read_parquet('{(D / 'wallet_token_pnl_pre.parquet').as_posix()}')")
    con.execute(f"create table wid as select wallet, id from read_parquet('{(D / 'wallet_ids.parquet').as_posix()}')")
    con.register("kol_df", pd.DataFrame({"wallet": list(ids), "kid": [ids[w] for w in ids]}))
    con.execute("create table kol as select * from kol_df")
    ex = [x.strip() for x in (config.raw_dir() / "bundle" / "exchange_account.txt").read_text().splitlines() if x.strip()]
    con.register("ex_df", pd.DataFrame({"wallet": ex}))
    for s in SIGNALS:
        con.execute(f"create table e_{s} as select a, b from read_parquet('{(D / f'edges_{s}.parquet').as_posix()}')")
    hubs = " union ".join(f"select id from (select a id from e_{s} union all select b from e_{s}) group by id having count(*) > {HUB_DEGREE}"
                          for s in ("transfer", "swap", "bundle"))
    con.execute(f"create table deny as select wallet from wid where id in ({hubs}) union select wallet from ex_df")
    n_deny = con.execute("select count(*) from deny").fetchone()[0]
    con.execute("""create table wstrat as select wallet, ntile(10) over (order by tokens) * 10 + ntile(5) over (order by coalesce(med_rank, 1e9)) stratum
        from (select wallet, count(*) filter (where n_swaps > 0) tokens, median(entry_rank) med_rank from pnl group by wallet) where tokens > 0""")
    log(f"setup done; deny-list has {n_deny:,} wallets (exchange accounts and hubs)")

    lines = ["# KOL-anchored test (EXPLORATORY)", "",
             "Hypothesis H3 of `docs/PREREGISTRATION.md`, run **before** gate G0, the shared null model and the full deny-list exist, so it is "
             "exploratory. **Development and validation windows only; the locked test was not run.** Counts and pseudonymous ids only.", "",
             "Question: do wallets linked to a KOL anchor enter a token before the anchor more often than matched control wallets that traded "
             "the same tokens? 'Excess' = linked before-share minus the stratum-matched control before-share (ties dropped). "
             f"Anchor = 20+ tokens first bought in the window and at least {MIN_EVENTS} events (not the first buyer, 1+ SOL spent). "
             f"Controls are matched on tokens-traded decile and usual entry-rank quintile; {args.perms} permutations within strata; "
             "Benjamini-Hochberg across anchors; placebo anchors are ordinary wallets with the same eligibility.", ""]
    summary = []
    for win in args.windows:
        a, b = splits.bounds(win)
        con.execute(f"""create or replace table cw as select wallet, mint, first_buy_key kA, entry_rank, sol_spent from pnl
                        where first_buy_ts >= {a} and first_buy_ts < {b} and n_swaps > 0""")
        con.execute(f"""create or replace table cnt as select wallet, count(*) tokens_w,
                        count(*) filter (where entry_rank >= 2 and sol_spent >= {MIN_SPENT} and kA is not null) events_w from cw group by wallet""")
        kol_anchors = con.execute(f"select k.kid, c.wallet, c.tokens_w from cnt c join kol k using (wallet) where c.tokens_w >= {MIN_TOKENS} and c.events_w >= {MIN_EVENTS}").df()
        pool = con.execute(f"""select wallet, tokens_w from cnt where tokens_w >= {MIN_TOKENS} and events_w >= {MIN_EVENTS}
                               and wallet not in (select wallet from kol) and wallet not in (select wallet from deny)""").df()
        edges_q = np.quantile(kol_anchors["tokens_w"], [0.25, 0.5, 0.75])
        kol_anchors["bin"] = np.digitize(kol_anchors["tokens_w"], edges_q)
        pool["bin"] = np.digitize(pool["tokens_w"], edges_q)
        picks = []
        for bn, n in kol_anchors["bin"].value_counts().items():
            cand = pool[pool["bin"] == bn]
            picks.append(cand.sample(n=min(len(cand), n * args.placebo_per_kol), random_state=int(rng.integers(1e9))))
        placebo = pd.concat(picks).reset_index(drop=True)
        placebo["kid"] = [f"P{i + 1:03d}" for i in range(len(placebo))]
        anch = pd.concat([kol_anchors.assign(grp="KOL")[["kid", "wallet", "grp"]], placebo.assign(grp="placebo")[["kid", "wallet", "grp"]]])
        con.register("anch_df", anch)
        con.execute("create or replace table anch as select * from anch_df")
        log(f"{win}: {len(kol_anchors)} KOL anchors and {len(placebo)} placebo anchors")

        con.execute(f"""create or replace table ev as select a.kid, a.grp, a.wallet awallet, c.mint, c.kA from anch a join cw c using (wallet)
                        where c.entry_rank >= 2 and c.sol_spent >= {MIN_SPENT} and c.kA is not null""")
        con.execute("""create or replace table pc as select p.mint, p.wallet, p.first_buy_key bk from pnl p
                       where p.first_buy_key is not null and p.mint in (select distinct mint from ev)
                         and p.wallet not in (select wallet from deny) and p.wallet not in (select wallet from kol)""")
        rel = con.execute("""select e.kid, e.grp, p.wallet, sum((p.bk < e.kA)::int) as "before", sum((p.bk = e.kA)::int) as "same", sum((p.bk > e.kA)::int) as "after"
                             from ev e join pc p on p.mint = e.mint and p.wallet <> e.awallet group by e.kid, e.grp, p.wallet""").df()
        log(f"{win}: {len(rel):,} (anchor, wallet) rows over {con.execute('select count(*) from ev').fetchone()[0]:,} events")
        nb_sql = " union all ".join(
            f"""select a.kid, w.wallet, '{s}' sig from anch a join wid wa on wa.wallet = a.wallet join e_{s} e on e.a = wa.id join wid w on w.id = e.b
                union all select a.kid, w.wallet, '{s}' from anch a join wid wa on wa.wallet = a.wallet join e_{s} e on e.b = wa.id join wid w on w.id = e.a"""
            for s in SIGNALS)
        flags = con.execute(f"""select kid, wallet, {', '.join(f"bool_or(sig = '{s}') as {s}" for s in SIGNALS)} from ({nb_sql}) group by kid, wallet""").df()
        strat = con.execute("select wallet, stratum from wstrat").df()
        rel = rel.merge(flags, on=["kid", "wallet"], how="left").merge(strat, on="wallet", how="left")
        rel[SIGNALS] = rel[SIGNALS].fillna(False).astype(bool)
        rel = rel.dropna(subset=["stratum"])
        con.register("rel_df", rel)
        con.execute(f"copy rel_df to '{(D / f'kol_rel_{win}.parquet').as_posix()}' (format parquet)")   # intermediate (has addresses; data/ is git-ignored)
        ties = rel["same"].sum() / max(1, (rel["before"] + rel["same"] + rel["after"]).sum())

        lines += [f"## {win} window", "", f"{len(kol_anchors)} KOL anchors, {len(placebo)} placebo anchors, share of co-presences that were ties "
                  f"(same transaction position): {ties:.1%}.", "",
                  "| linked by | group | anchors with linked co-traders | median linked wallets | mean excess (95% CI) | anchors with excess > 0 | BH q < 0.05 |",
                  "|---|---|---|---|---|---|---|"]
        for set_name, cols in SETS.items():
            for grp in ("KOL", "placebo"):
                res = []
                for kid, sub in rel[rel["grp"] == grp].groupby("kid"):
                    s = sub.assign(linked=sub[cols].any(axis=1))
                    r = kol_stats.excess_early_rate(s[["linked", "before", "after", "stratum"]], perms=args.perms if grp == "KOL" else max(200, args.perms // 4),
                                                    seed=zlib.crc32(kid.encode()) % 10**6)
                    if r:
                        res.append((kid, r))
                if not res:
                    lines.append(f"| {set_name} | {grp} | 0 | | | | |")
                    continue
                ex_ = [r["excess"] for _, r in res]
                m, lo, hi = kol_stats.bootstrap_mean_ci(ex_) if len(ex_) > 1 else (ex_[0], float("nan"), float("nan"))
                q = kol_stats.benjamini_hochberg([r["p"] for _, r in res])
                nsig = sum(x < 0.05 for x in q)
                lines.append(f"| {set_name} | {grp} | {len(res)} | {int(np.median([r['n_linked'] for _, r in res]))} | {m:+.3f} ({lo:+.3f}, {hi:+.3f}) | "
                             f"{sum(e > 0 for e in ex_)} of {len(res)} | {nsig} |")
                summary.append((win, set_name, grp, len(res), m, lo, hi, nsig))
                if grp == "KOL" and nsig:
                    lines.append(f"|  | KOL anchors with q < 0.05 ({set_name}) | " + ", ".join(k for (k, _), qq in zip(res, q) if qq < 0.05) + " | | | | |")
            log(f"{win}: finished '{set_name}'")
        lines.append("")

    lines += ["## How to read this", "",
              "- A positive mean excess with an interval above zero, clearly larger than the placebo row, would support H3 for that evidence type. "
              "Intervals that include zero, or KOL rows no different from placebo rows, mean no support.",
              "- **Swap and bundle links put the linked wallet in the same transaction or slot as the anchor**, so their entries are mostly ties and "
              "cannot show 'before'; read the funder and transfer rows. **Transfer links** can be mechanically 'before' (a sender must have held the tokens).",
              "- Exploratory: no gate G0, no shared null model, minimal deny-list, matching on only two features. Linked-wallet counts are small for "
              "funder links (few KOL wallets have one). Do not quote these as confirmatory results."]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
