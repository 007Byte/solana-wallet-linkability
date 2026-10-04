"""Validate the converted MELT data: completeness, integrity, cross-dataset alignment.

Hard integrity problems report FAIL; suspicious-but-possibly-inherent findings report WARN;
plain facts report INFO. Nothing is modified. The report is also written to results/.

Usage: python scripts/validate_data.py [--sample 3000]
Pickles are loaded with an allowlist (numpy + OrderedDict only).
"""
import argparse
import datetime as dt
import json
import os
import pickle
import random
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb
import pandas as pd

from wallet_linking import config
from wallet_linking.ingest.to_parquet import STAGES

B58 = r"^[1-9A-HJ-NP-Za-km-z]{32,44}$"
FIELDS = ["mint", "type", "timestamp", "signature", "trader_map", "token_amount",
          "sol_amount", "fee_amount", "price", "block_slot", "block_index"]
LOG: list[tuple[str, str, str]] = []


def rec(status: str, name: str, detail: str) -> None:
    print(f"[{status}] {name}: {detail}", flush=True)
    LOG.append((status, name, detail))


class SafeUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) == ("collections", "OrderedDict") or module.split(".")[0] == "numpy":
            return super().find_class(module, name)
        raise pickle.UnpicklingError(f"blocked {module}.{name}")


def load_pickle(path: Path):
    with open(path, "rb") as f:
        return SafeUnpickler(f).load()


def count_lines(path: str) -> int:
    n, last = 0, b"\n"
    with open(path, "rb") as f:
        while chunk := f.read(1 << 24):
            n += chunk.count(b"\n")
            last = chunk[-1:]
    return n + (0 if last == b"\n" else 1)


def as_dict(m):
    if m is None:
        return None
    if isinstance(m, dict) and set(m) == {"key", "value"} and isinstance(m["key"], list):
        return dict(zip(m["key"], m["value"]))
    return dict(m)


def scalar(con, sql):
    return con.execute(sql).fetchone()[0]


