import numpy as np

from wallet_linking.baselines import b0


def test_q_both_early_limits():
    assert b0.q_both_early(1, 10) == 0.0
    assert b0.q_both_early(10, 10) == 1.0
    assert abs(b0.q_both_early(20, 10) - 10 * 9 / (20 * 19)) < 1e-12


def test_undefined_below_minimum_shared_tokens_and_zero_variance():
    assert b0.pair_score([(50, True, True)] * 2)["z"] is None           # 2 shared tokens < 3
    assert b0.pair_score([(8, True, True)] * 5)["z"] is None            # q = 1 everywhere: V = 0


def test_planted_pair_scores_high_and_random_pairs_score_near_zero():
    rng = np.random.default_rng(0)
    planted = [(60, True, True)] * 12
    assert b0.pair_score(planted)["z"] > 8
    zs = []
    for _ in range(3000):    # null: random entry order in tokens of 60 buyers, both wallets present in 25 tokens
        shared = []
        for _t in range(25):
            order = rng.permutation(60)
            ea, eb = order[0] < 10, order[1] < 10
            shared.append((60, bool(ea), bool(eb)))
        zs.append(b0.pair_score(shared)["z"])
    zs = np.array([z for z in zs if z is not None])
    assert abs(zs.mean()) < 0.1 and 0.9 < zs.std() < 1.2               # approximately standard under the permutation null
