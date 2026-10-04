"""Machine-specific paths, read from the environment or a local .env file."""
import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_dotenv() -> None:
    env = REPO_ROOT / ".env"
    if not env.exists():
        return
    for line in env.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()


def raw_dir() -> Path:
    value = os.environ.get("MELT_RAW_DIR")
    if not value:
        raise RuntimeError("MELT_RAW_DIR is not set. Copy .env.example to .env and edit it.")
    return Path(value)


def parquet_dir() -> Path:
    path = Path(os.environ.get("PARQUET_DIR", "data/parquet"))
    return path if path.is_absolute() else REPO_ROOT / path
