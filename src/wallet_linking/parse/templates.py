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


# ---- Rule v2 (v1 above flagged 95% of wallets and is kept only to reproduce that failure) ----------------------------------
# Density rule: no absolute radius. Each wallet gets the distance to its K-th nearest UNLINKED neighbour (smaller = its style is
# shared by many unrelated wallets). The two half-profiles are averaged. The densest `share` of wallets are flagged.
# Fixed in advance: K = 10, share = 10%; 5% and 20% are reported as sensitivities only.
K_NEIGHBOUR = 10
FLAG_SHARE = 0.10


def kth_unlinked_distance(z: np.ndarray, k: int = K_NEIGHBOUR, linked: set[tuple[int, int]] | None = None, chunk: int = 500) -> np.ndarray:
    """Euclidean distance from each row to its k-th nearest other row, ignoring rows linked to it (inf if fewer than k remain)."""
    n = len(z)
    if n <= k:
        return np.full(n, np.inf)
    li = lj = np.array([], dtype=np.int64)
    if linked:
        pairs = np.array([(a, b) for a, b in linked if a != b], dtype=np.int64)
        if len(pairs):
            li = np.r_[pairs[:, 0], pairs[:, 1]]
            lj = np.r_[pairs[:, 1], pairs[:, 0]]
    sq = (z ** 2).sum(1)
    out = np.empty(n)
    for s in range(0, n, chunk):
        e = min(s + chunk, n)
        d2 = np.maximum(sq[s:e, None] + sq[None, :] - 2 * z[s:e] @ z.T, 0.0)
        d2[np.arange(e - s), np.arange(s, e)] = np.inf
        m = (li >= s) & (li < e)
        d2[li[m] - s, lj[m]] = np.inf
        out[s:e] = np.sqrt(np.partition(d2, k - 1, axis=1)[:, k - 1])
    return out


def density_flag(score: np.ndarray, share: float = FLAG_SHARE) -> np.ndarray:
    """Flag the `share` of rows with the SMALLEST score (densest). Exactly ceil(share * n) rows, ties broken by position."""
    n = len(score)
    m = int(np.ceil(share * n))
    order = np.argsort(score, kind="stable")
    flag = np.zeros(n, bool)
    flag[order[:m]] = True
    return flag