def check_stage(con, stage: str, raw_dir: Path, sample: int) -> None:
    folder = STAGES[stage]
    view = f"s_{stage}"
    glob = (config.parquet_dir() / folder).as_posix() + "/*.parquet"
    con.execute(f"create or replace view {view} as select * from read_parquet('{glob}')")
    files = sorted((raw_dir / "tx" / folder).glob("*.jsonl"))
    t = time.time()
    with ThreadPoolExecutor(8) as ex:
        raw_counts = dict(zip((f.stem for f in files), ex.map(lambda f: count_lines(str(f)), files)))
    pq = dict(con.execute(f"select mint, count(*) from {view} group by 1").fetchall())
    missing = set(raw_counts) - set(pq)
    extra = set(pq) - set(raw_counts)
    diff = [m for m in raw_counts if m in pq and raw_counts[m] != pq[m]]
    empty = [m for m, n in raw_counts.items() if n == 0]
    total_raw, total_pq = sum(raw_counts.values()), sum(pq.values())
    ok = not (missing or extra or diff) and total_raw == total_pq
    rec("PASS" if ok else "FAIL", f"{stage}: per-token row counts vs raw files",
        f"{len(files):,} files, raw {total_raw:,} rows, parquet {total_pq:,} rows; "
        f"missing {len(missing)}, extra {len(extra)}, count mismatches {len(diff)}, empty raw files {len(empty)} "
        f"({time.time() - t:.0f}s)")

    # Raw JSON has null token_amount/sol_amount/price on non-swap rows (zero, transfer, mint) by design.
    amounts = ("token_amount", "sol_amount", "price")
    other = [c for c in FIELDS if c not in amounts]
    other_nulls = con.execute(f"select {', '.join(f'count(*) filter (where {c} is null)' for c in other)} from {view}").fetchone()
    partial = scalar(con, f"""select count(*) from {view} where
        (token_amount is null) <> (sol_amount is null) or (sol_amount is null) <> (price is null)""")
    swap_nulls = scalar(con, f"select count(*) from {view} where type in ('swap', 'mint&swap') and token_amount is null")
    by_type = con.execute(f"select type, count(*) from {view} where token_amount is null group by 1 order by 2 desc").fetchall()
    blanks = scalar(con, f"select count(*) from {view} where mint = '' or signature = '' or type = ''")
    ok = sum(other_nulls) == 0 and partial == 0 and swap_nulls == 0 and blanks == 0
    rec("PASS" if ok else "FAIL", f"{stage}: nulls and blanks",
        f"nulls outside the amount fields {sum(other_nulls)}; amount fields partially null {partial}; "
        f"null amounts on swap rows {swap_nulls}; blank mint/signature/type {blanks}; "
        f"rows with null amounts by type (expected, no swap amounts): {dict(by_type)}")

    bad = scalar(con, f"""select count(*) from {view} where
        isnan(price) or isinf(price) or isnan(token_amount) or isinf(token_amount)
        or isnan(sol_amount) or isinf(sol_amount) or isnan(fee_amount) or isinf(fee_amount)""")
    rec("PASS" if bad == 0 else "FAIL", f"{stage}: NaN/inf in numeric fields", f"{bad} rows")

    inv = scalar(con, f"""select count(*) from (select unnest(map_keys(trader_map)) w from {view})
                          where not regexp_matches(w, '{B58}')""")
    nullv = scalar(con, f"select count(*) from (select unnest(map_values(trader_map)) v from {view}) where v is null or isnan(v)")
    rec("PASS" if inv == 0 and nullv == 0 else "FAIL", f"{stage}: wallet address format and map values",
        f"invalid base58 wallets {inv}, null/NaN map values {nullv}")
    badmint = scalar(con, f"select count(distinct mint) from {view} where not regexp_matches(mint, '{B58}')")
    pump = scalar(con, f"select count(distinct mint) from {view} where mint like '%pump'")
    rec("PASS" if badmint == 0 else "FAIL", f"{stage}: mint address format",
        f"invalid {badmint}; {pump:,} of {len(pq):,} mints end in 'pump'")

    lo, hi = con.execute(f"select min(timestamp), max(timestamp) from {view}").fetchone()
    fmt = lambda s: dt.datetime.fromtimestamp(s, dt.UTC).strftime("%Y-%m-%d %H:%M:%S")
    rec("INFO", f"{stage}: time range (UTC)", f"{fmt(lo)} to {fmt(hi)}")

    multi = scalar(con, f"select count(*) from (select block_slot from {view} group by 1 having count(distinct timestamp) > 1)")
    rec("PASS" if multi == 0 else "WARN", f"{stage}: one timestamp per block slot", f"{multi:,} slots with >1 timestamp")
    sigmulti = scalar(con, f"""select count(*) from (select hash(signature) h from {view}
                               group by 1 having count(distinct block_slot) > 1)""")
    rec("PASS" if sigmulti == 0 else "FAIL", f"{stage}: a signature maps to one block slot", f"{sigmulti:,} violations")

    total, distinct = con.execute(f"""select count(*), count(distinct hash(signature, mint, type, token_amount, sol_amount,
        fee_amount, price, block_slot, block_index)) from {view}""").fetchone()
    detail = f"{total - distinct:,} duplicates of {total:,}"
    if total != distinct:
        h = "hash(signature, mint, type, token_amount, sol_amount, fee_amount, price, block_slot, block_index)"
        con.execute(f"create or replace table dup_hashes as select {h} h from {view} group by h having count(*) > 1")
        n_tok = scalar(con, f"select count(distinct mint) from {view} where {h} in (select h from dup_hashes)")
        detail += f", all in {n_tok} token(s); see docs/DATA_NOTES.md"
    rec("PASS" if total == distinct else "WARN", f"{stage}: duplicate rows", detail)

    mismatch = con.execute(f"""select type, count(*) total,
        count(*) filter (where abs(token_amount - list_sum(map_values(trader_map)))
                         > 1e-6 * greatest(abs(token_amount), 1)) differs
        from {view} where token_amount is not null group by 1 order by 2 desc""").fetchall()
    rec("INFO", f"{stage}: token_amount vs sum(trader_map) on rows with amounts (differing, of total)",
        "; ".join(f"{t}: {d:,}/{n:,}" for t, n, d in mismatch))

    sample_fidelity(con, view, files, sample, stage)


