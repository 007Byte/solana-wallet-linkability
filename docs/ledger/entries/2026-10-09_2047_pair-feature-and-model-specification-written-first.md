# Pair-feature and model specification written first (D44)

- **When:** 2026-10-09 20:47
- **Who:** Walker + agent
- **Task:** W2-33 (milestone M7 entry criterion)
- **Commits:** `24c1f26` and the earlier commits of the day were pushed first; the commit of this entry is NOT pushed

## What changed
- `docs/PAIR_FEATURES_SPEC.md` (new), written and committed BEFORE any pair feature or model exists: 30 behaviour pair features (activity, size, style/holding, token overlap, co-entry timing, lead-lag, same-slot activity, early co-occurrence, time of day) and 6 edge features, each with a symmetric definition, when it is undefined and why it is included; the **leakage matrix** (timing, lead-lag, slot and early features are contaminated by the swap and bundle signals by construction; token transfers and the funder signal are used by no behaviour feature) and what it removes in configurations A, B, C; **five construction artefacts** to control; B1 (graph heuristic with log-odds evidence weights from allowed signals) and B2 (histogram gradient boosting) definitions, a declared 16-configuration hyperparameter grid, wallet-disjoint grouped cross-validation on development, choice among the best 3 on validation, the evaluation shape (nine primary signal x configuration comparisons against the best of A0, S0, AS0, paired cluster bootstrap, Holm-Bonferroni, swap never pooled), pre-declared ablations and what each outcome would mean.
- Register entries **E-027** (feature computation and independent verification) and **E-028** (B1 and B2 dev reads) opened as `proposed`; `EVAL_SPEC.md` section 6 points to the spec; D44 in `PHASES.md`; tasks W2-33 (done), W2-34 and W2-35 (to do); `ROADMAP.md` M7 entry criterion met; `STATUS.md`, `RESEARCH_PLAN.md` updated; `tests/test_pair_features_spec.py` keeps the feature table, groups and leakage matrix consistent.

## The design point worth knowing (a new finding about the evaluation itself)
- **Co-trade qualification:** the hard negatives are co-traders by construction (same token, same 30-second bucket), so any feature built from shared tokens and entry times is conditioned for negatives and not for positives; a model could learn "no near-simultaneous co-entry means linked" and look good without detecting linkage. This is also why B0's AUC was a coverage effect (E-025). The spec therefore excludes the token that qualified each pair from the shared-token features and requires a second evaluation restricted to positives that also co-trade; if a model wins only in the full set, the restricted result governs. Better to have written this before the model than to find it after a good-looking result.

## How it was verified
- `pytest` 76 passed (3 new tests on the spec's feature table and leakage matrix). The wallet-profile features reuse `baselines/pseudopair.behaviour_features` (inputs verified by `scripts/verify_pseudopair_inputs.py`). The spec's claim about which signal definitions use which raw facts follows `signals/edges.py` (swap and transfer rows, bundle membership, first-funding signer); NOT verified empirically yet: the matrix is by construction and will be tested by the ablations (spec sections 5, 8).

## Handoff
- Ninad (assigned): implement E-027 (`eval/pairfeatures.py`, planted-pair tests, `scripts/verify_pair_features.py`), then E-028; review the spec first (it is the document that freezes what the models may use). Walker: confirm open decision 4 (B2 must beat the best of A0, S0, AS0), the nine-comparison family and the Holm rule, and the restricted-evaluation rule.
- Anything outside the spec needs a dated amendment (`docs/DEVIATIONS.md`).

## Do not redo
- Do not add features or change the leakage matrix after seeing a model result without an amendment; do not tune the grid on validation.
