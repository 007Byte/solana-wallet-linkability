import numpy as np

from wallet_linking.eval import matching


def test_rank_bins_equal_sizes_and_stable_ties():
    v = np.array([5, 5, 5, 5, 1, 1, 9, 9, 9, 9], float)
    b = matching.rank_bins(v, 5)
    assert sorted(np.bincount(b)) == [2] * 5
    assert list(b[:4]) == sorted(b[:4])        # ties keep input (wallet) order: earlier wallets get the lower bin


def test_bin_of_takes_lowest_bin_containing_value():
    v = np.array([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], float)
    b = matching.rank_bins(v, 5)
    assert matching.bin_of(v, b, 5, 3.0) == 1
    assert matching.bin_of(v, b, 5, 100.0) == 4
    assert matching.bin_of(v, b, 5, 0.0) == 0


def test_boot_ci_is_reproducible_and_ordered():
    x = np.random.default_rng(0).normal(0.3, 1, 60)
    a, b = matching.boot_ci(x, 500, matching.cell_seed("t", 1)), matching.boot_ci(x, 500, matching.cell_seed("t", 1))
    assert a == b and a[1] < a[0] < a[2]
    assert matching.boot_ci(x, 500, matching.cell_seed("t", 2)) != a
