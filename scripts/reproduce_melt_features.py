"""End-to-end check: run MELT's own feature code on our data and compare with the published feature.pkl.

For a random sample of tokens (plus the largest ones and the known duplicated token) features are computed
twice with MELT's `feature_generation`: from the raw JSONL files and from our Parquet (ordered by
block_slot, block_index). Both are compared against feature.pkl. Raw-vs-published isolates library
differences; Parquet-vs-published tests the conversion.

Usage: python scripts/reproduce_melt_features.py [--n 300] [--seed 11]
"""
import argparse
import json
import random
import sys
import types
from pathlib import Path

import duckdb
import numpy as np

from wallet_linking import config

sys.path.insert(0, str(Path(__file__).parent))
from validate_data import SafeUnpickler, as_dict, load_pickle  # noqa: E402

DUP_TOKEN = "EhNSouzjvzSsBWut2MKgecmRKXZNv7Uwjk6TTYX7pump"
FIELDS = ["mint", "type", "timestamp", "signature", "trader_map", "token_amount",
          "sol_amount", "fee_amount", "price", "block_slot", "block_index"]


def same(a, b) -> bool:
    if isinstance(a, np.ndarray) or isinstance(b, np.ndarray):
        return np.shape(a) == np.shape(b) and np.allclose(a, b, rtol=1e-9, atol=1e-12, equal_nan=True)
    if isinstance(a, (int, float, np.number)) and isinstance(b, (int, float, np.number)):
        return bool(np.isclose(a, b, rtol=1e-9, atol=1e-12, equal_nan=True))
    return a == b


def compare(got: dict, want: dict) -> list[str]:
    if set(got) != set(want):
        return [f"keys differ: {sorted(set(got) ^ set(want))[:5]}"]
    out = []
    for k in want:
        if not same(got[k], want[k]):
            scalar = not isinstance(want[k], np.ndarray)
            out.append(f"{k} (ours {got[k]:.6g} vs published {want[k]:.6g})" if scalar and isinstance(want[k], (int, float, np.number)) else k)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--only-file", type=Path, help="re-run exactly the tokens listed in this file (one per line)")
    ap.add_argument("--dump", type=Path, help="write all mismatches (token, source, details) as JSON here")
    args = ap.parse_args()

    melt = config.raw_dir().parent
    repo = melt / "repo"
    raw_pre = config.raw_dir() / "tx" / "pre_migration_tx"
    bundle = config.raw_dir() / "bundle"

    # MELT imports torch-based modules and tqdm that we do not need here.
    sys.modules["tqdm"] = types.SimpleNamespace(tqdm=lambda x, *a, **k: x)
    sys.modules["dataset"] = types.SimpleNamespace(PROJECT_ROOT=str(repo))
    sys.path.insert(0, str(repo / "src"))
    from feat_gen import feature_generation  # noqa: E402

    published = {r["mint_address"]: r for r in load_pickle(melt / "downloads" / "feature.pkl")}
    price = {}
    for line in (repo / "data" / "feat" / "sol_hourly.txt").read_text().splitlines():
        ts, p = line.rstrip().split("\t")
        price[int(ts)] = float(p)
    sig2bundle = {s: b for b, sigs in load_pickle(bundle / "bundle2sig_filtered.pkl").items() for s in sigs}
    exchange = {x.strip() for x in (bundle / "exchange_account.txt").read_text().splitlines()}
    account2signer = {}
    for line in open(bundle / "first_sig_signer.jsonl", encoding="utf-8"):
        info = json.loads(line)
        if info["account"] and info["signer"] and info["signer"] not in exchange:
            account2signer[info["account"]] = info["signer"]

    glob = (config.parquet_dir() / "pre_migration_tx").as_posix() + "/*.parquet"
    con = duckdb.connect()
    sizes = dict(con.execute(f"select mint, count(*) from read_parquet('{glob}') group by 1").fetchall())
    mints = sorted(published)
    rng = random.Random(args.seed)
    biggest = sorted(published, key=lambda m: -sizes[m])[:10]
    chosen = list(dict.fromkeys(rng.sample(mints, args.n) + biggest + [DUP_TOKEN]))
    if args.only_file:
        chosen = [m.strip() for m in args.only_file.read_text().splitlines() if m.strip()]
    print(f"{len(chosen)} tokens ({len(biggest)} largest, duplicated token included)", flush=True)

    con.register("chosen", __import__("pandas").DataFrame({"m": chosen}))
    cols = ", ".join(FIELDS)
    rows_by_mint: dict[str, list[dict]] = {m: [] for m in chosen}
    for r in con.execute(f"""select {cols} from read_parquet('{glob}') where mint in (select m from chosen)
                             order by mint, block_slot, block_index""").fetchall():
        d = dict(zip(FIELDS, r))
        d["trader_map"] = as_dict(d["trader_map"])
        rows_by_mint[d["mint"]].append(d)

    bad_raw, bad_pq = {}, {}
    for i, m in enumerate(chosen, 1):
        raw_rows = [json.loads(x) for x in open(raw_pre / f"{m}.jsonl", encoding="utf-8")]
        want = dict(published[m])
        got_raw = feature_generation(m, raw_rows, price, sig2bundle, account2signer)
        got_pq = feature_generation(m, rows_by_mint[m], price, sig2bundle, account2signer)
        if got_raw is None or (d := compare(dict(got_raw), want)):
            bad_raw[m] = "no features" if got_raw is None else d
        if got_pq is None or (d := compare(dict(got_pq), want)):
            bad_pq[m] = "no features" if got_pq is None else d
        if i % 50 == 0:
            print(f"  {i}/{len(chosen)}  raw mismatches {len(bad_raw)}  parquet mismatches {len(bad_pq)}", flush=True)

    if args.dump:
        args.dump.write_text(json.dumps({"raw": bad_raw, "parquet": bad_pq}, indent=1), encoding="utf-8")
    n = len(chosen)
    print(f"\nraw JSONL -> MELT features vs published: {n - len(bad_raw)}/{n} identical")
    print(f"Parquet   -> MELT features vs published: {n - len(bad_pq)}/{n} identical")
    for name, bad in (("raw", bad_raw), ("parquet", bad_pq)):
        for m, d in list(bad.items())[:5]:
            print(f"  {name} mismatch {m[:12]}: {d if isinstance(d, str) else d[:6]}")


if __name__ == "__main__":
    main()
