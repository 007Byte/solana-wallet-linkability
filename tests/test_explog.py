import pytest

from wallet_linking.eval import explog


def test_log_counts_and_roundtrip(tmp_path):
    p = tmp_path / "log.csv"
    assert explog.count(p) == 0
    explog.log_test("s1", "dev", "t", {"k": 3}, {"x": 1.5}, path=p)
    explog.log_test("s2", "dev", "t", {"k": 4}, {"x": 2.5}, path=p)
    assert explog.count(p) == 2
    assert explog.count(p, script="s1") == 1
    assert p.read_text(encoding="utf-8").splitlines()[0].startswith("when_utc,script,window")


@pytest.mark.parametrize("window", ["val", "test", "all"])
def test_only_dev_window_is_allowed(tmp_path, window):
    p = tmp_path / "log.csv"
    with pytest.raises(ValueError):
        explog.log_test("s", window, "t", {}, {}, path=p)
    assert not p.exists()


def test_validation_prep_log_takes_val_but_never_test(tmp_path, monkeypatch):
    p = tmp_path / "validation_prep_log.csv"
    monkeypatch.setattr(explog, "VAL_LOG_PATH", p)
    explog.log_test("s", "val", "t", {}, {"x": 1}, path=p)
    assert explog.count(p) == 1
    with pytest.raises(ValueError):
        explog.log_test("s", "test", "t", {}, {}, path=p)


def test_validation_run_log_takes_only_val(tmp_path, monkeypatch):
    p = tmp_path / "validation_run_log.csv"
    monkeypatch.setattr(explog, "VAL_RUN_LOG_PATH", p)
    explog.log_test("s", "val", "t", {}, {"x": 1}, path=p)
    for w in ("dev", "test"):
        with pytest.raises(ValueError):
            explog.log_test("s", w, "t", {}, {}, path=p)


def test_test_prep_log_takes_only_test(tmp_path, monkeypatch):
    p = tmp_path / "test_prep_log.csv"
    monkeypatch.setattr(explog, "TEST_PREP_LOG_PATH", p)
    explog.log_test("s", "test", "t", {}, {"x": 1}, path=p)
    for w in ("dev", "val"):
        with pytest.raises(ValueError):
            explog.log_test("s", w, "t", {}, {}, path=p)


def test_test_run_log_takes_only_test(tmp_path, monkeypatch):
    p = tmp_path / "test_run_log.csv"
    monkeypatch.setattr(explog, "TEST_RUN_LOG_PATH", p)
    explog.log_test("s", "test", "t", {}, {"x": 1}, path=p)
    for w in ("dev", "val"):
        with pytest.raises(ValueError):
            explog.log_test("s", w, "t", {}, {}, path=p)
