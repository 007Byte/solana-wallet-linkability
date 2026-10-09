import numpy as np

from wallet_linking.parse import templates as tp


def _world(n_distinct=150, n_clones=30, d=6, seed=0):
    rng = np.random.default_rng(seed)
    distinct = rng.normal(0, 5, size=(n_distinct, d))
    clones = rng.normal(0, 0.05, size=(n_clones, d)) + rng.normal(0, 5, size=d)       # one shared template
    return np.vstack([distinct, clones]), n_distinct


def test_clones_of_one_template_are_flagged_and_distinct_wallets_are_not():
    z, n = _world()
    flag, _ = tp.flag_templated(z, radius=0.5)
    assert flag[n:].all() and not flag[:n].any()


def test_an_operators_own_linked_wallets_are_not_flagged():
    z, n = _world()
    n_all = len(z)
    linked = {(i, j) for i in range(n, n_all) for j in range(i + 1, n_all)}            # the clones are all linked to each other
    flag, counts = tp.flag_templated(z, radius=0.5, linked=linked)
    assert not flag.any() and counts[n:].max() == 0


def test_only_the_unlinked_clones_count_against_a_wallet():
    z, n = _world(n_clones=30)
    linked = {(n, j) for j in range(n + 1, n + 21)}                                    # wallet n is linked to 20 of its 29 clones
    counts = tp.neighbour_counts(z, 0.5, linked)
    assert counts[n] == 9 and counts[n + 25] == 29                                      # 29 clones minus 20 linked; an unaffected clone keeps 29


def test_radius_is_the_median_own_half_distance():
    za = np.zeros((5, 2))
    zb = np.array([[1, 0], [2, 0], [3, 0], [4, 0], [5, 0]], float)
    assert tp.own_half_radius(za, zb) == 3.0 and tp.own_half_radius(za, zb, scale=0.5) == 1.5


def test_a_wallet_is_never_its_own_neighbour_and_threshold_is_inclusive():
    z = np.zeros((11, 2))                                                               # 11 identical rows: each has 10 neighbours
    flag, counts = tp.flag_templated(z, radius=0.1)
    assert counts.tolist() == [10] * 11 and flag.all()
    flag9, _ = tp.flag_templated(z[:10], radius=0.1)                                    # 10 rows: 9 neighbours each
    assert not flag9.any()


def test_kth_unlinked_distance_by_hand_on_a_line():
    z = np.array([[0.0], [1.0], [3.0], [6.0], [10.0]])
    assert tp.kth_unlinked_distance(z, k=2).tolist() == [3.0, 2.0, 3.0, 4.0, 7.0]       # 2nd nearest other point for each (point 3.0: distances 2, 3, 3, 7)


def test_linked_neighbours_are_skipped_in_the_kth_distance():
    z = np.array([[0.0], [1.0], [3.0], [6.0], [10.0]])
    d = tp.kth_unlinked_distance(z, k=1, linked={(0, 1)})
    assert d[0] == 3.0 and d[1] == 2.0 and d[2] == 2.0                                   # point 0 now sees 3.0 as its nearest; point 1 sees 3.0


def test_density_flag_marks_exactly_the_densest_share_and_finds_clones():
    z, n = _world(n_distinct=180, n_clones=20)
    score = tp.kth_unlinked_distance(z, k=10)
    flag = tp.density_flag(score, 0.10)
    assert flag.sum() == 20 and flag[n:].all()                                           # 10% of 200 = the 20 clones


def test_density_flag_share_and_ties():
    s = np.array([1.0, 1.0, 1.0, 5.0, 9.0])
    f = tp.density_flag(s, 0.4)
    assert f.tolist() == [True, True, False, False, False]                               # ceil(0.4*5)=2, ties by position
    assert tp.density_flag(s, 0.0).sum() == 0
