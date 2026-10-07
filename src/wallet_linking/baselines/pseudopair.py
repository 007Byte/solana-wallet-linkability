"""Pseudo-pair linkability test: can behaviour alone match one wallet's two halves back together?

Ground truth here is "same wallet", so it is known exactly. We split each active wallet's trading history into two halves
(by time, or interleaved) and ask whether, using BEHAVIOUR ONLY (no funder, bundle, swap or transfer edge, no token
identity), half A of a wallet can be matched to half B among many candidate wallets.

This is a PROXY. It measures how stable and distinctive a wallet's own style is. It does not show that two different
wallets of one owner look alike, and the halves are never the same tokens, so token overlap cannot help. Report it as the
behavioural-fingerprint ceiling for configuration C (behaviour-only), not as cross-wallet linking accuracy.

Input rows (one per wallet x token, from data/derived/wallet_token_pnl_pre.parquet plus token context):
  wallet, mint, first_buy_ts, last_sell_ts, n_swaps, sol_spent, roi, entry_rank, n_wallets (wallets in the token),
  token_start (earliest first_buy_ts in the token).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

FEATURES = [
    "log_spend_med", "log_spend_iqr", "entry_pct_med", "entry_top10", "log_delay_med", "log_delay_iqr",
    "sold_share", "log_hold_med", "log_swaps_med", "roi_med", "win_share",
    "hour_00_04", "hour_04_08", "hour_08_12", "hour_12_16", "hour_16_20", "hour_20_24",
]


def split_halves(rows: pd.DataFrame, mode: str = "time", min_per_half: int = 20) -> pd.DataFrame:
    """Add column `half` (0/1). Wallets with fewer than `min_per_half` tokens in either half are dropped.

    mode 'time': first half of the wallet's tokens by first_buy_ts (ties broken by mint), second half after.
    mode 'interleaved': alternate tokens in time order (easier; style drift over time does not count against matching).
    """
    d = rows.sort_values(["wallet", "first_buy_ts", "mint"], kind="mergesort").copy()
    pos = d.groupby("wallet").cumcount().to_numpy()
    n = d.groupby("wallet")["mint"].transform("size").to_numpy()
    if mode == "time":
        d["half"] = (pos >= n // 2).astype(int)
    elif mode == "interleaved":
        d["half"] = (pos % 2).astype(int)
    else:
        raise ValueError(mode)
    sizes = d.groupby(["wallet", "half"]).size().unstack(fill_value=0)
    ok = sizes[(sizes[0] >= min_per_half) & (sizes[1] >= min_per_half)].index
    return d[d["wallet"].isin(ok)]


def _iqr(x: pd.Series) -> float:
    return float(x.quantile(0.75) - x.quantile(0.25))


def behaviour_features(d: pd.DataFrame) -> pd.DataFrame:
    """One feature row per (wallet, half). Behaviour only: no token identity, no counterparty, no edge signal.

    No activity count: the halves have (nearly) equal size by construction, so a count would identify the wallet for free.
    """
    x = d.copy()
    x["lspend"] = np.log10(x["sol_spent"].abs().clip(lower=1e-6))
    x["entry_pct"] = (x["entry_rank"] - 1) / x["n_wallets"].clip(lower=1)
    fb = x["first_buy_ts"].astype(float)
    ls = x["last_sell_ts"].astype(float)
    x["ldelay"] = np.log1p((fb - x["token_start"].astype(float)).clip(lower=0))
    sold = ls.notna() & (ls >= fb)
    x["sold"] = sold.astype(float)
    x["lhold"] = np.log1p((ls - fb).where(sold))
    x["lswaps"] = np.log1p(x["n_swaps"])
    x["roi_c"] = x["roi"].clip(-1, 5)
    x["win"] = (x["roi"] > 0).astype(float)
    x["top10"] = (x["entry_rank"] <= 10).astype(float)
    hour = ((x["first_buy_ts"] % 86400) // 14400).astype(int)
    for h in range(6):
        x[f"h{h}"] = (hour == h).astype(float)
    g = x.groupby(["wallet", "half"])
    out = pd.DataFrame({
        "log_spend_med": g["lspend"].median(), "log_spend_iqr": g["lspend"].apply(_iqr),
        "entry_pct_med": g["entry_pct"].median(), "entry_top10": g["top10"].mean(),
        "log_delay_med": g["ldelay"].median(), "log_delay_iqr": g["ldelay"].apply(_iqr),
        "sold_share": g["sold"].mean(), "log_hold_med": g["lhold"].median().fillna(0.0),
        "log_swaps_med": g["lswaps"].median(), "roi_med": g["roi_c"].median(), "win_share": g["win"].mean(),
        **{f"hour_{4*h:02d}_{4*h+4:02d}": g[f"h{h}"].mean() for h in range(6)},
    })
    return out[FEATURES]


def paired_matrices(feat: pd.DataFrame) -> tuple[list[str], np.ndarray, np.ndarray]:
    """Row i of A and of B are the two halves of wallet i."""
    a = feat.xs(0, level="half")
    b = feat.xs(1, level="half")
    wallets = sorted(set(a.index) & set(b.index))
    return wallets, a.loc[wallets].to_numpy(float), b.loc[wallets].to_numpy(float)


def standardise(ref: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Median and robust scale from a reference set (use the training wallets only)."""
    med = np.median(ref, axis=0)
    iqr = np.percentile(ref, 75, axis=0) - np.percentile(ref, 25, axis=0)
    scale = np.maximum(iqr, 0.5 * ref.std(axis=0)) + 1e-9      # a near-constant column must not get a huge weight
    return med, scale


