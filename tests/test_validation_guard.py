import subprocess
import sys

from wallet_linking import config

SCRIPT = str(config.REPO_ROOT / "scripts" / "threshold_sweep.py")


def _run(*args):
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, timeout=120)


def test_validation_run_refuses_without_the_go_string():
    for extra in ([], ["--go", "wrong"], ["--no-log"]):
        r = _run("--window", "val", *extra)
        assert r.returncode != 0
        assert "single confirmatory run" in (r.stderr + r.stdout)



def test_locked_test_run_refuses_without_its_go_string():
    for extra in ([], ["--go", "RUN-VALIDATION-ONCE"], ["--no-log"]):
        r = _run("--window", "test", *extra)
        assert r.returncode != 0
        assert "single confirmatory run" in (r.stderr + r.stdout)
