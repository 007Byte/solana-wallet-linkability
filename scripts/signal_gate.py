"""Gate: are there enough usable linking signals, do they agree beyond chance, and do they discriminate?

Signals (wallet-pair edges, pre- and post-migration trades together):
  funder    wallets whose first signer (bundle/first_sig_signer.jsonl) is the same, excluding exchange signers,
            only clusters of 2-100 wallets ("tight"); larger clusters are reported but not used as edges
  bundle    wallets that trade in the same MELT bundle (bundle2sig_filtered.pkl), bundles with <= 20 wallets
  swap      wallets in the same multi-wallet swap row (2-20 wallets)
  transfer  wallets in the same token-transfer row (2-20 wallets; pre-migration only, post has none)

Pass criteria, fixed before running:
  G1 size        >= 3 signals with >= 50,000 pairs
  G2 agreement   lift (observed overlap / overlap expected if independent, within wallets present in both signals)
                 >= 5 with >= 1,000 overlapping pairs, for >= 4 of the 6 signal pairs
  G3 negatives   rate at which pairs of wallets funded by the SAME EXCHANGE (known unrelated) are linked by
                 bundle/swap/transfer is <= 1/5 of the rate for tight same-funder pairs; measured only among wallets
                 that have at least one bundle/swap/transfer edge (so coverage does not decide the answer)

Usage: python scripts/signal_gate.py
"""
import itertools
import time
from pathlib import Path

import duckdb
import pandas as pd

from wallet_linking import config
from validate_data import load_pickle  # noqa: E402  (scripts/ is on sys.path when run as a script)

SHIFT = 4294967296
MAX_ROW = 20
MAX_TIGHT = 100
MIN_PAIRS = 50_000
MIN_LIFT = 5.0
MIN_OVERLAP = 1_000
EX_SAMPLE = 1_500          # wallets sampled per exchange for negative pairs
RANDOM_PAIRS = 5_000_000
OUT = config.REPO_ROOT / "results" / "signal_gate.md"
t0 = time.time()
LINES: list[str] = []


def say(s: str = "") -> None:
    print(s, flush=True)
    LINES.append(s)


def step(msg: str) -> None:
    print(f"  [{time.time() - t0:5.0f}s] {msg}", flush=True)