def distance_scores(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Score matrix S[i, j] = -euclidean distance between A_i and B_j (higher = more alike). Untrained baseline."""
    d2 = (a ** 2).sum(1)[:, None] + (b ** 2).sum(1)[None, :] - 2 * a @ b.T
    return -np.sqrt(np.maximum(d2, 0))


def true_ranks(scores: np.ndarray) -> np.ndarray:
    """Rank of the true partner (the diagonal) in each row; 1 is best. Ties count against the method (pessimistic)."""
    diag = np.diag(scores)[:, None]
    return 1 + (scores > diag).sum(1) + ((scores == diag).sum(1) - 1)


def rank_metrics(ranks: np.ndarray, n_candidates: int, ks=(1, 10)) -> dict:
    out = {f"top{k}": float((ranks <= k).mean()) for k in ks}
    out["mrr"] = float((1.0 / ranks).mean())
    out["median_rank_pct"] = float(np.median(ranks) / n_candidates)
    out["chance_top1"] = 1.0 / n_candidates
    return out


def tpr_at_fpr(scores: np.ndarray, fpr: float) -> float:
    """Share of true pairs scoring above the (1-fpr) quantile of all non-matching pairs."""
    n = scores.shape[0]
    mask = ~np.eye(n, dtype=bool)
    thr = np.quantile(scores[mask], 1 - fpr)
    return float((np.diag(scores) > thr).mean())


def bootstrap_ci(per_query: np.ndarray, reps: int = 2000, seed: int = 5) -> tuple[float, float, float]:
    """95% percentile interval for a per-query mean (e.g. top-1 hit), resampling query wallets."""
    rng = np.random.default_rng(seed)
    v = np.asarray(per_query, float)
    m = np.array([v[rng.integers(0, len(v), len(v))].mean() for _ in range(reps)])
    return float(v.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def pair_design(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Features for a pair model: absolute difference and product of the two standardised halves."""
    return np.hstack([np.abs(a - b), a * b])


def pair_design_grid(blk: np.ndarray, b: np.ndarray) -> np.ndarray:
    """pair_design for every (row of blk, row of b) combination, shape (len(blk) * len(b), 2 * d), row-major over blk then b."""
    d = blk.shape[1]
    diff = np.abs(blk[:, None, :] - b[None, :, :])
    prod = blk[:, None, :] * b[None, :, :]
    return np.concatenate([diff, prod], axis=-1).reshape(-1, 2 * d)
