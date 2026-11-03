"""Export the numeric slice that may leave this machine for Explorer (H4 decision 10).

Development transfer cell only: signal, label, ia, ib, P01..P30.
No addresses, no names, no G columns (configurations A and B are excluded, X-26).

Run from the repository root:
    python h4_export_slice.py
Writes /tmp/h4_dev_transfer.parquet and prints its content digest.

This is preparation for a rehearsal, not a logged run.
"""

import hashlib
import duckdb
import pandas as pd

SRC = "data/derived/verify_pf_pairs.parquet"
OUT = "/tmp/h4_dev_transfer.parquet"
COLS = ["signal", "label", "ia", "ib"] + [f"P{i:02d}" for i in range(1, 31)]


def digest(df: pd.DataFrame) -> str:
    key = [c for c in ("signal", "label", "ia", "ib") if c in df.columns]
    d = df.sort_values(key).reset_index(drop=True) if key else df
    return hashlib.sha256(pd.util.hash_pandas_object(d, index=False).to_numpy().tobytes()).hexdigest()


def main() -> None:
    con = duckdb.connect()
    df = con.execute(
        f"select {', '.join(COLS)} from read_parquet('{SRC}') where signal = 'transfer'"
    ).fetchdf()

    # guard: every exported column except `signal` must be numeric (no text can leak)
    bad = [c for c in df.columns if c != "signal" and not pd.api.types.is_numeric_dtype(df[c])]
    assert not bad, f"non-numeric columns in the export: {bad}"
    assert set(df["signal"].unique()) == {"transfer"}, "unexpected signal values"

    df.to_parquet(OUT, index=False)
    print(f"{len(df):,} rows, {len(df.columns)} columns -> {OUT}")
    print("label counts:", df["label"].value_counts().to_dict())
    print("content digest:", digest(df)[:16])


if __name__ == "__main__":
    main()
