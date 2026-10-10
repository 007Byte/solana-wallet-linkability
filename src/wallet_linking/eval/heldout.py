"""Held-out configurations as modelling cells and wallet-disjoint folds (docs/PAIR_FEATURES_SPEC.md sections 5, 7 and Amendment 2; decision D44)."""
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from wallet_linking.eval import matching
from wallet_linking.eval import pairfeatures as pf

SIGNALS = ["funder", "transfer", "bundle", "swap"]
N_FOLDS = 3


def cells() -> list[dict]:
    """Ten models: A and C for each label signal, B tier 1 (pooled funder, transfer, swap) and B bundle. `eval` lists the signals each model is evaluated on."""
    out = []
    for cfg in ("C", "A"):
        for s in SIGNALS:
            out.append({"name": f"{cfg}:{s}", "config": cfg, "train": [s], "eval": [s], "variant": f"A_{s}" if cfg == "A" else None, "fs": pf.feature_set(cfg, s)})
    out.append({"name": "B:tier1", "config": "B_tier1", "train": ["funder", "transfer", "swap"], "eval": ["funder", "transfer", "swap"], "variant": "B_tier1", "fs": pf.feature_set("B_tier1", "x")})
    out.append({"name": "B:bundle", "config": "B_bundle", "train": ["bundle"], "eval": ["bundle"], "variant": None, "fs": pf.feature_set("B_bundle", "x")})
    return out


def columns(cell: dict) -> list[str]:
    """Columns of the saved pair table for the cell's feature IDs (G05 and G06 are stored once per allowed-signal variant)."""
    return [f"{f}__{cell['variant']}" if f in ("G05", "G06") else f for f in cell["fs"]]


def wallet_folds(pos_pairs: np.ndarray, n_wallets: int, seed_key: str) -> np.ndarray:
    """One fold per wallet: wallets joined by a positive pair share a fold (components of the positive pairs); every other wallet gets a seeded random fold."""
    rng = np.random.default_rng(matching.cell_seed("folds", seed_key))
    fold = rng.integers(0, N_FOLDS, n_wallets)
    g = coo_matrix((np.ones(len(pos_pairs)), (pos_pairs[:, 0], pos_pairs[:, 1])), shape=(n_wallets, n_wallets))
    _, lab = connected_components(g, directed=False)
    in_pos = np.zeros(n_wallets, bool)
    in_pos[np.unique(pos_pairs.ravel())] = True
    comp_fold = rng.integers(0, N_FOLDS, lab.max() + 1)
    fold[in_pos] = comp_fold[lab[in_pos]]
    return fold
