"""Guard: no KOL seed wallet address (full, or its 8-character prefix) may appear in a tracked text file.

Needs the git-ignored private/ seed lists (so it protects the machine that has them) and git; otherwise it is skipped.
"""
import glob
import subprocess
from pathlib import Path

import pytest

from wallet_linking import config

ROOT = config.REPO_ROOT
SEED_FILES = sorted(glob.glob(str(ROOT / "private" / "kolscan_*wallets*.txt")))


def _seed_addresses() -> set[str]:
    out: set[str] = set()
    for f in SEED_FILES:
        for line in Path(f).read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                out.add(line)
    return out


@pytest.mark.skipif(not SEED_FILES, reason="private/ seed lists not present on this machine")
def test_no_seed_address_in_tracked_text_files():
    try:
        tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("git not available")
    needles = {n for a in _seed_addresses() for n in (a, a[:8])}
    leaks = []
    for rel in filter(None, tracked):
        if rel.startswith("docs/ninad_handoff/"):      # the one allowed exception (Walker's override of 2 Nov 2026, D65, X-41): the hand-off folder for Ninad in the PRIVATE repository
            continue
        path = ROOT / rel
        if path.suffix.lower() in {".docx", ".pdf", ".png", ".jpg", ".zip", ".parquet"} or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        if any(n in text for n in needles):
            leaks.append(rel)
    assert not leaks, f"seed wallet addresses found in tracked files: {leaks}"
