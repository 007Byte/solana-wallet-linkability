import numpy as np
import pandas as pd

from wallet_linking.baselines import pseudopair as pp


def _rows(n_wallets=60, n_tok=50, styled=True, seed=0):
    """Each wallet has its own style (spend, entry position, entry delay, holding time, swaps, roi, hours)."""
    rng = np.random.default_rng(seed)
    out = []
    for w in range(n_wallets):
        spend = 10 ** rng.uniform(-2, 1) if styled else 0.5
        early = rng.uniform(0.01, 0.6) if styled else 0.3
        delay = rng.uniform(5, 300) if styled else 60
        hold = rng.uniform(60, 3000) if styled else 600
        swaps = int(rng.integers(2, 12)) if styled else 3
        roi_mu = rng.uniform(-0.5, 0.5) if styled else 0.0
        hours = rng.permutation(6) if styled else np.arange(6)
        for t in range(n_tok):
            n = 200
            start = 1_700_000_000 + t * 3600
            h = int(rng.choice(hours[:2]))
            first = start - start % 86400 + h * 14400 + int(rng.integers(0, 14400))
            out.append({
                "wallet": f"w{w}", "mint": f"m{w}_{t}", "first_buy_ts": first,
                "last_sell_ts": first + hold * rng.lognormal(0, 0.2), "n_swaps": swaps,
                "sol_spent": spend * rng.lognormal(0, 0.2), "roi": rng.normal(roi_mu, 0.3),
                "entry_rank": max(1, int(n * rng.beta(2, 2 / early - 2 + 1e-9))),
                "n_wallets": n, "token_start": first - delay * rng.lognormal(0, 0.2),
            })
    return pd.DataFrame(out)


def _match(rows, mode="time"):
    f = pp.behaviour_features(pp.split_halves(rows, mode))
    _, a, b = pp.paired_matrices(f)
    med, sc = pp.standardise(np.vstack([a, b]))
    return pp.distance_scores((a - med) / sc, (b - med) / sc)


def test_distinct_styles_are_matched_far_above_chance():
    s = _match(_rows(styled=True))
    m = pp.rank_metrics(pp.true_ranks(s), s.shape[0])
    assert m["top1"] > 0.5 and m["top1"] > 10 * m["chance_top1"]


def test_identical_styles_match_only_at_chance():
    s = _match(_rows(styled=False))
    m = pp.rank_metrics(pp.true_ranks(s), s.shape[0])
    assert m["top1"] < 0.15 and 0.3 < m["median_rank_pct"] < 0.7


def test_true_ranks_by_hand_and_ties_count_against_the_method():
    s = np.array([[0.9, 0.1, 0.5], [0.2, 0.3, 0.8], [0.4, 0.4, 0.4]])
    assert pp.true_ranks(s).tolist() == [1, 2, 3]          # row 2: only 0.8 beats 0.3; last row: three-way tie gives rank 3, not 1


def test_split_drops_thin_wallets_and_halves_are_time_ordered():
    rows = _rows(n_wallets=5, n_tok=50)
    thin = rows[rows["wallet"] == "w0"].head(30)
    d = pp.split_halves(pd.concat([rows[rows["wallet"] != "w0"], thin]), "time", min_per_half=20)
    assert "w0" not in set(d["wallet"]) and d["wallet"].nunique() == 4
    g = d.groupby(["wallet", "half"])["first_buy_ts"].agg(["min", "max"]).unstack()
    assert (g[("max", 0)] <= g[("min", 1)]).all()


def test_tpr_at_fpr_and_bootstrap():
    rng = np.random.default_rng(1)
    s = rng.normal(size=(300, 300))
    np.fill_diagonal(s, 5.0)
    assert pp.tpr_at_fpr(s, 0.001) == 1.0
    m, lo, hi = pp.bootstrap_ci((pp.true_ranks(s) == 1).astype(float))
    assert lo <= m <= hi


def test_pair_grid_equals_row_by_row_pair_design():
    rng = np.random.default_rng(3)
    a, b = rng.normal(size=(4, 5)), rng.normal(size=(6, 5))
    grid = pp.pair_design_grid(a, b)
    for i in range(4):
        for j in range(6):
            assert np.allclose(grid[i * 6 + j], pp.pair_design(a[i:i + 1], b[j:j + 1])[0])


def test_no_feature_that_the_split_itself_makes_identical():
    f = pp.behaviour_features(pp.split_halves(_rows(n_wallets=20), "time"))
    assert not any("n_tokens" in c or "count" in c for c in f.columns)
    # no column may be (nearly) constant within a wallet but vary across wallets because of how we split
    assert "log_n_tokens" not in pp.FEATURES
