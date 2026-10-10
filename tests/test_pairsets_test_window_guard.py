"""The locked-test window is closed to the pair-set builder unless the preparation token is given (E-033; docs/RQA_LOCKED_TEST_PROTOCOL.md)."""
import pytest

from wallet_linking.eval.pairsets import PairSets


def test_pair_sets_refuse_the_locked_test_without_the_preparation_token():
    with pytest.raises(ValueError, match="locked test"):
        PairSets("test")
    with pytest.raises(ValueError, match="locked test"):
        PairSets("test", test_token="wrong")
