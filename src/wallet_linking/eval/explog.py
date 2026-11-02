"""Exploration log (task W2-20, decision D25): every test run on the DEVELOPMENT window is recorded, one row per test.

The number of rows is the correction family: any exploratory finding must be reported with `count()` (how many things were tried).
Only the development window may be logged here; validation and the locked test are confirmatory and never explored.
Rows hold parameters and aggregate results only (no wallet addresses, no names); the file is tracked in git.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
from pathlib import Path

from wallet_linking import config

LOG_PATH = config.REPO_ROOT / "results" / "exploration_log.csv"
VAL_RUN_LOG_PATH = config.REPO_ROOT / "results" / "validation_run_log.csv"   # the single confirmatory validation run (docs/VALIDATION_RUN_PROTOCOL.md)
TEST_RUN_LOG_PATH = config.REPO_ROOT / "results" / "test_run_log.csv"   # the single locked-test run (docs/LOCKED_TEST_RUN_PROTOCOL.md)
TEST_PREP_LOG_PATH = config.REPO_ROOT / "results" / "test_prep_log.csv"   # placebo-only and size-only preparation on the locked test window (D35)
VAL_LOG_PATH = config.REPO_ROOT / "results" / "validation_prep_log.csv"   # placebo-only and size-only preparation on the validation window (D32)
RQA_VAL_LOG_PATH = config.REPO_ROOT / "results" / "rqa_validation_log.csv"   # RQ-a model reads on the validation window (E-028 step 2; exploratory hold-out, never the locked test)
RQA_TEST_PREP_LOG_PATH = config.REPO_ROOT / "results" / "rqa_test_prep_log.csv"   # RQ-a locked-test preparation: labels and counts only, no score (E-033)
RQA_TEST_SEC_LOG_PATH = config.REPO_ROOT / "results" / "rqa_test_secondary_log.csv"   # RQ-a locked-test secondary analyses, after the primary result (E-036)
RQC_RUN_LOG_PATH = config.REPO_ROOT / "results" / "rqc_run_log.csv"   # the single RQ-c evasion-simulation run on the validation window (docs/RQC_SIMULATION_PROTOCOL.md, E-042)
RQA_TEST_RUN_LOG_PATH = config.REPO_ROOT / "results" / "rqa_test_run_log.csv"   # the single RQ-a locked-test run (docs/RQA_LOCKED_TEST_PROTOCOL.md, E-034)
FIELDS = ["when_utc", "script", "window", "test", "params", "result"]


def log_test(script: str, window: str, test: str, params: dict, result: dict, path: Path = LOG_PATH) -> None:
    """Append one test. The exploration log takes the development window only; the validation-preparation log (VAL_LOG_PATH) also takes 'val'. Never 'test'."""
    allowed = {"test"} if Path(path) in (TEST_PREP_LOG_PATH, TEST_RUN_LOG_PATH, RQA_TEST_PREP_LOG_PATH, RQA_TEST_RUN_LOG_PATH, RQA_TEST_SEC_LOG_PATH) else {"val"} if Path(path) in (VAL_RUN_LOG_PATH, RQA_VAL_LOG_PATH, RQC_RUN_LOG_PATH) else ({"dev", "val"} if Path(path) == VAL_LOG_PATH else {"dev"})
    if window not in allowed:
        raise ValueError(f"window {window!r} is not allowed in {Path(path).name} (allowed: {sorted(allowed)})")
    path.parent.mkdir(parents=True, exist_ok=True)
    new = not path.exists()
    with path.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow({"when_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S"), "script": script, "window": window,
                    "test": test, "params": json.dumps(params, sort_keys=True), "result": json.dumps(result, sort_keys=True)})


def count(path: Path = LOG_PATH, script: str | None = None) -> int:
    """Number of logged tests (optionally for one script): the size of the correction family."""
    if not path.exists():
        return 0
    with path.open(newline="", encoding="utf-8") as f:
        return sum(1 for r in csv.DictReader(f) if script is None or r["script"] == script)
