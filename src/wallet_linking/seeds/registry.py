"""Stable pseudonymous ids (KOL_001, KOL_002, ...) for seed wallets.

The registry lives in the git-ignored private/ folder (`kol_registry.csv`: wallet, kol_id). A wallet keeps its id forever:
new wallets from later seed files get the next free number, in file order and then line order. Seed files are one address per
line, `#` lines ignored, in page rank order. Nothing here ever stores or prints a name.
"""
import csv
import re
from pathlib import Path

B58 = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")
REGISTRY = "kol_registry.csv"


def read_seed_file(path: Path) -> list[str]:
    lines = [x.strip() for x in Path(path).read_text(encoding="utf-8").splitlines()]
    return [x for x in lines if x and not x.startswith("#")]


def load(private_dir: Path) -> dict[str, str]:
    """wallet -> kol_id from the registry file (empty if it does not exist yet)."""
    path = Path(private_dir) / REGISTRY
    if not path.exists():
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {row["wallet"]: row["kol_id"] for row in csv.DictReader(f)}


def extend(private_dir: Path, seed_files: list[Path]) -> dict[str, str]:
    """Add any wallets from the seed files (in the order given) that have no id yet; write and return the registry."""
    ids = load(private_dir)
    next_n = len(ids) + 1
    for f in seed_files:
        for w in read_seed_file(f):
            if w not in ids and B58.match(w):
                ids[w] = f"KOL_{next_n:03d}"
                next_n += 1
    path = Path(private_dir) / REGISTRY
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["wallet", "kol_id"])
        writer.writerows(sorted(ids.items(), key=lambda kv: kv[1]))
    return ids
