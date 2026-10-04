"""Convert MELT per-token JSONL trade files into Parquet.

Usage:
    python -m wallet_linking.ingest.to_parquet --stage pre
    python -m wallet_linking.ingest.to_parquet --stage post --limit 50   # smoke test
"""
import argparse
from pathlib import Path

import duckdb

from wallet_linking import config

STAGES = {"pre": "pre_migration_tx", "post": "post_migration_tx_1hour"}

COLUMNS = {
    "mint": "VARCHAR",
    "type": "VARCHAR",
    "timestamp": "BIGINT",
    "signature": "VARCHAR",
    "trader_map": "MAP(VARCHAR, DOUBLE)",
    "token_amount": "DOUBLE",
    "sol_amount": "DOUBLE",
    "fee_amount": "DOUBLE",
    "price": "DOUBLE",
    "block_slot": "BIGINT",
    "block_index": "BIGINT",
}


def convert(files: list[Path], out_dir: Path) -> int:
    """Write the given JSONL files to Parquet under out_dir; return the row count."""
    if not files:
        raise ValueError("no input files")
    out_dir.mkdir(parents=True, exist_ok=True)
    cols = ", ".join(f"'{k}': '{v}'" for k, v in COLUMNS.items())
    target = str(out_dir).replace("\\", "/").replace("'", "''")
    con = duckdb.connect()
    con.execute(
        f"""
        COPY (
            SELECT * FROM read_json(?, format='newline_delimited', columns={{{cols}}})
        ) TO '{target}' (FORMAT parquet, COMPRESSION zstd, OVERWRITE_OR_IGNORE, PER_THREAD_OUTPUT)
        """,
        [[str(f) for f in files]],
    )
    return con.execute(f"SELECT count(*) FROM read_parquet('{target}/*.parquet')").fetchone()[0]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=STAGES, required=True)
    parser.add_argument("--limit", type=int, help="only the first N token files (smoke test)")
    args = parser.parse_args()

    src = config.raw_dir() / "tx" / STAGES[args.stage]
    files = sorted(src.glob("*.jsonl"))
    if args.limit:
        files = files[: args.limit]
    out = config.parquet_dir() / (STAGES[args.stage] + ("_sample" if args.limit else ""))
    rows = convert(files, out)
    print(f"{len(files)} files -> {rows:,} rows in {out}")


if __name__ == "__main__":
    main()
