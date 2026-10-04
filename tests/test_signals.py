import json

import duckdb
import pandas as pd
import pytest

from wallet_linking.eval import splits
from wallet_linking.eval.lookahead_audit import LookaheadError, audit
from wallet_linking.ingest.to_parquet import convert
from wallet_linking.signals import edges

CUT = 200
M = "MintAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"


def _row(ts, kind, wallets, sig, slot):
    return {"mint": M, "type": kind, "timestamp": ts, "signature": sig, "trader_map": wallets,
            "token_amount": None if kind == "transfer" else 1.0, "sol_amount": None if kind == "transfer" else -0.1,
            "fee_amount": 0.0, "price": None if kind == "transfer" else 1e-7, "block_slot": slot, "block_index": 0}


def _rows(with_future):
    rows = [
        _row(100, "swap", {"W1": 10.0, "W2": 10.0}, "s_swap1", 1),
        _row(110, "transfer", {"W3": -5.0, "W4": 5.0}, "s_xfer1", 2),
        _row(120, "swap", {"W1": 5.0}, "s1", 3),
        _row(130, "swap", {"W2": 5.0}, "s2", 4),
        _row(140, "swap", {"W3": 5.0}, "s_noise", 5),
    ]
    if with_future:  # everything below happens after the cutoff
        rows += [
            _row(500, "swap", {"W5": 1.0, "W6": 1.0}, "s_swap2", 6),
            _row(510, "transfer", {"W5": -1.0, "W6": 1.0}, "s_xfer2", 7),
            _row(520, "swap", {"W7": 1.0}, "s3", 8),
        ]
    return rows


def _data(tmp_path, with_future):
    d = tmp_path / ("future" if with_future else "clean")
    d.mkdir()
    f = d / "t.jsonl"
    f.write_text("\n".join(json.dumps(r) for r in _rows(with_future)) + "\n")
    convert([f], d / "pq")
    (d / "fss.jsonl").write_text("\n".join(json.dumps(r) for r in [
        {"account": "W1", "signer": "S1", "first_sig": "x"}, {"account": "W2", "signer": "S1", "first_sig": "x"},
        {"account": "W7", "signer": "S1", "first_sig": "x"}, {"account": "W3", "signer": "EXCH", "first_sig": "x"},
        {"account": "W4", "signer": "EXCH", "first_sig": "x"}]) + "\n")
    return d


BUNDLES = pd.DataFrame({"bundle": ["B1", "B1", "B1"], "sig": ["s1", "s2", "s3"]})


def _build(d, until_ts, after_ts=None):
    glob = (d / "pq").as_posix() + "/*.parquet"
    con = duckdb.connect()
    edges.wallet_dictionary(con, [glob])
    edges.first_seen(con, [glob])
    edges.swap_edges(con, glob, after_ts=after_ts, until_ts=until_ts)
    edges.transfer_edges(con, glob, after_ts=after_ts, until_ts=until_ts)
    edges.bundle_edges(con, BUNDLES, glob, after_ts=after_ts, until_ts=until_ts)
    edges.funder_edges(con, (d / "fss.jsonl").as_posix(), ["EXCH"], until_ts=until_ts)
    name = dict(con.execute("select id, wallet from wal").fetchall())
    return {(nm, name[a], name[b]) for nm in ("swap", "transfer", "bundle", "funder")
            for a, b in con.execute(f"select a, b from e_{nm}").fetchall()}


def test_edges_as_of_the_cutoff(tmp_path):
    got = _build(_data(tmp_path, True), CUT)
    assert got == {("swap", "W1", "W2"), ("transfer", "W3", "W4"), ("bundle", "W1", "W2"), ("funder", "W1", "W2")}


def test_without_a_cutoff_future_edges_appear(tmp_path):
    got = _build(_data(tmp_path, True), None)
    assert {("swap", "W5", "W6"), ("transfer", "W5", "W6"), ("bundle", "W1", "W7"), ("funder", "W1", "W7")} <= got


def test_after_ts_keeps_only_later_events(tmp_path):
    got = _build(_data(tmp_path, True), None, after_ts=CUT)
    assert ("swap", "W5", "W6") in got and ("swap", "W1", "W2") not in got and ("transfer", "W3", "W4") not in got


def test_exchange_signers_do_not_make_funder_edges(tmp_path):
    got = _build(_data(tmp_path, True), None)
    assert ("funder", "W3", "W4") not in got


def test_lookahead_audit_passes_for_the_point_in_time_builder(tmp_path):
    n = audit(lambda d, cut: _build(d, cut), lambda future: _data_sub(tmp_path, future), CUT)
    assert n == 4


def _data_sub(tmp_path, future):
    sub = tmp_path / f"audit_{int(future)}"
    sub.mkdir(exist_ok=True)
    return _data(sub, future)


def test_lookahead_audit_catches_a_builder_that_peeks(tmp_path):
    with pytest.raises(LookaheadError):
        audit(lambda d, cut: _build(d, None), lambda future: _data_sub(tmp_path, future), CUT)


def test_split_windows_are_ordered_and_cover_the_range():
    (a0, a1), (b0, b1), (c0, c1) = (splits.bounds(n) for n in ("dev", "val", "test"))
    assert a1 == b0 and b1 == c0 and a0 < a1 < b1 < c1
    assert splits.split_of(a1 - 1) == "dev" and splits.split_of(a1) == "val" and splits.split_of(c1) is None
    args = splits.as_builder_args("val")
    assert args == {"after_ts": b0 - 1, "until_ts": b1 - 1}
