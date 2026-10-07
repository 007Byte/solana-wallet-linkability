"""Statistics for the KOL-anchored test (RQ-b, hypothesis H3): excess early-entry rate against matched controls.

For one anchor wallet, every other wallet that traded the same tokens has, per shared token, one of three relations to the anchor:
it entered strictly before, at the same position (same transaction), or after. Ties are dropped from the rate.
`excess_early_rate` compares the before-share of LINKED wallets with the before-share of CONTROL wallets matched within strata
(activity and how early a wallet usually enters); `p` comes from permuting the linked label within strata.

EXPLORATORY: this is a minimal version written before the agreed null model (docs/PREREGISTRATION.md, H3).
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def _rates(before: np.ndarray, ba: np.ndarray, linked: np.ndarray, strata: np.ndarray, n_l: dict) -> float | None:
    """Excess = linked before-share minus stratum-weighted control before-share (weights = number of linked wallets per stratum)."""
    num_l = den_l = 0.0
    ctrl = 0.0
    wsum = 0.0
    for st, k in n_l.items():
        m = strata == st
        lm, cm = m & linked, m & ~linked
        dl, dc = ba[lm].sum(), ba[cm].sum()
        if dl == 0 or dc == 0:
            continue
        num_l += before[lm].sum()
        den_l += dl
        ctrl += k * (before[cm].sum() / dc)
        wsum += k
    if den_l == 0 or wsum == 0:
        return None
    return num_l / den_l - ctrl / wsum


def excess_early_rate(df: pd.DataFrame, perms: int = 1000, seed: int = 7) -> dict | None:
    """df columns: linked (bool), before, after (ints per wallet over the anchor's events), stratum (hashable).

    Returns {'excess', 'p', 'n_linked', 'n_control', 'linked_rate', 'strata'} or None when there is nothing to compare.
    """
    d = df[(df["before"] + df["after"]) > 0].reset_index(drop=True)
    if d.empty or not d["linked"].any() or d["linked"].all():
        return None
    strata = pd.factorize(d["stratum"])[0]
    linked = d["linked"].to_numpy(bool)
    before = d["before"].to_numpy(float)
    ba = (d["before"] + d["after"]).to_numpy(float)
    # keep only strata with both linked and control wallets that have data
    ok = [s for s in np.unique(strata) if (linked & (strata == s)).any() and (~linked & (strata == s)).any()]
    if not ok:
        return None
    keep = np.isin(strata, ok)
    before, ba, linked, strata = before[keep], ba[keep], linked[keep], strata[keep]
    n_l = {s: int((linked & (strata == s)).sum()) for s in ok}
    obs = _rates(before, ba, linked, strata, n_l)
    if obs is None:
        return None
    rng = np.random.default_rng(seed)
    idx = {s: np.nonzero(strata == s)[0] for s in ok}
    ge = 0
    for _ in range(perms):
        perm_linked = np.zeros(len(linked), bool)
        for s in ok:
            pick = rng.choice(idx[s], size=n_l[s], replace=False)
            perm_linked[pick] = True
        r = _rates(before, ba, perm_linked, strata, n_l)
        if r is not None and r >= obs - 1e-12:
            ge += 1
    lm = linked
    return {"excess": obs, "p": (1 + ge) / (1 + perms), "n_linked": int(lm.sum()), "n_control": int((~lm).sum()),
            "linked_rate": float(before[lm].sum() / ba[lm].sum()), "strata": len(ok)}


def benjamini_hochberg(p: list[float]) -> list[float]:
    """q-values (adjusted p) for a list of p-values."""
    n = len(p)
    order = np.argsort(p)
    q = np.empty(n)
    prev = 1.0
    for rank, i in zip(range(n, 0, -1), order[::-1]):
        prev = min(prev, p[i] * n / rank)
        q[i] = prev
    return q.tolist()


def bootstrap_mean_ci(values: list[float], reps: int = 2000, seed: int = 11) -> tuple[float, float, float]:
    """(mean, lower, upper) 95% percentile interval, resampling anchors."""
    v = np.asarray(values, float)
    rng = np.random.default_rng(seed)
    means = np.array([rng.choice(v, size=len(v), replace=True).mean() for _ in range(reps)])
    return float(v.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))
