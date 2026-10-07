import numpy as np
import pandas as pd

from wallet_linking.baselines import kol_stats


def _frame(rng, linked_rate, control_rate, n_linked=40, n_control=400, events=10):
    rows = []
    for i in range(n_linked + n_control):
        is_l = i < n_linked
        rate = linked_rate if is_l else control_rate
        before = rng.binomial(events, rate)
        rows.append({"linked": is_l, "before": before, "after": events - before, "stratum": i % 4})
    return pd.DataFrame(rows)


def test_detects_a_planted_excess():
    df = _frame(np.random.default_rng(1), linked_rate=0.8, control_rate=0.5)
    r = kol_stats.excess_early_rate(df, perms=500)
    assert 0.2 < r["excess"] < 0.4 and r["p"] < 0.01


def test_no_excess_gives_an_unremarkable_p_value():
    ps = [kol_stats.excess_early_rate(_frame(np.random.default_rng(s), 0.5, 0.5), perms=200)["p"] for s in range(30)]
    assert 0.05 < float(np.mean(ps)) < 0.95 and sum(p < 0.05 for p in ps) <= 6      # roughly uniform under the null


def test_matching_removes_a_difference_that_is_only_wallet_type():
    # linked wallets all sit in an 'early' stratum (rate 0.9); controls in that stratum are equally early: no excess after matching
    rng = np.random.default_rng(2)
    rows = []
    for i in range(300):
        early = i % 2 == 0
        linked = early and i < 60
        rate = 0.9 if early else 0.2
        b = rng.binomial(10, rate)
        rows.append({"linked": linked, "before": b, "after": 10 - b, "stratum": "early" if early else "late"})
    r = kol_stats.excess_early_rate(pd.DataFrame(rows), perms=300)
    assert abs(r["excess"]) < 0.1 and r["p"] > 0.05


def test_ties_only_wallets_are_ignored_and_empty_cases_return_none():
    df = pd.DataFrame({"linked": [True, False], "before": [0, 0], "after": [0, 0], "stratum": [0, 0]})
    assert kol_stats.excess_early_rate(df) is None
    assert kol_stats.excess_early_rate(pd.DataFrame({"linked": [True, True], "before": [1, 2], "after": [1, 1], "stratum": [0, 0]})) is None


def test_benjamini_hochberg_matches_a_hand_calculation():
    q = kol_stats.benjamini_hochberg([0.01, 0.04, 0.03, 0.20])
    assert np.allclose(q, [0.04, 0.0533333, 0.0533333, 0.20], atol=1e-6)


def test_bootstrap_interval_contains_the_mean():
    m, lo, hi = kol_stats.bootstrap_mean_ci([0.1, 0.2, 0.15, 0.3, 0.05])
    assert lo <= m <= hi
