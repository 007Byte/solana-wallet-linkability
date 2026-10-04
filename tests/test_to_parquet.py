import json

import duckdb

from wallet_linking.ingest.to_parquet import convert


def _row(mint, wallets, kind="swap"):
    return {
        "mint": mint, "type": kind, "timestamp": 1738852556, "signature": "sig",
        "trader_map": wallets, "token_amount": 1.5, "sol_amount": -0.1,
        "fee_amount": 0.001, "price": 1e-8, "block_slot": 10, "block_index": 2,
    }


def test_convert_keeps_null_amounts_and_empty_maps(tmp_path):
    zero = _row("Z", {}, kind="zero")
    zero.update(token_amount=None, sol_amount=None, price=None)
    f = tmp_path / "Z.jsonl"
    f.write_text(json.dumps(zero) + "\n" + json.dumps(_row("Z", {"w1": 5.0})) + "\n")
    out = tmp_path / "out"
    assert convert([f], out) == 2

    rows = duckdb.connect().execute(
        f"select type, token_amount, price, cardinality(trader_map) from read_parquet('{out.as_posix()}/*.parquet') order by type"
    ).fetchall()
    assert rows == [("swap", 1.5, 1e-8, 1), ("zero", None, None, 0)]


def test_convert_preserves_float_values_exactly(tmp_path):
    row = _row("F", {"w1": 126235294.117647})
    row.update(token_amount=126235294.11764705, price=3.169661819198509e-08)
    f = tmp_path / "F.jsonl"
    f.write_text(json.dumps(row) + "\n")
    out = tmp_path / "out"
    convert([f], out)

    amount, price, held = duckdb.connect().execute(
        f"select token_amount, price, map_values(trader_map)[1] from read_parquet('{out.as_posix()}/*.parquet')"
    ).fetchone()
    assert (amount, price, held) == (126235294.11764705, 3.169661819198509e-08, 126235294.117647)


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
