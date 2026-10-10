import re

from wallet_linking import config

SPEC = (config.REPO_ROOT / "docs" / "PAIR_FEATURES_SPEC.md").read_text(encoding="utf-8")
GROUPS_CONTAMINATED = {"TIMING", "LEADLAG", "SLOT", "EARLY"}
GROUPS_CLEAN = {"ACT", "SIZE", "STYLE", "OVERLAP", "TOD"}


def _rows(prefix):
    return [line.strip("|").split("|") for line in SPEC.splitlines() if re.match(rf"^\| {prefix}\d{{2}} \|", line)]


def test_pair_feature_ids_are_complete_unique_and_consecutive():
    p = [r[0].strip() for r in _rows("P")]
    g = [r[0].strip() for r in _rows("G")]
    assert p == [f"P{i:02d}" for i in range(1, 31)]
    assert g == [f"G{i:02d}" for i in range(1, 7)]


def test_every_behaviour_feature_has_a_group_and_every_group_is_in_the_leakage_matrix():
    groups = {r[1].strip() for r in _rows("P")}
    assert groups == GROUPS_CONTAMINATED | GROUPS_CLEAN, groups
    for r in _rows("P"):
        assert len(r) == 5 and all(c.strip() for c in r), f"incomplete feature row {r[0]}"
    matrix = SPEC[SPEC.index("| Feature group | Contaminated by swap"):SPEC.index("Consequences:")]
    for grp in GROUPS_CONTAMINATED | GROUPS_CLEAN:
        assert grp in matrix, f"{grp} missing from the leakage matrix"
    assert "**yes**" in matrix and matrix.count("**yes**") == 2   # TIMING, LEADLAG, SLOT, EARLY contaminated by swap and bundle only


def test_spec_names_the_artefact_controls_and_the_dev_before_confirmatory_order():
    for needle in ("co-trade qualification", "restricted", "wallet-disjoint", "Holm", "before any pair feature or model is implemented"):
        assert needle.lower() in SPEC.lower(), needle
