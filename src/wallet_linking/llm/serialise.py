"""H4 serialisation: one fixed template per pair (protocol section 3).

Archived under decision 11 together with every result. The template below is
the one measured in the 3 Nov throughput rehearsal (prompt sha256 prefix
3db744167af0b916 on the first sampled development transfer pair); changing it
changes that hash and is a protocol amendment, not an edit.

Pair order is the order of the saved tables and is never re-sorted: P22 depends
on pair order in its last floating bit (E-042).
"""
from __future__ import annotations

import re

import pandas as pd

FEATURES = [f"P{i:02d}" for i in range(1, 31)]
ANSWER_YES, ANSWER_NO = " Yes", " No"

HEADER = "Two cryptocurrency wallets are described by 30 numeric behaviour features."
QUESTION = "Are these two wallets controlled by the same operator? Answer Yes or No.\nAnswer:"

# G3: base58 excludes 0, O, I and l. A Solana address is 32 to 44 of these.
ADDRESS_RE = re.compile(r"[1-9A-HJ-NP-Za-km-z]{32,44}")


def serialise(row: pd.Series, blank: set[str] | None = None) -> str:
    """The prompt for one pair. `blank` writes those feature IDs as n/a (section 5,
    feature-group removal); it never removes the line, so prompt length is stable."""
    blank = blank or set()
    lines = []
    for f in FEATURES:
        v = row[f]
        na = f in blank or pd.isna(v)
        lines.append(f"{f}={'n/a' if na else format(float(v), '.4f')}")
    return HEADER + "\n" + "\n".join(lines) + "\n" + QUESTION


def check_no_address(prompts) -> None:
    """Gate G3. Raises if any serialised input contains an address-like string."""
    hits = [i for i, p in enumerate(prompts) if ADDRESS_RE.search(p)]
    if hits:
        raise AssertionError(f"G3 failed: address-like string in {len(hits)} prompt(s), first at index {hits[0]}")


def check_no_overlap(train: pd.DataFrame, evaluation: pd.DataFrame) -> None:
    """Gate G2. Raises if any evaluation pair appears in the training file."""
    def keys(d):
        return set(zip(d["signal"], d["ia"].astype(int), d["ib"].astype(int)))
    both = keys(train) & keys(evaluation)
    if both:
        raise AssertionError(f"G2 failed: {len(both)} pair(s) in both training and evaluation")
