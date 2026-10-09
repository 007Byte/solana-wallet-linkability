"""Template-bot filter: wallets whose behaviour is a commodity that many UNRELATED wallets share.

If one script is run by many unrelated owners, "behaves like this" cannot identify anyone, and it inflates any behaviour-only result.
A wallet is flagged TEMPLATED when at least `min_neighbours` other wallets have a near-identical behaviour profile
(Euclidean distance in standardised features at most `radius`) AND are not linked to it by any edge signal.

Why the "not linked" clause: one operator's own wallets look alike and are linked to each other; that is the very effect we
measure, so it must not count against them. (Edge coverage is only about 12% of wallets, so "unlinked" does not prove "different
owner": the filter is conservative about what it keeps, not a verdict about owners.)

Parameters are fixed before any result (do not tune on outcomes):
  radius          = the median distance between a wallet's own two halves (the natural "same wallet" scale in the data)
  min_neighbours  = 10
Profiles compared must be built the same way (half profiles for both the radius and the neighbour counts).
"""
from __future__ import annotations

import numpy as np

MIN_NEIGHBOURS = 10


def own_half_radius(za: np.ndarray, zb: np.ndarray, scale: float = 1.0) -> float:
    """Median Euclidean distance between a wallet's two halves (rows aligned), times `scale`."""
    return float(np.median(np.sqrt(((za - zb) ** 2).sum(1))) * scale)


def neighbour_counts(z: np.ndarray, radius: float, linked: set[tuple[int, int]] | None = None, chunk: int = 500) -> np.ndarray:
    """For each row, the number of OTHER rows within `radius` that are not in `linked` (pairs of row indices, either order)."""
    n = len(z)
    sq = (z ** 2).sum(1)
    counts = np.zeros(n, dtype=np.int64)
    for i in range(0, n, chunk):
        blk = z[i:i + chunk]
        d2 = sq[i:i + chunk, None] + sq[None, :] - 2 * blk @ z.T
        near = d2 <= radius ** 2
        near[np.arange(len(blk)), np.arange(i, i + len(blk))] = False
        counts[i:i + chunk] = near.sum(1)
    if linked:
        # subtract neighbours that are linked (each linked pair counted once per end, only when also within the radius)
        for a, b in linked:
            if a == b:
                continue
            if ((z[a] - z[b]) ** 2).sum() <= radius ** 2:
                counts[a] -= 1
                counts[b] -= 1
    return counts


def flag_templated(z: np.ndarray, radius: float, linked: set[tuple[int, int]] | None = None, min_neighbours: int = MIN_NEIGHBOURS) -> tuple[np.ndarray, np.ndarray]:
    """(flag, counts): flag is True where the wallet has at least `min_neighbours` unlinked near-duplicates."""
    counts = neighbour_counts(z, radius, linked)
    return counts >= min_neighbours, counts