def main() -> None:
    raw = config.raw_dir()
    pre = (config.parquet_dir() / "pre_migration_tx").as_posix() + "/*.parquet"
    post = (config.parquet_dir() / "post_migration_tx_1hour").as_posix() + "/*.parquet"
    con = duckdb.connect()
    tmp = config.REPO_ROOT / "data" / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    con.execute(f"set memory_limit='8GB'; set temp_directory='{tmp.as_posix()}'; set preserve_insertion_order=false; set threads=4")
    q = lambda s: con.execute(s).fetchone()[0]

    step("wallet dictionary")
    con.execute(f"""create or replace temp table wal as select wallet, row_number() over () id from (
        select distinct wallet from (select unnest(map_keys(trader_map)) wallet from read_parquet('{pre}'))
        union select distinct wallet from (select unnest(map_keys(trader_map)) wallet from read_parquet('{post}')))""")

    # ---- swap and transfer rows (2..20 wallets)
    step("swap / transfer legs")
    con.execute(f"""create or replace temp table swap_rows as
        select row_number() over () rid, trader_map from (
          select trader_map from read_parquet('{pre}') where type in ('swap','mint&swap') and cardinality(trader_map) between 2 and {MAX_ROW}
          union all select trader_map from read_parquet('{post}') where cardinality(trader_map) between 2 and {MAX_ROW})""")
    con.execute(f"""create or replace temp table xfer_rows as
        select row_number() over () rid, trader_map from read_parquet('{pre}')
        where type = 'transfer' and cardinality(trader_map) between 2 and {MAX_ROW}""")
    big_swap = q(f"select count(*) from read_parquet('{pre}') where type in ('swap','mint&swap') and cardinality(trader_map) > {MAX_ROW}") + \
               q(f"select count(*) from read_parquet('{post}') where cardinality(trader_map) > {MAX_ROW}")
    big_xfer = q(f"select count(*) from read_parquet('{pre}') where type = 'transfer' and cardinality(trader_map) > {MAX_ROW}")
    for nm, tbl in (("swap", "swap_rows"), ("transfer", "xfer_rows")):
        con.execute(f"create or replace temp table legs_{nm} as select t.rid, w.id from (select rid, unnest(map_keys(trader_map)) wallet from {tbl}) t join wal w using (wallet)")
        con.execute(f"""create or replace temp table e_{nm} as select distinct a.id a, b.id b, a.id * {SHIFT} + b.id k
            from legs_{nm} a join legs_{nm} b on a.rid = b.rid and a.id < b.id""")
        step(f"{nm} pairs built")

    # ---- bundle
    step("bundle")
    b2s = load_pickle(raw / "bundle" / "bundle2sig_filtered.pkl")
    df = pd.DataFrame([(str(b), s) for b, sigs in b2s.items() for s in sigs], columns=["bundle", "sig"])
    con.register("b2s", df)
    con.execute(f"""create or replace temp table bw as select distinct b.bundle, w.id from (
            select signature, unnest(map_keys(trader_map)) wallet from read_parquet('{pre}') where signature in (select sig from b2s)
            union all select signature, unnest(map_keys(trader_map)) from read_parquet('{post}') where signature in (select sig from b2s)) t
        join b2s b on b.sig = t.signature join wal w on w.wallet = t.wallet""")
    big_bundles = q(f"select count(*) from (select bundle from bw group by 1 having count(*) > {MAX_ROW})")
    con.execute(f"""create or replace temp table e_bundle as select distinct a.id a, b.id b, a.id * {SHIFT} + b.id k
        from bw a join bw b on a.bundle = b.bundle and a.id < b.id
        where a.bundle not in (select bundle from bw group by 1 having count(*) > {MAX_ROW})""")
    step("bundle pairs built")

    # ---- funder
    step("funder")
    fs_path = (raw / "bundle" / "first_sig_signer.jsonl").as_posix()
    ex = [x.strip() for x in (raw / "bundle" / "exchange_account.txt").read_text().splitlines() if x.strip()]
    con.register("ex", pd.DataFrame({"signer": ex}))
    con.execute(f"""create or replace temp table fw as select distinct w.id, f.signer
        from (select distinct account, signer from read_json('{fs_path}', format='newline_delimited')
              where account is not null and signer is not null) f join wal w on w.wallet = f.account""")
    con.execute("create or replace temp table fsize as select signer, count(*) n, signer in (select signer from ex) is_exchange from fw group by signer")
    sizes = con.execute("select count(*), quantile_cont(n,[0.5,0.9,0.99]), max(n), count(*) filter (where n between 2 and 100), "
                        f"sum(n) filter (where n between 2 and {MAX_TIGHT} and not is_exchange), sum(n) filter (where n > {MAX_TIGHT} and not is_exchange), "
                        "sum(n) filter (where is_exchange), count(*) filter (where is_exchange) from fsize").fetchone()
    con.execute(f"""create or replace temp table e_funder as select distinct least(a.id,b.id) a, greatest(a.id,b.id) b, least(a.id,b.id) * {SHIFT} + greatest(a.id,b.id) k
        from fw a join fw b on a.signer = b.signer and a.id < b.id
        where a.signer in (select signer from fsize where n between 2 and {MAX_TIGHT} and not is_exchange)""")
    step("funder pairs built")

    names = ["funder", "bundle", "swap", "transfer"]
    for nm in names:
        con.execute(f"create or replace temp table w_{nm} as select a id from e_{nm} union select b from e_{nm}")
    derived = config.REPO_ROOT / "data" / "derived"
    derived.mkdir(parents=True, exist_ok=True)
    for nm in names:
        con.execute(f"copy (select a, b, k from e_{nm}) to '{(derived / f'edges_{nm}.parquet').as_posix()}' (format parquet, compression zstd)")
    con.execute(f"copy (select wallet, id from wal) to '{(derived / 'wallet_ids.parquet').as_posix()}' (format parquet, compression zstd)")
    step("edge tables saved")

    # ================= G1
    say("# Signal gate")
    say("")
    say("Fixed criteria are in `scripts/signal_gate.py`. Pre- and post-migration trades, 7.0M wallets in the dictionary.")
    say("")
    say("## G1: size of each signal")
    say("")
    say("| signal | distinct pairs | wallets in any pair | share of all wallets |")
    say("|---|---|---|---|")
    total_w = q("select count(*) from wal")
    pair_n = {}
    for nm in names:
        pair_n[nm] = q(f"select count(*) from e_{nm}")
        nw = q(f"select count(*) from w_{nm}")
        say(f"| {nm} | {pair_n[nm]:,} | {nw:,} | {nw / total_w:.1%} |")
    say("")
    say(f"Funder clusters: {sizes[0]:,} signers (median {sizes[1][0]:.0f}, 90th pct {sizes[1][1]:.0f}, 99th pct {sizes[1][2]:.0f}, largest {sizes[2]:,}); "
        f"{sizes[3]:,} are tight (2-{MAX_TIGHT}) and cover {int(sizes[4] or 0):,} wallets; wallets in larger non-exchange clusters (not used as edges): {int(sizes[5] or 0):,}; "
        f"exchange signers: {sizes[7]} covering {int(sizes[6] or 0):,} wallets.")
    say(f"Excluded as too large: {big_swap:,} swap rows and {big_xfer:,} transfer rows with more than {MAX_ROW} wallets; {big_bundles:,} bundles with more than {MAX_ROW} wallets.")
    g1 = sum(1 for nm in names if pair_n[nm] >= MIN_PAIRS) >= 3
    say("")
    say(f"**G1 {'PASS' if g1 else 'FAIL'}**: {sum(1 for nm in names if pair_n[nm] >= MIN_PAIRS)} of 4 signals have >= {MIN_PAIRS:,} pairs (need 3).")

    # ================= G2
    say("")
    say("## G2: do independent signals agree beyond chance?")
    say("")
    say("| signal X | signal Y | wallets in both | overlapping pairs | expected if independent | lift |")
    say("|---|---|---|---|---|---|")
    ok = 0
    for x, y in itertools.combinations(names, 2):
        con.execute(f"create or replace temp table u as select id from w_{x} intersect select id from w_{y}")
        nu = q("select count(*) from u")
        xu = q(f"select count(*) from e_{x} where a in (select id from u) and b in (select id from u)")
        yu = q(f"select count(*) from e_{y} where a in (select id from u) and b in (select id from u)")
        ov = q(f"select count(*) from e_{x} join e_{y} using (k)")
        exp = xu * yu / (nu * (nu - 1) / 2) if nu > 1 else 0.0
        lift = ov / exp if exp > 0 else float("inf") if ov else 0.0
        good = lift >= MIN_LIFT and ov >= MIN_OVERLAP
        ok += good
        say(f"| {x} | {y} | {nu:,} | {ov:,} | {exp:,.2f} | {lift:,.1f}{'' if good else ' (below bar)'} |")
        step(f"lift {x}-{y}")
    say("")
    say(f"**G2 {'PASS' if ok >= 4 else 'FAIL'}**: {ok} of 6 signal pairs clear lift >= {MIN_LIFT:g} with >= {MIN_OVERLAP:,} overlapping pairs (need 4).")

    # ================= G3
    say("")
    say("## G3: known negatives (wallets funded by the same exchange) vs same-funder pairs")
    say("")
    con.execute("create or replace temp table e_other as select k from e_bundle union select k from e_swap union select k from e_transfer")
    con.execute("create or replace temp table qw as select row_number() over () idx, id from (select a id from (select a, b from e_bundle union all select a, b from e_swap union all select a, b from e_transfer) union select b from (select a, b from e_bundle union all select a, b from e_swap union all select a, b from e_transfer))")
    nq = q("select count(*) from qw")

    def rate(label: str, pairs_sql: str):
        r = con.execute(f"""select count(*), count(*) filter (where b.k is not null), count(*) filter (where s.k is not null),
                                   count(*) filter (where x.k is not null), count(*) filter (where o.k is not null)
            from ({pairs_sql}) p left join e_bundle b on b.k = p.k left join e_swap s on s.k = p.k
                 left join e_transfer x on x.k = p.k left join e_other o on o.k = p.k""").fetchone()
        return label, r

    rows = []
    rows.append(rate("same-funder tight pairs (both wallets can be linked)",
                     "select k from e_funder where a in (select id from qw) and b in (select id from qw)"))
    rows.append(rate("same-EXCHANGE pairs (known unrelated)", f"""
        select least(a.id,b.id) * {SHIFT} + greatest(a.id,b.id) k from (
            select id, signer, row_number() over (partition by signer order by random()) rn from fw
            where signer in (select signer from fsize where is_exchange) and id in (select id from qw)) a
        join (select id, signer, row_number() over (partition by signer order by random()) rn from fw
            where signer in (select signer from fsize where is_exchange) and id in (select id from qw)) b
          on a.signer = b.signer and a.id < b.id and a.rn <= {EX_SAMPLE} and b.rn <= {EX_SAMPLE}"""))
    con.execute(f"""create or replace temp table rp as
        select least(a.id, b.id) * {SHIFT} + greatest(a.id, b.id) k from
          (select 1 + cast(floor(random() * {nq}) as bigint) i, 1 + cast(floor(random() * {nq}) as bigint) j from range({RANDOM_PAIRS})) s
          join qw a on a.idx = s.i join qw b on b.idx = s.j where a.id <> b.id""")
    rows.append(rate("random pairs among linkable wallets", "select k from rp"))
    say("| pair group | pairs tested | linked by bundle | by swap | by transfer | by any of the three |")
    say("|---|---|---|---|---|---|")
    stats = {}
    for label, r in rows:
        n = r[0]
        stats[label] = (n, r[4] / n if n else float("nan"))
        say(f"| {label} | {n:,} | {r[1]:,} ({r[1] / n:.3%}) | {r[2]:,} ({r[2] / n:.3%}) | {r[3]:,} ({r[3] / n:.3%}) | {r[4]:,} ({r[4] / n:.3%}) |")
    pos = stats["same-funder tight pairs (both wallets can be linked)"]
    neg = stats["same-EXCHANGE pairs (known unrelated)"]
    base = stats["random pairs among linkable wallets"]
    ratio = pos[1] / neg[1] if neg[1] else float("inf")
    g3 = neg[0] >= 10_000 and ratio >= 5
    say("")
    say(f"Linkable wallets (at least one bundle/swap/transfer edge): {nq:,}. Same-funder rate / same-exchange rate = {ratio:,.1f}x; "
        f"same-funder rate / random rate = {pos[1] / base[1] if base[1] else float('inf'):,.1f}x.")
    say(f"**G3 {'PASS' if g3 else 'FAIL'}**: need >= 5x and >= 10,000 negative pairs tested (tested {neg[0]:,}).")
    # ---- supplementary (not a gate): tougher baseline = wallets that bought the same token within 30 s
    pnl = (config.REPO_ROOT / "data" / "derived" / "wallet_token_pnl_pre.parquet").as_posix()
    con.execute(f"""create or replace temp table cb as select p.mint, w.id, p.first_buy_ts ts
        from read_parquet('{pnl}') p join wal w on w.wallet = p.wallet
        where p.first_buy_ts is not null and w.id in (select id from qw)
          and p.mint in (select mint from (select distinct mint from read_parquet('{pnl}')) using sample 4000 rows)""")
    con.execute(f"""create or replace temp table cp as select distinct a.id * {SHIFT} + b.id k from cb a join cb b
        on a.mint = b.mint and a.id < b.id and abs(a.ts - b.ts) <= 30""")
    nco = q("select count(*) from cp")
    co = con.execute("select count(*) filter (where o.k is not null) from cp p left join e_other o on o.k = p.k").fetchone()[0]
    cof = con.execute("select count(*) filter (where f.k is not null) from cp p left join e_funder f on f.k = p.k").fetchone()[0]
    say("")
    say("## Supplementary: a tougher baseline than random pairs")
    say("")
    say(f"Pairs of linkable wallets that bought the same token within 30 s of each other (4,000 random tokens): {nco:,} pairs. "
        f"{co:,} ({co / nco:.3%}) are linked by bundle/swap/transfer and {cof:,} ({cof / nco:.3%}) by shared funder, "
        f"against {pos[1]:.1%} (bundle/swap/transfer) for same-funder pairs: {pos[1] / (co / nco) if co else float('inf'):,.0f}x the co-trader rate.")
    say("")
    say(f"## Verdict: {'PASS, all three gates' if g1 and ok >= 4 and g3 else 'NOT all gates passed, see above'}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(LINES) + "\n", encoding="utf-8")
    print(f"\nwritten to {OUT}  ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
