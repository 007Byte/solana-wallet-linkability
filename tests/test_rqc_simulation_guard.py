"""The RQ-c simulation refuses without its go string, never lets the rehearsal write the result file, never lets a replay overwrite it, and does not allow --smoke in the logged run
(docs/RQC_SIMULATION_PROTOCOL.md, E-042)."""
import subprocess
import sys

from wallet_linking import config

SCRIPT = str(config.REPO_ROOT / "scripts" / "rqc_simulation.py")
MSG = "RQ-c evasion simulation"


def _run(*args):
    return subprocess.run([sys.executable, SCRIPT, *args], capture_output=True, text=True, timeout=180)


def test_simulation_refuses_without_its_go_string():
    for extra in ([], ["--go", "wrong"], ["--go", "RUN-RQA-LOCKED-TEST-ONCE"], ["--no-log"]):
        r = _run(*extra)
        assert r.returncode != 0
        assert MSG in (r.stderr + r.stdout)


def test_rehearsal_cannot_write_the_result_file_and_smoke_is_rehearsal_only():
    r = _run("--go", "REHEARSE-RQC-ON-VALIDATION", "--out", str(config.REPO_ROOT / "results" / "rqc_simulation.md"))
    assert r.returncode != 0 and MSG in (r.stderr + r.stdout)
    r = _run("--go", "RUN-RQC-SIMULATION-ONCE", "--smoke")
    assert r.returncode != 0 and MSG in (r.stderr + r.stdout)


def test_a_replay_cannot_overwrite_the_result_file():
    r = _run("--go", "RUN-RQC-SIMULATION-ONCE", "--no-log", "--out", str(config.REPO_ROOT / "results" / "rqc_simulation.md"))
    assert r.returncode != 0 and MSG in (r.stderr + r.stdout)
