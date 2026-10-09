"""Canonical matching and bootstrap helpers for the RQ-b scripts (decision D28; rules in docs/PREREGISTRATION.md, pre-run rules 4 and 5).

Bins: sort the pool by (value, wallet address), rank 0..n-1, bin = rank * q // n. The caller passes values already ordered by wallet address,
so a stable sort breaks ties by address (not by chance). A KOL anchor takes the lowest bin whose maximum value is at least its own.
Bootstrap: percentile bootstrap over anchors with a seed derived from the cell's name (CRC32), so intervals are reproducible.
"""
from __future__ import annotations

import zlib

import numpy as np


def rank_bins(values: np.ndarray, q: int) -> np.ndarray:
    """Bin index (0..q-1) of each value by rank; ties broken by position (stable sort), so order the input by wallet address first."""
    values = np.asarray(values, float)
    order = np.argsort(values, kind="stable")
    rank = np.empty(len(values), dtype=int)
    rank[order] = np.arange(len(values))
    return np.minimum(rank * q // len(values), q - 1)


def bin_of(pool_values: np.ndarray, pool_bins: np.ndarray, q: int, value: float) -> int:
    """Lowest bin whose maximum pool value is at least `value` (the last bin if the value exceeds every pool value)."""
    maxima = [np.asarray(pool_values, float)[pool_bins == i].max() for i in range(q)]
    return min(int(np.searchsorted(maxima, value, side="left")), q - 1)


def cell_seed(*parts) -> int:
    return zlib.crc32("|".join(str(p) for p in parts).encode()) % (2**32)


def boot_ci(x, n: int, seed: int) -> tuple[float, float, float]:
    """(mean, 2.5%, 97.5%) of the mean of x over n bootstrap resamples with the given seed."""
    x = np.asarray(x, float)
    if len(x) < 2:
        return float(x.mean()), float("nan"), float("nan")
    means = np.random.default_rng(seed).choice(x, size=(n, len(x)), replace=True).mean(axis=1)
    return float(x.mean()), *[float(v) for v in np.quantile(means, [0.025, 0.975])]