def sample_fidelity(con, view: str, files: list[Path], n: int, stage: str) -> None:
    rng = random.Random(7)
    rows = []
    while len(rows) < n:
        path = rng.choice(files)
        size = path.stat().st_size
        if size == 0:
            continue
        with open(path, "rb") as f:
            f.seek(rng.randrange(size))
            f.readline()
            line = f.readline() or None
            if line is None:
                f.seek(0)
                line = f.readline()
        if line.strip():
            rows.append(json.loads(line))
    con.register("samp", pd.DataFrame({"signature": list({r["signature"] for r in rows})}))
    cand: dict = {}
    for row in con.execute(f"select {', '.join(FIELDS)} from {view} where signature in (select signature from samp)").fetchall():
        d = dict(zip(FIELDS, row))
        d["trader_map"] = as_dict(d["trader_map"])
        cand.setdefault((d["signature"], d["mint"], d["block_index"]), []).append(d)
    bad = []
    for r in rows:
        opts = cand.get((r["signature"], r["mint"], r["block_index"]), [])
        if not any(all(o[k] == r[k] for k in FIELDS) for o in opts):
            bad.append(r["signature"][:12])
    rec("PASS" if not bad else "FAIL", f"{stage}: sampled raw records match parquet field by field",
        f"{len(rows):,} random records, {len(bad)} mismatches {bad[:3]}")


