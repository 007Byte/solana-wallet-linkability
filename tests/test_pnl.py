import duckdb
import pytest

from wallet_linking.ingest.to_parquet import convert
from wallet_linking.parse import pnl
import json

T = "TokenAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"


def _row(slot, idx, kind, wallets, sol, price, token=None, sig=None, mint=T):
    return {
        "mint": mint, "type": kind, "timestamp": 1000 + slot, "signature": sig or f"sig{slot}_{idx}",
        "trader_map": wallets, "token_amount": token, "sol_amount": sol, "fee_amount": 0.0,
        "price": price, "block_slot": slot, "block_index": idx,
    }


def _rows():
    return [
        _row(1, 0, "mint&swap", {"W1": 1000.0}, -1.0, 0.001, 1000.0),
        _row(2, 0, "swap", {"W2": 500.0}, -0.6, -0.0012, 500.0),
        _row(3, 0, "swap", {"W1": -400.0}, 0.5, -0.00125, -400.0),
        _row(4, 0, "swap", {"W2": 300.0, "W3": 100.0}, -0.4, -0.001, 400.0),  # last swap: abs(price) = 0.001
        _row(5, 0, "transfer", {"W3": -50.0, "W4": 50.0}, None, None),
    ]


def _build(tmp_path, rows, **kw):
    src = tmp_path / "src"
    src.mkdir()
    f = src / "t.jsonl"
    f.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    pq = tmp_path / "pq"
    convert([f], pq)
    out = tmp_path / "pnl.parquet"
    pnl.build(f"{pq.as_posix()}/*.parquet", out, **kw)
    got = duckdb.connect().execute(
        f"select wallet, sol_spent, sol_received, holdings_end, total_pnl_sol, roi, entry_rank, alloc_legs, is_dev, swap_pnl_sol, xfer_in, xfer_out "
        f"from read_parquet('{out.as_posix()}') order by wallet").fetchall()
    return {r[0]: r[1:] for r in got}


def test_pnl_matches_hand_calculation(tmp_path):
    got = _build(tmp_path, _rows(), mark_window=1)
    w1, w2, w3, w4 = got["W1"], got["W2"], got["W3"], got["W4"]
    assert w1[:3] == pytest.approx((1.0, 0.5, 600.0)) and w1[3] == pytest.approx(0.1) and w1[4] == pytest.approx(0.1)
    # W2: 0.6 exact + 0.3 allocated (300 of 400 tokens)
    assert w2[:3] == pytest.approx((0.9, 0.0, 800.0)) and w2[3] == pytest.approx(-0.1) and w2[6] == 1
    # W3: 0.1 allocated, 100 bought - 50 transferred out, marked at |price| = 0.001
    assert w3[:3] == pytest.approx((0.1, 0.0, 50.0)) and w3[3] == pytest.approx(-0.05) and w3[6] == 1
    # W4 only received tokens by transfer: no spend, so roi is null; value is the mark
    assert w4[0] == 0.0 and w4[3] == pytest.approx(0.05) and w4[4] is None


def test_entry_rank_follows_block_order(tmp_path):
    got = _build(tmp_path, _rows(), mark_window=1)
    assert (got["W1"][5], got["W2"][5], got["W3"][5]) == (1, 2, 3)
    assert got["W4"][5] is None


def test_sol_is_conserved(tmp_path):
    got = _build(tmp_path, _rows(), mark_window=1)
    spent = sum(v[0] for v in got.values())
    received = sum(v[1] for v in got.values())
    assert spent - received == pytest.approx(1.0 + 0.6 + 0.4 - 0.5)


def test_duplicated_token_is_not_double_counted(tmp_path):
    rows = _rows()
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    once = _build(tmp_path / "a", rows, mark_window=1)
    twice = _build(tmp_path / "b", rows + rows, dup_tokens=(T,), mark_window=1)
    assert once == twice


def test_dev_flag_marks_the_mint_and_swap_wallet(tmp_path):
    got = _build(tmp_path, _rows(), mark_window=1)
    assert [got[w][7] for w in ("W1", "W2", "W3", "W4")] == [True, False, False, False]


def test_mark_price_ignores_a_dust_trade_at_the_end(tmp_path):
    dust = _row(6, 0, "swap", {"W2": 1e-6}, -1e-9, 1.0, 1e-6)  # quantized absurd price on a dust trade
    got = _build(tmp_path, _rows() + [dust])  # default window: volume-weighted over all swaps
    vwap = (1.0 + 0.6 + 0.5 + 0.4 + 1e-9) / (1000 + 500 + 400 + 400 + 1e-6)
    assert got["W1"][3] == pytest.approx(0.5 - 1.0 + 600 * vwap)
    assert vwap == pytest.approx(0.001087, rel=1e-3)


def test_swap_pnl_ignores_transfers_and_exposes_them(tmp_path):
    got = _build(tmp_path, _rows(), mark_window=1)
    # W3 bought 100 tokens for 0.1 SOL (worth 0.1 at 0.001), then sent 50 away: swap PnL ignores the transfer
    assert got["W3"][8] == pytest.approx(0.0) and got["W3"][9] == 0 and got["W3"][10] == 50
    # W4 only received 50 by transfer: no swap PnL, so its transfer-based total (0.05) is not "earned"
    assert got["W4"][8] == pytest.approx(0.0) and got["W4"][9] == 50 and got["W4"][3] == pytest.approx(0.05)
    # W1: 1000 bought, 400 sold, mark 0.001 -> 0.5 - 1.0 + 0.6
    assert got["W1"][8] == pytest.approx(0.1)
