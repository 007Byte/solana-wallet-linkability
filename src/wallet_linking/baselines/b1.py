"""B1: graph heuristic (docs/PAIR_FEATURES_SPEC.md section 7 and Amendment 2d). Score = sum of log-odds weights of the allowed edge-signal indicators plus a weight on log(1 + common neighbours);
the weights are unpenalised logistic-regression coefficients fitted on the training pairs. A pair with no allowed evidence scores 0."""
import numpy as np
from sklearn.linear_model import LogisticRegression


def evidence(X_ind: np.ndarray, common: np.ndarray) -> np.ndarray:
    return np.c_[X_ind, np.log1p(common)]


class B1:
    def fit(self, X_ind: np.ndarray, common: np.ndarray, y: np.ndarray) -> "B1":
        self.m = LogisticRegression(penalty=None, max_iter=1000).fit(evidence(X_ind, common), y)
        return self

    def score(self, X_ind: np.ndarray, common: np.ndarray) -> np.ndarray:
        E = evidence(X_ind, common)
        s = E @ self.m.coef_[0]
        return np.where(E.sum(axis=1) > 0, s, 0.0)
