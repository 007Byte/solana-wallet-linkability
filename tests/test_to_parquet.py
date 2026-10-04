import json

import duckdb

from wallet_linking.ingest.to_parquet import convert


def _row(mint, wallets, kind="swap"):
    return {
        "mint": mint, "type": kind, "timestamp": 1738852556, "signature": "sig",
        "trader_map": wallets, "token_amount": 1.5, "sol_amount": -0.1,
        "fee_amount": 0.001, "price": 1e-8, "block_slot": 10, "block_index": 2,
    }


def test_convert_preserves_rows_and_trader_map(tmp_path):
    a, b = tmp_path / "A.jsonl", tmp_path / "B.jsonl"
    a.write_text(json.dumps(_row("A", {"w1": 10.0})) + "\n" + json.dumps(_row("A", {"w1": 1.0, "w2": 2.0})) + "\n")
    b.write_text(json.dumps(_row("B", {}, kind="zero")) + "\n")

    out = tmp_path / "out"
    assert convert([a, b], out) == 3

    con = duckdb.connect()
    wallets = con.execute(
        f"SELECT count(*) FROM (SELECT unnest(map_keys(trader_map)) FROM read_parquet('{out.as_posix()}/*.parquet'))"
    ).fetchone()[0]
    assert wallets == 3
