"""B2: histogram gradient boosting on pair features (docs/PAIR_FEATURES_SPEC.md section 7). Declared grid of 16 configurations; NaN handled natively; no scaling, no class weights."""
import itertools

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

GRID = [{"learning_rate": lr, "max_depth": d, "min_samples_leaf": leaf, "l2_regularization": l2}
        for lr, d, leaf, l2 in itertools.product((0.05, 0.1), (3, 5), (20, 100), (0.0, 1.0))]


def fit(X: np.ndarray, y: np.ndarray, params: dict, seed: int) -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(max_iter=300, early_stopping=True, validation_fraction=0.1, n_iter_no_change=10, random_state=seed, **params).fit(X, y)


def score(model: HistGradientBoostingClassifier, X: np.ndarray) -> np.ndarray:
    return model.decision_function(X)
