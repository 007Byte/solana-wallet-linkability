"""The RQ-a locked-test secondary analyses refuse without their go string and never overwrite their result file (docs/RQA_LOCKED_TEST_PROTOCOL.md section 6, E-036)."""
import subprocess
import sys

from wallet_linking import config

SCRIPT = str(config.REPO_ROOT / "scripts" / "rqa_test_secondary.py")


def _run(*args):
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, timeout=120)


def test_secondary_analyses_refuse_without_the_go_string():
    for part in ("variants", "offset", "failure", "report"):
        for extra in ([], ["--go", "wrong"], ["--go", "RUN-RQA-LOCKED-TEST-ONCE"]):
            r = _run("--part", part, *extra)
            assert r.returncode != 0
            assert "secondary analyses of the RQ-a locked test" in (r.stderr + r.stdout)


def test_a_replay_cannot_overwrite_the_result_file():
    r = _run("--part", "report", "--go", "RUN-RQA-SECONDARY-ANALYSES", "--no-log", "--out", str(config.REPO_ROOT / "results" / "rqa_test_secondary.md"))
    assert r.returncode != 0
