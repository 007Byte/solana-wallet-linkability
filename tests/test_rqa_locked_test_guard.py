"""The RQ-a locked-test run and its validation rehearsal refuse without their go strings and never overwrite the locked-test outputs (docs/RQA_LOCKED_TEST_PROTOCOL.md)."""
import subprocess
import sys

from wallet_linking import config

SCRIPT = str(config.REPO_ROOT / "scripts" / "rqa_locked_test_run.py")


def _run(*args):
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, timeout=120)


def test_locked_test_run_refuses_without_its_go_string():
    for extra in ([], ["--go", "REHEARSE-RQA-ON-VALIDATION"], ["--go", "wrong"], ["--no-log"]):
        r = _run(*extra)
        assert r.returncode != 0
        assert "single confirmatory run" in (r.stderr + r.stdout)


def test_rehearsal_refuses_without_its_go_string_and_the_locked_test_output():
    for extra in (["--window", "val"], ["--window", "val", "--go", "RUN-RQA-LOCKED-TEST-ONCE"],
                  ["--window", "val", "--go", "REHEARSE-RQA-ON-VALIDATION", "--out", str(config.REPO_ROOT / "results" / "rqa_locked_test_run.md")]):
        r = _run(*extra)
        assert r.returncode != 0
        assert "single confirmatory run" in (r.stderr + r.stdout)


def test_the_run_refuses_a_replay_that_would_overwrite_the_result_and_a_dirty_or_untagged_tree():
    r = _run("--go", "RUN-RQA-LOCKED-TEST-ONCE", "--no-log")
    assert r.returncode != 0 and "different --out" in (r.stderr + r.stdout)
    r = _run("--go", "RUN-RQA-LOCKED-TEST-ONCE", "--reps", "5")
    assert r.returncode != 0 and "rehearsal only" in (r.stderr + r.stdout)
