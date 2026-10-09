"""B0: early-buyer co-occurrence against a permutation null (EVAL_SPEC 6.1, decision D39). No fitted parameters.

Wallet w is *early* on token t if its entry rank on t is at most K. For a pair (a, b), S = the tokens both bought; c = the number of tokens in S on which both are
early. Under the permutation null (entry order inside each token uniformly random, independent across tokens) both are early on token t with probability
q_t = K (K - 1) / (n_t (n_t - 1)) (1 when n_t <= K), n_t = buyers of t, so c is Poisson-binomial with mean E = sum q_t and variance V = sum q_t (1 - q_t).
Score z = (c - E) / sqrt(V); undefined when fewer than s_min shared tokens or V = 0 (such pairs are ranked last by the callers; coverage is reported).
"""
from __future__ import annotations

import math
from collections.abc import Iterable

K_DEFAULT, S_MIN_DEFAULT = 10, 3


def q_both_early(n_buyers: int, k: int = K_DEFAULT) -> float:
    """Probability that two given buyers of a token with n_buyers buyers are both among its first k, under a random entry order."""
    if n_buyers < 2:
        return 0.0
    if n_buyers <= k:
        return 1.0
    return k * (k - 1) / (n_buyers * (n_buyers - 1))


def pair_score(shared: Iterable[tuple[int, bool, bool]], k: int = K_DEFAULT, s_min: int = S_MIN_DEFAULT) -> dict:
    """shared: one (n_buyers, a_is_early, b_is_early) per token both wallets bought. Returns s, c, expected, variance, z (None if undefined)."""
    s = c = 0
    e = v = 0.0
    for n, ea, eb in shared:
        q = q_both_early(n, k)
        s += 1
        c += int(ea and eb)
        e += q
        v += q * (1.0 - q)
    z = None if (s < s_min or v <= 0.0) else (c - e) / math.sqrt(v)
    return {"shared": s, "co_early": c, "expected": e, "variance": v, "z": z}