def check_alignment(con, raw_dir: Path, feature_pkl: Path, label_csv: Path) -> None:
    con.execute("create or replace table mints_pre as select mint, count(*) n, min(timestamp) t0, max(timestamp) t1 from s_pre group by 1")
    con.execute("create or replace table mints_post as select mint, count(*) n, min(timestamp) t0, max(timestamp) t1 from s_post group by 1")
    both = scalar(con, "select count(*) from mints_pre join mints_post using (mint)")
    npre, npost = scalar(con, "select count(*) from mints_pre"), scalar(con, "select count(*) from mints_post")
    rec("INFO", "alignment: pre vs post mint sets", f"pre {npre:,}, post {npost:,}, both {both:,}, pre-only {npre - both:,}, post-only {npost - both:,}")

    late = scalar(con, "select count(*) from mints_pre a join mints_post b using (mint) where a.t1 > b.t0")
    rec("PASS" if late == 0 else "WARN", "alignment: pre-migration trades precede post-migration trades per token",
        f"{late:,} of {both:,} shared tokens have a pre trade after the first post trade")
    shared = scalar(con, "select count(*) from (select distinct hash(signature) h from s_pre) a semi join (select distinct hash(signature) h from s_post) b using (h)")
    same_tok = scalar(con, "select count(*) from (select distinct hash(signature, mint) h from s_pre) a semi join (select distinct hash(signature, mint) h from s_post) b using (h)")
    rec("INFO", "alignment: signatures in both pre and post (one transaction touching two tokens; see docs/DATA_NOTES.md)", f"{shared:,}")
    rec("PASS" if same_tok == 0 else "FAIL", "alignment: same (signature, token) in both pre and post", f"{same_tok:,}")

    feat = pd.DataFrame(load_pickle(feature_pkl))[["mint_address", "mint_ts", "ts_len", "group3_tx_num"]]
    con.register("feat", feat)
    lab = pd.read_csv(label_csv)
    con.register("lab", lab)
    rec("INFO", "features", f"{len(feat):,} rows, {feat.mint_address.nunique():,} unique mints")
    dup = len(lab) - lab.mint_address.nunique()
    rec("PASS" if dup == 0 and not lab.isna().any().any() else "WARN", "labels: duplicates and nulls",
        f"{len(lab):,} rows, {dup} duplicate mints, null cells {int(lab.isna().sum().sum())}; "
        f"label values {lab.label.value_counts().to_dict()}")
    q = lambda sql: scalar(con, sql)
    rec("INFO", "alignment: feature / label / tx mint overlap",
        f"feature&label {q('select count(*) from feat join lab using (mint_address)'):,}; "
        f"feature only {q('select count(*) from feat where mint_address not in (select mint_address from lab)'):,}; "
        f"label only {q('select count(*) from lab where mint_address not in (select mint_address from feat)'):,}; "
        f"feature in pre {q('select count(*) from feat where mint_address in (select mint from mints_pre)'):,}; "
        f"feature in post {q('select count(*) from feat where mint_address in (select mint from mints_post)'):,}; "
        f"label in pre {q('select count(*) from lab where mint_address in (select mint from mints_pre)'):,}; "
        f"pre tokens without feature {q('select count(*) from mints_pre where mint not in (select mint_address from feat)'):,}")
    j = con.execute("""select count(*), count(*) filter (where p.n = f.group3_tx_num),
                              count(*) filter (where p.t0 = f.mint_ts)
                       from feat f join mints_pre p on p.mint = f.mint_address""").fetchone()
    rec("INFO", "alignment: feature rows vs pre-migration data",
        f"{j[0]:,} joined; group3_tx_num equals pre row count for {j[1]:,}; mint_ts equals first pre timestamp for {j[2]:,}")

    bdir = raw_dir / "bundle"
    fss = con.execute(f"select account, first_sig, signer from read_json('{(bdir / 'first_sig_signer.jsonl').as_posix()}', format='newline_delimited')").df()
    con.register("fss", fss)
    rec("INFO", "bundle: first_sig_signer.jsonl", f"{len(fss):,} rows, {fss.drop_duplicates().shape[0]:,} distinct, nulls {int(fss.isna().sum().sum())}")
    wallets = "(select distinct unnest(map_keys(trader_map)) w from {v})"
    con.execute(f"create or replace table w_pre as select * from {wallets.format(v='s_pre')}")
    con.execute(f"create or replace table w_post as select * from {wallets.format(v='s_post')}")
    sig = lambda col, tbl: q(f"select count(*) from (select distinct {col} s from {tbl}) where s in (select signature from s_pre) or s in (select signature from s_post)")
    nsig = fss.first_sig.nunique()
    rec("INFO", "bundle: first_sig / signer / account coverage in trades",
        f"first_sig found in pre/post trades {sig('first_sig', 'fss'):,} of {nsig:,}; "
        f"signer found as wallet {q('select count(distinct signer) from fss where signer in (select w from w_pre union select w from w_post)'):,} of {fss.signer.nunique():,}; "
        f"account found as wallet (MELT treats account as a trader wallet and signer as its first signer/funder) "
        f"{q('select count(distinct account) from fss where account in (select w from w_pre union select w from w_post)'):,} of {fss.account.nunique():,}")
    b2s = load_pickle(bdir / "bundle2sig_filtered.pkl")
    sigs = pd.DataFrame({"s": [s for v in b2s.values() for s in v]})
    con.register("b2s", sigs)
    found = q("select count(distinct s) from b2s where s in (select signature from s_pre) or s in (select signature from s_post)")
    rec("INFO", "bundle: bundle2sig signatures found in pre/post trades", f"{found:,} of {sigs.s.nunique():,} ({len(b2s):,} bundles)")
    ex = [x.strip() for x in (bdir / "exchange_account.txt").read_text().splitlines() if x.strip()]
    con.register("ex", pd.DataFrame({"w": ex}))
    rec("INFO", "bundle: exchange accounts seen as wallets",
        f"{len(ex)} listed; in pre {q('select count(*) from ex where w in (select w from w_pre)')}, in post {q('select count(*) from ex where w in (select w from w_post)')}")
    rec("INFO", "wallets", f"unique pre {q('select count(*) from w_pre'):,}, post {q('select count(*) from w_post'):,}, "
        f"both {q('select count(*) from w_pre join w_post using (w)'):,}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sample", type=int, default=3000)
    ap.add_argument("--feature-pkl", type=Path)
    ap.add_argument("--label-csv", type=Path)
    args = ap.parse_args()
    raw = config.raw_dir()
    melt_root = raw.parent
    feature = args.feature_pkl or melt_root / "downloads" / "feature.pkl"
    label = args.label_csv or melt_root / "repo" / "data" / "label" / "label.csv"
    con = duckdb.connect()
    tmp = config.REPO_ROOT / "data" / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    con.execute(f"set memory_limit='8GB'; set temp_directory='{tmp.as_posix()}'; set preserve_insertion_order=false")
    for stage in STAGES:
        check_stage(con, stage, raw, args.sample)
    check_alignment(con, raw, feature, label)
    counts = {s: sum(1 for x in LOG if x[0] == s) for s in ("PASS", "WARN", "FAIL", "INFO")}
    print("\nSUMMARY", counts)
    out = config.REPO_ROOT / "results" / "data_validation.txt"
    out.write_text("\n".join(f"[{s}] {n}: {d}" for s, n, d in LOG) + f"\n\nSUMMARY {counts}\n", encoding="utf-8")
    print("report:", out)


if __name__ == "__main__":
    main()
